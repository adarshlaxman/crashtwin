"""Collect every number the MetriCrash results deck shows, straight from the final result files.

No result is typed by hand: build_deck.js only formats what this script writes to deck_data.json.
Values are rounded here to the precision the deck shows them with, so every number on a slide can be
found in deck_data.json.

Reads (never writes) these files under the project folder (CRASHTWIN_ROOT, default C:\\CARLA_Project):
  outputs/results_final2/     all_runs.csv (5 seeds: mean, s.d.), stats_tests.csv (Holm-adjusted p),
                              ccd_ego_analysis.csv, ccd_ego_paired.csv, cue_analysis.csv, cue_model_corr.csv,
                              ccd_quality_summary.csv, e5_traffic_comparison_default.csv,
                              e5_carla_traffic_{default,calibrated,rerun}.csv, calibration/CHOSEN.json + scores.csv
  outputs/processed/features/ sim_full_v2_meta.csv, ccd_meta.csv, nexar_meta.csv, ccd.npz (data counts, splits)
  outputs/sim_v2/             full_*, calibrated_* and rerun_* run folders (slot conditions, yields)
  outputs/splits_e7/summary.json, outputs/splits_e7c/summary.json (the latter once E7c is built)
The E7c re-simulation control is shown as soon as stats_tests.csv has rows whose A starts with "E7c_".

  python make_data.py [--results <dir>] [--out deck_data.json]"""
import argparse
import json
import os
import re
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent


def project_root():
    if os.environ.get("CRASHTWIN_ROOT"):
        return Path(os.environ["CRASHTWIN_ROOT"])
    for p in HERE.parents:                       # deck_src inside the repo: <root>/crashtwin/docs/deck_src
        if (p / "outputs").is_dir() and (p / "crashtwin").is_dir():
            return p
    return Path(r"C:\CARLA_Project")


ROOT = project_root()
OUT = ROOT / "outputs"
FEAT = OUT / "processed" / "features"
SIM_CACHE = os.environ.get("CRASHTWIN_SIM_CACHE", "sim_full_v2")
DECK_DATE = "11 November 2026"                   # date printed on the slides (not a result)
FRACTIONS = [10, 25, 50, 100]
REAL_TESTS = ["nexar_test_public", "nexar_test_private", "ccd_test_grouped"]


def rnd(x, nd=3):
    """Round to the precision shown on the slides; None for missing values."""
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return None
    return round(float(x), nd)


# ---------------------------------------------------------------- training runs (mean, s.d. over seeds)
METRICS = {"nexar_pub": ("nexar_test_public:mAP", 3), "nexar_priv": ("nexar_test_private:mAP", 3),
           "ccd": ("ccd_test_grouped:AP", 3), "sim_fam": ("sim_test_familiar:AP", 3),
           "sim_t05": ("sim_test_t05:AP", 3), "warn": ("ccd_test_grouped:tta_s", 2),
           "fa": ("ccd_test_grouped:fa_per_min", 2)}


def runs(res):
    df = pd.read_csv(res / "all_runs.csv")
    cfg = {}
    for c, g in df.groupby("config"):
        cfg[c] = {"n": int(len(g))}
        for k, (col, nd) in METRICS.items():
            if col in g and g[col].notna().any():
                cfg[c][k] = [rnd(g[col].mean(), nd), rnd(g[col].std(), nd)]   # pandas std: ddof=1, as the paper
    return df, cfg


# ---------------------------------------------------------------- paired tests (Holm within family)
def stats(res):
    st = pd.read_csv(res / "stats_tests.csv")
    out = {}
    for r in st.itertuples():
        out[f"{r.A}|{r.B}|{r.test}"] = {
            "family": r.family, "videos": int(r.videos), "ap_a": rnd(r.AP_A), "ap_b": rnd(r.AP_B),
            "delta": rnd(r.delta), "lo": rnd(r.CI95_low), "hi": rnd(r.CI95_high), "p_holm": rnd(r.p_holm),
            "sig": bool(r.p_holm < 0.05)}
    return st, out


def summarise(rows):
    """Significant count, range of deltas and largest Holm p of a group of comparisons."""
    rows = [r for r in rows if r is not None]
    if not rows:
        return {"n": 0, "n_sig": 0}
    d = [r["delta"] for r in rows]
    return {"n": len(rows), "n_sig": sum(r["sig"] for r in rows), "delta_min": min(d), "delta_max": max(d),
            "p_max": max(r["p_holm"] for r in rows), "all_sig": all(r["sig"] for r in rows)}


