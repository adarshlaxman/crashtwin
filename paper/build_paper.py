"""Generate the paper's numbers and tables from the result files (no number is typed by hand).

Reads outputs/<CRASHTWIN_RESULTS> (default results_final) and the feature caches, writes
  latex/numbers.tex   \\newcommand macros used in the text (letters-only names)
  latex/tables/*.tex  booktabs tables
  latex/figures/*.pdf vector figures (make_figures.py)
Run it after the final results exist; re-run whenever results change."""
import json
import os
import re
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get("CRASHTWIN_ROOT") or HERE.parents[1])   # project folder (contains crashtwin/)
RES = ROOT / "outputs" / os.environ.get("CRASHTWIN_RESULTS", "results_final")
FEAT = ROOT / "outputs" / "processed" / "features"
SIM_CACHE = os.environ.get("CRASHTWIN_SIM_CACHE", "sim_full_v2")
LATEX = HERE / "latex"
TAB = LATEX / "tables"

CFG = {"E1_sim": "Eone", "E2_real10": "EtwoTen", "E2_real25": "EtwoTwentyfive", "E2_real50": "EtwoFifty",
       "E2_real100": "EtwoHundred", "E3_sim+real10": "EthreeTen", "E3_sim+real25": "EthreeTwentyfive",
       "E3_sim+real50": "EthreeFifty", "E3_sim+real100": "EthreeHundred", "E4_cam+radar": "EfourRadar",
       "E4_cam+lidar": "EfourLidar", "E4_cam+depth": "EfourDepth", "E4_cam+all": "EfourAll",
       "E7_default_sim": "EsevenDefSim", "E7_calibrated_sim": "EsevenCalSim",
       "E7_default_sim+real10": "EsevenDefTen", "E7_calibrated_sim+real10": "EsevenCalTen",
       "E7c_default_sim": "EsevencDefSim", "E7c_calibrated_sim": "EsevencCalSim", "E7c_rerun_sim": "EsevencRerSim",
       "E7c_default_sim+real10": "EsevencDefTen", "E7c_calibrated_sim+real10": "EsevencCalTen",
       "E7c_rerun_sim+real10": "EsevencRerTen", "E8_sim_noprox": "EeightSim", "E8_real100_noprox": "EeightReal"}
MET = {"nexar_test_public:mAP": "NexPub", "nexar_test_private:mAP": "NexPriv", "nexar_mean:mAP": "NexMean",
       "ccd_test_grouped:AP": "CCD", "ccd_test_official:AP": "CCDoff", "ccd_test_grouped:tta_s": "Warn",
       "ccd_test_grouped:fa_per_min": "FA", "ccd_test_grouped:mTTA": "mTTA", "sim_test_familiar:AP": "SimFam",
       "sim_test_t05:AP": "SimTfive"}
macros = {}


def m(name, value):
    assert re.fullmatch(r"[A-Za-z]+", name), name
    macros[name] = value


def f3(x):
    return "--" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:.3f}"


def f2(x):
    return "--" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:.2f}"


def pm(mu, sd):
    return "--" if pd.isna(mu) else (f"{mu:.3f}" if pd.isna(sd) else f"{mu:.3f}\\,$\\pm$\\,{sd:.3f}")


def ptxt(p):
    return "$<$0.001" if p < 0.001 else f"{p:.3f}"


def sgn(x, nd=3):
    """Signed number with a true minus sign in text and in math mode."""
    return f"\\ensuremath{{{x:+.{nd}f}}}"


BOOT = 2000                                                  # bootstrap resamples (stats_tests, ccd_ego_analysis)


def pmac(p, m=1):
    """Self-contained p for running text. A two-sided bootstrap p cannot be resolved below 2/B, and Holm multiplies
    it by up to m (the family size), so a p of 0 is printed as its bound p < m*2/B (e.g. $p<0.012$ for 12 tests)."""
    if p == 0:
        return f"$p<{m * 2 / BOOT:.3g}$"
    return "$p<0.001$" if p < 0.001 else f"$p={p:.3f}$"


