"""Predict Q-grader quality from cyclic voltammetry.

Usage:  python src/models.py data/voltammetry   (folder holding au.csv, cu.csv, gc.csv, ni.csv)
Writes results/models.json, results/predictions.csv and figures.
"""
import sys, json, glob, os, warnings
import numpy as np, pandas as pd
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.decomposition import PCA
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import RidgeCV, ElasticNetCV, LassoCV
from sklearn.svm import SVR
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.model_selection import GridSearchCV, LeaveOneOut, LeaveOneGroupOut, cross_val_predict, KFold
from sklearn.base import BaseEstimator, TransformerMixin, clone
from sklearn.dummy import DummyRegressor
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

warnings.filterwarnings("ignore")
ELECTRODES = ["au", "cu", "gc", "ni"]
SEED = 0
ALPHAS = np.logspace(-2, 5, 40)


# ---------------------------------------------------------------- data
def load_voltammetry(folder):
    """Return {electrode: DataFrame indexed by sample_id with current columns}, replicate rows averaged."""
    out = {}
    for e in ELECTRODES:
        path = [p for p in glob.glob(os.path.join(folder, "**", "*.csv"), recursive=True)
                if os.path.basename(p).lower().startswith(e)][0]
        d = pd.read_csv(path)
        cur = [c for c in d.columns if c not in ("exp_id", "sample_id", "filename", "Unnamed: 0")]
        cur = sorted(cur, key=lambda c: float(c))
        d[cur] = d[cur].apply(pd.to_numeric, errors="coerce")
        out[e] = d.groupby("sample_id")[cur].mean()
    return out


def potentials(cols):
    try:
        return np.array([float(c) for c in cols])
    except ValueError:
        return np.arange(len(cols), dtype=float)


def summary_features(curves, n_cycles=5):
    """Interpretable descriptors per electrode and per sweep cycle.

    Each recording holds 5 consecutive CV cycles (~1140 samples each; the blank cycle is already removed).
    For every cycle: max and min current (anodic/cathodic peaks), peak-to-peak span, mean |I|
    (proportional to total charge at constant scan rate), mean positive and mean negative current
    (anodic and cathodic charge), and RMS current -> 7 x 5 x 4 = 140 features.
    """
    feats = {}
    for e, d in curves.items():
        I = d.values
        edges = np.linspace(0, I.shape[1], n_cycles + 1).round().astype(int)
        for c in range(n_cycles):
            x = I[:, edges[c]:edges[c + 1]]
            k = f"{e}_c{c + 1}"
            feats[f"{k}_ipa"] = x.max(1)
            feats[f"{k}_ipc"] = x.min(1)
            feats[f"{k}_span"] = x.max(1) - x.min(1)
            feats[f"{k}_qabs"] = np.abs(x).mean(1)
            feats[f"{k}_qpos"] = np.clip(x, 0, None).mean(1)
            feats[f"{k}_qneg"] = np.clip(x, None, 0).mean(1)
            feats[f"{k}_rms"] = np.sqrt((x ** 2).mean(1))
    return pd.DataFrame(feats, index=next(iter(curves.values())).index)


def downsampled(curves, step=50):
    return pd.concat({e: d.iloc[:, ::step] for e, d in curves.items()}, axis=1).set_axis(
        [f"{e}_{c}" for e, d in curves.items() for c in d.columns[::step]], axis=1)


class PerElectrodePCA(BaseEstimator, TransformerMixin):
    """Standardize and fit PCA separately on each electrode's block (inside each CV fold)."""
    def __init__(self, blocks, n=15):
        self.blocks, self.n = blocks, n

    def fit(self, X, y=None):
        self.models_ = []
        for b in self.blocks:
            k = min(self.n, len(X) - 1, len(b))
            self.models_.append(make_pipeline(StandardScaler(), PCA(k, random_state=SEED)).fit(X[:, b]))
        return self

    def transform(self, X):
        return np.hstack([m.transform(X[:, b]) for m, b in zip(self.models_, self.blocks)])


# ---------------------------------------------------------------- models
