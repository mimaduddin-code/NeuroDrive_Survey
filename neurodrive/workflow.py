"""The complete workflow (Figure 1), steps 7-14, once the training data exist (steps 1-6)."""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from .config import CODES, SCALES
from .dataset import assemble_data
from .network import train_all
from .search import stage_A, stage_B
from .verification import verify
from .vissim import run_vissim


@dataclass
class NeuroDriveResult:
    stage: str
    parameter_set: dict
    verification: dict


def run_neurodrive(d, scales, target_v, target_q, simulate, measure_movements,
                   field_movements, P3_sweep, max_rounds=2):
    """Stage A (up to max_rounds, retraining on the new VISSIM runs), then Stage B."""
    def test(p):                                                 # steps 12-13
        points = pd.DataFrame([{**p, **dict(zip(SCALES, scales))}])
        res = run_vissim(points, simulate)
        return res, verify(measure_movements(res), field_movements)

    for rnd in range(1, max_rounds + 1):                         # stage A
        model = train_all(d)                                     # step 8
        tq = target_q if rnd > 1 else None                       # round 2: J8
        p = stage_A(model, scales, target_v, tq).iloc[0][CODES].to_dict()   # step 11
        res, check = test(p)
        if check["passed"]:
            return NeuroDriveResult("A", p, check)
        new = assemble_data(res.assign(point=f"r{rnd}"))
        d = pd.concat([d, new], ignore_index=True)               # back to step 5
    p3, candidates = stage_B(model, scales, target_v, P3_sweep)  # step 14
    for _, r in candidates.drop_duplicates(CODES).iterrows():    # ordered by predicted J
        p = r[CODES].to_dict()
        res, check = test(p)
        if check["passed"]:
            return NeuroDriveResult("B", p, check)
    return NeuroDriveResult("B", candidates.iloc[0][CODES].to_dict(), check)
