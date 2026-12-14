# Workflow map: step, function, script, data, output

The 14 steps are those of Figure 1 of the manuscript. "Offline" means the step runs with the files in this repository; the VISSIM steps (2, 3, 4, 12) need VISSIM 8 on Windows and their results are archived in `data/04_vissim_runs/`.

| Step | What happens | Function (`neurodrive.`) | Script | Input | Output | Manuscript / supplement |
|---|---|---|---|---|---|---|
| 1 | Field survey to target volumes (mean of 48 five-minute intervals x 12) and movement volumes | `survey.read_survey_counts`, `field_targets`, `field_movements` | `scripts/01_field_targets.py` | `data/01_survey/survey_counts_5min_Charitas.xlsx` | `data/01_survey/counts_5min.csv`, `field_targets.csv`, `field_movements.csv` | Table 1, Table SM2 |
| 2 | Build the intersection network in VISSIM 8 (manual) | none | none (network file not distributed) | `data/01_survey/survey_geometry_signals_Charitas.xlsx` (geometry, signal timing) | VISSIM network | Figure SM1 |
| 3 | Latin hypercube design of P1-P10 and the four demand scales | `design.design_points` | none (generator; the 410 points actually run are in the training table) | bounds in `neurodrive/config.py` | design table | Table 2 |
| 4 | Simulate each point in VISSIM through COM, two replications | `vissim.run_vissim` (takes a user `simulate` function) | `vissim_interface/` (reference code, needs VISSIM) | design table | raw VISSIM output | |
| 5 | Average replications to one row per point and approach | `dataset.assemble_data`, `read_data`, `check_data` | `scripts/05_check_training_data.py` | `data/04_vissim_runs/training/training_data_410_points.csv` | integrity report | Table SM3 |
| 6 | MLP surrogate in matrix form (standardize, tanh layer, linear output, 5-member ensemble) | `network.NeuroDriveNetwork` | | | | Figure 2, Equations (2)-(8) |
| 7 | Choose the architecture by grouped 5-fold cross-validation over five splits | `validation.select_architecture` | `scripts/07_select_architecture.py [--all]` | training table | `results/cross_validation/reproduced_cv_volume.csv` | Table 3, Table SM4, Figure SM2 |
| 8 | Train the 8 networks (4 approaches x volume, queue), 5 members each, 129 weights per member | `network.train_all`, `export_weights`, `export_scaling` | `scripts/08_train_networks.py` | training table | `results/weights/reproduced_weights_long.csv` (5,160 values), `reproduced_scaling.csv` | Figure SM3, Table SM7 |
| 9 | Adequacy condition (CV R2, cost rank correlation, effect directions) | `validation.quality_adequate` | | step 7 and 10 results | yes/no | |
| 10 | Read the weights: analytical derivatives and connection weights | `interpret.read_weights` | `scripts/10_read_weights.py` | trained networks | `results/parameter_effects/reproduced_jacobian.csv`, `reproduced_connection_weight.csv` | Figure 3, Table SM6 |
| 11 | Stage A: differential evolution on the MLP, cost J8, with and without the D4 constraint | `search.stage_A` | `scripts/11_stage_A.py` | trained networks, targets | `results/stageA_search/reproduced_stageA_candidates.csv` | Table SM8 |
| 12 | Simulate the proposed sets again in VISSIM | `vissim.run_vissim` | `vissim_interface/runners/` | proposed sets | `data/04_vissim_runs/verification/*/` | |
| 13 | Verify: total volume error <= 5 %, GEH < 5 on >= 85 % of movements >= 50 veh/h | `verification.verify`, `movements_from_datacollection`, `geh` | `scripts/13_verify.py` | verification runs, `field_movements.csv` | `results/verification/reproduced_verification.csv` | Table 4, Figure 4 |
| 14 | Stage B: P3 from a direct VISSIM sweep, then DE on the other nine parameters | `search.choose_P3`, `stage_B` | `scripts/14_stage_B.py` | `data/04_vissim_runs/P3_sweep/P3_sweep_vissim.csv`, trained networks | `results/stageB_search/reproduced_stageB_candidates.csv` | Table SM5, SM9, Listing SM2 |

`neurodrive.workflow.run_neurodrive` chains steps 7-14 (Listing SM1). `scripts/run_all.py` runs the offline steps and the tests.

## Where the file `neurodrive.py` of the supplement went

The supplement prints the functions as one file, `neurodrive.py`. `reference/neurodrive_single_file.py` is that file. The package `neurodrive/` is the same code split by step (module names above), with two additions: prediction in plain numpy (so trained weights can be loaded without scikit-learn) and `archived.load_archived_model`.