def write_table(name, caption, label, header, rows, colspec, note=None, wide=False, fit=False):
    """wide: span both columns (table*); fit: scale the tabular down to the column width."""
    TAB.mkdir(parents=True, exist_ok=True)
    env = "table*" if wide else "table"
    L = [f"\\begin{{{env}}}[t]", "\\centering", f"\\caption{{{caption}}}", f"\\label{{{label}}}",
         "\\setlength{\\tabcolsep}{3pt}", "\\footnotesize"]
    if fit:
        L.append("\\resizebox{\\columnwidth}{!}{%")
    L += [f"\\begin{{tabular}}{{{colspec}}}", "\\toprule", " & ".join(header) + " \\\\", "\\midrule"]
    L += [" & ".join(r) + " \\\\" if r != "MID" else "\\midrule" for r in rows]
    L += ["\\bottomrule", "\\end{tabular}" + ("}" if fit else "")]
    if note:
        width = "0.9\\textwidth" if wide else "\\columnwidth"
        L += [f"\\par\\smallskip\\parbox{{{width}}}{{\\scriptsize {note}}}"]
    L += [f"\\end{{{env}}}"]
    (TAB / f"{name}.tex").write_text("\n".join(L) + "\n", encoding="utf-8")


def data_numbers():
    meta = pd.read_csv(FEAT / f"{SIM_CACHE}_meta.csv")
    full = sorted((ROOT / "outputs" / "sim_v2").glob("full_*"))[-1]
    m("nSimWritten", f"{len(pd.read_csv(full / 'index.csv')):,}")
    m("nSimUsable", f"{len(meta):,}")
    oc = meta.outcome.value_counts()
    m("nSimCrash", f"{oc.get('crash', 0):,}")
    m("nSimNearMiss", f"{oc.get('near_miss', 0):,}")
    m("nSimNormal", f"{oc.get('normal', 0):,}")
    relabel = meta.outcome != meta.intended_outcome
    m("nSimRelabel", f"{relabel.sum():,}")
    m("SimRelabelPct", f"{100 * relabel.mean():.0f}")
    nm = meta[meta.intended_outcome == "near_miss"]
    m("nSimIntendedNearMiss", f"{len(nm):,}")
    m("nSimNearMissToCrash", f"{(nm.outcome == 'crash').sum():,}")
    sp = meta.split.value_counts()
    m("nSimTrain", f"{sp.get('train', 0):,}")
    m("nSimVal", f"{sp.get('val', 0):,}")
    m("nSimTestFam", f"{sp.get('test_familiar', 0):,}")
    m("nSimTestTfive", f"{sp.get('test_t05', 0):,}")
    ccd = pd.read_csv(FEAT / "ccd_meta.csv")
    t = ccd[ccd.split_grouped == "test"]
    m("nCCDTest", f"{len(t)}")
    m("CCDPosRate", f"{100 * t.label.mean():.0f}")
    m("CCDChance", f"{t.label.mean():.2f}")
    m("nCCDCrash", f"{int(t.label.sum())}")
    for label, name in ((1, "Crash"), (0, "Normal")):                 # source videos shared by the official split
        g = ccd[ccd.label == label].groupby("source_group").official_partition.nunique()
        m(f"nCCD{name}Sources", f"{len(g):,}")
        m(f"nCCD{name}SourcesShared", f"{int((g > 1).sum()):,}")
    real = pd.read_csv(ROOT / "outputs" / "results" / "e5_accid3nd_traffic.csv")
    m("nRealPairs", f"{len(real):,}")


def runs():
    df = pd.read_csv(RES / "all_runs.csv")
    df["nexar_mean:mAP"] = df[["nexar_test_public:mAP", "nexar_test_private:mAP"]].mean(axis=1)
    g = df.groupby("config")
    mean, sd, n = g.mean(numeric_only=True), g.std(numeric_only=True), g.size()
    for cfg, cname in CFG.items():
        if cfg not in mean.index:
            continue
        for met, mname in MET.items():
            if met in mean.columns and not pd.isna(mean.loc[cfg, met]):
                fmt = f2 if mname in ("Warn", "FA", "mTTA") else f3
                m(cname + mname, fmt(mean.loc[cfg, met]))
                m(cname + mname + "Sd", fmt(sd.loc[cfg, met]))
    m("nSeeds", f"{int(n.min())}")
    return mean, sd


