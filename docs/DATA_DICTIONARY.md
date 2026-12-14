# Data dictionary

All counts are vehicles; volumes are veh/h; lengths are m. Approach names: W-Rivai (Kapten A. Rivai, west), N-Sudirman (Jend. Sudirman Utara, north), E-Veteran (Veteran, east), S-Sudirman (Jend. Sudirman Selatan, south). Survey sheets use the short names Rivai, Utara, Veteran, Selatan. Movements: Kiri (left), Lurus (through), Kanan (right), U-turn.

## data/01_survey (step 1)
| File | Content |
|---|---|
| `survey_counts_5min_Charitas.xlsx` | Field survey, 06:00-10:00, original counts unchanged. Sheets: `Petunjuk` (how the sheet was prepared), `Rentang wajar` (plausible ranges), `Data 5 menit` (768 rows = 4 approaches x 4 movements x 48 intervals; 12 vehicle classes, MC/LV/HV, plausibility flag), `Ringkasan 15 menit`, `Uji normalitas`, `Uji kapasitas fisik`, `Pertanyaan surveyor` |
| `survey_geometry_signals_Charitas.xlsx` | Geometry, volume count forms, delay and queue forms, signal timing (APILL) of the same intersection |
| `counts_5min.csv` | Tidy export of `Data 5 menit`: approach, movement, time (interval), total |
| `field_targets.csv` | Target volume per approach (veh/h) |
| `field_movements.csv` | Volume per approach and movement (veh/h), the reference of the verification |
| `calibration_targets_S1.json` | Field condition S1 used for training and calibration: per approach target `volume` (equals `field_targets.csv`), `queue_len` (surveyed queue length, m), `volume_scale` (target volume divided by the VISSIM base input volume). The queue lengths and scales come from this file; they are not re-derived by a script in this repository |

## data/04_vissim_runs (steps 4, 5, 12, 14)
| File | Content |
|---|---|
| `training/training_data_410_points.csv` | 1,640 rows = 410 points x 4 approaches. `point` id, `approach`, `P1`-`P10` (see `neurodrive/config.py`), `sR sN sV sS` demand scales, `volume` (entry volume, mean of replications), `queue_len` (mean queue length), `group` (points of one sweep or design share a group and stay in one cross-validation fold). Points `kv06` and `kb16` are the VISSIM default driving-behavior set (P8 = P9 = 2), outside the search bounds on purpose |
| `P3_sweep/P3_sweep_vissim.csv` | Sweep of P3 in VISSIM on the initial Stage B set: `P3`, entry volume per approach, aggregate queue |
| `verification/<stage>/run_outputs_raw.csv` | VISSIM output per run and approach (`queue_len`, `volume`, `delay`, `travel_time`, parameters, demand scales) |
| `verification/<stage>/movement_discharge_runs.csv` | VISSIM data-collection counts per run: `object_id` 2 + 5i + j (approach i in Rivai, Utara, Veteran, Selatan; movement j in Kiri, Lurus, Kanan, U-turn), `kelas` ALL = all vehicle classes, `vehs` = vehicles in the 45-min measurement period |
| `verification/<stage>/verification_summary.csv` | Archived verification result per set. Column names are Indonesian: `lepas_*` discharge volume, `galat_*_%` error, `geh_lt5` number of movements with GEH < 5, `n_gerakan` movements assessed, `masuk_*` entry volume, `antrean_*` queue length, `lolos` pass |
Stages: `stageA_round1` (sets v8a-c), `stageA_round2` (r2a-d), `stageB` (hb81a, hb81b).

## results
| Folder | Content |
|---|---|
| `cross_validation/` | `round2_architecture_cv.csv` (one split), `round2_repeated_cv.csv` and `round2_repeated_cv_summary.csv` (five splits, Table 3), `round2_cvpred_<arch>.csv` (out-of-fold predictions); `reproduced_cv_volume.csv` is written by script 07 |
| `weights/` | `MLP_weights_14-8-1_Charitas.xlsx`: the trained networks behind the manuscript (input and output scaling, all members, all eight networks). `example_hb81a.json` and `round2_W1_south_volume_m0.csv`: worked example of Table SM7. `standardization_scheme_test_*.csv`: Table SM10. `reproduced_*` are written by script 08 |
| `parameter_effects/` | `round2_effects.csv` (effect of changing one parameter, MLP against VISSIM), `round2_connection_weight.csv`, `round2_p3_profile.csv`, `round2_analysis.json`; `reproduced_*` from script 10 |
| `stageA_search/` | `round2_de_candidates.csv`: differential-evolution candidates per architecture and seed (J8 in %) |
| `stageB_search/` | `tahapB_14-8-1_P3tetap10.csv` (candidates with P3 = 10 m), `tahapB_14-8-1_sens.json` |
| `verification/` | `tab_verifikasi_naskah.csv`: the verification table of the manuscript |
| `figures/` | Figures of the manuscript and supplement (PNG/JPG) |
Files named `round2_*`, `tahapB_*`, `tab_verifikasi_naskah.csv` and `Bobot_*` keep the names of the original analysis ("round 2" = the final 410-point model, "tahap B" = Stage B).
