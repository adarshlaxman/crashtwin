// MetriCrash results deck (11 Nov 2026). Every number on a slide comes from deck_data.json, which
// make_data.py builds from outputs/results_final2 (data counts from the feature caches). No result is
// typed in this file: it only words and formats them.
//
//   npm install                              (once, in this folder: pptxgenjs, react-icons, sharp)
//   python make_data.py                      -> deck_data.json   (the project's .venv python: pandas, numpy)
//   node build_deck.js [--data <deck_data.json>] [--out <deck.pptx>]
//
// Default output: <project>/crashtwin/docs/MetriCrash_results_20261111.pptx (the 30 Oct deck is never touched).
// Close the deck in PowerPoint before rebuilding, or the write fails.
// The E7 slide shows the E7c re-simulation control as soon as stats_tests.csv has E7c rows; until then it
// shows E7 labelled "control pending". Claims worded here are checked against the data (see claim()).
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");
const React = require("react");
const ReactDOMServer = require("react-dom/server");
const sharp = require("sharp");
const fa = require("react-icons/fa");
const JSZip = require(require.resolve("jszip", { paths: [path.dirname(require.resolve("pptxgenjs"))] }));

const args = process.argv.slice(2);
const arg = (name, def) => (args.includes(name) ? args[args.indexOf(name) + 1] : def);
const DATA = path.resolve(arg("--data", path.join(__dirname, "deck_data.json")));
const D = JSON.parse(fs.readFileSync(DATA, "utf8"));
const OUT = path.resolve(arg("--out", path.join(D.meta.root, "crashtwin", "docs", "MetriCrash_results_20261111.pptx")));
if (/CrashTwin_progress/i.test(path.basename(OUT))) throw new Error("refusing to overwrite the 30 Oct CrashTwin deck");

const THEME = {
  name: "MetriCrash",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "1B1F27", lt1: "FFFFFF", dk2: "1F2A36", lt2: "F1F3F6",
    accent1: "F2B705",   // road-marking amber: the motif (icon circles, highlights)
    accent2: "2A78D6",   // real data (same blue as the paper figures)
    accent3: "EB6834",   // CARLA + real
    accent4: "1BAF7A",   // CARLA only
    accent5: "C8433A",   // problems, losses
    accent6: "5B6573",   // muted text
    hlink: "2A78D6", folHlink: "5B6573",
  },
};
const HX = THEME.colors;                     // hex, for options that only take hex
const SERIES = { real: "2A78D6", mix: "EB6834", sim: "1BAF7A", chance: "8A94A3", base: "A8B1BD", treat: "1F2A36" };
const CHART_INK = "5B6573", GRID = "E3E6EB", RULE = "D5DAE1";
const TINT = { up: "DDF3E9", down: "F8E0DD", none: "FFFFFF", band: "F1F3F6" };

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";                 // 13.333 x 7.5 in
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "MetriCrash: Measured-Outcome CARLA Crash Synthesis and Matched-Fraction Sim-to-Real Transfer for Dashcam Accident Anticipation";
pres.author = "Adarsh L";
pres.company = "CAVE Labs, PES University";
const C = pres.SchemeColor || { text1: "tx1", text2: "tx2", background1: "bg1", background2: "bg2",
  accent1: "accent1", accent2: "accent2", accent3: "accent3", accent4: "accent4", accent5: "accent5", accent6: "accent6" };

const W = 13.333, MX = 0.6, CW = W - 2 * MX;
const FOOT = `MetriCrash · results · ${D.meta.deck_date}`;

// ---------------------------------------------------------------- layouts
pres.defineSlideMaster({
  title: "MC_TITLE",
  background: { color: C.text2 },
  objects: [
    { placeholder: { options: { name: "kicker", type: "body", x: 0.8, y: 1.3, w: 11.5, h: 0.45, fontSize: 14, bold: true,
      color: C.accent1, charSpacing: 2, valign: "middle", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 1.8, w: 11.5, h: 1.2, fontSize: 60, bold: true,
      color: C.background1, valign: "middle", align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 3.1, w: 11.0, h: 1.05, fontSize: 22,
      color: C.background1, valign: "top", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "author", type: "body", x: 0.8, y: 4.35, w: 11.0, h: 0.45, fontSize: 16,
      color: C.background2, valign: "top", margin: 0 }, text: "" } },
  ],
});
for (const [name, dark] of [["MC_CONTENT", false], ["MC_DARK", true]]) {
  pres.defineSlideMaster({
    title: name,
    background: { color: dark ? C.text2 : C.background1 },
    margin: [0.5, 0.6, 0.6, 0.6],
    objects: [
      { placeholder: { options: { name: "title", type: "title", x: MX, y: 0.35, w: CW, h: 0.8, fontSize: 34, bold: true,
        color: dark ? C.background1 : C.text1, valign: "bottom", align: "left", margin: 0 }, text: "" } },
      { placeholder: { options: { name: "kicker", type: "body", x: MX, y: 1.18, w: CW, h: 0.45, fontSize: 16,
        color: dark ? C.background2 : C.accent6, valign: "top", margin: 0 }, text: "" } },
      { text: { text: FOOT, options: { x: MX, y: 7.0, w: 7, h: 0.3, fontSize: 10, margin: 0, valign: "top",
        color: dark ? C.background2 : C.accent6 } } },
    ],
    slideNumber: { x: W - MX - 0.6, y: 7.0, w: 0.6, h: 0.3, fontSize: 10, align: "right", margin: 0,
      color: dark ? C.background2 : C.accent6 },
  });
}

// ---------------------------------------------------------------- helpers
async function iconData(Comp, color = HX.dk1) {
  const svg = ReactDOMServer.renderToStaticMarkup(React.createElement(Comp, { color: "#" + color, size: "256" }));
  return "image/png;base64," + (await sharp(Buffer.from(svg)).png().toBuffer()).toString("base64");
}
const ICONS = {};
async function loadIcons() {
  const names = ["FaVideo", "FaCarCrash", "FaQuestion", "FaCar", "FaLink", "FaHdd", "FaWrench", "FaCheckCircle",
    "FaPaperPlane", "FaBook", "FaUserGraduate", "FaHourglassHalf", "FaCut", "FaRuler", "FaCrosshairs", "FaRedo",
    "FaClipboardCheck", "FaSlidersH", "FaLayerGroup", "FaRoad"];
  for (const n of names) ICONS[n] = await iconData(fa[n]);
}
function iconCircle(slide, icon, x, y, d, label) {
  slide.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: C.accent1 }, line: { color: C.accent1, width: 0 },
    objectName: `${label} icon circle` });
  const s = d * 0.52;
  slide.addImage({ data: ICONS[icon], x: x + (d - s) / 2, y: y + (d - s) / 2, w: s, h: s, altText: label, objectName: `${label} icon` });
}
function card(slide, x, y, w, h, name, fill = C.background2) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08, fill: { color: fill },
    line: { color: fill, width: 0 }, objectName: name });
}
function text(slide, t, opts) {
  slide.addText(t, Object.assign({ isTextBox: true, margin: 0, fontSize: 14, color: C.text1, valign: "top" }, opts));
}
function content(title, kicker, section, dark = false) {
  const s = pres.addSlide({ masterName: dark ? "MC_DARK" : "MC_CONTENT", sectionTitle: section });
  s.addText(title, { placeholder: "title" });
  s.addText(kicker, { placeholder: "kicker" });
  return s;
}
function swatch(slide, x, y, color, dash, name) {          // a short line, as in the chart legends
  slide.addShape(pres.shapes.LINE, { x, y, w: 0.45, h: 0, line: { color, width: 3, dashType: dash || "solid" }, objectName: name });
}
function badge(slide, label, x, y, w) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h: 0.42, rectRadius: 0.21, fill: { color: C.accent1 },
    line: { color: C.accent1, width: 0 }, objectName: `${label} badge` });
  text(slide, label, { x, y, w, h: 0.42, fontSize: 12, bold: true, charSpacing: 1, align: "center", valign: "middle",
    objectName: `${label} badge text` });
}
// a big number, a bold label and a muted line: the callout used on most result slides
function callout(slide, x, y, w, big, label, detail, name, bigSize = 28) {
  text(slide, big, { x, y, w, h: 0.55, fontSize: bigSize, bold: true, fontFace: THEME.headFontFace, objectName: `${name} number` });
  text(slide, label, { x, y: y + 0.58, w, h: 0.32, fontSize: 15, bold: true, objectName: `${name} label` });
  text(slide, detail, { x, y: y + 0.92, w, h: 0.62, fontSize: 13, color: C.accent6, objectName: `${name} text` });
}

// number formats (values arrive rounded to the precision shown)
const MINUS = "−";
const f2 = (v) => v.toFixed(2), f3 = (v) => v.toFixed(3);
const sg = (v, nd = 3) => (v > 0 ? "+" : v < 0 ? MINUS : "") + Math.abs(v).toFixed(nd);
const n0 = (v) => Number(v).toLocaleString("en-US");
const num = (v) => String(Number(v));
const pT = (p) => (p < 0.001 ? "p\u00a0<\u00a00.001" : `p\u00a0=\u00a0${p.toFixed(3)}`);
const ms = (pair) => `${f3(pair[0])}\u00a0±\u00a0${f3(pair[1])}`;
const FR = D.meta.fractions, F0 = FR[0], FMAX = FR[FR.length - 1];

// guards: a worded claim that the data no longer support is reported when the deck is built
const WARN = [];
function claim(ok, where, what) { if (!ok) WARN.push(`slide "${where}": ${what}`); }

