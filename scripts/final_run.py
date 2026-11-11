"""Finish CrashTwin (2026-11-11): one detached, resumable chain for everything after the 260-slot
completion of the full run. Every stage writes outputs/results_final/_stages/<stage>.done and is
skipped when re-run, so after any interruption simply launch it again.

  lane CARLA : wait generator -> traffic calibration probe -> choose theta* -> set profile
               -> generate 400 calibrated normal clips (matched slots, E7)
  lane GPU   : wait generator + E2 job -> track new full-run clips -> cache sim_full_v2
               -> train all 13 configurations x 5 seeds (outputs/experiments_final)
  then       : track calibrated clips -> E7 caches -> E7 training (4 configs x 5 seeds)
               -> E5 (default + calibrated) -> aggregate -> E6 -> CCD crash types -> statistics -> figures

  python crashtwin/scripts/final_run.py launch | run | status"""
import json
import os
import subprocess
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(os.environ.get("CRASHTWIN_ROOT") or Path(__file__).resolve().parents[2])   # project folder (contains crashtwin/)
PY = sys.executable
SRC = ROOT / "crashtwin" / "src"
LOGS = ROOT / "outputs" / "logs"
SIM = ROOT / "outputs" / "sim_v2"
RESULTS = ROOT / "outputs" / "results_final"
STAGES = RESULTS / "_stages"
PROFILES = ROOT / "crashtwin" / "configs" / "traffic_profiles.yaml"
ENV = dict(os.environ, CRASHTWIN_EXP="experiments_final", CRASHTWIN_RESULTS="results_final",
           CRASHTWIN_SIM_CACHE="sim_full_v2", CRASHTWIN_SEEDS="0,1,2,3,4", PYTHONIOENCODING="utf-8")
CALIB_SLOTS = "R1_car_following=150,R3_lane_change=150,R2_junction_approach=50,R4_vru_nearby=50"
SEEDS = range(5)
E7 = [("E7_default_sim", ["sim:train"], ["sim:val"], "sim_e7_default"),
      ("E7_calibrated_sim", ["sim:train"], ["sim:val"], "sim_e7_calibrated"),
      ("E7_default_sim+real10", ["sim:train", "ccd:train@0.1", "nexar:train@0.1"], ["ccd:val", "nexar:val"], "sim_e7_default"),
      ("E7_calibrated_sim+real10", ["sim:train", "ccd:train@0.1", "nexar:train@0.1"], ["ccd:val", "nexar:val"], "sim_e7_calibrated")]


def log(msg):
    print(f"[{datetime.now():%H:%M:%S}] {msg}", flush=True)


def full_run():
    return sorted(SIM.glob("full_*"))[-1]


def calibrated_run():
    runs = sorted(SIM.glob("calibrated_*"))
    return runs[-1] if runs else None


def alive(pid):
    try:
        import psutil
        p = psutil.Process(pid)
        return p.is_running() and "python" in p.name().lower()    # a reused pid is not our job
    except Exception:
        return False


def wait_job(name):
    f = LOGS / f"{name}.pid"
    if f.exists():
        pid = int(f.read_text())
        while alive(pid):
            time.sleep(60)
    log(f"{name}: not running")


def sh(cmd, check=True):
    log(">> " + " ".join(str(c) for c in cmd[1:]))
    rc = subprocess.run([str(c) for c in cmd], cwd=str(ROOT), env=ENV).returncode
    if check and rc != 0:
        raise RuntimeError(f"{Path(str(cmd[1])).name} exited with {rc}")
    return rc


def stage(name, fn):
    marker = STAGES / f"{name}.done"
    if marker.exists():
        log(f"stage {name}: already done")
        return
    log(f"stage {name}: start")
    fn()
    STAGES.mkdir(parents=True, exist_ok=True)
    marker.write_text(datetime.now().isoformat(timespec="seconds"))
    log(f"stage {name}: done")


def retry(fn, times=3):
    for k in range(times):
        try:
            return fn()
        except RuntimeError as e:
            log(f"attempt {k + 1}/{times} failed: {e}")
            if k == times - 1:
                raise
            time.sleep(30)


def train(name, tr, va, seed, cache=None):
    if (ROOT / "outputs" / "experiments_final" / name / "metrics.json").exists():
        return
    cmd = [PY, SRC / "models" / "train.py", "--name", name, "--train", *tr, "--val", *va, "--seed", seed]
    if cache:
        cmd += ["--cache-map", f"sim={cache}"]
    sh(cmd, check=False)


# ---------------------------------------------------------------- lane CARLA
def set_profile():
    chosen = json.loads((RESULTS / "calibration" / "CHOSEN.json").read_text())
    s = PROFILES.read_text()
    s = s.replace("  global_speed_difference_pct: null", f"  global_speed_difference_pct: {chosen['global_speed_difference_pct']:g}")
    s = s.replace("  global_distance_m: null", f"  global_distance_m: {chosen['global_distance_m']:g}")
    PROFILES.write_text(s)
    log(f"calibrated profile: {chosen}")


