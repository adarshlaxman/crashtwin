"""Paper figures beyond aggregate.py: traffic calibration (E5/E7), the E7 ablation and the CCD
crash-type analysis. Same visual style and palette as aggregate.py. Each figure is skipped when its
inputs do not exist yet. Writes outputs/<CRASHTWIN_RESULTS>/figures/*.png."""
import json
import os
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(os.environ.get("CRASHTWIN_ROOT") or Path(__file__).resolve().parents[3])   # project folder (contains crashtwin/)
RES = ROOT / "outputs" / os.environ.get("CRASHTWIN_RESULTS", "results")
FIG = RES / "figures"
REAL = ROOT / "outputs" / "results" / "e5_accid3nd_traffic.csv"
C_REAL, C_MIX, C_SIM = "#2a78d6", "#eb6834", "#1baf7a"
C_DEFAULT, C_DARK, C_LIGHT = "#8a94a3", "#1f2a36", "#a8b1bd"
INK, INK2, GRID, SURFACE = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"


def style(ax, title, ylabel="", xlabel=""):
    ax.set_facecolor(SURFACE)
    ax.set_title(title, color=INK, fontsize=11, loc="left")
    ax.set_ylabel(ylabel, color=INK2)
    ax.set_xlabel(xlabel, color=INK2)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(GRID)
    ax.tick_params(colors=INK2)
    ax.set_axisbelow(True)


def save(fig, name):
    FIG.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(FIG / name, dpi=200, facecolor=SURFACE)
    plt.close(fig)
    print("wrote", FIG / name)


def ecdf(ax, x, color, label, dash=False):
    x = np.sort(np.asarray(x)[np.isfinite(x)])
    if len(x):
        ax.plot(x, np.arange(1, len(x) + 1) / len(x), color=color, linewidth=2, linestyle="--" if dash else "-", label=label)


def fig_calibration():
    cal = RES / "calibration"
    if not (cal / "samples.csv").exists() or not (cal / "CHOSEN.json").exists():
        return
    real = pd.read_csv(REAL)
    sim = pd.read_csv(cal / "samples.csv")
    best = json.loads((cal / "CHOSEN.json").read_text())["setting"]
    qs = [("speed", "Speed (m/s)", (0, 40)), ("gap", "Gap to leader (m)", (0, 80)), ("time_headway", "Time headway (s)", (0, 6))]
    fig, axes = plt.subplots(1, 3, figsize=(10.5, 3.3), facecolor=SURFACE)
    for ax, (k, lab, lim) in zip(axes, qs):
        ecdf(ax, real[k].replace(np.inf, np.nan), C_REAL, "Real highway (Accid3nD)")
        ecdf(ax, sim[sim.setting == "tm_default"][k].replace(np.inf, np.nan), C_DEFAULT, "CARLA, TM default", dash=True)
        ecdf(ax, sim[sim.setting == best][k].replace(np.inf, np.nan), C_SIM, "CARLA, calibrated")
        ax.set_xlim(*lim)
        ax.set_ylim(0, 1)
        style(ax, lab, "Cumulative share" if k == "speed" else "")
    axes[0].legend(frameon=False, labelcolor=INK2, fontsize=8, loc="lower right")
    save(fig, "calibration_cdf.png")


def fig_calibration_grid():
    f = RES / "calibration" / "scores.csv"
    if not f.exists():
        return
    sc = pd.read_csv(f, index_col=0)
    g = sc[sc.index != "tm_default"].pivot_table(index="distance_m", columns="speed_diff_pct", values="J")
    g = g[sorted(g.columns, reverse=True)]                     # slower (left) -> faster (right)
    fig, ax = plt.subplots(figsize=(5.6, 3.0), facecolor=SURFACE)
    im = ax.imshow(g.to_numpy(), cmap="Blues_r", aspect="auto")
    ax.set_xticks(range(len(g.columns)))
    ax.set_xticklabels([f"{c:+.0f} %" for c in g.columns])
    ax.set_yticks(range(len(g.index)))
    ax.set_yticklabels([f"{d:g} m" for d in g.index])
    vmin, vmax = np.nanmin(g.to_numpy()), np.nanmax(g.to_numpy())
    for i in range(g.shape[0]):
        for j in range(g.shape[1]):
            v = g.iat[i, j]
            ax.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=8,
                    color="white" if v < vmin + 0.45 * (vmax - vmin) else INK)
    style(ax, "Calibration objective J(θ) (lower = closer to real)", "Following distance d", "Speed difference s (% below limit)")
    ax.grid(False)
    fig.colorbar(im, ax=ax, fraction=0.04)
    save(fig, "calibration_grid.png")


