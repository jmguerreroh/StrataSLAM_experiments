#!/usr/bin/env python3
"""Runs StrataSLAM offline (one thread) on every Elevator-VIGS sequence and scores it with the dataset's protocol.

  elevator_vigs_batch.py <Elevator-VIGS-ros2 dir> <profile.yaml> <out_dir> [--jobs 8] [--domain-base 40] [Seq ...]

The protocol is the dataset authors' (Elevator-VIGS paper, arXiv 2609.23491, Appendix D.1), so the numbers compare
with their Table 9. Real sequences: the median height of the method's poses inside each still window of
control_points.json; with none inside, the nearest pose within 5 s of the window; with none, the sequence fails.
One-way, the B1 -> C1 rise against the laser-measured H; round trip, the B1 -> B2 height against zero. Heights are
along the method's own gravity, so no alignment is needed. Simulated sequences: keyframe ATE after a similarity
(Sim(3)) alignment of the whole trajectory against the exact one (also after SE(3), ate_se3_m), and the number of
levels mapped against the number of distinct floors visited.

StrataSLAM keeps one frame per floor; its keyframes are placed in one continuous frame with each floor's
`placement` (where the odometry left the floor, ADR-0064), which is the trajectory the method itself estimated.
Writes <out_dir>/results.csv and prints a table.
"""

import argparse
import csv
import json
import os
import queue
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import yaml

# H of the one-way real sequences, laser-measured (dataset README, table "Real-world").
H = {"Office1": 14.27, "Office2": 16.78, "Station1": -7.29, "Residential1": 19.79, "Residential2": 49.98,
     "Campus1": 13.65, "Campus2": 15.07, "Campus3": 15.97}
NEAREST_MAX_S = 5.0  # a window with no pose takes the nearest one within this (Appendix D.1)


def domain_pool(base: int, jobs: int) -> queue.Queue[int]:
    """One ROS_DOMAIN_ID per worker, taken by a run and given back when it ends: no two runs at a time share one.
    Domains above 101 are refused: from 102 the DDS ports fall in the ephemeral range (32768-60999), where another
    program can hold one and a run hangs."""
    if base < 0 or base + jobs - 1 > 101:
        raise SystemExit(f"ROS_DOMAIN_ID {base}-{base + jobs - 1}: keep them within 0-101")
    pool: queue.Queue[int] = queue.Queue()
    for d in range(base, base + jobs):
        pool.put(d)
    return pool


def with_domain(pool: queue.Queue[int], f, *args):
    d = pool.get()
    try:
        return f(*args, d)
    finally:
        pool.put(d)


def run(seq_dir: Path, profile: Path, out: Path, domain: int) -> Path:
    name = f"{seq_dir.parent.name}_{seq_dir.name}"
    prof = yaml.safe_load(profile.read_text())
    prof["output"]["map_dir"] = str(out / "maps" / name)
    prof.setdefault("runtime", {})["threads"] = 1
    p = out / "profiles" / f"{name}.yaml"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(yaml.safe_dump(prof, sort_keys=False))
    log = out / "logs" / f"{name}.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    if not (out / "maps" / name / "manifest.yaml").exists():
        with open(log, "w") as f:
            subprocess.run(["ros2", "launch", "strataslam_ros", "strataslam.launch.py", f"profile:={p}",
                            f"bag:={seq_dir / 'bag'}"], stdout=f, stderr=subprocess.STDOUT, check=False,
                           env={**os.environ, "ROS_DOMAIN_ID": str(domain), "RCUTILS_COLORIZED_OUTPUT": "0"})
    return out / "maps" / name


def placed_keyframes(map_dir: Path) -> tuple[np.ndarray, int]:
    """Rows t, x, y, z, qx, qy, qz, qw in one continuous frame; and the number of floors."""
    manifest = yaml.safe_load((map_dir / "manifest.yaml").read_text())
    rows = []
    for fl in manifest["floors"]:
        meta = yaml.safe_load((map_dir / fl["dir"] / "metadata.yaml").read_text())
        pl = meta.get("placement") or {"theta": 0.0, "t": [0.0, 0.0, 0.0]}
        c, s = np.cos(pl["theta"]), np.sin(pl["theta"])
        R = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
        t = np.asarray(pl["t"])
        kf = np.loadtxt(map_dir / fl["dir"] / "keyframes.csv", delimiter=",", skiprows=1, ndmin=2)
        for r in kf:
            p = R @ r[3:6] + t
            # orientation is not needed for heights; ATE uses positions only
            rows.append([r[1] * 1e-9, *p, 0, 0, 0, 1])
    return np.array(sorted(rows)), len(manifest["floors"])


