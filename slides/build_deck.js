// Builds slides/coffee_voltammetry.pptx from results/*.json
const pptxgen = require("pptxgenjs");
const fs = require("fs");
const path = require("path");
const ROOT = path.resolve(__dirname, "..");
// Optional: re-applies the colour theme to the saved file. The deck builds without it.
let applyTheme = async () => {};
try { ({ applyTheme } = require(process.env.APPLY_THEME || "./apply_theme.js")); } catch (e) { /* not available */ }

const S = JSON.parse(fs.readFileSync(ROOT + "/results/sensory.json"));
const M = JSON.parse(fs.readFileSync(ROOT + "/results/models.json"));
const E = JSON.parse(fs.readFileSync(ROOT + "/results/extra.json"));
const lopoBest = Object.entries(JSON.parse(fs.readFileSync(ROOT + "/results/models.json")).lopo).filter(([k]) => k !== "mean_baseline").map(([, v]) => v).sort((a, b) => b.r2 - a.r2)[0];
const PRED = (() => {
  const L = fs.readFileSync(ROOT + "/results/predictions.csv", "utf8").trim().split("\n");
  const h = L[0].split(","), iy = h.indexOf("y"), ip = h.indexOf("downsampled+gbr");
  return L.slice(1).map((r) => r.split(",")).map((c) => [+c[iy], +c[ip]]);
})();

const THEME = {
  name: "Roast",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "2B1A12", lt1: "FFFFFF", dk2: "4A2E21", lt2: "F2ECE6",
    accent1: "8C5A3C", accent2: "C8873A", accent3: "2F6F6A", accent4: "B5A397",
    accent5: "D9B38C", accent6: "6B4A3A", hlink: "2F6F6A", folHlink: "6B4A3A",
  },
};
const HEX = THEME.colors;

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5
pres.title = "Predicting Coffee Quality from Electrochemical Fingerprints";
pres.author = "Katkar, Hamine, Chandarana, Shah";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;

// ---------------------------------------------------------------- report sections and presenters
// Slide order follows the course's required report outline (sections 1-9).
const SECTIONS = [
  { start: 1, n: "1", title: "Cover page" },
  { start: 3, n: "2", title: "Abstract" },
  { start: 4, n: "3", title: "Introduction and motivation" },
  { start: 5, n: "4", title: "Problem, data and literature" },
  { start: 7, n: "5", title: "Proposed method" },
  { start: 9, n: "6", title: "Data analysis" },
  { start: 18, n: "7", title: "Conclusion and discussion" },
  { start: 20, n: "8", title: "References" },
  { start: 21, n: "9", title: "Appendix" },
];
const PRESENTERS = [
  { start: 1, who: "Ashay Katkar" },
  { start: 7, who: "Aryan Madhur Hamine" },
  { start: 12, who: "Urmil Jatin Chandarana" },
  { start: 17, who: "Krishi Prashant Shah" },
];
const at = (arr, i) => arr.filter((q) => q.start <= i).pop();
let slideIdx = 0;
const _addSlide = pres.addSlide.bind(pres);
pres.addSlide = (opts) => {
  slideIdx += 1;
  const q = at(SECTIONS, slideIdx), label = q.n + ". " + q.title;
  if (q.start === slideIdx) pres.addSection({ title: label });
  const sl = _addSlide(Object.assign({}, opts, { sectionTitle: label }));
  if (slideIdx > 1) sl.addText(label + "  ·  " + at(PRESENTERS, slideIdx).who, { x: 0.6, y: 6.98, w: 9, h: 0.32, fontSize: 10, color: C.accent4, margin: 0, isTextBox: true });
  return sl;
};

// ---------------------------------------------------------------- layouts
pres.defineSlideMaster({
  title: "DARK",
  background: { color: C.text2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 2.2, w: 11.7, h: 1.6, fontSize: 44, bold: true, color: C.background1, valign: "bottom" }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 4.0, w: 11.7, h: 2.2, fontSize: 18, color: C.accent5, valign: "top" }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "DARKLIST",
  background: { color: C.text2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 0.6, w: 11.7, h: 1.1, fontSize: 40, bold: true, color: C.background1, valign: "middle" }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 1.9, w: 11.7, h: 4.3, fontSize: 22, color: C.background2, valign: "top", paraSpaceAfter: 18 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: C.background1 },
  margin: [0.5, 0.6, 0.6, 0.6],
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.9, fontSize: 32, bold: true, color: C.text2, valign: "middle" }, text: "" } },
  ],
  slideNumber: { x: 12.4, y: 7.0, w: 0.6, h: 0.3, fontSize: 10, color: C.accent4 },
});

const notesOf = (s, t) => { const q = at(SECTIONS, slideIdx); s.addNotes("[Section " + q.n + ", " + at(PRESENTERS, slideIdx).who + "] " + t); };
const r3 = (x) => x.toFixed(2);
const pct = (x) => Math.round(100 * x) + "%";

const card = (slide, x, y, w, h, name, fill = C.background2) =>
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.12, fill: { color: fill }, line: { type: "none" }, objectName: name });

const stat = (slide, x, y, w, big, label, color = C.accent1) => {
  slide.addText(big, { x, y, w, h: 0.95, fontSize: 48, bold: true, color, fontFace: THEME.headFontFace, margin: 0, isTextBox: true });
  slide.addText(label, { x, y: y + 0.95, w, h: 0.7, fontSize: 14, color: C.text1, margin: 0, valign: "top", isTextBox: true });
};

const chartBase = {
  catAxisLabelColor: "4A2E21", valAxisLabelColor: "4A2E21",
  catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt",
  catAxisLabelFontSize: 12, valAxisLabelFontSize: 11, dataLabelFontSize: 11, dataLabelColor: "2B1A12",
  valGridLine: { color: "E6DDD5", size: 0.75 }, catGridLine: { style: "none" },
};

// ---------------------------------------------------------------- 1. title
let s = pres.addSlide({ masterName: "DARK", sectionTitle: "Intro" });
s.addText("Predicting Coffee Quality from Electrochemical Fingerprints", { placeholder: "title" });
s.addText([
  { text: "Can a cheap electronic tongue reproduce what expert coffee tasters score?", options: { breakLine: true } },
  { text: " ", options: { breakLine: true, fontSize: 10 } },
  { text: "Ashay Katkar · Aryan Madhur Hamine · Urmil Jatin Chandarana · Krishi Prashant Shah", options: { fontSize: 14, color: C.background2, breakLine: true } },
  { text: "STA 221 · Fall 2026 · UC Davis", options: { fontSize: 14, color: C.accent4 } },
], { placeholder: "body" });
notesOf(s, "Hi everyone. Our project asks whether a cheap electrochemical measurement can stand in for expert coffee tasters. We'll show how reliable the tasters are, how well the instrument does against that ceiling, and the checks that tell us what the instrument actually picks up.");

