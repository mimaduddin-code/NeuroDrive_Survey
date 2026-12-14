"""Steps 11 and 14. Differential evolution on the MLP: Stage A (all ten parameters) and Stage B (P3 fixed)."""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.optimize import differential_evolution

from .config import APPROACHES, CODES, LOWER, UPPER
from .network import predict_set
from .validation import cost_J, cost_J8


def stage_A(model, scales, target_v, target_q=None, d4=True, seeds=range(5), fixed: dict | None = None,
            maxiter: int = 200, penalty: float = 10.0):
    """Step 11. DE on the MLP. Cost J (volume) or J8 (volume + queue length).

    D4: P1 = 1 is allowed only when P3 >= 10 m (soft penalty). fixed: parameters held constant,
    e.g. {'P3': 10}."""
    fixed = fixed or {}
    idx = {CODES.index(c): v for c, v in fixed.items()}

    def cost(xs):
        p = np.clip(np.atleast_2d(xs.T), LOWER, UPPER)
        p[:, 0] = np.round(p[:, 0])
        for i, v in idx.items():
            p[:, i] = v
        v, q = predict_set(model, p, scales)
        j = cost_J(v, target_v) if target_q is None else cost_J8(v, q, target_v, target_q)
        if d4:
            j = j + penalty * ((p[:, 0] == 1) & (p[:, 2] < 10))
        return j

    solutions = []
    for seed in seeds:
        r = differential_evolution(cost, list(zip(LOWER, UPPER)), seed=seed, maxiter=maxiter, tol=1e-8,
                                   polish=False, init="sobol", updating="deferred", vectorized=True)
        p = np.clip(r.x, LOWER, UPPER)
        p[0] = round(p[0])
        for i, v in idx.items():
            p[i] = v
        solutions.append({"seed": seed, **dict(zip(CODES, np.round(p, 2))), "cost_%": 100 * float(cost(p[:, None])[0])})
    return pd.DataFrame(solutions).sort_values("cost_%").reset_index(drop=True)


def choose_P3(sweep: pd.DataFrame, target_v) -> float:
    """Step 14a. P3 swept directly in VISSIM: the value that satisfies D4 (P3 >= 10 m because P1 = 1)
    with the smallest entry-volume cost J."""
    v = sweep[[f"volume_{a}" for a in APPROACHES]].to_numpy(float)
    s = sweep.assign(J=cost_J(v, target_v))
    return float(s[s.P3 >= 10].sort_values("J").P3.iloc[0])


def stage_B(model, scales, target_v, sweep: pd.DataFrame, seeds=range(5), maxiter: int = 200):
    """Step 14b. P3 from the VISSIM sweep; the other nine parameters from DE on the same MLP (cost J)."""
    p3 = choose_P3(sweep, target_v)
    candidates = stage_A(model, scales, target_v, d4=False, seeds=seeds, fixed={"P3": p3}, maxiter=maxiter)
    return p3, candidates
