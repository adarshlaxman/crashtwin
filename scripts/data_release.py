"""Back up the CARLA data and the other local-only outputs as files of a GitHub release in the PRIVATE repo, and get
them back on another machine. Release files may be up to 2 GB each, with no total limit, and they do not use the
Git LFS quota.

  python crashtwin/scripts/data_release.py plan                     # list the parts that would be uploaded
  python crashtwin/scripts/data_release.py upload [--workers 3]     # pack each part (tar < 1.8 GB), upload, delete the
                                                                    #   temporary tar; resumable (skips uploaded parts)
  python crashtwin/scripts/data_release.py status                   # what is on GitHub
  python crashtwin/scripts/data_release.py download [--only GLOB]   # download parts to <project>/_release (sha256 checked)
  python crashtwin/scripts/data_release.py extract  [--only GLOB]   # unpack them into the project folder (never overwrites)

What is included (upload side, lab PC): every folder of outputs/sim_v2 (all CARLA runs, clips with all sensors), the
rest of outputs/ (checkpoints, tracks, features, results, logs, splits, indexes), models/ (YOLO weights, AGPL-3.0) and
datasets/carla_yolo_*. NOT included: the licensed real datasets (CCD, Nexar, Accid3nD: download them from their
sources), .venv, tools, CARLA itself.

Login: env GITHUB_TOKEN, else the git credential for github.com (user adarshlaxman, the same login `git push` uses).
Nothing here deletes or overwrites project files; only its own temporary tars are deleted after upload.
"""
import argparse
import fnmatch
import hashlib
import json
import os
import subprocess
import sys
import tarfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

ROOT = Path(os.environ.get("CRASHTWIN_ROOT") or Path(__file__).resolve().parents[2])   # folder containing crashtwin/
OUT = ROOT / "outputs"
REPO = "adarshlaxman/crashtwin"
TAG = "data-v1"
API = f"https://api.github.com/repos/{REPO}"
MAXB = 1_800_000_000                     # bytes per part (GitHub limit: 2 GiB per release file)
SMALL_RUN = 500_000_000                  # runs smaller than this are packed together
STATE = OUT / "logs" / "data_release_state.json"
DL = ROOT / "_release"


def token():
    t = os.environ.get("GITHUB_TOKEN")
    if t:
        return t
    q = "protocol=https\nhost=github.com\nusername=adarshlaxman\n\n"
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0")
    r = subprocess.run(["git", "credential", "fill"], input=q, capture_output=True, text=True, env=env)
    for line in r.stdout.splitlines():
        if line.startswith("password="):
            return line.split("=", 1)[1]
    sys.exit("No GitHub login found: run `git clone`/`git pull` once (it asks you to log in), or set GITHUB_TOKEN.")


def hdr(extra=None):
    h = {"Authorization": f"Bearer {token()}", "Accept": "application/vnd.github+json"}
    return {**h, **(extra or {})}


def walk(paths):
    for p in paths:
        if p.is_file():
            yield p
        elif p.is_dir():
            for d, _, fs in os.walk(p):
                for f in sorted(fs):
                    yield Path(d) / f


def size_of(files):
    return sum(f.stat().st_size for f in files)


def plan():
    """Deterministic list of (part name, [files]). Each part is < MAXB except a single oversized file (none expected)."""
    parts = []

    def pack(prefix, groups, extra=()):
        cur, cur_b, k = list(extra), size_of(extra), 1
        for g in groups:
            gb = size_of(g)
            if cur and cur_b + gb > MAXB:
                parts.append((f"{prefix}_p{k:02d}.tar", cur))
                cur, cur_b, k = [], 0, k + 1
            cur += g
            cur_b += gb
        if cur:
            parts.append((f"{prefix}_p{k:02d}.tar", cur))

    sim = OUT / "sim_v2"
    small = []
    for run in sorted(p for p in sim.iterdir() if p.is_dir()):
        files = list(walk([run]))
        if size_of(files) < SMALL_RUN:
            small.append(files)
            continue
        clips = run / "clips"
        top = [f for f in files if clips not in f.parents]
        groups = [list(walk([c])) for c in sorted(clips.iterdir())] if clips.is_dir() else []
        pack(f"sim_{run.name}", groups, top)
    if small:
        pack("sim_small_runs", small)
    others = [p for p in sorted(OUT.iterdir()) if p.name != "sim_v2"]
    extra = [ROOT / "models"] + sorted((ROOT / "datasets").glob("carla_yolo_*"))
    pack("outputs_other", [[f for f in walk([p]) if not f.name.startswith("data_release")] for p in others + extra])
    # most valuable first: checkpoints/tracks/features, the paper's dataset, E7 data, then history
    order = ("outputs_other", "sim_full_", "sim_calibrated_20261111_175507", "sim_rerun_", "sim_pilot_",
             "sim_calibrated_", "sim_small_runs")
    return sorted(parts, key=lambda p: next((i for i, o in enumerate(order) if p[0].startswith(o)), len(order)))


