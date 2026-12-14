"""Step 5. Integrity checks of the training table."""
from _common import TRAIN
from neurodrive import check_data, read_data

r = check_data(read_data(TRAIN))
print(r)
assert r["columns_ok"] and r["missing_values"] == 0 and set(r["points_outside_search_bounds"]) <= {"kv06", "kb16"} and r["P1_integer"]
assert r["points"] == 410 and r["rows"] == 1640
print("OK")