# ---------------------------------------------------------------- data sets
def sim_data():
    meta = pd.read_csv(FEAT / f"{SIM_CACHE}_meta.csv")
    full = sorted((OUT / "sim_v2").glob("full_*"))[-1]
    idx = pd.read_csv(full / "index.csv")
    slots = json.loads((full / "run_config.json").read_text())["slots"] if (full / "run_config.json").exists() else []
    relabel = meta.outcome != meta.intended_outcome
    nm = meta[meta.intended_outcome == "near_miss"]
    held = sorted(meta[meta.heldout_town.astype(bool)].town.str.replace("_Opt", "", regex=False).unique())
    oc, sp = meta.outcome.value_counts(), meta.split.value_counts()
    n_cam = int(np.load(FEAT / "ccd.npz")["X"].shape[-1])          # camera features per frame (CARLA = real)
    return {
        "run": full.name, "slots": len(slots), "written": int(len(idx)), "usable": int(len(meta)),
        "outcomes": {k: int(oc.get(k, 0)) for k in ("crash", "near_miss", "normal")},
        "positives": int(meta.label.sum()),
        "split": {k: int(sp.get(k, 0)) for k in ("train", "val", "test_familiar", "test_t05")},
        "relabel": int(relabel.sum()), "relabel_pct": int(round(100 * relabel.mean())),
        "intended_near_miss": int(len(nm)), "near_miss_to_crash": int((nm.outcome == "crash").sum()),
        "families": int(meta.family.nunique()), "towns": int(meta.town.nunique()),
        "heldout_town": ", ".join(held), "weathers": int(meta.weather_condition.nunique()),
        "densities": int(meta.traffic_density.nunique()), "camera_features": n_cam}


def ccd_data():
    ccd = pd.read_csv(FEAT / "ccd_meta.csv")
    t = ccd[ccd.split_grouped == "test"]
    out = {"crash": int((ccd.label == 1).sum()), "normal": int((ccd.label == 0).sum()),
           "clip_s": rnd(ccd.n_frames.median() / ccd.fps.median(), 1), "fps": rnd(ccd.fps.median(), 1),
           "test": int(len(t)), "test_crash": int(t.label.sum()), "test_normal": int((t.label == 0).sum()),
           "pos_pct": int(round(100 * t.label.mean())), "chance": rnd(t.label.mean(), 2),
           "test_ego": int((t.label.eq(1) & t.ego_involved.astype(str).eq("True")).sum()),
           "test_other": int((t.label.eq(1) & t.ego_involved.astype(str).eq("False")).sum())}
    share = ccd.split_grouped.value_counts(normalize=True)
    out["split_pct"] = [int(round(100 * share.get(k, 0))) for k in ("train", "val", "test")]
    for label, name in ((1, "crash"), (0, "normal")):          # source videos the official split shares
        g = ccd[ccd.label == label].groupby("source_group").official_partition.nunique()
        out[f"{name}_sources"] = int(len(g))
        out[f"{name}_sources_shared"] = int((g > 1).sum())
    span = ccd.groupby("source_group").split_grouped.nunique()
    out["sources"] = int(len(span))
    out["sources_spanning_grouped"] = int((span > 1).sum())     # 0 = no source video on two sides of our split
    return out


def nexar_data():
    nx = pd.read_csv(FEAT / "nexar_meta.csv")
    part = nx.official_partition.value_counts()
    train = int(part.get("train", 0))
    return {"train": train, "public": int(part.get("test-public", 0)), "private": int(part.get("test-private", 0)),
            "val_pct": int(round(100 * (nx.split == "val").sum() / train))}


# ---------------------------------------------------------------- analyses
def cue_data(res):
    c = pd.read_csv(res / "cue_analysis.csv").set_index(["test", "cue"])
    corr = pd.read_csv(res / "cue_model_corr.csv").set_index(["config", "cue"]).spearman_on_ccd_normals
    cues = ["n_tracks", "top_area", "top_y2", "max_expansion"]
    prox = ["n_tracks", "top_area", "top_y2"]
    out = {"auroc": {k: {t: rnd(c.loc[(t, k), "auroc_as_crash_score"], 2) for t in ("carla", "nexar", "ccd")} for k in cues},
           "rho": {cfg: {k: rnd(corr.get((cfg, k)), 2) for k in cues} for cfg in ("E1_sim", "E2_real100")},
           "ccd_tracks_crash": rnd(20 * c.loc[("ccd", "n_tracks"), "crash_mean"], 1),     # stored as min(n,20)/20
           "ccd_tracks_normal": rnd(20 * c.loc[("ccd", "n_tracks"), "normal_mean"], 1)}
    for t in ("carla", "nexar", "ccd"):
        v = [out["auroc"][k][t] for k in prox]
        out[f"prox_{t}_min"], out[f"prox_{t}_max"] = min(v), max(v)
    for cfg in ("E1_sim", "E2_real100"):
        v = [out["rho"][cfg][k] for k in prox]
        out[f"rho_{cfg}_min"], out[f"rho_{cfg}_max"] = min(v), max(v)
    return out


