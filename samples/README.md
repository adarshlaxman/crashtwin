# MetriCrash sample videos

These are 12 example clips from the full CARLA run (`full_20261029_182453`). The full run has 2,001 usable clips and takes 42 GB with all sensors (56 GB counting every CARLA run), which is too large for git. These 12 clips cover:

- all 5 crash families;
- 3 of the 4 near-miss families;
- 3 of the 4 normal-driving families;
- 6 towns, including the held-out test town Town05;
- all 8 weather settings.

![contact sheet](contact_sheet.jpg)

*Each tile is one frame from 0.3 s before the event; normal clips have no event, so their frame is from 5.7 s.*

## What each video is

- **Camera:** the ego car's front RGB camera, 1280×720 with a 90° field of view. It sits on the roof, 0.3 m ahead of the car's centre and 0.15 m above the roof, so part of the bonnet is visible.
- **Timing:** 10 seconds at 10 frames per second (100 frames), recorded in CARLA 0.9.15 synchronous mode. Each step is 0.1 s, with 0.01 s physics sub-steps.
- **Event:** in crash and near-miss clips the event happens between 6 and 9 s. This leaves at least 6 s of normal driving before it, for anticipation.
- **Label:** each clip's label is measured, not scripted.
  - **crash:** the collision sensor fired.
  - **near-miss:** the same other road user came within 1.5 m of the ego footprint, with a constant-velocity time-to-collision of 1.5 s or less, and there was no contact.
  - **normal:** the minimum time-to-collision stayed above 3 s.
  - A clip that met none of these was marked invalid and left out.
- **Only the video is here.** In the full dataset each clip also has depth, LiDAR, radar, IMU/GNSS, collision events, ground-truth actor tracks and a validation report. Those files are not included.

## The clips

| Video | Scenario family | Measured outcome | Town | Weather | Traffic | Event time |
|---|---|---|---|---|---|---|
| [C1_rear_end_s00000_a1.mp4](videos/C1_rear_end_s00000_a1.mp4) | C1_rear_end | crash | Town01_Opt | clear_noon | high | 6.1 s |
| [C2_cut_in_s00006_a1.mp4](videos/C2_cut_in_s00006_a1.mp4) | C2_cut_in | crash | Town10HD_Opt | rain_night | low | 7.7 s |
| [C3_junction_s00027_a1.mp4](videos/C3_junction_s00027_a1.mp4) | C3_junction | crash | Town03 | clear_sunset | medium | 6.3 s |
| [C4_vru_crossing_s00006_a1.mp4](videos/C4_vru_crossing_s00006_a1.mp4) | C4_vru_crossing | crash | Town02_Opt | cloudy_noon | high | 7.6 s |
| [C5_single_vehicle_s00064_a1.mp4](videos/C5_single_vehicle_s00064_a1.mp4) | C5_single_vehicle | crash | Town05_Opt (held-out test town) | fog_noon | medium | 7.3 s |
| [C1_rear_end_s00011_a1.mp4](videos/C1_rear_end_s00011_a1.mp4) | C1_rear_end | crash | Town05_Opt (held-out test town) | hard_rain_noon | medium | 6.9 s |
| [N1_rear_end_avoided_s00219_a1.mp4](videos/N1_rear_end_avoided_s00219_a1.mp4) | N1_rear_end_avoided | near-miss | Town04_Opt | hard_rain_noon | low | 7.3 s |
| [N3_junction_conflict_s00076_a1.mp4](videos/N3_junction_conflict_s00076_a1.mp4) | N3_junction_conflict | near-miss | Town02_Opt | clear_night | low | 7.6 s |
| [N4_vru_conflict_s00007_a1.mp4](videos/N4_vru_conflict_s00007_a1.mp4) | N4_vru_conflict | near-miss | Town03 | wet_noon | medium | 9.0 s |
| [R1_car_following_s00012_a1.mp4](videos/R1_car_following_s00012_a1.mp4) | R1_car_following | normal | Town01_Opt | clear_noon | medium | none |
| [R3_lane_change_s00002_a1.mp4](videos/R3_lane_change_s00002_a1.mp4) | R3_lane_change | normal | Town10HD_Opt | rain_night | medium | none |
| [R4_vru_nearby_s00002_a1.mp4](videos/R4_vru_nearby_s00002_a1.mp4) | R4_vru_nearby | normal | Town03 | cloudy_noon | low | none |

`samples.csv` holds the same list with the full clip ids.

## The CARLA environments used for the whole dataset

**Towns.** Each town was used in the full run (usable clips in brackets):

| Town | Type of road | Usable clips |
|---|---|---|
| Town01_Opt | small town, T-junctions, single lanes | 272 |
| Town02_Opt | small town with narrow streets | 225 |
| Town03 | city: multi-lane roads, roundabout, junctions | 435 |
| Town04_Opt | highway loop with a small town | 285 |
| Town10HD_Opt | dense downtown (high-detail map) | 403 |
| Town05_Opt | grid city with multi-lane roads (**held out**, test only) | 381 |

**Weather and lighting** (8 settings): clear_noon 245, cloudy_noon 260, wet_noon 262, hard_rain_noon 259, fog_noon 235, clear_sunset 243, clear_night 242 and rain_night 255.

- fog_noon uses our own fog settings.
- In the night settings all vehicles have their headlights on.

**Background traffic** comes from the CARLA Traffic Manager:

| Level | Vehicles | Pedestrians |
|---|---|---|
| low | 20 | 10 |
| medium | 40 | 30 |
| high | 70 | 50 |

The vehicle mix is car 62 %, motorcycle 12 %, van 10 %, bicycle 8 %, truck 6 % and bus 2 %.

**Scenario families.** There are 13 families. Each scenario is set up and triggered, but its outcome is not forced, and the label records what actually happened. The table gives the usable clips of each family, split by measured outcome:

| Family | Usable clips | crash | near-miss | normal |
|---|---|---|---|---|
| C1 rear-end | 77 | 74 | 0 | 3 |
| C2 cut-in | 66 | 43 | 4 | 19 |
| C3 junction | 72 | 55 | 11 | 6 |
| C4 pedestrian/cyclist crossing | 69 | 41 | 14 | 14 |
| C5 single-vehicle | 74 | 74 | 0 | 0 |
| N1 rear-end avoided | 200 | 148 | 39 | 13 |
| N2 cut-in avoided | 364 | 166 | 113 | 85 |
| N3 junction conflict | 274 | 202 | 46 | 26 |
| N4 pedestrian/cyclist conflict | 110 | 37 | 37 | 36 |
| R1 car following | 238 | 4 | 14 | 220 |
| R2 junction approach | 82 | 4 | 4 | 74 |
| R3 lane change | 274 | 2 | 1 | 271 |
| R4 pedestrian/cyclist nearby | 101 | 7 | 0 | 94 |
| **All** | **2,001** | **857** | **283** | **861** |

Many scenarios set up as near-misses ("avoided" or "conflict") really did crash, and the measured label says so. The scenario's intent is never used as the label.

These are synthetic CARLA renders with no real-world footage. They are kept in normal git rather than Git LFS, at about 43 MB in total, with every file under 7 MB.