// one table cell for a paired comparison: delta (bold when significant) over its Holm p; tinted when significant
function dCell(r, big = 16) {
  if (!r) return { text: "not run", options: { align: "center", valign: "middle", color: C.accent6, fontSize: 12 } };
  const fill = r.sig ? (r.delta > 0 ? TINT.up : TINT.down) : TINT.none;
  return { text: [
    { text: sg(r.delta), options: { bold: r.sig, fontSize: big, breakLine: true } },
    { text: pT(r.p_holm), options: { fontSize: 11, color: C.accent6 } }],
  options: { align: "center", valign: "middle", fill: { color: fill } } };
}
const HEAD = (t, align = "center") => ({ text: t, options: { bold: true, color: C.background1, fill: { color: C.text2 }, align, valign: "middle" } });
const BAND = (t, cols) => ({ text: t, options: { colspan: cols, bold: true, fontSize: 12, color: C.accent6, fill: { color: TINT.band }, valign: "middle" } });
const TABLE = { color: C.text1, valign: "middle", border: { type: "solid", pt: 0.75, color: RULE }, margin: [0.04, 0.1, 0.04, 0.1] };

const chartText = () => ({ catAxisLabelColor: CHART_INK, valAxisLabelColor: CHART_INK, catAxisLabelFontFace: "+mn-lt",
  valAxisLabelFontFace: "+mn-lt", catAxisLabelFontSize: 12, valAxisLabelFontSize: 12, legendFontFace: "+mn-lt",
  legendFontSize: 12, legendColor: CHART_INK, titleFontFace: "+mn-lt", titleFontSize: 14, titleColor: "1B1F27",
  dataLabelFontFace: "+mn-lt", dataLabelFontSize: 10, dataLabelColor: "1B1F27",
  valGridLine: { color: GRID, size: 0.75 }, catGridLine: { style: "none" },
  catAxisLineShow: true, valAxisLineShow: false, catAxisTitleColor: CHART_INK, valAxisTitleColor: CHART_INK,
  catAxisTitleFontFace: "+mn-lt", valAxisTitleFontFace: "+mn-lt", catAxisTitleFontSize: 12, valAxisTitleFontSize: 12 });

// error bars (+/- 1 s.d. over seeds) are added to these charts after writing, keyed by chart title
const ERRBARS = {};
function transferChart(s, key, title, x, y, w, h, yMin, yMax, unit, chance) {
  const labels = FR.map((f) => `${f}\u00a0%`);
  const e2 = FR.map((f) => D.cfg[`E2_real${f}`][key]), e3 = FR.map((f) => D.cfg[`E3_sim+real${f}`][key]);
  const e1 = D.cfg.E1_sim[key][0];
  const groups = [
    { type: pres.charts.LINE, data: [
      { name: "Real only (E2)", labels, values: e2.map((v) => v[0]) },
      { name: "CARLA + real (E3)", labels, values: e3.map((v) => v[0]) }],
    options: { chartColors: [SERIES.real, SERIES.mix], lineSize: 2.5, lineDataSymbol: "circle", lineDataSymbolSize: 7 } },
    { type: pres.charts.LINE, data: [{ name: "CARLA only (E1)", labels, values: labels.map(() => e1) }],
      options: { chartColors: [SERIES.sim], lineSize: 2.25, lineDash: "dash", lineDataSymbol: "none" } },
  ];
  if (chance != null) {
    groups.push({ type: pres.charts.LINE, data: [{ name: "Chance", labels, values: labels.map(() => chance) }],
      options: { chartColors: [SERIES.chance], lineSize: 1.5, lineDash: "sysDot", lineDataSymbol: "none" } });
  }
  s.addChart(groups, Object.assign(chartText(), { x, y, w, h, valAxisMinVal: yMin, valAxisMaxVal: yMax, valAxisMajorUnit: unit,
    valAxisLabelFormatCode: "0.00", showLegend: false, showTitle: true, title, showCatAxisTitle: true,
    catAxisTitle: "Real training data used", objectName: title }));
  ERRBARS[title] = { "Real only (E2)": { sd: e2.map((v) => v[1]), color: SERIES.real },
    "CARLA + real (E3)": { sd: e3.map((v) => v[1]), color: SERIES.mix } };
}
function barChart(s, data, opts) {
  s.addChart(pres.charts.BAR, data, Object.assign(chartText(), { barDir: "col", barGrouping: "clustered", barGapWidthPct: 55,
    showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.000", valAxisMinVal: 0, valAxisMaxVal: 1,
    valAxisMajorUnit: 0.2, valAxisLabelFormatCode: "0.0", showLegend: true, legendPos: "b", showTitle: true }, opts));
}
function mix(a, b, t) {                                     // blend two hex colours, t in [0, 1]
  const pa = [0, 2, 4].map((i) => parseInt(a.slice(i, i + 2), 16)), pb = [0, 2, 4].map((i) => parseInt(b.slice(i, i + 2), 16));
  return pa.map((v, i) => Math.round(v + (pb[i] - v) * t).toString(16).padStart(2, "0")).join("").toUpperCase();
}