def crash_type_data(res):
    d = pd.read_csv(res / "ccd_ego_analysis.csv").set_index("config")
    out = {"cfg": {}}
    for cfg in ("E1_sim", "E2_real10", "E3_sim+real10", "E2_real100", "E3_sim+real100"):
        if cfg in d.index:
            r = d.loc[cfg]
            out["cfg"][cfg] = {"ego": [rnd(r.AUROC_ego), rnd(r.AUROC_ego_sd)], "other": [rnd(r.AUROC_nonego), rnd(r.AUROC_nonego_sd)],
                               "gap": rnd(r.delta_AUROC), "gap_lo": rnd(r.delta_CI95_low), "gap_hi": rnd(r.delta_CI95_high)}
    pr = pd.read_csv(res / "ccd_ego_paired.csv")
    out["paired"] = {f"{int(r.fraction)}|{r.quantity}": {"delta": rnd(r.delta), "lo": rnd(r.CI95_low), "hi": rnd(r.CI95_high),
                                                         "p_holm": rnd(r.p_holm), "sig": bool(r.p_holm < 0.05)}
                     for r in pr.itertuples()}
    out["n_paired"] = int(len(pr))
    out["gap_sig_any"] = bool((pr[pr.quantity == "gap"].p_holm < 0.05).any())
    return out


def ccd_quality_data(res):
    q = pd.read_csv(res / "ccd_quality_summary.csv").set_index(["subset", "quantity"])
    sep = lambda a: rnd(max(a, 1 - a), 2)                      # separability, whatever the direction
    return {"mb_auc": sep(q.loc[("test_grouped", "mb"), "auroc_crash_vs_normal"]),
            "grey_auc": sep(q.loc[("test_grouped", "grey"), "auroc_crash_vs_normal"]),
            "mb_auc_ego": sep(q.loc[("test_grouped_ego", "mb"), "auroc_crash_vs_normal"]),
            "mb_auc_other": sep(q.loc[("test_grouped_other", "mb"), "auroc_crash_vs_normal"]),
            "mb_crash": rnd(q.loc[("test_grouped", "mb"), "crash_median"], 2),
            "mb_normal": rnd(q.loc[("test_grouped", "mb"), "normal_median"], 2),
            "grey_crash": int(round(q.loc[("test_grouped", "grey"), "crash_median"])),
            "grey_normal": int(round(q.loc[("test_grouped", "grey"), "normal_median"]))}


def calibration_data(res):
    cal = res / "calibration"
    ch = json.loads((cal / "CHOSEN.json").read_text())
    sc = pd.read_csv(cal / "scores.csv", index_col=0)
    gridcsv = pd.read_csv(cal / "grid.csv")
    grid = sc.drop(index="tm_default", errors="ignore")
    real = pd.read_csv(res / "e5_traffic_comparison_default.csv").set_index(["carla_subset", "quantity"])
    out = {"setting": ch["setting"], "speed_diff": rnd(ch["global_speed_difference_pct"], 1),
           "distance": rnd(ch["global_distance_m"], 1), "J": rnd(ch["J"], 2), "J_default": rnd(ch["J_tm_default"], 2),
           "J_max": rnd(grid.J.max(), 2), "n_settings": int(len(grid)), "repeats": int(gridcsv.rep.max() + 1),
           "headway_min": rnd(grid.median_time_headway.min(), 2), "headway_max": rnd(grid.median_time_headway.max(), 2),
           "speed_diffs": sorted({rnd(v, 1) for v in grid.speed_diff_pct}, reverse=True),
           "distances": sorted({rnd(v, 1) for v in grid.distance_m}),
           "grid": [{"speed_diff": rnd(r.speed_diff_pct, 1), "distance": rnd(r.distance_m, 1), "J": rnd(r.J, 2)}
                    for r in grid.itertuples()],
           "real": {q: rnd(real.loc[("highway", q), "real_median"], 2) for q in ("speed", "gap", "time_headway")},
           "real_n": int(real.loc[("highway", "speed"), "real_n"])}
    for key, name in (("tm_default", "probe_default"), (ch["setting"], "probe_best")):
        r = sc.loc[key]
        out[name] = {"speed": rnd(r.median_speed, 2), "gap": rnd(r.median_gap, 2), "time_headway": rnd(r.median_time_headway, 2),
                     "J": rnd(r.J, 2)}
    return out


