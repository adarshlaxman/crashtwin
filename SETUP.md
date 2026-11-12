# MetriCrash: set up on any machine (laptop or GPU PC)

**This is the one guide to follow.** The older `GPU_QUICKSTART.md` and `docs/SETUP_NEW_MACHINE.md` remain as detailed references.

**Tested on 12 Nov 2026**, on a fresh clone in a separate folder, following section A:
- 28/28 unit tests pass;
- the paper's 948 numbers and 9 tables rebuild byte-for-byte identical from the results kit.

## 0. Where everything is

| What | Where | Size |
|---|---|---|
| Code, configs, docs, paper (LaTeX + PDF), slides, 12 sample videos | GitHub repo `adarshlaxman/crashtwin` (**private**) | ~60 MB |
| Results kit: all final results, predictions, feature caches, indexes, splits | Same repo, Git LFS: `results_kit/metricrash_results_final2_20261111.zip` | 246 MB |
| Older kit (30 Oct): YOLO tracks, YOLO weights, first checkpoints | Same repo, Git LFS: `results_kit/crashtwin_results_20261030.zip` | 318 MB |
| **All CARLA data**: every run, every clip with all sensors (RGB, depth, LiDAR, radar, IMU/GNSS, ground truth), plus checkpoints of all 125 final models, tracks and logs | Same repo, **release `data-v1`** ("Releases" on the repo page), 37 `.tar` files, upload completed and verified on 12 Nov 2026 (list with checksums: `docs/data_release_manifest.json`) | 60.6 GB |
| Real datasets: CCD, Nexar, Accid3nD | **Not on GitHub** (licences). Download from their sources (section D). | 88 GB |
| CARLA 0.9.15 simulator | Download only if you will generate new clips (section C) | ~20 GB |

The **project folder** is the folder that contains `crashtwin/`. On Windows use a short path such as `C:\CARLA_Project`. Long paths break the PyTorch install (Windows 260-character limit).

## Which setup do you need?

| Level | You can | Needs | Time |
|---|---|---|---|
| **A. Laptop** (any, no GPU) | Read and edit the paper; rebuild numbers, tables, figures and statistics; run unit tests; train the GRU on CPU; use Claude Code | Windows/Linux, Python 3.10, ~3 GB disk | **~20 min** |
| **B. GPU PC** (NVIDIA) | A + YOLO tracking of videos + fast training | NVIDIA GPU, driver R560+ | ~40 min |
| **C. CARLA PC** | B + generate new crash clips | NVIDIA GPU ≥ 8 GB, ~100 GB disk | + 1 h |

---

## A. Laptop setup (Windows; Linux notes in brackets)

**1. Install the tools (10 min, once)**
- **Git for Windows**: https://git-scm.com/download/win. It includes Git LFS; keep the defaults.
  - [Linux: `sudo apt install git git-lfs && git lfs install`]
- **Python 3.10.11**: https://www.python.org/downloads/release/python-31011/ (Windows 64-bit installer). Tick **"Add python.exe to PATH"** and keep **"py launcher"**.
- **VS Code**, optional, with the Claude Code extension.

**2. Get the code and the results kit (2–5 min)**, in PowerShell:
```
mkdir C:\CARLA_Project
cd C:\CARLA_Project
$env:GIT_LFS_SKIP_SMUDGE="1"
git clone https://github.com/adarshlaxman/crashtwin.git crashtwin
cd crashtwin
git lfs pull --include "results_kit/metricrash_results_final2_20261111.zip"
cd ..
```
- The repo is private: a browser window opens; log in as **adarshlaxman**.
- `GIT_LFS_SKIP_SMUDGE` skips the old 318 MB kit, which saves the monthly Git LFS download quota. Fetch it later only if you need YOLO tracks or weights: `git lfs pull` inside `crashtwin`.
- Check: `crashtwin\results_kit\metricrash_results_final2_20261111.zip` must be **~246 MB**, not ~130 bytes.

**3. Unzip the results kit into the project folder (1 min):**
```
tar -xf crashtwin\results_kit\metricrash_results_final2_20261111.zip -C C:\CARLA_Project
```
- [Linux: `unzip crashtwin/results_kit/metricrash_results_final2_20261111.zip -d ~/CARLA_Project`]
- Use PowerShell's `tar`, not Git Bash's `tar`: Git Bash's version cannot read zip files.

**4. Python environment (2–5 min):**
```
py -3.10 -m venv .venv
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -r crashtwin\requirements-laptop.txt
```
- [Linux: `python3.10 -m venv .venv && .venv/bin/python -m pip install -r crashtwin/requirements-laptop.txt`]
- `requirements-laptop.txt` is the light set: PyTorch CPU, no CUDA, no YOLO. On a GPU PC use section B instead.

