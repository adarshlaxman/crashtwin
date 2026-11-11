"""Train + evaluate one experiment run (E1/E2/E3/E4). Crash-safe: a checkpoint is saved
atomically after every epoch and the run resumes from it; a finished run (metrics.json present)
is skipped. The model architecture and loss are identical for E1, E2 and E3.

Examples
  E1 : --name E1_s0 --train sim:train --val sim:val --seed 0
  E2 : --name E2_f25_s0 --train ccd:train@0.25 nexar:train@0.25 --val ccd:val nexar:val --seed 0
  E3 : --name E3_f25_s0 --train sim:train ccd:train@0.25 nexar:train@0.25 --val ccd:val nexar:val --seed 0
  E4 : --name E4_all_s0 --train sim:train --val sim:val --sensors radar,lidar,depth,ego --seed 0"""
import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn as nn

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "eval"))
from metrics import (bootstrap_ci, ccd_protocol, fa_per_minute, nexar_official,  # noqa: E402
                     threshold_for_recall, tta_seconds)

ROOT = Path(os.environ.get("CRASHTWIN_ROOT") or Path(__file__).resolve().parents[3])   # project folder (contains crashtwin/)
FEAT = ROOT / "outputs" / "processed" / "features"
EXP = ROOT / "outputs" / os.environ.get("CRASHTWIN_EXP", "experiments")   # CRASHTWIN_EXP: separate folder for a new set of runs
NEXAR_SOLUTION = ROOT / "datasets" / "real_nexar" / "solution.csv"
SENSOR_COLS = {"radar": [0, 1, 2], "lidar": [3], "depth": [4], "ego": [5, 6, 7]}
CACHE_FOR = {"sim": os.environ.get("CRASHTWIN_SIM_CACHE", "sim_full"), "ccd": "ccd", "nexar": "nexar"}
TEST_SETS = {   # name -> (source, split column value)
    "sim_test_familiar": ("sim", "test_familiar"), "sim_test_t05": ("sim", "test_t05"),
    "ccd_test_grouped": ("ccd", "test"), "ccd_test_official": ("ccd", "official:test"),
    "nexar_test_public": ("nexar", "test_public"), "nexar_test_private": ("nexar", "test_private")}


# ---------------------------------------------------------------- data
def load_cache(src):
    name = CACHE_FOR[src]
    z = np.load(FEAT / f"{name}.npz", allow_pickle=False)
    meta = pd.read_csv(FEAT / f"{name}_meta.csv", dtype={"clip_id": str})
    return {k: z[k] for k in z.files}, meta


def select(src, split, frac=1.0, seed=0, caches=None):
    arr, meta = caches[src]
    if split.startswith("official:"):
        m = (meta["split_official"] == split.split(":")[1]).to_numpy()
    else:
        m = (meta["split"] == split).to_numpy()
    ids = np.nonzero(m)[0]
    if frac < 1.0:   # nested subsets: the same seeded order, so 10 % is inside 25 % is inside 50 %
        key = [hashlib.sha256(f"{seed}|{meta.clip_id.iat[i]}".encode()).hexdigest() for i in ids]
        ids = ids[np.argsort(key)][:max(1, int(round(frac * len(ids))))]
    return {k: (v[ids] if v is not None and len(v) == len(meta) else v) for k, v in arr.items()}, meta.iloc[ids]


# E8: camera-feature sets that can be removed. "proximity" = the static size, position and density cues
# (per track: y2, w, h, area, area change; global: number of tracks), keeping motion cues (expansion rate,
# image TTC, flow), lateral position, class and track age. Layout: camera_features.py (5 tracks x 16 + 3).
DROP_SETS = {"proximity": [k * 16 + j for k in range(5) for j in (2, 3, 4, 5, 6)] + [80]}
DROP = []


def concat(parts, sensor_idx):
    T = max(p["X"].shape[1] for p, _ in parts)

    def pad(a, fill=0):
        out = np.full((a.shape[0], T) + a.shape[2:], fill, dtype=a.dtype)
        out[:, :a.shape[1]] = a
        return out
    X = np.concatenate([pad(p["X"]) for p, _ in parts])
    if DROP:
        X = np.delete(X, DROP, axis=2)
    if sensor_idx:
        S = np.concatenate([pad(p["S"][..., sensor_idx]) if "S" in p else
                            np.zeros((len(p["X"]), T, len(sensor_idx)), np.float32) for p, _ in parts])
        X = np.concatenate([X, S], axis=2)
    mask = np.concatenate([pad(p["mask"], False) for p, _ in parts])
    # millisecond rounding: float32 left the event frame at ~1e-7 s > 0 for many clips (fixed 2026-11-11)
    tte = np.round(np.concatenate([pad(p["tte"], np.inf) for p, _ in parts]), 3)
    y = np.concatenate([p["y"] for p, _ in parts])
    meta = pd.concat([m for _, m in parts], ignore_index=True)
    return {"X": X, "mask": mask, "tte": tte, "y": y}, meta


