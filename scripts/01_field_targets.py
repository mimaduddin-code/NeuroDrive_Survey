"""Step 1. Survey workbook -> 5-min table, target volumes per approach, movement volumes.

Writes data/01_survey/{counts_5min.csv, field_targets.csv, field_movements.csv} and checks the targets
against calibration_targets_S1.json (the values used in the manuscript)."""
from _common import SURVEY, ROOT, field_condition
import numpy as np
import pandas as pd
from neurodrive import APPROACHES, field_movements, field_targets, read_survey_counts

counts = read_survey_counts(str(SURVEY / "survey_counts_5min_Charitas.xlsx"))
counts.to_csv(SURVEY / "counts_5min.csv", index=False)
targets = field_targets(counts)
moves = field_movements(counts)
targets.rename("volume_veh_per_h").to_csv(SURVEY / "field_targets.csv")
moves.rename("volume_veh_per_h").to_csv(SURVEY / "field_movements.csv")

tv, _, _ = field_condition()
print(pd.DataFrame({"from_workbook": targets.round(2), "manuscript_target": tv}))
assert np.allclose(targets.to_numpy(), tv, atol=0.01), "survey workbook does not reproduce the manuscript targets"
print("OK: the workbook reproduces the four target volumes of the manuscript (Table 1).")
