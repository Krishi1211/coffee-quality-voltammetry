# Project Context: Predicting Coffee Quality from Electrochemical Fingerprints

STA 221, Fall 2026, UC Davis. Status as of Nov 28, 2026.

## 1. Team and deadlines

| Member | Email |
|---|---|
| Ashay Katkar | akatkar@ucdavis.edu |
| Aryan Madhur Hamine | ahamine@ucdavis.edu |
| Urmil Jatin Chandarana | uchandar@ucdavis.edu |
| Krishi Prashant Shah | krishah@ucdavis.edu |

Affiliation: Computer Science, UC Davis. Author order keeps Krishi last.

| Milestone | Date | Status |
|---|---|---|
| Group email to TA | Oct 16 | done |
| Proposal (2–4 pages, 2 papers, 2 methods) | Oct 30 | done (`notes/proposal.pdf`) |
| Proposal discussion with professor | early Nov | prep script in `notes/proposal-meeting-prep.pdf` |
| Slides (15-minute talk) | Nov 24 | done (20 slides) |
| Final report (10–15 pages, NeurIPS style) + GitHub code | Dec 11 | done, except the two cover-page placeholders |

## 2. The question

Certified SCA Q-graders score coffee on 7 attributes: aroma, bouquet, aftertaste, acidity, sweetness, bitterness and body, each on a 6–9 scale. Tasting panels are slow and expensive. A four-electrode cyclic-voltammetry "electronic tongue" (Au, Cu, glassy carbon, Ni) records a chemical fingerprint in minutes.

**Can that fingerprint predict the panel's quality score, and how close can it get to the best that is possible?**

Research questions:
- **Q1 Recoverability:** can voltammetry predict panel quality on coffees the model has not seen?
- **Q2 Ceiling:** how reliable is the panel itself, and how close do the models get to that?
- **Q3 Individuals:** can we predict a single grader's score?
- **Q4 Features:** do simple summaries match PCA and regularized models when p ≫ n?

What sets the project apart: every model is judged against the panel's own reliability (its ICC), not against R² = 1.

## 3. Data

**Source:** Coffee Taste 2025, Golovinsky et al., Zenodo, https://doi.org/10.5281/zenodo.20840464 (v1.1, CC BY 4.0, for non-commercial research).

- **Sensory scores** (`panelists_scores_EN.xlsx`): 196 coffees and 525 cupping sheets from 4 graders (G1–G4).
  - Each coffee has 2–4 graders. Panel sizes: 1 grader for 3 coffees, 2 for 98, 3 for 54, 4 for 41.
  - Target: the mean of the 7 attribute scores, averaged over the coffee's graders.
  - Panel mean 7.17, SD 0.74, range 6.0–8.6.
- **Voltammetry** (`electorchemical_data_csv.zip` → `data/voltammetry/{au,cu,gc,ni}_dataset_CVA.csv`):
  - Sweeps run from −2 to +2 V at 50 mV/s, for 5 cycles.
  - That gives 5,698 current values per electrode, or 22,792 per coffee.
- **Matched set:** 167 coffees from 25 producers, joined on `sample_id`.
- zenodo.org is blocked in the cloud environment. The spreadsheet was fetched through Firecrawl, and Krishi uploaded the zip.

## 4. Methods

1. **Panel ceiling.** Crossed random-effects model y_ij = μ + b_i (coffee) + a_j (grader) + ε, fitted by REML.
   - Reliability is ICC(k̃) at the harmonic-mean panel size k̃ = 2.5.
   - It is cross-checked with split-half Spearman–Brown on the 139 coffees with even-sized panels.
2. **Features**, with three representations:
   - Summary descriptors: 7 descriptors × 5 cycles × 4 electrodes = 140.
   - Downsampled sweep: every 50th point, 456 features.
   - Per-electrode PCA: 15 components each, 60 features.
3. **Learners:**
   - Ridge (GCV), LASSO and elastic net.
   - RBF-SVR (grid search).
   - Random forest (300 trees, depth 5).
   - Gradient boosting (200 trees, depth 3, learning rate 0.05, subsample 0.8).
4. **Validation:**
   - Leave-one-product-out, with 167 folds.
   - Leave-one-producer-out, with 25 folds.
   - All scaling, tuning and PCA are fitted inside each fold.
   - Bootstrap 95% CIs on R² (B = 2000). `SEED = 0` everywhere.
