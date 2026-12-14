# Reviewer guide

This repository holds everything behind the numbers of the manuscript *NeuroDrive: A Multilayer Perceptron Framework for Two-Stage Calibration of VISSIM Wiedemann 74 Parameters at a Motorcycle-Dominated Signalized Intersection* and its supplementary materials. The checklist below follows the order of the research flow.

## 15-minute path

1. `pip install -r requirements.txt`
2. `python scripts/run_all.py` (about 3 minutes). It recomputes the target volumes from the survey, checks the training data, retrains the networks, reads the weights, repeats the Stage A and Stage B searches and the verification, and runs 8 tests against the manuscript values.
3. Open `docs/WORKFLOW_MAP.md` to see which function and file belongs to each of the 14 steps of Figure 1.

## From the manuscript to the files

| Item | Where |
|---|---|
| Table 1 field data per approach | `data/01_survey/` ; recomputed by `scripts/01_field_targets.py` |
| Table 2 parameters and bounds | `neurodrive/config.py` |
| Table 3 cross-validation of six architectures | `results/cross_validation/round2_repeated_cv_summary.csv` (per split: `round2_repeated_cv.csv`) ; 14-8-1 recomputed by `scripts/07_select_architecture.py` |
| Table 4 discharge volume error | `results/verification/tab_verifikasi_naskah.csv` ; recomputed from the raw VISSIM counts by `scripts/13_verify.py` |
| Figure 1 flowchart, Figure 2 network | `results/figures/Fig1_flowchart.png`, `Fig3_network_14-8-1.png` |
| Figure 3 parameter effects | `results/parameter_effects/round2_effects.csv`, `round2_p3_profile.csv` ; figure `Fig5_parameter_effects.png` |
| Figure 4 verification | `results/figures/Fig7_VISSIM_verification.png` |
| Table SM1 step-function table, Listings SM1-SM2 | `docs/WORKFLOW_MAP.md`, `reference/neurodrive_single_file.py`, `neurodrive/workflow.py`, `neurodrive/search.py` |
| Table SM2 excerpt of a count sheet, Figure SM1 | `data/01_survey/survey_counts_5min_Charitas.xlsx` sheet `Data 5 menit`; `results/figures/Fig2_site_overlay.jpg` |
| Table SM3 training data composition | `data/04_vissim_runs/training/training_data_410_points.csv` (`scripts/05_check_training_data.py`) |
| Table SM4, Figure SM2 architecture selection | `results/cross_validation/` ; `Fig4_architecture_comparison.png` |
| Table SM5, SM9, Listing SM2 Stage B and P3 sweep | `data/04_vissim_runs/P3_sweep/`, `results/stageB_search/` ; `scripts/14_stage_B.py` |
| Table SM6 parameter effects | `results/parameter_effects/round2_effects.csv` |
| Figure SM3, Table SM7 weight matrix and neurons | `results/weights/MLP_weights_14-8-1_Charitas.xlsx`, `round2_W1_south_volume_m0.csv`, `example_hb81a.json`, `Fig6_weight_matrix.png` |
| Table SM8 candidate sets and costs | `results/stageA_search/round2_de_candidates.csv` ; `scripts/11_stage_A.py` |
| Table SM10 standardization scheme test | `results/weights/standardization_scheme_test_summary.csv` |

## What cannot be re-run, and why

VISSIM simulation (steps 2-4 and 12) needs VISSIM 8, a licence and the network file, which are not distributed. Their outputs are in `data/04_vissim_runs/` and the verification (step 13) is recomputed from the raw VISSIM counts. The reference COM code is in `vissim_interface/`. Other limitations are listed in `docs/REPRODUCIBILITY.md`.
