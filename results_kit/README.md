# Results kits (Git LFS)

**`metricrash_results_final2_20261111.zip` (246 MB) is the final kit**: everything needed to rebuild the MetriCrash
paper, its statistics and the slide deck without retraining or regenerating. It holds `outputs/results_final2`,
the 125 final runs of `outputs/experiments_final2` (metrics, configs and predictions; no checkpoints), the feature
caches used by them, `outputs/index`, the split folders, the metadata of the four generator runs (no clips) and the
Accid3nD traffic reference. Made by `scripts/make_results_kit.py`.

`crashtwin_results_20261030.zip` (318 MB) is the earlier 2-seed state of 30 Oct 2026 (superseded results, plus
tracks, checkpoints and the YOLO11s weights). Unzip it first if you also need those, then the final kit.

Unzip inside the project folder (the folder that contains `crashtwin/`):

```
tar -xf crashtwin\results_kit\metricrash_results_final2_20261111.zip -C C:\CARLA_Project      # Windows
unzip crashtwin/results_kit/metricrash_results_final2_20261111.zip -d ~/CARLA_Project          # Linux
```

Then rebuild the paper: `CRASHTWIN_RESULTS=results_final2 python crashtwin/paper/build_paper.py` and compile
`crashtwin/paper/latex/main.tex` with Tectonic (see `CLAUDE.md`). Git for Windows includes Git LFS; on Linux run
`sudo apt install git-lfs && git lfs install` before cloning.

**Third-party data notice (Nexar).**
- Both kits contain features, labels and predictions derived from the Nexar Collision Dataset, which is used under the Nexar Open Data License. The licence is copied verbatim in `NEXAR_LICENSE.txt` next to this file.
- Any copy of a kit given to someone else must include `NEXAR_LICENSE.txt` and the attribution: Moura, Daniel C., and Zvitia, Orly. "Nexar Collison Dataset." Hugging Face, 2025, https://huggingface.co/datasets/nexar-ai/nexar_collision_prediction.
- Kits built later by `scripts/make_results_kit.py` include the licence file automatically.
- The licence review is in `docs/NEXAR_LICENCE_REVIEW.md`.

**Keep this repository private.** Both kits contain features and predictions derived from the Nexar dataset
(licence under supervisor review); the 30 Oct kit also holds the AGPL-3.0 YOLO11s weights.
