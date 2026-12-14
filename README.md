# NeuroDrive_Survey

Code, data and reproduction tests for **NeuroDrive: A Multilayer Perceptron Framework for Two-Stage Calibration of VISSIM Wiedemann 74 Parameters at a Motorcycle-Dominated Signalized Intersection** (field-survey calibration at the Charitas intersection, Palembang; submitted to the International Journal of Technology). Indonesian version: [README_ID.md](README_ID.md).

A multilayer perceptron with one hidden layer of eight neurons (14-8-1) stands in for VISSIM 8 while the ten Wiedemann 74 parameters P1-P10 are searched. Stage A searches all ten parameters on the network; Stage B fixes the minimum look-ahead distance P3 at 10 m from a direct VISSIM sweep and searches the other nine. The final set (hb81a) has a total discharge volume error of -2.75 % and GEH < 5 on 11 of 12 movements.

## Start here

```
pip install -r requirements.txt
python scripts/run_all.py          # about 3 minutes: steps 1, 5, 8, 10, 11, 13, 14 and 8 tests
```

| You want to | Open |
|---|---|
| See which function, script and file belongs to each of the 14 steps of Figure 1 | [docs/WORKFLOW_MAP.md](docs/WORKFLOW_MAP.md) |
| Find the file behind a table or figure of the manuscript or supplement | [docs/REVIEWER_GUIDE.md](docs/REVIEWER_GUIDE.md) |
| Know what each data column means | [docs/DATA_DICTIONARY.md](docs/DATA_DICTIONARY.md) |
| Know what reproduces exactly, what does not, and why | [docs/REPRODUCIBILITY.md](docs/REPRODUCIBILITY.md) |
| Check every file and its SHA-256 | [MANIFEST.csv](MANIFEST.csv) |

## Layout, in the order of the research flow

```
data/01_survey/           step 1   field survey workbooks, 5-min counts, target and movement volumes
data/04_vissim_runs/      steps 4-5, 12-14   training table (410 points), P3 sweep, verification runs of the three stages
neurodrive/               code, one module per step (survey, design, vissim, dataset, network, validation,
                          interpret, search, verification, workflow, archived)
scripts/                  one runnable script per step, numbered by step; run_all.py; 00_manifest.py
tests/                    reproduction tests against the manuscript values
results/                  cross_validation, weights, parameter_effects, stageA_search, stageB_search, verification, figures
docs/                     workflow map, data dictionary, reproducibility, reviewer guide
reference/                the single-file neurodrive.py printed in the supplement
vissim_interface/         VISSIM 8 COM code (reference only, needs VISSIM and the network file)
```

Steps 2, 3, 4 and 12 (VISSIM network, design points, simulation) need VISSIM 8 on Windows; their outputs are in `data/04_vissim_runs/`. The VISSIM network file is not distributed.

## Quick use of the package

```python
from neurodrive import (read_survey_counts, field_targets, load_archived_model, predict_set, stage_B)

targets = field_targets(read_survey_counts("data/01_survey/survey_counts_5min_Charitas.xlsx"))   # step 1
model = load_archived_model("results/weights/MLP_weights_14-8-1_Charitas.xlsx")                  # the networks of the manuscript
scales = [3.5716, 5.3253, 4.0545, 2.1431]                                                        # demand scales of the field condition
volume, queue = predict_set(model, [1, 400, 10, 41.4, 20, 0, 0, 0.3, 0.2, 0.5], scales)           # set hb81a (veh/h, m)
```
Training from the data instead: `neurodrive.train_all(neurodrive.read_data("data/04_vissim_runs/training/training_data_410_points.csv"))`. Retraining gives statistically equal but not bit-identical networks; see `docs/REPRODUCIBILITY.md`.

## Reproduction status

All eight tests pass (survey targets; training data; worked example of the output neuron; sweep-set cost; Stage A and Stage B searches; verification of the nine VISSIM sets; cross-validation of 14-8-1 with `--slow`). Not reproducible without VISSIM: the simulations themselves. Limitations of the data (flagged survey rows, unanswered surveyor questions, heavy vehicles not modeled) are listed in `docs/REPRODUCIBILITY.md`.

## Licenses and citation

Code: MIT (`LICENSE`). Data, results and documentation: CC BY 4.0 (`LICENSE-DATA.md`). Citation: `CITATION.cff`. VISSIM is a product of PTV Group and is not included.

The second paper of the series (dynamic, condition-classified calibration) is in a separate repository, `NeuroDrive_dynamic`.
