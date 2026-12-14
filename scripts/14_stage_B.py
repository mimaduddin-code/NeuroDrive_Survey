"""Step 14. Stage B: P3 from the VISSIM sweep, then DE on the nine other parameters with P3 fixed."""
import pandas as pd
from _common import OUT, SWEEP, TRAIN, field_condition, get_model, retrain_flag
from neurodrive import stage_B

tv, _, sc = field_condition()
model = get_model(retrain_flag())
p3, cand = stage_B(model, sc, tv, pd.read_csv(SWEEP), maxiter=300)
print("P3 chosen from the VISSIM sweep:", p3)
print(cand.round(3).to_string(index=False))
(OUT / "stageB_search").mkdir(exist_ok=True)
cand.to_csv(OUT / "stageB_search" / "reproduced_stageB_candidates.csv", index=False)
