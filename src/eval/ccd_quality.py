"""Do CCD's crash and normal clips differ in recording quality? (the reason recent work gives for excluding CCD)

For every CCD clip: file size (MB per 5-s clip, a proxy for the encoding bitrate), frame size and the mean grey
level (0-255) of every 10th frame. Summaries by class on the whole dataset and on the grouped test split, plus the
AUROC of each statistic used alone as a crash-vs-normal score (0.5: no difference; near 0 or 1: separable),
also per crash type (ego / other vehicles) against the same normal clips.

Model diagnostics on the grouped test split (runs in outputs/<CRASHTWIN_EXP>, seed-averaged video scores):
AUROC under the CCD protocol, on bright clips only (mean grey > 90), and with every clip scored over at most
the median pre-event length of the test positives (removes the longer scoring window of normal clips).
Writes outputs/<CRASHTWIN_RESULTS>/ccd_quality.csv (per clip; reused if present), ccd_quality_summary.csv
and ccd_diagnostics.csv."""
import os
import sys
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

ROOT = Path(os.environ.get("CRASHTWIN_ROOT") or Path(__file__).resolve().parents[3])   # project folder (contains crashtwin/)
EXP = ROOT / "outputs" / os.environ.get("CRASHTWIN_EXP", "experiments")
RES = ROOT / "outputs" / os.environ.get("CRASHTWIN_RESULTS", "results")
FEAT = ROOT / "outputs" / "processed" / "features"
CONFIGS = ("E1_sim", "E2_real10", "E3_sim+real10", "E2_real100", "E3_sim+real100")
BRIGHT = 90.0


def clip_stats(path):
    cap = cv2.VideoCapture(str(path))
    grey, i = [], 0
    while cap.grab():
        if i % 10 == 0:
            ok, frame = cap.retrieve()
            if ok:
                grey.append(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY).mean())
        i += 1
    w, h = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    cap.release()
    return {"mb": Path(path).stat().st_size / 1e6, "width": w, "height": h, "frames": i,
            "grey": float(np.mean(grey)) if grey else np.nan}


def scan(meta):
    rows = []
    for k, r in enumerate(meta.itertuples(), 1):
        rows.append({"clip_id": r.clip_id, "label": r.label, "split_grouped": r.split_grouped, **clip_stats(r.path)})
        if k % 500 == 0:
            print(f"{k}/{len(meta)}", flush=True)
    d = pd.DataFrame(rows)
    d["hd"] = (d.width == 1280) & (d.height == 720)
    d.to_csv(RES / "ccd_quality.csv", index=False)
    return d


def summary(d):
    out = []
    test = d[d.split_grouped == "test"]
    for subset, s in (("all", d), ("test_grouped", test),
                      ("test_grouped_ego", test[(test.label == 0) | test.ego_involved]),
                      ("test_grouped_other", test[(test.label == 0) | ((test.label == 1) & ~test.ego_involved)])):
        for q in ("mb", "grey", "frames"):
            pos, neg = s[s.label == 1][q], s[s.label == 0][q]
            out.append({"subset": subset, "quantity": q, "crash_median": pos.median(), "normal_median": neg.median(),
                        "crash_mean": pos.mean(), "normal_mean": neg.mean(),
                        "auroc_crash_vs_normal": roc_auc_score(s.label, s[q].fillna(s[q].median()))})
        out.append({"subset": subset, "quantity": "hd_fraction", "crash_mean": s[s.label == 1].hd.mean(),
                    "normal_mean": s[s.label == 0].hd.mean()})
    out = pd.DataFrame(out)
    out.to_csv(RES / "ccd_quality_summary.csv", index=False)
    print(out.round(3).to_string(index=False))


def seed_scores(cfg, z, row, limit=None):
    """Seed-averaged peak score per test clip (before the event for crashes), optionally over at most `limit` frames."""
    runs = []
    for f in sorted(EXP.glob(f"{cfg}_s*/pred_ccd_test_grouped.npz")):
        p = np.load(f)
        s = {}
        for probs, cid in zip(p["probs"], p["clip_id"]):
            i = row[cid]
            n = int(z["mask"][i].sum())
            tte = np.round(z["tte"][i][:n], 3)          # event frame exactly (float32 rounding)
            stop = int(np.argmax(tte <= 0)) if (z["y"][i] == 1 and (tte <= 0).any()) else n
            stop = min(stop, limit) if limit else stop
            s[cid] = float(np.max(probs[:max(stop, 1)]))
        runs.append(pd.Series(s))
    return pd.concat(runs, axis=1).mean(axis=1) if runs else None


def diagnostics(d, meta):
    z = np.load(FEAT / "ccd.npz")
    row = {c: i for i, c in enumerate(meta.clip_id)}
    test = d[d.split_grouped == "test"].set_index("clip_id")
    pre = [int(np.argmax(np.round(z["tte"][row[c]], 3) <= 0)) for c in test.index[test.label == 1]]
    limit = int(np.median(pre))
    bright = test.grey > BRIGHT
    out = []
    for cfg in CONFIGS:
        s, s_lim = seed_scores(cfg, z, row), seed_scores(cfg, z, row, limit)
        if s is None:
            continue
        y = test.label.loc[s.index]
        out.append({"config": cfg, "seeds": len(list(EXP.glob(f"{cfg}_s*/pred_ccd_test_grouped.npz"))),
                    "auroc_protocol": roc_auc_score(y, s),
                    "auroc_bright_only": roc_auc_score(y[bright.loc[s.index]], s[bright.loc[s.index]]),
                    "auroc_matched_window": roc_auc_score(y, s_lim.loc[s.index]),
                    "matched_window_frames": limit, "bright_crash": int((bright & (test.label == 1)).sum()),
                    "bright_normal": int((bright & (test.label == 0)).sum())})
    out = pd.DataFrame(out)
    out.to_csv(RES / "ccd_diagnostics.csv", index=False)
    print(out.round(3).to_string(index=False))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    meta = pd.read_csv(FEAT / "ccd_meta.csv", dtype={"clip_id": str})
    RES.mkdir(parents=True, exist_ok=True)
    f = RES / "ccd_quality.csv"
    d = pd.read_csv(f, dtype={"clip_id": str}) if f.exists() and "--rescan" not in sys.argv else scan(meta)
    d = d.drop(columns=[c for c in ("label", "split_grouped") if c in d])         # take both from the current split
    d = d.merge(meta[["clip_id", "label", "split_grouped", "ego_involved"]], on="clip_id")
    d["ego_involved"] = d.ego_involved.astype(str) == "True"
    summary(d)
    diagnostics(d, meta)


if __name__ == "__main__":
    main()