// ---------------------------------------------------------------- 1b. team and contributions
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "x" });
s.addText("Group members and contributions", { placeholder: "title" });
[["Ashay Katkar", "akatkar@ucdavis.edu", ["Literature review", "Data acquisition and cleaning", "Introduction and data sections"]],
 ["Aryan Madhur Hamine", "ahamine@ucdavis.edu", ["Mixed-model reliability analysis", "Feature engineering", "Methods section"]],
 ["Urmil Jatin Chandarana", "uchandar@ucdavis.edu", ["Model training and cross-validation", "Bootstrap intervals", "Results section"]],
 ["Krishi Prashant Shah", "krishah@ucdavis.edu", ["Project lead and integration", "Robustness checks and figures", "Report, slides and code repository"]]].forEach(([nm, em, items], i) => {
  const x = 0.6 + i * 3.08;
  card(s, x, 1.5, 2.88, 4.9, "member" + i, i === 3 ? C.accent3 : C.background2);
  const fg = i === 3 ? C.background1 : C.text2, body = i === 3 ? C.background1 : C.text1;
  s.addText(nm, { x: x + 0.3, y: 1.75, w: 2.35, h: 0.95, fontSize: 20, bold: true, color: fg, fontFace: THEME.headFontFace, valign: "top", margin: 0, isTextBox: true });
  s.addText(em, { x: x + 0.3, y: 2.7, w: 2.4, h: 0.35, fontSize: 12, color: i === 3 ? C.background2 : C.accent6, margin: 0, isTextBox: true });
  s.addText(items.map((t, j) => ({ text: t, options: { bullet: true, breakLine: j < items.length - 1 } })),
    { x: x + 0.3, y: 3.3, w: 2.4, h: 2.9, fontSize: 15, color: body, paraSpaceAfter: 10, valign: "top", margin: 0, isTextBox: true });
});
notesOf(s, "Our four group members and what each of us worked on.");

// ---------------------------------------------------------------- 1c. abstract
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "x" });
s.addText("Abstract", { placeholder: "title" });
s.addText("Coffee quality is defined by trained tasting panels, which are slow and costly. We ask whether a four-electrode cyclic-voltammetry \u201celectronic tongue\u201d can predict the quality scores certified Q-graders give, using the public Coffee Taste 2025 dataset (196 coffees, 525 cupping sheets, 167 with voltammetry). We first fit a crossed random-effects model to measure how reliable the panel itself is, which caps the achievable R\u00b2. We then compare six regularized and tree-based learners on three representations of the voltammograms under leave-one-product-out and leave-one-producer-out cross-validation, with all preprocessing nested in the folds. The panel is highly reliable (ICC " + r3(S.icc_k) + "). Voltammetry predicts unseen coffees with R\u00b2 up to " + r3(lopoBest.r2) + ", about half of that ceiling, but much of the signal reflects roast and roaster style.",
  { x: 0.6, y: 1.4, w: 8.0, h: 5.4, fontSize: 16, color: C.text1, valign: "top", isTextBox: true, paraSpaceAfter: 6 });
card(s, 9.0, 1.45, 3.7, 5.3, "abs");
stat(s, 9.3, 1.6, 3.2, r3(S.icc_k), "panel reliability (the ceiling)", C.accent3);
stat(s, 9.3, 3.3, 3.2, r3(lopoBest.r2), "best out-of-sample R\u00b2");
stat(s, 9.3, 5.0, 3.2, M.roast_check.roast_only.r2.toFixed(2), "R\u00b2 from roast and grind alone", C.accent2);
notesOf(s, "In one paragraph: the tasters are reliable, the sensor gets about half of the way to them, and a lot of what it sees is roast style.");

// ---------------------------------------------------------------- 2. problem
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Intro" });
s.addText("Panels define coffee quality, and panels are costly", { placeholder: "title" });
s.addText([
  { text: "Certified SCA Q-graders score aroma, acidity, body and four other attributes on a 6–9 scale.", options: { bullet: true, breakLine: true } },
  { text: "Panels are slow, costly and tire over a session.", options: { bullet: true, breakLine: true } },
  { text: "Electronic tongues record a chemical fingerprint in minutes. Can they predict the score?", options: { bullet: true } },
], { x: 0.6, y: 1.45, w: 5.6, h: 2.6, fontSize: 18, color: C.text1, paraSpaceAfter: 10, valign: "top", isTextBox: true });
const qs = [
  ["Q1", "Recoverability", "Can voltammetry predict panel quality on unseen coffees?"],
  ["Q2", "Ceiling", "How reliable is the panel itself, and how close do models get?"],
  ["Q3", "Individuals", "Can we predict a single grader's score?"],
  ["Q4", "Features", "Do simple summaries match PCA and regularized models with p ≫ n?"],
];
qs.forEach(([q, h, t], i) => {
  const x = 6.6 + (i % 2) * 3.1, y = 1.45 + Math.floor(i / 2) * 2.55;
  card(s, x, y, 2.9, 2.35, "q" + (i + 1));
  s.addText(q, { x: x + 0.25, y: y + 0.2, w: 2.4, h: 0.55, fontSize: 24, bold: true, color: C.accent2, fontFace: THEME.headFontFace, margin: 0, isTextBox: true });
  s.addText(h, { x: x + 0.25, y: y + 0.75, w: 2.4, h: 0.4, fontSize: 16, bold: true, color: C.text2, margin: 0, isTextBox: true });
  s.addText(t, { x: x + 0.25, y: y + 1.15, w: 2.45, h: 1.05, fontSize: 14, color: C.text1, margin: 0, valign: "top", isTextBox: true });
});
s.addText("Our twist: judge every model against the panel's own reliability, not against R² = 1.", { x: 0.6, y: 4.5, w: 5.6, h: 1.3, fontSize: 18, italic: true, color: C.accent3, valign: "top", isTextBox: true });
notesOf(s, "Coffee quality is whatever certified Q-graders say it is. That is expensive. E-tongues are cheap. Prior work usually compares models against a perfect R-squared of 1, but tasters disagree, so we first measure how much they agree. That is our ceiling. These are our four questions.");

// ---------------------------------------------------------------- 3. data
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Data and methods" });
s.addText("Coffee Taste 2025: grader scores paired with voltammetry", { placeholder: "title" });
stat(s, 0.6, 1.4, 2.8, String(S.n_coffees), "coffees scored by 4 Q-graders");
stat(s, 3.5, 1.4, 2.8, String(S.n_ratings), "individual cupping sheets");
stat(s, 6.4, 1.4, 2.8, String(M.info.n_coffees), "coffees with sensory + all 4 electrodes");
stat(s, 9.3, 1.4, 3.4, "22,792", "current values per coffee (4 × 5,698)");
s.addImage({ path: ROOT + "/figures/voltammograms.png", x: 0.6, y: 3.35, w: 12.1, h: 2.86, altText: "Example voltammograms for Au, Cu, glassy carbon and Ni electrodes over five sweep cycles" });
s.addText("Cyclic voltammetry, −2 to +2 V at 50 mV/s, 5 cycles, electrodes Au · Cu · glassy carbon · Ni. Target: mean of the 7 attribute scores (panel mean 7.17, SD 0.74). Golovinsky et al., Zenodo 2026.", { x: 0.6, y: 6.3, w: 11.6, h: 0.55, fontSize: 12, color: C.accent6, isTextBox: true });
notesOf(s, "The data are on Zenodo. 196 coffees, 525 cupping sheets from 4 graders; each grader scores 7 attributes on 6 to 9 and we average them. Each coffee was also measured on 4 electrodes, 5 voltage sweeps each, giving almost 23 thousand current values. 167 coffees have both. That is p much larger than n.");