def height_at(kf: np.ndarray, window: list[float]) -> tuple[float, float]:
    """Median height of the keyframes in the window; else of the nearest one (nan beyond NEAREST_MAX_S).
    Also the gap in seconds (0 when the window holds keyframes)."""
    t0, t1 = window
    inside = kf[(kf[:, 0] >= t0) & (kf[:, 0] <= t1)]
    if len(inside):
        return float(np.median(inside[:, 3])), 0.0
    gap = np.minimum(np.abs(kf[:, 0] - t0), np.abs(kf[:, 0] - t1))
    i = int(np.argmin(gap))
    return (float(kf[i, 3]) if gap[i] <= NEAREST_MAX_S else float("nan")), float(gap[i])


def ate(est: np.ndarray, gt: np.ndarray, scale: bool) -> float:
    """RMSE of the positions after the least-squares (Umeyama) SE(3) or, with scale, Sim(3) alignment."""
    g = np.column_stack([np.interp(est[:, 0], gt[:, 0], gt[:, k]) for k in (1, 2, 3)])
    ok = (est[:, 0] >= gt[0, 0]) & (est[:, 0] <= gt[-1, 0])
    p, q = est[ok, 1:4], g[ok]
    P, Q = p - p.mean(0), q - q.mean(0)
    U, S, Vt = np.linalg.svd(Q.T @ P / len(P))
    D = np.diag([1, 1, np.sign(np.linalg.det(U @ Vt))])
    Rm = U @ D @ Vt
    s = np.trace(np.diag(S) @ D) / np.mean(np.sum(P**2, axis=1)) if scale else 1.0
    d = np.linalg.norm(s * P @ Rm.T - Q, axis=1)
    return float(np.sqrt(np.mean(d**2)))


def score(seq_dir: Path, map_dir: Path) -> dict:
    row = {"arm": seq_dir.parent.name, "seq": seq_dir.name}
    if not (map_dir / "manifest.yaml").exists():
        row["status"] = "no map"
        return row
    kf, floors = placed_keyframes(map_dir)
    row.update(status="ok", keyframes=len(kf), levels=floors)
    if seq_dir.parent.name == "real":
        cp = json.loads((seq_dir / "control_points.json").read_text())
        w = cp["control_points"]
        zb, gb = height_at(kf, w["B1"])
        if cp["kind"] == "loopopen":
            zc, gc = height_at(kf, w["C1"])
            row.update(kind="one-way", truth_m=H[seq_dir.name], est_m=zc - zb, err_m=abs(zc - zb - H[seq_dir.name]),
                       gap_s=max(gb, gc))
            if np.isnan(row["err_m"]):
                row["status"] = "no pose at a control point"
        else:
            z2, g2 = height_at(kf, w["B2"])
            row.update(kind="round trip", truth_m=0.0, est_m=z2 - zb, err_m=abs(z2 - zb), gap_s=max(gb, g2))
            if np.isnan(row["err_m"]):
                row["status"] = "no pose at a control point"
    else:
        gt = np.loadtxt(seq_dir / "trajectory.tum", ndmin=2)
        fl = np.loadtxt(seq_dir / "floors.csv", delimiter=",", skiprows=1, ndmin=2)
        row.update(kind="sim", ate_m=ate(kf, gt, scale=True), ate_se3_m=ate(kf, gt, scale=False),
                   true_levels=len(np.unique(fl[:, 1])))
    return row


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("root", type=Path)
    ap.add_argument("profile", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--domain-base", type=int, default=40, help="ROS_DOMAIN_ID of the first worker (one per worker)")
    ap.add_argument("seqs", nargs="*")
    a = ap.parse_args()
    seqs = sorted(p for arm in ("real", "sim") for p in (a.root / arm).iterdir() if (p / "bag").exists())
    if a.seqs:
        seqs = [s for s in seqs if s.name in a.seqs]
    pool = domain_pool(a.domain_base, a.jobs)
    with ThreadPoolExecutor(max_workers=a.jobs) as ex:
        maps = list(ex.map(lambda s: with_domain(pool, run, s, a.profile, a.out), seqs))
    rows = [score(s, m) for s, m in zip(seqs, maps)]
    keys = ["arm", "seq", "status", "kind", "keyframes", "levels", "true_levels", "truth_m", "est_m", "err_m",
            "gap_s", "ate_m", "ate_se3_m"]
    with open(a.out / "results.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in keys})
    for r in rows:
        print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()})


if __name__ == "__main__":
    main()
