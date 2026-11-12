"""Lean results kit of the final run (11 Nov 2026) for the private repo (Git LFS): everything needed to rebuild the
paper, the statistics and the deck on another machine without retraining or regenerating, and nothing else.

  included : outputs/results_final2, experiments_final2 (metrics.json, config.json, pred_*.npz; no checkpoints),
             the feature caches used by the final runs, outputs/index, the split folders, the metadata of the four
             generator runs (index.csv, run_config.json, run_log.jsonl; no clips) and the Accid3nD traffic reference
  excluded : raw clips, datasets, model checkpoints, superseded runs (experiments, experiments_final, results_final)

  python crashtwin/scripts/make_results_kit.py      ->  crashtwin/results_kit/metricrash_results_final2_20261111.zip
The kit holds features and predictions derived from Nexar and CCD: keep the repository PRIVATE."""
import os
import zipfile
from pathlib import Path

ROOT = Path(os.environ.get("CRASHTWIN_ROOT") or Path(__file__).resolve().parents[2])
OUT = ROOT / "outputs"
KIT = ROOT / "crashtwin" / "results_kit" / "metricrash_results_final2_20261111.zip"
CACHES = ("ccd", "nexar", "sim_full_v2", "sim_e7_default", "sim_e7_calibrated",
          "sim_e7c_default", "sim_e7c_calibrated", "sim_e7c_rerun")
RUNS = ("full_20261029_182453", "calibrated_20261111_154822", "calibrated_20261111_175507", "rerun_20261111_194028")


def files():
    yield from (p for p in (OUT / "results_final2").rglob("*") if p.is_file())
    for run in sorted((OUT / "experiments_final2").iterdir()):
        for p in sorted(run.iterdir()):
            if p.name in ("metrics.json", "config.json") or (p.name.startswith("pred_") and p.suffix == ".npz"):
                yield p
    for c in CACHES:
        yield from (OUT / "processed" / "features" / f"{c}{ext}" for ext in (".npz", "_meta.csv"))
    for d in ("index", "splits", "splits_e7", "splits_e7c"):
        yield from (p for p in (OUT / d).rglob("*") if p.is_file())
    for r in RUNS:
        yield from (OUT / "sim_v2" / r / n for n in ("index.csv", "run_config.json", "run_log.jsonl"))
    yield OUT / "results" / "e5_accid3nd_traffic.csv"
    yield ROOT / "crashtwin" / "results_kit" / "NEXAR_LICENSE.txt"   # Nexar licence: redistributions keep the notice


def main():
    if KIT.exists():
        raise SystemExit(f"{KIT} exists: never overwritten")
    KIT.parent.mkdir(parents=True, exist_ok=True)
    n = size = 0
    with zipfile.ZipFile(KIT, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for p in files():
            if not p.exists():
                print("missing (skipped):", p)
                continue
            z.write(p, p.relative_to(ROOT).as_posix())
            n, size = n + 1, size + p.stat().st_size
    print(f"{KIT.name}: {n} files, {size / 1e6:.0f} MB raw, {KIT.stat().st_size / 1e6:.0f} MB zipped")


if __name__ == "__main__":
    main()