def table_main(mean, sd):
    rows = []
    cols = ["nexar_test_public:mAP", "nexar_test_private:mAP", "ccd_test_grouped:AP",
            "ccd_test_grouped:tta_s", "ccd_test_grouped:fa_per_min"]

    def row(label, cfg):
        if cfg not in mean.index:
            return None
        cells = []
        for c in cols:
            mu, s = mean.loc[cfg, c], sd.loc[cfg, c]
            cells.append(("--" if pd.isna(mu) else f"{mu:.2f}") if c.endswith(("tta_s", "fa_per_min")) else pm(mu, s))
        return [label] + cells
    rows.append(row("E1 CARLA only", "E1_sim"))
    rows.append("MID")
    for f in (10, 25, 50, 100):
        rows.append(row(f"E2 real {f}\\,\\%", f"E2_real{f}"))
        rows.append(row(f"E3 CARLA + real {f}\\,\\%", f"E3_sim+real{f}"))
        if f != 100:
            rows.append("MID")
    rows = [r for r in rows if r is not None]
    mixed = [c for f in (10, 25, 50, 100) for c in (f"E2_real{f}", f"E3_sim+real{f}") if c in mean.index]
    recall = ""                                               # CCD test recall at each row's threshold (means over seeds)
    if "ccd_test_grouped:recall" in mean.columns and "E1_sim" in mean.index and mixed:
        rc = 100 * mean["ccd_test_grouped:recall"]
        recall = (f"; E1's threshold warns on only {rc['E1_sim']:.0f}\\,\\% of CCD crashes (E2, E3: "
                  f"{rc[mixed].min():.0f}--{rc[mixed].max():.0f}\\,\\%), so its Warn is not comparable")
    write_table("main", "Sim-to-real results (mean $\\pm$ s.d.\\ over seeds). Nexar: official mAP; CCD: AP of the CCD protocol "
                "on the source-grouped test split. Warn (s) and FA/min: CCD warning time over warned crashes and false "
                "alarms per minute (means over seeds) at the threshold for 80\\,\\% recall on the validation set (CARLA "
                "for E1, CCD + Nexar otherwise)" + recall + ".", "tab:main",
                ["Training", "Nexar pub.", "Nexar priv.", "CCD", "Warn", "FA/min"], rows, "lccccc", wide=True)


def stats():
    f = RES / "stats_tests.csv"
    if not f.exists():
        return None
    st = pd.read_csv(f)
    names = {"nexar_test_public": "NexPub", "nexar_test_private": "NexPriv", "ccd_test_grouped": "CCD",
             "sim_test_t05": "SimTfive", "sim_test_familiar": "SimFam"}
    fam_size = st.groupby("family").size()
    for r in st.itertuples():
        if r.A in CFG and r.test in names:
            base = "D" + CFG[r.A] + "vs" + CFG[r.B] + names[r.test]
            m(base, sgn(r.delta))
            m(base + "Lo", sgn(r.CI95_low))
            m(base + "Hi", sgn(r.CI95_high))
            m(base + "P", pmac(r.p_holm, fam_size[r.family]))
    rows, fams = [], set()
    for fr in (10, 25, 50, 100):
        sub = st[(st.A == f"E3_sim+real{fr}") & (st.B == f"E2_real{fr}")]
        if "family" in st.columns:
            fams |= set(sub.family)
        cells = []
        for t in ("nexar_test_public", "nexar_test_private", "ccd_test_grouped"):
            r = sub[sub.test == t]
            if r.empty:
                cells.append("--")
                continue
            r = r.iloc[0]
            star = "$^\\ast$" if r.p_holm < 0.05 else ""
            cells.append(f"{sgn(r.delta)}{star}")    # no CIs: the table then fits the column at 8 pt without \resizebox
        rows.append([f"{fr}\\,\\%"] + cells)
    if rows:
        n_holm = int(st.family.isin(fams).sum()) if fams else 0           # size of the Holm family behind the stars
        holm = f" ({n_holm} comparisons)" if n_holm else ""
        write_table("effect", "Adding CARLA to real data: $\\Delta=$ AP(E3) $-$ AP(E2), seed-averaged video-level AP; "
                    f"$^\\ast$ Holm-adjusted $p<0.05${holm}.", "tab:effect",
                    ["Real", "Nexar public", "Nexar private", "CCD"], rows, "lccc")
    return st


