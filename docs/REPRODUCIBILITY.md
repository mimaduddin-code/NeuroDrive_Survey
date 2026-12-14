# Reproducibility

## What reproduces exactly and what reproduces statistically

| Item | How to run | Result |
|---|---|---|
| Survey to target volumes (Table 1) | `scripts/01_field_targets.py` | exact (2,893.00; 3,871.50; 2,193.50; 3,814.75 veh/h) |
| Verification of the nine VISSIM sets (Table 4) | `scripts/13_verify.py` | exact; hb81a is the only set that passes (-2.75 %, 11/12 movements GEH < 5) |
| Worked example of the output neuron (Table SM7) | `tests/test_reproduction.py` | exact (3,805.02 veh/h for hb81a on S-Sudirman) |
| Stage A and Stage B searches (Table SM5, SM8) | `scripts/11_stage_A.py`, `scripts/14_stage_B.py` | same candidates and costs (22.25 % without and 23.32 % with D4 in J8; Stage B 1.07 %) using the archived weights |
| Cross-validation of 14-8-1 (Table 3) | `scripts/07_select_architecture.py` | means over the five splits agree: R2 0.951 (archived 0.9505), S1 R2 0.347 (0.347), cost rank correlation 0.517 (0.525). Single splits differ by up to 0.05 in S1 R2 |
| Retraining the eight networks | `scripts/08_train_networks.py` | not bit-identical (see below) |
| VISSIM simulations (steps 4, 12) | needs VISSIM 8 | not reproducible here |

## Why retraining is not bit-identical

Training uses L-BFGS with an iteration limit of 4,000 (`max_iter=4000`), and most members stop at that limit, so scikit-learn prints a ConvergenceWarning. A run that stops at the limit ends at a point that depends on floating-point details of the BLAS library, so another machine gives slightly different weights: retraining here gives 3,659.8 veh/h instead of 3,805.0 for the example above. The statistics (cross-validation) are stable; single predictions are not. This is also why the manuscript's numbers are tied to the archived weights. Scripts 10, 11 and 14 therefore load `results/weights/MLP_weights_14-8-1_Charitas.xlsx` by default; add `--retrain` to train from the data instead. Reading the training CSV needs `float_precision="round_trip"` (`neurodrive.read_data` does this) because the last digit of the data changes the L-BFGS result.

Supplementary Table SM10 documents the sensitivity to input perturbation and the choice of standardizing both inputs and output.

## Run it

```
pip install -r requirements.txt
python scripts/run_all.py            # steps 1, 5, 8, 10, 11, 13, 14 and the tests, about 3 min
python scripts/run_all.py --with-cv  # adds step 7 for 14-8-1
python -m pytest tests -q            # tests only (add --slow for the retraining test)
```
Two CPU cores, no GPU. Reference environment: Python 3.13, numpy 2.5.3, pandas 3.0.5, scipy 1.18.1, scikit-learn 1.9.1.

## Known limitations of the data and code

- The VISSIM network file (`.inpx`) is not distributed (software licence and file size); steps 2-4 and 12 cannot be re-run from this repository. The VISSIM outputs they produced are included.
- The survey workbook is included as received. 150 of the 768 five-minute rows carry a plausibility flag (for example "exceeds physical capacity", "empty cell", "U-turn Utara anomaly"). The surveyor confirmation and correction columns and the answer column of the sheet `Pertanyaan surveyor` (12 questions) are empty, so the targets are computed from the original counts, flagged rows included.
- Heavy vehicles (0.10-1.39 % of the flow) are not modeled.
- The queue-length targets and demand scales are read from `calibration_targets_S1.json`; their derivation from the survey forms is not scripted here.
- Two training points (`kv06`, `kb16`) lie outside the search bounds on purpose (VISSIM default set).
