# Predicting Coffee Quality from Electrochemical Fingerprints

STA 221 (Fall 2026, UC Davis) course project by Ashay Katkar, Aryan Madhur Hamine, Urmil Jatin Chandarana and Krishi Prashant Shah.

**Question.** Can a four-electrode cyclic voltammetry "electronic tongue" predict the quality scores that certified SCA Q-graders give a coffee, and how close can it get to the panel's own reliability?

**Answer in one line.** The panel is reliable (ICC 0.90). Voltammetry predicts unseen coffees with R² ≈ 0.40–0.45 across six learners, about half of the achievable signal, and much of that signal is roast and roaster style.

📄 [Final report](report/STA221_final_report.pdf) · 📊 [Slides](slides/coffee_voltammetry.pptx) · 🧭 [Full project context](docs/PROJECT_CONTEXT.md) · 📝 [Proposal](docs/proposal/proposal.pdf)

## Key results

| | Value |
|---|---|
| Coffees / ratings / graders | 196 / 525 / 4 (167 coffees with all 4 electrodes, 25 producers) |
| Rating variance from coffee / grader / noise | 78% / 3% / 19% |
| Panel-mean reliability ICC(k̃ = 2.5), the R² ceiling | 0.90 (split-half 0.93) |
| Best leave-one-product-out R² | 0.45 [0.33, 0.56], downsampled sweep + gradient boosting, MAE 0.42 |
| Leave-one-producer-out R² | 0.18–0.35 |
| Roast/grind only vs voltammetry only (n = 84) | 0.55 vs 0.34 |
| Screening for quality > 7.5 | 75% accuracy, F1 0.70 |

## Repository layout

```
data/
  sensory_scores.csv        tidy cupping scores (one row per grader x coffee)
  panel_means.csv           panel-mean quality per coffee, panel size, roast/grind, producer
  voltammetry/              au/cu/gc/ni_dataset_CVA.csv raw voltammograms (5 cycles x 5,698 points)
src/
  parse_scores_xlsx.py      rebuild sensory_scores.csv from the Zenodo spreadsheet
  parse_scores_md.py        same, from a markdown export of the spreadsheet
  sensory_analysis.py       crossed random-effects model (REML), ICC, split-half reliability
  models.py                 features, learners, LOPO / producer-out CV, all model checks
  extra_figures.py          single-electrode models, roast-level quality, confusion matrix, mean curves
  make_tables.py            writes report/numbers.tex and report/tab_*.tex
results/                    JSON results, out-of-fold predictions, log
figures/                    every figure (PDF for LaTeX, PNG for slides)
report/                     LaTeX source and compiled final report
slides/                     23-slide deck following the report outline, its generator (build_deck.js) and theme helper
docs/
  PROJECT_CONTEXT.md        full write-up of the project: data, methods, every result, files
  proposal/                 proposal (LaTeX + PDF), references, professor Q&A prep
  syllabus.md               course project requirements
```

## Reproduce

```bash
pip install -r requirements.txt
./run_all.sh                                   # ~30 min on a laptop
cd report && pdflatex main && bibtex main && pdflatex main && pdflatex main
```

All preprocessing (scaling, tuning, PCA) is fitted inside each cross-validation fold. All random seeds are fixed (`SEED = 0`).

## Data and licence

Coffee Taste 2025 dataset, Golovinsky et al., Zenodo, https://doi.org/10.5281/zenodo.20840464 (v1.1), CC BY 4.0, for non-commercial research. The files in `data/` are redistributed here unchanged (voltammetry) or reshaped (sensory) with attribution. `slides/apply_theme.js` is a helper under the Apache License 2.0.