def load_state():
    return json.loads(STATE.read_text()) if STATE.exists() else {}


def get_release(create=False):
    r = requests.get(f"{API}/releases/tags/{TAG}", headers=hdr(), timeout=60)
    if r.status_code == 200:
        return r.json()
    if not create:
        sys.exit(f"release {TAG} not found ({r.status_code})")
    body = ("Backup of the MetriCrash CARLA data and local-only outputs (private). Restore with "
            "`python crashtwin/scripts/data_release.py download` then `extract` (see SETUP.md).")
    r = requests.post(f"{API}/releases", headers=hdr(), timeout=60, json={
        "tag_name": TAG, "target_commitish": "main", "name": "MetriCrash data v1 (CARLA clips, checkpoints, tracks)",
        "body": body, "draft": False, "prerelease": False})
    r.raise_for_status()
    return r.json()


def assets(rel):
    out, page = {}, 1
    while True:
        r = requests.get(f"{API}/releases/{rel['id']}/assets", headers=hdr(), params={"per_page": 100, "page": page},
                         timeout=60)
        r.raise_for_status()
        if not r.json():
            return out
        out.update({a["name"]: a for a in r.json()})
        page += 1


def upload_file(rel, path, name, ctype):
    existing = assets(rel).get(name)
    if existing:
        requests.delete(f"{API}/releases/assets/{existing['id']}", headers=hdr(), timeout=60)
    url = f"https://uploads.github.com/repos/{REPO}/releases/{rel['id']}/assets"
    with open(path, "rb") as f:
        r = requests.post(url, params={"name": name}, data=f, timeout=(60, 7200),
                          headers=hdr({"Content-Type": ctype, "Content-Length": str(path.stat().st_size)}))
    r.raise_for_status()
    a = r.json()
    if a.get("size") != path.stat().st_size or a.get("state") != "uploaded":
        raise RuntimeError(f"upload of {name} incomplete: {a.get('state')} {a.get('size')}")
    return a


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(8 << 20), b""):
            h.update(b)
    return h.hexdigest()


def cmd_plan(a):
    tot = 0
    for name, files in plan():
        b = size_of(files)
        tot += b
        print(f"{name:55s} {len(files):7d} files {b / 1e9:6.2f} GB")
    print(f"total {tot / 1e9:.1f} GB")


def cmd_upload(a):
    rel = get_release(create=True)
    state, done = load_state(), assets(rel)
    tmpdir = Path(a.tmp)
    tmpdir.mkdir(parents=True, exist_ok=True)
    todo = [(n, f) for n, f in plan() if not (a.only and not fnmatch.fnmatch(n, a.only))]
    todo = [(n, f) for n, f in todo if not (n in done and n in state and done[n]["size"] == state[n]["size"])]
    lock = threading.Lock()

    def one(i, name, files):
        t0 = time.time()
        tmp = tmpdir / name
        with tarfile.open(tmp, "w", format=tarfile.PAX_FORMAT) as tar:
            for f in files:
                tar.add(f, arcname=f.relative_to(ROOT).as_posix(), recursive=False)
        info = {"size": tmp.stat().st_size, "sha256": sha256(tmp), "n_files": len(files)}
        t1 = time.time()
        for attempt in range(1, 4):
            try:
                upload_file(rel, tmp, name, "application/x-tar")
                break
            except Exception as e:                       # network hiccup: delete partial asset and retry
                print(f"  attempt {attempt} failed: {e}", flush=True)
                if attempt == 3:
                    raise
                time.sleep(30)
        t2 = time.time()
        tmp.unlink()                                     # only our own temporary tar
        with lock:                                       # one writer for the state file and the manifest asset
            state[name] = {**info, "uploaded": time.strftime("%Y-%m-%d %H:%M:%S")}
            STATE.write_text(json.dumps(state, indent=1))
            man = tmpdir / "manifest.json"
            man.write_text(json.dumps(state, indent=1))
            upload_file(rel, man, "manifest.json", "application/json")
            print(f"[{i}/{len(todo)}] {name}: {info['size'] / 1e9:.2f} GB, pack {t1 - t0:.0f} s, upload {t2 - t1:.0f} s"
                  f" ({info['size'] / 1e6 / max(t2 - t1, 1):.1f} MB/s)", flush=True)

    print(f"{len(todo)} parts to upload with {a.workers} worker(s)", flush=True)
    with ThreadPoolExecutor(a.workers) as ex:
        futs = [ex.submit(one, i, n, f) for i, (n, f) in enumerate(todo, 1)]
        errors = [f.exception() for f in futs if f.exception()]
    print("upload complete" if not errors else f"{len(errors)} part(s) failed: run upload again to resume", flush=True)


