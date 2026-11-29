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
def main(folder):
    curves = load_voltammetry(folder)
    panel = pd.read_csv("data/panel_means.csv").set_index("sample_id")
    ids = sorted(set(panel.index).intersection(*[set(d.index) for d in curves.values()]))
    curves = {e: d.loc[ids].dropna(axis=1) for e, d in curves.items()}
    panel = panel.loc[ids]
    y = panel.y.values
    groups = panel.producer.fillna("unknown").values
    info = {"n_coffees": len(ids), "points_per_electrode": {e: d.shape[1] for e, d in curves.items()},
            "n_producers": int(pd.Series(groups).nunique())}
    print(info)

    S = summary_features(curves)
    D = downsampled(curves)
    full = pd.concat(curves, axis=1)
    blocks, s = [], 0
    for e in ELECTRODES:
        blocks.append(np.arange(s, s + curves[e].shape[1])); s += curves[e].shape[1]
    feats = {"summary": S.values, "downsampled": D.values, "pca": full.values}
    info["n_features"] = {"summary": S.shape[1], "downsampled": D.shape[1], "raw": full.shape[1]}

    loo, logo = LeaveOneOut(), LeaveOneGroupOut()
    res, preds = {"info": info, "lopo": {}, "producer_cv": {}}, {"sample_id": ids, "y": y}

    base, _ = evaluate(DummyRegressor(), S.values, y, loo)
    res["lopo"]["mean_baseline"] = base

    for fs in ["summary", "downsampled", "pca"]:
        for name, est in learners().items():
            if fs == "pca":
                if name not in ("ridge", "svr", "rf"):
                    continue
                est = make_pipeline(PerElectrodePCA(blocks), est)
            key = f"{fs}+{name}"
            m, p = evaluate(est, feats[fs], y, loo)
            res["lopo"][key] = m; preds[key] = p
            print(f"LOPO  {key:22s} R2={m['r2']:.3f} [{m['r2_ci'][0]:.3f},{m['r2_ci'][1]:.3f}] RMSE={m['rmse']:.3f}")

    # leave-one-producer-out for the main models
    for key in ["summary+ridge", "summary+svr", "summary+rf", "downsampled+ridge"]:
        fs, name = key.split("+")
        m, _ = evaluate(learners()[name], feats[fs], y, logo, groups)
        res["producer_cv"][key] = m
        print(f"LOPrO {key:22s} R2={m['r2']:.3f} [{m['r2_ci'][0]:.3f},{m['r2_ci'][1]:.3f}]")

    # roast/grind-only and roast/grind + voltammetry (coffees with known roast only)
    known = panel.grind_roast.notna().values
    if known.sum() > 30:
        R = OneHotEncoder(handle_unknown="ignore", sparse_output=False).fit_transform(panel[["grind_roast"]][known])
        yk = y[known]
        m_r, _ = evaluate(RidgeCV(alphas=ALPHAS), R, yk, loo)
        m_v, _ = evaluate(learners()["ridge"], S.values[known], yk, loo)
        m_rv, _ = evaluate(learners()["ridge"], np.hstack([S.values[known], R]), yk, loo)
        res["roast_check"] = {"n": int(known.sum()), "roast_only": m_r, "voltammetry_only": m_v, "both": m_rv}
        print("roast check", {k: round(v["r2"], 3) for k, v in res["roast_check"].items() if k != "n"})

    # individual-rating model: a product-only model predicts every grader's score on coffee i
    # with the same out-of-fold panel prediction, so R^2 is directly comparable to the coffee variance share.
    sens = pd.read_csv("data/sensory_scores.csv")
    A = ["aroma", "bouquet", "aftertaste", "acidity", "sweetness", "bitterness", "body"]
    sens = sens[sens[A].notna().sum(1) >= 5]
    sens["y"] = sens[A].mean(1)
    sens = sens[sens.sample_id.isin(ids)]
    best_lopo = max((k for k in res["lopo"] if k != "mean_baseline"), key=lambda k: res["lopo"][k]["r2"])
    pmap = dict(zip(ids, preds[best_lopo]))
    yi, pi = sens.y.values, sens.sample_id.map(pmap).values
    m_i = metrics(yi, pi); m_i["r2_ci"] = boot_ci(yi, pi)
    # "oracle" product-only predictor: the coffee's own panel mean (in-sample upper reference)
    oracle = sens.groupby("sample_id").y.transform("mean").values
    res["individual"] = dict(m_i, n=int(len(sens)), model=best_lopo, oracle_r2=metrics(yi, oracle)["r2"])
    print("individual", round(m_i["r2"], 3), m_i["r2_ci"])

    # learning curve (summary + ridge)
    rng = np.random.default_rng(SEED); lc = []
    sizes = [n for n in [15, 25, 40, 60, 80, 100, 120, 150] if n < len(y) - 10]
    for n in sizes:
        tr_mae, te_mae = [], []
        for _ in range(60):
            i = rng.permutation(len(y)); a, b = i[:n], i[n:]
            mdl = clone(learners()["ridge"]).fit(S.values[a], y[a])
            tr_mae.append(np.abs(mdl.predict(S.values[a]) - y[a]).mean())
            te_mae.append(np.abs(mdl.predict(S.values[b]) - y[b]).mean())
        lc.append({"n": n, "train_mae": float(np.mean(tr_mae)), "test_mae": float(np.mean(te_mae)),
                   "test_sd": float(np.std(te_mae))})
    res["learning_curve"] = lc

    # per-attribute targets (summary + ridge, LOPO)
    per = {}
    for a in A:
        ya = sens.groupby("sample_id")[a].mean().reindex(ids).values
        ok = ~np.isnan(ya)
        m, _ = evaluate(learners()["ridge"], S.values[ok], ya[ok], loo)
        per[a] = m
    res["per_attribute"] = per

    # good/bad classification at 7.5 using the best regression predictions
    best = max((k for k in res["lopo"] if k != "mean_baseline"), key=lambda k: res["lopo"][k]["r2"])
    pb = preds[best]; lab = y > 7.5; pl = pb > 7.5
    tp = (lab & pl).sum(); fp = (~lab & pl).sum(); fn = (lab & ~pl).sum()
    res["classification_7_5"] = {"model": best, "accuracy": float((lab == pl).mean()),
                                 "f1": float(2 * tp / max(2 * tp + fp + fn, 1)), "base_rate": float(lab.mean())}

    json.dump(res, open("results/models.json", "w"), indent=2)
    pd.DataFrame(preds).to_csv("results/predictions.csv", index=False)
    make_figures(res, preds, best, curves)


