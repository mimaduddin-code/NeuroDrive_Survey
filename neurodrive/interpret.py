"""Step 10. Read the trained weights: analytical derivatives and connection weights."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .config import CODES, SCALES
from .network import NeuroDriveNetwork


def read_weights(network: NeuroDriveNetwork, x0: np.ndarray):
    """Analytical derivative dy/dx at x0 (member mean) and connection weight (%) per input.

    dy/dx = sigma_y * w2^T diag(1 - h^2) W1 / sigma_x (queue: multiplied by (1 + y))."""
    z = (x0 - network.mx) / network.sx
    jac, conn = [], []
    for k in range(network.members):
        W1, b1, w2, _ = network.weights(k)
        h = np.tanh(W1 @ z + b1)
        jac.append((w2 * (1 - h ** 2)) @ W1)
        c = np.abs(w2 @ W1)                                  # connection weights (Olden et al., 2004)
        conn.append(100 * c / c.sum())
    dydx = np.mean(jac, 0) * network.sy / network.sx
    if network.log:
        dydx = dydx * (1 + network.predict(x0)[0])
    return pd.Series(dydx, CODES + SCALES), pd.Series(np.mean(conn, 0), CODES + SCALES)
