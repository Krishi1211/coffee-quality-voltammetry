"""Slide figures in UC Davis colours (Aggie Blue / Aggie Gold) for the Google Slides deck.
Reads results/*.json, results/predictions.csv and data/; writes figures/slides/*.png.
Run from the project root:  PYTHONPATH=src python src/slide_figures_ucd.py
"""
import json, os
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BLUE, GOLD, LBLUE, GREY, INK = "#022851", "#FFBF00", "#8FA8C8", "#D9D9D9", "#1A1A1A"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 12, "axes.edgecolor": "#7F7F7F", "axes.labelcolor": INK,
    "xtick.color": INK, "ytick.color": INK, "axes.spines.top": False, "axes.spines.right": False,
    "axes.titlesize": 13, "axes.titleweight": "bold", "axes.titlecolor": BLUE, "legend.frameon": False,
})
OUT = "figures/slides"; os.makedirs(OUT, exist_ok=True)
S = json.load(open("results/sensory.json")); M = json.load(open("results/models.json")); E = json.load(open("results/extra.json"))
ICC = S["icc_k"]
NICE_F = {"summary": "Summary", "downsampled": "Downsampled", "pca": "PCA"}
NICE_L = {"ridge": "ridge", "lasso": "LASSO", "enet": "e-net", "svr": "SVR", "rf": "RF", "gbr": "boosting"}
nice = lambda k: NICE_F[k.split("+")[0]] + " + " + NICE_L[k.split("+")[1]]


def save(fig, name):
    fig.tight_layout(); fig.savefig(f"{OUT}/{name}.png", dpi=200); plt.close(fig)


def label_bars(ax, bars, fmt="{:.2f}", horiz=False, pad=0.01):
    for b in bars:
        if horiz:
            ax.text(b.get_width() + pad, b.get_y() + b.get_height() / 2, fmt.format(b.get_width()), va="center", fontsize=10, color=INK)
        else:
            ax.text(b.get_x() + b.get_width() / 2, b.get_height() + pad, fmt.format(b.get_height()), ha="center", va="bottom", fontsize=10, color=INK)


# 1. example voltammograms
from models import load_voltammetry, ELECTRODES
curves = load_voltammetry("data/voltammetry")
fig, axs = plt.subplots(1, 4, figsize=(13, 3.0))
cols = [BLUE, GOLD, LBLUE, "#4F6D8F", "#C99700"]
for ax, (e, d) in zip(axs, curves.items()):
    t = np.arange(d.shape[1]) / d.shape[1] * 5
    for c, s in zip(cols, d.index[:5]):
        ax.plot(t, d.loc[s].values * 1e3, lw=.7, c=c)
    ax.set_title({"au": "Gold (Au)", "cu": "Copper (Cu)", "gc": "Glassy carbon", "ni": "Nickel (Ni)"}[e]); ax.set_xlabel("Sweep cycle")
axs[0].set_ylabel("Current (mA)")
save(fig, "voltammograms")

# 2. target distribution and grader boxplots
sens = pd.read_csv("data/sensory_scores.csv"); panel = pd.read_csv("data/panel_means.csv")
fig, ax = plt.subplots(1, 2, figsize=(12, 4.2))
ax[0].hist(panel.y, bins=25, color=BLUE, edgecolor="white"); ax[0].axvline(7.5, ls="--", c=GOLD, lw=2)
ax[0].set_xlabel("Panel-mean quality"); ax[0].set_ylabel("Coffees"); ax[0].set_title("Target distribution")
from sensory_analysis import GRADER_CODES
sens["grader"] = sens.grader.map(GRADER_CODES)
sens["score"] = sens[["aroma", "bouquet", "aftertaste", "acidity", "sweetness", "bitterness", "body"]].mean(axis=1); ycol = "score"
order = sorted(sens.grader.unique())
bp = ax[1].boxplot([sens[ycol][sens.grader == g] for g in order], tick_labels=order, patch_artist=True, widths=.55)
for b in bp["boxes"]: b.set(facecolor=LBLUE, edgecolor=BLUE)
for m in bp["medians"]: m.set(color=GOLD, lw=2.5)
ax[1].set_ylabel("Individual score"); ax[1].set_title("Scores by grader")
save(fig, "sensory_overview")

