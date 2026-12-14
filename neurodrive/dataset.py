"""Step 5. Assemble the training table (one row per point and approach)."""
from __future__ import annotations

import pandas as pd

from .config import CODES, OUTPUTS, SCALES, LOWER, UPPER, APPROACHES


def read_data(path: str) -> pd.DataFrame:
    """Read the point x approach table.

    float_precision='round_trip' is required: L-BFGS training is sensitive to differences in the last
    digit, and the default pandas CSV reader is not always exact there."""
    return pd.read_csv(path, float_precision="round_trip")


def assemble_data(results: pd.DataFrame, group: str | None = None) -> pd.DataFrame:
    """Average the replications into one row per point and approach.

    Column 'group' marks points that must stay in the same validation fold (for example, one sweep)."""
    d = results.groupby(["point", "approach"] + CODES + SCALES, as_index=False)[list(OUTPUTS)].mean()
    d["group"] = d[group] if group else d["point"]
    return d


def check_data(d: pd.DataFrame) -> dict:
    """Integrity checks used by scripts/05_check_training_data.py."""
    cols = ["point", "approach", "group"] + CODES + SCALES + list(OUTPUTS)
    p = d[CODES].to_numpy(float)
    outside = d[~((p >= LOWER - 1e-9) & (p <= UPPER + 1e-9)).all(axis=1)].point.unique().tolist()
    return {
        "columns_ok": all(c in d.columns for c in cols),
        "rows": len(d), "points": int(d.point.nunique()), "groups": int(d.group.nunique()),
        "rows_per_approach": d.approach.value_counts().reindex(APPROACHES).to_dict(),
        "missing_values": int(d[cols].isna().sum().sum()),
        # points outside the search bounds: the VISSIM default driving-behaviour set (P8 = P9 = 2),
        # kept in the training data as the reference condition
        "points_outside_search_bounds": outside,
        "P1_integer": bool((d.P1 == d.P1.round()).all()),
    }