**5. Check that everything works (1 min):**
```
cd crashtwin\tests ; ..\..\.venv\Scripts\python.exe -m unittest test_core ; cd ..\..
$env:CRASHTWIN_RESULTS="results_final2"
.venv\Scripts\python.exe crashtwin\paper\build_paper.py
git -C crashtwin status --short
```
- The tests must end with `Ran 28 tests ... OK`.
- `build_paper.py` prints `948 macros, tables: [...]`.
- `git status` should list only the three figure PDFs: they are regenerated with a new timestamp, and their content is the same. If `numbers.tex` or a table shows as changed, a result file differs from the final run.

**6. Compile the paper PDF**, choose one:
- **Tectonic** (exactly as used on the lab PC):
  1. Download `tectonic-…-x86_64-pc-windows-msvc.zip` from https://github.com/tectonic-typesetting/tectonic/releases and put `tectonic.exe` in `C:\CARLA_Project\tools\tectonic\`.
  2. Run: `tools\tectonic\tectonic.exe -X compile --keep-logs crashtwin\paper\latex\main.tex`. The first run downloads LaTeX packages (~5 min).
- **Overleaf** (no install): zip the folder `crashtwin\paper\latex`, then in Overleaf choose New Project → Upload Project. pdfLaTeX works: the paper switches engines automatically.
- Either way: **8 pages**. `paper/latex/main.pdf` in git is always the latest build.

**7. Claude Code on the laptop.** Create the link file once, then open `C:\CARLA_Project` in VS Code:
```
Set-Content -Path C:\CARLA_Project\CLAUDE.md -Value "@crashtwin/CLAUDE.md" -Encoding ascii
```
Then tell Claude: **"read CLAUDE.md and continue"**. `crashtwin/CLAUDE.md` holds the rules, the current state and the work plan. The lab PC's Claude memory does not move to the laptop, but CLAUDE.md replaces it.

**Daily work on the laptop:**
- Before you start: `git -C crashtwin pull`.
- When you finish: `git -C crashtwin add …`, `git commit`, `git push`.
- Never commit data or tokens, and keep the repo private.

---

## Getting the CARLA data back (any machine, optional)

The 60.6 GB of CARLA data (59,793 files) are in the release `data-v1` as 37 tar files, each under 1.8 GB. A file `manifest.json` holds each file's SHA-256 checksum.

| Part names | Content | Size |
|---|---|---|
| `outputs_other_p01.tar` | Checkpoints of all final models, YOLO tracks, features, all results and logs, YOLO weights | 1.3 GB |
| `sim_full_20261029_182453_p01`–`p25` | **The paper's dataset**: full run, 2,815 clips | 43.5 GB |
| `sim_calibrated_20261111_175507_p01`–`p02`, `sim_rerun_20261111_194028_p01`–`p02` | E7 / E7c regenerated clips | 5.8 GB |
| `sim_pilot_…`, `sim_calibrated_20261111_154822_…`, `sim_small_runs_p01` | Pilot, superseded confounded E7 run, smoke tests | 9.9 GB |