# 3. mean curves for good vs other coffees
ids = sorted(set(panel.sample_id).intersection(*[set(d.index) for d in curves.values()]))
pm = panel.set_index("sample_id").loc[ids]; good = pm.y.values > 7.5
fig, axs = plt.subplots(2, 4, figsize=(13, 4.8), sharex=True, gridspec_kw={"height_ratios": [1.3, 1]})
for j, e in enumerate(ELECTRODES):
    d = curves[e].loc[ids].dropna(axis=1).values * 1e3
    n = d.shape[1]; d = d[:, int(n * 2 / 5):int(n * 3 / 5)]; t = np.linspace(0, 1, d.shape[1])
    g, o = d[good], d[~good]
    axs[0, j].plot(t, o.mean(0), c=LBLUE, lw=1.6, label=f"≤ 7.5 (n={len(o)})")
    axs[0, j].plot(t, g.mean(0), c=BLUE, lw=1.6, label=f"> 7.5 (n={len(g)})")
    axs[0, j].set_title(e.upper())
    diff = g.mean(0) - o.mean(0); se = np.sqrt(g.var(0, ddof=1) / len(g) + o.var(0, ddof=1) / len(o))
    axs[1, j].fill_between(t, diff - 1.96 * se, diff + 1.96 * se, color=GOLD, alpha=.45, lw=0)
    axs[1, j].plot(t, diff, c=BLUE, lw=1.1); axs[1, j].axhline(0, c="grey", lw=.6)
    axs[1, j].set_xlabel("Position within cycle 3")
axs[0, 0].set_ylabel("Mean current (mA)"); axs[1, 0].set_ylabel("Difference\n(good − other)")
axs[0, 0].legend(fontsize=9)
save(fig, "mean_curves")

# 4. roast vs quality
RQ = E["roast_quality"]
fig, ax = plt.subplots(figsize=(7.5, 4.6))
labs = [f"{r.capitalize()} (n={n})" for r, n in zip(RQ["roast"], RQ["size"])]
bars = ax.barh(labs, RQ["mean"], color=[GOLD if r == "filter" else BLUE for r in RQ["roast"]])
ax.set_xlim(5.5, 8.5); ax.set_xlabel("Mean panel quality"); label_bars(ax, bars, horiz=True, pad=.03)
ax.set_title("Mean panel quality by roast label")
save(fig, "roast_quality")

# 5. variance share by attribute
attrs = ["aroma", "bouquet", "aftertaste", "acidity", "sweetness", "bitterness", "body"]
cs = [S["per_attribute"][a]["coffee_share"] for a in attrs]; gs = [S["per_attribute"][a]["grader_share"] for a in attrs]
fig, ax = plt.subplots(figsize=(8.5, 4.6))
ax.bar([a.capitalize() for a in attrs], cs, color=BLUE, label="Coffee"); ax.bar([a.capitalize() for a in attrs], gs, bottom=cs, color=GOLD, label="Grader")
ax.set_ylim(0, 1); ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0)); ax.legend(loc="upper right", ncol=2)
ax.set_title("Share of rating variance by attribute"); plt.setp(ax.get_xticklabels(), rotation=20)
save(fig, "variance_by_attribute")