// ---------------------------------------------------------------- 4. related work
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Data and methods" });
s.addText("What earlier work assumed, and what we change", { placeholder: "title" });
const papers = [
  ["Cortez et al. 2009", "Decision Support Systems",
    "6,497 wines, 11 lab measurements. SVM best (MAD ≈ 0.45).",
    "Assumes the taster score is noise-free and CV folds are independent."],
  ["Domínguez et al. 2014", "Sensors",
    "Voltammetric e-tongue on 42 Mexican coffees. SVM classifies origin with 97.5% accuracy.",
    "Assumes 42 samples generalize and origin labels stand in for quality."],
];
papers.forEach(([t, j, what, ass], i) => {
  const x = 0.6 + i * 4.15;
  card(s, x, 1.45, 3.95, 4.9, "paper" + (i + 1));
  s.addText(t, { x: x + 0.3, y: 1.65, w: 3.4, h: 0.5, fontSize: 20, bold: true, color: C.text2, fontFace: THEME.headFontFace, margin: 0, isTextBox: true });
  s.addText(j, { x: x + 0.3, y: 2.15, w: 3.4, h: 0.35, fontSize: 13, italic: true, color: C.accent6, margin: 0, isTextBox: true });
  s.addText(what, { x: x + 0.3, y: 2.65, w: 3.4, h: 1.5, fontSize: 15, color: C.text1, margin: 0, valign: "top", isTextBox: true });
  s.addText([{ text: "Assumption: ", options: { bold: true, color: C.accent1 } }, { text: ass }], { x: x + 0.3, y: 4.25, w: 3.4, h: 1.8, fontSize: 15, color: C.text1, margin: 0, valign: "top", isTextBox: true });
});
card(s, 9.0, 1.45, 3.7, 4.9, "ours", C.accent3);
s.addText("Our design", { x: 9.3, y: 1.65, w: 3.1, h: 0.5, fontSize: 20, bold: true, color: C.background1, fontFace: THEME.headFontFace, margin: 0, isTextBox: true });
s.addText([
  { text: "Measure panel noise instead of assuming it away", options: { bullet: true, breakLine: true } },
  { text: "Predict continuous quality, not origin", options: { bullet: true, breakLine: true } },
  { text: "All preprocessing inside each CV fold", options: { bullet: true, breakLine: true } },
  { text: "Hold out whole producers too", options: { bullet: true } },
], { x: 9.3, y: 2.3, w: 3.15, h: 3.8, fontSize: 15, color: C.background1, paraSpaceAfter: 10, valign: "top", margin: 0, isTextBox: true });
notesOf(s, "Two papers frame our work. Cortez predicted wine preference from chemistry with SVMs but treated the median taster score as truth. Dominguez used a voltammetric e-tongue on coffee and classified origin almost perfectly, but on 42 coffees and for origin, not quality. We measure panel noise, predict quality, nest everything in CV, and also hold out whole producers.");

// ---------------------------------------------------------------- 5. methods
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Data and methods" });
s.addText("Pipeline: ceiling first, then leakage-free prediction", { placeholder: "title" });
const steps = [
  ["1", "Panel ceiling", "Crossed random effects, REML\ny = μ + coffee + grader + ε\nICC(k̃) = reliability of panel mean"],
  ["2", "Features", "Summary descriptors (140)\nDownsampled sweep (456)\nPer-electrode PCA (60)"],
  ["3", "Learners", "Ridge · LASSO · Elastic net\nRBF-SVR · Random forest\nGradient boosting"],
  ["4", "Validation", "Leave-one-product-out (167 folds)\nLeave-one-producer-out (25)\nBootstrap 95% CIs"],
];
steps.forEach(([n, h, t], i) => {
  const x = 0.6 + i * 3.1;
  card(s, x, 1.6, 2.85, 3.0, "step" + n);
  s.addShape(pres.shapes.OVAL, { x: x + 0.25, y: 1.85, w: 0.65, h: 0.65, fill: { color: C.accent2 }, line: { type: "none" }, objectName: "num" + n });
  s.addText(n, { x: x + 0.25, y: 1.85, w: 0.65, h: 0.65, fontSize: 22, bold: true, color: C.background1, align: "center", valign: "middle", margin: 0, isTextBox: true });
  s.addText(h, { x: x + 1.05, y: 1.85, w: 1.7, h: 0.65, fontSize: 18, bold: true, color: C.text2, valign: "middle", margin: 0, isTextBox: true });
  s.addText(t, { x: x + 0.25, y: 2.8, w: 2.45, h: 2.5, fontSize: 14, color: C.text1, valign: "top", margin: 0, isTextBox: true });
});
s.addText("Scaling, tuning and PCA are fitted on training folds only. Extra checks: roast/grind-only model, individual scores, per-attribute models, learning curves.", { x: 0.6, y: 5.0, w: 12.1, h: 0.8, fontSize: 16, italic: true, color: C.accent3, isTextBox: true });
notesOf(s, "Four steps. First the ceiling: a crossed random-effects model splits rating variance into coffee, grader, and noise; the ICC is how reliable a panel mean is. Then three feature representations, six learners, and leave-one-product-out CV with everything nested. Because coffees from the same roaster share style, we also hold out entire producers.");

// ---------------------------------------------------------------- 5b. assumptions and innovation
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "x" });
s.addText("Assumptions and methodological innovation", { placeholder: "title" });
[["(ii) Maintained assumptions", C.background2, C.text2, C.text1, [
   "Coffee and grader effects are additive, normal and independent (crossed random effects)",
   "Grader leniency is constant across coffees; residuals are exchangeable",
   "Replicate voltammograms of a coffee measure the same chemistry, so we average them",
   "Coffees are exchangeable within producer; producer-out CV tests this"]],
 ["(iii) What is new", C.accent3, C.background1, C.background1, [
   "Benchmark every model against the panel's own reliability (ICC), not against R\u00b2 = 1",
   "Two independent reliability estimates: REML ICC and split-half Spearman\u2013Brown",
   "All scaling, tuning and PCA nested inside each CV fold, so no leakage",
   "Leave-one-producer-out CV and a roast-only check to see what the sensor really detects"]]].forEach(([h, fill, hc, tc, items], i) => {
  const x = 0.6 + i * 6.15;
  card(s, x, 1.45, 5.95, 5.25, "assm" + i, fill);
  s.addText(h, { x: x + 0.35, y: 1.7, w: 5.3, h: 0.6, fontSize: 22, bold: true, color: hc, fontFace: THEME.headFontFace, margin: 0, isTextBox: true });
  s.addText(items.map((t, j) => ({ text: t, options: { bullet: true, breakLine: j < items.length - 1 } })),
    { x: x + 0.35, y: 2.45, w: 5.3, h: 4.0, fontSize: 16, color: tc, paraSpaceAfter: 12, valign: "top", margin: 0, isTextBox: true });
});
notesOf(s, "The assumptions we maintain: additive coffee and grader effects, constant grader leniency, and replicate measurements of the same chemistry. Our main methodological contribution is to measure the panel's own reliability and judge every model against that ceiling, with strictly nested cross-validation and producer-level hold-outs.");

