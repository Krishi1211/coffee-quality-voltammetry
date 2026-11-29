# Proposal discussion prep: Predicting Coffee Quality from Electrochemical Fingerprints

Ten minutes goes fast. Lead with the 30-second pitch, then answer questions in 2–3 sentences each. Where an answer depends on what your group actually did, the script says so. Answer those honestly.

---

## 0. 30-second pitch (open with this)

"We want to know whether a cheap electrochemical measurement can stand in for expert coffee tasters. The data is the open Coffee Taste 2025 dataset on Zenodo. It has cyclic voltammetry curves from four electrodes (gold, copper, nickel, glassy carbon) and SCA Q-grader scores for the same brews. We predict the graders' quality score from the curves. Our twist is that we don't judge models against a perfect R² of 1. We first measure how much the graders agree with each other, which gives the real ceiling any model could reach. Then we see how close regularized models get."

---

## 1. Problem and motivation

**Q: Why does this problem matter?**
Expert panels are expensive, slow, and inconsistent: graders get tired and drift. If an instrument can capture a large share of what the panel sees, roasters and buyers could screen coffee cheaply and save the panel for final decisions.

**Q: What's new compared with existing e-tongue work?**
Two things. (1) Earlier papers treat the panel score as noise-free truth and compare against R² = 1. We estimate the panel's own reliability, so we know what "good" actually means. (2) Most e-tongue papers classify coarse labels like origin on small sample sets (e.g., 42 coffees). We predict a continuous expert quality score on about 100 commercial coffees with strict out-of-sample validation.

**Q: What exactly are your research questions?**

- Q1: Can voltammetry predict panel-mean quality on unseen coffees?
- Q2: What ceiling does grader disagreement impose, and how close do models get?
- Q3: Can we predict a single grader's score, and what is its upper bound?
- Q4: With far more features than samples, do simple interpretable features do as well as PCA or regularization?

---

## 2. Data

**Q: Describe the dataset.**
It's on Zenodo (DOI 10.5281/zenodo.20840464, v1.1, Golovinsky et al.). Each coffee is brewed by SCA protocol. Cyclic voltammetry is run from −2 V to +2 V at 50 mV/s on four unmodified electrodes. Each curve has 5,698 current values, and there are 6 cycles, the first being a blank. Q-graders score 7 attributes (aroma, bouquet, aftertaste, acidity, sweetness, bitterness, body) on a 6–9 scale.

**Q: What is your target variable?**
Two targets. The individual score y_ij is the mean of grader j's 7 attribute scores on coffee i. The panel mean y_i averages y_ij over the graders who tasted that coffee. The panel mean is the headline target.

**Q: The Zenodo page says 196 samples. Why does your proposal say 104?**
⚠️ *Answer based on what you actually found.* If you loaded the data: "104 is the set where we could match sensory scores to all four electrodes." If you haven't checked yet: "The proposal used 104 from our initial matching. We're re-checking the merge against the 196 voltammetry records and will update the count." Don't defend a number you haven't verified.

**Q: Why average the 7 attributes instead of predicting each one?**
It gives one stable quality score and matches how cupping totals work. Per-attribute models (e.g., acidity alone) are a natural extension if time allows.

**Q: p = 22,792 and n ≈ 104. Isn't that hopeless?**
Not with the right tools. Unregularized regression is impossible here, so we (a) compress the curves into 140 physically meaningful summary features, (b) use PCA fitted inside each fold, and (c) use ridge, lasso, and elastic net, which are built for p ≫ n.

---

## 3. Literature (the 2 required papers)

**Q: Summarize Paper 1 and its assumptions.**
Cortez et al. (2009), *Decision Support Systems*. They predicted taster preference for 6,497 Vinho Verde wines from 11 lab measurements. SVM beat neural nets and regression, with a mean absolute deviation of about 0.45. *Explicit assumptions:* the chemistry–taste relationship is stable, and an RBF kernel captures nonlinearity. *Implicit assumptions:* the median taster score is noise-free, and the CV folds are independent even though wines from the same producer may share effects.

**Q: Summarize Paper 2 and its assumptions.**
Domínguez et al. (2014), *Sensors*. They ran a six-sensor voltammetric e-tongue on 42 Mexican Arabica coffees with no pretreatment. SVM classified growing conditions at 96.4% and origin at 97.5%, beating LDA at about 88%. *Implicit assumptions:* results on 42 samples generalize, origin labels are a proxy for quality, and random 3-fold CV is independent.

**Q: How does your design respond to them?**
We measure rater reliability instead of assuming a perfect target. We predict continuous quality instead of class labels. We fit all preprocessing inside each fold, and we add grouped CV to address shared-batch leakage.

---

## 4. Methods (the ≥2 required methods)

**Q: Which methods, and why are they appropriate?**

- **Ridge regression** handles thousands of highly correlated current values by shrinking coefficients. λ is chosen by generalized cross-validation. (Hastie et al., *ESL*)
- **LASSO / elastic net** test whether a small set of potentials is enough. Elastic net handles groups of correlated features better than lasso.
- **SVR with an RBF kernel** captures nonlinear effects and performed best in both papers we reviewed.
- **Random forest / gradient boosting** capture threshold effects in compound concentrations.
- **PCA inside each fold** handles unsupervised dimension reduction without leakage.

