"""Step 3. Design of experiments: P1-P10 and demand scales by Latin hypercube sampling."""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import qmc

from .config import CODES, LOWER, SCALES, UPPER


def design_points(n: int, seed: int = 0, scale=(0.5, 1.5)) -> pd.DataFrame:
    """n points over the bounds of P1-P10 plus the four demand scales (P1 rounded to an integer)."""
    u = qmc.LatinHypercube(d=len(CODES) + len(SCALES), seed=seed).random(n)
    p = LOWER + u[:, :len(CODES)] * (UPPER - LOWER)
    p[:, 0] = np.round(p[:, 0])
    s = scale[0] + u[:, len(CODES):] * (scale[1] - scale[0])
    return pd.DataFrame(np.hstack([p, s]), columns=CODES + SCALES)
