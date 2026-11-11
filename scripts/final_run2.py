"""Corrected final run (2026-11-11 evening). The paper's claim check found three problems in the first final
run (outputs/experiments_final, results_final), which is kept unchanged:
  1. E7 pairs differed in weather and density: the generator offsets both by the family's position in the
     run's own family list. The calibrated slots are regenerated with --match-run (conditions copied from the
     full run), only for the slots whose full-run clip is normal (the only ones that can form pairs).
  2. CCD's normal clips come in consecutive triples cut from one video, so the "grouped" split shared normal
     source videos between training and test. The new CCD index groups them (src/real/build_indexes.py).
  3. The CCD-protocol AP dropped the lowest recall level (src/eval/metrics.py now equals UString exactly).
Everything downstream is rerun into outputs/experiments_final2 and outputs/results_final2. Stages write
results_final2/_stages/<stage>.done and are skipped when re-run; after any interruption launch again.

  lane CARLA : regenerate the matched calibrated slots
  lane GPU   : wait for the ccd_resplit gate (new CCD index + cache, checked by hand) -> train 13 configs x 5 seeds
  then       : track calibrated clips -> E7 caches -> E7 training -> E5 -> aggregate -> E6 -> CCD crash types
               -> CCD quality -> statistics -> figures

  python crashtwin/scripts/final_run2.py launch | run | status"""
import json
import os
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

ROOT = Path(os.environ.get("CRASHTWIN_ROOT") or Path(__file__).resolve().parents[2])   # project folder (contains crashtwin/)
PY = sys.executable
SRC = ROOT / "crashtwin" / "src"
LOGS = ROOT / "outputs" / "logs"
SIM = ROOT / "outputs" / "sim_v2"
EXP = ROOT / "outputs" / "experiments_final2"
RESULTS = ROOT / "outputs" / "results_final2"
STAGES = RESULTS / "_stages"
ENV = dict(os.environ, CRASHTWIN_EXP="experiments_final2", CRASHTWIN_RESULTS="results_final2",
           CRASHTWIN_SIM_CACHE="sim_full_v2", CRASHTWIN_SEEDS="0,1,2,3,4", PYTHONIOENCODING="utf-8",
           OMP_NUM_THREADS="6")
CALIB_SLOTS = "R1_car_following=150,R3_lane_change=150,R2_junction_approach=50,R4_vru_nearby=50"
SEEDS = range(5)
WORKERS = 3                                              # parallel training processes (GRU runs are small)


def log(msg):
    print(f"[{datetime.now():%H:%M:%S}] {msg}", flush=True)


def full_run():
    return sorted(SIM.glob("full_*"))[-1]


def calibrated_run():
    """The matched regeneration (its run_config has args.match_run), never the confounded 15:48 run."""
    for d in sorted(SIM.glob("calibrated_*"), reverse=True):
        cfg = d / "run_config.json"
        if cfg.exists() and json.loads(cfg.read_text())["args"].get("match_run"):
            return d
    return None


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


def main_jobs():
    real = lambda f: [f"ccd:train@{f}", f"nexar:train@{f}"]          # noqa: E731  (as pipeline.experiment_plan)
    rval = ["ccd:val", "nexar:val"]
    jobs = []
    for s in SEEDS:
        jobs.append((f"E1_sim_s{s}", ["sim:train"], ["sim:val"], s, "", ""))
        for f in (0.1, 0.25, 0.5, 1.0):
            jobs.append((f"E2_real{int(f * 100)}_s{s}", real(f), rval, s, "", ""))
            jobs.append((f"E3_sim+real{int(f * 100)}_s{s}", ["sim:train"] + real(f), rval, s, "", ""))
        for mod in ("radar", "lidar", "depth", "radar,lidar,depth,ego"):
            jobs.append((f"E4_cam+{'all' if ',' in mod else mod}_s{s}", ["sim:train"], ["sim:val"], s, mod, ""))
    return jobs


def e7_jobs():
    real10 = ["sim:train", "ccd:train@0.1", "nexar:train@0.1"]
    return [(f"{n}_s{s}", tr, va, s, "", cache) for n, tr, va, cache in (
        ("E7_default_sim", ["sim:train"], ["sim:val"], "sim_e7_default"),
        ("E7_calibrated_sim", ["sim:train"], ["sim:val"], "sim_e7_calibrated"),
        ("E7_default_sim+real10", real10, ["ccd:val", "nexar:val"], "sim_e7_default"),
        ("E7_calibrated_sim+real10", real10, ["ccd:val", "nexar:val"], "sim_e7_calibrated")) for s in SEEDS]


