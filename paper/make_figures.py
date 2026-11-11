"""Vector figures for the paper (latex/figures/*.pdf) from outputs/<CRASHTWIN_RESULTS> (default results_final).

  fig_transfer.pdf     E1-E3: Nexar public / private mAP and CCD grouped AP against the real-data fraction
  fig_ccdtypes.pdf     CCD grouped test: AUROC of ego and other-vehicle crashes against the real-data fraction
  fig_calibration.pdf  highway car-following CDFs: Accid3nD vs CARLA with TM default and calibrated traffic
Colours follow the validated categorical palette of src/eval/figures_extra.py; mean +/- s.d. over seeds."""
import json
import os
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get("CRASHTWIN_ROOT") or HERE.parents[1])
RES = ROOT / "outputs" / os.environ.get("CRASHTWIN_RESULTS", "results_final")
OUT = HERE / "latex" / "figures"

C_REAL, C_MIX, C_SIM, C_DEFAULT = "#2a78d6", "#eb6834", "#1baf7a", "#8a94a3"
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"
FRACS = (10, 25, 50, 100)
COL, WIDE = 3.45, 7.1                                        # IEEE column and text widths (inches)

plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "STIXGeneral", "DejaVu Serif"],
                     "mathtext.fontset": "stix", "font.size": 8, "axes.labelsize": 8, "xtick.labelsize": 7,
                     "ytick.labelsize": 7, "legend.fontsize": 7, "axes.edgecolor": GRID, "axes.labelcolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK2, "pdf.fonttype": 42})


def style(ax, ylabel="", xlabel=""):
    ax.set_ylabel(ylabel)
    ax.set_xlabel(xlabel)
    ax.grid(axis="y", color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / name, bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)


def fraction_axis(ax):
    ax.set_xscale("log")
    ax.set_xticks(FRACS)
    ax.set_xticklabels([f"{f}%" for f in FRACS])
    ax.minorticks_off()
    ax.set_xlim(8.5, 118)


def line(ax, x, mean, sd, color, label, dash="-"):
    ax.fill_between(x, mean - sd, mean + sd, color=color, alpha=0.15, linewidth=0)
    ax.plot(x, mean, dash, color=color, linewidth=1.5, marker="o", markersize=3.5, label=label,
            markeredgecolor="white", markeredgewidth=0.6)


def fig_transfer():
    f = RES / "all_runs.csv"
    if not f.exists():
        return
    df = pd.read_csv(f)
    g = df.groupby("config")
    mean, sd = g.mean(numeric_only=True), g.std(numeric_only=True)
    ccd = pd.read_csv(ROOT / "outputs" / "processed" / "features" / "ccd_meta.csv")
    chance = ccd[ccd.split_grouped == "test"].label.mean()
    panels = (("nexar_test_public:mAP", "Nexar public: mAP"), ("nexar_test_private:mAP", "Nexar private: mAP"),
              ("ccd_test_grouped:AP", "CCD grouped: AP"))
    fig, axes = plt.subplots(1, 3, figsize=(WIDE, 1.75))
    for ax, (col, ylabel) in zip(axes, panels):
        x = np.array(FRACS, float)
        for prefix, color, label in (("E2_real", C_REAL, "Real only"), ("E3_sim+real", C_MIX, "CARLA + real")):
            cfgs = [f"{prefix}{fr}" for fr in FRACS]
            line(ax, x, mean.loc[cfgs, col].to_numpy(), sd.loc[cfgs, col].fillna(0).to_numpy(), color, label)
        m1, s1 = mean.loc["E1_sim", col], sd.loc["E1_sim", col]
        ax.axhspan(m1 - s1, m1 + s1, color=C_SIM, alpha=0.15, linewidth=0)
        ax.axhline(m1, color=C_SIM, linewidth=1.5, linestyle="--", label="CARLA only")
        if col.startswith("ccd"):
            ax.axhline(chance, color=INK2, linewidth=0.8, linestyle=":", label="Chance")
        fraction_axis(ax)
        style(ax, ylabel, "Real training data")
    fig.legend(*axes[2].get_legend_handles_labels(), loc="upper center", ncol=4, frameon=False, labelcolor=INK2,
               bbox_to_anchor=(0.5, 1.07))
    fig.tight_layout(w_pad=1.2)
    save(fig, "fig_transfer.pdf")


