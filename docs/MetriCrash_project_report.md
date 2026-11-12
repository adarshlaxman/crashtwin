# MetriCrash: full project report

**Measured-Outcome CARLA Crash Synthesis and Matched-Fraction Sim-to-Real Transfer for Dashcam Accident Anticipation**

Adarsh L · CAVE Labs, PES University · report of 12 November 2026
(code folder and private repo: `crashtwin`, github.com/adarshlaxman/crashtwin)

---

## 1. Summary

We built a CARLA crash generator whose labels are measured in the simulation (MetriCrash), and used it to test,
under controlled conditions, whether simulated crashes help an AI model warn before real dashcam crashes.

| Question | Answer |
|---|---|
| Can a model trained only on CARLA anticipate real crashes? | **On Nexar yes**: as good as or better than training on 10 % of the real data (mAP 0.622 / 0.628). **On CCD no**: below chance (AP 0.242, chance 0.32). |
| Does adding CARLA to real data help? | **On Nexar only a little**: the only significant gain is +0.056 AP (private test set, 10 % real data). **On CCD it hurts** at every amount of real data (−0.142 to −0.035, all significant). |
| Why the difference? | Simple proximity cues (many objects, large and near objects) mark crashes in CARLA and on Nexar but **normal clips on CCD**. Removing these features (E8) lifts CARLA-only CCD AP from 0.242 to 0.345 and lowers Nexar. |
| Do radar, LiDAR and depth help? | Inside the simulator, held-out-town AP rises from 0.811 (camera) to 0.972 (all sensors), an upper bound with ideal sensors. |
| Does calibrating CARLA's traffic to real traffic help? | No consistent effect: calibration improves the traffic fit only slightly (J 1.03 → 0.97), and re-simulating the same clips with unchanged settings changes results about as much as calibration does. |

Deliverables: an 8-page IEEE paper (`paper/latex/main.pdf`), a 16-slide deck (`docs/MetriCrash_results_20261111.pptx`),
all code and results, a lean results kit, and this report. Everything is committed; **2 commits still need
`git push`** (see section 12).

---

## 2. Problem statement

- Crash anticipation means warning **before** an impact. The public benchmarks are small and camera-only:
  DAD, CCD (1,500 crash clips) and Nexar (1,500 training videos), labelled by people.
- Driving datasets with radar and LiDAR contain almost no crashes. Real 3D-labelled crash recordings are very
  rare (Accid3nD, roadside cameras).
- A simulator can stage any number of crashes with every sensor. Earlier work trained on game or simulator
  video and tested on real video, but each study changed the model, the inputs, the labels and the benchmark
  together, so it is unclear **how much real data a simulator can replace, and why transfer fails when it does**.
  The Nexar team even argues that only genuine traffic data are useful.

**Research questions**

1. RQ1 Sim-to-real: can CARLA crashes replace or complement real dashcam data? (E1, E2, E3)
2. RQ2 Sensors: how much do radar, LiDAR and depth add over the camera? (E4)
3. RQ3 Fidelity: how realistic is CARLA's traffic, and does calibrating it help transfer? (E5, E7)
4. RQ4 Conditions: do light, weather and scene change the picture? (E6)
5. Added during the work: why does CARLA fail on CCD? (crash-type analysis, proximity cues, E8)

---

## 3. What we built

### 3.1 MetriCrash generator (CARLA 0.9.15)

- Synchronous simulation at 10 Hz (Δ = 0.1 s), 0.01 s physics sub-steps.
- **13 scenario families**: 5 crash types (rear-end, cut-in, junction, pedestrian or cyclist crossing, single
  vehicle into a pole), 4 near-miss versions of them (ego emergency brake), 4 kinds of normal driving (car
  following, junction approach, lane change, pedestrian or cyclist nearby).
- Each family is expanded into **slots** (town, weather/light, traffic density). Six towns: Town01–04 and
  Town10HD for training and validation, **Town05 held out** for testing. Eight weather/light conditions, three
  densities. Seed of each attempt: `s = SHA256(version ‖ slot ‖ attempt) mod 2^31`.
