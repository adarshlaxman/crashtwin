"""E7 step 1: calibrate CARLA's Traffic Manager to real highway car-following (Accid3nD).

For every setting theta = (s, d), with s = global speed difference (% below each road's speed limit;
negative = faster than the limit) and d = global following distance (m), background traffic is
spawned on Town04_Opt (no sensors, no rendering), allowed to settle, and every vehicle is sampled at
1 Hz. Same-lane leader/follower pairs on highway lanes (speed limit >= HIGHWAY_KMH) give the
distributions of speed v, bumper gap g, time headway h = g / v and predicted TTC, computed with the
SAME functions as E5 (e5_kinematics.py). Each setting is scored against Accid3nD by

    J(theta) = sum_{k in {v, g, h}} W1(P_k^real, P_k^theta) / IQR(P_k^real)

(W1 = Wasserstein-1 distance; IQR scaling makes the three units comparable); theta* = argmin J,
averaged over repeats. Outputs: outputs/<results>/calibration/{grid.csv, samples.csv, CHOSEN.json}.

  python traffic_calibration.py probe      (needs the CARLA server; do not run during generation)
  python traffic_calibration.py choose     (scores the probe and writes CHOSEN.json)"""
import argparse
import json
import os
import random
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import wasserstein_distance

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "generator"))
from e5_kinematics import following_pairs, traffic_rows  # noqa: E402

ROOT = Path(os.environ.get("CRASHTWIN_ROOT") or HERE.parents[2])   # project folder (contains crashtwin/)
RES = ROOT / "outputs" / os.environ.get("CRASHTWIN_RESULTS", "results_final")
OUT = RES / "calibration"
REAL = ROOT / "outputs" / "results" / "e5_accid3nd_traffic.csv"
TOWN = "Town04_Opt"
HIGHWAY_KMH = 70.0
SPEED_DIFFS = [30.0, 15.0, 0.0, -15.0, -30.0]      # % below the limit (TM default is 30)
DISTANCES = [1.0, 2.5, 5.0]                      # m
REPEATS = 2
N_VEHICLES = 150
WARMUP_TICKS, RECORD_TICKS, SAMPLE_EVERY = 400, 900, 10   # 40 s settle, 90 s at 1 Hz (dt = 0.1 s)
QUANTITIES = ["speed", "gap", "time_headway"]


def snapshot(world):
    recs = []
    for v in world.get_actors().filter("vehicle.*"):
        tr, vel, ext = v.get_transform(), v.get_velocity(), v.bounding_box.extent
        recs.append({"x": tr.location.x, "y": tr.location.y, "yaw": tr.rotation.yaw, "ex": ext.x, "ey": ext.y,
                     "vx": vel.x, "vy": vel.y, "speed": float(np.hypot(vel.x, vel.y)),
                     "limit_kmh": float(v.get_speed_limit())})
    return pd.DataFrame(recs)


def run_setting(sw, theta, seed):
    """Spawn traffic with theta, settle, record; returns car-following rows on highway lanes."""
    import carla  # noqa: F401  (imported here so `choose` works without the CARLA client)
    sw.traffic = theta
    sw.apply_traffic()
    rng = random.Random(seed)
    mix = sw.matrix["background_vehicle_mix"]
    kinds, weights = list(mix), [mix[k] for k in mix]
    sps = sw.map.get_spawn_points()
    rng.shuffle(sps)
    n = 0
    for sp in sps:
        if n >= N_VEHICLES:
            break
        kind = rng.choices(kinds, weights)[0]
        if kind == "bicycle":
            continue
        pool = sw.bps.get(kind) or sw.bps["car"]
        if sw.spawn(rng.choice(pool), sp, "background", autopilot=True) is not None:
            n += 1
    for _ in range(WARMUP_TICKS):
        sw.world.tick()
    rows = []
    for t in range(RECORD_TICKS):
        sw.world.tick()
        if t % SAMPLE_EVERY:
            continue
        g = snapshot(sw.world)
        for f, lead in following_pairs(g):              # all pairs; highway lanes are selected in `choose`
            rows.append(traffic_rows(f, lead, "carla_probe", "highway") | {"t": t // SAMPLE_EVERY,
                                                                        "limit_kmh": f["limit_kmh"]})
    sw.cleanup()
    for _ in range(20):
        sw.world.tick()
    return rows, n