def table_e4(mean, sd, st):
    rows = []
    for label, cfg in (("camera", "E1_sim"), ("+ radar", "E4_cam+radar"), ("+ LiDAR", "E4_cam+lidar"),
                       ("+ depth", "E4_cam+depth"), ("+ all (with ego)", "E4_cam+all")):   # all 8 sensor features
        if cfg not in mean.index:
            continue
        cells = [pm(mean.loc[cfg, "sim_test_familiar:AP"], sd.loc[cfg, "sim_test_familiar:AP"]),
                 pm(mean.loc[cfg, "sim_test_t05:AP"], sd.loc[cfg, "sim_test_t05:AP"])]
        if st is not None and cfg != "E1_sim":
            r = st[(st.A == cfg) & (st.B == "E1_sim") & (st.test == "sim_test_t05")]
            cells.append(f"{sgn(r.iloc[0].delta)} ({ptxt(r.iloc[0].p_holm)})" if len(r) else "--")
        else:
            cells.append("--")
        rows.append([label] + cells)
    write_table("e4", "Sensor fusion inside the simulator (E4): CARLA test AP (CCD protocol, mean $\\pm$ s.d.) and the "
                "held-out-town gain over camera only (video-level AP, Holm-adjusted $p$).", "tab:e4",
                ["Inputs", "Familiar towns", "Town05 (held out)", "$\\Delta$ Town05 ($p$)"], rows, "lccc", fit=True)


def calibration():
    cal = RES / "calibration"
    if not (cal / "CHOSEN.json").exists():
        return
    ch = json.loads((cal / "CHOSEN.json").read_text())
    sc = pd.read_csv(cal / "scores.csv", index_col=0)
    m("CalSpeedDiff", f"\\ensuremath{{{ch['global_speed_difference_pct']:g}}}")
    m("CalDistance", f"{ch['global_distance_m']:g}")
    m("CalJ", f2(ch["J"]))
    m("CalJdefault", f2(ch["J_tm_default"]) if ch.get("J_tm_default") is not None else "--")
    m("CalHighwayKmh", f"{ch['highway_kmh_threshold']:g}")
    real = pd.read_csv(ROOT / "outputs" / "results" / "e5_accid3nd_traffic.csv")
    grid = sc.drop(index="tm_default", errors="ignore")
    m("CalJmax", f2(grid.J.max()))
    m("CalHeadwayMin", f"{grid.median_time_headway.min():.1f}")
    m("CalHeadwayMax", f"{grid.median_time_headway.max():.1f}")
    m("RealHeadway", f"{real.time_headway.replace(np.inf, np.nan).median():.1f}")
    m("RealSpeedQninety", f"{real.speed.quantile(0.9):.0f}")
    smp = pd.read_csv(cal / "samples.csv")
    smp = smp[smp.limit_kmh >= ch["highway_kmh_threshold"]]
    m("CalSpeedQmax", f"{smp.groupby('setting').speed.quantile(0.99).max():.0f}")
    qs = ("speed", "gap", "time_headway")
    rows = [["Accid3nD (real highway)"] + [f2(real[k].replace(np.inf, np.nan).median()) for k in qs] + ["--"], "MID"]
    for label, key in (("Town04 probe, TM default", "tm_default"), ("Town04 probe, $\\theta^\\ast$", ch["setting"])):
        if key in sc.index:
            r = sc.loc[key]
            rows.append([label, f2(r.median_speed), f2(r.median_gap), f2(r.median_time_headway), f2(r.J)])
    clips = matched_clip_traffic(real, ch["real_iqr"], qs)
    if clips:
        rows += ["MID"] + clips
    write_table("traffic", "Car-following in real highway traffic and in CARLA with the Traffic Manager's default and "
                "calibrated ($\\theta^\\ast$) settings: the highway probe runs of the calibration and the matched normal "
                "clips of E7 (all towns, so their $J$ shows the change, not realism). Medians ($\\theta^\\ast$ probe: mean "
                "over its two repeats; TM default probe: one run, $R=1$); $J$ as in~(\\ref{eq:calib}), lower is "
                "closer to the real traffic.", "tab:traffic",
                ["Traffic", "Speed (m/s)", "Gap (m)", "Headway (s)", "$J$"], rows, "lcccc", fit=True)


