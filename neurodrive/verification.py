"""Step 13. Verification of a parameter set against the field survey (discharge volume per movement)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .config import APPROACHES, MOVEMENTS


def geh(m, c):
    """GEH statistic (hourly volumes)."""
    return np.sqrt(2 * (m - c) ** 2 / (m + c))


def movements_from_datacollection(gerakan: pd.DataFrame, period_min: float = 45.0) -> pd.Series:
    """Mean discharge per (approach, movement) over VISSIM runs, in veh/h.

    The data collection counts vehicles over the measurement period (45 min after warm-up), so counts are
    scaled by 60 / period_min.

    gerakan: columns run_id, run, object_id, kelas, vehs of a VISSIM data-collection export.
    Data-collection object ids: 2 + 5*i + j for approach i (Rivai, Utara, Veteran, Selatan) and
    movement j (Kiri, Lurus, Kanan, U-turn); the remaining ids are totals."""
    arms = ["W-Rivai", "N-Sudirman", "E-Veteran", "S-Sudirman"]
    m = {2 + 5 * i + j: (a, g) for i, a in enumerate(arms) for j, g in enumerate(MOVEMENTS)}
    g = gerakan[gerakan.object_id.isin(m) & (gerakan.kelas == "ALL")].copy()
    g["approach"] = g.object_id.map(lambda x: m[x][0])
    g["movement"] = g.object_id.map(lambda x: m[x][1])
    g["per_hour"] = pd.to_numeric(g.vehs, errors="coerce") * 60.0 / period_min
    return g.groupby(["approach", "movement"]).per_hour.mean()


def verify(sim_movements: pd.Series, field_movements: pd.Series, min_flow: float = 50.0) -> dict:
    """Discharge volume per movement (veh/h, index (approach, movement)) compared with the survey.

    Passes when |total error| <= 5% and GEH < 5 on >= 85% of movements with field flow >= min_flow."""
    sim = sim_movements.reindex(field_movements.index).fillna(0.0)
    total = 100 * (sim.sum() / field_movements.sum() - 1)
    per_approach = 100 * (sim.groupby(level=0).sum() / field_movements.groupby(level=0).sum() - 1)
    used = field_movements >= min_flow
    share = float((geh(sim[used], field_movements[used]) < 5).mean())
    return {"total_error_%": float(total), "approach_error_%": per_approach.round(2).to_dict(),
            "geh_lt5": f"{int(round(share * used.sum()))}/{int(used.sum())}",
            "passed": bool(abs(total) <= 5 and share >= 0.85)}