5. **Extra checks:**
   - Roast and grind labels only vs voltammetry only, on the 84 coffees with a known roast.
   - Individual grader scores, using out-of-fold panel predictions.
   - One model per attribute.
   - A learning curve.
   - Classification of quality above 7.5.
   - Single-electrode models.
   - Mean curves for good vs average coffees.

## 5. Results (all from `results/*.json`)

### Panel reliability
- Shares of rating variance: **coffee 78%**, **grader 3%**, residual 19%.
- ICC(1) = 0.78 for a single grader. **ICC(k̃ = 2.5) = 0.90**, which is the ceiling on achievable R².
- The split-half check gives 0.93.
- Every attribute is reliable. Aroma is the noisiest.

### Model comparison (leave-one-product-out R², with 95% CI)
| Model | R² | 95% CI | MAE |
|---|---|---|---|
| **Downsampled + boosting** | **0.451** | 0.33–0.56 | 0.425 |
| Downsampled + RF | 0.447 | 0.33–0.54 | 0.421 |
| Downsampled + SVR | 0.447 | 0.32–0.55 | 0.420 |
| PCA + SVR | 0.440 | 0.33–0.54 | 0.425 |
| PCA + RF | 0.436 | 0.33–0.53 | 0.423 |
| Downsampled + ridge | 0.416 | 0.30–0.52 | 0.434 |
| Downsampled + e-net | 0.414 | 0.30–0.51 | 0.435 |
| Summary + LASSO | 0.404 | 0.28–0.50 | 0.433 |
| Summary + e-net | 0.399 | 0.27–0.50 | 0.434 |
| Summary + ridge | 0.398 | 0.27–0.50 | 0.439 |
| Downsampled + LASSO | 0.395 | 0.28–0.49 | 0.446 |
| Summary + SVR | 0.385 | 0.24–0.50 | 0.436 |
| Summary + RF | 0.379 | 0.25–0.49 | 0.444 |
| Summary + boosting | 0.372 | 0.23–0.49 | 0.447 |
| PCA + ridge | 0.360 | 0.22–0.48 | 0.450 |
| Mean baseline | −0.01 | | 0.611 |

What this shows:
- Voltammetry recovers about half of the reliable signal (0.45 out of a possible 0.90).
- The confidence intervals all overlap, so the choice of learner matters little.
- The full downsampled curve beats hand-made summaries for every learner except LASSO.

### Checks
- **Holding out whole producers** lowers R² to 0.18–0.35:
  - summary + SVR 0.18
  - summary + RF 0.27
  - summary + ridge 0.29
  - downsampled + ridge 0.35

  So part of the signal is house style.
- **Roast check (n = 84):** roast and grind labels alone give 0.55, voltammetry alone 0.34, and both together 0.53. On these coffees the instrument adds nothing beyond roast.
- **Mean quality by roast label:**

  | Roast | Mean quality | n |
  |---|---|---|
  | Dark | 6.26 | 4 |
  | Medium | 6.67 | 24 |
  | Milk | 7.10 | 4 |
  | Light | 7.14 | 3 |
  | Espresso | 7.27 | 20 |
  | Filter | 7.94 | 32 |

  The groups are small.
- **Single electrode (summary + ridge):** Cu 0.28, Au 0.25, GC 0.22, Ni 0.10. All four together reach 0.40.
- **Per attribute (summary + ridge R²):**

  | Attribute | R² |
  |---|---|
  | Bitterness | 0.44 |
  | Sweetness | 0.41 |
  | Body | 0.38 |
  | Bouquet | 0.36 |
  | Acidity | 0.36 |
  | Aftertaste | 0.35 |
  | Aroma | 0.31 |

  Aroma comes from volatiles, which the liquid-phase electrodes do not measure.
- **Individual grader scores:** R² 0.37, CI 0.29–0.44, on 463 ratings. The bound is 0.78, and an oracle that knows the true panel mean reaches 0.83.
- **Learning curve:** test MAE falls from 0.58 at n = 15 to about 0.45 by n = 80, then flattens. More of the same data would not help much.
- **Screening for quality above 7.5** (downsampled + boosting):
  - Accuracy 75% and F1 0.70, against a base rate of 39%.
  - 47 hits, 18 misses, 23 false alarms and 79 correct rejects.
