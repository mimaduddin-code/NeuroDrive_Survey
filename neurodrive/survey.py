"""Step 1. Field survey -> target volumes and movement volumes.

Reads the 5-minute classified counts of the field survey workbook and returns the hourly volume
per approach (calibration target) and per movement (verification reference).
"""
from __future__ import annotations

import pandas as pd

from .config import APPROACHES, SURVEY_NAMES


def read_survey_counts(workbook: str, sheet: str = "Data 5 menit") -> pd.DataFrame:
    """5-minute counts as a tidy table: approach, movement, time, total.

    'total' is the surveyor-corrected total when one was entered ('Total koreksi'), otherwise the
    form total. Original counts are never edited in the workbook."""
    raw = pd.read_excel(workbook, sheet_name=sheet)
    total = raw["Total koreksi"].fillna(raw["Total (form)"])
    return pd.DataFrame({"approach": raw["Lengan"].map(SURVEY_NAMES), "movement": raw["Gerakan"],
                         "time": raw["Waktu"], "total": total})


def field_targets(counts_5min: pd.DataFrame) -> pd.Series:
    """Mean hourly volume per approach (veh/h).

    Movement counts are summed per approach and 5-min interval, averaged over the intervals, and
    multiplied by 12 (twelve 5-min intervals per hour)."""
    per_interval = counts_5min.groupby(["approach", "time"])["total"].sum()
    return per_interval.groupby("approach").mean().mul(12).reindex(APPROACHES)


def field_movements(counts_5min: pd.DataFrame) -> pd.Series:
    """Mean hourly volume per (approach, movement). A movement missing in an interval counts as 0."""
    n = counts_5min["time"].nunique()
    s = counts_5min.groupby(["approach", "movement"])["total"].sum() / n * 12
    return s


def demand_scales(targets: pd.Series, reference: pd.Series) -> pd.Series:
    """Demand scale of each approach = target volume / VISSIM reference input volume."""
    return (targets / reference).reindex(APPROACHES)
