"""Steps 7 and 9. Architecture selection by grouped cross-validation and the adequacy condition."""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from .config import APPROACHES, CODES, SCALES
from .network import NeuroDriveNetwork


def cost_J(v, target_v):
    """Entry-volume cost (Equation 14): RMS of relative volume errors over the four approaches."""
    return np.sqrt((((v - target_v) / target_v) ** 2).mean(1))


def cost_J8(v, q, target_v, target_q):
    """Volume + queue-length cost (Equation 16)."""
    r = np.hstack([(v - target_v) / target_v, (q - target_q) / target_q])
    return np.sqrt((r ** 2).mean(1))


def select_architecture(d: pd.DataFrame, candidates: dict, field_scales, target_v,
                        seeds=(20261111, 11, 22, 33, 44), k: int = 5) -> pd.DataFrame:
    """Grouped k-fold CV: volume R2 (all points and the S1 field condition) and S1 cost rank correlation.

    candidates: {'14-8-1': (8,), '14-32-16-1': (32, 16), ...}. Points of one group (e.g. one sweep)
    never appear on both sides of a split."""
    s1 = np.all(np.isclose(d[SCALES].to_numpy(float), field_scales, rtol=1e-6), axis=1)
    d = d.assign(s1=s1)
    rows = []
    for name, layers in candidates.items():
        for seed in seeds:
            g = d.group.drop_duplicates().to_numpy()
            np.random.default_rng(seed).shuffle(g)
            pred = d.volume.copy() * np.nan
            for i in range(k):
                test = d.group.isin(g[i::k])
                for a in APPROACHES:
                    tr, te = (~test) & (d.approach == a), test & (d.approach == a)
                    m = NeuroDriveNetwork(layers).train(d.loc[tr, CODES + SCALES].to_numpy(float),
                                                        d.loc[tr, "volume"].to_numpy(float))
                    pred[te] = m.predict(d.loc[te, CODES + SCALES].to_numpy(float))

            def r2(m):  # R2 against the mean of each approach within the assessed set (Equation 9)
                s, ps = d[m], pred[m]
                return 1 - ((s.volume - ps) ** 2).sum() / ((s.volume - s.groupby("approach").volume.transform("mean")) ** 2).sum()
            s = d[d.s1].assign(pred=pred[d.s1])
            ob = s.pivot_table(index="point", columns="approach", values="volume")[APPROACHES].to_numpy()
            pr = s.pivot_table(index="point", columns="approach", values="pred")[APPROACHES].to_numpy()
            rows.append({"architecture": name, "seed": seed, "R2_volume": r2(d.approach.notna()),
                         "R2_volume_S1": r2(d.s1), "rho_J": spearmanr(cost_J(pr, target_v), cost_J(ob, target_v))[0]})
    return pd.DataFrame(rows)


def quality_adequate(cv: pd.DataFrame, correct_signs: int, n_signs: int, r2_min=0.9, rho_min=0.5) -> bool:
    """Step 9. Condition for the search: CV R2, S1 cost rho, and all significant effect directions correct."""
    return cv.R2_volume.mean() >= r2_min and cv.rho_J.mean() >= rho_min and correct_signs == n_signs