**Q: Explain your validation.**
Leave-one-product-out CV, with 104 folds: each coffee is predicted by a model that never saw it. All tuning, standardization, and PCA happen inside the training fold. We also run leave-one-group-out CV over the 12 roast and grind combinations, so similar coffees can't leak between train and test.

**Q: Why not just a random 80/20 split?**
With about 100 samples, a single split is very noisy. LOPO uses all the data and gives an almost unbiased error estimate. The grouped version guards against near-duplicate coffees.

**Q: What is the "reliability ceiling", concretely?**
We fit a crossed random-effects model, y_ij = μ + β_i (coffee) + α_j (grader) + ε_ij, using REML (lme4). Panel reliability is ICC = σ²_P / (σ²_P + (σ²_G + σ²_ε)/k̃), where k̃ is the harmonic mean number of graders. This is the share of variance in a panel mean that reflects the coffee rather than noise, so it is the most R² any model can honestly achieve.

**Q: Why ICC and not Spearman–Brown?**
Panel sizes vary from 1 to 4 graders. Spearman–Brown assumes two equal, parallel halves, and a 3-grader panel splits into 1 + 2. ICC from a mixed model handles unbalanced panels directly. We keep split-half Spearman–Brown only as a check on coffees with an even number of graders.

**Q: Why REML variance components instead of R² from product dummies?**
Fitting 104 dummies to 336 ratings inflates R², and in an unbalanced design the grader and product effects aren't orthogonal, so sums of squares depend on order. REML variance components avoid both problems.

**Q: What are the 140 summary features?**
For each of 4 electrodes × 5 cycles, we compute 7 descriptors: peak anodic current, peak cathodic current, peak-to-peak span, total charge ∫|I|dt, anodic charge, cathodic charge, and RMS current. 7 × 5 × 4 = 140.

**Q: How will you evaluate the models?**
Out-of-fold R², RMSE, MAE, and Pearson r, with 95% bootstrap intervals from 2,000 product-level resamples. We also check calibration (slope and intercept of observed vs. predicted) and learning curves from n = 15 to 90 to separate bias from variance.

---

## 5. Anticipated results

**Q: What do you expect, and why?**

- A real but moderate signal: R² around 0.3–0.4 with intervals above zero. Domínguez shows voltammetry carries strong chemical information about coffee, but quality is subtler than origin.
- High grader agreement, since Q-graders are trained and calibrated, so most variance should come from the coffee rather than the grader.
- Similar performance across algorithms, as in Cortez, which would suggest the limit is the information in the signal rather than the model choice.
- Learning curves where the train–test gap shrinks with more data, suggesting more samples would help.

**Q: Your table has exact numbers with confidence intervals. Did you already run this?**
⚠️ *Answer truthfully. This is the question most likely to come up.*

- If your group ran it: "Yes, those are pilot estimates from an initial run. We'll redo them with the full pipeline, including grouped CV and the mixed-model ceiling."
- If not: "Those are working targets from our planning, not final results. We'll replace them with real estimates." Then pivot to how you'll compute them.

**Q: What if R² comes out near zero?**
That's still a result. With the reliability ceiling, we can say whether the failure comes from the instrument (high ceiling, low R²) or from noisy graders (low ceiling). We'd also try per-attribute targets like acidity and bitterness, which relate more directly to electroactive compounds.

---

## 6. Likely tough or curveball questions

**Q: Isn't 4 graders too few to estimate a grader variance component?**
Yes, σ²_G will be imprecise with only 4 levels. Its main role is to remove grader offsets, and the ICC depends mostly on σ²_P and σ²_ε, which have many observations. We could also treat graders as fixed effects as a check.

**Q: Could the electrodes just be detecting roast level, not "quality"?**
Possibly, and that's worth testing. We'll check how much R² comes from roast and grind alone, and whether voltammetry adds predictive power beyond them.

**Q: Why regression instead of the dataset's good/bad classification?**
Thresholding a 6–9 score at 7.5 throws away information. Regression uses the full scale, and we can still report classification accuracy at 7.5 for comparison with the dataset authors.

**Q: Which part is from this course?**
Regularized regression (ridge, lasso, elastic net), kernel methods (SVR), tree ensembles, PCA, cross-validation, and the bias–variance analysis via learning curves.

**Q: Who does what in the group?**
⚠️ *Agree on this with your group before the meeting.* One possible split: data cleaning and the merge, the reliability and mixed-model analysis, the predictive models, and the write-up and slides.

**Q: What's your timeline?**
Data cleaning and EDA this week, then the reliability analysis and baseline models. Full models and grouped CV come before the Nov 24 slides, and the final report is due Dec 11.

---

## 7. Quick-reference numbers

| Item | Value |
|---|---|
| Electrodes | Au, Cu, glassy carbon, Ni |
| Scan | −2 to +2 V vs Ag/AgCl, 50 mV/s, 6 cycles (1st = blank) |
| Points per curve | 5,698 → 22,792 per sample (4 electrodes) |
| Attributes | 7, quality scale 6–9 |
| Summary features | 140 (7 × 5 × 4) |
| PCA | 15 comps/electrode = 60 |
| Validation | LOPO + leave-one-roast/grind-group-out |
| Ceiling | ICC from REML crossed random effects |
| Papers | Cortez 2009 (wine, SVM); Domínguez 2014 (coffee e-tongue, SVM) |