def fig_e7():
    f = RES / "all_runs.csv"
    if not f.exists():
        return
    df = pd.read_csv(f)
    df = df[df.config.str.startswith("E7_")]
    if df.empty:
        return
    tests = [("nexar_test_public:mAP", "Nexar public"), ("nexar_test_private:mAP", "Nexar private"), ("ccd_test_grouped:AP", "CCD (grouped)")]
    fig, axes = plt.subplots(1, 2, figsize=(9.5, 3.4), facecolor=SURFACE, sharey=True)
    for ax, kind, title in zip(axes, ("sim", "sim+real10"), ("CARLA only", "CARLA + 10 % real")):
        x = np.arange(len(tests))
        for off, prof, color, lab in ((-0.18, "default", C_DEFAULT, "TM default traffic"), (0.18, "calibrated", C_SIM, "Calibrated traffic")):
            sub = df[df.config == f"E7_{prof}_{kind}"]
            if sub.empty:
                continue
            m = [sub[c].mean() for c, _ in tests]
            s = [sub[c].std() for c, _ in tests]
            ax.bar(x + off, m, width=0.34, color=color, yerr=s, capsize=3, label=lab, edgecolor=SURFACE, linewidth=2,
                   error_kw={"ecolor": INK2, "elinewidth": 1})
            for xi, mi, si in zip(x + off, m, s):
                ax.text(xi, mi + (0 if np.isnan(si) else si) + 0.02, f"{mi:.2f}", ha="center", fontsize=8, color=INK2)
        ax.set_xticks(x)
        ax.set_xticklabels([t for _, t in tests])
        ax.set_ylim(0, 1.12)
        style(ax, f"E7: {title}", "AP / mAP" if kind == "sim" else "")
    axes[0].legend(frameon=False, labelcolor=INK2, fontsize=8, loc="upper left", ncol=2)
    save(fig, "e7_traffic_calibration.png")


def fig_ccd_ego():
    f = RES / "ccd_ego_analysis.csv"
    if not f.exists():
        return
    d = pd.read_csv(f).set_index("config")
    order = [c for c in ("E1_sim", "E2_real10", "E3_sim+real10", "E2_real100", "E3_sim+real100") if c in d.index]
    names = {"E1_sim": "CARLA only", "E2_real10": "Real 10 %", "E3_sim+real10": "CARLA + real 10 %",
             "E2_real100": "Real 100 %", "E3_sim+real100": "CARLA + real 100 %"}
    x = np.arange(len(order))
    fig, ax = plt.subplots(figsize=(7.5, 3.4), facecolor=SURFACE)
    for off, k, color, lab in ((-0.18, "ego", C_DARK, "Crashes of the dashcam car"), (0.18, "nonego", C_LIGHT, "Crashes between other vehicles")):
        m = d.loc[order, f"AUROC_{k}"].to_numpy()
        s = d.loc[order, f"AUROC_{k}_sd"].to_numpy()
        ax.bar(x + off, m, width=0.34, color=color, yerr=s, capsize=3, label=lab, edgecolor=SURFACE, linewidth=2,
               error_kw={"ecolor": INK2, "elinewidth": 1})
        for xi, mi, si in zip(x + off, m, s):
            ax.text(xi, mi + (0 if np.isnan(si) else si) + 0.02, f"{mi:.2f}", ha="center", fontsize=8, color=INK2)
    ax.axhline(0.5, color=INK2, linewidth=1, linestyle=":")
    ax.text(0.5, 0.51, "chance", color=INK2, fontsize=8, ha="center", va="bottom")
    ax.set_xticks(x)
    ax.set_xticklabels([names[c] for c in order], fontsize=9)
    ax.set_ylim(0, 1.15)
    style(ax, "CCD test: AUROC by crash type", "AUROC")
    ax.legend(frameon=False, labelcolor=INK2, fontsize=8, loc="upper left", ncol=2)
    save(fig, "ccd_crash_type.png")


if __name__ == "__main__":
    fig_calibration()
    fig_calibration_grid()
    fig_e7()
    fig_ccd_ego()