// ---------------------------------------------------------------- slides
async function build() {
  await loadIcons();
  const E = D.cfg, st = D.stats, sim = D.sim, ccd = D.ccd, nx = D.nexar;
  const E1 = E.E1_sim, E2a = E[`E2_real${F0}`], E2z = E[`E2_real${FMAX}`], E8s = E.E8_sim_noprox, E8r = E.E8_real100_noprox;
  const eff = (f, t) => D.effect[`${f}|${t}`];
  const e1v = D.e1_vs_e2_10;
  const T = { pub: "nexar_test_public", priv: "nexar_test_private", ccd: "ccd_test_grouped" };
  const e7cOn = D.e7c.available;
  const ccdEff = FR.map((f) => eff(f, T.ccd).delta);

  // 1 Title -----------------------------------------------------------------
  pres.addSection({ title: "Overview" });
  let s = pres.addSlide({ masterName: "MC_TITLE", sectionTitle: "Overview" });
  s.addText(`FINAL RESULTS · ${D.meta.deck_date.toUpperCase()}`, { placeholder: "kicker" });
  s.addText("MetriCrash", { placeholder: "title" });
  s.addText("Measured-Outcome CARLA Crash Synthesis and Matched-Fraction Sim-to-Real Transfer for Dashcam Accident Anticipation",
    { placeholder: "body" });
  s.addText(`Adarsh L · CAVE Labs, PES University · ${D.meta.deck_date}`, { placeholder: "author" });
  const stats = [[n0(sim.usable), "usable CARLA clips"], [n0(D.n_runs), "models trained"],
    [String(D.seeds), "seeds per setting"], [n0(D.n_tests_total), "paired significance tests"]];
  stats.forEach(([n, l], i) => {
    const x = 0.8 + i * 3.0;
    text(s, n, { x, y: 5.35, w: 2.8, h: 0.75, fontSize: 40, bold: true, color: C.accent1, fontFace: THEME.headFontFace,
      objectName: `title stat ${i + 1} value` });
    text(s, l, { x, y: 6.1, w: 2.8, h: 0.4, fontSize: 14, color: C.background2, objectName: `title stat ${i + 1} label` });
  });
  s.addNotes(`Final results of the corrected run (results_final2): ${D.n_runs} training runs in ${D.n_configs} settings, ` +
    `${D.seeds} seeds each. The project was renamed from CrashTwin to MetriCrash because Chen et al. (arXiv:2606.28757) use ` +
    `the name CrashTwin. ${e7cOn ? "The E7c re-simulation control is included." : "The E7c re-simulation control is still running; the E7 slide says so."}`);

  // 2 Headline results (dark) -----------------------------------------------
  s = content("Headline results", `Mean of ${D.seeds} seeds per setting; significance from paired tests, Holm-corrected`, "Overview", true);
  const p10 = eff(F0, T.priv);
  const heads = [
    [`${f3(E1.nexar_pub[0])} / ${f3(E1.nexar_priv[0])}`, "Nexar mAP from CARLA only (public / private)",
      `at least as high as real-only training on ${F0}\u00a0% of the real data (${f3(E2a.nexar_pub[0])} / ${f3(E2a.nexar_priv[0])})`],
    [f3(E1.ccd[0]), "CCD AP from CARLA only", `below the ${f2(ccd.chance)} chance level of the CCD test set`],
    [sg(p10.delta), `Nexar private mAP from adding CARLA to ${F0}\u00a0% real data`,
      `the only significant Nexar gain (${pT(p10.p_holm)}); on CCD, adding CARLA lowers AP at every fraction`],
    [`${f3(E1.ccd[0])}\u00a0→\u00a0${f3(E8s.ccd[0])}`, "CARLA-only CCD AP without the proximity cues (E8)",
      "near, busy scenes mark crashes in CARLA and Nexar, but normal clips in CCD"],
    [`${f3(E1.sim_t05[0])}\u00a0→\u00a0${f3(E["E4_cam+all"].sim_t05[0])}`, "Held-out-town AP with radar + LiDAR + depth + ego motion (E4)",
      "inside the simulator, so an upper bound for real sensors"],
  ];
  claim(E1.nexar_pub[0] >= E2a.nexar_pub[0] && E1.nexar_priv[0] >= E2a.nexar_priv[0], "Headline", "CARLA only >= real 10 % on Nexar");
  claim(E1.ccd[0] < ccd.chance, "Headline", "CARLA-only CCD AP below chance");
  claim(p10.sig && p10.delta > 0 && D.effect_sig.nexar.n_sig === 1, "Headline", "the only significant Nexar gain");
  claim(D.effect_sig.ccd_test_grouped.all_sig && Math.max(...ccdEff) < 0, "Headline", "CCD lower at every fraction");
  claim(E8s.ccd[0] > E1.ccd[0], "Headline", "E8 raises CARLA-only CCD AP");
  heads.forEach(([big, what, why], i) => {
    const y = 1.9 + i * 0.97;
    text(s, big, { x: MX, y, w: 3.9, h: 0.8, fontSize: 32, bold: true, color: C.accent1, fontFace: THEME.headFontFace,
      valign: "middle", objectName: `headline ${i + 1} number` });
    text(s, what, { x: MX + 4.1, y: y + 0.05, w: CW - 4.1, h: 0.4, fontSize: 18, bold: true, color: C.background1,
      objectName: `headline ${i + 1} label` });
    text(s, why, { x: MX + 4.1, y: y + 0.43, w: CW - 4.1, h: 0.4, fontSize: 14, color: C.background2,
      objectName: `headline ${i + 1} detail` });
  });
  s.addNotes(`Main message: the value of simulated crashes depends on the benchmark. CARLA alone matches ${F0}\u00a0% of the real ` +
    `data on Nexar but is below chance on CCD; the reason is a proximity cue that CCD uses the other way round. ` +
    `CCD effect of adding CARLA by real-data fraction: ${FR.map((f, i) => `${f}\u00a0%: ${sg(ccdEff[i])}`).join(", ")}.`);

  // 3 Problem ---------------------------------------------------------------
  s = content("Real crashes are scarce; can simulation help?",
    "Problem: does training on simulated crashes help a model warn before real dashcam crashes, and if not, why?", "Overview");
  const probs = [
    ["FaVideo", n0(ccd.crash), "crash clips in CCD", `public dashcam benchmarks are small, camera only and labelled by people; Nexar adds ${n0(nx.train)} training videos`],
    ["FaCarCrash", "Unlimited", "crashes a simulator can stage", "with every sensor and the exact ground truth, at no risk"],
    ["FaQuestion", "Unclear", "whether they help on real video", "past studies changed the model, inputs, labels and benchmark together, which hides the effect of the data"],
  ];
  probs.forEach(([ic, big, lbl, desc], i) => {
    const x = MX + i * 4.12, y = 1.95, w = 3.88, h = 3.95;
    card(s, x, y, w, h, `problem card ${i + 1}`);
    iconCircle(s, ic, x + 0.35, y + 0.35, 0.75, `problem ${i + 1}`);
    text(s, big, { x: x + 0.35, y: y + 1.3, w: w - 0.7, h: 0.75, fontSize: 40, bold: true, fontFace: THEME.headFontFace,
      objectName: `problem ${i + 1} number` });
    text(s, lbl, { x: x + 0.35, y: y + 2.05, w: w - 0.7, h: 0.6, fontSize: 16, bold: true, objectName: `problem ${i + 1} label` });
    text(s, desc, { x: x + 0.35, y: y + 2.65, w: w - 0.7, h: 1.15, fontSize: 13, color: C.accent6, objectName: `problem ${i + 1} text` });
  });
  text(s, "MetriCrash keeps the model, inputs and tests fixed and changes only the training data.",
    { x: MX, y: 6.15, w: CW, h: 0.5, fontSize: 18, italic: true, objectName: "problem question" });
  s.addNotes("Accident anticipation means warning before impact. Simulators can stage any number of crashes, but evidence that " +
    "simulated crashes help on real video is mixed, partly because earlier studies changed several things at once.");

  // 4 Approach ----------------------------------------------------------------
  pres.addSection({ title: "Approach and data" });
  s = content("Approach: measured labels, controlled study",
    "A CARLA generator that measures each outcome, then one fixed model trained on three kinds of data", "Approach and data");
  card(s, MX, 1.9, 5.85, 4.85, "generator card");
  iconCircle(s, "FaCar", MX + 0.3, 2.15, 0.65, "generator");
  text(s, "MetriCrash generator (CARLA)", { x: MX + 1.15, y: 2.28, w: 4.5, h: 0.4, fontSize: 18, bold: true, objectName: "generator heading" });
  const gen = [`${sim.families} scenario families: crash, near-miss and normal driving`,
    `${sim.towns} towns (${sim.heldout_town} held out), ${sim.weathers} weather and light settings, ${sim.densities} traffic densities`,
    "outcome measured from the collision sensor and the time to collision, never taken from the scenario's intent"];
  text(s, gen.map((t, k) => ({ text: t, options: { bullet: { indent: 14 }, breakLine: k < gen.length - 1 } })),
    { x: MX + 0.3, y: 3.05, w: 5.3, h: 1.65, fontSize: 14, paraSpaceAfter: 6, objectName: "generator list" });
  text(s, `${sim.relabel_pct}\u00a0%`, { x: MX + 0.3, y: 4.85, w: 1.9, h: 0.8, fontSize: 44, bold: true, fontFace: THEME.headFontFace,
    valign: "middle", objectName: "relabel stat" });
  text(s, `of the ${n0(sim.usable)} usable clips ended differently from their scenario's intent`,
    { x: MX + 2.25, y: 4.9, w: 3.35, h: 0.75, fontSize: 15, bold: true, valign: "middle", objectName: "relabel label" });
  text(s, `mostly planned near-misses that ended in a crash (${n0(sim.near_miss_to_crash)} of ${n0(sim.intended_near_miss)}); ` +
    "labelling by intent would have mislabelled or dropped them", { x: MX + 0.3, y: 5.8, w: 5.3, h: 0.8, fontSize: 13,
    color: C.accent6, objectName: "relabel text" });
  const ax = MX + 6.25, aw = CW - 6.25;
  text(s, "Three-arm study", { x: ax, y: 1.95, w: aw, h: 0.4, fontSize: 18, bold: true, objectName: "arms heading" });
  const arms = [
    [SERIES.sim, "dash", "E1 · CARLA only", "all CARLA training clips; model chosen on CARLA validation clips only"],
    [SERIES.real, "solid", "E2 · Real only", `CCD + Nexar at ${FR.join(", ")}\u00a0% of their training videos (nested subsets)`],
    [SERIES.mix, "solid", "E3 · CARLA + real", "all CARLA clips plus the same real subsets"],
  ];
  arms.forEach(([col, dash, head, desc], i) => {
    const y = 2.55 + i * 1.0;
    swatch(s, ax, y + 0.2, col, dash, `arm ${i + 1} swatch`);
    text(s, head, { x: ax + 0.65, y, w: aw - 0.65, h: 0.38, fontSize: 16, bold: true, objectName: `arm ${i + 1} name` });
    text(s, desc, { x: ax + 0.65, y: y + 0.38, w: aw - 0.65, h: 0.5, fontSize: 13, color: C.accent6, objectName: `arm ${i + 1} text` });
  });
  card(s, ax, 5.6, aw, 1.15, "fixed card");
  text(s, [{ text: "Fixed in every arm: ", options: { bold: true } },
    { text: `frozen YOLO11s + ByteTrack, ${sim.camera_features} track features per frame, one causal GRU, the same test sets. ` +
      `${D.seeds} seeds; paired bootstrap tests, Holm-corrected.` }],
  { x: ax + 0.25, y: 5.72, w: aw - 0.5, h: 0.95, fontSize: 13, valign: "middle", objectName: "fixed text" });
  s.addNotes(`Labels: crash = any ego collision; near-miss = no collision but the same actor within the near-miss gap and time to ` +
    `collision; normal = no conflict; borderline runs are excluded. ${n0(sim.relabel)} of ${n0(sim.usable)} usable clips ` +
    `(${sim.relabel_pct}\u00a0%) kept a label that differs from the scenario's intent. Real-only and CARLA + real arms share the real ` +
    `validation set; CARLA-only training never sees real data.`);

  // 5 Data -------------------------------------------------------------------
  s = content("Data: one generator, two real benchmarks",
    "Splits by scenario slot (CARLA), source video (CCD) or official partition (Nexar), never by frame", "Approach and data");
  const sp = sim.split;
  const rows = [
    ["MetriCrash (CARLA)", "ego dashcam + every sensor, measured labels",
      `${n0(sim.written)} clips from ${n0(sim.slots)} slots; ${n0(sim.usable)} usable (${n0(sim.outcomes.crash)} crash, ` +
      `${n0(sim.outcomes.near_miss)} near-miss, ${n0(sim.outcomes.normal)} normal)`,
      `train ${n0(sp.train)} · val ${n0(sp.val)} · test ${n0(sp.test_familiar)} · ${sim.heldout_town} ${n0(sp.test_t05)}`, "E1, E3, E4, E7, E8"],
    ["CCD", `YouTube dashcam clips, ${num(ccd.clip_s)} s at ${num(ccd.fps)} fps`, `${n0(ccd.crash)} crash + ${n0(ccd.normal)} normal clips`,
      `grouped by source video, ${ccd.split_pct.join("/")}; normal triples kept together; test ${n0(ccd.test)} videos, ${ccd.pos_pct}\u00a0% crashes`,
      "E2, E3, E7, E8"],
    ["Nexar", "fleet dashcam; collisions and near-misses", `${n0(nx.train)} training videos; test ${n0(nx.public)} public + ${n0(nx.private)} private`,
      `official partitions; ${nx.val_pct}\u00a0% of training for validation`, "E2, E3, E7, E8"],
    ["Accid3nD", "roadside highway cameras, 3D labels", `${n0(D.calibration.real_n)} car-following samples (real highway)`,
      "reference only, not trained on", "E5, calibration"],
  ];
  s.addTable([["Dataset", "What it is", "Size", "Split", "Used in"].map((t) => HEAD(t, "left")),
    ...rows.map((r) => r.map((t, j) => ({ text: t, options: { bold: j === 0 } })))],
  Object.assign({}, TABLE, { x: MX, y: 1.9, w: CW, colW: [1.95, 2.45, 3.05, 3.23, 1.45], fontSize: 13,
    fill: { color: C.background1 }, rowH: [0.5, 0.95, 0.95, 0.85, 0.7], objectName: "datasets table" }));
  text(s, "Positives are crashes or near-misses. A usable CARLA clip passes every FAIL-level check and has a valid measured outcome. " +
    "Licensed data (Nexar, Accid3nD) and features made from them stay private.",
  { x: MX, y: 6.2, w: CW, h: 0.55, fontSize: 13, color: C.accent6, objectName: "data note" });
  s.addNotes(`CARLA positives: ${n0(sim.positives)} clips. CCD test split: ${ccd.test_crash} crashes (${ccd.test_ego} involve the ` +
    `dashcam car, ${ccd.test_other} are between other vehicles) and ${ccd.test_normal} normal clips. CCD normal clips come in ` +
    `triples cut from one video, so the split keeps each triple on one side.`);

  // 6 E1-E3 ------------------------------------------------------------------
  pres.addSection({ title: "Results" });
  s = content("E1-E3: CARLA data help on Nexar, hurt on CCD",
    `AP against the share of real training data; mean ± s.d. over ${D.seeds} seeds; dashed line: CARLA only, no real data`, "Results");
  const leg = [[SERIES.real, "solid", "Real only (E2)"], [SERIES.mix, "solid", "CARLA + real (E3)"],
    [SERIES.sim, "dash", "CARLA only (E1)"], [SERIES.chance, "sysDot", `Chance on CCD (${f2(ccd.chance)})`]];
  leg.forEach(([col, dash, lbl], i) => {
    const x = MX + i * 3.0;
    swatch(s, x, 1.95, col, dash, `legend ${i + 1} swatch`);
    text(s, lbl, { x: x + 0.55, y: 1.8, w: 2.4, h: 0.3, fontSize: 13, valign: "middle", objectName: `legend ${i + 1} text` });
  });
  const nexVals = [];
  for (const k of ["nexar_pub", "nexar_priv"]) {
    nexVals.push(E1[k][0]);
    for (const f of FR) for (const c of [`E2_real${f}`, `E3_sim+real${f}`]) nexVals.push(E[c][k][0] - E[c][k][1], E[c][k][0] + E[c][k][1]);
  }
  const yLo = Math.floor((Math.min(...nexVals) - 0.005) * 20) / 20, yHi = Math.ceil((Math.max(...nexVals) + 0.005) * 20) / 20;
  const cw3 = (CW - 2 * 0.3) / 3;
  transferChart(s, "nexar_pub", "Nexar public: mAP", MX, 2.2, cw3, 3.5, yLo, yHi, 0.05);
  transferChart(s, "nexar_priv", "Nexar private: mAP", MX + cw3 + 0.3, 2.2, cw3, 3.5, yLo, yHi, 0.05);
  transferChart(s, "ccd", "CCD (grouped): AP", MX + 2 * (cw3 + 0.3), 2.2, cw3, 3.5, 0, 1, 0.2, ccd.chance);
  const effWords = (t) => {           // which fractions show a significant effect of adding CARLA
    const sig = FR.filter((f) => eff(f, t).sig);
    if (!sig.length) return "Adding CARLA: no significant change.";
    if (sig.length === FR.length && FR.every((f) => eff(f, t).delta < 0)) {
      return `Adding CARLA lowers AP at every fraction (all ${D.effect_sig[t].p_max < 0.001 ? pT(0) : `p\u00a0\u2264\u00a0${f3(D.effect_sig[t].p_max)}`}).`;
    }
    return "Adding CARLA: " + sig.map((f) => `${sg(eff(f, t).delta)} at ${f}\u00a0% (${pT(eff(f, t).p_holm)})`).join(", ") +
      (sig.length < FR.length ? "; the rest not significant." : ".");
  };
  const e1Words = (t, k) => {          // CARLA only against real only at the smallest fraction
    const r = e1v[t], a = f3(E1[k][0]), b = f3(E[`E2_real${F0}`][k][0]);
    if (!r.sig) return `CARLA only (${a}) and real ${F0}\u00a0% (${b}) do not differ significantly (${pT(r.p_holm)}).`;
    return `CARLA only (${a}) ${r.delta > 0 ? "beats" : "is below"} real ${F0}\u00a0% (${b}; ${pT(r.p_holm)}).`;
  };
  const takes = [`${e1Words(T.pub, "nexar_pub")} ${effWords(T.pub)}`, `${e1Words(T.priv, "nexar_priv")} ${effWords(T.priv)}`,
    `CARLA only (${f3(E1.ccd[0])}) is below chance (${f2(ccd.chance)}). ${effWords(T.ccd)}`];
  takes.forEach((t, i) => text(s, t, { x: MX + i * (cw3 + 0.3), y: 5.82, w: cw3, h: 0.95, fontSize: 13, objectName: `E1-E3 takeaway ${i + 1}` }));
  const fmtRow = (k) => FR.map((f) => `${f}\u00a0%: E2 ${ms(E[`E2_real${f}`][k])}, E3 ${ms(E[`E3_sim+real${f}`][k])}`).join("; ");
  s.addNotes(`Mean ± s.d. over seeds. CARLA only: Nexar public ${ms(E1.nexar_pub)}, private ${ms(E1.nexar_priv)}, CCD ${ms(E1.ccd)}. ` +
    `Nexar public: ${fmtRow("nexar_pub")}. Nexar private: ${fmtRow("nexar_priv")}. CCD: ${fmtRow("ccd")}. ` +
    `p-values are paired bootstrap tests on seed-averaged video-level AP, Holm-corrected.`);

  // 7 Significance ----------------------------------------------------------------
  s = content("Which effects are significant",
    "Paired bootstrap over test videos on seed-averaged AP; Holm-corrected within each family of tests", "Results");
  const sigRows = [[HEAD("Real data used", "left"), HEAD("Nexar public"), HEAD("Nexar private"), HEAD("CCD")],
    [BAND("Adding CARLA to the real data (E3 minus E2)", 4)],
    ...FR.map((f) => [{ text: `${f}\u00a0%`, options: { bold: true, valign: "middle" } }, dCell(eff(f, T.pub)), dCell(eff(f, T.priv)), dCell(eff(f, T.ccd))]),
    [BAND(`CARLA only against real only at ${F0}\u00a0% (E1 minus E2)`, 4)],
    [{ text: "CARLA only", options: { bold: true, valign: "middle" } }, dCell(e1v[T.pub]), dCell(e1v[T.priv]), dCell(e1v[T.ccd])]];
  s.addTable(sigRows, Object.assign({}, TABLE, { x: MX, y: 1.9, w: 7.6, colW: [1.6, 2.0, 2.0, 2.0], fontSize: 14,
    rowH: [0.45, 0.36, 0.62, 0.62, 0.62, 0.62, 0.36, 0.62], objectName: "significance table" }));
  text(s, "Shaded: significant after Holm correction (green: higher AP, red: lower AP). Bold: p < 0.05.",
    { x: MX, y: 6.4, w: 7.6, h: 0.35, fontSize: 12, color: C.accent6, objectName: "significance legend" });
  const nexSig = FR.flatMap((f) => [T.pub, T.priv].map((t) => ({ f, t, r: eff(f, t) }))).filter((o) => o.r.sig);
  const cx = MX + 8.0, cwR = CW - 8.0;
  callout(s, cx, 1.95, cwR, `${D.effect_sig.nexar.n_sig} of ${D.effect_sig.nexar.n}`, "Nexar changes are significant",
    nexSig.length ? nexSig.map((o) => `${sg(o.r.delta)} on the ${o.t === T.priv ? "private" : "public"} test at ${o.f}\u00a0% real data (${pT(o.r.p_holm)})`).join("; ") +
      "; the rest is within seed noise" : "all within seed noise", "sig point 1");
  const shrink = ccdEff.every((v, i) => i === 0 || v > ccdEff[i - 1]);
  callout(s, cx, 3.55, cwR, `${D.effect_sig.ccd_test_grouped.n_sig} of ${D.effect_sig.ccd_test_grouped.n}`, "CCD losses are significant",
    `from ${sg(ccdEff[0])} at ${F0}\u00a0% to ${sg(ccdEff[ccdEff.length - 1])} at ${FMAX}\u00a0% real data${shrink ? ": the loss shrinks as real data grow" : ""}`, "sig point 2");
  callout(s, cx, 5.15, cwR, sg(e1v[T.priv].delta), `CARLA only vs real ${F0}\u00a0%, Nexar private`,
    `${pT(e1v[T.priv].p_holm)}; public ${sg(e1v[T.pub].delta)} (${pT(e1v[T.pub].p_holm)}); CCD ${sg(e1v[T.ccd].delta)} (${pT(e1v[T.ccd].p_holm)})`, "sig point 3");
  claim(D.effect_sig.ccd_test_grouped.all_sig, "Which effects are significant", "all CCD losses significant");
  s.addNotes(`${D.ci_level} % confidence intervals of the effect of adding CARLA: ` + FR.map((f) => `${f}\u00a0%: ` + [T.pub, T.priv, T.ccd].map((t) => {
    const r = eff(f, t);
    return `${t === T.ccd ? "CCD" : t === T.pub ? "public" : "private"} ${sg(r.delta)} [${sg(r.lo)}, ${sg(r.hi)}]`;
  }).join(", ")).join("; ") + ". The video-level AP of the test differs slightly from the table means of the official metrics.");

  // 8 Cues ---------------------------------------------------------------------------
  s = content("Why CARLA hurts on CCD: a reversed cue",
    `Each cue alone as a crash score (AUROC above ${num(D.auroc_chance)}: crashes show more of it), and how model scores follow it`, "Results");
  const cu = D.cues, cueRows = [["n_tracks", "Number of tracked objects"], ["top_area", "Size of the top object"],
    ["top_y2", "How low the top object sits (near)"], ["max_expansion", "Fastest box growth (motion)"]];
  const aCell = (v) => ({ text: f2(v), options: { align: "center", fill: { color: v > 0.55 ? TINT.up : v < 0.45 ? TINT.down : TINT.none } } });
  const rCell = (v) => ({ text: sg(v, 2), options: { align: "center" } });
  s.addTable([[HEAD("Cue", "left"), HEAD("CARLA"), HEAD("Nexar"), HEAD("CCD"), HEAD("ρ CARLA only"), HEAD("ρ real only")],
    ...cueRows.map(([k, lbl]) => [{ text: lbl, options: { bold: true } }, aCell(cu.auroc[k].carla), aCell(cu.auroc[k].nexar),
      aCell(cu.auroc[k].ccd), rCell(cu.rho.E1_sim[k]), rCell(cu.rho.E2_real100[k])])],
  Object.assign({}, TABLE, { x: MX, y: 1.95, w: 7.85, colW: [2.85, 0.95, 0.95, 0.95, 1.075, 1.075], fontSize: 14,
    rowH: [0.66, 0.74, 0.74, 0.74, 0.74], objectName: "cue table" }));
  text(s, `AUROC on each test set (green: marks crashes, red: marks normal clips). ρ: Spearman correlation of the cue with the ` +
    `model's score on CCD normal clips (real only: ${FMAX}\u00a0% real data). The first three are the proximity cues.`,
  { x: MX, y: 5.75, w: 7.85, h: 0.8, fontSize: 12, color: C.accent6, objectName: "cue note" });
  const rx = MX + 8.3, rw = CW - 8.3;
  callout(s, rx, 1.95, rw, `${cu.ccd_tracks_normal} vs ${cu.ccd_tracks_crash}`, "tracked objects per frame in CCD",
    "normal clips are busier than the moments before a crash", "cue point 1");
  callout(s, rx, 3.5, rw, `${sg(cu.rho_E1_sim_min, 2)} to ${sg(cu.rho_E1_sim_max, 2)}`, "CARLA-only scores rise with them",
    `on CCD normal clips; real-only scores fall (${sg(cu.rho_E2_real100_min, 2)} to ${sg(cu.rho_E2_real100_max, 2)})`, "cue point 2");
  card(s, rx, 5.15, rw, 1.6, "cue message card");
  text(s, "CARLA teaches “near and busy means danger”. That holds in CARLA and on Nexar, but in CCD the busy clips are the normal ones.",
    { x: rx + 0.2, y: 5.25, w: rw - 0.4, h: 1.4, fontSize: 15, italic: true, valign: "middle", objectName: "cue message" });
  claim(cu.prox_carla_min > 0.5 && cu.prox_nexar_min > 0.5 && cu.prox_ccd_max < 0.5, "Why CARLA hurts on CCD", "proximity cues reversed on CCD");
  claim(cu.rho_E1_sim_min > 0 && cu.rho_E2_real100_max < 0, "Why CARLA hurts on CCD", "CARLA-only rises, real-only falls");
  claim(cu.ccd_tracks_normal > cu.ccd_tracks_crash, "Why CARLA hurts on CCD", "CCD normal clips busier");
  s.addNotes(`Proximity cues as crash scores: AUROC ${f2(cu.prox_carla_min)} to ${f2(cu.prox_carla_max)} in CARLA, ` +
    `${f2(cu.prox_nexar_min)} to ${f2(cu.prox_nexar_max)} on Nexar, ${f2(cu.prox_ccd_min)} to ${f2(cu.prox_ccd_max)} on CCD. ` +
    "This is a correlation; E8 on the next slide tests it by removing the cues.");

  // 9 E8 ---------------------------------------------------------------------------------
  s = content("E8: removing the proximity cues",
    "Retrained without the track count and the size and bottom edge of every track; motion cues kept", "Results");
  const cats = ["Nexar public", "Nexar private", "CCD"], ks = ["nexar_pub", "nexar_priv", "ccd"];
  const e8w = 3.95;
  barChart(s, [{ name: "All features", labels: cats, values: ks.map((k) => E1[k][0]) },
    { name: "Without proximity cues", labels: cats, values: ks.map((k) => E8s[k][0]) }],
  { x: MX, y: 1.9, w: e8w, h: 4.85, chartColors: [SERIES.base, SERIES.treat], title: "CARLA only (E1 → E8)", objectName: "E8 CARLA chart" });
  barChart(s, [{ name: "All features", labels: cats, values: ks.map((k) => E2z[k][0]) },
    { name: "Without proximity cues", labels: cats, values: ks.map((k) => E8r[k][0]) }],
  { x: MX + e8w + 0.25, y: 1.9, w: e8w, h: 4.85, chartColors: [SERIES.base, SERIES.treat], title: `Real only, ${FMAX}\u00a0% (E2 → E8)`,
    objectName: "E8 real chart" });
  const e8 = (a, t) => D.e8[`${a}|${t}`];
  const ex = MX + 2 * e8w + 0.6, ew = CW - (2 * e8w + 0.6);
  callout(s, ex, 1.95, ew, sg(e8("E8_sim_noprox", T.ccd).delta), "CARLA only, CCD",
    `${f3(E1.ccd[0])}\u00a0→\u00a0${f3(E8s.ccd[0])} (${pT(e8("E8_sim_noprox", T.ccd).p_holm)}): ${E8s.ccd[0] > ccd.chance ? "from below to above" : "still below"} the ${f2(ccd.chance)} chance level`, "E8 point 1", 26);
  callout(s, ex, 3.4, ew, `${sg(e8("E8_sim_noprox", T.pub).delta)} / ${sg(e8("E8_sim_noprox", T.priv).delta)}`, "CARLA only, Nexar pub. / priv.",
    "the removed cues point the right way on Nexar", "E8 point 2", 26);
  callout(s, ex, 4.75, ew, `${sg(e8("E8_real100_noprox", T.pub).delta)} / ${sg(e8("E8_real100_noprox", T.priv).delta)} / ${sg(e8("E8_real100_noprox", T.ccd).delta)}`,
    "Real only: Nexar pub. / priv., CCD", "real-trained models need the cues on both", "E8 point 3", 22);
  text(s, D.e8_sig.all_sig ? `All ${D.e8_sig.n} changes significant (Holm, p ≤ ${f3(D.e8_sig.p_max)})` : `${D.e8_sig.n_sig} of ${D.e8_sig.n} changes significant (Holm)`,
    { x: ex, y: 6.4, w: ew, h: 0.35, fontSize: 13, bold: true, objectName: "E8 significance" });
  claim(e8("E8_sim_noprox", T.ccd).delta > 0 && e8("E8_sim_noprox", T.pub).delta < 0 && e8("E8_sim_noprox", T.priv).delta < 0, "E8", "CARLA-only: CCD up, Nexar down");
  claim([T.pub, T.priv, T.ccd].every((t) => e8("E8_real100_noprox", t).delta < 0), "E8", "real-only drops on both benchmarks");
  s.addNotes(`Mean ± s.d.: CARLA only without the cues: Nexar ${ms(E8s.nexar_pub)} / ${ms(E8s.nexar_priv)}, CCD ${ms(E8s.ccd)}; ` +
    `real only without the cues: Nexar ${ms(E8r.nexar_pub)} / ${ms(E8r.nexar_priv)}, CCD ${ms(E8r.ccd)}. Deltas are paired tests on ` +
    "video-level AP.");

  // 10 Crash types -----------------------------------------------------------------------
  const gap0 = D.crash_types.paired[`${F0}|gap`];        // gap > 0: other-vehicle crashes lose more AUROC than ego crashes
  s = content(!gap0.sig ? "Crash types: both drop, no significant gap"
    : `Crash types: ${gap0.delta > 0 ? "other-vehicle" : "ego"} crashes drop more`,
    `CCD test crashes: ${ccd.test_ego} involve the dashcam car (ego), ${ccd.test_other} are between other vehicles; AUROC against the same normal clips`, "Results");
  const ct = D.crash_types, ctCfg = [["E1_sim", "CARLA only"], [`E2_real${F0}`, `Real ${F0}\u00a0%`], [`E3_sim+real${F0}`, `CARLA + real ${F0}\u00a0%`],
    [`E2_real${FMAX}`, `Real ${FMAX}\u00a0%`], [`E3_sim+real${FMAX}`, `CARLA + real ${FMAX}\u00a0%`]];
  barChart(s, [{ name: "Ego crashes (dashcam car)", labels: ctCfg.map((c) => c[1]), values: ctCfg.map((c) => ct.cfg[c[0]].ego[0]) },
    { name: "Crashes between other vehicles", labels: ctCfg.map((c) => c[1]), values: ctCfg.map((c) => ct.cfg[c[0]].other[0]) }],
  { x: MX, y: 1.9, w: 7.7, h: 4.85, chartColors: [SERIES.treat, SERIES.base], title: `AUROC on the CCD test split (chance ${num(D.auroc_chance)})`,
    objectName: "crash type chart" });
  const pa = (f, q) => ct.paired[`${f}|${q}`];
  const ctx = MX + 8.1, ctw = CW - 8.1;
  const pe = pa(F0, "ego"), po = pa(F0, "other");
  const ctSig = pe.sig && po.sig ? (pe.p_holm === po.p_holm ? `both significant (each ${pT(pe.p_holm)})` : `both significant (${pT(pe.p_holm)} and ${pT(po.p_holm)})`)
    : `ego ${pe.sig ? "" : "not "}significant (${pT(pe.p_holm)}), other ${po.sig ? "" : "not "}significant (${pT(po.p_holm)})`;
  callout(s, ctx, 1.95, ctw, `${sg(pe.delta)} / ${sg(po.delta)}`, `Adding CARLA to ${F0}\u00a0% real: ego / other`, ctSig, "crash type point 1", 26);
  callout(s, ctx, 3.5, ctw, sg(pa(F0, "gap").delta), "difference between the drops",
    `${pT(pa(F0, "gap").p_holm)} after Holm over ${ct.n_paired} tests: ${pa(F0, "gap").sig ? "significant" : "not significant"}`, "crash type point 2", 26);
  text(s, !gap0.sig ? "So the crash type MetriCrash never stages (between other vehicles) is not the main reason for the CCD loss."
    : `The ${gap0.delta > 0 ? "larger drop for crashes between other vehicles, a type MetriCrash never stages," : "larger drop for ego crashes"} is significant at ${F0} % real data.`,
    { x: ctx, y: 5.15, w: ctw, h: 0.9, fontSize: 15, italic: true, objectName: "crash type message" });
  text(s, `At ${FMAX}\u00a0% real data: ego ${sg(pa(FMAX, "ego").delta)} (${pT(pa(FMAX, "ego").p_holm)}), other ${sg(pa(FMAX, "other").delta)} (${pT(pa(FMAX, "other").p_holm)}).`,
    { x: ctx, y: 6.15, w: ctw, h: 0.6, fontSize: 12, color: C.accent6, objectName: "crash type note" });
  claim(!ct.gap_sig_any, "Crash types", "no significant difference between the drops at any fraction");
  claim(pa(F0, "ego").delta < 0 && pa(F0, "other").delta < 0, "Crash types", "both types drop");
  s.addNotes(`AUROC mean ± s.d. (ego / other): ` + ctCfg.map(([c, l]) => `${l}: ${ms(ct.cfg[c].ego)} / ${ms(ct.cfg[c].other)}`).join("; ") +
    `. Every model ranks ego crashes higher. File size separates ego and other-vehicle crashes from normal clips equally ` +
    `(AUROC ${f2(D.ccd_quality.mb_auc_ego)} and ${f2(D.ccd_quality.mb_auc_other)}), so CCD's recording bias does not distort this comparison.`);

  // 11 E4 ---------------------------------------------------------------------------------
  s = content("E4: range sensors help, in simulation", "CARLA test AP (CCD protocol): camera features alone vs camera + simulated sensor features", "Results");
  const e4k = [["camera", "E1_sim"], ["+ radar", "E4_cam+radar"], ["+ LiDAR", "E4_cam+lidar"], ["+ depth", "E4_cam+depth"], ["+ all", "E4_cam+all"]];
  barChart(s, [{ name: "Familiar towns", labels: e4k.map((k) => k[0]), values: e4k.map((k) => E[k[1]].sim_fam[0]) },
    { name: `${sim.heldout_town} (held out)`, labels: e4k.map((k) => k[0]), values: e4k.map((k) => E[k[1]].sim_t05[0]) }],
  { x: MX, y: 1.9, w: 7.7, h: 4.85, chartColors: [SERIES.base, SERIES.treat], title: "CARLA test AP", objectName: "sensor fusion chart" });
  const e4x = MX + 8.1, e4w = CW - 8.1, All = E["E4_cam+all"];
  callout(s, e4x, 1.95, e4w, `${sg(D.e4_single_min)} to ${sg(D.e4_single_max)}`, `AP from one range sensor, ${sim.heldout_town}`,
    "the held-out town, where the camera alone generalises worst", "E4 point 1", 26);
  callout(s, e4x, 3.5, e4w, `${f3(E1.sim_t05[0])}\u00a0→\u00a0${f3(All.sim_t05[0])}`, "all sensors, held-out town",
    `${sg(D.e4.all.delta)} (${pT(D.e4.all.p_holm)}); familiar towns: ${f3(E1.sim_fam[0])}\u00a0→\u00a0${f3(All.sim_fam[0])}`, "E4 point 2", 26);
  callout(s, e4x, 5.05, e4w, "Upper bound", "noise-free simulated sensors", "their features are close to the label definition; nothing is claimed for real radar or LiDAR", "E4 point 3", 26);
  claim(D.e4_sig.all_sig, "E4", "all sensor gains significant");
  claim(E1.sim_t05[0] < E1.sim_fam[0], "E4", "camera alone generalises worst in the held-out town");
  s.addNotes(`All ${D.e4_sig.n} sensor gains (four inputs, two CARLA test sets) are significant (Holm, ${pT(D.e4_sig.p_max)}). ` +
    `Mean ± s.d. in ${sim.heldout_town}: ` + e4k.map(([l, c]) => `${l} ${ms(E[c].sim_t05)}`).join(", ") + ".");

  // 12 Calibration + E5 -------------------------------------------------------------------
  const cal = D.calibration;
  s = content("Calibrating CARLA traffic helps only slightly",
    `E5: ${cal.n_settings} Traffic Manager settings scored by J, the distance to real highway car-following (lower is closer)`, "Results");
  text(s, "J for each setting", { x: MX, y: 1.9, w: 5.9, h: 0.35, fontSize: 15, bold: true, objectName: "grid heading" });
  const spd = (v) => (v > 0 ? `${num(v)}\u00a0% below limit` : v < 0 ? `${num(-v)}\u00a0% above limit` : "at the speed limit");
  const Jmin = Math.min(...cal.grid.map((g) => g.J)), Jmax = Math.max(...cal.grid.map((g) => g.J));
  const gridRows = [[HEAD("Speed", "left"), ...cal.distances.map((d) => HEAD(`${num(d)} m gap`))],
    ...cal.speed_diffs.map((v) => [{ text: spd(v), options: { bold: true } }, ...cal.distances.map((d) => {
      const g = cal.grid.find((q) => q.speed_diff === v && q.distance === d);
      const best = v === cal.speed_diff && d === cal.distance, t = (g.J - Jmin) / (Jmax - Jmin || 1);
      const fill = best ? HX.accent1 : mix("8DB8EC", "F4F8FD", t);          // darker = closer to real traffic
      return { text: f2(g.J), options: { align: "center", bold: best, fill: { color: fill }, color: C.text1 } };
    })])];
  s.addTable(gridRows, Object.assign({}, TABLE, { x: MX, y: 2.3, w: 5.9, colW: [2.3, 1.2, 1.2, 1.2], fontSize: 14,
    rowH: [0.45, 0.5, 0.5, 0.5, 0.5, 0.5], objectName: "calibration grid" }));
  text(s, `Darker blue: lower J. Amber: best setting. Traffic Manager default: J = ${f2(cal.J_default)}. Each setting was run ${cal.repeats} times on the highway town.`,
    { x: MX, y: 5.35, w: 5.9, h: 0.6, fontSize: 12, color: C.accent6, objectName: "grid note" });
  const kx = MX + 6.35, kw = CW - 6.35;
  text(s, "Medians, highway car-following", { x: kx, y: 1.9, w: kw, h: 0.35, fontSize: 15, bold: true, objectName: "medians heading" });
  const medRow = (lbl, r, J) => [{ text: lbl, options: { bold: true } }, ...["speed", "gap", "time_headway"].map((q) => ({ text: f2(r[q]), options: { align: "center" } })),
    { text: J == null ? "" : f2(J), options: { align: "center" } }];
  s.addTable([[HEAD("Traffic", "left"), HEAD("Speed (m/s)"), HEAD("Gap (m)"), HEAD("Headway (s)"), HEAD("J")],
    medRow("Real (Accid3nD)", cal.real, null), medRow("CARLA, TM default", cal.probe_default, cal.probe_default.J),
    medRow("CARLA, best setting", cal.probe_best, cal.probe_best.J)],
  Object.assign({}, TABLE, { x: kx, y: 2.3, w: kw, colW: [1.95, 1.0, 0.85, 1.0, 0.98], fontSize: 13,
    rowH: [0.55, 0.45, 0.45, 0.45], objectName: "medians table" }));
  callout(s, kx, 4.35, kw, `${f2(cal.J_default)}\u00a0→\u00a0${f2(cal.J)}`, "J: TM default → best setting",
    `best of ${cal.n_settings}: speed ${spd(cal.speed_diff)}, ${num(cal.distance)} m following distance`, "calibration point 1", 26);
  text(s, `Median headway stays ${f2(cal.headway_min)} to ${f2(cal.headway_max)} s in every setting, against ${f2(cal.real.time_headway)} s in real traffic: ` +
    "the Traffic Manager's driving model, not its settings, limits realism.",
  { x: kx, y: 5.85, w: kw, h: 0.9, fontSize: 14, objectName: "calibration message" });
  claim((cal.J_default - cal.J) / cal.J_default < 0.1, "Calibration", "only a slight gain");
  claim(cal.real.speed > cal.probe_default.speed && cal.real.time_headway < cal.headway_min, "Calibration", "CARLA slower, headways longer in every setting");
  s.addNotes(`J sums the Wasserstein-1 distances of speed, gap and headway, each divided by the real interquartile range; ` +
    `${n0(cal.real_n)} real car-following samples from Accid3nD. J ranges from ${f2(Jmin)} to ${f2(Jmax)} over the grid. ` +
    "Calibration was done on the highway town; E7 uses the best setting in every town.");

  // 13 E7 / E7c ------------------------------------------------------------------------------
  const e7 = D.e7, ctr = D.clip_traffic;
  const kinds = [["sim", "CARLA only"], ["sim+real10", `CARLA + real ${F0}\u00a0%`]];
  if (e7cOn) {
    const c7 = D.e7c;
    s = content("E7: calibration vs re-simulation noise",
      `${c7.slots != null ? `${n0(c7.slots)} slots` : "Slots"} normal in all three runs, same seeds and conditions: TM default, calibrated, TM default again`, "Results");
    const pairs = [["cal_def", "Calibrated vs default"], ["rer_def", "Re-run vs default (noise)"], ["cal_rer", "Calibrated vs re-run"]];
    const rows7 = [[HEAD("Comparison", "left"), HEAD("Nexar public"), HEAD("Nexar private"), HEAD("CCD")]];
    for (const [kind, klabel] of kinds) {
      rows7.push([BAND(klabel, 4)]);
      for (const [pk, plabel] of pairs) rows7.push([{ text: plabel, options: { bold: true, valign: "middle" } },
        ...[T.pub, T.priv, T.ccd].map((t) => dCell(c7.cmp[`${pk}|${kind}|${t}`], 15))]);
    }
    s.addTable(rows7, Object.assign({}, TABLE, { x: MX, y: 1.9, w: 7.9, colW: [2.5, 1.8, 1.8, 1.8], fontSize: 13,
      rowH: [0.42, 0.32, 0.56, 0.56, 0.56, 0.32, 0.56, 0.56, 0.56], objectName: "E7c table" }));
    text(s, "Shaded: significant after Holm (green: higher AP, red: lower AP). Difference = first minus second.",
      { x: MX, y: 6.45, w: 7.9, h: 0.3, fontSize: 12, color: C.accent6, objectName: "E7c legend" });
    const qx = MX + 8.25, qw = CW - 8.25;
    const sc = (k) => `${c7[`sig_${k}`].n_sig} of ${c7[`sig_${k}`].n}`;
    const lines = [["Re-run vs default", sc("rer_def"), "re-simulation noise alone"],
      ["Calibrated vs re-run", sc("cal_rer"), "calibration against the re-run"],
      ["Calibrated vs default", sc("cal_def"), "as in the first E7 test"]];
    text(s, "Significant comparisons", { x: qx, y: 1.95, w: qw, h: 0.35, fontSize: 15, bold: true, objectName: "E7c counts heading" });
    lines.forEach(([h, n, d], i) => {
      const y = 2.4 + i * 0.75;
      text(s, n, { x: qx, y, w: 1.45, h: 0.6, fontSize: 24, bold: true, fontFace: THEME.headFontFace, valign: "middle", objectName: `E7c count ${i + 1}` });
      text(s, [{ text: h, options: { bold: true, breakLine: true } }, { text: d, options: { color: C.accent6, fontSize: 12 } }],
        { x: qx + 1.5, y, w: qw - 1.5, h: 0.6, fontSize: 14, valign: "middle", objectName: `E7c count ${i + 1} text` });
    });
    const nCR = c7.sig_cal_rer.n_sig;
    // Paper wording: a re-run with unchanged settings already gives "significant" changes, because the bootstrap
    // resamples test videos but treats the generated training clips as fixed; so no calibration effect is shown.
    let verdict = c7.sig_rer_def.n_sig > 0
      ? `A re-run with unchanged settings already moves AP about as much as calibration (${c7.sig_rer_def.n_sig} of ${c7.sig_rer_def.n} significant), `
        + "and calibration changes sign between setups: no consistent calibration effect."
      : (nCR === 0 ? "Calibrated and re-run clips never differ significantly: no detectable effect of calibration beyond re-simulation noise."
        : `Calibration changes AP beyond re-simulation noise in ${nCR} of ${c7.sig_cal_rer.n} comparisons.`);
    text(s, verdict, { x: qx, y: 4.75, w: qw, h: 1.2, fontSize: 14, italic: true, objectName: "E7c verdict" });
    if (ctr && ctr.rerun) {
      text(s, `Car-following medians on ${ctr.slots} shared slots (speed m/s, headway s): default ${f2(ctr.default.speed)}, ${f2(ctr.default.time_headway)}; ` +
        `calibrated ${f2(ctr.calibrated.speed)}, ${f2(ctr.calibrated.time_headway)}; re-run ${f2(ctr.rerun.speed)}, ${f2(ctr.rerun.time_headway)}.`,
      { x: qx, y: 6.0, w: qw, h: 0.75, fontSize: 12, color: C.accent6, objectName: "E7c traffic note" });
    }
    const cfgs7 = ["default", "calibrated", "rerun"].flatMap((p) => kinds.map(([k]) => `E7c_${p}_${k}`)).filter((c) => E[c]);
    s.addNotes("Mean ± s.d. over seeds (Nexar public / private / CCD): " + cfgs7.map((c) => `${c}: ${ms(E[c].nexar_pub)} / ${ms(E[c].nexar_priv)} / ${ms(E[c].ccd)}`).join("; ") +
      `. Holm correction over the ${c7.n_rows} E7c comparisons. Re-run yield: ${c7.rerun ? `${c7.rerun.written} clips from ${c7.rerun.slots} slots, ${c7.rerun.normal} normal` : "n/a"}.`);
  } else {
    s = content("E7: training with calibrated traffic",
      `Identical positives (${n0(e7.positives)} clips); ${e7.slots} matched normal slots from TM default vs calibrated traffic`, "Results");
    badge(s, "CONTROL PENDING", W - MX - 2.35, 0.5, 2.35);
    const cfgRow = (kind, prof, lbl) => {
      const r = E[`E7_${prof}_${kind}`];
      return [{ text: lbl, options: { bold: false } }, ...["nexar_pub", "nexar_priv", "ccd"].map((k) => ({ text: ms(r[k]), options: { align: "center" } }))];
    };
    const rows7 = [[HEAD("Training data", "left"), HEAD("Nexar public"), HEAD("Nexar private"), HEAD("CCD")]];
    for (const [kind, klabel] of kinds) {
      rows7.push([BAND(klabel, 4)]);
      rows7.push(cfgRow(kind, "default", "TM default"));
      rows7.push(cfgRow(kind, "calibrated", "Calibrated"));
      rows7.push([{ text: "Difference", options: { bold: true, valign: "middle" } }, ...[T.pub, T.priv, T.ccd].map((t) => dCell(e7.cmp[`${kind}|${t}`], 15))]);
    }
    s.addTable(rows7, Object.assign({}, TABLE, { x: MX, y: 1.9, w: 7.9, colW: [1.9, 2.0, 2.0, 2.0], fontSize: 13,
      rowH: [0.42, 0.32, 0.42, 0.42, 0.58, 0.32, 0.42, 0.42, 0.58], objectName: "E7 table" }));
    text(s, "Mean ± s.d. over seeds. Difference: paired test on seed-averaged video-level AP, Holm-corrected; shaded when significant.",
      { x: MX, y: 5.95, w: 7.9, h: 0.55, fontSize: 12, color: C.accent6, objectName: "E7 legend" });
    const qx = MX + 8.25, qw = CW - 8.25;
    const sigCells = kinds.flatMap(([k, kl]) => [T.pub, T.priv, T.ccd].map((t) => ({ k, kl, t, r: e7.cmp[`${k}|${t}`] }))).filter((o) => o.r && o.r.sig);
    const tname = (t) => (t === T.ccd ? "CCD" : t === T.pub ? "Nexar public" : "Nexar private");
    callout(s, qx, 1.95, qw, `${e7.sig.n_sig} of ${e7.sig.n}`, "differences are significant",
      sigCells.length ? sigCells.map((o) => `${tname(o.t)} ${sg(o.r.delta)} (${o.kl})`).join(", ") : "none", "E7 point 1", 26);
    if (ctr) {
      text(s, `In the matched clips (${ctr.slots} slots with car-following), calibration barely changes the traffic: median speed ` +
        `${f2(ctr.default.speed)} vs ${f2(ctr.calibrated.speed)} m/s, gap ${f2(ctr.default.gap)} vs ${f2(ctr.calibrated.gap)} m, ` +
        `headway ${f2(ctr.default.time_headway)} vs ${f2(ctr.calibrated.time_headway)} s.`,
      { x: qx, y: 3.55, w: qw, h: 1.2, fontSize: 13, objectName: "E7 traffic text" });
      claim(["speed", "gap", "time_headway"].every((q) => Math.abs(ctr.calibrated[q] - ctr.default[q]) / ctr.default[q] < 0.05), "E7", "calibration barely changes clip traffic");
    }
    card(s, qx, 4.95, qw, 1.8, "pending card");
    text(s, [{ text: "Control pending (E7c). ", options: { bold: true } },
      { text: "The same slots, simulated once more with the TM defaults, show how much a second simulation alone changes AP. " +
        "This slide shows that control once stats_tests.csv has the E7c rows." }],
    { x: qx + 0.2, y: 5.07, w: qw - 0.4, h: 1.56, fontSize: 13, valign: "middle", objectName: "pending text" });
    s.addNotes(`Regenerated with the calibrated setting: ${e7.regen.slots} slots, ${e7.regen.written} clips written, ${e7.regen.normal} normal, ` +
      `${e7.regen.conflict} crash or near-miss, ${e7.regen.invalid} borderline. Slots normal in both runs form the ${e7.slots} pairs. ` +
      `${D.ci_level} % CIs: ` + kinds.flatMap(([k, kl]) => [T.pub, T.priv, T.ccd].map((t) => {
      const r = e7.cmp[`${k}|${t}`];
      return `${kl} ${tname(t)} ${sg(r.delta)} [${sg(r.lo)}, ${sg(r.hi)}]`;
    })).join("; ") + ".");
  }

  // 14 Benchmark hygiene -------------------------------------------------------------------
  pres.addSection({ title: "Hygiene and fixes" });
  s = content("Benchmark hygiene: CCD needs care", "Two problems with CCD as distributed; we use a source-grouped split and paired tests", "Hygiene and fixes");
  const q = D.ccd_quality, hw = (CW - 0.35) / 2;
  [[MX, "FaLink", "The official split shares source videos"], [MX + hw + 0.35, "FaHdd", "Crash and normal clips were recorded differently"]]
    .forEach(([x, ic, head], i) => {
      card(s, x, 1.9, hw, 4.85, `hygiene card ${i + 1}`);
      iconCircle(s, ic, x + 0.3, 2.15, 0.65, `hygiene ${i + 1}`);
      text(s, head, { x: x + 1.15, y: 2.15, w: hw - 1.4, h: 0.65, fontSize: 17, bold: true, valign: "middle", objectName: `hygiene ${i + 1} heading` });
    });
  const big = (x, y, n, l, name) => {
    text(s, n, { x, y, w: hw - 0.6, h: 0.65, fontSize: 32, bold: true, fontFace: THEME.headFontFace, objectName: `${name} number` });
    text(s, l, { x, y: y + 0.66, w: hw - 0.6, h: 0.6, fontSize: 14, objectName: `${name} label` });
  };
  big(MX + 0.3, 3.1, `${n0(ccd.crash_sources_shared)} of ${n0(ccd.crash_sources)}`, "crash source videos sit in both official train and test", "leak crash");
  big(MX + 0.3, 4.4, `${n0(ccd.normal_sources_shared)} of ${n0(ccd.normal_sources)}`, "normal source videos too: normal clips come in triples cut from one video", "leak normal");
  text(s, `Our split groups by source video, triples included: ${ccd.sources_spanning_grouped} of ${n0(ccd.sources)} sources span two sides.`,
    { x: MX + 0.3, y: 5.85, w: hw - 0.6, h: 0.75, fontSize: 13, color: C.accent6, objectName: "leak note" });
  const x2 = MX + hw + 0.35 + 0.3;
  big(x2, 3.1, f2(q.mb_auc), `AUROC of file size alone: ${f2(q.mb_crash)} MB per crash clip vs ${f2(q.mb_normal)} MB per normal clip (medians)`, "bias size");
  big(x2, 4.4, f2(q.grey_auc), `AUROC of brightness alone: normal clips are darker (median grey level ${q.grey_normal} vs ${q.grey_crash})`, "bias grey");
  text(s, "So absolute CCD scores partly reflect recording cues; we compare models with paired tests on the same clips.",
    { x: x2, y: 5.85, w: hw - 0.6, h: 0.75, fontSize: 13, color: C.accent6, objectName: "bias note" });
  claim(ccd.sources_spanning_grouped === 0, "Benchmark hygiene", "no source spans our split");
  s.addNotes(`AUROC values here measure separability whatever the direction (chance ${num(D.auroc_chance)}), on the source-grouped test split. ` +
    `Recent work leaves CCD out for this reason; we keep it because it labels every crash's ego involvement and is the ` +
    `standard benchmark for the AP protocol.`);

  // 15 Problems fixed tonight ------------------------------------------------------------------
  s = content("Problems found tonight, and fixed",
    "An independent claim check of the paper found four problems; every affected run was redone", "Hygiene and fixes");
  const conf = D.e7_confounded;
  const fixes = [
    ["E7 pairs differed in weather and density", `the generator shifted conditions with the family list${conf ? ` (${conf.same} of ${conf.slots} slots kept theirs)` : ""}; ` +
      `now each slot's conditions are copied: ${e7.conditions.same} of ${e7.conditions.slots} match`],
    ["CCD normal clips leaked across the split", `they come in triples cut from one video; the split now keeps triples together (${ccd.sources_spanning_grouped} of ${n0(ccd.sources)} sources on both sides)`],
    ["The AP metric dropped the lowest recall level", "the port now matches the UString evaluation code exactly; a unit test checks it"],
    ["The event frame counted as before the event", "float32 time-to-event rounding; time to event is now rounded to the millisecond"],
  ];
  fixes.forEach(([p, fx], i) => {
    const x = MX + (i % 2) * 6.17, y = 1.9 + Math.floor(i / 2) * 1.75, w = 5.96, h = 1.55;
    card(s, x, y, w, h, `fix card ${i + 1}`);
    iconCircle(s, "FaWrench", x + 0.25, y + 0.3, 0.6, `fix ${i + 1}`);
    text(s, p, { x: x + 1.05, y: y + 0.2, w: w - 1.25, h: 0.38, fontSize: 15, bold: true, objectName: `fix ${i + 1} problem` });
    text(s, fx, { x: x + 1.05, y: y + 0.62, w: w - 1.25, h: 0.85, fontSize: 13, color: C.accent6, objectName: `fix ${i + 1} fix` });
  });
  card(s, MX, 5.5, CW, 1.25, "redo card", C.background1);
  iconCircle(s, "FaRedo", MX, 5.6, 0.6, "redo");
  text(s, [{ text: "All runs redone. ", options: { bold: true } },
    { text: `Every number in this deck comes from the corrected run: ${n0(D.n_runs)} models, ${D.seeds} seeds per setting. ` +
      "Also removed: the CCD official-split AP, which scored clips our models had trained on." }],
  { x: MX + 0.85, y: 5.55, w: CW - 0.85, h: 0.75, fontSize: 14, valign: "middle", objectName: "redo text" });
  claim(e7.conditions.same === e7.conditions.slots, "Problems fixed", "all E7 slots keep their conditions");
  s.addNotes("The first final run is kept unchanged as superseded. Details of each problem are in docs/INCIDENTS.md.");

  // 16 Status and next steps (dark) --------------------------------------------------------------
  pres.addSection({ title: "Status and next steps" });
  s = content("Status and next steps", e7cOn ? "All experiments are complete" : "All experiments are complete except the E7c control, which is still running",
    "Status and next steps", true);
  const done = [
    `Generator: all ${n0(sim.slots)} slots run; ${n0(sim.usable)} usable clips`,
    `E1-E8: ${n0(D.n_runs)} models, ${D.seeds} seeds each; ${n0(D.n_tests_total)} paired tests`,
    "Claim-check fixes applied; every affected run redone",
    "Paper (MetriCrash) built from the final results",
    e7cOn ? "E7c re-simulation control finished" : "E7c control running: rebuild this deck when it finishes",
  ];
  text(s, "Done", { x: MX, y: 1.95, w: 5.6, h: 0.45, fontSize: 20, bold: true, color: C.accent1, objectName: "done heading" });
  done.forEach((t, i) => {
    const y = 2.55 + i * 0.78, pending = !e7cOn && i === done.length - 1;
    iconCircle(s, pending ? "FaHourglassHalf" : "FaCheckCircle", MX, y, 0.5, `done ${i + 1}`);
    text(s, t, { x: MX + 0.7, y, w: 5.3, h: 0.5, fontSize: 15, color: C.background1, valign: "middle", objectName: `done ${i + 1} text` });
  });
  const nextSteps = [
    ["FaPaperPlane", "Choose where to submit", "IEEE IV or ITSC, or arXiv first"],
    ["FaBook", "Read Kim et al., MVA 2021", "before any novelty claim for the three-arm study"],
    ["FaUserGraduate", "Nexar licence review with the supervisor", "decides what can be published and shared"],
  ];
  const nx0 = MX + 6.6;
  text(s, "Next", { x: nx0, y: 1.95, w: CW - 6.6, h: 0.45, fontSize: 20, bold: true, color: C.accent1, objectName: "next heading" });
  nextSteps.forEach(([ic, h, d], i) => {
    const y = 2.55 + i * 1.3;
    iconCircle(s, ic, nx0, y, 0.75, `next ${i + 1}`);
    text(s, h, { x: nx0 + 1.0, y: y - 0.02, w: CW - 7.6, h: 0.42, fontSize: 18, bold: true, color: C.background1, objectName: `next ${i + 1} title` });
    text(s, d, { x: nx0 + 1.0, y: y + 0.42, w: CW - 7.6, h: 0.4, fontSize: 14, color: C.background2, objectName: `next ${i + 1} text` });
  });
  s.addNotes("Rebuild after E7c: run make_data.py, then build_deck.js (see the deck_src folder). Kim et al. (MVA 2021) extends " +
    "'Crash to Not Crash' and must be read before claiming that the three-arm study is new.");

  // write, then theme colours, chart fixes and error bars ----------------------------------------
  const buf = await pres.write({ outputType: "nodebuffer" });
  fs.writeFileSync(OUT, await finishDeck(buf));
  console.log(`wrote ${OUT} (${pres.slides.length} slides; E7c control ${e7cOn ? "shown" : "pending"})`);
  if (WARN.length) {
    console.log("\nWARNING: worded claims the data no longer support (edit the wording in build_deck.js):");
    WARN.forEach((w) => console.log("  - " + w));
  }
}

