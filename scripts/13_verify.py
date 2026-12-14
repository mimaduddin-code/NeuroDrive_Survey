"""Steps 12-13. Verify VISSIM runs of the proposed sets against the survey (total error, GEH per movement).

Reads the VISSIM data-collection exports in data/04_vissim_runs/verification/<stage>/movement_discharge_runs.csv
and the survey movement volumes (run scripts/01_field_targets.py first)."""
import pandas as pd
from _common import OUT, SURVEY, VERIF
from neurodrive import movements_from_datacollection, verify

field = pd.read_csv(SURVEY / "field_movements.csv", index_col=[0, 1]).iloc[:, 0]
rows = []
for stage in ("stageA_round1", "stageA_round2", "stageB"):
    g = pd.read_csv(VERIF / stage / "movement_discharge_runs.csv", encoding="utf-8-sig")
    ref = pd.read_csv(VERIF / stage / "verification_summary.csv")
    for rid, gr in g.groupby("run_id"):
        r = verify(movements_from_datacollection(gr), field)
        e = ref[ref.run_id == rid].iloc[0]
        rows.append({"stage": stage, "run_id": rid, "total_error_%": round(r["total_error_%"], 2),
                     "total_error_archived_%": round(e["galat_total_%"], 2), "geh_lt5": r["geh_lt5"],
                     "geh_lt5_archived": f"{int(e['geh_lt5'])}/{int(e['n_gerakan'])}", "passed": r["passed"]})
t = pd.DataFrame(rows)
print(t.to_string(index=False))
(OUT / "verification").mkdir(exist_ok=True)
t.to_csv(OUT / "verification" / "reproduced_verification.csv", index=False)
