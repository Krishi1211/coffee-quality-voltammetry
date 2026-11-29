#!/usr/bin/env bash
# Reproduce every number, figure, table and the slide deck.
# The voltammetry CSVs are already in data/voltammetry/ (Coffee Taste 2025, Zenodo 10.5281/zenodo.20840464, CC BY 4.0).
# Optional: put panelists_scores_EN.xlsx from the same record in data/ to rebuild data/sensory_scores.csv from source.
set -euo pipefail
cd "$(dirname "$0")"
if [ -f data/panelists_scores_EN.xlsx ]; then
  python src/parse_scores_xlsx.py data/panelists_scores_EN.xlsx data/sensory_scores.csv
fi
python src/sensory_analysis.py              # panel reliability, variance components  -> results/sensory.json
python src/models.py data/voltammetry       # LOPO / producer CV models and checks    -> results/models.json, predictions.csv
PYTHONPATH=src python src/extra_figures.py  # per-electrode, roast, confusion matrix  -> results/extra.json
python src/make_tables.py                   # LaTeX macros and tables for the report  -> report/numbers.tex
if command -v node >/dev/null; then
  (cd slides && npm install --silent && node build_deck.js)   # -> slides/coffee_voltammetry.pptx
fi