def probe(a):
    import yaml
    from world import SimWorld, connect_or_start_carla
    cfg = ROOT / "crashtwin" / "configs"
    matrix = yaml.safe_load((cfg / "scenario_matrix.yaml").read_text())
    sensors = yaml.safe_load((cfg / "sensors.yaml").read_text())
    weather = yaml.safe_load((cfg / "weather.yaml").read_text())
    OUT.mkdir(parents=True, exist_ok=True)
    grid_csv, samples_csv = OUT / "grid.csv", OUT / "samples.csv"
    done = set()
    if grid_csv.exists():                          # resumable: finished settings are skipped
        done = {(r.setting, int(r.rep)) for r in pd.read_csv(grid_csv).itertuples()}
    client = connect_or_start_carla()
    client.set_timeout(60.0)
    sw = SimWorld(client, a.tm_port, sensors, weather, matrix)
    sw.load_town(TOWN)
    s = sw.world.get_settings()
    s.no_rendering_mode = True
    sw.world.apply_settings(s)
    settings = [("tm_default", {})] + [(f"s{sd:+.0f}_d{d:g}", {"global_speed_difference_pct": sd, "global_distance_m": d})
                                       for sd in SPEED_DIFFS for d in DISTANCES]
    try:
        for name, theta in settings:
            for rep in range(REPEATS):
                if (name, rep) in done:
                    continue
                t0 = time.time()
                if name == "tm_default" and rep == 0 and len(done) == 0:
                    pass                               # TM still has its defaults: nothing set yet
                elif name == "tm_default":
                    continue                           # defaults can't be restored once changed: one repeat only
                rows, n = run_setting(sw, theta, seed=1000 * rep + 7)
                df = pd.DataFrame(rows).assign(setting=name, rep=rep)
                df.to_csv(samples_csv, mode="a", header=not samples_csv.exists(), index=False)
                rec = {"setting": name, "rep": rep, "speed_diff_pct": theta.get("global_speed_difference_pct"),
                       "distance_m": theta.get("global_distance_m"), "vehicles": n, "pairs": len(df),
                       "wall_s": round(time.time() - t0, 1)}
                pd.DataFrame([rec]).to_csv(grid_csv, mode="a", header=not grid_csv.exists(), index=False)
                print(rec, flush=True)
    finally:
        sw.release_sync()


def choose(a):
    real = pd.read_csv(REAL)
    sim = pd.read_csv(OUT / "samples.csv")
    # highway lanes: speed limit >= HIGHWAY_KMH; if the town posts lower limits, use its highest limit
    thr = HIGHWAY_KMH if (sim.limit_kmh >= HIGHWAY_KMH).mean() > 0.05 else float(sim.limit_kmh.max())
    print("speed limits seen (km/h):", sim.limit_kmh.round().value_counts().sort_index().to_dict(), "-> threshold", thr)
    sim = sim[sim.limit_kmh >= thr]
    grid = pd.read_csv(OUT / "grid.csv")
    iqr = {k: float(np.subtract(*np.nanpercentile(real[k].replace(np.inf, np.nan).dropna(), [75, 25])))
           for k in QUANTITIES}
    rows = []
    for (name, rep), g in sim.groupby(["setting", "rep"]):
        r = {"setting": name, "rep": rep, "pairs": len(g)}
        J = 0.0
        for k in QUANTITIES:
            a_ = real[k].replace(np.inf, np.nan).dropna()
            b_ = g[k].replace(np.inf, np.nan).dropna()
            w = wasserstein_distance(a_, b_) if len(b_) >= 30 else np.nan
            r[f"W1_{k}"], r[f"median_{k}"] = w, float(b_.median()) if len(b_) else np.nan
            J += w / iqr[k]
        r["J"] = J
        rows.append(r)
    sc = pd.DataFrame(rows).merge(grid[["setting", "rep", "speed_diff_pct", "distance_m"]], on=["setting", "rep"])
    agg = sc.groupby("setting").agg(J=("J", "mean"), J_sd=("J", "std"), pairs=("pairs", "sum"),
                                    speed_diff_pct=("speed_diff_pct", "first"), distance_m=("distance_m", "first"),
                                    **{f"median_{k}": (f"median_{k}", "mean") for k in QUANTITIES}).sort_values("J")
    agg.to_csv(OUT / "scores.csv")
    best = agg[agg.index != "tm_default"].iloc[0]
    chosen = {"setting": best.name, "global_speed_difference_pct": float(best.speed_diff_pct),
              "global_distance_m": float(best.distance_m), "J": float(best.J),
              "J_tm_default": float(agg.loc["tm_default", "J"]) if "tm_default" in agg.index else None,
              "real_medians": {k: float(real[k].replace(np.inf, np.nan).median()) for k in QUANTITIES},
              "real_iqr": iqr, "highway_kmh_threshold": thr, "town": TOWN}
    (OUT / "CHOSEN.json").write_text(json.dumps(chosen, indent=2))
    print(agg.round(3).to_string())
    print(json.dumps(chosen, indent=2))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=["probe", "choose"])
    p.add_argument("--tm-port", type=int, default=8010)
    a = p.parse_args()
    {"probe": probe, "choose": choose}[a.cmd](a)