def clip_traffic(res):
    """Car-following medians in the E7 normal clips, on the slots present in every run (as build_paper.py)."""
    files = {t: res / f"e5_carla_traffic_{t}.csv" for t in ("default", "calibrated", "rerun")}
    files = {t: p for t, p in files.items() if p.exists()}
    if not {"default", "calibrated"} <= set(files):
        return None
    runs_ = {}
    for tag, p in files.items():
        d = pd.read_csv(p)
        d["slot"] = d["clip"].str.split("_", n=3).str[3].str.replace(r"_a\d+$", "", regex=True)
        runs_[tag] = d
    common = set.intersection(*(set(d.slot) for d in runs_.values()))
    out = {"slots": len(common), "runs": sorted(runs_)}
    for tag, d in runs_.items():
        d = d[d.slot.isin(common)]
        out[tag] = {q: rnd(d[q].replace(np.inf, np.nan).median(), 2) for q in ("speed", "gap", "time_headway")}
        out[tag]["samples"] = int(len(d))
    return out


def matched_run(prefix):
    """Newest regeneration whose slot conditions were copied from the full run (run_config args.match_run)."""
    for d in sorted((OUT / "sim_v2").glob(f"{prefix}_*"), reverse=True):
        cfg = d / "run_config.json"
        if cfg.exists() and json.loads(cfg.read_text())["args"].get("match_run"):
            return d
    return None


def conditions_match(run):
    """How many regenerated slots have the same town, weather and density as in the full run."""
    full = sorted((OUT / "sim_v2").glob("full_*"))[-1]
    fi = pd.read_csv(full / "index.csv").drop_duplicates("slot_id").set_index("slot_id")
    slots = json.loads((run / "run_config.json").read_text())["slots"]
    same = sum(1 for s in slots if s["slot_id"] in fi.index and
               (fi.loc[s["slot_id"], "town"], fi.loc[s["slot_id"], "weather_condition"], fi.loc[s["slot_id"], "traffic_density"])
               == (s["town"], s["weather"], s["density"]))
    return {"same": same, "slots": len(slots)}


def run_yield(run):
    idx = pd.read_csv(run / "index.csv") if (run / "index.csv").exists() else pd.DataFrame(columns=["outcome"])
    slots = json.loads((run / "run_config.json").read_text())["slots"]
    return {"run": run.name, "slots": len(slots), "written": int(len(idx)), "normal": int((idx.outcome == "normal").sum()),
            "conflict": int(idx.outcome.isin(["crash", "near_miss"]).sum()), "invalid": int((idx.outcome == "invalid").sum())}


def e7_data(cfg, st):
    s = json.loads((OUT / "splits_e7" / "summary.json").read_text())
    cal = matched_run("calibrated")
    out = {"slots": s["matched_slots"], "positives": s["positives"], "regen": run_yield(cal),
           "conditions": conditions_match(cal), "cmp": {}}
    for kind in ("sim", "sim+real10"):
        for t in REAL_TESTS:
            out["cmp"][f"{kind}|{t}"] = st.get(f"E7_calibrated_{kind}|E7_default_{kind}|{t}")
    out["sig"] = summarise(list(out["cmp"].values()))
    return out