// ---------------------------------------------------------------- post-processing
const SLOTS = ["dk1", "lt1", "dk2", "lt2", "accent1", "accent2", "accent3", "accent4", "accent5", "accent6", "hlink", "folHlink"];
const DASHES = ["solid", "dot", "dash", "lgDash", "dashDot", "lgDashDot", "lgDashDotDot", "sysDash", "sysDot", "sysDashDot", "sysDashDotDot"];

function addErrorBars(xml, spec) {
  return xml.replace(/<c:ser>([\s\S]*?)<\/c:ser>/g, (whole, inner) => {
    const name = (inner.match(/<c:tx>[\s\S]*?<c:v>([^<]*)<\/c:v>/) || [])[1];
    if (!name || !spec[name] || inner.includes("<c:errBars>")) return whole;
    const { sd, color } = spec[name];
    const lit = `<c:numLit><c:formatCode>General</c:formatCode><c:ptCount val="${sd.length}"/>` +
      sd.map((v, i) => `<c:pt idx="${i}"><c:v>${v}</c:v></c:pt>`).join("") + "</c:numLit>";
    const bars = `<c:errBars><c:errBarType val="both"/><c:errValType val="cust"/><c:noEndCap val="0"/><c:plus>${lit}</c:plus>` +
      `<c:minus>${lit}</c:minus><c:spPr><a:ln w="15875" cap="flat"><a:solidFill><a:srgbClr val="${color}"/></a:solidFill>` +
      `<a:round/></a:ln></c:spPr></c:errBars>`;
    const at = inner.indexOf("<c:cat>");
    if (at < 0) throw new Error(`chart series "${name}" has no <c:cat>; cannot place error bars`);
    return "<c:ser>" + inner.slice(0, at) + bars + inner.slice(at) + "</c:ser>";
  });
}

