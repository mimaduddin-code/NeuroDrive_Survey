"""Step 7. Grouped 5-fold cross-validation of the candidate architectures (volume R2, S1 R2, cost rho).

Usage: python scripts/07_select_architecture.py [--all]
Default: 14-8-1 only (about 2 min). --all adds 14-16-1, 14-32-1, 14-16-8-1, 14-32-16-1, 14-64-32-1 (about 30 min)."""
import sys
from _common import OUT, TRAIN, field_condition
from neurodrive import read_data, select_architecture

tv, _, sc = field_condition()
cand = {"14-8-1": (8,)}
if "--all" in sys.argv:
    cand.update({"14-16-1": (16,), "14-32-1": (32,), "14-16-8-1": (16, 8), "14-32-16-1": (32, 16), "14-64-32-1": (64, 32)})
cv = select_architecture(read_data(TRAIN), cand, sc, tv)
print(cv.round(3))
summary = cv.groupby("architecture")[["R2_volume", "R2_volume_S1", "rho_J"]].agg(["mean", "min", "max"]).round(3)
print(summary)
(OUT / "cross_validation").mkdir(exist_ok=True)
cv.to_csv(OUT / "cross_validation" / "reproduced_cv_volume.csv", index=False)