def e7c_data(st_df, st):
    rows = st_df[st_df.A.astype(str).str.startswith("E7c_")]
    out = {"available": bool(len(rows)), "n_rows": int(len(rows))}
    rr = None
    for d in sorted((OUT / "sim_v2").glob("rerun_*"), reverse=True):     # as final_run2.rerun_run()
        if (d / "run_config.json").exists():
            rr = d
            break
    if rr is not None and (rr / "index.csv").exists():
        out["rerun"] = run_yield(rr)
        out["rerun_conditions"] = conditions_match(rr)
    summ = OUT / "splits_e7c" / "summary.json"
    if summ.exists():
        out["slots"] = json.loads(summ.read_text())["matched_slots"]
    if not out["available"]:
        return out
    pairs = {"cal_def": ("calibrated", "default"), "rer_def": ("rerun", "default"), "cal_rer": ("calibrated", "rerun")}
    out["cmp"] = {}
    for key, (a, b) in pairs.items():
        for kind in ("sim", "sim+real10"):
            for t in REAL_TESTS:
                out["cmp"][f"{key}|{kind}|{t}"] = st.get(f"E7c_{a}_{kind}|E7c_{b}_{kind}|{t}")
        out[f"sig_{key}"] = summarise([out["cmp"][f"{key}|{k}|{t}"] for k in ("sim", "sim+real10") for t in REAL_TESTS])
        for bench, tests in (("nexar", REAL_TESTS[:2]), ("ccd", REAL_TESTS[2:])):
            out[f"sig_{key}_{bench}"] = summarise([out["cmp"][f"{key}|{k}|{t}"] for k in ("sim", "sim+real10") for t in tests])
    return out


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default=os.environ.get("CRASHTWIN_RESULTS", "results_final2"),
                    help="results folder name under outputs/, or a path")
    ap.add_argument("--out", default=str(HERE / "deck_data.json"))
    a = ap.parse_args()
    res = Path(a.results) if Path(a.results).is_absolute() else OUT / a.results

    df, cfg = runs(res)
    st_df, st = stats(res)
    get = lambda a_, b_, t: st.get(f"{a_}|{b_}|{t}")
    d = {"meta": {"root": str(ROOT), "results": str(res), "generated": datetime.now().isoformat(timespec="seconds"),
                  "deck_date": DECK_DATE, "fractions": FRACTIONS},
         "seeds": int(df.groupby("config").size().min()), "n_runs": int(len(df)), "n_configs": int(df.config.nunique()),
         "cfg": cfg, "stats": st, "n_tests": int(len(st_df)),
         "ci_level": int(re.search(r"CI(\d+)_low", " ".join(st_df.columns)).group(1))}   # from the CI95_low column

    # E1-E3 transfer and the effect of adding CARLA
    d["effect"] = {f"{f}|{t}": get(f"E3_sim+real{f}", f"E2_real{f}", t) for f in FRACTIONS for t in REAL_TESTS}
    d["e1_vs_e2_10"] = {t: get("E1_sim", "E2_real10", t) for t in REAL_TESTS}
    d["effect_sig"] = {t: summarise([d["effect"][f"{f}|{t}"] for f in FRACTIONS]) for t in REAL_TESTS}
    d["effect_sig"]["nexar"] = summarise([d["effect"][f"{f}|{t}"] for f in FRACTIONS for t in REAL_TESTS[:2]])

    # E4 sensors (CARLA tests) and E8 cue removal
    d["e4"] = {k: get(f"E4_cam+{k}", "E1_sim", "sim_test_t05") for k in ("radar", "lidar", "depth", "all")}
    d["e4_single_min"] = min(d["e4"][k]["delta"] for k in ("radar", "lidar", "depth"))
    d["e4_single_max"] = max(d["e4"][k]["delta"] for k in ("radar", "lidar", "depth"))
    d["e4_sig"] = summarise([get(f"E4_cam+{k}", "E1_sim", t) for k in ("radar", "lidar", "depth", "all")
                             for t in ("sim_test_t05", "sim_test_familiar")])
    d["e8"] = {f"{a_}|{t}": get(a_, b_, t) for a_, b_ in (("E8_sim_noprox", "E1_sim"), ("E8_real100_noprox", "E2_real100"))
               for t in REAL_TESTS}
    d["e8_sig"] = summarise(list(d["e8"].values()))

    d["sim"] = sim_data()
    d["ccd"] = ccd_data()
    d["nexar"] = nexar_data()
    d["cues"] = cue_data(res)
    d["crash_types"] = crash_type_data(res)
    d["ccd_quality"] = ccd_quality_data(res)
    d["calibration"] = calibration_data(res)
    d["clip_traffic"] = clip_traffic(res)
    d["e7"] = e7_data(cfg, st)
    d["e7c"] = e7c_data(st_df, st)
    conf = [p for p in sorted((OUT / "sim_v2").glob("calibrated_*"))
            if (p / "run_config.json").exists() and not json.loads((p / "run_config.json").read_text())["args"].get("match_run")]
    d["e7_confounded"] = conditions_match(conf[0]) if conf else None      # the first, confounded E7 regeneration
    d["auroc_chance"] = 0.5
    d["n_tests_total"] = d["n_tests"] + d["crash_types"]["n_paired"]

    Path(a.out).write_text(json.dumps(d, indent=1), encoding="utf-8")
    print(f"wrote {a.out}: {d['n_runs']} runs, {d['n_configs']} configs, {d['seeds']} seeds, "
          f"{d['n_tests']} paired tests, E7c control {'AVAILABLE' if d['e7c']['available'] else 'pending'}")


if __name__ == "__main__":
    main()