def fig_ccdtypes():
    f = RES / "ccd_ego_analysis.csv"
    if not f.exists():
        return
    d = pd.read_csv(f).set_index("config")
    fig, ax = plt.subplots(figsize=(COL, 2.1))
    x = np.array(FRACS, float)
    for prefix, color, name in (("E2_real", C_REAL, "Real only"), ("E3_sim+real", C_MIX, "CARLA + real")):
        cfgs = [f"{prefix}{fr}" for fr in FRACS]
        for kind, dash, kname in (("ego", "-", "ego crashes"), ("nonego", "--", "other-vehicle crashes")):
            line(ax, x, d.loc[cfgs, f"AUROC_{kind}"].to_numpy(), d.loc[cfgs, f"AUROC_{kind}_sd"].fillna(0).to_numpy(),
                 color, f"{name}, {kname}", dash)
    fraction_axis(ax)
    style(ax, "AUROC (CCD grouped)", "Real training data")
    handles = [Line2D([], [], color=C_REAL, linewidth=1.5), Line2D([], [], color=C_MIX, linewidth=1.5),
               Line2D([], [], color=INK2, linewidth=1.2), Line2D([], [], color=INK2, linewidth=1.2, linestyle="--")]
    fig.legend(handles, ["Real only", "CARLA + real", "Ego crashes", "Other-vehicle crashes"], loc="upper center",
               ncol=4, frameon=False, labelcolor=INK2, fontsize=6.5, handlelength=2.2, columnspacing=1.0,
               bbox_to_anchor=(0.53, 1.06))
    fig.tight_layout()
    save(fig, "fig_ccdtypes.pdf")


def ecdf(ax, v, color, label, dash="-"):
    v = np.sort(v[np.isfinite(v)])
    if len(v):
        ax.plot(v, np.arange(1, len(v) + 1) / len(v), dash, color=color, linewidth=1.5, label=label)


def fig_calibration():
    cal = RES / "calibration"
    if not (cal / "CHOSEN.json").exists():
        return
    ch = json.loads((cal / "CHOSEN.json").read_text())
    s = pd.read_csv(cal / "samples.csv")
    s = s[s.limit_kmh >= ch["highway_kmh_threshold"]]
    real = pd.read_csv(ROOT / "outputs" / "results" / "e5_accid3nd_traffic.csv")
    fig, axes = plt.subplots(1, 3, figsize=(WIDE, 1.8), sharey=True)
    for ax, (q, xlabel, xmax) in zip(axes, (("speed", "Speed (m/s)", 40), ("gap", "Gap to leader (m)", 80),
                                             ("time_headway", "Time headway (s)", 8))):
        ecdf(ax, real[q].to_numpy(float), INK, "Accid3nD (real)")
        ecdf(ax, s[s.setting == "tm_default"][q].to_numpy(float), C_DEFAULT, "CARLA, TM default", "--")
        ecdf(ax, s[s.setting == ch["setting"]][q].to_numpy(float), C_SIM, "CARLA, calibrated")
        ax.set_xlim(0, xmax)
        style(ax, "Cumulative fraction" if q == "speed" else "", xlabel)
    axes[0].legend(frameon=False, loc="lower right", labelcolor=INK2)
    fig.tight_layout(w_pad=1.0)
    save(fig, "fig_calibration.pdf")


def main():
    fig_transfer()
    fig_ccdtypes()
    fig_calibration()
    print("figures:", sorted(p.name for p in OUT.glob("fig_*.pdf")))


if __name__ == "__main__":
    main()
