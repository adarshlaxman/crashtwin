"""Why does CARLA-only training rank CCD's normal clips above its crashes? Proximity cues per test set.

For every test clip, the mean over the scored part of the clip (CCD and CARLA: frames before the event,
negatives whole clip; Nexar: the last second, since its official metric scores the last frame) of five
camera features: number of tracks, area and bottom edge y2 of the top-ranked track (large / low = near),
largest expansion rate and the ego-motion proxy. For each cue: its AUROC as a crash score on its own
(> 0.5: crashes show more of it), and, on CCD, the Spearman correlation between the cue and the
seed-averaged peak score of each model on the normal clips.
Writes outputs/<CRASHTWIN_RESULTS>/cue_analysis.csv (cue AUROCs) and cue_model_corr.csv."""
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score

ROOT = Path(os.environ.get("CRASHTWIN_ROOT") or Path(__file__).resolve().parents[3])   # project folder (contains crashtwin/)
EXP = ROOT / "outputs" / os.environ.get("CRASHTWIN_EXP", "experiments")
RES = ROOT / "outputs" / os.environ.get("CRASHTWIN_RESULTS", "results")
FEAT = ROOT / "outputs" / "processed" / "features"
SIM_CACHE = os.environ.get("CRASHTWIN_SIM_CACHE", "sim_full")
CUES = {"n_tracks": 80, "top_area": 5, "top_y2": 2, "max_expansion": 82, "ego_flow": 81}
TESTS = (("ccd", "ccd", ["test"], None), ("nexar", "nexar", ["test_public", "test_private"], 10),
         ("carla", SIM_CACHE, ["test_familiar", "test_t05"], None))
MODELS = ("E1_sim", "E2_real10", "E3_sim+real10", "E2_real100", "E8_sim_noprox", "E8_real100_noprox")


def scored_part(X, mask, tte, y, last=None):
    """Frames scored per clip: before the event (positives) or all (negatives); optionally the last `last`."""
    out = []
    for x, m, t, yy in zip(X, mask, tte, y):
        n = int(m.sum())
        t = np.round(t[:n], 3)
        stop = int(np.argmax(t <= 0)) if (yy == 1 and (t <= 0).any()) else n
        x = x[:max(stop, 1)]
        out.append(x[-last:] if last else x)
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    rows, ccd_cues = [], None
    for name, cache, splits, last in TESTS:
        z = np.load(FEAT / f"{cache}.npz")
        meta = pd.read_csv(FEAT / f"{cache}_meta.csv", dtype={"clip_id": str})
        idx = np.where(meta.split.isin(splits))[0]
        X, mask, tte, y = z["X"][idx], z["mask"][idx], z["tte"][idx], z["y"][idx]
        parts = scored_part(X, mask, tte, y, last)
        cues = pd.DataFrame([{k: float(p[:, j].mean()) for k, j in CUES.items()} for p in parts])
        cues["clip_id"], cues["y"] = meta.clip_id.to_numpy()[idx], y
        for k in CUES:
            rows.append({"test": name, "cue": k, "crash_mean": cues[cues.y == 1][k].mean(),
                         "normal_mean": cues[cues.y == 0][k].mean(), "auroc_as_crash_score": roc_auc_score(cues.y, cues[k])})
        if name == "ccd":
            ccd_cues = cues.set_index("clip_id")
    RES.mkdir(parents=True, exist_ok=True)
    out = pd.DataFrame(rows)
    out.to_csv(RES / "cue_analysis.csv", index=False)
    print(out.round(3).to_string(index=False))

    z = np.load(FEAT / "ccd.npz")
    zmask, ztte, zy = z["mask"], z["tte"], z["y"]
    meta = pd.read_csv(FEAT / "ccd_meta.csv", dtype={"clip_id": str})
    row = {c: i for i, c in enumerate(meta.clip_id)}
    corr = []
    for cfg in MODELS:
        seeds = []
        for f in sorted(EXP.glob(f"{cfg}_s*/pred_ccd_test_grouped.npz")):
            p = np.load(f)
            ii = [row[c] for c in p["clip_id"]]
            parts = scored_part(p["probs"], zmask[ii], ztte[ii], zy[ii])
            seeds.append(pd.Series([float(q.max()) for q in parts], index=p["clip_id"]))
        if not seeds:
            continue
        s = pd.concat(seeds, axis=1).mean(axis=1)
        neg = ccd_cues[ccd_cues.y == 0]
        for k in CUES:
            corr.append({"config": cfg, "cue": k, "spearman_on_ccd_normals": spearmanr(s.loc[neg.index], neg[k]).correlation})
    corr = pd.DataFrame(corr)
    corr.to_csv(RES / "cue_model_corr.csv", index=False)
    print(corr.pivot(index="config", columns="cue", values="spearman_on_ccd_normals").round(2).to_string())


if __name__ == "__main__":
    main()