# 6. model R2 (main) and with CIs (appendix)
lopo = sorted([(k, v) for k, v in M["lopo"].items() if k != "mean_baseline"], key=lambda kv: kv[1]["r2"])
fig, ax = plt.subplots(figsize=(8.5, 5.2))
bars = ax.barh([nice(k) for k, _ in lopo], [v["r2"] for _, v in lopo], color=[GOLD if i == len(lopo) - 1 else BLUE for i in range(len(lopo))])
label_bars(ax, bars, horiz=True); ax.axvline(ICC, ls="--", c=GOLD, lw=2); ax.text(ICC - .01, 0, f"panel ceiling {ICC:.2f}", ha="right", va="bottom", fontsize=10, color=INK)
ax.set_xlim(0, 1); ax.set_xlabel("Out-of-sample R² (leave-one-product-out)"); ax.tick_params(axis="y", labelsize=10)
save(fig, "model_r2")
fig, ax = plt.subplots(figsize=(8.5, 5.2))
r2 = np.array([v["r2"] for _, v in lopo]); lo = r2 - np.array([v["r2_ci"][0] for _, v in lopo]); hi = np.array([v["r2_ci"][1] for _, v in lopo]) - r2
ax.barh([nice(k) for k, _ in lopo], r2, xerr=[lo, hi], color=BLUE, ecolor=INK, capsize=3)
ax.axvline(ICC, ls="--", c=GOLD, lw=2); ax.text(ICC - .01, len(lopo) - 1, f"panel ceiling\n(ICC = {ICC:.2f})", ha="right", va="top", fontsize=10)
ax.set_xlim(0, 1); ax.set_xlabel("Out-of-sample R² with bootstrap 95% CI"); ax.tick_params(axis="y", labelsize=10)
save(fig, "model_ci")

# 7. predicted vs observed
pr = pd.read_csv("results/predictions.csv"); y, p = pr.y.values, pr["downsampled+gbr"].values
r = np.corrcoef(y, p)[0, 1]
fig, ax = plt.subplots(figsize=(5.6, 5.0))
ax.scatter(y, p, s=28, c=BLUE, alpha=.75, edgecolors="white", linewidths=.5)
ax.plot([5.8, 8.8], [5.8, 8.8], ls="--", c=GOLD, lw=2); ax.set_xlim(5.8, 8.8); ax.set_ylim(5.8, 8.8)
ax.set_xlabel("Panel quality"); ax.set_ylabel("Predicted quality"); ax.set_title(f"Out-of-fold predictions (r = {r:.2f})")
save(fig, "pred_vs_obs")

# 8. per-electrode R2
PE = E["per_electrode"]; el = [("au", "Gold"), ("cu", "Copper"), ("gc", "Glassy\ncarbon"), ("ni", "Nickel")]
vals = [PE[k]["only_r2"] for k, _ in el] + [M["lopo"]["summary+ridge"]["r2"]]
fig, ax = plt.subplots(figsize=(7.5, 4.8))
bars = ax.bar([n for _, n in el] + ["All four"], vals, color=[LBLUE] * 4 + [BLUE]); label_bars(ax, bars)
ax.set_ylim(0, .5); ax.set_ylabel("R² (summary features + ridge)"); ax.set_title("One electrode at a time vs all four")
save(fig, "electrodes")

# 9. producer-out and roast checks
pk = list(M["producer_cv"])
fig, axs = plt.subplots(1, 2, figsize=(12.5, 4.6), gridspec_kw={"width_ratios": [1.25, 1]})
x = np.arange(len(pk)); w = .38
b1 = axs[0].bar(x - w / 2, [M["lopo"][k]["r2"] for k in pk], w, color=BLUE, label="Leave-one-product-out")
b2 = axs[0].bar(x + w / 2, [M["producer_cv"][k]["r2"] for k in pk], w, color=GOLD, label="Leave-one-producer-out")
label_bars(axs[0], b1); label_bars(axs[0], b2)
axs[0].set_xticks(x, [nice(k).replace(" + ", "\n+ ") for k in pk], fontsize=10); axs[0].set_ylim(0, .6); axs[0].set_ylabel("R²")
axs[0].legend(loc="upper left", fontsize=10); axs[0].set_title("Holding out whole roasters lowers R²")
rc = M["roast_check"]
b = axs[1].bar(["Roast/grind\nonly", "Voltammetry\nonly", "Both"], [rc["roast_only"]["r2"], rc["voltammetry_only"]["r2"], rc["both"]["r2"]], color=[GOLD, BLUE, LBLUE])
label_bars(axs[1], b); axs[1].set_ylim(0, .7); axs[1].set_title(f"Coffees with known roast (n = {rc['n']})")
save(fig, "checks")

