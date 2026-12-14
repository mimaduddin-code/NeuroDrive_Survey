"""Step 8. Train the eight networks (4 approaches x volume, queue) and export every weight.

Writes results/weights/reproduced_weights_long.csv (8 networks x 5 members x 129 = 5,160 values) and
reproduced_scaling.csv (input and output standardization constants)."""
from _common import OUT, TRAIN
from neurodrive import export_scaling, export_weights, read_data, train_all

d = read_data(TRAIN)
model = train_all(d)
w = export_weights(model)
print(len(w), "weight values;", w.groupby(["approach", "output", "member"]).size().unique(), "per member")
(OUT / "weights").mkdir(exist_ok=True)
w.to_csv(OUT / "weights" / "reproduced_weights_long.csv", index=False)
export_scaling(model).to_csv(OUT / "weights" / "reproduced_scaling.csv", index=False)
