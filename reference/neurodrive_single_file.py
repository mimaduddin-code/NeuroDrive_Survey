# -*- coding: utf-8 -*-
"""
NeuroDrive: two-stage calibration of VISSIM Wiedemann 74 parameters with a multilayer perceptron (MLP).

Each public function in this module corresponds to one step of the study flowchart (Figure 1):

  Step  1  field_targets          5-min field counts      ->  target volume per approach
  Step  2  (VISSIM, manual)       intersection network built in VISSIM 8
  Step  3  design_points          P1-P10 points and demand scales (LHS)
  Step  4  run_vissim             simulate every point through COM (simulation function supplied by the user)
  Step  5  assemble_data          average replications -> table of point x approach
  Step  6  NeuroDriveNetwork      input/output standardization + MLP ensemble (matrix formulation)
  Step  7  select_architecture    grouped 5-fold cross-validation over several splits
  Step  8  train_all              8 networks (4 approaches x volume, queue) x 5 members
  Step  9  quality_adequate       CV R2, S1 cost rho, effect directions
  Step 10  read_weights           analytical derivatives (Jacobian) and connection weights (Olden)
  Step 11  stage_A                differential evolution on the MLP (D4 constraint)
  Step 12  run_vissim             re-simulate the proposed sets
  Step 13  verify                 total discharge volume error and GEH per movement
  Step 14  stage_B                P3 swept directly in VISSIM, then DE with P3 fixed

Requirements: numpy, pandas, scipy, scikit-learn. The VISSIM COM interface is not included;
run_vissim takes a simulation function from the user (for example a win32com wrapper).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.optimize import differential_evolution
from scipy.stats import qmc, spearmanr
from sklearn.neural_network import MLPRegressor

# ---------------------------------------------------------------- parameter definitions
# code, VISSIM COM attribute, lower bound, upper bound, integer
PARAMETERS = [
    ("P1", "ObsrvdVehs", 1, 10, True),          # number of observed vehicles ahead
    ("P2", "LookAheadDistMax", 50, 400, False),  # maximum look-ahead distance (m)
    ("P3", "LookAheadDistMin", 0, 20, False),    # minimum look-ahead distance (m)
    ("P4", "LookBackDistMax", 20, 250, False),   # maximum look-back distance (m)
    ("P5", "LookBackDistMin", 0, 20, False),     # minimum look-back distance (m)
    ("P6", "SleepDur", 0, 3, False),             # temporary lack of attention, duration (s)
    ("P7", "SleepProb", 0, 10, False),           # temporary lack of attention, probability (%)
    ("P8", "W74ax", 0.3, 1.0, False),            # average standstill distance (m)
    ("P9", "W74bxAdd", 0.2, 1.0, False),         # additive part of safety distance
    ("P10", "W74bxMult", 0.5, 5.0, False),       # multiplicative part of safety distance
]
CODES = [p[0] for p in PARAMETERS]
LOWER = np.array([p[2] for p in PARAMETERS], float)
UPPER = np.array([p[3] for p in PARAMETERS], float)
SCALES = ["sR", "sN", "sV", "sS"]                # demand scales of the four approaches
APPROACHES = ["W-Rivai", "N-Sudirman", "E-Veteran", "S-Sudirman"]
OUTPUTS = ("volume", "queue_len")


# ---------------------------------------------------------------- step 1
def field_targets(counts_5min: pd.DataFrame) -> pd.Series:
    """Mean hourly volume per approach from 5-min counts (columns: approach, movement, time, total).

    Movement counts are summed per approach and interval, averaged, and multiplied by 12
    (twelve 5-min intervals per hour)."""
    per_interval = counts_5min.groupby(["approach", "time"])["total"].sum()
    return per_interval.groupby("approach").mean().mul(12).reindex(APPROACHES)


# ---------------------------------------------------------------- step 3
def design_points(n: int, seed: int = 0, scale=(0.5, 1.5)) -> pd.DataFrame:
    """P1-P10 points and demand scales by Latin hypercube sampling."""
    u = qmc.LatinHypercube(d=len(CODES) + len(SCALES), seed=seed).random(n)
    p = LOWER + u[:, :10] * (UPPER - LOWER)
    p[:, 0] = np.round(p[:, 0])
    s = scale[0] + u[:, 10:] * (scale[1] - scale[0])
    return pd.DataFrame(np.hstack([p, s]), columns=CODES + SCALES)


# ---------------------------------------------------------------- steps 4 and 12
def run_vissim(points: pd.DataFrame, simulate, replications: int = 2) -> pd.DataFrame:
    """Run every point in VISSIM.

    simulate(parameters: dict, scales: dict, seed: int) -> DataFrame with columns
    approach, volume, queue_len (one row per approach); supplied by the user, for example
    a COM wrapper that sets attribute PARAMETERS[i][1] of DrivingBehaviors."""
    results = []
    for i, r in points.reset_index(drop=True).iterrows():
        for k in range(replications):
            h = simulate({c: r[c] for c in CODES}, {c: r[c] for c in SCALES}, seed=42 + k)
            results.append(h.assign(point=i, replication=k, **{c: r[c] for c in CODES + SCALES}))
    return pd.concat(results, ignore_index=True)


# ---------------------------------------------------------------- step 5
def read_data(path: str) -> pd.DataFrame:
    """Read the point x approach table. float_precision='round_trip' is required: L-BFGS training is
    sensitive to differences in the last digit, and the default pandas CSV reader is not always exact there."""
    return pd.read_csv(path, float_precision="round_trip")


def assemble_data(results: pd.DataFrame, group: str | None = None) -> pd.DataFrame:
    """Average the replications into one row per point and approach.

    Column 'group' marks points that must stay in the same validation fold
    (for example, one parameter sweep)."""
    d = results.groupby(["point", "approach"] + CODES + SCALES, as_index=False)[list(OUTPUTS)].mean()
    d["group"] = d[group] if group else d["point"]
    return d


# ---------------------------------------------------------------- step 6
class NeuroDriveNetwork:
    """One output (volume or queue length) of one approach.

    z = (x - mu_x) / sigma_x; h = tanh(W1 z + b1); t = w2 h + b2; y = mu_y + sigma_y t
    (queue: t is computed from log1p(y)). Ensemble = mean of m members with different seeds."""

    def __init__(self, layers=(8,), members=5, alpha=1e-3, log_output=False):
        self.layers, self.members = layers, members
        self.alpha, self.log = alpha, log_output

    def train(self, x: np.ndarray, y: np.ndarray):
        self.mx, self.sx = x.mean(0), x.std(0)                   # Equation (2)
        t = np.log1p(np.clip(y, 0, None)) if self.log else np.asarray(y, float)
        self.my, self.sy = t.mean(), t.std()                     # Equation (3)
        z, tz = (x - self.mx) / self.sx, (t - self.my) / self.sy
        self.mlp = [MLPRegressor(hidden_layer_sizes=self.layers, activation="tanh",
                                 solver="lbfgs", alpha=self.alpha, max_iter=4000,
                                 random_state=s).fit(z, tz)          # Equation (10)
                    for s in range(self.members)]
        return self

    def predict(self, x: np.ndarray) -> np.ndarray:
        z = (np.atleast_2d(x) - self.mx) / self.sx
        t = np.mean([m.predict(z) for m in self.mlp], axis=0)   # Equations (7)-(8)
        t = t * self.sy + self.my
        return np.expm1(t) if self.log else t

    def weights(self, k: int = 0):
        """W1 (neuron x input), b1, w2, b2 of member k in standardized space."""
        m = self.mlp[k]
        return m.coefs_[0].T, m.intercepts_[0], m.coefs_[1].ravel(), float(m.intercepts_[1][0])


def _xy(d: pd.DataFrame, approach: str, output: str):
    s = d[d.approach == approach]
    return s[CODES + SCALES].to_numpy(float), s[output].to_numpy(float)


# ---------------------------------------------------------------- step 8
def train_all(d: pd.DataFrame, layers=(8,)) -> dict:
    """Eight networks: four approaches x (volume, queue length)."""
    return {(a, k): NeuroDriveNetwork(layers, log_output=(k == "queue_len")).train(*_xy(d, a, k))
            for a in APPROACHES for k in OUTPUTS}


def predict_set(model: dict, p: np.ndarray, scales: np.ndarray):
    """Predicted volume and queue length of the four approaches for one or many P1-P10 sets."""
    x = np.hstack([np.atleast_2d(p), np.tile(scales, (np.atleast_2d(p).shape[0], 1))])
    v = np.column_stack([model[(a, "volume")].predict(x) for a in APPROACHES])
    q = np.column_stack([model[(a, "queue_len")].predict(x) for a in APPROACHES])
    return v, q


# ---------------------------------------------------------------- costs (Equations 14 and 16)
def cost_J(v, target_v):
    return np.sqrt((((v - target_v) / target_v) ** 2).mean(1))


def cost_J8(v, q, target_v, target_q):
    r = np.hstack([(v - target_v) / target_v, (q - target_q) / target_q])
    return np.sqrt((r ** 2).mean(1))


# ---------------------------------------------------------------- step 7
def select_architecture(d: pd.DataFrame, candidates: dict, field_scales, target_v,
                        seeds=(20261111, 11, 22, 33, 44), k: int = 5) -> pd.DataFrame:
    """Grouped cross-validation: volume R2 (all points and S1 condition) and S1 cost rho.

    candidates: {'14-8-1': (8,), '14-32-16-1': (32, 16), ...}."""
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
                    m = NeuroDriveNetwork(layers).train(d.loc[tr, CODES + SCALES].to_numpy(float), d.loc[tr, "volume"].to_numpy(float))
                    pred[te] = m.predict(d.loc[te, CODES + SCALES].to_numpy(float))
            def r2(m):  # R2 against the mean of each approach within the assessed set (Equation 9)
                s, ps = d[m], pred[m]
                return 1 - ((s.volume - ps) ** 2).sum() / ((s.volume - s.groupby("approach").volume.transform("mean")) ** 2).sum()
            s = d[d.s1].assign(pred=pred[d.s1])
            ob = s.pivot_table(index="point", columns="approach", values="volume")[APPROACHES].to_numpy()
            pr = s.pivot_table(index="point", columns="approach", values="pred")[APPROACHES].to_numpy()
            rows.append({"architecture": name, "seed": seed, "R2_volume": r2(d.approach.notna()), "R2_volume_S1": r2(d.s1),
                         "rho_J": spearmanr(cost_J(pr, target_v), cost_J(ob, target_v))[0]})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- step 9
def quality_adequate(cv: pd.DataFrame, correct_signs: int, n_signs: int, r2_min=0.9, rho_min=0.5) -> bool:
    """Condition for the search: CV R2, S1 cost rho, and all significant effect directions correct."""
    return cv.R2_volume.mean() >= r2_min and cv.rho_J.mean() >= rho_min and correct_signs == n_signs


# ---------------------------------------------------------------- step 10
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


# ---------------------------------------------------------------- step 11
def stage_A(model, scales, target_v, target_q=None, d4=True, seeds=range(5), fixed: dict | None = None):
    """Differential evolution on the MLP. Cost J (volume) or J8 (volume + queue length).

    D4: P1 = 1 is allowed only when P3 >= 10 m. fixed: parameters held constant, e.g. {'P3': 10}."""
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
            j = j + 10.0 * ((p[:, 0] == 1) & (p[:, 2] < 10))
        return j

    solutions = []
    for seed in seeds:
        r = differential_evolution(cost, list(zip(LOWER, UPPER)), seed=seed, maxiter=200, tol=1e-8, polish=False,
                                   init="sobol", updating="deferred", vectorized=True)
        p = np.clip(r.x, LOWER, UPPER); p[0] = round(p[0])
        for i, v in idx.items():
            p[i] = v
        solutions.append({"seed": seed, **dict(zip(CODES, np.round(p, 2))), "cost_%": 100 * float(cost(p[:, None])[0])})
    return pd.DataFrame(solutions).sort_values("cost_%").reset_index(drop=True)


# ---------------------------------------------------------------- step 13
def geh(m, c):
    return np.sqrt(2 * (m - c) ** 2 / (m + c))


def verify(sim_movements: pd.Series, field_movements: pd.Series, min_flow: float = 50.0) -> dict:
    """Discharge volume per movement (veh/h, index (approach, movement)) compared with the survey.

    Passes when |total error| <= 5% and GEH < 5 on >= 85% of movements with field flow >= min_flow."""
    sim = sim_movements.reindex(field_movements.index).fillna(0.0)
    total = 100 * (sim.sum() / field_movements.sum() - 1)
    per_approach = 100 * (sim.groupby(level=0).sum() / field_movements.groupby(level=0).sum() - 1)
    used = field_movements >= min_flow
    share = float((geh(sim[used], field_movements[used]) < 5).mean())
    return {"total_error_%": total, "approach_error_%": per_approach.round(1).to_dict(),
            "geh_lt5": f"{int(round(share * used.sum()))}/{int(used.sum())}",
            "passed": bool(abs(total) <= 5 and share >= 0.85)}


# ---------------------------------------------------------------- step 14
def choose_P3(sweep: pd.DataFrame, target_v) -> float:
    """Minimum look-ahead distance (P3) swept directly in VISSIM: the value that satisfies D4
    (P3 >= 10 m because P1 = 1) with the smallest entry volume cost J."""
    v = sweep[[f"volume_{a}" for a in APPROACHES]].to_numpy(float)
    s = sweep.assign(J=cost_J(v, target_v))
    return float(s[s.P3 >= 10].sort_values("J").P3.iloc[0])


def stage_B(model, scales, target_v, sweep: pd.DataFrame, seeds=range(5)):
    """P3 from the VISSIM sweep; the other nine parameters from DE on the same MLP (cost J)."""
    p3 = choose_P3(sweep, target_v)
    candidates = stage_A(model, scales, target_v, d4=False, seeds=seeds, fixed={"P3": p3})
    return p3, candidates


# ---------------------------------------------------------------- complete workflow (Figure 1)
@dataclass
class NeuroDriveResult:
    stage: str
    parameter_set: dict
    verification: dict


def run_neurodrive(d, scales, target_v, target_q, simulate, measure_movements,
                   field_movements, P3_sweep, max_rounds=2):
    """Steps 7-14 once the training data exist (steps 1-6)."""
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