// ---------------------------------------------------------------- 3b. panel scores
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Data and methods" });
s.addText("What the panel scores look like", { placeholder: "title" });
s.addImage({ path: ROOT + "/figures/sensory_overview.png", x: 0.6, y: 1.35, w: 12.1, h: 4.57, altText: "Distribution of panel-mean quality and boxplots of scores by grader" });
s.addText("Panel means spread from 6.0 to 8.6 (SD 0.74), wide enough to predict. G4 scores a little higher, but grader leniency is only 3% of the variance.", { x: 0.6, y: 6.1, w: 12.1, h: 0.7, fontSize: 17, italic: true, color: C.accent3, isTextBox: true });
notesOf(s, "Before modelling, here is the target. On the left, the panel-mean quality of each coffee: a good spread across the scale, so there is something to predict. On the right, each grader's scores: G4 is a bit more generous and less spread out, but overall grader leniency turns out to be only about 3 percent of the variance.");

// ---------------------------------------------------------------- 7c. curves differ
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
s.addText("Where good and average coffees differ", { placeholder: "title" });
s.addImage({ path: ROOT + "/figures/mean_curves_by_quality.png", x: 0.6, y: 1.3, w: 12.1, h: 4.64, altText: "Mean cycle-3 voltammograms for coffees above and below 7.5, with their difference and a 95% band" });
s.addText("Top: mean sweep (cycle 3) for coffees above vs at or below 7.5. Bottom: the difference with a 95% band. The gap sits in specific potential windows, so the curves carry quality information.", { x: 0.6, y: 6.05, w: 12.1, h: 0.8, fontSize: 16, italic: true, color: C.accent3, isTextBox: true });
notesOf(s, "To see what the instrument detects, we averaged the third sweep for high-quality coffees and for the rest. The top row overlays the two means for each electrode; the bottom row shows the difference with a 95 percent band. Where the band leaves zero, the currents really differ. Those windows are where oxidizable compounds such as chlorogenic acids and caffeine react.");

// ---------------------------------------------------------------- 7e. roast
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
s.addText("Roast style drives the panel score", { placeholder: "title" });
{
  const RQ = E.roast_quality, cap = (w) => w[0].toUpperCase() + w.slice(1);
  s.addChart(pres.charts.BAR, [{ name: "Mean quality", labels: RQ.roast.map((r, i) => cap(r) + " (n=" + RQ.size[i] + ")"), values: RQ.mean.map((v) => +v.toFixed(2)) }],
    Object.assign({}, chartBase, {
      x: 0.6, y: 1.35, w: 7.6, h: 5.4, barDir: "bar", chartColors: [HEX.accent1], showLegend: false,
      valAxisMinVal: 5.5, valAxisMaxVal: 8.5, valAxisLabelFormatCode: "0.0", showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.00", catAxisLabelFontSize: 13,
      showTitle: true, title: "Mean panel quality by roast label in the product name", titleFontFace: "+mn-lt", titleFontSize: 14, titleColor: "4A2E21",
    }));
  const lo = RQ.mean[0], hi = RQ.mean[RQ.mean.length - 1];
  card(s, 8.6, 1.45, 4.1, 2.4, "gap");
  stat(s, 8.9, 1.6, 3.6, (hi - lo).toFixed(1) + " pts", "gap between filter and dark roasts, on a 6–9 scale");
  s.addText("Roasting reshapes the electroactive compounds (chlorogenic acids break down, melanoidins form), so the instrument sees roast clearly. The main results test how much the sensor adds beyond roast.", { x: 8.6, y: 4.1, w: 4.1, h: 2.6, fontSize: 15, color: C.text1, valign: "top", isTextBox: true });
  notesOf(s, `Graders clearly prefer lighter, filter-style roasts: filter coffees average ${hi.toFixed(2)} and dark roasts ${lo.toFixed(2)}. These groups are small, so treat them as descriptive. Roasting also changes the chemistry the electrodes detect, which is why our main results include a roast-only check.`);
}

// ---------------------------------------------------------------- 6. ceiling
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
s.addText("The tasters agree: the ceiling is high", { placeholder: "title" });
stat(s, 0.6, 1.5, 3.4, pct(S.shares.coffee), "of rating variance is the coffee");
stat(s, 0.6, 3.25, 3.4, pct(S.shares.grader), "is the grader (leniency)", C.accent2);
stat(s, 0.6, 5.0, 3.4, r3(S.icc_k), "ICC of the panel mean: the most R² any model can reach", C.accent3);
const attrs = ["aroma", "bouquet", "aftertaste", "acidity", "sweetness", "bitterness", "body"];
s.addChart(pres.charts.BAR, [
  { name: "Coffee share", labels: attrs.map((a) => a[0].toUpperCase() + a.slice(1)), values: attrs.map((a) => +S.per_attribute[a].coffee_share.toFixed(2)) },
  { name: "Grader share", labels: attrs.map((a) => a[0].toUpperCase() + a.slice(1)), values: attrs.map((a) => +S.per_attribute[a].grader_share.toFixed(2)) },
], Object.assign({}, chartBase, {
  x: 4.4, y: 1.4, w: 8.3, h: 5.3, barDir: "col", barGrouping: "stacked",
  chartColors: [HEX.accent1, HEX.accent5], showLegend: true, legendPos: "b", legendFontFace: "+mn-lt", legendFontSize: 12,
  showTitle: true, title: "Share of rating variance by attribute", titleFontFace: "+mn-lt", titleFontSize: 14, titleColor: "4A2E21",
  valAxisMinVal: 0, valAxisMaxVal: 1, valAxisLabelFormatCode: "0%",
}));
notesOf(s, `Result one. 78 percent of the variance in individual scores is the coffee, only 3 percent is which grader you got, the rest is noise. With about 2.5 graders per coffee, the panel mean has reliability 0.90 (split-half check: ${r3(S.split_half_sb.mean)}). So a perfect instrument could explain about 90 percent. Every attribute is reliable; aroma is the noisiest.`);

