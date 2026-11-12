# Nexar dataset licence review (decision D6)

Prepared 12 November 2026. This is a reading of the licence text against what the project actually did. It is **not legal advice**, and university rules may add requirements.

**Status: completed on 12 Nov 2026, on the author's instruction.**
- The recommended answers in section 5 were adopted, and the actions in section 7 were carried out.
- The supervisor has not been asked. Their column in section 6 is left open for an optional confirmation.

## 1. Short answer

On our reading, **the MetriCrash use of the Nexar data meets every condition of the licence.**

| Item | Status |
|---|---|
| Attribution | Done |
| Commercial use | None |
| Use of Nexar data | Only to train and test collision-**warning** models |
| Nexar frames | None shown anywhere |
| Re-identification | No attempt |

Three questions (section 5) were decided on 12 Nov 2026 (section 6), and the follow-up actions are done (section 7). The most important rule: if the repository or the results kit is ever shared, the Nexar licence notice must go with the Nexar-derived files.

## 2. The licence

- **Name and source:** "Nexar Open Data License", © 2025 Nexar Inc. A local copy is in `datasets/real_nexar/LICENSE`.
- **How the data were obtained:** through the Hugging Face dataset `nexar-ai/nexar_collision_prediction`. Access is gated: the requester gives name, institution and topic, and ticks "I have read and agree to the Nexar Open Data License".
- **Grant:** free of charge, to use, copy, modify and distribute the dataset, under the conditions and ethical-use restrictions below.

## 3. What the project did with Nexar data

**What we did:**
- Ran the frozen YOLO11s + ByteTrack detector and tracker on the videos at 10 Hz, and computed 83 camera features per frame. These features are object boxes and their motion within a clip.
- Trained crash-anticipation models on 10–100 % of the Nexar training videos (experiments E2, E3, E8).
- Tested all models on the official public and private test sets with Nexar's own scoring (mAP).
- Broke the results down by Nexar's light, weather and scene tags (E6).
- Analysed which visual cues mark crashes (proximity-cue analysis).

**What we did not do:**
- No Nexar data were used to build, tune or train the CARLA generator or its traffic. The traffic calibration used Accid3nD.
- No Nexar frames appear in the paper, the slides, the reports or the repository.
- No attempt was made to identify people, vehicles, plates or places.
- No commercial use, sale or weapons-related use.

**Where Nexar-derived files are:**
- `results_kit/metricrash_results_final2_20261111.zip` in the **private** GitHub repo. It holds:
  - the Nexar feature cache `outputs/processed/features/nexar.npz` (35 MB);
  - the Nexar index with labels (`outputs/index/nexar*.csv`, `nexar_meta.csv`);
  - per-video predictions (`pred_nexar_test_*.npz`).
- The earlier 30 Oct kit also holds Nexar tracks.
- The raw videos stay only in `datasets/real_nexar` on the lab PC.

## 4. Clause-by-clause check

