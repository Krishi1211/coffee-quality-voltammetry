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