- **Predicted vs observed:** r = 0.67. Predictions are pulled toward the mean at the extremes.

### Honest caveats
- The numbers in the proposal's table were placeholders and were never computed. The report uses the real results above.
- Some Ni recordings have flat or dropout segments. They were kept and listed as a limitation.
- Roast labels were parsed from product names using keywords.

## 6. Related work used
- Cortez et al. 2009, *Decision Support Systems*: wine quality from physicochemical data, with SVM as the best model. It treats the taster score as noise-free.
- Domínguez et al. 2014, *Sensors*, doi 10.3390/s140917770: a voltammetric e-tongue classifies the origin of 42 Mexican coffees with 97.5% accuracy.
- All BibTeX entries were checked against their DOIs. An earlier "Ceto 2012" coffee reference turned out to be fake and was removed.

## 7. Files

All files are under `coffee-project/` unless noted.

| Path | What it is |
|---|---|
| `README.md`, `requirements.txt`, `run_all.sh` | How to reproduce (about 30 min on a laptop) |
| `data/sensory_scores.csv`, `data/panel_means.csv` | Tidy sensory data |
| `src/parse_scores_xlsx.py` | Rebuilds the sensory CSV from the xlsx |
| `src/sensory_analysis.py` | Variance components and ICC → `results/sensory.json` |
| `src/models.py` | All CV experiments → `results/models.json`, `predictions.csv` |
| `src/extra_figures.py` | Per-electrode, roast and confusion analyses → `results/extra.json`, mean-curve figure |
| `src/make_tables.py` | Writes `report/numbers.tex` and the `tab_*.tex` tables |
| `figures/` | Every figure, as PDF and PNG |
| `report/main.tex` → `STA221_final_report.pdf` | 11-page final report |
| `slides/coffee_voltammetry.pptx` | 20-slide deck with speaker notes |
| `slides/build_deck.js` | Generator for the deck |
| `../coffee-project-code.zip` | Code bundle without the raw voltammetry |
| `../notes/proposal.tex/.pdf`, `references.bib` | The submitted proposal |
| `../notes/proposal-meeting-prep.pdf` | Q&A script for the professor meeting |
| `../notes/syllabus.md` | Project requirements |

## 8. Slide deck outline (20 slides)
1. Title
2. Roadmap
3. Problem and Q1–Q4
4. Data
5. What the panel scores look like
6. Related work
7. Pipeline
8. Ceiling (78% / 3% / 0.90)
9. More graders, more reliable scores (Spearman–Brown)
10. Model R² bars
11. Confidence intervals overlap
12. Full curve beats hand-made features
13. Predictions track the panel, plus the screening grid
14. Where good and average coffees differ
15. Electrode comparison
16. Roast drives the score
17. Producer and roast checks
18. Attributes and learning curve
19. Limitations and next steps
20. Takeaways

## 9. Still to do
- Fill in the **contributions** and the **GitHub repo link** on the report cover (`report/front.tex`, the `[fill in]` and `[your-repo]` placeholders). Then rebuild with `pdflatex main && bibtex main && pdflatex main && pdflatex main`.
- Push the code to a GitHub repo for the Dec 11 submission. Raw voltammetry stays out because of size and license; the README explains how to download it.
- Rehearse the talk at about 45 seconds per slide. If you need to cut, drop slides 11 and 12 first.

## 10. One-paragraph summary
Q-grader panels are reliable: 78% of rating variance is the coffee and the panel-mean ICC is 0.90. Against that ceiling, cyclic voltammetry predicts unseen coffees with R² of about 0.40–0.45 for all six learners and three feature sets, which is roughly half of the achievable signal. The best model is gradient boosting on the downsampled sweep, at 0.45 with an MAE of 0.42 points. Much of that signal reflects roast and roaster style. R² drops to 0.18–0.35 when whole producers are held out, and on coffees with known roast the roast and grind labels alone (0.55) beat the instrument (0.34). The e-tongue is a promising cheap screen for coarse quality, with 75% accuracy at the 7.5 cutoff, but not yet a replacement for the panel.
