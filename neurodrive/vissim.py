"""Steps 4 and 12. Run points in VISSIM.

The VISSIM 8 COM layer needs Windows, a VISSIM licence and the intersection network, so it is not
part of the offline workflow. run_vissim takes a user-supplied `simulate` function; a reference
COM implementation is in vissim_interface/ (see its README).
"""
from __future__ import annotations

import pandas as pd

from .config import CODES, SCALES


def run_vissim(points: pd.DataFrame, simulate, replications: int = 2) -> pd.DataFrame:
    """Run every point in VISSIM.

    simulate(parameters: dict, scales: dict, seed: int) -> DataFrame with columns
    approach, volume, queue_len (one row per approach)."""
    results = []
    for i, r in points.reset_index(drop=True).iterrows():
        for k in range(replications):
            h = simulate({c: r[c] for c in CODES}, {c: r[c] for c in SCALES}, seed=42 + k)
            results.append(h.assign(point=i, replication=k, **{c: r[c] for c in CODES + SCALES}))
    return pd.concat(results, ignore_index=True)
