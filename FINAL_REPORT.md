# MetriCrash: final project report (all details + questions and answers)

**MetriCrash: Measured-Outcome CARLA Crash Synthesis and Matched-Fraction Sim-to-Real Transfer for Dashcam
Accident Anticipation**

Adarsh L · CAVE Labs, PES University · 12 November 2026
Code folder and private repo: `crashtwin` (github.com/adarshlaxman/crashtwin)

This file brings the project's documents together in one place: the plan, architecture, dataset schema,
labels, validation, pilot, incident log, results, project report and the sample videos. The separate
documents are still in `docs/` for the full design detail.

**Every number here was read from a result or data file.**
- The final results are in `outputs/results_final2`.
- The dataset numbers come from `outputs/processed/features/sim_full_v2_meta.csv` and the full run's `run_log.jsonl`.
- Older result folders (`outputs/results`, `outputs/results_final`) are superseded. Do not use them.

---

## Contents
1. [Summary in one page](#1-summary-in-one-page)
2. [Problem statement and research questions](#2-problem-statement-and-research-questions)
3. [Key terms](#3-key-terms)
4. [System architecture](#4-system-architecture)
5. [The CARLA generator and environment](#5-the-carla-generator-and-environment)
6. [Measured labels](#6-measured-labels)
7. [Validation of every clip](#7-validation-of-every-clip)
8. [The generated dataset in numbers](#8-the-generated-dataset-in-numbers)
9. [Real datasets](#9-real-datasets)
10. [Perception and features](#10-perception-and-features)
11. [Model and training](#11-model-and-training)
12. [Evaluation and statistics](#12-evaluation-and-statistics)
13. [Experiments](#13-experiments)
14. [Results](#14-results)
15. [Conclusions](#15-conclusions)
16. [Problems found and fixed](#16-problems-found-and-fixed)
17. [Limitations](#17-limitations)
18. [Novelty and prior work](#18-novelty-and-prior-work)
19. [Deliverables and repository](#19-deliverables-and-repository)
20. [How to reproduce](#20-how-to-reproduce)
21. [Timeline](#21-timeline)
22. [Pending steps](#22-pending-steps)
23. [Questions and answers](#23-questions-and-answers)

---

## 1. Summary in one page

**What we built.**
- A crash-video generator in the CARLA driving simulator. Every clip is labelled by **what actually happened** in the simulation (crash, near-miss or normal), not by what the scenario intended.
- A controlled experiment testing whether these simulated crashes help an AI warn **before** real dashcam crashes.

**How.**
- CARLA 0.9.15 produced 2,001 usable 10-second clips: 857 crashes, 283 near-misses and 861 normal drives. Every clip has all sensors.
- Simulated and real videos (Nexar, CCD) go through the same frozen object tracker (YOLO11s + ByteTrack). This gives 83 camera features per frame.
- A small causal GRU outputs a crash probability for every frame.
- We trained 125 models (5 seeds each). Only the training data differ between them: CARLA only, real only, or CARLA + real, at 10, 25, 50 and 100 % of the real data.

**Headline results** (mean over 5 seeds; chance level on CCD is AP 0.32):

| Training data | Nexar public mAP | Nexar private mAP | CCD AP |
|---|---|---|---|
| CARLA only (E1) | 0.622 | 0.628 | 0.242 (below chance) |
| Real 10 % (E2) | 0.608 | 0.539 | 0.657 |
| CARLA + real 10 % (E3) | 0.625 | 0.595 | 0.515 |
| Real 100 % (E2) | 0.700 | 0.700 | **0.884** |
| CARLA + real 100 % (E3) | **0.717** | 0.698 | 0.849 |

**Findings.**
1. On **Nexar**, CARLA-only training is as good as or better than training on 10 % of the real data. On the private test set it scores +0.092 AP over real 10 % (p = 0.004).
2. On **CCD**, CARLA-only training is **below chance**. Adding CARLA to real data **lowers** CCD AP at every amount of real data, by 0.035 to 0.142 (all significant).
3. **Why:** simple "proximity" cues behave differently across datasets. Many objects, and large, near objects, mark crashes in CARLA and on Nexar, but mark **normal** clips on CCD. Removing these cues (E8) raises CARLA-only CCD AP from 0.242 to 0.345 and lowers Nexar.
4. **Sensors** (in simulation only): on the held-out town, AP rises from 0.811 with the camera to 0.972 with radar, LiDAR and depth. This is an upper bound with ideal sensors.
5. **Traffic calibration** of CARLA barely changes its traffic (fit J 1.03 → 0.97). Re-simulating the same clips with unchanged settings moves the results about as much as calibration does, so calibration has no consistent effect.
6. **Measured labels matter:** 41 % of the clips (820 of 2,001) did not end as the scenario intended.

---

## 2. Problem statement and research questions

**Problem.**
- Crash anticipation means warning a driver or an automated car *before* an impact.
- The public benchmarks are small and camera-only, and people labelled them by hand: DAD, CCD (1,500 crash clips) and Nexar (1,500 training videos).
- Driving datasets with radar and LiDAR contain almost no crashes. Real 3D-labelled crash recordings are very rare (Accid3nD, roadside cameras).
- A simulator can stage any number of crashes with every sensor. Earlier studies trained on game or simulator video and tested on real video. But each study changed the model, the inputs, the labels and the benchmark at the same time.
- So it is unclear **how much real data a simulator can replace, and why transfer fails when it does.** The Nexar team even argues that only genuine traffic data are useful.

**Research questions.**

| RQ | Question | Experiments |
|---|---|---|
| RQ1 | Can CARLA crashes replace or complement real dashcam data? | E1, E2, E3 |
| RQ2 | How much do radar, LiDAR and depth add over the camera? | E4 |
| RQ3 | How realistic is CARLA's traffic, and does calibrating it help transfer? | E5, E7, E7c |
| RQ4 | Do light, weather and scene change the picture? | E6 |
| Added | Why does CARLA fail on CCD? | crash-type analysis, proximity cues, E8 |

**Original objectives** (PLAN.md): O1 a generator; O2 one common format for real and simulated data; O3 a crash predictor; O4–O7 answers to the RQs; O8 a publishable paper. All were met. One change: E5 became a traffic-realism comparison, because the Accid3nD release contains no usable crash events (section 16).

---

## 3. Key terms

| Term | Meaning |
|---|---|
| Crash anticipation | Predicting a crash before it happens, frame by frame, from video seen so far (causal) |
| Sim-to-real | Training on simulated data and testing on real data |
| CARLA | Open-source driving simulator on Unreal Engine 4 (version 0.9.15 here) |
| Traffic Manager (TM) | CARLA's built-in autopilot for background traffic |
| Slot | One planned clip: scenario family + town + weather + traffic density |
| Attempt | One try at a slot, with its own random seed |
| Ego car | The car carrying the camera and sensors |
| VRU | Vulnerable road user: pedestrian or cyclist |
| Footprint gap | Shortest ground-plane distance between two vehicles' boxes |
| TTC | Time to collision if both keep their current velocity |
| Near-miss | No contact, but the same road user came within 1.5 m of the ego footprint with TTC ≤ 1.5 s |
| AP | Average precision (area under the precision–recall curve); higher is better |
| mAP (Nexar) | Nexar's official score: AP averaged over three groups of clips ending 0.5, 1.0 and 1.5 s before the event |
| mTTA / warning time | How many seconds before the crash the model first raises an alarm |
| FA/min | False alarms per minute of normal driving at the chosen threshold |
| AUROC | Probability that a random crash clip scores above a random normal clip (0.5 = chance) |
| Bootstrap, Holm | Resampling test for differences; correction for testing many differences at once |
| Usable clip | No validation check failed and the measured outcome is crash, near-miss or normal |

---

## 4. System architecture

### 4.1 Data flow (as built)

```
 ┌──────────────── SIMULATION: CARLA 0.9.15 server (Unreal Engine 4, GPU), synchronous 10 Hz ─────────────────┐
 │ generator/run.py --supervise   slots → seeds → attempts; resume; storage guard (46 GB per run, 30 GB free)  │
 │   world.py      town, weather (8), background traffic (3 densities), lights at night                          │
 │   scenarios/    13 families: C1–C5 crash, N1–N4 near-miss, R1–R4 normal (set-up + triggers only)              │
 │   rig.py        RGB, depth, LiDAR, radar, IMU, GNSS, collision (+ instance camera for 2D boxes)               │
 │   recorder.py   ring buffer → 10 s window (event at frame 60–90) → raw files                                 │
 │   labels.py     MEASURED outcome from the collision sensor + ground truth (rule v1)                           │
 └───────────────────────────────────────────────┬─────────────────────────────────────────────────────────────┘
                                                 ▼
          validation/validate_clip.py  23 checks → validation.json (PASS / WARN / FAIL); clip never edited
                                                 ▼
          outputs/sim_v2/<run>/clips/<clip_id>/   rgb.mp4 · depth.npz · lidar.npz · radar.npz · ego · actors ·
                                                  collisions · frames · labels.json · meta.json · validation.json
                                                 │
 REAL DATA (read-only): CCD, Nexar, Accid3nD ────┤   real/build_indexes.py → source-grouped CCD split, Nexar partitions
                                                 ▼
          features/track_videos.py     YOLO11s + ByteTrack, frozen, 10 Hz: SAME for simulated and real video
          features/camera_features.py  83 camera features per frame (+ 8 sensor features, CARLA only, E4)
          features/build_cache.py      npz caches [clips, frames, features] (never overwritten)
                                                 ▼
          models/train.py   causal 2-layer GRU → crash probability per frame (E1–E8, 5 seeds each)
                                                 ▼
          eval/metrics.py · stats_tests.py · cue_analysis.py · ccd_ego_analysis.py · e5_kinematics.py · …
                                                 ▼
          outputs/experiments_final2 (runs) → outputs/results_final2 (tables, stats)
                                                 ▼
          paper/build_paper.py → numbers.tex (every number a macro) + tables + figures → paper/latex/main.pdf
```

**Design rules built into the architecture.**
- The simulator and the machine-learning side share only files. The ML code never imports generator code.
- Simulated and real videos get **identical camera-only inputs**, so no simulator ground truth reaches a model that is tested on real video.
- Raw clips are never edited after writing, and nothing is overwritten. New results always go to new folders.
- Every long job is detached and resumable: the generator under `--supervise`, training with per-epoch checkpoints, and experiment runs that skip finished work.

### 4.2 Components

| Component | File(s) | Job |
|---|---|---|
| Run controller | `src/generator/run.py` | Expand the scenario matrix into slots, seed each attempt, resume, enforce the storage cap, log every attempt, `--match-run` for paired regeneration |
| World | `src/generator/world.py` | Load the town, synchronous mode, weather from full parameters, background traffic, vehicle lights at night |
| Scenarios | `src/generator/scenarios/{base,crash,near_miss,normal}.py` | Deterministic set-up and triggers for each family; they report the intended outcome only |
| Sensor rig | `src/generator/rig.py` | Spawn sensors; each tick, wait until every stream has delivered the current world frame |
| Recorder | `src/generator/recorder.py` | Ring buffer; cut the 10 s window; write raw files; refuse to overwrite |
| Labeller | `src/generator/labels.py` | Measured outcome (section 6) |
| Validator | `src/validation/validate_clip.py`, `run_report.py`, `audit_clip.py` | Per-clip checks, run reports, visual audit sheets |
| Real-data indexes | `src/real/build_indexes.py` | CCD (source-grouped split, normal triples grouped) and Nexar (official partitions) |
| Tracking | `src/features/track_videos.py` | YOLO11s + ByteTrack at 10 Hz (NVIDIA GPU) |
| Features | `src/features/camera_features.py`, `build_cache.py` | 83 + 8 features; caches |
| Model | `src/models/train.py` | CrashGRU, anticipation loss, fractions, `--drop-features` |
| Evaluation | `src/eval/metrics.py`, `stats_tests.py`, `aggregate.py`, `e5_kinematics.py`, `e6_breakdown.py`, `traffic_calibration.py`, `ccd_ego_analysis.py`, `ccd_quality.py`, `cue_analysis.py` | Metrics, bootstrap tests, tables, analyses |
| Orchestration | `scripts/pipeline.py`, `scripts/final_run2.py` | Detached, resumable jobs; the corrected final run |
| Paper | `paper/build_paper.py`, `paper/make_figures.py`, `paper/latex/` | Macros, tables, vector figures, IEEE paper |

### 4.3 Technology and hardware

| Item | Version |
|---|---|
| Simulator | CARLA 0.9.15 (Unreal Engine 4), Python client 0.9.15 |
| Language | Python 3.10.11 |
| Deep learning | PyTorch 2.14.1 + CUDA 12.6 |
| Detection and tracking | Ultralytics 8.4.192 (YOLO11s, COCO weights, frozen) + ByteTrack |
| Data | pandas, NumPy, pyarrow (Parquet), OpenCV |
| Paper | LaTeX (IEEEtran) compiled with Tectonic |
| Hardware | Windows 11 lab PC, NVIDIA RTX 4500 Ada (24 GB) |

---

## 5. The CARLA generator and environment

### 5.1 Simulation settings
- Synchronous mode, one step = 0.1 s (10 Hz), physics sub-steps of 0.01 s (at most 10).
- At every step the sensor rig waits (10 s timeout) until **every** sensor has delivered the current frame. A missing frame aborts the attempt; frames are never invented.
- Seed of each attempt: `seed = SHA256(matrix version ‖ slot ‖ attempt) mod 2^31`. It seeds Python, NumPy and the Traffic Manager.

### 5.2 Towns
Usable clips per town:

| Town | Road type | Usable clips | Role |
|---|---|---|---|
| Town01_Opt | small town, T-junctions, single lanes | 272 | train / val / test |
| Town02_Opt | small town, narrow streets | 225 | train / val / test |
| Town03 | city: multi-lane roads, roundabout, junctions | 435 | train / val / test |
| Town04_Opt | highway loop with a small town | 285 | train / val / test |
| Town10HD_Opt | dense downtown, high-detail map | 403 | train / val / test |
| Town05_Opt | grid city with multi-lane roads | 381 | **held out: test only** |

Town03 is used instead of Town03_Opt, because CARLA 0.9.15 ships a broken Traffic Manager file for Town03_Opt.

### 5.3 Weather and light
There are eight settings (usable clips in brackets):
- clear_noon (245), cloudy_noon (260), wet_noon (262), hard_rain_noon (259);
- fog_noon (235), which uses our own fog settings: density 45, distance 5, falloff 1.5;
- clear_sunset (243);
- clear_night (242) and rain_night (255), with vehicle headlights on.

### 5.4 Background traffic (CARLA Traffic Manager)

| Density | Vehicles | Pedestrians |
|---|---|---|
| low | 20 | 10 |
| medium | 40 | 30 |
| high | 70 | 50 |

The vehicle mix is car 62 %, motorcycle 12 %, van 10 %, bicycle 8 %, truck 6 % and bus 2 %.

### 5.5 Scenario families (13)

| Family | What is set up |
|---|---|
| C1 rear-end | Ego drives into a slower or braking car ahead |
| C2 cut-in | A car cuts into the ego lane too close |
| C3 junction | A crossing car enters a junction at the ego's arrival time |
| C4 VRU crossing | A pedestrian or cyclist crosses in front of the ego (closed-loop arrival timing) |
| C5 single vehicle | Ego leaves its path into a slender pole |
| N1–N4 | The same conflicts as C1–C4, but the ego brakes hard: rear-end avoided, cut-in avoided, junction conflict, VRU conflict |
| R1 car following | Normal following |
| R2 junction approach | Normal junction approach |
| R3 lane change | Normal lane change |
| R4 VRU nearby | A pedestrian or cyclist nearby, no conflict |

The scenarios only set the situation up and trigger it. **The outcome is not forced and is measured afterwards** (section 6).

### 5.6 Sensor rig (mounts relative to the ego bounding box)

| Sensor | Settings |
|---|---|
| RGB camera | 1280×720, 90° field of view, 0.3 m ahead of the box centre and 0.15 m above the roof (part of the bonnet is visible); fx = fy = 640 px |
| Instance segmentation | Same as RGB; used only to compute 2D boxes and visibility, not stored |
| Depth camera | 640×360, 90° field of view, same mount; stored in centimetres (uint16) |
| LiDAR | 32 channels, 70 m range, 100,000 points/s, 10 Hz rotation, +10°/−30° vertical field of view, 0.3 m above the roof |
| Radar | 30° × 10° field of view, 100 m range, 1,500 points/s, at the front bumper (0.7 m high) |
| IMU, GNSS | Every step, noise off |
| Collision sensor | Event-based; **the only thing that decides "crash"** |

### 5.7 Clip format (one folder per clip)

| File | Content |
|---|---|
| `rgb.mp4` | 100 frames, 1280×720, 10 fps (10 s) |
| `frames.parquet` | World frame and simulation time of every stream for every frame (synchronisation proof) |
| `depth.npz` | Depth in cm, [100, 360, 640] |
| `lidar.npz`, `radar.npz` | Points or detections per frame, with offsets |
| `ego.parquet` | Pose, velocity, speed, IMU, GNSS and controls per frame |
| `actors.parquet` | Every road user within 50 m: pose, velocity, 3D box, 2D image box, visibility, gap, TTC |
| `collisions.parquet` | Every collision event (partner, impulse, intensity) |
| `labels.json` | Measured outcome, event frame and time, partner, min gap, min TTC, rule version |
| `meta.json` | Family, slot, attempt, seed, intended outcome, scenario parameters, full weather, versions, git commit and file hashes |
| `validation.json` | PASS/WARN/FAIL and the result of every check |
| `sensors_summary.parquet` | Derived radar, LiDAR and depth summaries (for E4) |

- In crash and near-miss clips the event happens between frames 60 and 90 (6–9 s). At least 6 s of driving comes before it, and the frames after the event are kept.
- A clip takes 15.3 MB (median) and about 11 s of computer time (median wall time per clip).

### 5.8 Robustness
- `--supervise` restarts the generator after native CARLA client aborts (Windows exit code 0xC0000409) and resumes the same run folder.
- A watchdog stops a hung client (no log line for 6 minutes) so that the supervisor can resume.
- The storage guard stops a run cleanly at its cap (46 GB per run, at least 30 GB free on the drive).
- Every attempt is logged in `run_log.jsonl` with its result (accepted, spill-over, invalid, no event, error).
- `--match-run <run> [--match-outcome normal]` regenerates slots with exactly the town, weather and density of a reference run. Paired experiments (E7) need it.

---

## 6. Measured labels

The scenario family records the **intent**; the outcome is **measured** from the collision sensor and the ground truth after recording. The two fields are kept separately.

**Quantities** (every road user within 50 m, every frame):
- **Footprint gap** `g_j(t)` is the shortest distance between the oriented ground-plane boxes of the ego and actor j (0 if they overlap).
- **Predicted-overlap TTC** assumes constant velocities:

  `TTC_j(t) = min{ u ∈ {0.05, 0.10, …, 5} s : B_e(t) ∩ (B_j(t) + u·(v_j − v_e)) ≠ ∅ }`

  It is infinite when no overlap is predicted (oncoming or passing traffic in other lanes, diverging actors).
- **Evaluation window:** the whole clip except its first 0.5 s.

**Outcome rule v1** (applied in this order):
1. **invalid**: any validator FAIL, missing frames or a missing stream.
2. **crash**: the collision sensor reports at least one event involving the ego car.
3. **near-miss**: no collision, and the **same** actor has min gap ≤ 1.5 m and min TTC ≤ 1.5 s, with the event at frames 60–90.
4. **normal**: no collision and min TTC > 3 s.
5. Anything else (borderline) is **invalid**. Such clips are kept on disk but never used.

**Why this TTC.**
- The first draft computed TTC as gap divided by closing speed. That labels oncoming traffic in the next lane and parked cars being passed as near-misses.
- The predicted-overlap TTC fixes this. It was changed before any dataset clip was made (unit test `test_ttc_passing_side_by_side_is_inf`).

**Intended vs measured outcome** (2,001 usable clips):

| Intended ↓ / measured → | crash | near-miss | normal | total |
|---|---|---|---|---|
| crash | 287 | 29 | 42 | 358 |
| near-miss | **553** | 235 | 160 | 948 |
| normal | 17 | 19 | 659 | 695 |
| **total** | **857** | **283** | **861** | **2,001** |

**820 of 2,001 clips (41 %) ended differently from the scenario's intent.** Most of these are "near-miss" scenarios that actually crashed because braking came too late. A generator that labels by intent would have mislabelled or discarded them.

---

## 7. Validation of every clip

There are 23 checks for each clip. Any FAIL makes the clip invalid; it is kept on disk but never used. The checks are:

| Group | Checks (level) |
|---|---|
| Files (F1–F4) | All files exist and load; the video has exactly 100 frames of 1280×720; world frames step +1; simulation time steps 0.100 ± 0.001 s (FAIL) |
| Synchronisation and sensors (S1–S7) | Every stream's frame equals the world frame with \|Δt\| < 1 ms (FAIL); depth valid (FAIL); LiDAR return count (WARN); radar present (WARN); IMU/GNSS/ego rows and physics limits (FAIL); no teleporting ego or actors (WARN) |
| Labels (L1–L8) | crash ⇔ collision event; event frame = first collision, in 60–90; near-miss and normal rules hold (FAIL); spill-over, minor contact or unplanned partner (WARN); partner ids consistent across files (FAIL) |
| Reproducibility (R1–R2) | `meta.json` has the seed, versions, map, full weather and sensor configuration (FAIL); code revision recorded (WARN) |

- There are also 28 unit tests, which run without CARLA. They cover:
  - footprint gap and TTC (including side-by-side passing);
  - the label rules;
  - depth encoding and sensor packing;
  - window cutting, seeds, no-overwrite and the storage guard;
  - the validator;
  - the Holm correction, path re-anchoring, and the CCD metric against UString.
- The pilot (130 slots, 243 clips) passed the acceptance gate before the full run.
  - Synchronisation failures: 0.
  - Visual label audit: 0 wrong labels.
  - Every family produced valid clips.
- Among the 2,001 usable clips, 1,110 are PASS and 891 are WARN. Most WARNs come from check L6: the outcome differs from the intent, which is expected and logged.

---

## 8. The generated dataset in numbers

**Full run `outputs/sim_v2/full_20261029_182453`.**

| Measure | Value |
|---|---|
| Slots | 3,300, all finished (the storage cap was raised from 40 to 46 GB with approval on 11 Nov) |
| Attempts started | 3,311 |
| Attempt results | 1,110 accepted, 820 spill-over (valid clip with a different outcome), 814 invalid, 71 held for WARN, 248 no event, 185 too little history, 45 set-up errors, 9 early collisions, 8 client aborts |
| Clips written | 2,815 |
| **Usable clips** | **2,001**: 857 crash, 283 near-miss, 861 normal |
| Size | 42 GB for the full run; 56 GB for all CARLA runs together |
| Crash impact speed | median 28.3 km/h (middle half 21.8–32.0 km/h) |
| Crash partners | car 357, static object 116, motorcycle 92, van 92, pedestrian 83, truck 58, bicycle 45, bus 14 |

**Splits** (by scenario slot, never by frame; Town05 is test only):

| Split | crash | near-miss | normal | total |
|---|---|---|---|---|
| train | 496 | 175 | 447 | 1,118 |
| validation | 105 | 41 | 95 | 241 |
| test, familiar towns | 111 | 35 | 115 | 261 |
| test, Town05 (held out) | 145 | 32 | 204 | 381 |

**Family × measured outcome** (usable clips):

| Family | Usable | crash | near-miss | normal |
|---|---|---|---|---|
| C1 rear-end | 77 | 74 | 0 | 3 |
| C2 cut-in | 66 | 43 | 4 | 19 |
| C3 junction | 72 | 55 | 11 | 6 |
| C4 VRU crossing | 69 | 41 | 14 | 14 |
| C5 single vehicle | 74 | 74 | 0 | 0 |
| N1 rear-end avoided | 200 | 148 | 39 | 13 |
| N2 cut-in avoided | 364 | 166 | 113 | 85 |
| N3 junction conflict | 274 | 202 | 46 | 26 |
| N4 VRU conflict | 110 | 37 | 37 | 36 |
| R1 car following | 238 | 4 | 14 | 220 |
| R2 junction approach | 82 | 4 | 4 | 74 |
| R3 lane change | 274 | 2 | 1 | 271 |
| R4 VRU nearby | 101 | 7 | 0 | 94 |

**Other CARLA runs.**
- `pilot_20261029_165318`: 243 clips, the pilot.
- `calibrated_20261111_175507`: E7, calibrated traffic.
- `rerun_20261111_194028`: E7c re-simulation control.
- `calibrated_20261111_154822`: the confounded first try, kept but not used.

**Sample videos in git:** `samples/` holds 12 clips (43 MB) covering all 5 crash families, 6 towns and all 8 weather settings, with a contact sheet and a description (`samples/README.md`).

---

## 9. Real datasets

| Dataset | Use | Size and split |
|---|---|---|
| **CCD** (Car Crash Dataset) | real training and test | 1,500 crash + 3,000 normal clips, 5 s at 10 fps; **our split is grouped by source video** (seed 20261029, 80/10/10); test split 444 clips: 144 crashes (76 ego, 68 between other vehicles), so chance AP = 0.32 |
| **Nexar** (Nexar Collision Dataset) | real training and test | 1,500 training videos; official public (667) and private (677) test sets, which end 0.5–1.5 s before the event |
| **TUMTraf-Accid3nD** | real traffic reference (E5) | 12 roadside sequences of about 2 minutes; the 10 with following vehicles give 10,454 car-following samples at 1 Hz |

**CCD audit (a finding of this project).**
- **Source leakage:** CCD's official split puts clips from 107 of its 133 crash source videos, and 484 of its 1,000 normal source videos, in both training and test.
- **Normal clips come in triples cut from one video.** CCD does not document this. Brightness correlation is 0.95 within a triple and 0.02 across triples.
  - Our first "grouped" split still leaked these triples. The final split groups them: 0 of 1,133 sources span two splits.
- **Recording differences:** crash and normal clips were recorded differently. Median file size is 0.52 MB (crash) vs 2.03 MB (normal), so **file size alone separates the classes with AUROC 0.96**. Absolute CCD AP values therefore partly reflect recording cues.

---

## 10. Perception and features

- Every video, simulated or real, goes through the same **frozen YOLO11s (COCO) + ByteTrack** tracker at 10 Hz.
  - Classes: person, bicycle, car, motorcycle, bus, truck.
  - Optical flow gives the ego motion.
- **83 camera features per frame:**
  - The tracks are ranked by a risk score `r = area · e^(−3|c_x − 0.5|) · y2`: large, central and low in the image means near and in the path. The top 5 tracks are kept.
  - Each kept track has **16 numbers**:
    - presence;
    - horizontal centre c_x;
    - bottom edge y2 (nearness);
    - width and height;
    - area and area change;
    - expansion rate ε (log growth of box size over 0.2 s);
    - image TTC = 1/ε;
    - six class flags;
    - track age.
  - There are **3 global numbers**: the number of tracks, ego motion from optical flow, and the largest expansion rate.
- **8 sensor features (CARLA only, E4):**
  - radar nearest range, closing speed and minimum TTC;
  - LiDAR front gap;
  - depth front gap;
  - ego speed, longitudinal acceleration and yaw rate.
- **Proximity features (removed in E8):** for each track, the bottom edge, width, height, area and area change, plus the number of tracks. In total 5 × 5 + 1 = 26 features.

---

## 11. Model and training

- **Model:** a causal 2-layer GRU (128 hidden units) that outputs a crash probability for every frame.
- **Loss:** exponentially weighted binary cross-entropy.
  - In a crash clip, a frame τ seconds before the event gets weight `e^(−τ/2 s)`, so frames close to the crash count more.
  - Frames after the event are never used.
  - In a non-crash clip, every frame counts with weight 1.
  - Time to event is rounded to the millisecond; this fixes a float32 issue, see section 16.
- **Optimiser:** AdamW (learning rate 1e-3, weight decay 1e-4), batch 64, gradient clip 1, at most 40 epochs, early stopping with patience 8, checkpoints every epoch.
- **Model selection** (best validation AP, also used for the 80 %-recall threshold):
  - E1 and E4 use the CARLA validation split only, so E1 is strictly CARLA-only.
  - E2 and E3 both use the same real validation splits (CCD val + Nexar val), so the two arms are selected identically.
- **Real-data fractions:** 10, 25, 50 and 100 %, chosen per dataset in hash order and **nested** (each smaller set is a subset of the larger ones).
- **Controlled design:** model, inputs, loss and tests are identical in every experiment. Only the training data change.
- **Five seeds** per configuration, 125 models in total.

---

## 12. Evaluation and statistics

| Metric | Used for | Definition |
|---|---|---|
| CCD-protocol AP | CCD, CARLA | Exact port of the UString code (unit test: equal to 9 decimals) |
| mTTA, TTA@R80 | CCD | Mean time-to-accident over recall levels; at 80 % recall |
| Nexar official mAP | Nexar | Score of the last frame; AP averaged over the 0.5, 1.0 and 1.5 s groups |
| Warning time, FA/min | CCD | At the threshold that gives 80 % recall on the validation set |
| AUROC | subsets, cues | Including ties |

**Statistics.**
- Comparisons use a paired, class-stratified **bootstrap** over test videos (B = 2,000) of the AP averaged over seeds, with two-sided p-values.
- **Holm correction** is applied within each family of tests.
- A p-value of zero is reported as its bound `p < m·2/B`, where m is the family size; for example p < 0.012 for 12 tests.
- Each comparison has its own seeded random stream, so a p-value never depends on which other tests were run.

---

## 13. Experiments

| Id | Training data | Tested on | RQ |
|---|---|---|---|
| E1 | CARLA only | Nexar, CCD, CARLA | RQ1 |
| E2 | Real only, 10/25/50/100 % | Nexar, CCD | RQ1 |
| E3 | CARLA + real, same fractions | Nexar, CCD | RQ1 |
| E4 | CARLA, camera + radar / LiDAR / depth / all | CARLA (Town05 held out) | RQ2 |
| E5 | none (traffic statistics) | CARLA traffic vs Accid3nD | RQ3 |
| E6 | E1, E2 100 %, E3 100 % | Nexar by light, weather, scene | RQ4 |
| E7 | E1 and E3 10 % with default vs calibrated traffic in the normal clips | Nexar, CCD | RQ3 |
| E7c | E7 plus a re-simulation control (same slots, default settings, run again) | Nexar, CCD | RQ3 |
| E8 | E1 and E2 100 % **without the proximity features** | Nexar, CCD, CARLA | why CCD fails |

**125 trained models:** 65 main, 20 E7, 30 E7c and 10 E8, each configuration with 5 seeds.

---

## 14. Results

All values are means ± standard deviations over 5 seeds, from `outputs/results_final2`.

### 14.1 Sim-to-real (E1–E3)

| Training | Nexar public mAP | Nexar private mAP | CCD AP | CCD warning (s) | CCD FA/min |
|---|---|---|---|---|---|
| E1 CARLA only | 0.622 ± 0.010 | 0.628 ± 0.008 | 0.242 ± 0.006 | 1.91 | 12.6 |
| E2 real 10 % | 0.608 ± 0.022 | 0.539 ± 0.007 | 0.657 ± 0.045 | 3.00 | 7.6 |
| E3 CARLA + real 10 % | 0.625 ± 0.021 | 0.595 ± 0.027 | 0.515 ± 0.028 | 2.52 | 9.8 |
| E2 real 25 % | 0.647 ± 0.038 | 0.587 ± 0.020 | 0.705 ± 0.016 | 2.68 | 4.8 |
| E3 CARLA + real 25 % | 0.641 ± 0.021 | 0.611 ± 0.045 | 0.574 ± 0.039 | 2.38 | 6.7 |
| E2 real 50 % | 0.672 ± 0.026 | 0.647 ± 0.035 | 0.824 ± 0.024 | 2.46 | 2.1 |
| E3 CARLA + real 50 % | 0.674 ± 0.031 | 0.675 ± 0.012 | 0.739 ± 0.013 | 2.40 | 3.5 |
| E2 real 100 % | 0.700 ± 0.013 | 0.700 ± 0.008 | **0.884 ± 0.010** | 2.31 | **1.2** |
| E3 CARLA + real 100 % | **0.717 ± 0.004** | 0.698 ± 0.013 | 0.849 ± 0.027 | 2.37 | 1.9 |

**Effect of adding CARLA** (E3 − E2; paired test, Holm-corrected; \* = significant):

| Real data | Nexar public | Nexar private | CCD |
|---|---|---|---|
| 10 % | +0.017 | **+0.056\*** (p = 0.008) | **−0.142\*** |
| 25 % | −0.006 | +0.022 | **−0.134\*** |
| 50 % | +0.006 | +0.030 | **−0.083\*** |
| 100 % | +0.015 | −0.004 | **−0.035\*** |

**CARLA only vs real 10 %:** Nexar private +0.092 (p = 0.004), Nexar public +0.013 (not significant), CCD −0.414.

### 14.2 Why CARLA hurts on CCD: proximity cues
AUROC of each cue used **alone** as a crash score. Above 0.5 means crash clips show more of the cue.

| Cue | CARLA | Nexar | CCD |
|---|---|---|---|
| Number of tracked objects | 0.68 | 0.63 | **0.28** |
| Area of the top-ranked object | 0.64 | 0.70 | **0.26** |
| Bottom edge (nearness) of the top object | 0.62 | 0.64 | **0.30** |
| Largest expansion rate (motion cue) | 0.89 | 0.65 | 0.52 |

- CCD's normal clips show on average 5.9 tracked objects per frame, against 3.2 before a crash.
- On CCD's normal clips the CARLA-only model's score **rises** with these cues (Spearman ρ from +0.36 to +0.51). The real-only model's score **falls** with them (ρ from −0.45 to −0.34).
- Real-trained models therefore learn CCD's reversed pattern. CARLA teaches the physically sensible pattern, which holds in CARLA and on Nexar.
- Brightness and the longer scoring window of normal clips do not explain the reversal (checked).

### 14.3 E8: removing the proximity features

| Training | Nexar public | Nexar private | CCD | CARLA Town05 |
|---|---|---|---|---|
| CARLA only, all features | 0.622 | 0.628 | 0.242 | 0.811 |
| CARLA only, no proximity | 0.563 | 0.546 | **0.345** | 0.834 |
| Real 100 %, all features | 0.700 | 0.700 | 0.884 | – |
| Real 100 %, no proximity | 0.657 | 0.607 | 0.841 | – |

- All six changes are significant (p < 0.006).
- Without the proximity cues, CARLA-only training is no longer below chance on CCD (+0.103). It loses on Nexar (−0.056 / −0.080), where the cues point the right way.
- Real-only training needs the cues on both benchmarks.

### 14.4 Crash types on CCD

| Training | AUROC, ego crashes | AUROC, other-vehicle crashes |
|---|---|---|
| CARLA only | 0.403 | 0.289 |
| Real 10 % | 0.861 | 0.753 |
| CARLA + real 10 % | 0.813 | 0.653 |
| Real 100 % | 0.963 | 0.901 |
| CARLA + real 100 % | 0.949 | 0.883 |

- With 10 % real data, adding CARLA lowers both crash types: ego −0.048 and other-vehicle −0.100 (both p < 0.012).
- The difference between the two drops is **not significant** (+0.052, p = 0.195). So the missing crash type (other-vehicle crashes) is not the main cause of the CCD loss.

### 14.5 E4: sensors inside the simulator (AP)

| Inputs | Familiar towns | Town05 (held out) |
|---|---|---|
| Camera | 0.888 | 0.811 |
| + radar | 0.954 | 0.944 |
| + LiDAR | 0.944 | 0.928 |
| + depth | 0.949 | 0.939 |
| + all (incl. ego speed, acceleration, yaw rate) | 0.963 | 0.972 |

- All gains are significant (p < 0.008).
- This is an **upper bound**: the simulated sensors are noise-free, and their range and TTC features are close to how the labels are defined. It says nothing about real radar or LiDAR.

### 14.6 E5 and calibration: CARLA traffic vs real highway traffic
- Two Traffic Manager settings were fitted on a 15-setting grid, on Town04 highway lanes: speed difference s and following distance d.
- The objective was `J(θ) = mean over repeats of Σ_k W1(P_real,k, P_θ,k) / IQR(P_real,k)`, summed over speed, gap and headway (W1 = Wasserstein-1 distance).
- **Best setting s = 0 %, d = 1 m: J = 0.97, against 1.03 for the default** (the grid ranged from 0.97 to 1.28). This is a small gain.
- The reason is CARLA's driving model:
  - CARLA vehicles stay near a target speed tied to the speed limit: 99 % of CARLA speeds are ≤ 31 m/s, while 10 % of real speeds exceed 33 m/s.
  - The median CARLA headway stays at 2.0–2.4 s, against 1.6 s in real traffic.

### 14.7 E7 / E7c: does calibrated traffic change transfer?
- The 225 normal-driving slots were regenerated twice with `--match-run`:
  - with the calibrated setting (190 clips, 171 normal);
  - as a **control**, again with the default setting (217 clips, 199 normal).
- The 156 slots that were normal in all three runs form the training sets, together with the same 1,140 crash and near-miss clips.

| Comparison (Δ AP) | Nexar public | Nexar private | CCD |
|---|---|---|---|
| CARLA only: calibrated − default | −0.004 | −0.013 | **+0.035\*** |
| CARLA only: re-run − default (noise) | +0.005 | +0.012 | **+0.008\*** |
| CARLA only: calibrated − re-run | −0.009 | **−0.024\*** | **+0.027\*** |
| CARLA + 10 % real: calibrated − default | +0.007 | +0.001 | −0.005 |
| CARLA + 10 % real: re-run − default (noise) | **−0.015\*** | −0.002 | **+0.020\*** |
| CARLA + 10 % real: calibrated − re-run | **+0.021\*** | +0.004 | **−0.025\*** |

- Re-running with **unchanged** settings already gives "significant" changes about as large as calibration does.
- Calibration's effect also changes sign between the two setups.
- The bootstrap resamples test videos but treats the generated training clips as fixed, so it cannot separate calibration from re-simulation noise.
- **Conclusion:** there is no consistent calibration effect beyond re-simulation variability. Simulator ablations need a re-simulation control.

### 14.8 E6: conditions (Nexar)
- Per-condition AP varies more between Nexar's two test sets than between training regimes. For highway clips, CARLA-only scores 0.85 on public vs 0.57 on private; real-only scores 0.71 vs 0.56.
- The dark and rain groups are small.
- CCD normal clips have no condition labels.
- No condition-specific conclusion is drawn.

---

## 15. Conclusions

1. **Measured labels matter:** 41 % of the simulated clips did not end as scripted.
2. **The value of simulated crashes depends on the benchmark:**
   - On Nexar, CARLA-only training is worth at least 10 % of the real data.
   - On CCD it is below chance.
   - Adding CARLA to real data gives at most a small Nexar gain, and costs CCD AP at every fraction.
3. **A reversed cue explains the split.** Near and dense scenes mean danger in CARLA and on Nexar, but they mark normal clips on CCD. Removing these cues removes CARLA's below-chance failure on CCD (E8).
4. **Benchmark hygiene:** CCD's official split leaks source videos (crash and normal), its normal clips come in triples, and its two classes differ in recording quality. Use source-grouped splits and paired tests.
5. **Traffic calibration:** tuning two Traffic Manager parameters barely changes CARLA's traffic, and its effect on transfer is within re-simulation noise.
6. **Sensors:** radar, LiDAR and depth add a lot inside the simulator (0.811 → 0.972), but only as an upper bound.

---

## 16. Problems found and fixed

Three independent multi-agent claim checks compared about 900 claims with the code and the result files. They confirmed 29, then 74, then 23 issues. Everything affected was fixed and **rerun** (final run 2).

| Problem | Effect | Fix |
|---|---|---|
| E7 regenerated slots had a different weather and density than their partners (offset by the family's position in the list) | E7 confounded | generator `--match-run`; slots regenerated with identical conditions (225/225 match) |
| CCD normal clips come in triples; the "grouped" split still leaked them | CCD scores of real-trained models inflated | normal triples grouped; all 65 runs retrained |
| CCD-protocol AP dropped the lowest recall level | AP off by up to 0.004 | port now identical to UString (unit test) |
| float32 time-to-event put the event frame "before the event" for 582 of 1,500 CCD crashes | 0.1 s leak | time-to-event rounded to the millisecond |
| A "CCD official split" column scored clips that were in the training data | invalid numbers | column removed |
| Bootstrap p-values depended on which other tests were run | not reproducible | one seeded random stream per comparison |
| `.gitignore` rule `models/` hid `src/models/train.py` | the repo could not train | rule changed to `/models/` |
| Earlier overclaims ("CARLA hurts mainly other-vehicle crashes", the first E7 result, "calibration makes no difference at all") | wrong claims | corrected or removed |

**Other incidents** (full log in `docs/INCIDENTS.md`):
- Town03_Opt crashes the Traffic Manager, so Town03 is used.
- Native CARLA client aborts and hangs were handled by `--supervise` and the watchdog.
- The first full run stopped at the 40 GB cap (3,040/3,300 slots) and was later completed under a 46 GB cap.
- The `datasets/` folder was once moved by mistake; it was moved back and 22 evaluations were rerun.
- The Accid3nD release has no usable crash events: 0 of 3 automatic candidates were crashes on visual check. E5 was therefore changed to traffic realism.

**Superseded results** are kept but must not be used:
- `outputs/experiments`, `outputs/results` (30 Oct, 2 seeds);
- `outputs/experiments_final`, `outputs/results_final` (before the fixes).

---

## 17. Limitations

- One model family (a GRU on tracked boxes and optical flow). End-to-end video models may transfer differently.
- One simulator, hand-designed scenario families, five seeds and one held-out town.
- The real traffic reference is small: ten 2-minute roadside sequences recorded around accidents.
- The sensor results are an in-simulation upper bound.
- The crash-type finding is correlational: the generator has no crash families between two other vehicles.
- Near-miss positives (present in CARLA and Nexar, absent in CCD) were not tested as a cause of the benchmark difference.
- Absolute CCD AP partly reflects recording differences between its classes.

---

## 18. Novelty and prior work

- A prior-art search (34 agents, over 240 queries, more than 50 papers read) found **no paper that already ran this experiment**.
- Several close papers are cited and positioned against: Kim et al. (GTA V crashes vs real, AAAI 2019 and MVA 2021), Schoonbeek et al. (IV 2022), sg2vec, CARLA-Collide, NSF-HRPT, CURVE, BADAS (Nexar team), DeepAccident, ACCIDENT, Chen et al. 2026, STAGNet/VAGNet and Hickert et al. 2026 (calibration).
- The name "CrashTwin" is already used (Chen et al., arXiv:2606.28757), so the paper is called **MetriCrash**.
- **What is new is the combination:**
  - measured three-way labels;
  - the controlled three-arm matched-fraction study on Nexar and CCD;
  - the reversed-cue diagnosis with the E8 test;
  - the CCD split audit (including the normal triples);
  - the re-simulation control for E7.
- **Kim et al. check (12 Nov, details in `docs/PRIOR_ART_KIM.md`):** AAAI 2019 and MVA 2021 were both read in full.
  - **Prior:** game-only vs real-only training with the same classifier, on one small YouTube benchmark, with game-only winning. Also prior: detecting the collision to define a simulated accident.
  - **Not in Kim et al.** (confirmed in the MVA full text; MVA varies only the amount of *game* data and never trains on game + real together):
    - near-miss and verified-normal labels;
    - combined training at matched fractions;
    - two public benchmarks, seeds and paired tests;
    - negative transfer and the reversed-cue analysis;
    - the CCD audit, sensors, calibration and the re-simulation control.
  - **Related:** MVA 2021 samples game negatives near the ego car so that distance alone cannot separate the classes. They guard against the same proximity shortcut that our E8 tests. The paper now cites this (still 8 pages).
- Avoid "first" or "no prior work". If a novelty sentence is wanted: "To our knowledge, no prior study compares simulator-only, real-only and combined training at matched real-data fractions on two real accident-anticipation benchmarks."

---

## 19. Deliverables and repository

| Item | Where |
|---|---|
| Paper (8 pages, IEEE) | `paper/latex/main.pdf` (sources in `paper/latex/`; numbers generated by `paper/build_paper.py`) |
| Slide deck (16 slides) | `docs/MetriCrash_results_20261111.pptx` (source in `docs/deck_src`) |
| Project report | `docs/MetriCrash_project_report.md` and `.pdf` |
| **This combined report** | `FINAL_REPORT.md` |
| Sample videos | `samples/` (12 clips, contact sheet, environment description) |
| Final results | `outputs/results_final2`; runs in `outputs/experiments_final2` (not in git; inside the results kit) |
| Lean results kit (Git LFS, 246 MB) | `results_kit/metricrash_results_final2_20261111.zip` |
| Design documents | `docs/ARCHITECTURE.md`, `DATASET_SCHEMA.md`, `LABELS.md`, `VALIDATION_PLAN.md`, `EXPERIMENT_DESIGN.md`, `IMPLEMENTATION_PLAN.md`, `PILOT_REPORT.md`, `PHASE_A_INSPECTION.md` |
| Incident log | `docs/INCIDENTS.md` |
| Briefing for the next session | `CLAUDE.md` |
| Moving to another machine | `GPU_QUICKSTART.md`, `docs/SETUP_NEW_MACHINE.md` |

**In git:** code, configs, docs, paper, slides, the results kit (LFS) and the 12 sample videos.

**Not in git:**
- the raw CARLA data: these are in the release `data-v1` of the same private repo (37 tar files, 60.6 GB with checkpoints, tracks and logs; uploaded and verified on 12 Nov; see `SETUP.md`);
- the real datasets (CCD, Nexar, Accid3nD), which are licensed;
- the YOLO weights outside the kit.

The repo stays **private** until publication, because it contains Nexar-derived features and AGPL YOLO weights. The Nexar licence review is done (`docs/NEXAR_LICENCE_REVIEW.md`), and `results_kit/NEXAR_LICENSE.txt` keeps the required notice next to the kits.

---

## 20. How to reproduce

Run from the project folder (the folder that contains `crashtwin/`). On Linux, use `.venv/bin/python` and `/`.

```
.venv\Scripts\python.exe crashtwin\scripts\check_env.py                 # environment and GPU check
.venv\Scripts\python.exe crashtwin\scripts\pipeline.py status           # state of all jobs
.venv\Scripts\python.exe crashtwin\scripts\final_run2.py status         # final run 2 stages
.venv\Scripts\python.exe crashtwin\src\generator\run.py --supervise --resume outputs\sim_v2\<run>
cd crashtwin\tests ; ..\..\.venv\Scripts\python.exe -m unittest test_core   # 28 unit tests, no CARLA needed
$env:CRASHTWIN_RESULTS="results_final2"; .venv\Scripts\python.exe crashtwin\paper\build_paper.py
tools\tectonic\tectonic.exe -X compile --keep-logs crashtwin\paper\latex\main.tex
```

- **New machine or laptop:** follow `SETUP.md`, which was tested on a fresh clone on 12 Nov. On a laptop, use `requirements-laptop.txt`; on a GPU PC, `scripts/setup_env.ps1` (or `.sh`). The CARLA data come back with `scripts/data_release.py download` and `extract`.
- **Generating new data:** this needs CARLA 0.9.15 (`CARLA_ROOT`). Always use `--supervise`, and use `Town03`, not `Town03_Opt`.

---

## 21. Timeline

| Date (2026) | Work |
|---|---|
| 29 Oct | Inspection of the old v1 generator; v2 design (architecture, schema, labels, validation); generator v2; pilot (130 slots, 243 clips); full run started |
| 30 Oct | First results (2 seeds); 40 GB storage cap reached at 3,040 slots; repo on GitHub with the results kit |
| 11 Nov (day) | Cap raised to 46 GB, full run completed (3,300 slots); 5 seeds; traffic calibration; prior-art check; renamed MetriCrash; paper drafted |
| 11 Nov (evening) | Claim check found 4 real problems; all fixed; everything rerun (final run 2) |
| 11 Nov (night) | Proximity-cue analysis, E8, E7 re-simulation control, two more claim checks, 8-page paper, deck, results kit |
| 12 Nov | Project report, sample videos, this combined report; all pushed |

---

## 22. Pending steps

The research work is **complete**; nothing is running. These steps remain for the author:

1. **Kim et al.: done.** Both papers were read in full (`docs/PRIOR_ART_KIM.md`). Our main contributions are not in them, and the paper text was updated.
2. **Nexar licence: done** (12 Nov, `docs/NEXAR_LICENCE_REVIEW.md`).
   - Every clause is met; the paper has a data statement; the licence file sits next to the kits.
   - Optional: supervisor confirmation, or the draft email to Nexar in that memo.
3. **Choose the venue:** IEEE IV or ITSC (8 pages including references; the paper fits), or arXiv first.
4. **CARLA dataset: done (12 Nov).** All CARLA runs, checkpoints, tracks and logs (60.5 GB) were uploaded as the GitHub release `data-v1` of the private repo. Restore them with `scripts/data_release.py` (`SETUP.md`).
5. **Security:** delete the exposed Hugging Face token "carla-pc"; log the GitHub account out of the shared PC (`git credential-manager github logout adarshlaxman`); fix the PC clock (1 hour behind).
6. **Optional future science:** other-vehicle crash families; data-driven traffic agents; an end-to-end video model; testing near-miss positives as a cause.

---

## 23. Questions and answers

### A. The project in general

**Q1. What is MetriCrash in one sentence?**
A CARLA crash-video generator with labels measured in the simulation, used for a controlled test of whether simulated crashes help an AI warn before real dashcam crashes.

**Q2. Why is it called MetriCrash and not CrashTwin?**
"CrashTwin" is already the name of another CARLA crash benchmark (Chen et al., arXiv:2606.28757). "MetriCrash" stands for *measured* crashes. The folder, repo and code keep the name `crashtwin`.

**Q3. What problem does it solve?**
- Real crash videos are few and camera-only.
- Simulators can make unlimited crashes with every sensor.
- Nobody had tested cleanly how much simulated data can replace real data, or why transfer fails. This project tests it with everything fixed except the training data.

**Q4. What is the difference between crash anticipation and crash detection?**
Detection says a crash *has* happened. Anticipation must raise an alarm *before* the impact, using only the frames seen so far.

**Q5. Why use a simulator at all?**
- Crashes are rare and dangerous to record.
- A simulator gives unlimited, varied crashes with perfect ground truth and every sensor.
- It can also make matched "what if" variants, such as the same scene with different traffic.

**Q6. Why CARLA?**
It is open source and widely used in research. It has realistic towns, weather, traffic, and camera, depth, LiDAR and radar sensors, and its Python API allows exact, synchronous control.

**Q7. Was the project a success?**
Yes, as research.
- Everything planned was built and run: the generator, 2,001 usable clips, 125 models, an 8-page paper and the deck.
- The answer is clear and useful: simulated data help on one real benchmark (Nexar) and hurt on another (CCD).
- We found the reason (reversed proximity cues) and confirmed it with a test (E8).

**Q8. What is the single most important result?**
The value of simulated crash data **depends on the real benchmark**: positive on Nexar, negative on CCD. The cause is a cue that points opposite ways in the two datasets.

### B. The simulator and the data

**Q9. Which towns were used, and why is Town05 held out?**
- Town01, 02, 03, 04 and 10HD are used for training and validation.
- Town05 is never used in training or validation. It tests whether the model works in an unseen town.

**Q10. Which weather and light conditions?**
Eight: clear noon, cloudy noon, wet noon, hard rain, fog (custom settings), clear sunset, clear night and rainy night. At night every vehicle has its headlights on.

**Q11. How much traffic?**
Low (20 vehicles, 10 pedestrians), medium (40, 30) or high (70, 50), driven by CARLA's Traffic Manager. The mix is cars, vans, trucks, buses, motorcycles and bicycles.

**Q12. How is a crash created?**
- A scenario controller places the ego car and the other road user, then triggers the situation at the right moment. For example, a car cuts in, or a pedestrian starts crossing when the ego car will arrive.
- The outcome is **not forced**: physics decides whether it becomes a crash, a near-miss or nothing.

**Q13. What is a slot, an attempt and a seed?**
- A slot is one planned clip: family + town + weather + density.
- An attempt is one try at it.
- The seed is computed from the version, the slot and the attempt (SHA-256), so every attempt is reproducible in its configuration.

**Q14. How long is a clip, and where is the event?**
10 seconds (100 frames at 10 Hz). The event happens between 6 and 9 s, so there are at least 6 seconds of driving to anticipate from.

**Q15. Which sensors are recorded?**
- RGB camera (1280×720), depth camera, 32-channel LiDAR, radar, IMU, GNSS and the collision sensor.
- Also the full ground truth of every road user within 50 m: positions, velocities, 3D and 2D boxes, gaps and TTCs.

**Q16. How big is the dataset?**
- 2,815 clips were written and 2,001 are usable.
- A clip is about 15 MB.
- The full run takes 42 GB; all CARLA runs together take 56 GB.

**Q17. How fast are the simulated crashes?**
Median impact speed is 28.3 km/h; the middle half lies between 21.8 and 32.0 km/h.

**Q18. What do the cars crash into?**
Car 357, static object (pole) 116, motorcycle 92, van 92, pedestrian 83, truck 58, bicycle 45, bus 14.

**Q19. What happens when CARLA crashes or hangs?**
- `--supervise` restarts the generator and resumes the same run folder, and the lost attempt is logged.
- A watchdog stops a hung client after 6 minutes of silence.
- Nothing already written is lost.

**Q20. Can a clip be reproduced exactly?**
- Its configuration can: seed, town, weather, density and code version are all recorded.
- Bit-identical output is not guaranteed across machines, because CARLA physics and Traffic Manager timing can differ. E7c shows that this re-simulation variability is measurable.

**Q21. Why Town03 and not Town03_Opt?**
CARLA 0.9.15 ships a broken Traffic Manager file for Town03_Opt, which crashes the client.

**Q22. What do the sample videos in git show?**
- 12 clips in `samples/videos`: all 5 crash families, 3 near-miss and 3 normal families, 6 towns and all 8 weather settings.
- `samples/contact_sheet.jpg` shows one frame from each clip.

### C. Labels and validation

**Q23. What does "measured outcome" mean?**
The label comes from what happened in the simulation (the collision sensor and ground-truth distances), not from what the scenario was meant to do.

**Q24. How is a near-miss defined?**
- There is no collision.
- The **same** road user comes within 1.5 m of the ego car's footprint, with a predicted time to collision of 1.5 s or less.
- The event lies at 6–9 s in the clip.

**Q25. Why 1.5 m and 1.5 s?**
- They are documented choices for a "close call" that is clearly separate from normal driving (TTC above 3 s).
- Clips between the two thresholds are marked invalid, so the classes do not blur.
- All measured quantities are stored, so labels can be recomputed under another rule.

**Q26. Why not simply TTC = gap / closing speed?**
That gives TTC ≈ 0 for oncoming traffic in the next lane and for parked cars being passed, so almost every normal clip would become a "near-miss". Predicted footprint overlap avoids this.

**Q27. How many clips did not end as intended?**
820 of 2,001 (41 %). Of the 948 scenarios intended as near-misses, 553 actually crashed.

**Q28. Why are there more crashes than near-misses?**
Many near-miss scenarios ended in a real crash because braking came too late. The measured label records this honestly.

**Q29. What does the validator check?**
23 checks: files and frame counts, synchronisation of every sensor to the same frame (< 1 ms), sensor sanity, physics limits, label consistency and provenance. Any FAIL makes the clip invalid; it is kept but never used.

**Q30. How do we know the labels are correct?**
- Unit tests cover the rules.
- The pilot's visual audit found 0 wrong labels.
- Check L1 makes sure that crash ⇔ a collision event.
- Partner ids are cross-checked between files (L8).

### D. Real data

**Q31. What are CCD and Nexar?**
- **CCD** (Car Crash Dataset): 1,500 YouTube crash clips plus 3,000 normal clips, 5 s each.
- **Nexar:** 1,500 dashcam training videos plus official public (667) and private (677) test sets. Its test clips end 0.5–1.5 s before the event.

**Q32. What problems did we find in CCD?**
1. Its official split shares source videos between training and test: 107 of 133 crash sources and 484 of 1,000 normal sources.
2. Its normal clips come in undocumented triples cut from one video.
3. Its crash and normal clips were recorded differently: file size alone separates them with AUROC 0.96.

**Q33. Then why use CCD at all?**
It is a standard benchmark. We use a corrected, source-grouped split and paired tests, and we report the recording bias openly. The crash-type comparison is unaffected, because both crash types are equally separable by recording.

**Q34. What is Accid3nD used for?**
It gives real highway traffic (speed, gap, headway) for comparison with CARLA's traffic (E5) and for the traffic calibration. It has no usable crash events for a crash-level comparison.

**Q35. Is real data in the repo?**
No. The repo holds only derived features and results inside the private results kit.
- The licence review (`docs/NEXAR_LICENCE_REVIEW.md`, decided 12 Nov) finds our use compliant.
- If the repo or kit is ever shared, the Nexar licence notice must go with the Nexar-derived files, or those files must be left out.

### E. Features and model

**Q36. Why not train end-to-end on raw pixels?**
- The project is a **controlled** study. Tracked-box features are identical for simulated and real video, and they keep simulator ground truth out of the model.
- They also work with small data.
- The limitation (an end-to-end model might transfer differently) is stated.

**Q37. What are the 83 features?**
- The 5 highest-risk tracks, with 16 numbers each: presence, position, nearness, size, area change, expansion rate, image TTC, class and age.
- Plus 3 globals: track count, ego motion and the largest expansion.

**Q38. What does the GRU do?**
It reads the features frame by frame (causally, never looking ahead) and outputs a crash probability for every frame.

**Q39. Why an exponentially weighted loss?**
Frames right before a crash should be confident, and frames far before it are naturally uncertain. The weight `e^(−τ/2 s)` puts most emphasis on the last seconds.

**Q40. What are the 10/25/50/100 % fractions?**
- Each is a fraction of the real training set.
- They are nested (each smaller set lies inside the larger ones), so curves compare like with like.
- "E3 at 10 %" means CARLA plus the same 10 % used by E2.

**Q41. Why five seeds?**
Training randomness changes results by a few points of AP. Five seeds give means and standard deviations, and the tests use seed-averaged scores.

**Q42. How was the model chosen without cheating?**
- Early stopping and thresholds use validation splits only.
- E1 and E4 use CARLA validation, so E1 never sees real data.
- E2 and E3 both use the same real validation splits (CCD + Nexar).
- Test sets are never used for choices.

### F. Evaluation

**Q43. What do AP, mAP, warning time and FA/min mean?**
- **AP:** how well crash frames rank above normal ones (1 = perfect).
- **Nexar mAP:** AP averaged over three time-before-event groups.
- **Warning time:** seconds before impact at which the alarm first fires.
- **FA/min:** false alarms per minute of normal driving at the 80 %-recall threshold.

**Q44. What is chance level?**
- On our CCD test split, chance AP is 0.32 (144 crashes in 444 clips).
- CARLA-only (0.242) is below it.

**Q45. How was significance tested?**
- A paired, class-stratified bootstrap over test videos (2,000 resamples) of the seed-averaged AP.
- Holm correction within each family of tests.
- Each comparison has its own seeded random stream.

**Q46. Why do some p-values appear as "p < 0.012"?**
When no bootstrap resample crosses zero, the exact p is below what 2,000 resamples can show. After Holm correction its bound is m·2/B, which is 0.012 for 12 tests.

### G. Results

**Q47. How well does CARLA-only training do?**
- Nexar mAP 0.622 (public) and 0.628 (private): better than real 10 % on private (+0.092, p = 0.004).
- CCD AP 0.242, below chance.
- In mean values on Nexar private, CARLA-only (0.628) lies between real 25 % (0.587) and real 50 % (0.647). Only the 10 % comparison was tested formally.

**Q48. Does adding CARLA to real data help?**
- On Nexar, a little: the only significant gain is +0.056 AP (private test set, 10 % real).
- On CCD, it hurts at every fraction (−0.142, −0.134, −0.083, −0.035; all significant).

**Q49. What is the best model overall?**
- On CCD: real 100 % (AP 0.884, 1.2 false alarms per minute, warning 2.3 s before impact).
- On Nexar public: CARLA + real 100 % (0.717).
- On Nexar private: real 100 % (0.700) and CARLA + real 100 % (0.698) are about equal.

**Q50. Why does CARLA hurt on CCD?**
- In CARLA and on Nexar, crashes come with more objects that are larger and nearer.
- In CCD the opposite holds: normal clips are busier (5.9 tracks per frame vs 3.2 before a crash).
- A model trained on CARLA learns "busy and near = danger", which is wrong on CCD.

**Q51. How did we test that explanation?**
- E8 removed the 26 proximity features.
- CARLA-only CCD AP rose from 0.242 to 0.345 (+0.103), and Nexar fell. This is exactly what the explanation predicts.

**Q52. Is the problem that MetriCrash has no crashes between other vehicles?**
Probably not. Adding CARLA lowers ego crashes and other-vehicle crashes alike, and the difference between the two drops is not significant (p = 0.195).

**Q53. Do radar and LiDAR help?**
- In simulation, strongly: Town05 AP rises from 0.811 (camera) to 0.972 (all sensors).
- This is an upper bound with ideal, noise-free sensors, not a claim about real sensors.

**Q54. Is CARLA's traffic realistic?**
Only partly.
- CARLA cars hold a target speed tied to the limit (99 % at or below 31 m/s, while 10 % of real speeds exceed 33 m/s).
- CARLA cars keep longer headways (2.0–2.4 s vs 1.6 s).
- Tuning two Traffic Manager settings improves the fit only slightly (J 1.03 → 0.97).

**Q55. Does calibrating the traffic improve transfer?**
No consistent effect. Re-running the same clips with unchanged settings changes AP about as much as calibration does, and calibration's effect changes sign between setups.

**Q56. What is the re-simulation control, and why does it matter?**
- The same slots were generated again with unchanged settings.
- This shows how much results move from simulation randomness alone.
- Without it, the calibration result would have looked "significant". Any simulator ablation that regenerates data needs this control.

**Q57. Do weather and night matter (E6)?**
- The per-condition results differ more between Nexar's two test sets than between training regimes, and the dark and rain groups are small.
- No condition-specific conclusion can be drawn.

**Q58. How early does the system warn?**
On CCD the best models warn about 2.3–2.4 s before impact, with 1.2–1.9 false alarms per minute. CARLA-only training gives 12.6 false alarms per minute on CCD.

### H. Honesty and quality control

**Q59. What went wrong during the project?**
- An E7 confound (different weather and density).
- CCD normal-triple leakage.
- A metric off by one recall level.
- A float32 event-frame leak.
- A non-reproducible bootstrap.
- A missing `train.py` in git.
- Some overclaims.

All of them were found by independent claim checks, fixed, and everything affected was rerun (section 16).

**Q60. Are the numbers from 30 October or the first final run still valid?**
No. Only `outputs/results_final2` is valid. Older folders are kept for the record only.

**Q61. How were the claims checked?**
- Three independent multi-agent checks compared about 900 claims with the code and the result files.
- Every number in the paper is a macro generated from the result files, never typed by hand.

### I. Limitations and future work

**Q62. What are the main limitations?**
- One model type, one simulator, hand-designed scenarios, five seeds and one held-out town.
- A small real traffic reference.
- Sensor results are a simulation upper bound.
- The crash-type finding is correlational.
- Near-miss positives were not tested as a cause.

**Q63. What should be done next?**
- Add crash families between two other vehicles.
- Use data-driven traffic agents instead of Traffic Manager tuning.
- Test an end-to-end video model.
- Test whether near-miss positives explain part of the benchmark gap.

### J. Novelty and publication

**Q64. Is this novel?**
- The combination is new: measured three-way labels, a controlled matched-fraction three-arm study on two real benchmarks, the reversed-cue diagnosis with E8, the CCD audit and the re-simulation control.
- Kim et al. (AAAI 2019 and MVA 2021, both read in full) already compared game-only with real-only training using the same classifier, so that part is prior.
- They never combine game and real data, and never vary the amount of real data (`docs/PRIOR_ART_KIM.md`).
- Still avoid the word "first".

**Q65. Where can it be published?**
- IEEE IV or ITSC (8 pages including references; the paper fits), or arXiv first.
- The Nexar licence review is done (`docs/NEXAR_LICENCE_REVIEW.md`). Supervisor confirmation is optional.

**Q66. What must happen before submission?**
1. ~~Check Kim et al. MVA 2021~~ (done 12 Nov).
2. ~~Nexar licence review~~ (done 12 Nov).
3. Choose the venue and adapt the template.
4. Do a final read of the paper.

### K. Repository, data and reproduction

**Q67. What is in git, and what is not?**
- **In git:** code, configs, docs, the paper, the slides, the results kits (Git LFS) and 12 sample videos (43 MB).
- **In the release `data-v1`** of the same private repo: all CARLA runs, with every clip and all sensors, plus the checkpoints of all final models, YOLO tracks and logs. That is 37 tar files, 60.5 GB.
- **Not on GitHub:** the licensed real datasets (CCD, Nexar, Accid3nD). Download them from their sources.

**Q68. Why are the CARLA data in a release and not in git?**
- Git rejects files over 100 MB, and the Git LFS free quota is small.
- GitHub release files can be up to 2 GB each, with no total limit, and they do not use the LFS quota.
- `scripts/data_release.py` packs the data into parts under 1.8 GB, uploads them, and later downloads, verifies (SHA-256) and unpacks them.

**Q69. How do I set up on a new machine or a laptop?**
Follow `SETUP.md`:
- **Laptop** (no GPU, ~20 min): clone, unzip the results kit, install `requirements-laptop.txt`, run the tests and `build_paper.py`.
- **GPU PC:** run `setup_env`.
- **CARLA PC:** also install CARLA 0.9.15.

**Q70. How do I rebuild the paper?**
Set `CRASHTWIN_RESULTS=results_final2`, run `paper/build_paper.py`, then compile `paper/latex/main.tex` with Tectonic (section 20).

**Q71. How many models were trained?**
125: 65 main, 20 E7, 30 E7c and 10 E8, each configuration with 5 seeds.

### L. Hard questions a reviewer might ask

**Q72. "CCD is biased, so isn't your CCD result meaningless?"**
- The bias is real, and we measured and reported it.
- But the reversed cues (number of objects, size, nearness) are a scene-content difference, not a file-size artefact. E8 confirms they drive the CARLA failure.
- The main message, that simulation's value depends on the benchmark, is exactly what a biased benchmark would produce. Reporting it is part of the contribution.

**Q73. "Your model is weak; a better model would transfer better."**
- Possibly; this is a stated limitation.
- The study isolates the training data: every arm uses the same model, so the *differences* between arms are meaningful even if absolute values could be higher.

**Q74. "Nexar clips end before the event, so is last-frame scoring fair?"**
Yes. It is Nexar's official protocol: the score of the final frame, at 0.5, 1.0 and 1.5 s before the event. We use the official evaluation.

**Q75. "Why should anyone use simulated crashes if they hurt on CCD?"**
- They help where the real data's cues agree with physics (Nexar), and with little real data.
- The project shows *how to check* this before use: compare cue directions, and use paired tests and re-simulation controls.

**Q76. "Are the sensor gains real?"**
Only inside the simulator. The simulated sensors are noise-free and close to the label definition, so the gains are an upper bound and are reported as such.

**Q77. "Could the E7 result be noise?"**
That is exactly what E7c shows: re-simulation noise is as large as the calibration effect, so we claim no calibration effect.

**Q78. "Were any test sets used for tuning?"**
No. Thresholds and model selection use validation splits only. Town05 and the Nexar test sets were never used for training or selection.
