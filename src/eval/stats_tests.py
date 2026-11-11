"""Significance of the main comparisons (paired bootstrap over test videos, seed-averaged, Holm).

For configurations A and B with seeds s = 1..S and a test set of videos V, each run gives one score
per video: CCD and CARLA use the peak crash probability before the event; Nexar uses the last-frame
probability (as in the official metric). The statistic is the seed-averaged video-level AP

    m_A(V') = (1/S) sum_s AP(scores_{A,s}[V']),      Delta = m_A(V) - m_B(V)

The 95 % CI and two-sided p-value come from B = 2,000 paired bootstrap resamples V' of the test
videos (stratified by class, the same V' for A and B):
    p = min(1, 2 min(P*(Delta* <= 0), P*(Delta* >= 0))).
p-values are Holm-adjusted within each family of comparisons (E3 vs E2, E4 vs camera, E7).
Writes outputs/<CRASHTWIN_RESULTS>/stats_tests.csv and .md."""
import hashlib
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score

ROOT = Path(os.environ.get("CRASHTWIN_ROOT") or Path(__file__).resolve().parents[3])   # project folder (contains crashtwin/)
EXP = ROOT / "outputs" / os.environ.get("CRASHTWIN_EXP", "experiments")
RES = ROOT / "outputs" / os.environ.get("CRASHTWIN_RESULTS", "results")
FEAT = ROOT / "outputs" / "processed" / "features"
SIM_CACHE = os.environ.get("CRASHTWIN_SIM_CACHE", "sim_full")
B = int(os.environ.get("CRASHTWIN_BOOT", 2000))
TEST_CACHE = {"ccd_test_grouped": "ccd", "nexar_test_public": "nexar", "nexar_test_private": "nexar",
              "sim_test_t05": None, "sim_test_familiar": None}
_cache = {}


def event_stop(cache):
    """clip_id -> number of frames before the event (positives) or the clip length."""
    if cache not in _cache:
        z = np.load(FEAT / f"{cache}.npz")
        meta = pd.read_csv(FEAT / f"{cache}_meta.csv", dtype={"clip_id": str})
        stops = {}
        for cid, tte, m, y in zip(meta.clip_id, z["tte"], z["mask"], z["y"]):
            n = int(m.sum())
            hit = np.where(np.round(tte[:n], 3) <= 0)[0]        # event frame exactly (float32 rounding)
            stops[cid] = (int(hit[0]) if (y == 1 and len(hit)) else n, int(y))
        _cache[cache] = stops
    return _cache[cache]


def run_scores(run, test, cache):
    f = EXP / run / f"pred_{test}.npz"
    if not f.exists():
        return None
    z = np.load(f)
    stops = event_stop(cache)
    rows = []
    for p, cid in zip(z["probs"], z["clip_id"]):
        stop, y = stops[str(cid)]
        s = float(p[max(stop, 1) - 1]) if test.startswith("nexar") else float(np.max(p[:max(stop, 1)]))
        rows.append((str(cid), y, s))
    return pd.DataFrame(rows, columns=["clip_id", "y", "score"]).set_index("clip_id")


def config_matrix(cfg, test, cache):
    """videos x seeds score matrix for one configuration (only seeds with predictions)."""
    cols = {}
    for d in sorted(EXP.glob(f"{cfg}_s*")):
        if d.name[len(cfg):].lstrip("_s").isdigit():
            df = run_scores(d.name, test, cache)
            if df is not None:
                cols[d.name] = df
    if not cols:
        return None, None
    ids = sorted(set.intersection(*(set(df.index) for df in cols.values())))
    y = next(iter(cols.values())).loc[ids, "y"].to_numpy()
    S = np.stack([df.loc[ids, "score"].to_numpy() for df in cols.values()], axis=1)
    return ids, (y, S)


def mean_ap(y, S, idx):
    return float(np.mean([average_precision_score(y[idx], S[idx, j]) for j in range(S.shape[1])]))


def comparison_rng(*key):
    """Own bootstrap stream per comparison (seeded by its names), so adding or removing other comparisons
    never changes a result (2026-11-11: one shared generator made p-values depend on the families run)."""
    return np.random.default_rng(int(hashlib.sha256("|".join(map(str, key)).encode()).hexdigest()[:8], 16))