From the project folder, after section A:
```
.venv\Scripts\python.exe crashtwin\scripts\data_release.py status
.venv\Scripts\python.exe crashtwin\scripts\data_release.py download --only "outputs_other_*"
.venv\Scripts\python.exe crashtwin\scripts\data_release.py extract  --only "outputs_other_*"
```
- `--only` takes a pattern: for example `"sim_full_*"` for the paper's dataset. Leave it out to get everything.
- `download` saves into `C:\CARLA_Project\_release\` and checks each file's SHA-256. If it stops, run the same command again: finished files are skipped.
- `extract` unpacks into the project folder (`outputs\sim_v2\…`, `outputs\experiments_final2\…`) and **never overwrites** existing files.
- Login: the script uses the same GitHub login as `git` (or a token in `GITHUB_TOKEN`).
- **Disk:** everything needs ~61 GB for the tars plus ~61 GB unpacked. After a part is extracted, you may delete its tar from `_release\` to save space.
- **Time:** about 1–2 h for everything on a fast connection. The `outputs_other` part alone takes a few minutes.
- Alternative without Python: the repo page → Releases → `data-v1` → download files by hand, then `tar -xf <file>.tar -C C:\CARLA_Project`.

---

## B. GPU PC (NVIDIA): tracking and fast training

1. Do A.1–A.3. Then use the **full** environment (PyTorch CUDA 12.6, YOLO; it also downloads and checks the YOLO weights):
   ```
   powershell -ExecutionPolicy Bypass -File C:\CARLA_Project\crashtwin\scripts\setup_env.ps1
   ```
   [Linux: `bash ~/CARLA_Project/crashtwin/scripts/setup_env.sh`]
2. Check the GPU:
   ```
   nvidia-smi
   .venv\Scripts\python.exe crashtwin\scripts\check_env.py
   ```
   `check_env.py` must print "CUDA available: True".
3. Long jobs run **detached and resumable**: `.venv\Scripts\python.exe crashtwin\scripts\pipeline.py status`, then `... launch <job>`. The commands are in `CLAUDE.md` section 6.
4. Tracking new videos needs the real datasets (section D) or the CARLA clips (data release).

## C. CARLA PC: generate new clips

1. Do B. Download **CARLA 0.9.15** for Windows or Linux from https://github.com/carla-simulator/carla/releases/tag/0.9.15 and unzip it, for example to `C:\CARLA_0.9.15`.
2. Point the project at it: `setx CARLA_ROOT C:\CARLA_0.9.15\WindowsNoEditor`, then open a new terminal.
3. Always generate with `--supervise` (it survives CARLA crashes), for example:
   `.venv\Scripts\python.exe crashtwin\src\generator\run.py --supervise ...`. See `CLAUDE.md` section 6 and the pitfalls below.
4. Use **Town03, never Town03_Opt** (its Traffic Manager file is broken in 0.9.15).
5. To regenerate slots that pair with an earlier run, use `--match-run <run> [--match-outcome normal]`.
6. The storage cap is 46 GB per run; always keep ≥ 30 GB free.

## D. Real datasets (only to re-track or retrain from video)

| Dataset | Source | Put in |
|---|---|---|
| CCD (Car Crash Dataset) | https://github.com/Cogito2012/CarCrashDataset (Google Drive links there) | `datasets/real_ccd/` |
| Nexar collision prediction | https://huggingface.co/datasets/nexar-ai/nexar_collision_prediction (gated: accept the licence, then `hf auth login` with a **new** token) | `datasets/real_nexar/` |
| TUMTraf-Accid3nD (E5 only) | https://mediatum.ub.tum.de/node?id=1796514 | `datasets/real_accid3nd/zips/` |

The folder layouts are in `docs/SETUP_NEW_MACHINE.md` section 4. Keep `outputs/index/*.csv` from the results kit: those files hold the source-grouped CCD split and the Nexar partitions.

---

## Problems and fixes

| Problem | Fix |
|---|---|
| Clone asks for a login | The repo is private: log in as `adarshlaxman` in the browser window |
| Kit zip is ~130 bytes | Git LFS did not download it: `git lfs pull --include "results_kit/metricrash_results_final2_20261111.zip"` inside `crashtwin` |
| `tar: This does not look like a tar archive` when unzipping the kit | You used Git Bash. Use PowerShell (Windows `tar`), or `unzip` on Linux |
| pip: `No such file or directory ... torch\include\...` or "Long Path support" | The project path is too long. Use `C:\CARLA_Project`, or enable Windows long paths (admin PowerShell: `New-ItemProperty -Path HKLM:\SYSTEM\CurrentControlSet\Control\FileSystem -Name LongPathsEnabled -Value 1 -PropertyType DWORD -Force`) |
| `py -3.10` not found | Install Python 3.10.11 with the "py launcher" ticked |
| `check_env` says CUDA False (GPU PC) | Update the NVIDIA driver (R560+), then run `setup_env` again |
| Push fails with "You must have push access to verify locks" (PC with several GitHub logins) | `git config --local credential.https://github.com.username adarshlaxman` and `git config --local lfs.https://github.com/adarshlaxman/crashtwin.git/info/lfs.access basic` |
| `data_release.py`: "No GitHub login found" | Run `git -C crashtwin pull` once (it logs you in), or set `GITHUB_TOKEN` to a token with `repo` scope |
| Training ends with exit code 0xC0000409 (Windows) after writing `metrics.json` | Harmless: CUDA teardown. The run is complete |
| Git LFS "bandwidth exceeded" | Free accounts have a monthly LFS download quota. Clone with `GIT_LFS_SKIP_SMUDGE=1` as in A.2, or wait for the next month. Release files (`data-v1`) are not affected |

## Rules that still apply (full list in `CLAUDE.md` section 2)

- Keep the repo **private** until the paper is published.
  - Any shared copy of a results kit must include `results_kit/NEXAR_LICENSE.txt`.
  - See `docs/NEXAR_LICENCE_REVIEW.md`.
- Never delete or overwrite results; new results go into new folders.
- Every paper number comes from `build_paper.py`; never type numbers by hand.
- Town05 is test-only. Never split by frame. Labels are measured, never taken from the scenario's intent.