// ---------------------------------------------------------------- 7. models
const lopo = Object.entries(M.lopo).filter(([k]) => k !== "mean_baseline").sort((a, b) => b[1].r2 - a[1].r2);
const nice = (k) => {
  const [f, l] = k.split("+");
  return ({ summary: "Summary", downsampled: "Downsampled", pca: "PCA" })[f] + " + " +
    ({ ridge: "ridge", lasso: "LASSO", enet: "e-net", svr: "SVR", rf: "RF", gbr: "boosting" })[l];
};
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
s.addText("Voltammetry recovers about half of the reliable signal", { placeholder: "title" });
s.addChart(pres.charts.BAR, [{ name: "LOPO R²", labels: lopo.map(([k]) => nice(k)), values: lopo.map(([, v]) => +v.r2.toFixed(3)) }],
  Object.assign({}, chartBase, {
    x: 0.6, y: 1.35, w: 8.0, h: 5.5, barDir: "bar", chartColors: [HEX.accent1], showLegend: false,
    valAxisMinVal: 0, valAxisMaxVal: 1, valAxisLabelFormatCode: "0.0", catAxisOrientation: "maxMin", catAxisLabelFontSize: 11,
    showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.00",
    showTitle: true, title: "Out-of-sample R², leave-one-product-out (ceiling = " + r3(S.icc_k) + ")", titleFontFace: "+mn-lt", titleFontSize: 14, titleColor: "4A2E21",
  }));
const best = lopo[0];
card(s, 9.0, 1.45, 3.7, 2.6, "best");
stat(s, 9.3, 1.6, 3.2, r3(best[1].r2), "best R² (" + nice(best[0]) + "), 95% CI " + r3(best[1].r2_ci[0]) + "–" + r3(best[1].r2_ci[1]));
s.addText([
  { text: "All 15 models land between 0.36 and 0.45", options: { bullet: true, breakLine: true } },
  { text: "Baseline (mean) R² = " + M.lopo.mean_baseline.r2.toFixed(2), options: { bullet: true, breakLine: true } },
  { text: "MAE " + best[1].mae.toFixed(2) + " points on the 6–9 scale; calibration slope " + best[1].calib_slope.toFixed(2), options: { bullet: true } },
], { x: 9.0, y: 4.3, w: 3.7, h: 2.5, fontSize: 15, color: C.text1, paraSpaceAfter: 8, valign: "top", isTextBox: true });
notesOf(s, `Result two. Every model beats the baseline, with R-squared between 0.36 and 0.45. Best is gradient boosting on the downsampled sweep at ${r3(best[1].r2)}, about half of the 0.90 ceiling, with an average error under half a point. Learners differ less than their confidence intervals, so the limit is the information in the signal, not the algorithm. The full curve beats hand-made peak features.`);

// ---------------------------------------------------------------- 7b. predictions
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
s.addText("Predictions track the panel", { placeholder: "title" });
{
  const xs = PRED.map((d) => +d[0].toFixed(3)), ys = PRED.map((d) => +d[1].toFixed(3));
  const mx = xs.reduce((a, b) => a + b) / xs.length, my = ys.reduce((a, b) => a + b) / ys.length;
  let sxy = 0, sxx = 0, syy = 0;
  xs.forEach((x, i) => { sxy += (x - mx) * (ys[i] - my); sxx += (x - mx) ** 2; syy += (ys[i] - my) ** 2; });
  const rr = sxy / Math.sqrt(sxx * syy);
  s.addChart(pres.charts.SCATTER, [{ name: "Observed", values: xs }, { name: "Predicted", values: ys }],
    Object.assign({}, chartBase, {
      x: 0.6, y: 1.35, w: 6.4, h: 5.5, chartColors: [HEX.accent1], lineSize: 0, lineDataSymbol: "circle", lineDataSymbolSize: 7,
      lineDataSymbolLineColor: "FFFFFF", lineDataSymbolLineSize: 0.5, showLegend: false,
      valAxisMinVal: 5.5, valAxisMaxVal: 9, catAxisMinVal: 5.5, catAxisMaxVal: 9, valAxisLabelFormatCode: "0.0", catAxisLabelFormatCode: "0.0",
      showValAxisTitle: true, valAxisTitle: "Predicted quality", showCatAxisTitle: true, catAxisTitle: "Panel quality",
      valAxisTitleFontSize: 12, catAxisTitleFontSize: 12, valAxisTitleColor: "4A2E21", catAxisTitleColor: "4A2E21",
      showTitle: true, title: "Out-of-fold predictions, downsampled + boosting (r = " + rr.toFixed(2) + ")", titleFontFace: "+mn-lt", titleFontSize: 14, titleColor: "4A2E21",
    }));
  const cf = E.confusion, n = cf.tp + cf.fn + cf.fp + cf.tn;
  const acc = (cf.tp + cf.tn) / n, f1 = 2 * cf.tp / (2 * cf.tp + cf.fp + cf.fn);
  s.addText("As a screen: is the coffee above 7.5?", { x: 7.4, y: 1.4, w: 5.3, h: 0.5, fontSize: 18, bold: true, color: C.text2, margin: 0, isTextBox: true });
  s.addText("Predicted high", { x: 8.75, y: 1.95, w: 1.9, h: 0.35, fontSize: 12, color: C.accent6, align: "center", margin: 0, isTextBox: true });
  s.addText("Predicted not", { x: 10.75, y: 1.95, w: 1.9, h: 0.35, fontSize: 12, color: C.accent6, align: "center", margin: 0, isTextBox: true });
  s.addText("Panel high", { x: 7.4, y: 2.35, w: 1.3, h: 1.3, fontSize: 12, color: C.accent6, valign: "middle", margin: 0, isTextBox: true });
  s.addText("Panel not", { x: 7.4, y: 3.75, w: 1.3, h: 1.3, fontSize: 12, color: C.accent6, valign: "middle", margin: 0, isTextBox: true });
  [[cf.tp, "hits", 0, 0, C.accent3, C.background1], [cf.fn, "missed", 1, 0, C.background2, C.text2],
   [cf.fp, "false alarms", 0, 1, C.background2, C.text2], [cf.tn, "correct rejects", 1, 1, C.accent3, C.background1]].forEach(([v, lab, cx, cy, fill, col], i) => {
    const x = 8.75 + cx * 2.0, y = 2.35 + cy * 1.4;
    card(s, x, y, 1.9, 1.3, "cm" + i, fill);
    s.addText(String(v), { x, y: y + 0.1, w: 1.9, h: 0.7, fontSize: 32, bold: true, color: col, fontFace: THEME.headFontFace, align: "center", margin: 0, isTextBox: true });
    s.addText(lab, { x, y: y + 0.8, w: 1.9, h: 0.4, fontSize: 12, color: col, align: "center", margin: 0, isTextBox: true });
  });
  stat(s, 7.4, 5.25, 2.6, pct(acc), "accuracy (" + n + " coffees)", C.accent1);
  stat(s, 10.1, 5.25, 2.6, f1.toFixed(2), "F1 for spotting high-quality coffee", C.accent2);
  notesOf(s, `Here are the out-of-fold predictions of the best model against the panel. Points follow the diagonal with correlation ${rr.toFixed(2)}, though extremes are pulled toward the middle, which is typical of regularized models. If we use the model as a screen for coffees above 7.5, it gets ${pct(acc)} right, with ${cf.tp} hits and ${cf.fp} false alarms.`);
}