def cmd_status(a):
    rel = get_release()
    al = assets(rel)
    tars = {n: x for n, x in al.items() if n.endswith(".tar")}
    print(f"release {TAG}: {len(tars)} parts, {sum(x['size'] for x in tars.values()) / 1e9:.1f} GB")
    for n in sorted(tars):
        print(f"  {n:55s} {tars[n]['size'] / 1e9:6.2f} GB  {tars[n]['state']}")


def download(asset, dest):
    with requests.get(asset["url"], headers=hdr({"Accept": "application/octet-stream"}), stream=True,
                      timeout=(60, 7200)) as r:
        r.raise_for_status()
        tmp = dest.with_suffix(dest.suffix + ".part")
        with open(tmp, "wb") as f:
            for b in r.iter_content(8 << 20):
                f.write(b)
        tmp.replace(dest)


def cmd_download(a):
    rel = get_release()
    al = assets(rel)
    DL.mkdir(exist_ok=True)
    download(al["manifest.json"], DL / "manifest.json")
    man = json.loads((DL / "manifest.json").read_text())
    names = sorted(n for n in man if not a.only or fnmatch.fnmatch(n, a.only))
    for i, n in enumerate(names, 1):
        dest = DL / n
        if dest.exists() and dest.stat().st_size == man[n]["size"] and sha256(dest) == man[n]["sha256"]:
            print(f"[{i}/{len(names)}] {n}: already here")
            continue
        t0 = time.time()
        download(al[n], dest)
        ok = sha256(dest) == man[n]["sha256"]
        print(f"[{i}/{len(names)}] {n}: {man[n]['size'] / 1e9:.2f} GB in {time.time() - t0:.0f} s, "
              f"sha256 {'OK' if ok else 'MISMATCH (delete it and run download again)'}", flush=True)


def cmd_extract(a):
    names = sorted(p.name for p in DL.glob("*.tar") if not a.only or fnmatch.fnmatch(p.name, a.only))
    for n in names:
        new = skipped = 0
        with tarfile.open(DL / n) as tar:
            for m in tar:
                p = Path(m.name)
                if p.is_absolute() or ".." in p.parts or not m.isfile():
                    continue
                dest = ROOT / p
                if dest.exists():                          # never overwrite
                    skipped += 1
                    continue
                dest.parent.mkdir(parents=True, exist_ok=True)
                with tar.extractfile(m) as src, open(dest, "wb") as out:
                    while b := src.read(8 << 20):
                        out.write(b)
                os.utime(dest, (m.mtime, m.mtime))
                new += 1
        print(f"{n}: {new} files extracted, {skipped} already present (kept)", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["plan", "upload", "status", "download", "extract"])
    ap.add_argument("--only", help="glob on part names, e.g. 'sim_full_*' or 'outputs_other_*'")
    ap.add_argument("--workers", type=int, default=3, help="parallel uploads (upload)")
    ap.add_argument("--tmp", default=str(ROOT / "_release_tmp"), help="folder for temporary tars (upload)")
    a = ap.parse_args()
    {"plan": cmd_plan, "upload": cmd_upload, "status": cmd_status, "download": cmd_download,
     "extract": cmd_extract}[a.cmd](a)