- Each clip is 10 s, the event at frame 60–90. Recorded: RGB 1280×720, depth, 32-channel LiDAR, radar, IMU,
  GNSS, collision sensor and the ground-truth state of every actor within 50 m.

### 3.2 Measured outcome labels

The label comes from what happened in the simulation, not from what the script intended.

- Footprint gap: `g_j(t)` = smallest distance between the ego footprint and actor j's footprint.
- Time to collision (constant velocities, footprint overlap):
  `TTC_j(t) = min{ u ∈ {0.05, 0.10, …, 5} s : B_e(t) ∩ (B_j(t) + u·(v_j − v_e)) ≠ ∅ }`
  (infinite for oncoming or passing traffic in other lanes).
- Outcome over the window t ≥ 0.5 s:
  - **crash** if the collision sensor fires;
  - **near-miss** if no collision and the *same* actor has `g* ≤ 1.5 m` and `TTC* ≤ 1.5 s`;
  - **normal** if no collision and `min TTC* > 3 s`;
  - otherwise **invalid** (borderline, kept on disk, never used).
- Every clip is graded by a 23-check validator (files, timing, synchronisation, sensors, physics, labels,
  provenance). A clip is **usable** when no check fails and the outcome is valid.

**Why it matters:** 41 % of usable clips (820 of 2,001) ended differently from their scenario's intent; for
example 553 of 948 "near-miss" scenarios actually crashed. A generator that labels by intent would mislabel or
discard them.

### 3.3 Data

| Dataset | Use | Size |
|---|---|---|
| MetriCrash (CARLA) | training, CARLA tests | 3,300 slots → 2,815 clips → **2,001 usable** (857 crash, 283 near-miss, 861 normal); 1,118 train, 241 val, 261 familiar-town test, 381 Town05 test |
| CCD | real test (and real training) | 1,500 crash + 3,000 normal clips, 5 s at 10 fps; test split 444 clips (144 crashes: 76 ego, 68 between other vehicles) |
| Nexar | real test (and real training) | 1,500 training videos; public (667) and private (677) test sets ending 0.5–1.5 s before the event |
| TUMTraf-Accid3nD | real traffic reference | 12 roadside sequences (~2 min each); 10,454 car-following samples at 1 Hz |

**CCD split audit.** CCD's official split puts clips from 107 of its 133 crash source videos, and 484 of the
1,000 source videos of its normal clips, in both training and test. The normal clips come in **triples cut from
one video** (not documented by CCD; brightness correlation 0.95 within triples, 0.02 across). We train and test
on a split grouped by source video (crash: YouTube id; normal: triple). CCD's two classes are also recorded
differently: median file size 0.52 MB (crash) vs 2.03 MB (normal), so **file size alone separates them with
AUROC 0.96**.

### 3.4 Features, model and training

- Every video, simulated or real, goes through the same frozen **YOLO11s + ByteTrack** tracker at 10 Hz, so no
  simulator ground truth reaches the model.
- **83 camera features per frame**: the 5 top-ranked tracks (risk `r = area · e^(−3|c_x−0.5|) · y2`) × 16 numbers
  (presence, position, size, area change, expansion rate ε, image TTC = 1/ε, class, age) + 3 global numbers
  (number of tracks, ego-motion from optical flow, largest expansion). E4 adds 8 sensor features.
- **Model**: 2-layer GRU (128 units), causal, outputs a crash probability per frame.
- **Loss**: exponentially weighted binary cross-entropy; positive frames before the event get weight
  `e^(−τ/2 s)` (τ = time to the event), frames after the event are never used.
- AdamW (lr 1e-3, weight decay 1e-4), batch 64, gradient clip 1, ≤ 40 epochs, early stopping (patience 8).
- **Nested real-data fractions** 10/25/50/100 % (per dataset, hash-ordered), so smaller sets are subsets of
  larger ones. Model, inputs, loss and tests are identical in every experiment; only the training data change.

### 3.5 Evaluation and statistics

- CCD-protocol AP (exact port of the UString code), Nexar official mAP (last-frame score, 3 time groups),
  warning time and false alarms per minute at the threshold giving 80 % validation recall, AUROC for subsets.
