"""Step 11. Stage A: differential evolution on the MLP (cost J8), without and with the D4 constraint."""
import pandas as pd
from _common import OUT, TRAIN, field_condition, get_model, retrain_flag
from neurodrive import stage_A

tv, tq, sc = field_condition()
model = get_model(retrain_flag())
res = []
for d4 in (False, True):
    r = stage_A(model, sc, tv, tq, d4=d4, maxiter=300, penalty=1.0)
    res.append(r.assign(D4=d4))
res = pd.concat(res)
print(res.round(2).to_string(index=False))
(OUT / "stageA_search").mkdir(exist_ok=True)
res.to_csv(OUT / "stageA_search" / "reproduced_stageA_candidates.csv", index=False)
