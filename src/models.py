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
def learners():
    inner = KFold(5, shuffle=True, random_state=SEED)
    return {
        "ridge": make_pipeline(StandardScaler(), RidgeCV(alphas=ALPHAS)),  # efficient LOO (GCV)
        "lasso": make_pipeline(StandardScaler(), LassoCV(cv=inner, alphas=30, max_iter=20000, random_state=SEED)),
        "enet": make_pipeline(StandardScaler(), ElasticNetCV(l1_ratio=[.1, .5, .9], cv=inner, alphas=30,
                                                             max_iter=20000, random_state=SEED)),
        "svr": GridSearchCV(make_pipeline(StandardScaler(), SVR(kernel="rbf")),
                            {"svr__C": [1, 10, 100], "svr__gamma": ["scale", 0.1, 0.01, 0.001],
                             "svr__epsilon": [0.1]}, cv=inner, scoring="neg_mean_squared_error"),
        "rf": RandomForestRegressor(n_estimators=300, max_depth=5, min_samples_leaf=3, random_state=SEED, n_jobs=-1),
        "gbr": GradientBoostingRegressor(n_estimators=200, max_depth=3, learning_rate=0.05, subsample=0.8,
                                         random_state=SEED),
    }


def metrics(y, p):
    ss = ((y - y.mean()) ** 2).sum()
    return {"r2": float(1 - ((y - p) ** 2).sum() / ss), "rmse": float(np.sqrt(((y - p) ** 2).mean())),
            "mae": float(np.abs(y - p).mean()), "r": float(np.corrcoef(y, p)[0, 1]),
            "calib_slope": float(np.polyfit(p, y, 1)[0]), "calib_int": float(np.polyfit(p, y, 1)[1])}


def boot_ci(y, p, B=2000, seed=SEED):
    rng = np.random.default_rng(seed); n = len(y); r2 = []
    for _ in range(B):
        i = rng.integers(0, n, n)
        yy, pp = y[i], p[i]
        r2.append(1 - ((yy - pp) ** 2).sum() / ((yy - yy.mean()) ** 2).sum())
    return [float(np.percentile(r2, 2.5)), float(np.percentile(r2, 97.5))]


def evaluate(model, X, y, cv, groups=None):
    p = cross_val_predict(model, X, y, cv=cv, groups=groups, n_jobs=-1 if not hasattr(model, "n_jobs") else None)
    m = metrics(y, p); m["r2_ci"] = boot_ci(y, p)
    return m, p


# ---------------------------------------------------------------- main
