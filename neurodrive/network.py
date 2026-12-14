"""Steps 6 and 8. The MLP surrogate (matrix form) and training of the eight networks."""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.neural_network import MLPRegressor

from .config import APPROACHES, CODES, OUTPUTS, SCALES


class NeuroDriveNetwork:
    """One output (volume or queue length) of one approach.

    z = (x - mu_x) / sigma_x; h = tanh(W1 z + b1); t = w2 h + b2; y = mu_y + sigma_y t
    (queue: t is computed from log1p(y)). Ensemble = mean of `members` networks with seeds 0..m-1."""

    def __init__(self, layers=(8,), members=5, alpha=1e-3, log_output=False):
        self.layers, self.members = layers, members
        self.alpha, self.log = alpha, log_output

    def train(self, x: np.ndarray, y: np.ndarray):
        self.mx, self.sx = x.mean(0), x.std(0)                   # Equation (2)
        t = np.log1p(np.clip(y, 0, None)) if self.log else np.asarray(y, float)
        self.my, self.sy = t.mean(), t.std()                     # Equation (3)
        z, tz = (x - self.mx) / self.sx, (t - self.my) / self.sy
        fitted = [MLPRegressor(hidden_layer_sizes=self.layers, activation="tanh",
                               solver="lbfgs", alpha=self.alpha, max_iter=4000,
                               random_state=s).fit(z, tz)          # Equation (10)
                  for s in range(self.members)]
        # keep plain arrays: prediction below is the matrix form of the paper and needs no scikit-learn
        self.params = [self._extract(m) for m in fitted]
        return self

    @staticmethod
    def _extract(m):
        """(W1, b1, [W2, b2 ...]) of a fitted sklearn MLP in the matrix layout used here."""
        return [(c.T, b) for c, b in zip(m.coefs_, m.intercepts_)]

    @classmethod
    def from_arrays(cls, mx, sx, my, sy, members, log_output=False):
        """Build a network from stored weights. members: list of (W1[neuron, input], b1, w2, b2)."""
        net = cls(layers=(len(members[0][1]),), members=len(members), log_output=log_output)
        net.mx, net.sx, net.my, net.sy = np.asarray(mx, float), np.asarray(sx, float), float(my), float(sy)
        net.params = [[(np.asarray(W1, float), np.asarray(b1, float)), (np.asarray(w2, float).reshape(1, -1), np.asarray([b2], float))]
                      for W1, b1, w2, b2 in members]
        return net

    def predict(self, x: np.ndarray) -> np.ndarray:
        z = (np.atleast_2d(x) - self.mx) / self.sx
        outs = []
        for layers in self.params:                                  # Equations (7)-(8), member by member
            a = z
            for i, (W, b) in enumerate(layers):
                a = a @ W.T + b
                if i < len(layers) - 1:
                    a = np.tanh(a)
            outs.append(a.ravel())
        t = np.mean(outs, axis=0) * self.sy + self.my
        return np.expm1(t) if self.log else t

    @property
    def mlp(self):
        return self.params

    def weights(self, k: int = 0):
        """W1 (neuron x input), b1, w2, b2 of member k in standardized space (single hidden layer)."""
        (W1, b1), (W2, b2) = self.params[k]
        return W1, b1, W2.ravel(), float(b2[0])


def xy(d: pd.DataFrame, approach: str, output: str):
    s = d[d.approach == approach]
    return s[CODES + SCALES].to_numpy(float), s[output].to_numpy(float)


def train_all(d: pd.DataFrame, layers=(8,)) -> dict:
    """Step 8. Eight networks: four approaches x (volume, queue length), five members each."""
    return {(a, k): NeuroDriveNetwork(layers, log_output=(k == "queue_len")).train(*xy(d, a, k))
            for a in APPROACHES for k in OUTPUTS}


def predict_set(model: dict, p: np.ndarray, scales: np.ndarray):
    """Predicted volume and queue length of the four approaches for one or many P1-P10 sets."""
    p = np.atleast_2d(p)
    x = np.hstack([p, np.tile(scales, (p.shape[0], 1))])
    v = np.column_stack([model[(a, "volume")].predict(x) for a in APPROACHES])
    q = np.column_stack([model[(a, "queue_len")].predict(x) for a in APPROACHES])
    return v, q


def export_weights(model: dict) -> pd.DataFrame:
    """Every trained value in long form: 8 networks x 5 members x (8x14 W1 + 8 b1 + 8 w2 + 1 b2)
    = 8 x 5 x 129 = 5,160 values (plus the standardization constants returned separately)."""
    rows = []
    names = CODES + SCALES
    for (a, out), net in model.items():
        for k in range(net.members):
            W1, b1, w2, b2 = net.weights(k)
            for j in range(W1.shape[0]):
                for i, nm in enumerate(names):
                    rows.append((a, out, k, "W1", f"n{j+1}", nm, W1[j, i]))
                rows.append((a, out, k, "b1", f"n{j+1}", "", b1[j]))
                rows.append((a, out, k, "w2", f"n{j+1}", "", w2[j]))
            rows.append((a, out, k, "b2", "", "", b2))
    return pd.DataFrame(rows, columns=["approach", "output", "member", "kind", "neuron", "input", "value"])


def export_scaling(model: dict) -> pd.DataFrame:
    rows = []
    for (a, out), net in model.items():
        for nm, mu, sd in zip(CODES + SCALES, net.mx, net.sx):
            rows.append((a, out, nm, mu, sd))
        rows.append((a, out, "y(" + ("log1p" if net.log else "raw") + ")", net.my, net.sy))
    return pd.DataFrame(rows, columns=["approach", "output", "variable", "mean", "sd"])