# ---------------------------------------------------------------- model
class CrashGRU(nn.Module):
    def __init__(self, f_in, hidden=128):
        super().__init__()
        self.inp = nn.Sequential(nn.Linear(f_in, 64), nn.ReLU(), nn.Dropout(0.2))
        self.gru = nn.GRU(64, hidden, num_layers=2, batch_first=True, dropout=0.2)
        self.out = nn.Linear(hidden, 1)

    def forward(self, x):
        h, _ = self.gru(self.inp(x))
        return self.out(h).squeeze(-1)   # logits [B, T]


def anticipation_loss(logits, y, tte, mask, tau=2.0):
    """Positives: exp(-max(0, tte)/tau)-weighted BCE on frames BEFORE the event only.
    Negatives: plain BCE on every valid frame."""
    pos = y[:, None].bool()
    before = torch.isfinite(tte) & (tte > 0)
    valid = mask & (~pos | before)
    w = torch.where(pos, torch.exp(-torch.clamp(tte, min=0).nan_to_num(0, 1e3, 0) / tau), torch.ones_like(tte))
    target = pos.float().expand_as(logits)
    bce = nn.functional.binary_cross_entropy_with_logits(logits, target, reduction="none")
    return (bce * w * valid).sum() / valid.sum().clamp(min=1)


def predict(model, X, norm, device, bs=256):
    model.eval()
    out = []
    with torch.no_grad():
        for s in range(0, len(X), bs):
            xb = torch.from_numpy((X[s:s + bs] - norm[0]) / norm[1]).to(device)
            out.append(torch.sigmoid(model(xb)).cpu().numpy())
    return np.concatenate(out)


def toa_frames(data):
    """Event frame index per clip (first frame with tte <= 0); positives without an event inside
    the clip (Nexar test) get the clip length."""
    toas = []
    for tte, m, y in zip(data["tte"], data["mask"], data["y"]):
        n = int(m.sum())
        hit = np.where(tte[:n] <= 0)[0]
        toas.append(int(hit[0]) if (y == 1 and len(hit)) else n)
    return toas


def evaluate(probs, data, meta, th, name):
    n = data["mask"].sum(1).astype(int)
    preds = [p[:k] for p, k in zip(probs, n)]
    y, toas = data["y"], toa_frames(data)
    res = {"n_videos": int(len(y)), "n_pos": int(y.sum())}
    if name.startswith("nexar"):
        scores = {cid.replace("nexar_", ""): float(p[-1]) for cid, p in zip(meta.clip_id, preds)}
        res["nexar_official_mAP"] = nexar_official(scores, NEXAR_SOLUTION)
        res["mAP"] = res["nexar_official_mAP"]["Public" if "public" in name else "Private"]
        return res
    res.update(ccd_protocol(preds, y, toas, n_frames_total=int(np.median(n))))
    res.update(tta_seconds(preds, y, toas, th))
    res["fa_per_min"] = fa_per_minute(preds, y, th)
    peak = np.array([float(np.max(p[:max(t, 1)])) for p, t in zip(preds, toas)])
    from sklearn.metrics import average_precision_score
    res["video_AP"] = float(average_precision_score(y, peak))
    def ap_resample(i):
        if y[i].min() == y[i].max():          # a resample without both classes is undefined
            raise ValueError
        return average_precision_score(y[i], peak[i])
    res["video_AP_CI95"] = bootstrap_ci(ap_resample, len(y), n=300)
    return res


# ---------------------------------------------------------------- main
def parse_src(s):
    src, rest = s.split(":")
    split, frac = (rest.split("@") + ["1.0"])[:2]
    return src, split, float(frac)