// ---------------------------------------------------------------- 7d. electrodes
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
s.addText("Every electrode helps, together they help most", { placeholder: "title" });
{
  const PE = E.per_electrode, el = [["au", "Gold"], ["cu", "Copper"], ["gc", "Glassy carbon"], ["ni", "Nickel"]];
  const allR = M.lopo["summary+ridge"].r2;
  s.addChart(pres.charts.BAR, [{ name: "R²", labels: el.map(([, n]) => n).concat(["All four"]), values: el.map(([k]) => +PE[k].only_r2.toFixed(2)).concat([+allR.toFixed(2)]) }],
    Object.assign({}, chartBase, {
      x: 0.6, y: 1.35, w: 7.6, h: 5.4, barDir: "col", chartColors: [HEX.accent5, HEX.accent5, HEX.accent5, HEX.accent5, HEX.accent1], showLegend: false,
      valAxisMinVal: 0, valAxisMaxVal: 0.5, valAxisLabelFormatCode: "0.0", showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.00", catAxisLabelFontSize: 13,
      showTitle: true, title: "LOPO R², summary features + ridge", titleFontFace: "+mn-lt", titleFontSize: 14, titleColor: "4A2E21",
    }));
  card(s, 8.6, 1.45, 4.1, 5.2, "elec");
  s.addText([
    { text: "Copper and gold carry the most signal on their own.", options: { bullet: true, breakLine: true } },
    { text: "Nickel is weakest; some of its sweeps have flat or dropout segments.", options: { bullet: true, breakLine: true } },
    { text: "Combining all four lifts R² to " + r3(allR) + ": the electrodes see different chemistry.", options: { bullet: true } },
  ], { x: 8.9, y: 1.7, w: 3.6, h: 4.8, fontSize: 16, color: C.text1, paraSpaceAfter: 14, valign: "top", margin: 0, isTextBox: true });
  notesOf(s, `Which electrode matters? Fitting the same model on one electrode at a time, copper gives ${r3(PE.cu.only_r2)}, gold ${r3(PE.au.only_r2)}, glassy carbon ${r3(PE.gc.only_r2)}, and nickel only ${r3(PE.ni.only_r2)}. All four together reach ${r3(allR)}, more than any single one, so the electrodes respond to different compounds. That is the point of a multi-electrode tongue.`);
}

// ---------------------------------------------------------------- 8. checks
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
s.addText("Two checks: producers and roast explain a lot", { placeholder: "title" });
const pk = Object.keys(M.producer_cv);
s.addChart(pres.charts.BAR, [
  { name: "Leave-one-product-out", labels: pk.map(nice), values: pk.map((k) => +M.lopo[k].r2.toFixed(2)) },
  { name: "Leave-one-producer-out", labels: pk.map(nice), values: pk.map((k) => +M.producer_cv[k].r2.toFixed(2)) },
], Object.assign({}, chartBase, {
  x: 0.6, y: 1.35, w: 6.1, h: 4.4, barDir: "col", chartColors: [HEX.accent1, HEX.accent5], showLegend: true, legendPos: "b",
  legendFontFace: "+mn-lt", legendFontSize: 12, valAxisMinVal: 0, valAxisMaxVal: 0.6, valAxisLabelFormatCode: "0.0",
  showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.00", catAxisLabelFontSize: 11,
  showTitle: true, title: "Holding out whole roasters lowers R²", titleFontFace: "+mn-lt", titleFontSize: 14, titleColor: "4A2E21",
}));
const rc = M.roast_check;
s.addChart(pres.charts.BAR, [{ name: "R²", labels: ["Roast/grind only", "Voltammetry only", "Both"], values: [rc.roast_only.r2, rc.voltammetry_only.r2, rc.both.r2].map((v) => +v.toFixed(2)) }],
  Object.assign({}, chartBase, {
    x: 7.0, y: 1.35, w: 5.7, h: 4.4, barDir: "col", chartColors: [HEX.accent2, HEX.accent1, HEX.accent3], showLegend: false,
    valAxisMinVal: 0, valAxisMaxVal: 0.6, valAxisLabelFormatCode: "0.0", showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.00",
    showTitle: true, title: "Coffees with known roast (n = " + rc.n + ")", titleFontFace: "+mn-lt", titleFontSize: 14, titleColor: "4A2E21",
  }));
s.addText("Part of the signal is roaster style, and on coffees with known roast the instrument adds nothing beyond roast and grind.", { x: 0.6, y: 6.0, w: 12.1, h: 0.8, fontSize: 17, italic: true, color: C.accent3, isTextBox: true });
notesOf(s, `Two honest checks. Left: if we hold out a whole roaster, R-squared drops to between ${M.producer_cv["summary+svr"].r2.toFixed(2)} and ${M.producer_cv["downsampled+ridge"].r2.toFixed(2)}, so models partly learn house style. Right: for the ${rc.n} coffees with recorded roast and grind, those labels alone give ${rc.roast_only.r2.toFixed(2)}, voltammetry ${rc.voltammetry_only.r2.toFixed(2)}, and both together ${rc.both.r2.toFixed(2)}. Roasting changes electroactive chemistry a lot, so the instrument sees roast style well.`);

// ---------------------------------------------------------------- 9. details
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
s.addText("Bitterness is easiest, aroma hardest; more data helps little", { placeholder: "title" });
const pa = attrs.map((a) => [a, M.per_attribute[a].r2]).sort((a, b) => b[1] - a[1]);
s.addChart(pres.charts.BAR, [{ name: "R²", labels: pa.map(([a]) => a[0].toUpperCase() + a.slice(1)), values: pa.map(([, v]) => +v.toFixed(2)) }],
  Object.assign({}, chartBase, {
    x: 0.6, y: 1.35, w: 5.9, h: 4.6, barDir: "bar", chartColors: [HEX.accent1], showLegend: false, catAxisOrientation: "maxMin",
    valAxisMinVal: 0, valAxisMaxVal: 0.6, valAxisLabelFormatCode: "0.0", showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.00",
    showTitle: true, title: "Per-attribute R² (summary + ridge)", titleFontFace: "+mn-lt", titleFontSize: 14, titleColor: "4A2E21",
  }));
