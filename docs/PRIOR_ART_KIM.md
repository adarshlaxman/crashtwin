# Prior-art check: Kim et al. (AAAI 2019, MVA 2021) vs MetriCrash

12 November 2026. This closes the open item "read Kim et al., MVA 2021 before claiming anything is new".

## What was read (both in full)

| Paper | Source |
|---|---|
| H. Kim, K. Lee, G. Hwang, C. Suh, "Crash to Not Crash: Learn to Identify Dangerous Vehicles Using a Simulator", AAAI 2019 (8 pages) | The authors' own PDF, linked from their project page |
| Same authors, "Predicting vehicle collisions using data collected from video games", *Machine Vision and Applications* 32(4), article 93, 2021, doi:10.1007/s00138-021-01217-2 (15 pages) | Springer PDF via PES University access (`docs/paper3.pdf`, kept local only; see the end of this file) |

The MVA paper is the journal extension of the AAAI paper: same GTA V generator, same real data, plus more experiments.

## What Kim et al. did

| Aspect | AAAI 2019 | Added in MVA 2021 |
|---|---|---|
| Simulator | GTA V via Script Hook V; data collected for 72 hours on one computer | – |
| How crashes are made | A random nearby car is set "out of control" while the ego car cruises without evading. `Is_My_Car_Colliding()` detects the crash, and the 20 frames before it form an accident scene. | Details: a car within 100 m is set out of control every 5 s; scenes closer than 20 s apart are thinned out |
| Normal scenes | Normal game traffic, all labelled negative, with no outcome check | Collected when a normal car comes within **30 m** (the average distance of crashing cars), **so that "distance information" alone cannot separate the classes**. They show that safe and dangerous vehicles have similar position distributions. |
| Labels | Per vehicle: the colliding car is positive, all others negative. No near-miss class. Relabelled by constant-turn-rate-and-acceleration (CTRA) path prediction. | Also a constant-curvature model (CCA), and **probabilistic labels** (100 Monte Carlo paths with process noise). The noise variances were "determined such that the performance in the real world is maximized". |
| Task, model | Per-vehicle "dangerous" classifier from 3 frames + a box mask, up to 1.8 s ahead; modified VGG16 | Class-weighted loss; ResNet50 check; 1–6 input frames; forward vs backward image translation |
| Real data | YouTubeCrash: 122 YouTube dashcam videos, giving 122 accident and 100 non-accident 2-second scenes. Training set 61 + 50 scenes, the rest is the test set. Boxes drawn by hand. | Same |
| **Experimental arms** | The same classifier trained **only on YouTubeCrash** or **only on GTACrash**, tested on the YouTubeCrash test set | Same two arms. They vary the amount of **game** data (¼ vs all of GTACrash, Table 4), **never the amount of real data**, and **never train on game + real data together**. Combined training is only mentioned in their related work. Unlabelled YouTube videos are used only to fit the CycleGAN image mapping. |
| Main results (AUC on YouTubeCrash) | Real-trained 0.8730 vs game-trained 0.9086 (RGB + boxes); 0.9164 with adaptation; missed detections −18.5 % at TTC 1.6–1.8 s | Best 0.9196 (feature + CTRA label adaptation with noise); missed detections **−23.2 %** at TTC 1.6–1.8 s; ¼ of GTACrash still beats real-only |
| Statistics | Single numbers; no seeds, confidence intervals or tests | Same |
| Box-size finding | The box-size-only classifier is best when the collision is less than 0.8 s away | Same |
| Negative transfer, second benchmark, sensors, calibration, re-simulation | None | None. Their own novelty claim is different from ours: "the first vision-based CPS" that also identifies **which vehicle** is dangerous. |

## Verdict for each MetriCrash contribution

| MetriCrash contribution | Verdict after reading both papers |
|---|---|
| Measured three-way outcome (crash / near-miss / normal + invalid band) for every run | **Partly prior.** Detecting the collision to define a simulated accident is prior. Measured near-misses, verified normal clips and the invalid band are ours. |
| Simulator-only vs real-only with one fixed model | **Prior** (Kim et al., one small benchmark) |
| **Combined** simulator + real training at **nested matched real-data fractions** on **two public benchmarks**, 5 seeds, paired tests | **Not in Kim et al.** (confirmed in the MVA full text) |
| Benchmark-dependent transfer: CARLA helps on Nexar, hurts on CCD | **Not in Kim et al.** (they report only gains, on one benchmark) |
| Reversed proximity cue and E8 | **Not in Kim et al.** Closely related idea, now cited: Kim et al. **designed their game negatives against a distance shortcut**. We show such proximity cues reverse between real benchmarks, and test it by removing them. |
| CCD split audit, sensor upper bound, traffic calibration, re-simulation control | **Not in Kim et al.** |

**Conclusion:** the paper's contrast sentence stands as written: "Unlike the transfer studies, we compare simulator-only, real-only and combined training with one fixed model and input set at matched real-data fractions on two real benchmarks." No reviewer can point to Kim et al. for combined training or real-data fractions.

## Changes made to the paper (still 8 pages, no layout warnings)

1. `related.tex`, the Kim et al. sentence:
   - Before: "...and compare against training on real dashcam crashes."
   - Now: "...and find game-only training beats real-only training of the same classifier; they sample game negatives near the ego car so distance alone cannot separate the classes [kim2021games]."
2. `related.tex`, the contrast sentence no longer suggests that only we fixed the model (see above).
3. `refs.bib`, `kim2021games`: volume 32, number 4, article 93 added.

**Wording rule from now on:**
- "First" and "no prior work" are still best avoided; reviewers dislike them, and the paper does not need them.
- If a novelty sentence is wanted, this one is accurate: "To our knowledge, no prior study compares simulator-only, real-only and combined training at matched real-data fractions on two real accident-anticipation benchmarks."

## The downloaded PDFs

`docs/paper1.pdf` to `docs/paper4.pdf` are all this same MVA 2021 paper:

| File | Content |
|---|---|
| `paper1.pdf` | The Springer PDF without a text layer |
| `paper2.pdf` | A browser print of the Springer article page |
| `paper3.pdf` | The Springer PDF with text |
| `paper4.pdf` | A browser print of the ResearchGate page |

They are copyrighted by Springer, so `.gitignore` now keeps `docs/paper*.pdf` out of git. They stay on this PC only.