def atomic_save(obj, path):
    tmp = Path(str(path) + ".tmp")
    torch.save(obj, tmp)
    os.replace(tmp, path)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--name", required=True)
    p.add_argument("--train", nargs="+", required=True)
    p.add_argument("--val", nargs="+", required=True)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--epochs", type=int, default=40)
    p.add_argument("--patience", type=int, default=8)
    p.add_argument("--sensors", default="", help="comma list of radar,lidar,depth,ego (E4, sim only)")
    p.add_argument("--tests", nargs="+", default=list(TEST_SETS))
    p.add_argument("--cache-map", nargs="*", default=[], help="override caches, e.g. ccd=_test_ccd")
    p.add_argument("--drop-features", default="", choices=["", *DROP_SETS], help="E8: remove a camera-feature set")
    a = p.parse_args()
    CACHE_FOR.update(dict(kv.split("=") for kv in a.cache_map))
    DROP[:] = DROP_SETS[a.drop_features] if a.drop_features else []
    out = EXP / a.name
    out.mkdir(parents=True, exist_ok=True)
    if (out / "metrics.json").exists():
        print(f"{a.name}: already finished, skipping")
        return
    torch.manual_seed(a.seed)
    np.random.seed(a.seed)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    sensor_idx = sum((SENSOR_COLS[s] for s in a.sensors.split(",") if s), [])
    needed = {parse_src(s)[0] for s in a.train + a.val} | {TEST_SETS[t][0] for t in a.tests}
    caches = {s: load_cache(s) for s in needed if (FEAT / f"{CACHE_FOR[s]}.npz").exists()}
    tr, tr_meta = concat([select(*parse_src(s), seed=a.seed, caches=caches) for s in a.train], sensor_idx)
    va, va_meta = concat([select(*parse_src(s), caches=caches) for s in a.val], sensor_idx)
    m = tr["mask"]
    mean = tr["X"][m].mean(0)
    std = tr["X"][m].std(0) + 1e-6           # normaliser fitted on TRAIN frames only
    norm = (mean.astype(np.float32), std.astype(np.float32))
    model = CrashGRU(tr["X"].shape[2]).to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=1e-3, weight_decay=1e-4)
    state = {"epoch": 0, "best_ap": -1.0, "bad": 0, "history": []}
    ck = out / "ckpt_last.pt"
    if ck.exists():                           # resume after an interruption
        c = torch.load(ck, map_location=device, weights_only=False)
        model.load_state_dict(c["model"])
        opt.load_state_dict(c["opt"])
        state = c["state"]
        print(f"{a.name}: resuming at epoch {state['epoch']}")
    json.dump(vars(a) | {"n_train": int(len(tr["y"])), "n_train_pos": int(tr["y"].sum()),
                         "n_val": int(len(va["y"])), "features": int(tr["X"].shape[2])},
              open(out / "config.json", "w"), indent=2)
    Xt = torch.from_numpy((tr["X"] - norm[0]) / norm[1])
    yt, tt, mt = torch.from_numpy(tr["y"]), torch.from_numpy(tr["tte"]), torch.from_numpy(tr["mask"])
    g = torch.Generator().manual_seed(a.seed)
    while state["epoch"] < a.epochs and state["bad"] < a.patience:
        model.train()
        perm = torch.randperm(len(Xt), generator=g)
        losses = []
        for s in range(0, len(perm), 64):
            b = perm[s:s + 64]
            loss = anticipation_loss(model(Xt[b].to(device)), yt[b].to(device), tt[b].to(device), mt[b].to(device))
            opt.zero_grad()
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            losses.append(loss.item())
        probs = predict(model, va["X"], norm, device)
        n = va["mask"].sum(1).astype(int)
        val_ap = ccd_protocol([p[:k] for p, k in zip(probs, n)], va["y"], toa_frames(va),
                              n_frames_total=int(np.median(n)))["AP"]
        state["epoch"] += 1
        state["history"].append({"epoch": state["epoch"], "loss": float(np.mean(losses)), "val_AP": val_ap})
        if val_ap > state["best_ap"]:
            state["best_ap"], state["bad"] = val_ap, 0
            atomic_save({"model": model.state_dict(), "norm": norm, "epoch": state["epoch"]}, out / "best.pt")
        else:
            state["bad"] += 1
        atomic_save({"model": model.state_dict(), "opt": opt.state_dict(), "state": state}, ck)
        print(f"{a.name} epoch {state['epoch']}: loss {np.mean(losses):.4f} val_AP {val_ap:.4f}", flush=True)

    best = torch.load(out / "best.pt", map_location=device, weights_only=False)
    model.load_state_dict(best["model"])
    vp = predict(model, va["X"], norm, device)
    vn = va["mask"].sum(1).astype(int)
    th = threshold_for_recall([p[:k] for p, k in zip(vp, vn)], va["y"], toa_frames(va), 0.8)
    results = {"best_epoch": best["epoch"], "val_AP": state["best_ap"], "threshold_val_R80": th, "tests": {}}
    for t in a.tests:
        src, split = TEST_SETS[t]
        if src not in caches:
            continue
        data, meta = concat([select(src, split, caches=caches)], sensor_idx)
        if len(data["y"]) == 0:
            continue
        pr = predict(model, data["X"], norm, device)
        results["tests"][t] = evaluate(pr, data, meta, th, t)
        np.savez_compressed(out / f"pred_{t}.npz", probs=pr, clip_id=meta.clip_id.to_numpy().astype(str))
    tmp = out / "metrics.json.tmp"
    json.dump(results, open(tmp, "w"), indent=2, default=float)
    os.replace(tmp, out / "metrics.json")
    print(json.dumps({k: (v.get("AP") or v.get("mAP")) for k, v in results["tests"].items()}, indent=1))


if __name__ == "__main__":
    main()
    sys.stdout.flush()
    sys.stderr.flush()
    # results are already saved atomically; skip interpreter teardown, which aborted with
    # 0xC0000409 (CUDA teardown on Windows) after the first finished run
    os._exit(0)
