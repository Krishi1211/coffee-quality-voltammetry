"""Extra analyses for the slides: per-electrode models, roast-level quality, good-vs-other mean curves,
confusion matrix at 7.5. Writes results/extra.json and figures/mean_curves_by_quality.(pdf|png)."""
import json, numpy as np, pandas as pd
from sklearn.model_selection import LeaveOneOut
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from models import load_voltammetry, summary_features, learners, evaluate, ELECTRODES

curves = load_voltammetry("data/voltammetry")
panel = pd.read_csv("data/panel_means.csv").set_index("sample_id")
ids = sorted(set(panel.index).intersection(*[set(d.index) for d in curves.values()]))
curves = {e: d.loc[ids].dropna(axis=1) for e, d in curves.items()}
panel = panel.loc[ids]; y = panel.y.values
out = {}

# per-electrode: summary + ridge using one electrode, and all-but-one
S = summary_features(curves)
per = {}
for e in ELECTRODES:
    only = [c for c in S.columns if c.startswith(e + "_")]
    m, _ = evaluate(learners()["ridge"], S[only].values, y, LeaveOneOut())
    per[e] = {"only_r2": m["r2"], "only_ci": m["r2_ci"]}
out["per_electrode"] = per
print(per)

# roast level vs quality
def roast(s):
    s = str(s).lower()
    for k in ["espresso", "filter", "medium", "dark", "light", "milk"]:
        if k in s:
            return k
    return None
p = pd.read_csv("data/panel_means.csv")
p["roast"] = p.grind_roast.map(roast)
g = p.dropna(subset=["roast"]).groupby("roast").y.agg(["mean", "std", "size"]).sort_values("mean")
out["roast_quality"] = g.reset_index().to_dict("list")
print(g)

# mean curves (cycle 3) for good (>7.5) vs other coffees, and their difference with a 95% band
good = y > 7.5
fig, axs = plt.subplots(2, 4, figsize=(12, 4.6), sharex=True, gridspec_kw={"height_ratios": [1.3, 1]})
for j, e in enumerate(ELECTRODES):
    d = curves[e].values * 1e3
    n = d.shape[1]; d = d[:, int(n * 2 / 5):int(n * 3 / 5)]; t = np.linspace(0, 1, d.shape[1])
    g, o = d[good], d[~good]
    axs[0, j].plot(t, o.mean(0), c="#d9b38c", lw=1.4, label=f"<= 7.5 (n={len(o)})")
    axs[0, j].plot(t, g.mean(0), c="#4a2e21", lw=1.4, label=f"> 7.5 (n={len(g)})")
    axs[0, j].set_title(e.upper())
    diff = g.mean(0) - o.mean(0)
    se = np.sqrt(g.var(0, ddof=1) / len(g) + o.var(0, ddof=1) / len(o))
    axs[1, j].fill_between(t, diff - 1.96 * se, diff + 1.96 * se, color="#d9b38c", alpha=.6, lw=0)
    axs[1, j].plot(t, diff, c="#4a2e21", lw=1); axs[1, j].axhline(0, c="grey", lw=.6)
    axs[1, j].set_xlabel("Position within cycle 3")
axs[0, 0].set_ylabel("Mean current (mA)"); axs[1, 0].set_ylabel("Difference\n(good - other)")
axs[0, 0].legend(frameon=False, fontsize=8)
fig.tight_layout(); fig.savefig("figures/mean_curves_by_quality.pdf"); fig.savefig("figures/mean_curves_by_quality.png", dpi=200)

# confusion at 7.5 for best model
pr = pd.read_csv("results/predictions.csv")
M = json.load(open("results/models.json"))
best = M["classification_7_5"]["model"]
lab, pl = pr.y > 7.5, pr[best] > 7.5
out["confusion"] = {"tp": int((lab & pl).sum()), "fn": int((lab & ~pl).sum()),
                    "fp": int((~lab & pl).sum()), "tn": int((~lab & ~pl).sum()), "model": best}
print(out["confusion"])
json.dump(out, open("results/extra.json", "w"), indent=2)
