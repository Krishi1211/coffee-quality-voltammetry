"""Panel reliability and variance decomposition for the Q-grader scores.

Crossed random-effects model  y_ij = mu + b_i (coffee) + a_j (grader) + e_ij, fitted by REML.
Outputs results/sensory.json and two figures.
"""
import json, numpy as np, pandas as pd
import statsmodels.formula.api as smf
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ATTRS = ["aroma", "bouquet", "aftertaste", "acidity", "sweetness", "bitterness", "body"]
GRADER_CODES = {"Евдокимов В.": "G1", "Нестеров А.": "G2", "Леонова Т.": "G3", "Печуркин А.": "G4"}


def load(path="data/sensory_scores.csv"):
    df = pd.read_csv(path)
    df["grader"] = df["grader"].map(GRADER_CODES).fillna(df["grader"])
    df["y"] = df[ATTRS].mean(axis=1, skipna=True)          # y_ij: mean of the 7 attribute scores
    df = df[df[ATTRS].notna().sum(axis=1) >= 5].copy()     # drop near-empty sheets
    df["producer"] = df["name"].str.split(r"\s*[-–]\s*", n=1, regex=True).str[0].str.strip().str.lower()
    return df


def variance_components(df, col="y"):
    d = df[["sample_id", "grader", col]].dropna().rename(columns={col: "v"})
    d["one"] = 1
    m = smf.mixedlm("v ~ 1", d, groups="one", re_formula="0",
                    vc_formula={"coffee": "0 + C(sample_id)", "grader": "0 + C(grader)"})
    r = m.fit(reml=True, method=["lbfgs"])
    vc = dict(zip(m.exog_vc.names, r.vcomp))
    return {"coffee": float(vc["coffee"]), "grader": float(vc["grader"]), "resid": float(r.scale)}


def icc_k(vc, k):
    return vc["coffee"] / (vc["coffee"] + (vc["grader"] + vc["resid"]) / k)


def split_half(df, n_rep=400, seed=0):
    """Split-half Spearman-Brown on coffees with an even number (2 or 4) of graders."""
    rng = np.random.default_rng(seed)
    g = {s: x["y"].values for s, x in df.groupby("sample_id") if len(x) in (2, 4)}
    rs = []
    for _ in range(n_rep):
        a, b = [], []
        for v in g.values():
            p = rng.permutation(len(v)); h = len(v) // 2
            a.append(v[p[:h]].mean()); b.append(v[p[h:]].mean())
        r = np.corrcoef(a, b)[0, 1]
        rs.append(2 * r / (1 + r))
    return float(np.mean(rs)), float(np.percentile(rs, 2.5)), float(np.percentile(rs, 97.5)), len(g)


def main():
    df = load()
    panel = df.groupby("sample_id").agg(y=("y", "mean"), J=("y", "size"),
                                        grind_roast=("grind_roast", "first"),
                                        producer=("producer", "first")).reset_index()
    panel.to_csv("data/panel_means.csv", index=False)

    multi = df[df.sample_id.isin(panel.sample_id[panel.J >= 2])]
    vc = variance_components(multi)
    tot = sum(vc.values())
    k_h = float(len(panel[panel.J >= 2]) / (1 / panel.J[panel.J >= 2]).sum())
    sb = split_half(df)

    per_attr = {}
    for a in ATTRS:
        v = variance_components(multi, a); t = sum(v.values())
        per_attr[a] = {"coffee_share": v["coffee"] / t, "grader_share": v["grader"] / t,
                       "icc_k": icc_k(v, k_h)}

    out = {
        "n_ratings": int(len(df)), "n_coffees": int(panel.sample_id.nunique()),
        "graders": df.grader.value_counts().to_dict(),
        "panel_size_counts": panel.J.value_counts().sort_index().to_dict(),
        "panel_mean": {"mean": float(panel.y.mean()), "sd": float(panel.y.std()),
                       "min": float(panel.y.min()), "max": float(panel.y.max())},
        "rating_mean": {"mean": float(df.y.mean()), "sd": float(df.y.std())},
        "grader_means": df.groupby("grader").y.mean().to_dict(),
        "variance_components": vc,
        "shares": {k: v / tot for k, v in vc.items()},
        "harmonic_mean_panel_size": k_h,
        "icc_k": icc_k(vc, k_h), "icc_1": icc_k(vc, 1),
        "split_half_sb": {"mean": sb[0], "lo": sb[1], "hi": sb[2], "n_coffees": sb[3]},
        "per_attribute": per_attr,
    }
    json.dump(out, open("results/sensory.json", "w"), indent=2, ensure_ascii=False)
    print(json.dumps({k: out[k] for k in ["n_ratings", "n_coffees", "panel_size_counts", "panel_mean",
                                         "shares", "harmonic_mean_panel_size", "icc_k", "icc_1",
                                         "split_half_sb", "grader_means"]}, indent=1))

    # Figures
    fig, ax = plt.subplots(1, 2, figsize=(9, 3.4))
    ax[0].hist(panel.y, bins=25, color="#8c5a3c", edgecolor="white")
    ax[0].set_xlabel("Panel-mean quality $y_i$"); ax[0].set_ylabel("Coffees")
    ax[0].axvline(7.5, ls="--", c="k", lw=1); ax[0].set_title("Target distribution")
    order = sorted(out["grader_means"])
    ax[1].boxplot([df.y[df.grader == g] for g in order], tick_labels=order)
    ax[1].set_ylabel("Individual score $y_{ij}$"); ax[1].set_title("Scores by grader")
    fig.tight_layout(); fig.savefig("figures/sensory_overview.pdf"); fig.savefig("figures/sensory_overview.png", dpi=200)

    fig, ax = plt.subplots(figsize=(6, 3.2))
    names = list(per_attr); cs = [per_attr[a]["coffee_share"] for a in names]; gs = [per_attr[a]["grader_share"] for a in names]
    ax.bar(names, cs, color="#8c5a3c", label="coffee")
    ax.bar(names, gs, bottom=cs, color="#d9b38c", label="grader")
    ax.set_ylabel("Share of rating variance"); ax.set_ylim(0, 1); ax.legend(frameon=False)
    plt.setp(ax.get_xticklabels(), rotation=30, ha="right")
    fig.tight_layout(); fig.savefig("figures/variance_by_attribute.pdf"); fig.savefig("figures/variance_by_attribute.png", dpi=200)


if __name__ == "__main__":
    main()