| Clause (licence wording, shortened) | Our use | Assessment | Action |
|---|---|---|---|
| **Attribution:** published work must cite "Moura, D. C., Zvitia, O. *Nexar Collison Dataset*. Hugging Face, 2025, URL" | The paper cites exactly this entry (`nexar2025dataset`, with the licence's own spelling "Collison") and also the dataset paper the dataset card asks for (Moura, Zhu, Zvitia, arXiv:2503.03848) | Meets the condition | Keep both citations in every version, including slides or posters that show Nexar results |
| **Redistribution** must keep the copyright notice, the conditions and the disclaimer | Nexar-derived features, labels and predictions are in the results kit, in a **private** repo. Nothing has been given to anyone else. | No redistribution so far. Derived features are arguably a "modified" form of the dataset. | If the kit or repo is ever shared or made public, either add `datasets/real_nexar/LICENSE` and the attribution to the kit, or leave the Nexar-derived files out of the shared version |
| **No resale** or redistribution for profit without consent | None | Meets the condition | – |
| **Malicious systems:** not to develop or train systems "intended to cause harm, engage in unsafe driving, or simulate unsafe behavior" | Nexar data train and test only a collision-**warning** model, which is the dataset's stated goal ("help build models to predict the time of collision"). The project does simulate crashes in CARLA, but **no Nexar data were used to develop or train the simulator or its scenarios.** | Our reading: compliant. The restriction is on what the dataset is used for, and warning of crashes is safety work. | **Supervisor to confirm** (question 1) |
| **Deepfakes and misinformation** | No media were generated from Nexar data | Meets the condition | – |
| **Privacy:** no re-identification of people, vehicles or other entities, including "surveillance, tracking, or reverse engineering of anonymized data" | Multi-object tracking (ByteTrack) links detection boxes **within one clip** to measure their motion. No identities, plates or faces are recognised, and nothing is linked across clips or to real persons. | Our reading: compliant. The clause targets identifying entities, and short-term box tracking does not do that. The word "tracking" appears in the clause, so it is worth a sentence in the paper's ethics or data statement. | **Supervisor to confirm** (question 2); optional one-line data statement |
| **Weaponisation** | None | Meets the condition | – |
| **Exploitative practices** (for example predatory insurance) | None | Meets the condition | – |
| **Compliance with laws** | Research use at a university | Meets the condition, subject to university rules | – |
| **Disclaimer** ("as is", no warranty) | – | No obligation on us | – |

**Related licences** (not Nexar, but they affect the same sharing decision):
- The 30 Oct results kit contains the **YOLO11s weights (Ultralytics, AGPL-3.0)**. Sharing them publicly brings AGPL obligations.
- CCD and Accid3nD have their own terms, which this memo does not review.

## 5. Questions for the supervisor (recommended answers)

1. **Is safety-oriented crash anticipation research, together with a crash simulator that never uses Nexar data, acceptable under the "simulate unsafe behavior" clause?**
   *Recommended: yes.* Nexar data are used only for warning models, which is the purpose Nexar itself sets for the dataset. Optionally, ask Nexar to confirm (the dataset card names the authors), which removes any doubt before publication.
2. **Is within-clip object tracking for motion features acceptable under the privacy clause?**
   *Recommended: yes*, with a one-line data statement in the paper: "Nexar videos were processed only to detect and track road users within each clip; no attempt was made to identify people or vehicles."
3. **Can the repository or results kit be made public?**
   *Recommended:* keep the repository private while the paper is under review. For a public release, publish:
   - the code;
   - the CARLA-only data (the 12 sample videos and the generator are fine);
   - the results kit **without** the Nexar-derived files and YOLO weights, **or** with the Nexar `LICENSE` and attribution added.

## 6. Decision record

| Decision | Adopted on 12 Nov 2026 (author's instruction) | Supervisor confirmation (optional) |
|---|---|---|
| Q1 "simulate unsafe behavior" clause | **Compliant.** Nexar data are used only for collision-warning models and never to build or train the simulator. Written confirmation from Nexar is optional (draft in section 8). | |
| Q2 tracking and privacy | **Compliant.** Tracking is within a clip only, with no identification. A data statement was added to the paper. | |
| Q3 public release of repo / kit | **Repo stays private until publication.** Any shared or public kit carries `NEXAR_LICENSE.txt` and the attribution, or leaves the Nexar-derived files out. The AGPL YOLO weights (30 Oct kit) are not released publicly. | |

## 7. Actions taken (12 Nov 2026)

1. **Paper:** added this data statement to the Nexar paragraph of `paper/latex/sections/setup.tex`: "Under its licence, Nexar video is used only for warning models and processed only to track road users within a clip, with no re-identification." The paper is still 8 pages, with no layout warnings.
2. **Licence notice kept with the derived data:** `results_kit/NEXAR_LICENSE.txt` is a verbatim copy of the licence.
3. **Kit README:** `results_kit/README.md` now has a third-party data notice. It names the Nexar-derived files and requires the licence and attribution to travel with any copy.
4. **Future kits:** `scripts/make_results_kit.py` puts `NEXAR_LICENSE.txt` inside every new kit.
5. **Attribution:** already met. The paper cites both the licence's required entry and the dataset paper.
6. **Status:** decision D6 is updated in `docs/IMPLEMENTATION_PLAN.md`, `CLAUDE.md` and `docs/SETUP_NEW_MACHINE.md`.

## 8. Optional: request written confirmation from Nexar

This is only needed for extra certainty before publication. Send it from your university email to the dataset contact given in the Nexar dataset paper (arXiv:2503.03848) or on the Hugging Face dataset page.

> **Subject:** Use of the Nexar Collision Dataset in academic crash-anticipation research
>
> Dear Nexar team,
>
> I am a researcher at PES University. I use the Nexar Collision Dataset (under the Nexar Open Data License) in a research paper on dashcam collision anticipation. I would like to confirm that our use fits the licence's ethical-use terms:
>
> - The Nexar videos are used only to train and evaluate collision-**warning** models, with your official public/private test partitions and mAP metric.
> - Separately, we generate simulated crashes in the CARLA simulator for training. No Nexar data are used to build, tune or train the simulator.
> - Videos are processed only by an object detector and tracker within each clip; no attempt is made to identify people or vehicles.
> - The paper cites the dataset exactly as the licence requires, and no Nexar video or frames are redistributed.
>
> Could you confirm that this use is consistent with the clause on systems that "simulate unsafe behavior"?
>
> Thank you,
> Adarsh L, CAVE Labs, PES University
