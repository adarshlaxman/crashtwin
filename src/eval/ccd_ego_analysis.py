"""Why does CARLA-only training fail on CCD? Split the CCD grouped test set by crash type.

CCD marks every crash clip with `ego_involved` (the dashcam car is one of the colliding vehicles).
CARLA scenarios only stage crashes of the ego car, so the hypothesis (fixed before looking) is:
models trained on CARLA rank ego crashes well and non-ego crashes poorly.

For every finished configuration (runs in outputs/<CRASHTWIN_EXP>) the video score is the peak
crash probability before the event (as in E6). Each crash subset is scored against the SAME 300
normal clips:
    AUROC = P(s_crash > s_normal)          (prevalence-free; chance = 0.5)
    AP                                     (chance = subset prevalence)
and the gap  Delta = AUROC_ego - AUROC_nonego  gets a 95 % bootstrap CI (positives and negatives
resampled independently, 2,000 resamples, pooled over seeds).

Paired test of adding CARLA (E3 vs E2 at each real fraction): seed-averaged AUROC of each subset and of the
gap, on the SAME class-stratified bootstrap resamples of the test videos for both configurations;
two-sided p as in stats_tests.py, Holm-adjusted over the 12 comparisons (4 fractions x ego/other/gap).
Writes outputs/<CRASHTWIN_RESULTS>/ccd_ego_analysis.csv, ccd_ego_paired.csv and ccd_ego_analysis.md."""
import os
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

sys.path.insert(0, str(Path(__file__).resolve().parent))
from e6_breakdown import video_scores  # noqa: E402
from stats_tests import comparison_rng, holm  # noqa: E402

ROOT = Path(os.environ.get("CRASHTWIN_ROOT") or Path(__file__).resolve().parents[3])   # project folder (contains crashtwin/)
EXP = ROOT / "outputs" / os.environ.get("CRASHTWIN_EXP", "experiments")
RES = ROOT / "outputs" / os.environ.get("CRASHTWIN_RESULTS", "results")
FEAT = ROOT / "outputs" / "processed" / "features"
TEST = "ccd_test_grouped"
B = 2000


def subset_scores(df, kind):
    neg = df[df.y == 0]
    pos = df[(df.y == 1) & (df.ego_involved.astype(str) == ("True" if kind == "ego" else "False"))]
    return pos.score.to_numpy(), neg.score.to_numpy()


def auroc(p, n):
    return roc_auc_score(np.r_[np.ones(len(p)), np.zeros(len(n))], np.r_[p, n])


def ap(p, n):
    return average_precision_score(np.r_[np.ones(len(p)), np.zeros(len(n))], np.r_[p, n])


def seed_matrix(frames, kind):
    """(seeds x positives), (seeds x negatives) scores with columns aligned by clip id across seeds and configs."""
    P, N = zip(*(subset_scores(df.sort_values("clip_id"), kind) for df in frames))
    return np.array(P), np.array(N)


def boot_counts(rng, n, b):
    w = np.zeros((b, n))
    np.add.at(w, (np.arange(b)[:, None], rng.integers(0, n, (b, n))), 1)
    return w


def weighted_auroc(P, N, wp, wn):
    """Seed-averaged AUROC for every row of the resample counts wp (b x pos), wn (b x neg)."""
    total = 0.0
    for p, n in zip(P, N):
        c = (p[:, None] > n[None, :]) + 0.5 * (p[:, None] == n[None, :])
        total = total + np.einsum("bi,ij,bj->b", wp, c, wn)
    return total / (len(P) * P.shape[1] * N.shape[1])