def matched_calibrated_run():
    """The E7 regeneration whose slot conditions were copied from the full run (args.match_run)."""
    for d in sorted((ROOT / "outputs" / "sim_v2").glob("calibrated_*"), reverse=True):
        cfg = d / "run_config.json"
        if cfg.exists() and json.loads(cfg.read_text())["args"].get("match_run"):
            return d
    return None


def e7_outcomes():
    """Yield of the matched regeneration: slots regenerated, clips written, outcomes under calibrated traffic."""
    cal = matched_calibrated_run()
    if cal is None or not (cal / "index.csv").exists():
        return
    slots = json.loads((cal / "run_config.json").read_text())["slots"]
    c = pd.read_csv(cal / "index.csv")
    m("nEsevenSlotsRegen", f"{len(slots)}")
    m("nEsevenWritten", f"{len(c)}")
    m("nEsevenRegenNormal", f"{(c.outcome == 'normal').sum()}")
    m("nEsevenRegenConflict", f"{c.outcome.isin(['crash', 'near_miss']).sum()}")
    m("nEsevenRegenInvalid", f"{(c.outcome == 'invalid').sum()}")
    reruns = [d for d in sorted((ROOT / "outputs" / "sim_v2").glob("rerun_*")) if (d / "index.csv").exists()]
    if reruns:                                                 # re-simulation control (TM defaults again)
        r = pd.read_csv(reruns[-1] / "index.csv")
        m("nRerunWritten", f"{len(r)}")
        m("nRerunNormal", f"{(r.outcome == 'normal').sum()}")
        m("nRerunConflict", f"{r.outcome.isin(['crash', 'near_miss']).sum()}")
        m("nRerunInvalid", f"{(r.outcome == 'invalid').sum()}")
    sc = ROOT / "outputs" / "splits_e7c" / "summary.json"
    if sc.exists():
        m("nEsevencSlots", f"{json.loads(sc.read_text())['matched_slots']}")


def matched_clip_traffic(real, iqr, qs):
    """E5 on the E7 slots: following samples of the normal clips whose slot is normal in every run present
    (default and calibrated, plus the re-simulated default when it exists)."""
    files = {t: RES / f"e5_carla_traffic_{t}.csv" for t in ("default", "calibrated", "rerun")}
    files = {t: p for t, p in files.items() if p.exists()}
    if not {"default", "calibrated"} <= set(files):
        return []
    from scipy.stats import wasserstein_distance
    runs = {}
    for tag, p in files.items():
        d = pd.read_csv(p)
        d["slot"] = d["clip"].str.split("_", n=3).str[3].str.replace(r"_a\d+$", "", regex=True)   # drop run tag and attempt
        runs[tag] = d
    common = set.intersection(*(set(d.slot) for d in runs.values()))
    m("nEfiveSlots", f"{len(common)}")
    rows = []
    labels = {"default": ("EfiveDef", "E7 normal clips, TM default"), "calibrated": ("EfiveCal", "E7 normal clips, $\\theta^\\ast$"),
              "rerun": ("EfiveRer", "E7 normal clips, TM default re-run")}
    for tag in runs:
        name, label = labels[tag]
        d = runs[tag][runs[tag].slot.isin(common)]
        J = sum(wasserstein_distance(real[q].replace(np.inf, np.nan).dropna(), d[q].replace(np.inf, np.nan).dropna()) / iqr[q]
                for q in qs)
        for q, qn in zip(qs, ("Speed", "Gap", "Headway")):
            m(name + qn, f2(d[q].replace(np.inf, np.nan).median()))
        m(name + "J", f2(J))
        m(name + "Samples", f"{len(d):,}")
        rows.append([label] + [f2(d[q].replace(np.inf, np.nan).median()) for q in qs] + [f2(J)])
    return rows