def train_all(jobs):
    """Run train.py for every job without metrics.json, WORKERS at a time; two passes resume stopped runs.
    Exit codes are not checked: train.py returns 0xC0000409 after saving (CUDA teardown on Windows)."""
    (LOGS / "final2_train").mkdir(parents=True, exist_ok=True)

    def one(job):
        name, tr, va, seed, mod, cache, *drop = job
        cmd = [PY, SRC / "models" / "train.py", "--name", name, "--train", *tr, "--val", *va, "--seed", seed]
        cmd += (["--sensors", mod] if mod else []) + (["--cache-map", f"sim={cache}"] if cache else [])
        cmd += ["--drop-features", drop[0]] if drop and drop[0] else []
        with open(LOGS / "final2_train" / f"{name}.log", "a") as f:
            subprocess.run([str(c) for c in cmd], cwd=str(ROOT), env=ENV, stdout=f, stderr=subprocess.STDOUT)
        log(f"  {name}: {'done' if (EXP / name / 'metrics.json').exists() else 'NO METRICS'}")

    for _ in range(2):
        todo = [j for j in jobs if not (EXP / j[0] / "metrics.json").exists()]
        log(f"training {len(todo)} runs with {WORKERS} workers")
        with ThreadPoolExecutor(WORKERS) as ex:
            list(ex.map(one, todo))
    missing = [j[0] for j in jobs if not (EXP / j[0] / "metrics.json").exists()]
    if missing:
        raise RuntimeError(f"runs without metrics: {missing}")


# ---------------------------------------------------------------- lanes
def calibrated_generation():
    run = calibrated_run()
    gen = SRC / "generator" / "run.py"
    if run is not None:
        cmd = [PY, gen, "--supervise", "--resume", run]
    else:
        cmd = [PY, gen, "--supervise", "--full", "--approved-full", "--traffic-profile", "calibrated",
               "--family-slots", CALIB_SLOTS, "--max-attempts", "1", "--tm-port", "8030",
               "--match-run", full_run(), "--match-outcome", "normal"]
    sh(cmd)


def lane_carla():
    stage("calibrated_generation", lambda: retry(calibrated_generation))


def lane_gpu():
    gate = STAGES / "ccd_resplit.done"                   # written by hand after the new CCD split is checked
    while not gate.exists():
        time.sleep(30)
    stage("train_main", lambda: train_all(main_jobs()))


def e5():
    e5py = SRC / "eval" / "e5_kinematics.py"
    sh([PY, e5py, "traffic_carla", "--run", full_run(), "--tag", "default"])
    sh([PY, e5py, "traffic_carla", "--run", calibrated_run(), "--tag", "calibrated"])
    sh([PY, e5py, "compare_traffic", "--tag", "default"])
    sh([PY, e5py, "compare_traffic", "--tag", "calibrated"])


def run():
    log(f"final run 2: root {ROOT}")
    errors = {}

    def go(name, fn):
        try:
            fn()
        except Exception as e:                           # recorded; the other lane continues
            errors[name] = repr(e)
            log(f"lane {name} FAILED: {e!r}")
    threads = [threading.Thread(target=go, args=(n, f)) for n, f in (("carla", lane_carla), ("gpu", lane_gpu))]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    if errors:
        sys.exit(f"lanes failed: {errors}; fix and launch again (finished stages are skipped)")
    cal = calibrated_run()
    stage("track_calibrated", lambda: sh([PY, SRC / "features" / "track_videos.py", "--index", cal / "index.csv", "--dataset", "sim_full"]))
    stage("e7_build", lambda: sh([PY, SRC / "features" / "build_e7.py", "--full", full_run(), "--calibrated", cal]))
    stage("e7_train", lambda: train_all(e7_jobs()))
    stage("e5", e5)
    for name, script in (("aggregate", "aggregate.py"), ("e6", "e6_breakdown.py"), ("ccd_crash_types", "ccd_ego_analysis.py"),
                         ("ccd_quality", "ccd_quality.py"), ("cue_analysis", "cue_analysis.py"),
                         ("statistics", "stats_tests.py"), ("figures", "figures_extra.py")):
        stage(name, lambda s=script: sh([PY, SRC / "eval" / s]))
    log("ALL DONE")


def e8_jobs():
    """E8: CARLA-only and real-only (100 %) training without the proximity features (train.py DROP_SETS)."""
    real = ["ccd:train@1.0", "nexar:train@1.0"]
    return [(f"{n}_s{s}", tr, va, s, "", "", "proximity") for n, tr, va in (
        ("E8_sim_noprox", ["sim:train"], ["sim:val"]),
        ("E8_real100_noprox", real, ["ccd:val", "nexar:val"])) for s in SEEDS]