def paired_tests(runs):
    rows = []
    for f in (10, 25, 50, 100):
        a, b = f"E3_sim+real{f}", f"E2_real{f}"
        if a not in runs or b not in runs:
            continue
        mats = {(cfg, kind): seed_matrix(runs[cfg], kind) for cfg in (a, b) for kind in ("ego", "nonego")}
        n_e, n_o, n_n = mats[a, "ego"][0].shape[1], mats[a, "nonego"][0].shape[1], mats[a, "ego"][1].shape[1]
        rng = comparison_rng(a, b, "crash types")
        we, wo, wn = boot_counts(rng, n_e, B), boot_counts(rng, n_o, B), boot_counts(rng, n_n, B)
        ones = (np.ones((1, n_e)), np.ones((1, n_o)), np.ones((1, n_n)))
        stat = {}
        for tag, (ce, co, cn) in (("point", ones), ("boot", (we, wo, wn))):
            auc = {(cfg, kind): weighted_auroc(*mats[cfg, kind], ce if kind == "ego" else co, cn)
                   for cfg in (a, b) for kind in ("ego", "nonego")}
            d_ego = auc[a, "ego"] - auc[b, "ego"]
            d_other = auc[a, "nonego"] - auc[b, "nonego"]
            stat[tag] = {"ego": d_ego, "other": d_other, "gap": d_ego - d_other}
        for q in ("ego", "other", "gap"):
            bs = stat["boot"][q]
            rows.append({"A": a, "B": b, "fraction": f, "quantity": q, "delta": float(stat["point"][q][0]),
                         "CI95_low": np.percentile(bs, 2.5), "CI95_high": np.percentile(bs, 97.5),
                         "p": min(1.0, 2 * min((bs <= 0).mean(), (bs >= 0).mean()))})
    out = pd.DataFrame(rows)
    if len(out):
        out["p_holm"] = holm(out.p.to_numpy())
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")          # Windows console default (cp1252) has no Greek letters
    meta = pd.read_csv(FEAT / "ccd_meta.csv", dtype={"clip_id": str})
    runs = {}
    for f in sorted(EXP.glob(f"*_s*/pred_{TEST}.npz")):
        cfg = re.sub(r"_s\d+$", "", f.parent.name)
        z = np.load(f)
        runs.setdefault(cfg, []).append(video_scores(z["probs"], z["clip_id"], meta, "ccd"))
    rows = []
    for cfg, frames in sorted(runs.items()):
        rng = comparison_rng(cfg, "ego gap")
        per_seed = {"ego": [], "nonego": []}
        for df in frames:
            for kind in per_seed:
                p, n = subset_scores(df, kind)
                per_seed[kind].append((auroc(p, n), ap(p, n), len(p), len(n)))
        deltas = []                                    # bootstrap of the AUROC gap, pooled over seeds
        for df in frames:
            pe, ne = subset_scores(df, "ego")
            pn, _ = subset_scores(df, "nonego")
            for _ in range(B // len(frames)):
                n_ = ne[rng.integers(0, len(ne), len(ne))]
                deltas.append(auroc(pe[rng.integers(0, len(pe), len(pe))], n_) -
                              auroc(pn[rng.integers(0, len(pn), len(pn))], n_))
        r = {"config": cfg, "seeds": len(frames)}
        for kind, vals in per_seed.items():
            a = np.array(vals)
            r |= {f"AUROC_{kind}": a[:, 0].mean(), f"AUROC_{kind}_sd": a[:, 0].std(ddof=1) if len(a) > 1 else np.nan,
                  f"AP_{kind}": a[:, 1].mean(), f"n_pos_{kind}": int(a[0, 2]),
                  f"AP_chance_{kind}": a[0, 2] / (a[0, 2] + a[0, 3])}
        r["delta_AUROC"] = r["AUROC_ego"] - r["AUROC_nonego"]
        r["delta_CI95_low"], r["delta_CI95_high"] = np.percentile(deltas, [2.5, 97.5])
        rows.append(r)
    out = pd.DataFrame(rows)
    RES.mkdir(parents=True, exist_ok=True)
    out.to_csv(RES / "ccd_ego_analysis.csv", index=False)
    md = ["| Config | seeds | AUROC ego crashes | AUROC other-vehicle crashes | Δ (ego − other) [95 % CI] |",
          "|---|---|---|---|---|"]
    for r in out.itertuples():
        md.append(f"| {r.config} | {r.seeds} | {r.AUROC_ego:.3f} ± {r.AUROC_ego_sd:.3f} | "
                  f"{r.AUROC_nonego:.3f} ± {r.AUROC_nonego_sd:.3f} | {r.delta_AUROC:+.3f} "
                  f"[{r.delta_CI95_low:+.3f}, {r.delta_CI95_high:+.3f}] |")
    paired = paired_tests(runs)
    paired.to_csv(RES / "ccd_ego_paired.csv", index=False)
    md += ["", "Paired effect of adding CARLA (E3 − E2), seed-averaged AUROC, Holm over all rows:", "",
           "| Real data | quantity | Δ [95 % CI] | p (Holm) |", "|---|---|---|---|"]
    for r in paired.itertuples():
        md.append(f"| {r.fraction} % | {r.quantity} | {r.delta:+.3f} [{r.CI95_low:+.3f}, {r.CI95_high:+.3f}] | {r.p_holm:.4f} |")
    (RES / "ccd_ego_analysis.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