def table_e8(mean, sd):
    if "E8_sim_noprox" not in mean.index:
        return
    cols = ("nexar_test_public:mAP", "nexar_test_private:mAP", "ccd_test_grouped:AP", "sim_test_t05:AP")
    rows = []                                                         # short labels: the table fits the column unscaled
    for cfg, label in (("E1_sim", "CARLA only"), ("E8_sim_noprox", "\\quad no prox."),
                       ("E2_real100", "Real 100\\,\\%"), ("E8_real100_noprox", "\\quad no prox.")):
        sim_trained = cfg in ("E1_sim", "E8_sim_noprox")              # CARLA test AP only for CARLA-trained models
        rows.append([label] + [pm(mean.loc[cfg, c], sd.loc[cfg, c]) if (sim_trained or not c.startswith("sim")) else "--"
                               for c in cols])
    rows.insert(2, "MID")
    write_table("e8", "E8: training without the proximity features (number of tracks; bottom edge, width, height, area and "
                "area change of every track; the presence flags of the five track slots are kept, so up to five tracks "
                "can still be counted), mean $\\pm$ s.d.\\ over seeds.", "tab:e8",
                ["Training", "Nexar pub.", "Nexar priv.", "CCD", "Town05"], rows, "lcccc")


def table_e7(mean, sd, st):
    if "E7_default_sim" not in mean.index:
        return
    rows = []
    for kind, label in (("sim", "CARLA only"), ("sim+real10", "CARLA + real 10\\,\\%")):
        for prof, plabel in (("default", "default"), ("calibrated", "calibrated")):
            cfg = f"E7_{prof}_{kind}"
            if cfg in mean.index:
                rows.append([f"{label}, {plabel}"] + [pm(mean.loc[cfg, c], sd.loc[cfg, c])
                                                      for c in ("nexar_test_public:mAP", "nexar_test_private:mAP", "ccd_test_grouped:AP")])
        rows.append("MID")
    rows = rows[:-1]
    summ = ROOT / "outputs" / "splits_e7" / "summary.json"
    note = None
    if summ.exists():
        s = json.loads(summ.read_text())
        m("nEsevenSlots", f"{s['matched_slots']}")
        m("nEsevenPositives", f"{s['positives']:,}")
        note = (f"Identical positives ({s['positives']:,} clips); {s['matched_slots']} matched normal slots per profile.")
    write_table("e7", "E7: matched normal clips with default vs.\\ calibrated traffic (mean $\\pm$ s.d.\\ over seeds).", "tab:e7",
                ["Training data", "Nexar pub.", "Nexar priv.", "CCD grp."], rows, "lccc", note, fit=True)


def ccd_types():
    f = RES / "ccd_ego_analysis.csv"
    if not f.exists():
        return
    d = pd.read_csv(f).set_index("config")
    rows = []
    for cfg, label in (("E1_sim", "CARLA only"), ("E2_real10", "Real 10\\,\\%"), ("E3_sim+real10", "CARLA + real 10\\,\\%"),
                       ("E2_real100", "Real 100\\,\\%"), ("E3_sim+real100", "CARLA + real 100\\,\\%")):
        if cfg not in d.index:
            continue
        r = d.loc[cfg]
        rows.append([label, pm(r.AUROC_ego, r.AUROC_ego_sd), pm(r.AUROC_nonego, r.AUROC_nonego_sd),
                     f"{sgn(r.delta_AUROC)} [{sgn(r.delta_CI95_low, 2)}, {sgn(r.delta_CI95_high, 2)}]"])
        c = CFG[cfg]
        m(c + "AucEgo", f3(r.AUROC_ego))
        m(c + "AucOther", f3(r.AUROC_nonego))
        m(c + "AucGap", sgn(r.delta_AUROC))
        m(c + "AucGapLo", sgn(r.delta_CI95_low))
        m(c + "AucGapHi", sgn(r.delta_CI95_high))
        m("nCCDEgo", f"{int(r.n_pos_ego)}")
        m("nCCDOther", f"{int(r.n_pos_nonego)}")
    note = None
    fp = RES / "ccd_ego_paired.csv"
    if fp.exists():
        pr = pd.read_csv(fp)
        for r in pr.itertuples():
            base = "DAuc" + CFG[r.A] + "vs" + CFG[r.B] + {"ego": "Ego", "other": "Other", "gap": "Gap"}[r.quantity]
            m(base, sgn(r.delta))
            m(base + "Lo", sgn(r.CI95_low))
            m(base + "Hi", sgn(r.CI95_high))
            m(base + "P", pmac(r.p_holm, len(pr)))
        cells = []
        for fr in (10, 100):
            q = pr[pr.fraction == fr].set_index("quantity")
            if len(q):
                cells.append(f"{fr}\\,\\% real: " + ", ".join(
                    f"{lab} {sgn(q.loc[k, 'delta'])} (" + ("$p<0.001$" if q.loc[k, "p_holm"] < 0.001 else f"$p={q.loc[k, 'p_holm']:.3f}$") + ")"
                    for k, lab in (("other", "other-vehicle"), ("ego", "ego"), ("gap", "gap"))))
        if cells:
            note = ("Paired effect of adding CARLA (E3 $-$ E2; seed-averaged AUROC on the same bootstrap resamples; "
                    "Holm-adjusted): " + "; ".join(cells) + ".")
    write_table("ccdtypes", "CCD grouped test by crash type: AUROC of crashes involving the dashcam car (ego) and of crashes "
                "not involving it (other-vehicle) against the same normal clips (mean $\\pm$ s.d.; $\\Delta$ with 95\\,\\% "
                "bootstrap CI).",
                "tab:ccdtypes", ["Training", "Ego crashes", "Other-vehicle", "$\\Delta$ [95\\,\\% CI]"], rows, "lccc", note, fit=True)


