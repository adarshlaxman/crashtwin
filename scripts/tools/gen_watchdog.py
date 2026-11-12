"""Watchdog for a supervised generator run.

If the run's run_log.jsonl has not changed for 6 minutes, stop the generator *child* process (never the supervisor);
the supervisor then resumes the run. The watchdog ends when the given marker file exists. This handles the case where
the CARLA client hangs while loading a town (no exit, so `--supervise` alone does not react). Used on 11 Nov 2026.

  python crashtwin/scripts/tools/gen_watchdog.py outputs/sim_v2/<run>/run_log.jsonl <marker file that means "done">
"""
import os
import sys
import time

import psutil

LOG, DONE = sys.argv[1], sys.argv[2]
while not os.path.exists(DONE):
    time.sleep(30)
    if not os.path.exists(LOG) or time.time() - os.path.getmtime(LOG) < 360:
        continue
    for p in psutil.process_iter(["pid", "cmdline"]):
        cl = " ".join(p.info["cmdline"] or []).replace("\\", "/")
        if "generator/run.py" in cl and "--supervise" not in cl:
            try:
                p.kill()
                print(time.strftime("%H:%M:%S"), "stopped hung generator", p.pid, flush=True)
            except Exception as e:                      # already gone
                print(time.strftime("%H:%M:%S"), "could not stop", p.pid, e, flush=True)
    time.sleep(90)
print(time.strftime("%H:%M:%S"), "watchdog done", flush=True)
