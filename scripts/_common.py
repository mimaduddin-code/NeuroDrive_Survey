"""Paths and the field condition shared by the step scripts."""
import json
import sys
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
warnings.filterwarnings("ignore")      # sklearn prints a ConvergenceWarning when L-BFGS reaches max_iter (expected, see docs/REPRODUCIBILITY.md)

SURVEY = ROOT / "data" / "01_survey"
TRAIN = ROOT / "data" / "04_vissim_runs" / "training" / "training_data_410_points.csv"
SWEEP = ROOT / "data" / "04_vissim_runs" / "P3_sweep" / "P3_sweep_vissim.csv"
VERIF = ROOT / "data" / "04_vissim_runs" / "verification"
OUT = ROOT / "results"


def field_condition():
    """Field condition S1: target volumes, queue lengths and demand scales per approach (survey-derived)."""
    from neurodrive import APPROACHES
    from neurodrive.config import VISSIM_NAMES
    s1 = json.loads((SURVEY / "calibration_targets_S1.json").read_text())["S1"]
    s1 = {VISSIM_NAMES[k]: v for k, v in s1.items()}
    tv = [s1[a]["volume"] for a in APPROACHES]
    tq = [s1[a]["queue_len"] for a in APPROACHES]
    sc = [s1[a]["volume_scale"] for a in APPROACHES]
    import numpy as np
    return np.array(tv), np.array(tq), np.array(sc)


ARCHIVED = ROOT / "results" / "weights" / "MLP_weights_14-8-1_Charitas.xlsx"


def get_model(retrain: bool = False):
    """The eight 14-8-1 networks. Default: the archived trained weights behind the manuscript (exact).
    --retrain: train again from the training table (statistically equivalent, not bit-identical)."""
    from neurodrive import load_archived_model, read_data, train_all
    return train_all(read_data(TRAIN)) if retrain else load_archived_model(str(ARCHIVED))


def retrain_flag() -> bool:
    return "--retrain" in sys.argv