- **Five seeds** per configuration; tables give mean ± s.d.
- Comparisons: paired, class-stratified **bootstrap** over test videos (B = 2,000) of the seed-averaged AP;
  two-sided p; **Holm correction** within each family of tests. A p of zero is reported as its bound
  `p < m·2/B` (m = family size, e.g. p < 0.012 for 12 tests).

---

## 4. Experiments

| Id | Training | Tested on | Question |
|---|---|---|---|
| E1 | CARLA only | Nexar, CCD, CARLA | RQ1 |
| E2 | real only, 10/25/50/100 % | Nexar, CCD | RQ1 |
| E3 | CARLA + real, same fractions | Nexar, CCD | RQ1 |
| E4 | CARLA, camera + radar / LiDAR / depth / all | CARLA (Town05 held out) | RQ2 |
| E5 | — | CARLA traffic vs Accid3nD | RQ3 |
| E6 | E1, E2 100 %, E3 100 % | Nexar by light, weather, scene | RQ4 |
| E7 | E1 and E3 10 % with default vs calibrated traffic in the normal clips | Nexar, CCD | RQ3 |
| E7c | E7 plus a re-simulation control (same slots, default settings, run again) | Nexar, CCD | RQ3 |
| E8 | E1 and E2 100 % **without the proximity features** | Nexar, CCD, CARLA | why CCD fails |

In total **125 trained models** (65 main + 20 E7 + 30 E7c + 10 E8), all with 5 seeds.

---

## 5. Results

### 5.1 Sim-to-real transfer (E1–E3), mean ± s.d. over 5 seeds

| Training | Nexar public mAP | Nexar private mAP | CCD AP |
|---|---|---|---|
| E1 CARLA only | 0.622 ± 0.010 | 0.628 ± 0.008 | 0.242 ± 0.006 |
| E2 real 10 % | 0.608 ± 0.022 | 0.539 ± 0.007 | 0.657 ± 0.045 |
| E3 CARLA + real 10 % | 0.625 ± 0.021 | 0.595 ± 0.027 | 0.515 ± 0.028 |
| E2 real 25 % | 0.647 ± 0.038 | 0.587 ± 0.020 | 0.705 ± 0.016 |
| E3 CARLA + real 25 % | 0.641 ± 0.021 | 0.611 ± 0.045 | 0.574 ± 0.039 |
| E2 real 50 % | 0.672 ± 0.026 | 0.647 ± 0.035 | 0.824 ± 0.024 |
| E3 CARLA + real 50 % | 0.674 ± 0.031 | 0.675 ± 0.012 | 0.739 ± 0.013 |
| E2 real 100 % | 0.700 ± 0.013 | 0.700 ± 0.008 | 0.884 ± 0.010 |
| E3 CARLA + real 100 % | 0.717 ± 0.004 | 0.698 ± 0.013 | 0.849 ± 0.027 |

**Effect of adding CARLA (E3 − E2, paired test, Holm-corrected; \* = significant)**

| Real data | Nexar public | Nexar private | CCD |
|---|---|---|---|
| 10 % | +0.017 | **+0.056\*** (p = 0.008) | **−0.142\*** |
| 25 % | −0.006 | +0.022 | **−0.134\*** |
| 50 % | +0.006 | +0.030 | **−0.083\*** |
| 100 % | +0.015 | −0.004 | **−0.035\*** |

- CARLA only vs real 10 %: Nexar private +0.092 (p = 0.004), public +0.013 (not significant), CCD −0.414.
- Operating point (80 % validation recall): the best CCD models warn 2.3–2.4 s before the crash with 1.2–1.9
  false alarms per minute; CARLA-only training raises 12.6 false alarms per minute on CCD.

### 5.2 Why CARLA hurts on CCD: proximity cues

AUROC of each cue **alone** as a crash score (above 0.5: crash clips show more of it):

| Cue | CARLA | Nexar | CCD |
|---|---|---|---|
| Number of tracked objects | 0.68 | 0.63 | **0.28** |
| Area of the top-ranked object | 0.64 | 0.70 | **0.26** |
| Bottom edge (nearness) of the top object | 0.62 | 0.64 | **0.30** |
| Largest expansion rate (motion cue) | 0.89 | 0.65 | 0.52 |