async function finishDeck(buf) {
  const zip = await JSZip.loadAsync(buf);
  // pptxgenjs writes the fonts of the theme but Office's colours: write ours into the one theme part
  const part = "ppt/theme/theme1.xml";
  const scheme = `<a:clrScheme name="${THEME.name}">` + SLOTS.map((k) => `<a:${k}><a:srgbClr val="${HX[k]}"/></a:${k}>`).join("") + "</a:clrScheme>";
  const theme = (await zip.file(part).async("string"))
    .replace(/<a:clrScheme\b[\s\S]*?<\/a:clrScheme>/, () => scheme)
    .replace(/(<a:(?:theme|fontScheme)\b[^>]*?\bname=")[^"]*"/g, (_, head) => `${head}${THEME.name}"`);
  if (!theme.includes(scheme)) throw new Error("theme colour scheme not replaced");
  zip.file(part, theme);
  const used = new Set();
  for (const name of Object.keys(zip.files)) {
    if (zip.files[name].dir || !name.endsWith(".xml")) continue;
    let xml = await zip.file(name).async("string");
    const bad = xml.match(/<a:srgbClr val="((?![0-9A-Fa-f]{6}")[^"]*)"/);
    if (bad) throw new Error(`${name}: colour "${bad[1]}" is not six hex digits (a scheme colour in a hex-only option)`);
    const dash = [...xml.matchAll(/<a:prstDash val="([^"]*)"/g)].find((m) => !DASHES.includes(m[1]));
    if (dash) throw new Error(`${name}: "${dash[1]}" is not a line dash style`);
    let out = xml.replaceAll('<c:crossesAt val="autoZero"/>', '<c:crosses val="autoZero"/>');
    if (name.startsWith("ppt/charts/chart")) {
      const title = ((out.match(/<c:title>[\s\S]*?<a:t>([^<]*)<\/a:t>/) || [])[1] || "").trim();
      if (ERRBARS[title]) { out = addErrorBars(out, ERRBARS[title]); used.add(title); }
    }
    if (out !== xml) zip.file(name, out);
  }
  const missing = Object.keys(ERRBARS).filter((t) => !used.has(t));
  if (missing.length) throw new Error(`error bars not placed for: ${missing.join(", ")}`);
  for (const name of Object.keys(zip.files)) if (zip.files[name].dir) delete zip.files[name];   // folder entries are not parts
  return zip.generateAsync({ type: "nodebuffer", compression: "DEFLATE" });
}

build().catch((e) => { console.error(e); process.exit(1); });