const lc = M.learning_curve;
s.addChart(pres.charts.LINE, [
  { name: "Test MAE", labels: lc.map((d) => String(d.n)), values: lc.map((d) => +d.test_mae.toFixed(3)) },
  { name: "Train MAE", labels: lc.map((d) => String(d.n)), values: lc.map((d) => +d.train_mae.toFixed(3)) },
], Object.assign({}, chartBase, {
  x: 6.9, y: 1.35, w: 5.8, h: 4.6, chartColors: [HEX.accent1, HEX.accent5], lineSize: 2.5, lineDataSymbolSize: 7,
  showLegend: true, legendPos: "b", legendFontFace: "+mn-lt", legendFontSize: 12, valAxisMinVal: 0.2, valAxisMaxVal: 0.65,
  valAxisLabelFormatCode: "0.00", showTitle: true, title: "Learning curve (training coffees)", titleFontFace: "+mn-lt", titleFontSize: 14, titleColor: "4A2E21",
}));
s.addText("Individual grader scores: R² = " + M.individual.r2.toFixed(2) + " (bound " + S.shares.coffee.toFixed(2) + "). Test error flattens after ~80 coffees: the limit is the features, not the sample size.", { x: 0.6, y: 6.1, w: 12.1, h: 0.8, fontSize: 15, italic: true, color: C.accent3, isTextBox: true });
notesOf(s, `Bitterness and sweetness are most predictable, aroma least, which makes sense: bitter compounds like caffeine are electroactive in the liquid, but aroma comes from volatiles. A single grader's score is predicted with R-squared ${M.individual.r2.toFixed(2)}. The learning curve flattens around 80 coffees, so more of the same data won't help much; better features or measurements would.`);

// ---------------------------------------------------------------- 9b. limitations
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "x" });
s.addText("Discussion: limitations and next steps", { placeholder: "title" });
[["Limitations", C.background2, C.text2, C.text1, [
   "167 coffees from 25 producers; producer-out R² drops to " + M.producer_cv["summary+svr"].r2.toFixed(2) + "–" + M.producer_cv["downsampled+ridge"].r2.toFixed(2),
   "Roast and grind known for only " + rc.n + " coffees, parsed from product names",
   "Some nickel sweeps have flat or dropout segments",
   "2–4 graders per coffee, not every grader on every coffee"]],
 ["Next steps", C.accent3, C.background1, C.background1, [
   "Model quality within each roast level",
   "Learn features directly from curves (1-D CNN, functional PCA)",
   "Add an electronic nose for aroma, the hardest attribute",
   "Test on new producers and a second lab"]]].forEach(([h, fill, hc, tc, items], i) => {
  const x = 0.6 + i * 6.15;
  card(s, x, 1.45, 5.95, 5.2, "lim" + i, fill);
  s.addText(h, { x: x + 0.35, y: 1.7, w: 5.3, h: 0.6, fontSize: 24, bold: true, color: hc, fontFace: THEME.headFontFace, margin: 0, isTextBox: true });
  s.addText(items.map((t, j) => ({ text: t, options: { bullet: true, breakLine: j < items.length - 1 } })),
    { x: x + 0.35, y: 2.5, w: 5.3, h: 3.9, fontSize: 17, color: tc, paraSpaceAfter: 14, valign: "top", margin: 0, isTextBox: true });
});
notesOf(s, "To be upfront about limits: the sample is modest and grouped by producer, roast information is partial, some nickel sweeps are noisy, and panels are incomplete. Next we would model within roast level so the instrument cannot lean on roast style, learn features straight from the curves, add a gas sensor for aroma, and validate on new producers.");

// ---------------------------------------------------------------- 10. takeaways
s = pres.addSlide({ masterName: "DARKLIST", sectionTitle: "Close" });
s.addText("Conclusion", { placeholder: "title" });
s.addText([
  { text: "Q-grader panels are reliable (ICC " + r3(S.icc_k) + "), so the gap to the ceiling is the instrument's, not the tasters'.", options: { bullet: true, breakLine: true } },
  { text: "Voltammetry predicts unseen coffees with R² ≈ 0.40–0.45, about half the achievable signal, across all six learners.", options: { bullet: true, breakLine: true } },
  { text: "Much of that signal is roast and roaster style. Next: model within roast level, learn features from curves, add an e-nose for aroma.", options: { bullet: true } },
], { placeholder: "body" });
s.addText("Questions?  ·  Code and data: see repository", { x: 0.8, y: 6.5, w: 11.7, h: 0.5, fontSize: 16, color: C.accent4, isTextBox: true });
notesOf(s, "To wrap up: the panel is reliable, so we know what good looks like. The e-tongue gets about half of the way there, consistently across methods. But a lot of what it sees is roast and roaster style, so it is a promising cheap screen for coarse quality, not yet a replacement for the panel. Thanks, happy to take questions.");

// ---------------------------------------------------------------- 8. references
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "x" });
s.addText("References", { placeholder: "title" });
s.addText([
  "Golovinsky et al. (2026). Electrochemical profiles of coffee drink samples (Coffee Taste 2025 dataset), v1.1. Zenodo. doi:10.5281/zenodo.20840464",
  "Cortez, P., Cerdeira, A., Almeida, F., Matos, T., Reis, J. (2009). Modeling wine preferences by data mining from physicochemical properties. Decision Support Systems 47(4). doi:10.1016/j.dss.2009.05.016",
  "Dom\u00ednguez, R. B., Moreno-Bar\u00f3n, L., Mu\u00f1oz, R., Guti\u00e9rrez, J. M. (2014). Voltammetric electronic tongue and support vector machines for identification of selected features in Mexican coffee. Sensors 14(9). doi:10.3390/s140917770",
  "Scampicchio, M., et al. (2008). Amperometric electronic tongue for food analysis. Microchimica Acta 163. doi:10.1007/s00604-008-0915-8",
  "Shrout, P. E., Fleiss, J. L. (1979). Intraclass correlations: Uses in assessing rater reliability. Psychological Bulletin 86(2). doi:10.1037/0033-2909.86.2.420",
  "Spearman, C. (1910); Brown, W. (1910). British Journal of Psychology 3(3). doi:10.1111/j.2044-8295.1910.tb00206.x, tb00207.x",
  "Hastie, T., Tibshirani, R., Friedman, J. (2009). The Elements of Statistical Learning, 2nd ed. Springer. doi:10.1007/978-0-387-84858-7",
  "Lawless, H. T., Heymann, H. (2010). Sensory Evaluation of Food, 2nd ed. Springer. doi:10.1007/978-1-4419-6488-5",
].map((r, j, a) => ({ text: r, options: { breakLine: j < a.length - 1 } })),
  { x: 0.6, y: 1.35, w: 12.1, h: 5.5, fontSize: 13, color: C.text1, paraSpaceAfter: 9, valign: "top", isTextBox: true });
notesOf(s, "Our main references: the dataset, the two papers we build on, the reliability literature, and standard texts for the learning methods.");