- CCD's normal clips show on average 5.9 tracked objects per frame against 3.2 before a crash.
- On CCD's normal clips, the CARLA-only model's score **rises** with these cues (Spearman ρ +0.36 to +0.51),
  while the real-only model's score **falls** with them (ρ −0.45 to −0.34): real-trained models learn CCD's
  reversed pattern; CARLA teaches the physically sensible one, which holds in CARLA and on Nexar.
- Brightness and the longer scoring window of normal clips do not explain the inversion (checked).

### 5.3 E8: removing the proximity features (test of the explanation)

| Training | Nexar public | Nexar private | CCD | CARLA Town05 |
|---|---|---|---|---|
| CARLA only, all features | 0.622 | 0.628 | 0.242 | 0.811 |
| CARLA only, no proximity | 0.563 | 0.546 | **0.345** | 0.834 |
| Real 100 %, all features | 0.700 | 0.700 | 0.884 | – |
| Real 100 %, no proximity | 0.657 | 0.607 | 0.841 | – |

All six changes are significant (p < 0.006). Without the proximity cues, CARLA-only training is no longer
below chance on CCD (+0.103) but loses on Nexar (−0.056 / −0.080), where the cues point the right way.
Real-only training needs them on both benchmarks. (Extra, not in the paper: the E8 CARLA-only model's AUROC on
CCD ego crashes rises from 0.403 to 0.647.)

### 5.4 Crash types on CCD

| Training | AUROC ego crashes | AUROC other-vehicle crashes |
|---|---|---|
| CARLA only | 0.403 | 0.289 |
| Real 10 % | 0.861 | 0.753 |
| CARLA + real 10 % | 0.813 | 0.653 |
| Real 100 % | 0.963 | 0.901 |
| CARLA + real 100 % | 0.949 | 0.883 |

Every model ranks crashes of the dashcam car higher. With 10 % real data, adding CARLA lowers both types
(ego −0.048, other −0.100, both p < 0.012); the difference between the drops is **not significant**
(+0.052, p = 0.195). So the crash type MetriCrash lacks (crashes between other vehicles) is not the main reason
for the CCD loss.

### 5.5 E4: sensors inside the simulator (AP, CCD protocol)

| Inputs | Familiar towns | Town05 (held out) |
|---|---|---|
| Camera | 0.888 | 0.811 |
| + radar | 0.954 | 0.944 |
| + LiDAR | 0.944 | 0.928 |
| + depth | 0.949 | 0.939 |
| + all (with ego speed, acceleration, yaw rate) | 0.963 | 0.972 |

All gains significant (p < 0.008). This is an **upper bound**: simulated sensors are noise-free and their
range/TTC features are close to how the labels are defined. It says nothing about real radar or LiDAR.

### 5.6 E5 and calibration: CARLA traffic vs real highway traffic

- We fitted two Traffic Manager settings (speed difference s, following distance d) on a 15-setting grid by
  minimising `J(θ) = mean over repeats of Σ_k W1(P_real,k , P_θ,k) / IQR(P_real,k)` over speed, gap and headway
  (W1 = Wasserstein-1 distance), on Town04 highway lanes.
- Best setting s = 0 %, d = 1 m: J 0.97 vs 1.03 for the default (grid range 0.97–1.28), a small gain.
- Reason: CARLA vehicles stay near a target speed tied to the limit (99 % of speeds ≤ 31 m/s, while 10 % of
  real speeds exceed 33 m/s), and the median headway stays 2.0–2.4 s against 1.6 s in real traffic. CARLA's
  traffic realism is limited by its driving model, not by these settings.

### 5.7 E7 / E7c: does calibrated traffic change transfer?

The 225 normal-driving slots that were normal in the full run were regenerated with the calibrated setting
(190 clips, 171 normal) and, as a **control**, once more with the default setting (217 clips, 199 normal).
156 slots normal in all three runs form the training sets (with the same 1,140 crash/near-miss clips).

