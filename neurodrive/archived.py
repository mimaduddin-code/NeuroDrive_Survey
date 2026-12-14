"""Load the archived trained networks (results/weights/MLP_weights_14-8-1_Charitas.xlsx).

L-BFGS stops at the iteration limit for most members (see docs/REPRODUCIBILITY.md), so retraining on
another machine gives slightly different weights. The archived weights are the networks behind every
number in the manuscript; with them the search and verification steps reproduce exactly.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .config import APPROACHES, CODES, SCALES
from .network import NeuroDriveNetwork

_SHEET = {"W-Rivai": "Rivai", "N-Sudirman": "Utara", "E-Veteran": "Veteran", "S-Sudirman": "Selatan"}
_OUT = {"volume": "vol", "queue_len": "antrean"}


def load_archived_model(xlsx: str) -> dict:
    """{(approach, output): NeuroDriveNetwork} from the archived workbook."""
    x = pd.ExcelFile(xlsx)
    sx = x.parse("skala_masukan")
    sy = x.parse("skala_keluaran").set_index(["lengan", "keluaran"])
    names = CODES + SCALES
    model = {}
    for a in APPROACHES:
        for out in ("volume", "queue_len"):
            w = x.parse(f"W_{_SHEET[a]}_{_OUT[out]}")
            members = []
            for k, g in w.groupby("anggota"):
                members.append((g[names].to_numpy(float), g["b1"].to_numpy(float), g["w2"].to_numpy(float), float(g["b2"].iloc[0])))
            r = sy.loc[(_SHEET[a], out)]
            model[(a, out)] = NeuroDriveNetwork.from_arrays(sx["mu"], sx["sigma"], r["mu_y"], r["sigma_y"], members,
                                                            log_output=(out == "queue_len"))
    return model
