"""Build data/sensory_scores.csv from the original panelists_scores_EN.xlsx ('All Panelists' sheet).

The sheet has two header rows (attribute group, then field name); columns are read by position,
matching parse_scores_md.py.
"""
import sys, numpy as np, pandas as pd
from parse_scores_md import SCORE_COLS, INTENSITY_COLS


def main(xlsx, out_csv):
    raw = pd.read_excel(xlsx, sheet_name="All Panelists", header=None, dtype=str).fillna("")
    start = next(i for i in range(len(raw)) if raw.iat[i, 0].strip().isdigit())
    recs = []
    for _, c in raw.iloc[start:].iterrows():
        c = [str(x).strip() for x in c]
        if not c[0].isdigit():
            continue
        rec = {"sample_id": int(c[0]), "grader": c[1], "name": c[2], "grind_roast": c[3]}
        rec.update({k: pd.to_numeric(c[i].replace(",", "."), errors="coerce") for k, i in SCORE_COLS.items()})
        rec.update({k: c[i] for k, i in INTENSITY_COLS.items()})
        recs.append(rec)
    df = pd.DataFrame(recs)
    for col in ["grind_roast", "name"]:
        df[col] = df[col].replace("", np.nan)
        df[col] = df.groupby("sample_id")[col].transform(lambda s: s.ffill().bfill())
    df.to_csv(out_csv, index=False)
    print(df.shape, df.sample_id.nunique(), "samples")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