| Comparison (Δ AP) | Nexar public | Nexar private | CCD |
|---|---|---|---|
| CARLA only: calibrated − default | −0.004 | −0.013 | **+0.035\*** |
| CARLA only: re-run − default (noise) | +0.005 | +0.012 | **+0.008\*** |
| CARLA only: calibrated − re-run | −0.009 | **−0.024\*** | **+0.027\*** |
| CARLA + 10 % real: calibrated − default | +0.007 | +0.001 | −0.005 |
| CARLA + 10 % real: re-run − default (noise) | **−0.015\*** | −0.002 | **+0.020\*** |
| CARLA + 10 % real: calibrated − re-run | **+0.021\*** | +0.004 | **−0.025\*** |

Re-running with **unchanged** settings already gives "significant" changes of about the same size as
calibration, and calibration's effect changes sign between setups. The bootstrap over test videos treats the
generated training clips as fixed, so it cannot separate the two. **Conclusion: no consistent effect of
calibration beyond re-simulation variability**, and ablations that regenerate simulator data need a
re-simulation control.

### 5.8 E6: conditions (Nexar)

Per-condition AP varies more between Nexar's two test sets than between training regimes (highway clips:
CARLA-only 0.85 public vs 0.57 private; real-only 0.71 vs 0.56); the dark and rain groups are small. No
condition-specific conclusion is drawn.

---

## 6. Conclusions

1. **Measured labels matter**: 41 % of simulated clips did not end as scripted.
2. **The value of simulated crashes depends on the benchmark**: CARLA-only training is worth at least 10 % of
   the real data on Nexar but is below chance on CCD; adding CARLA to real data gives at most a small Nexar gain
   and costs CCD AP at every fraction.
3. **A reversed cue explains the split**: near and dense scenes mean danger in CARLA and on Nexar but mark
   normal clips on CCD; removing these cues removes CARLA's below-chance failure on CCD (E8).
4. **Benchmark hygiene**: CCD's official split leaks source videos (crash and normal), and its two classes
   differ in recording quality; use source-grouped splits and paired tests.
5. **Traffic calibration**: tuning two Traffic Manager parameters barely changes CARLA's traffic, and its effect
   on transfer is within re-simulation noise. Simulator ablations need re-simulation controls.
6. **Sensors**: radar, LiDAR and depth add a lot inside the simulator (0.811 → 0.972), an upper bound only.

---

## 7. Problems found and fixed (honest record)

Three independent multi-agent claim checks (about 900 claims checked against code and result files; 29, then
74, then 23 confirmed issues) found real problems. All were fixed and **every affected experiment was rerun**:

| Problem | Effect | Fix |
|---|---|---|
| E7 regenerated slots had a different weather and traffic density than their partners (family-order offset) | E7 confounded | generator option `--match-run`; slots regenerated with identical conditions |
| CCD normal clips come in triples from one video; the "grouped" split still leaked them | CCD scores of real-trained models inflated | normal triples grouped; all 65 runs retrained |
| CCD-protocol AP dropped the lowest recall point | AP off by up to 0.004 | port now identical to UString (unit test) |
| float32 rounding put the event frame "before the event" for 582 of 1,500 CCD crashes | 0.1 s leak | time-to-event rounded to the millisecond |
| "CCD official split" column scored clips that were in the training data | invalid numbers | column removed |
| Bootstrap p-values depended on which other tests were run | not reproducible | one seeded stream per comparison |
| `train.py` was never committed (`.gitignore` rule `models/`) | repo could not train | rule fixed |
| Earlier claims ("CARLA hurts mainly other-vehicle crashes", the first E7 result, "calibration makes no difference at all") | overclaims | corrected or removed in the paper |

Other incidents (CARLA client crashes and hangs, the 40 GB storage cap, the moved datasets folder) are logged
in `docs/INCIDENTS.md`.

---

## 8. Limitations

- One model family (GRU on tracked boxes and optical flow); end-to-end video models may transfer differently.
- One simulator, hand-designed scenario families, five seeds, one held-out town.
- The real traffic reference is small (ten 2-minute roadside sequences around accidents).
- Sensor results are an in-simulation upper bound.
- The crash-type finding is correlational (no other-vehicle crash families in the generator).
- Near-miss positives (in CARLA and Nexar, not in CCD) were not tested as a cause of the benchmark difference.

