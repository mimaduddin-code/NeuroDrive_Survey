"""Step 10. Derivatives (Jacobian) and connection weights of the trained networks at a base point."""
import numpy as np
import pandas as pd
from _common import OUT, TRAIN, field_condition, get_model, retrain_flag
from neurodrive import APPROACHES, CODES, read_weights

_, _, sc = field_condition()
x0 = np.array([1, 400, 0.5, 20, 20, 0, 0, 0.3, 0.2, 0.5] + list(sc), float)   # base point of the effect analysis
model = get_model(retrain_flag())
jac, conn = {}, {}
for a in APPROACHES:
    for out in ("volume", "queue_len"):
        j, c = read_weights(model[(a, out)], x0)
        jac[(a, out)], conn[(a, out)] = j, c
jac, conn = pd.DataFrame(jac), pd.DataFrame(conn)
print("connection weights, mean over approaches (%):")
print(conn.T.groupby(level=1).mean().T.round(1))
(OUT / "parameter_effects").mkdir(exist_ok=True)
jac.to_csv(OUT / "parameter_effects" / "reproduced_jacobian.csv")
conn.to_csv(OUT / "parameter_effects" / "reproduced_connection_weight.csv")
