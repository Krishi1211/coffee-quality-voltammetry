"""One-off helper: convert the 'All Panelists' sheet (exported to a Markdown table)
into a tidy CSV. Use load_scores_xlsx in data_io.py when the original .xlsx is available."""
import sys, pandas as pd, numpy as np

SCORE_COLS = {"aroma": 5, "bouquet": 7, "aftertaste": 9, "acidity": 12,
              "sweetness": 15, "bitterness": 18, "body": 20}
INTENSITY_COLS = {"acidity_int": 11, "sweetness_int": 14, "bitterness_int": 17}

def to_float(x):
    try:
        return float(x.replace(",", "."))
    except (ValueError, AttributeError):
        return np.nan

def main(md_path, out_csv):
    lines = open(md_path, encoding="utf-8").read().split("\n")
    end = next(i for i, l in enumerate(lines) if l.startswith("## ") and i > 0)
    rows = [l for l in lines[:end] if l.startswith("|")][4:]
    recs = []
    for r in rows:
        c = [x.strip() for x in r.strip("|").split("|")]
        rec = {"sample_id": int(c[0]), "grader": c[1], "name": c[2], "grind_roast": c[3]}
        rec.update({k: to_float(c[i]) for k, i in SCORE_COLS.items()})
        rec.update({k: c[i] for k, i in INTENSITY_COLS.items()})
        recs.append(rec)
    df = pd.DataFrame(recs)
    # grind/roast and name are often filled only on one grader's row: propagate within sample
    for col in ["grind_roast", "name"]:
        df[col] = df[col].replace("", np.nan)
        df[col] = df.groupby("sample_id")[col].transform(lambda s: s.ffill().bfill())
    df.to_csv(out_csv, index=False)
    print(df.shape, df.sample_id.nunique(), "samples")

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