# 10. per-attribute R2 and learning curve
pa = sorted([(a, M["per_attribute"][a]["r2"]) for a in attrs], key=lambda t: t[1])
fig, axs = plt.subplots(1, 2, figsize=(12.5, 4.6))
b = axs[0].barh([a.capitalize() for a, _ in pa], [v for _, v in pa], color=BLUE); label_bars(axs[0], b, horiz=True)
axs[0].set_xlim(0, .55); axs[0].set_xlabel("R²"); axs[0].set_title("Per-attribute R²")
lc = pd.DataFrame(M["learning_curve"])
axs[1].plot(lc.n, lc.test_mae, "o-", c=BLUE, lw=2.2, label="Test MAE"); axs[1].plot(lc.n, lc.train_mae, "o-", c=GOLD, lw=2.2, label="Train MAE")
axs[1].set_xlabel("Training coffees"); axs[1].set_ylabel("MAE (points)"); axs[1].legend(); axs[1].set_title("Learning curve")
save(fig, "attributes_learning")

# 11. Spearman-Brown curve and panel sizes
i1 = S["icc_1"]; ks = np.array([1, 2, 3, 4, 5, 6, 8])
fig, axs = plt.subplots(1, 2, figsize=(12.5, 4.6), gridspec_kw={"width_ratios": [1.4, 1]})
sb = ks * i1 / (1 + (ks - 1) * i1)
axs[0].plot(ks, sb, "o-", c=BLUE, lw=2.5, ms=8)
for k, v in zip(ks, sb): axs[0].text(k, v + .008, f"{v:.2f}", ha="center", fontsize=10)
axs[0].axhline(ICC, ls="--", c=GOLD, lw=2); axs[0].set_ylim(.7, 1.0); axs[0].set_xlabel("Graders per coffee"); axs[0].set_ylabel("Reliability of panel mean")
axs[0].set_title("Spearman–Brown: more graders, more reliable")
pc = S["panel_size_counts"]
b = axs[1].bar([f"{k} grader" + ("s" if k != "1" else "") for k in pc], list(pc.values()), color=[LBLUE, BLUE, BLUE, BLUE])
label_bars(axs[1], b, fmt="{:.0f}", pad=1); axs[1].set_ylabel("Coffees"); axs[1].set_title("Coffees by panel size")
save(fig, "panel_size")

# 12. feature set x learner
fsets = [("summary", "Summary (140)", LBLUE), ("downsampled", "Downsampled (456)", BLUE), ("pca", "PCA (60)", GOLD)]
ls = [("ridge", "Ridge"), ("svr", "SVR"), ("rf", "Random forest"), ("gbr", "Boosting")]
fig, ax = plt.subplots(figsize=(8.5, 4.8)); x = np.arange(len(ls)); w = .27
for i, (f, fn, c) in enumerate(fsets):
    v = [M["lopo"].get(f + "+" + l, {}).get("r2", np.nan) for l, _ in ls]
    bars = ax.bar(x + (i - 1) * w, v, w, color=c, label=fn)
    label_bars(ax, [bb for bb, vv in zip(bars, v) if not np.isnan(vv)])
ax.set_xticks(x, [n for _, n in ls]); ax.set_ylim(0, .55); ax.set_ylabel("LOPO R²"); ax.legend(ncol=3, loc="upper left", fontsize=10)
ax.set_title("R² by feature set and learner")
save(fig, "feature_sets")
print("wrote", sorted(os.listdir(OUT)))
