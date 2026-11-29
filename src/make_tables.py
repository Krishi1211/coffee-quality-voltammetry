"""Turn results/*.json into LaTeX macros (report/numbers.tex) and tables (report/tab_*.tex)."""
import json

S = json.load(open("results/sensory.json"))
M = json.load(open("results/models.json"))
f2 = lambda x: f"{x:.2f}"
f3 = lambda x: f"{x:.3f}"
pct = lambda x: f"{100 * x:.1f}\\%"

ATTR_NAMES = ["aroma", "bouquet", "aftertaste", "acidity", "sweetness", "bitterness", "body"]
LABEL = {"summary": "Summary descriptors", "downsampled": "Downsampled sweep", "pca": "Per-electrode PCA"}
LEARN = {"ridge": "Ridge", "lasso": "LASSO", "enet": "Elastic net", "svr": "SVR (RBF)", "rf": "Random forest",
         "gbr": "Gradient boosting"}

lopo = {k: v for k, v in M["lopo"].items() if k != "mean_baseline"}
best = max(lopo, key=lambda k: lopo[k]["r2"])
gm = S["grader_means"]
ps = S["panel_size_counts"]

macros = {
    "NRatings": S["n_ratings"], "NCoffeesSensory": S["n_coffees"],
    "GradersCounts": ", ".join(str(S["graders"][g]) for g in sorted(S["graders"])),
    "PanelSizes": f"{ps.get('1', 0)} coffees have one grader, {ps.get('2', 0)} have two, "
                  f"{ps.get('3', 0)} have three, and {ps.get('4', 0)} have four",
    "PanelMean": f2(S["panel_mean"]["mean"]), "PanelSD": f2(S["panel_mean"]["sd"]),
    "PanelMin": f2(S["panel_mean"]["min"]), "PanelMax": f2(S["panel_mean"]["max"]),
    "ShareCoffee": pct(S["shares"]["coffee"]), "ShareGrader": pct(S["shares"]["grader"]),
    "ShareResid": pct(S["shares"]["resid"]),
    "CoffeeShare": f2(S["shares"]["coffee"]),
    "Khar": f2(S["harmonic_mean_panel_size"]), "ICCk": f2(S["icc_k"]), "ICCone": f2(S["icc_1"]),
    "SBmean": f2(S["split_half_sb"]["mean"]), "SBlo": f2(S["split_half_sb"]["lo"]),
    "SBhi": f2(S["split_half_sb"]["hi"]), "SBn": S["split_half_sb"]["n_coffees"],
    "GraderMeanMin": f2(min(gm.values())), "GraderMeanMax": f2(max(gm.values())),
    "NCoffees": M["info"]["n_coffees"], "NProducers": M["info"]["n_producers"],
    "PointsPerElectrode": f"{list(M['info']['points_per_electrode'].values())[0]:,}".replace(",", "{,}"),
    "NRawFeatures": f"{M['info']['n_features']['raw']:,}".replace(",", "{,}"),
    "NSummaryFeatures": M["info"]["n_features"]["summary"],
    "NDownFeatures": M["info"]["n_features"]["downsampled"],
    "BaselineRtwo": f3(M["lopo"]["mean_baseline"]["r2"]),
    "BestModel": f"{LABEL[best.split('+')[0]].lower()} + {LEARN[best.split('+')[1]]}",
    "BestRtwo": f3(lopo[best]["r2"]), "BestLo": f3(lopo[best]["r2_ci"][0]), "BestHi": f3(lopo[best]["r2_ci"][1]),
    "BestRMSE": f3(lopo[best]["rmse"]), "BestMAE": f3(lopo[best]["mae"]), "BestR": f2(lopo[best]["r"]),
    "BestSlope": f2(lopo[best]["calib_slope"]), "BestInt": f2(lopo[best]["calib_int"]),
    "BestFrac": pct(lopo[best]["r2"] / S["icc_k"]),
    "SumRidge": f3(lopo["summary+ridge"]["r2"]),
    "SumRidgeLo": f3(lopo["summary+ridge"]["r2_ci"][0]), "SumRidgeHi": f3(lopo["summary+ridge"]["r2_ci"][1]),
    "IndRtwo": f3(M["individual"]["r2"]), "IndLo": f3(M["individual"]["r2_ci"][0]),
    "IndHi": f3(M["individual"]["r2_ci"][1]), "IndN": M["individual"]["n"],
    "IndOracle": f3(M["individual"]["oracle_r2"]),
    "ClsAcc": pct(M["classification_7_5"]["accuracy"]), "ClsFone": f2(M["classification_7_5"]["f1"]),
    "ClsBase": pct(M["classification_7_5"]["base_rate"]),
}
if "roast_check" in M:
    rc = M["roast_check"]
    macros.update({"RoastN": rc["n"], "RoastOnly": f3(rc["roast_only"]["r2"]),
                   "VoltOnly": f3(rc["voltammetry_only"]["r2"]), "RoastBoth": f3(rc["both"]["r2"])})
