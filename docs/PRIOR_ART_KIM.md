# Prior-art check: Kim et al. (AAAI 2019, MVA 2021) vs MetriCrash

12 November 2026. This answers the open item "read Kim et al., MVA 2021 before claiming anything is new".

## What was read

| Paper | What was read |
|---|---|
| H. Kim, K. Lee, G. Hwang, C. Suh, "Crash to Not Crash: Learn to Identify Dangerous Vehicles Using a Simulator", AAAI 2019 | **The full text** (all 8 pages), from the authors' own PDF linked on their project page (sites.google.com/view/crash-to-not-crash) |
| Same authors, "Predicting vehicle collisions using data collected from video games", *Machine Vision and Applications* 32(4), 2021, doi:10.1007/s00138-021-01217-2 | **Only the abstract and metadata.** The full text is behind Springer's login. Semantic Scholar lists no open copy, the KAIST repository page did not load, and CORE refused access. |

The MVA 2021 paper is the journal extension of the AAAI 2019 paper: same authors, same GTA V generator and the same kind of domain adaptation. Its abstract reports at least **23.2 %** fewer missed detections than classifiers trained only on scarce real data, at a time to collision of 1.6–1.8 s. The AAAI version reports 18.5 % for the same window.

## What Kim et al. did (from the AAAI 2019 full text)

| Aspect | Kim et al. |
|---|---|
| Simulator | GTA V, controlled through Script Hook V; data were collected for 72 hours on one computer |
| How crashes are made | At random times, half the runs switch to an "insane driving mode": a random nearby car is set "out of control" while the ego car cruises at constant speed without evading. A crash is detected with the game function `Is_My_Car_Colliding()`, and the 20 frames before it form an accident scene. The other half of the runs is normal game traffic. |
| Labels | Per vehicle: the car that hits the ego is positive, all other cars negative. Every vehicle in a normal-mode scene is labelled negative without any outcome check. There is **no near-miss class**. Labels are then refined with a constant-turn-rate-and-acceleration (CTRA) path prediction: a vehicle is positive only if its predicted path meets the ego's path. The authors call the raw simulator labels "very noisy", because GTA's rule-based drivers do not behave like human drivers. |
| Task and model | Classify whether each vehicle is dangerous, from 3 frames (0.1 s apart) plus a box mask, up to 1.8 s ahead. Model: a modified VGG16 (also ResNet50). Metrics: AUC, and missed-detection rate at a false-alarm rate of 0.15. |
| Real data | **YouTubeCrash**: 122 YouTube dashcam videos giving 122 accident and 100 non-accident 2-second scenes. The training set is 61 accident and 50 non-accident scenes; the rest is the test set. Boxes were drawn by hand. CCD, DAD and Nexar are not used. |
| Experimental arms | **Two arms with the same classifier:** trained on YouTubeCrash only, or on GTACrash only, both tested on the YouTubeCrash test set. There is **no combined (game + real) training and no varying amount of real data.** |
| Results (AUC, real-trained vs game-trained) | Box size only: 0.8766 vs 0.8812. CNN on boxes: 0.8708 vs 0.8992. CNN on RGB + boxes: 0.8730 vs 0.9086, rising to 0.9164 with feature and label adaptation. With ResNet50: game-trained 0.9097 (0.9241 with adaptation) vs best real-trained 0.8776. Missed detections drop by 18.5 % at time to collision 1.6–1.8 s. |
| Statistics | Single numbers. No seeds, confidence intervals or significance tests are reported. |
| Analysis | No case where game data hurts is reported, and only one real benchmark is used. They identify the "key visual factors" the game-trained model uses (wheel angle, orientation, velocity). They note that **box size alone is the best predictor when the collision is less than 0.8 s away**. |
| Other | Camera only. No traffic calibration, no held-out maps, no re-simulation control. Feature adaptation maps real images to the game domain at test time with a CycleGAN. Stated limit: GTACrash misses some real accident types (for example sudden stops). |

## Verdict for each MetriCrash contribution

| MetriCrash contribution | Overlap with Kim et al. | Verdict |
|---|---|---|
| Generator with **measured** labels | Kim et al. also detect the collision to define an accident scene, so measuring "a crash happened" is **prior**. They do not measure near-misses, do not check that normal scenes are safe, and relabel by path prediction. | **Partly prior.** Claim a measured **three-way** outcome (crash / near-miss / normal, plus an invalid band) for every run, kept under its measured label. Do not claim "first generator with measured labels". |
| Simulator-only vs real-only with one fixed model | Done by Kim et al. (AAAI Table 2), on one small benchmark. | **Prior.** Our additions are the **combined** arm, nested matched real-data fractions, two public benchmarks (Nexar, CCD), 5 seeds and paired tests. The AAAI version has none of these; whether MVA 2021 added combined training or real-data amounts is **unknown** until its full text is read. |
| Benchmark-dependent transfer, reversed proximity cue, E8 | Kim et al. report only positive transfer on one benchmark. | **Not covered by Kim et al.** Their finding that box size alone predicts imminent collisions on real dashcam crashes **supports** our view: proximity is a sensible danger cue in real driving and on Nexar, and CCD is the outlier. |
| CCD split audit (leaked sources, normal triples, recording bias) | Not covered. | Not covered by Kim et al. |
| Sensor upper bound, traffic calibration, re-simulation control | Not covered: camera only, no calibration. Their remark that the game's rule-based drivers make labels unrealistic relates to our finding that CARLA's Traffic Manager driving model limits traffic realism. | Not covered by Kim et al. |

## What was changed in the paper

`paper/latex/sections/related.tex` (still 8 pages, no layout warnings):

1. Kim et al. are now described precisely: "...refine the simulator-derived labels, which they call noisy, with predicted vehicle paths, and find game-only training beats real-only training of the same classifier."
2. The contrast sentence no longer suggests that only we fixed the model: "Unlike the transfer studies, we compare simulator-only, real-only and combined training with one fixed model and input set at matched real-data fractions on two real benchmarks."

The paper contains no "first", "novel" or "no prior work" claims (checked by search).

## What is still open

**Read the MVA 2021 full text.** Download it through the PES University library: Springer, doi 10.1007/s00138-021-01217-2. Then check one question only: **does it train on game + real data together, or vary the amount of real data?**

- **If no:** the paper's contrast sentence stands as written.
- **If yes:** change it to "Extending Kim et al. [kim2021games], ..." and say what we add: nested matched fractions, two public benchmarks, seeds and paired tests, and the negative-transfer analysis.

Until then, keep the rule: no "first" or "no prior work" wording.