---

## 9. Novelty and prior work

A prior-art search (34 agents, over 240 queries, more than 50 papers read) found **no paper that already ran this experiment**,
but several close ones that the paper cites and positions against: Kim et al. (GTA V crashes vs real, AAAI 2019
and MVA 2021), Schoonbeek et al. (IV 2022), sg2vec, CARLA-Collide, NSF-HRPT, CURVE, BADAS (Nexar team),
DeepAccident, ACCIDENT, Chen et al. 2026, STAGNet/VAGNet, Hickert et al. 2026 (calibration).

- The original name "CrashTwin" is already used (Chen et al., arXiv:2606.28757), so the paper is **MetriCrash**.
- What is new is the combination: measured three-way labels, the controlled three-arm matched-fraction study on
  Nexar and CCD, the reversed-cue diagnosis with the E8 test, the CCD split audit (incl. normal triples) and the
  re-simulation control for E7.
- **Do not write "first" or "no prior work"** until Kim et al., MVA 2021 has been read (paywalled).

---

## 10. Deliverables and where they are

| Item | Path (in `C:\CARLA_Project\crashtwin`) |
|---|---|
| Paper (8 pages, IEEE) | `paper\latex\main.pdf` (sources in `paper\latex`, numbers generated by `paper\build_paper.py`) |
| Slide deck (16 slides) | `docs\MetriCrash_results_20261111.pptx` (source `docs\deck_src`) |
| This report | `docs\MetriCrash_project_report.md` and `.pdf` |
| Final results | `C:\CARLA_Project\outputs\results_final2`, runs in `outputs\experiments_final2` |
| Lean results kit (Git LFS, 246 MB) | `results_kit\metricrash_results_final2_20261111.zip` |
| Orchestrator of the final run | `scripts\final_run2.py` |
| Incident log, briefing | `docs\INCIDENTS.md`, `CLAUDE.md` |

Superseded but kept: `outputs\experiments`, `outputs\results` (30 Oct, 2 seeds) and `outputs\experiments_final`,
`outputs\results_final` (first final run, before the fixes). Do not use their numbers.

Rebuild the paper: `$env:CRASHTWIN_RESULTS="results_final2"; .venv\Scripts\python.exe crashtwin\paper\build_paper.py`
then `tools\tectonic\tectonic.exe -X compile crashtwin\paper\latex\main.tex`.

---

## 11. Timeline

| Date | Work |
|---|---|
| 29 Oct | generator v2, pilot (243 clips), full run started |
| 30 Oct | first results (2 seeds), storage cap at 40 GB, repo on GitHub with results kit |
| 11 Nov day | cap raised, full run completed (3,300 slots), 5 seeds, traffic calibration, prior-art check, renamed MetriCrash, paper drafted |
| 11 Nov evening | claim check found 4 real problems → all fixed, everything rerun (final run 2) |
| 11 Nov night | proximity-cue analysis, E8, E7 re-simulation control, two more claim checks, 8-page paper, deck, results kit, commits |
| 12 Nov | this report |

---

## 12. What is pending

The research work is **complete**; nothing is still running. Remaining steps for you:

1. **Push to GitHub** (blocked for me by the permission check). In PowerShell:
   `cd C:\CARLA_Project\crashtwin` then `git push origin main` (uploads 2 commits and the 246 MB results kit).
2. **Read Kim et al., MVA 2021** before any novelty claim.
3. **Nexar licence review** with your supervisor before publishing or sharing.
4. **Choose the venue** (IEEE IV / ITSC, 8 pages incl. references; or arXiv first).
5. Security and housekeeping: delete the exposed Hugging Face token "carla-pc"; log your GitHub account out of
   this shared PC (`git credential-manager github logout adarshlaxman`); fix the PC clock (1 hour behind).
6. Optional future science: other-vehicle crash families in the generator; data-driven traffic agents instead of
   Traffic Manager tuning; an end-to-end video model.