def cues():
    f, fc = RES / "cue_analysis.csv", RES / "cue_model_corr.csv"
    if not f.exists():
        return
    c = pd.read_csv(f).set_index(["test", "cue"])
    names = {"n_tracks": "Tracks", "top_area": "Area", "top_y2": "Low", "max_expansion": "Exp"}
    for (test, cue), r in c.iterrows():
        if cue in names:
            m("Cue" + names[cue] + {"ccd": "CCD", "nexar": "Nexar", "carla": "Carla"}[test], f2(r.auroc_as_crash_score))
    m("CueTracksCCDCrash", f"{20 * c.loc[('ccd', 'n_tracks'), 'crash_mean']:.1f}")        # stored as min(n,20)/20
    m("CueTracksCCDNormal", f"{20 * c.loc[('ccd', 'n_tracks'), 'normal_mean']:.1f}")
    corr = pd.read_csv(fc).set_index(["config", "cue"]).spearman_on_ccd_normals if fc.exists() else None
    prox = ("n_tracks", "top_area", "top_y2")                              # the three proximity cues
    for test, tag in (("carla", "Carla"), ("nexar", "Nexar"), ("ccd", "CCD")):
        v = [c.loc[(test, k), "auroc_as_crash_score"] for k in prox]
        m("CueMin" + tag, f2(min(v)))
        m("CueMax" + tag, f2(max(v)))
    if corr is not None:
        for cfg in ("E1_sim", "E2_real100"):
            v = [corr[(cfg, k)] for k in prox if (cfg, k) in corr.index]
            if v:
                m("RhoMin" + CFG[cfg], sgn(min(v), 2))
                m("RhoMax" + CFG[cfg], sgn(max(v), 2))
    rows = []
    for cue, label in (("n_tracks", "Number of tracks"), ("top_area", "Area of top track"),
                       ("top_y2", "Bottom edge of top track"), ("max_expansion", "Largest expansion rate")):
        cells = [f2(c.loc[(t, cue), "auroc_as_crash_score"]) for t in ("carla", "nexar", "ccd")]
        for cfg in ("E1_sim", "E2_real100"):
            v = corr.get((cfg, cue)) if corr is not None else None
            cells.append("--" if v is None or pd.isna(v) else sgn(v, 2))
            if v is not None and not pd.isna(v):
                m("Rho" + CFG[cfg] + names[cue], sgn(v, 2))
        rows.append([label] + cells)
    write_table("cues", "Proximity cues (first three rows) and, for contrast, a motion cue kept in E8 (last row). Left: AUROC "
                "of each cue alone as a crash score on the CARLA, Nexar and CCD test sets "
                "($>0.5$: crashes show more of it; scored part of the clip as in the metrics, Nexar: last second). Right: "
                "Spearman correlation of the cue with the seed-averaged score of CARLA-only and real-only (100\\,\\%) "
                "training on CCD's normal clips.", "tab:cues",
                ["Cue", "CARLA", "Nexar", "CCD", "$\\rho$ CARLA only", "$\\rho$ real"], rows, "lccccc", fit=True)