// ---------------------------------------------------------------- 6b. panel size
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "x" });
s.addText("Appendix A: More graders, more reliable scores", { placeholder: "title" });
{
  const ks = [1, 2, 3, 4, 5, 6, 8], i1 = S.icc_1;
  s.addChart(pres.charts.LINE, [{ name: "Reliability of panel mean", labels: ks.map(String), values: ks.map((k) => +(k * i1 / (1 + (k - 1) * i1)).toFixed(3)) }],
    Object.assign({}, chartBase, {
      x: 0.6, y: 1.35, w: 6.6, h: 5.4, chartColors: [HEX.accent1], lineSize: 3, lineDataSymbolSize: 9, showLegend: false,
      valAxisMinVal: 0.7, valAxisMaxVal: 1, valAxisLabelFormatCode: "0.00", showValue: true, dataLabelPosition: "t", dataLabelFormatCode: "0.00",
      showCatAxisTitle: true, catAxisTitle: "Graders per coffee", catAxisTitleFontSize: 12, catAxisTitleColor: "4A2E21",
      showTitle: true, title: "Spearman–Brown: ICC(k) = k·ICC(1) / (1 + (k−1)·ICC(1))", titleFontFace: "+mn-lt", titleFontSize: 14, titleColor: "4A2E21",
    }));
  const pc = S.panel_size_counts, pk2 = Object.keys(pc);
  s.addChart(pres.charts.DOUGHNUT, [{ name: "Coffees", labels: pk2.map((k) => k + (k === "1" ? " grader" : " graders")), values: pk2.map((k) => pc[k]) }],
    Object.assign({}, chartBase, {
      x: 7.5, y: 1.35, w: 5.2, h: 3.4, holeSize: 55, chartColors: [HEX.accent4, HEX.accent5, HEX.accent2, HEX.accent1],
      showLegend: true, legendPos: "r", legendFontFace: "+mn-lt", legendFontSize: 12, showValue: true, showPercent: false, dataLabelColor: "FFFFFF",
      showTitle: true, title: "Coffees by panel size", titleFontFace: "+mn-lt", titleFontSize: 14, titleColor: "4A2E21",
    }));
  card(s, 7.5, 4.95, 5.2, 1.8, "sbcard");
  s.addText([
    { text: "One grader: " + r3(i1) + ".  Our panels (k̃ = " + S.harmonic_mean_panel_size.toFixed(1) + "): " + r3(S.icc_k) + ".", options: { breakLine: true } },
    { text: "Split-half check on " + S.split_half_sb.n_coffees + " coffees: " + r3(S.split_half_sb.mean) + "." },
  ], { x: 7.75, y: 5.1, w: 4.8, h: 1.5, fontSize: 15, color: C.text1, valign: "middle", margin: 0, isTextBox: true, paraSpaceAfter: 6 });
  notesOf(s, `A single grader's score has reliability ${r3(i1)}. Averaging graders raises it along the Spearman-Brown curve. Most of our coffees have two or three graders, harmonic mean ${S.harmonic_mean_panel_size.toFixed(1)}, which gives ${r3(S.icc_k)}. An independent split-half check on the ${S.split_half_sb.n_coffees} coffees with even panels gives ${r3(S.split_half_sb.mean)}, so the ceiling is solid. Adding a fifth or sixth grader would gain little.`);
}

// ---------------------------------------------------------------- 7a. uncertainty
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "x" });
s.addText("Appendix B: Confidence intervals overlap", { placeholder: "title" });
s.addImage({ path: ROOT + "/figures/model_comparison.png", x: 0.6, y: 1.3, w: 8.2, h: 5.3, altText: "Out-of-sample R-squared with bootstrap 95% intervals for every model, against the panel ceiling" });
card(s, 9.1, 1.45, 3.6, 5.1, "uncert");
s.addText([
  { text: "Bootstrap 95% CIs (B = 2000) for all 15 models.", options: { bullet: true, breakLine: true } },
  { text: "Every interval overlaps the best model's.", options: { bullet: true, breakLine: true } },
  { text: "Dashed line: the panel ceiling (" + r3(S.icc_k) + "). The gap to it is far larger than the gap between models.", options: { bullet: true } },
], { x: 9.35, y: 1.7, w: 3.15, h: 4.7, fontSize: 16, color: C.text1, paraSpaceAfter: 14, valign: "top", margin: 0, isTextBox: true });
notesOf(s, "This figure adds uncertainty to the previous chart. Each bar has a bootstrap 95 percent interval from resampling coffees. They all overlap, so we cannot claim one learner is truly better. The distance to the dashed ceiling is much bigger than any difference between models: better measurements would help more than a fancier algorithm.");

// ---------------------------------------------------------------- 7a2. feature sets
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "x" });
s.addText("Appendix C: The full curve beats hand-made features", { placeholder: "title" });
{
  const fs3 = [["summary", "Summary (140)"], ["downsampled", "Downsampled (456)"], ["pca", "PCA (60)"]];
  const ls = [["ridge", "Ridge"], ["svr", "SVR"], ["rf", "Random forest"], ["gbr", "Boosting"]];
  s.addChart(pres.charts.BAR, fs3.map(([f, fn]) => ({ name: fn, labels: ls.map(([, n]) => n), values: ls.map(([l]) => M.lopo[f + "+" + l] ? +M.lopo[f + "+" + l].r2.toFixed(2) : null) })),
    Object.assign({}, chartBase, {
      x: 0.6, y: 1.35, w: 8.2, h: 5.4, barDir: "col", chartColors: [HEX.accent5, HEX.accent1, HEX.accent3], showLegend: true, legendPos: "b",
      legendFontFace: "+mn-lt", legendFontSize: 12, valAxisMinVal: 0, valAxisMaxVal: 0.5, valAxisLabelFormatCode: "0.0",
      showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.00", catAxisLabelFontSize: 13,
      showTitle: true, title: "LOPO R² by feature set and learner (no PCA + boosting fit)", titleFontFace: "+mn-lt", titleFontSize: 14, titleColor: "4A2E21",
    }));
  const best = (f) => Math.max(...Object.entries(M.lopo).filter(([k]) => k.startsWith(f + "+")).map(([, v]) => v.r2));
  stat(s, 9.2, 1.5, 3.5, r3(best("downsampled")), "best with the downsampled sweep (456 points)");
  stat(s, 9.2, 3.25, 3.5, r3(best("summary")), "best with 140 peak and area summaries", C.accent2);
  stat(s, 9.2, 5.0, 3.5, r3(best("pca")), "best with per-electrode PCA", C.accent3);
  notesOf(s, `Here we compare the three representations of the curves. Keeping the downsampled sweep gives the best result, ${r3(best("downsampled"))}, ahead of our hand-made peak summaries at ${r3(best("summary"))} and PCA at ${r3(best("pca"))}. So useful information sits in the shape of the curve that simple peak descriptors miss. Regularization lets us use 456 features with only 167 coffees.`);
}


// move the title placeholder up on the takeaways slide is handled by layout; write
(async () => {
  const out = ROOT + "/slides/coffee_voltammetry.pptx";
  await pres.writeFile({ fileName: out });
  await applyTheme(out, THEME);
  console.log("wrote", out);
})();