def make_figures(res, preds, best, curves):
    sens = json.load(open("results/sensory.json"))
    ceil = sens["icc_k"]

    # model comparison
    keys = [k for k in res["lopo"] if k != "mean_baseline"]
    keys = sorted(keys, key=lambda k: res["lopo"][k]["r2"])
    r2 = [res["lopo"][k]["r2"] for k in keys]
    lo = [r2[i] - res["lopo"][k]["r2_ci"][0] for i, k in enumerate(keys)]
    hi = [res["lopo"][k]["r2_ci"][1] - r2[i] for i, k in enumerate(keys)]
    fig, ax = plt.subplots(figsize=(6.5, 4.2))
    ax.barh(keys, r2, xerr=[lo, hi], color="#8c5a3c", capsize=2)
    ax.axvline(ceil, c="k", ls="--", lw=1); ax.set_xlim(-0.02, 1.0)
    ax.text(ceil - 0.01, len(keys) - 1, f"panel ceiling\n(ICC = {ceil:.2f})", fontsize=8, ha="right", va="top")
    ax.axvline(0, c="grey", lw=.8); ax.set_xlabel("Out-of-sample $R^2$ (leave-one-product-out)")
    fig.tight_layout(); fig.savefig("figures/model_comparison.pdf"); fig.savefig("figures/model_comparison.png", dpi=200)

    # predicted vs observed
    y, p = np.array(preds["y"]), np.array(preds[best])
    fig, ax = plt.subplots(figsize=(4, 4))
    ax.scatter(p, y, s=12, c="#8c5a3c", alpha=.7)
    lim = [min(y.min(), p.min()) - .1, max(y.max(), p.max()) + .1]
    ax.plot(lim, lim, "k--", lw=1); ax.set_xlim(lim); ax.set_ylim(lim)
    ax.set_xlabel("Predicted $\\hat y_i$"); ax.set_ylabel("Observed panel mean $y_i$"); ax.set_title(best)
    fig.tight_layout(); fig.savefig("figures/pred_vs_obs.pdf"); fig.savefig("figures/pred_vs_obs.png", dpi=200)

    # learning curve
    lc = pd.DataFrame(res["learning_curve"])
    fig, ax = plt.subplots(figsize=(4.6, 3.3))
    ax.plot(lc.n, lc.train_mae, "o-", label="train MAE", c="#d9b38c")
    ax.plot(lc.n, lc.test_mae, "o-", label="test MAE", c="#8c5a3c")
    ax.set_xlabel("Training coffees $n$"); ax.set_ylabel("MAE"); ax.legend(frameon=False)
    fig.tight_layout(); fig.savefig("figures/learning_curve.pdf"); fig.savefig("figures/learning_curve.png", dpi=200)

    # example voltammograms
    fig, axs = plt.subplots(1, 4, figsize=(11, 2.6))
    for ax, (e, d) in zip(axs, curves.items()):
        t = np.arange(d.shape[1]) / d.shape[1] * 5
        for s in d.index[:5]:
            ax.plot(t, d.loc[s].values * 1e3, lw=.6)
        ax.set_title(e.upper()); ax.set_xlabel("Cycle")
    axs[0].set_ylabel("Current (mA)")
    fig.tight_layout(); fig.savefig("figures/voltammograms.pdf"); fig.savefig("figures/voltammograms.png", dpi=200)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "data/voltammetry")