def ccd_quality():
    f = RES / "ccd_quality_summary.csv"
    if f.exists():
        q = pd.read_csv(f).set_index(["subset", "quantity"])
        for subset, tag in (("test_grouped", ""), ("test_grouped_ego", "Ego"), ("test_grouped_other", "Other")):
            for qty, name in (("mb", "Mb"), ("grey", "Grey")):
                a = q.loc[(subset, qty), "auroc_crash_vs_normal"]
                m("CCDQual" + name + "Auc" + tag, f2(max(a, 1 - a)))           # separability, whatever the direction
        r = q.loc[("test_grouped", "mb")]
        m("CCDQualMbCrash", f2(r.crash_median))
        m("CCDQualMbNormal", f2(r.normal_median))
        r = q.loc[("test_grouped", "grey")]
        m("CCDQualGreyCrash", f"{r.crash_median:.0f}")
        m("CCDQualGreyNormal", f"{r.normal_median:.0f}")
    f = RES / "ccd_diagnostics.csv"
    if f.exists():
        for r in pd.read_csv(f).itertuples():
            c = CFG[r.config]
            m(c + "AucProt", f3(r.auroc_protocol))
            m(c + "AucBright", f3(r.auroc_bright_only))
            m(c + "AucMatched", f3(r.auroc_matched_window))
            m("nCCDBrightCrash", f"{r.bright_crash}")
            m("nCCDBrightNormal", f"{r.bright_normal}")
            m("nCCDMatchedFrames", f"{r.matched_window_frames}")


def e6():
    f = RES / "e6_breakdown.csv"
    if not f.exists():
        return
    d = pd.read_csv(f)
    priv = d[d.test == "nexar_test_private"]
    for r in priv.itertuples():                                # private-partition values for the text
        if r.config in ("E1_sim", "E2_real100", "E3_sim+real100") and r.group in ("Highway", "Urban", "Rain", "Clear"):
            m(CFG[r.config] + "EsixPriv" + r.group, f2(r.video_AP))
            m("nEsixPriv" + r.group, f"{int(r.videos)}")
    d = d[d.test == "nexar_test_public"]
    for r in d.itertuples():
        if r.group in ("Highway", "Urban", "Rain", "Clear", "Dark"):
            m("nEsix" + r.group, f"{int(r.videos)}")
    rows = []
    for fac, grp, label in (("daynight", "Normal", "Normal light"), ("daynight", "Dark", "Dark"), ("weather", "Clear", "Clear"),
                            ("weather", "Rain", "Rain"), ("scene", "Urban", "Urban"), ("scene", "Highway", "Highway")):
        g = d[(d.factor == fac) & (d.group == grp)]
        if g.empty:
            continue
        cells = [str(int(g.videos.iloc[0]))]
        for cfg in ("E1_sim", "E2_real100", "E3_sim+real100"):
            r = g[g.config == cfg]
            cells.append(f2(r.video_AP.iloc[0]) if len(r) else "--")
            if len(r):
                m(CFG[cfg] + "Esix" + label.replace(" ", "").title().replace("light", "Light"), f2(r.video_AP.iloc[0]))
        rows.append([label] + cells)
    write_table("e6", "E6: AP on the Nexar public test set by condition, each video scored by its peak $\\hat p_i$ rather "
                "than its last frame (mean over seeds).", "tab:e6",
                ["Condition", "Videos", "CARLA only", "Real 100\\,\\%", "CARLA + real 100\\,\\%"], rows, "lcccc", fit=True)


def figures():
    import make_figures                                       # vector figures drawn from the same results
    make_figures.main()


def main():
    data_numbers()
    mean, sd = runs()
    table_main(mean, sd)
    st = stats()
    table_e4(mean, sd, st)
    calibration()
    e7_outcomes()
    table_e7(mean, sd, st)
    table_e8(mean, sd)
    ccd_types()
    ccd_quality()
    cues()
    e6()
    figures()
    lines = ["% generated by build_paper.py from " + str(RES.relative_to(ROOT)).replace("\\", "/") + " -- do not edit"]
    lines += [f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in sorted(macros.items())]
    (LATEX / "numbers.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{len(macros)} macros, tables: {sorted(p.name for p in TAB.glob('*.tex'))}")


if __name__ == "__main__":
    main()