def compare(a, b, test, rng):
    cache = TEST_CACHE[test] or SIM_CACHE
    ia, A = config_matrix(a, test, cache)
    ib, Bm = config_matrix(b, test, cache)
    if A is None or Bm is None:
        return None
    common = sorted(set(ia) & set(ib))
    pa = {c: i for i, c in enumerate(ia)}
    pb = {c: i for i, c in enumerate(ib)}
    ya, Sa = A[0][[pa[c] for c in common]], A[1][[pa[c] for c in common]]
    Sb = Bm[1][[pb[c] for c in common]]
    allidx = np.arange(len(common))
    d0 = mean_ap(ya, Sa, allidx) - mean_ap(ya, Sb, allidx)
    pos, neg = np.where(ya == 1)[0], np.where(ya == 0)[0]
    ds = []
    for _ in range(B):
        idx = np.r_[rng.choice(pos, len(pos)), rng.choice(neg, len(neg))]
        ds.append(mean_ap(ya, Sa, idx) - mean_ap(ya, Sb, idx))
    ds = np.array(ds)
    p = min(1.0, 2 * min((ds <= 0).mean(), (ds >= 0).mean()))
    return {"A": a, "B": b, "test": test, "videos": len(common), "seeds_A": Sa.shape[1], "seeds_B": Sb.shape[1],
            "AP_A": mean_ap(ya, Sa, allidx), "AP_B": mean_ap(ya, Sb, allidx), "delta": d0,
            "CI95_low": float(np.percentile(ds, 2.5)), "CI95_high": float(np.percentile(ds, 97.5)), "p": p}


def holm(ps):
    order = np.argsort(ps)
    adj = np.empty(len(ps))
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (len(ps) - rank) * ps[i]))
        adj[i] = running
    return adj


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    real_tests = ["nexar_test_public", "nexar_test_private", "ccd_test_grouped"]
    families = {
        "E3 vs E2 (adding CARLA to real data)": [(f"E3_sim+real{f}", f"E2_real{f}", t) for f in (10, 25, 50, 100) for t in real_tests],
        "E1 vs E2 10 % (CARLA only vs scarce real)": [("E1_sim", "E2_real10", t) for t in real_tests],
        "E4 vs camera (sensor fusion, CARLA tests)": [(f"E4_cam+{m}", "E1_sim", t) for m in ("radar", "lidar", "depth", "all")
                                                      for t in ("sim_test_t05", "sim_test_familiar")],
        "E7 calibrated vs default traffic": [(f"E7_calibrated_{k}", f"E7_default_{k}", t) for k in ("sim", "sim+real10")
                                             for t in real_tests],
        "E7c traffic setting vs re-simulation": [(f"E7c_{a}_{k}", f"E7c_{b}_{k}", t)
                                                 for a, b in (("calibrated", "default"), ("rerun", "default"),
                                                              ("calibrated", "rerun"))
                                                 for k in ("sim", "sim+real10") for t in real_tests],
        "E8 proximity features removed": [(a, b, t) for a, b in (("E8_sim_noprox", "E1_sim"), ("E8_real100_noprox", "E2_real100"))
                                          for t in real_tests],
    }
    rows = []
    for fam, comps in families.items():
        res = [r for r in (compare(a, b, t, comparison_rng(a, b, t)) for a, b, t in comps) if r]
        if not res:
            continue
        for r, padj in zip(res, holm(np.array([r["p"] for r in res]))):
            rows.append({"family": fam, **r, "p_holm": padj})
        print(f"{fam}: {len(res)} comparisons", flush=True)
    out = pd.DataFrame(rows)
    RES.mkdir(parents=True, exist_ok=True)
    out.to_csv(RES / "stats_tests.csv", index=False)
    md = []
    for fam, g in out.groupby("family", sort=False):
        md += [f"\n### {fam}", "| A | B | test | AP A | AP B | Δ [95 % CI] | p (Holm) |", "|---|---|---|---|---|---|---|"]
        for r in g.itertuples():
            star = " *" if r.p_holm < 0.05 else ""
            md.append(f"| {r.A} | {r.B} | {r.test} | {r.AP_A:.3f} | {r.AP_B:.3f} | {r.delta:+.3f} "
                      f"[{r.CI95_low:+.3f}, {r.CI95_high:+.3f}] | {r.p_holm:.3f}{star} |")
    md.insert(0, "Video-level AP, seed-averaged; paired bootstrap over test videos (B = 2,000); * = significant at 0.05 after Holm.")
    (RES / "stats_tests.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