def run_e8():
    """Added 2026-11-11 night: test the proximity-cue explanation by removing those features."""
    log("E8: proximity features removed")
    stage("e8_train", lambda: train_all(e8_jobs()))
    for name, script in (("aggregate_e8", "aggregate.py"), ("ccd_crash_types_e8", "ccd_ego_analysis.py"),
                         ("cue_analysis_e8", "cue_analysis.py"), ("statistics_e8", "stats_tests.py")):
        stage(name, lambda s=script: sh([PY, SRC / "eval" / s]))
    log("E8 DONE")


def rerun_run():
    """E7 re-simulation control: the same matched slots regenerated with the TM defaults (folder rerun_*)."""
    runs = [d for d in sorted(SIM.glob("rerun_*")) if (d / "run_config.json").exists()]
    return runs[-1] if runs else None


def rerun_generation():
    run = rerun_run()
    gen = SRC / "generator" / "run.py"
    if run is not None:
        cmd = [PY, gen, "--supervise", "--resume", run]
    else:
        cmd = [PY, gen, "--supervise", "--full", "--approved-full", "--traffic-profile", "rerun",
               "--family-slots", CALIB_SLOTS, "--max-attempts", "1", "--tm-port", "8040",
               "--match-run", full_run(), "--match-outcome", "normal"]
    sh(cmd)


def run_rerun():
    """Added 2026-11-11 night: is the E7 difference the calibration or re-simulation noise?"""
    stage("rerun_generation", lambda: retry(rerun_generation))
    run = rerun_run()
    stage("track_rerun", lambda: sh([PY, SRC / "features" / "track_videos.py", "--index", run / "index.csv",
                                      "--dataset", "sim_full"]))
    log("RERUN DONE")


def e7c_jobs():
    real10 = ["sim:train", "ccd:train@0.1", "nexar:train@0.1"]
    return [(f"E7c_{prof}_{kind}_s{s}", tr, va, s, "", f"sim_e7c_{prof}")
            for prof in ("default", "calibrated", "rerun")
            for kind, tr, va in (("sim", ["sim:train"], ["sim:val"]), ("sim+real10", real10, ["ccd:val", "nexar:val"]))
            for s in SEEDS]


def run_e7c():
    """E7 with the re-simulation control: waits for the rerun chain, then three-way matched training."""
    while not (STAGES / "track_rerun.done").exists():
        time.sleep(60)
    rr = rerun_run()
    stage("e7c_build", lambda: sh([PY, SRC / "features" / "build_e7.py", "--full", full_run(),
                                    "--calibrated", calibrated_run(), "--rerun", rr]))
    stage("e7c_train", lambda: train_all(e7c_jobs()))
    stage("e5_rerun", lambda: sh([PY, SRC / "eval" / "e5_kinematics.py", "traffic_carla", "--run", rr, "--tag", "rerun"]))
    for name, script in (("aggregate_e7c", "aggregate.py"), ("ccd_crash_types_e7c", "ccd_ego_analysis.py"),
                         ("statistics_e7c", "stats_tests.py")):
        stage(name, lambda s=script: sh([PY, SRC / "eval" / s]))
    log("E7C DONE")


def status():
    done = sorted(p.stem for p in STAGES.glob("*.done")) if STAGES.exists() else []
    print("finished stages:", ", ".join(done) or "none")
    if EXP.exists():
        print(f"runs with metrics: {len(list(EXP.glob('*/metrics.json')))} (65 main + 20 E7)")
    cal = calibrated_run()
    if cal and (cal / "run_log.jsonl").exists():
        n = sum(1 for line in (cal / "run_log.jsonl").read_text().splitlines() if '"slot_id"' in line and '"started"' not in line)
        slots = len(json.loads((cal / "run_config.json").read_text())["slots"])
        print(f"calibrated run {cal.name}: {n} attempts logged of {slots}")


def launch(cmd="run"):
    LOGS.mkdir(parents=True, exist_ok=True)
    logf = LOGS / f"final_run2_{cmd}_{datetime.now():%Y%m%d_%H%M%S}.log"
    detach = ({"creationflags": 0x00000008 | 0x00000200} if os.name == "nt" else {"start_new_session": True})
    with open(logf, "w") as f:
        p = subprocess.Popen([PY, "-u", __file__, cmd], cwd=str(ROOT), stdout=f, stderr=subprocess.STDOUT,
                             stdin=subprocess.DEVNULL, close_fds=True, **detach)
    (LOGS / "final_run2.pid").write_text(str(p.pid))
    print(f"launched final run 2 (pid {p.pid}), log: {logf}")


if __name__ == "__main__":
    {"launch": launch, "run": run, "status": status, "launch_e8": lambda: launch("run_e8"),
     "run_e8": run_e8, "launch_rerun": lambda: launch("run_rerun"), "run_rerun": run_rerun,
     "launch_e7c": lambda: launch("run_e7c"), "run_e7c": run_e7c}[sys.argv[1] if len(sys.argv) > 1 else "status"]()