lc = M["learning_curve"]
macros.update({"LCfirstN": lc[0]["n"], "LClastN": lc[-1]["n"],
               "LCgapFirst": f3(lc[0]["test_mae"] - lc[0]["train_mae"]),
               "LCgapLast": f3(lc[-1]["test_mae"] - lc[-1]["train_mae"]),
               "LCtestFirst": f3(lc[0]["test_mae"]), "LCtestLast": f3(lc[-1]["test_mae"])})

with open("report/numbers.tex", "w") as fh:
    for k, v in macros.items():
        fh.write(f"\\newcommand{{\\{k}}}{{{v}}}\n")

# Table: all LOPO models
rows = []
for fs in ["summary", "downsampled", "pca"]:
    for ln in LEARN:
        k = f"{fs}+{ln}"
        if k not in lopo:
            continue
        m = lopo[k]
        b = (lambda s: f"\\textbf{{{s}}}") if k == best else (lambda s: s)
        rows.append(f"{LABEL[fs]} & {LEARN[ln]} & {b(f3(m['r2']))} & [{f3(m['r2_ci'][0])}, {f3(m['r2_ci'][1])}] & "
                    f"{f3(m['rmse'])} & {f3(m['mae'])} & {f2(m['r'])} & {f2(m['calib_slope'])} \\\\")
    rows.append("\\midrule")
b = M["lopo"]["mean_baseline"]
rows.append(f"Training mean & --- & {f3(b['r2'])} & --- & {f3(b['rmse'])} & {f3(b['mae'])} & --- & --- \\\\")
with open("report/tab_models.tex", "w") as fh:
    fh.write("\n".join(rows))

# Table: producer CV vs LOPO
rows = []
for k, m in M["producer_cv"].items():
    fs, ln = k.split("+")
    rows.append(f"{LABEL[fs]} + {LEARN[ln]} & {f3(lopo[k]['r2'])} & {f3(m['r2'])} & "
                f"[{f3(m['r2_ci'][0])}, {f3(m['r2_ci'][1])}] \\\\")
with open("report/tab_producer.tex", "w") as fh:
    fh.write("\n".join(rows))

# Table: per attribute (reliability and predictability)
rows = []
for a in ATTR_NAMES:
    pa, ma = S["per_attribute"][a], M["per_attribute"][a]
    rows.append(f"{a.capitalize()} & {pct(pa['coffee_share'])} & {pct(pa['grader_share'])} & {f2(pa['icc_k'])} & "
                f"{f3(ma['r2'])} & [{f3(ma['r2_ci'][0])}, {f3(ma['r2_ci'][1])}] \\\\")
with open("report/tab_attributes.tex", "w") as fh:
    fh.write("\n".join(rows))
print("best:", best, lopo[best]["r2"])
