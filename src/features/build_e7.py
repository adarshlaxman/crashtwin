"""E7 (traffic-calibration ablation): build two matched training sets that differ ONLY in the
background traffic of their normal-driving clips.

  positives P   = every usable crash / near-miss clip of the full run (identical in both sets)
  matched slots S = normal-family slots re-generated with the calibrated Traffic Manager profile
                    whose measured outcome is `normal` in BOTH runs (same slot id => same seed, town,
                    weather, density and split)
  E7-default    = P + full-run clips of S        (CARLA Traffic Manager defaults)
  E7-calibrated = P + calibrated-run clips of S  (traffic calibrated to Accid3nD)

Writes outputs/splits_e7/<name>/index.csv + summary.json and builds the camera-feature caches
sim_e7_default / sim_e7_calibrated (build_cache.py never overwrites an existing cache).

Control (E7c, --rerun): the same slots regenerated once more with the TM defaults measure the
re-simulation noise; the slots must be normal in all three runs, and the sets/caches are named e7c_*
(outputs/splits_e7c, sim_e7c_default / sim_e7c_calibrated / sim_e7c_rerun).

  python build_e7.py --full outputs/sim_v2/full_<ts> --calibrated outputs/sim_v2/calibrated_<ts> [--rerun ...]"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get("CRASHTWIN_ROOT") or HERE.parents[2])   # project folder (contains crashtwin/)
OUT = ROOT / "outputs" / "splits_e7"


def usable(idx):
    return idx[(idx.validation_status != "FAIL") & idx.outcome.isin(["crash", "near_miss", "normal"])]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--full", required=True)
    p.add_argument("--calibrated", required=True)
    p.add_argument("--rerun", default=None, help="E7c: the same slots regenerated with the TM defaults")
    a = p.parse_args()
    full = pd.read_csv(Path(a.full) / "index.csv")
    cal = pd.read_csv(Path(a.calibrated) / "index.csv")
    fu, cu = usable(full), usable(cal)
    pos = fu[fu.outcome.isin(["crash", "near_miss"])]
    runs = {"default": fu, "calibrated": cu}
    if a.rerun:
        rerun = pd.read_csv(Path(a.rerun) / "index.csv")
        runs["rerun"] = usable(rerun)
    slots = sorted(set.intersection(*(set(u[u.outcome == "normal"].slot_id) for u in runs.values())))
    tag = "e7c" if a.rerun else "e7"
    out = ROOT / "outputs" / ("splits_e7c" if a.rerun else "splits_e7")
    sets = {f"{tag}_{k}": pd.concat([pos, u[u.slot_id.isin(slots) & (u.outcome == "normal")]]) for k, u in runs.items()}
    summary = {"matched_slots": len(slots), "positives": int(len(pos)),
               "calibrated_attempts": int(len(cal)),
               "calibrated_outcomes": cal.outcome.value_counts().to_dict(),
               "calibrated_usable_normal": int((cu.outcome == "normal").sum())}
    if a.rerun:
        summary |= {"rerun_attempts": int(len(rerun)), "rerun_outcomes": rerun.outcome.value_counts().to_dict(),
                    "rerun_usable_normal": int((runs["rerun"].outcome == "normal").sum())}
    for name, idx in sets.items():
        d = out / name
        d.mkdir(parents=True, exist_ok=True)
        if not (d / "index.csv").exists():
            idx.to_csv(d / "index.csv", index=False)
        summary[name] = {"clips": int(len(idx)), "normals": int((idx.outcome == "normal").sum())}
    (out / "summary.json").write_text(json.dumps(summary, indent=2, default=int))
    print(json.dumps(summary, indent=2, default=int))
    for name in sets:
        subprocess.run([sys.executable, str(HERE / "build_cache.py"), "--dataset", "sim", "--index",
                        str(out / name / "index.csv"), "--tracks", "sim_full", "--name", f"sim_{name}"], check=True)


if __name__ == "__main__":
    main()