def calibrated_generation():
    run = calibrated_run()
    gen = SRC / "generator" / "run.py"
    if run is not None:
        cmd = [PY, gen, "--supervise", "--resume", run]
    else:
        cmd = [PY, gen, "--supervise", "--full", "--approved-full", "--traffic-profile", "calibrated",
               "--family-slots", CALIB_SLOTS, "--max-attempts", "1", "--tm-port", "8020"]
    sh(cmd)


def lane_carla():
    stage("calibration_probe", lambda: retry(lambda: sh([PY, SRC / "eval" / "traffic_calibration.py", "probe"])))
    stage("calibration_choose", lambda: sh([PY, SRC / "eval" / "traffic_calibration.py", "choose"]))
    stage("calibration_profile", set_profile)
    stage("calibrated_generation", lambda: retry(calibrated_generation))


# ---------------------------------------------------------------- lane GPU
def train_main():
    for _ in range(2):                                   # second pass resumes any run that stopped
        sh([PY, ROOT / "crashtwin" / "scripts" / "pipeline.py", "run", "experiments"], check=False)


def lane_gpu():
    wait_job("experiments_E2")
    full = full_run()
    stage("track_full", lambda: sh([PY, SRC / "features" / "track_videos.py", "--index", full / "index.csv", "--dataset", "sim_full"]))
    stage("cache_v2", lambda: sh([PY, SRC / "features" / "build_cache.py", "--dataset", "sim", "--index", full / "index.csv",
                                  "--tracks", "sim_full", "--name", "sim_full_v2", "--sensors"]))
    stage("train_main", train_main)


# ---------------------------------------------------------------- after both lanes
def e7_train():
    for _ in range(2):
        for name, tr, va, cache in E7:
            for s in SEEDS:
                train(f"{name}_s{s}", tr, va, s, cache)


def e5():
    e5py = SRC / "eval" / "e5_kinematics.py"
    sh([PY, e5py, "traffic_carla", "--run", full_run(), "--tag", "default"])
    sh([PY, e5py, "traffic_carla", "--run", calibrated_run(), "--tag", "calibrated"])
    sh([PY, e5py, "compare_traffic", "--tag", "default"])
    sh([PY, e5py, "compare_traffic", "--tag", "calibrated"])


def run():
    log(f"final run: root {ROOT}")
    wait_job("generator")
    lanes = {"carla": lane_carla, "gpu": lane_gpu}
    errors = {}

    def go(name, fn):
        try:
            fn()
        except Exception as e:                           # recorded; the other lane continues
            errors[name] = repr(e)
            log(f"lane {name} FAILED: {e!r}")
    threads = [threading.Thread(target=go, args=(n, f)) for n, f in lanes.items()]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    if errors:
        sys.exit(f"lanes failed: {errors}; fix and launch again (finished stages are skipped)")
    cal = calibrated_run()
    stage("track_calibrated", lambda: sh([PY, SRC / "features" / "track_videos.py", "--index", cal / "index.csv", "--dataset", "sim_full"]))
    stage("e7_build", lambda: sh([PY, SRC / "features" / "build_e7.py", "--full", full_run(), "--calibrated", cal]))
    stage("e7_train", e7_train)
    stage("e5", e5)
    for name, script in (("aggregate", "aggregate.py"), ("e6", "e6_breakdown.py"), ("ccd_crash_types", "ccd_ego_analysis.py"),
                         ("statistics", "stats_tests.py"), ("figures", "figures_extra.py")):
        stage(name, lambda s=script: sh([PY, SRC / "eval" / s]))
    log("ALL DONE")


def status():
    done = sorted(p.stem for p in STAGES.glob("*.done")) if STAGES.exists() else []
    print("finished stages:", ", ".join(done) or "none")
    exp = ROOT / "outputs" / "experiments_final"
    if exp.exists():
        print(f"final runs with metrics: {len(list(exp.glob('*/metrics.json')))} (65 main + 20 E7)")
    cal = calibrated_run()
    if cal and (cal / "run_log.jsonl").exists():
        n = sum(1 for line in (cal / "run_log.jsonl").read_text().splitlines() if '"slot_id"' in line and '"started"' not in line)
        print(f"calibrated run {cal.name}: {n} attempts logged of 400")


def launch():
    LOGS.mkdir(parents=True, exist_ok=True)
    logf = LOGS / f"final_run_{datetime.now():%Y%m%d_%H%M%S}.log"
    detach = ({"creationflags": 0x00000008 | 0x00000200} if os.name == "nt" else {"start_new_session": True})
    with open(logf, "w") as f:
        p = subprocess.Popen([PY, "-u", __file__, "run"], cwd=str(ROOT), stdout=f, stderr=subprocess.STDOUT,
                             stdin=subprocess.DEVNULL, close_fds=True, **detach)
    (LOGS / "final_run.pid").write_text(str(p.pid))
    print(f"launched final run (pid {p.pid}), log: {logf}")


if __name__ == "__main__":
    {"launch": launch, "run": run, "status": status}[sys.argv[1] if len(sys.argv) > 1 else "status"]()
