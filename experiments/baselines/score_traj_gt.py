#!/usr/bin/env python3
"""Trajectories of other systems against a public sequence's reference, as score_public_gt.py scores StrataSLAM.

  score_traj_gt.py <out.csv> <system>:<name>:<trajectory>:<converted_dir> [...]

A trajectory is a TUM file (KISS-SLAM's <seq>_poses_tum.txt) or an RTAB-Map database (*.db: its optimized nodes,
stamped; rtabmap_poses.txt next to it when the database kept no optimized graph). Its poses are matched to the reference (<converted_dir>/trajectory.tum) at their stamps and aligned to it in
4 DoF (yaw and translation). Writes per row the ATE and its maximum, the RMSE and maximum of the height error, the poses
matched, and the fraction of the reference's duration the matched poses cover.
"""
import csv
import sqlite3
import sys
import zlib
from pathlib import Path

import numpy as np
from strataslam_tools import evaluation as ev


def rtabmap_poses(db: str) -> np.ndarray:
    """(stamp s, x, y, z) of the optimized nodes of an RTAB-Map database."""
    c = sqlite3.connect(db)
    stamp = dict(c.execute("select id, stamp from Node"))
    ids, poses = c.execute("select opt_ids, opt_poses from Admin").fetchone()
    if ids is None:  # rtabmap died on SIGINT before saving its graph: rtab_fill_poses.sh re-optimized it
        p = np.loadtxt(Path(db).with_name("rtabmap_poses.txt"))
        return p[np.argsort(p[:, 0])][:, :4]
    ids = np.frombuffer(zlib.decompress(ids), dtype=np.int32)
    p = np.frombuffer(zlib.decompress(poses), dtype=np.float32).reshape(-1, 3, 4)
    return np.array(sorted((stamp[int(i)], *p[k, :, 3]) for k, i in enumerate(ids) if int(i) in stamp))


def score(traj: str, ref_dir: Path) -> dict:
    gt = ev.read_tum(str(ref_dir / "trajectory.tum"))
    est = rtabmap_poses(traj) if traj.endswith(".db") else np.loadtxt(traj)[:, :4]
    matched = [(r, ev.interpolate(gt, r[0])) for r in est]
    stamps = np.array([r[0] for r, g in matched if g is not None])
    p = np.array([r[1:4] for r, g in matched if g is not None])
    q = np.array([g[0] for _, g in matched if g is not None])
    th, t = ev.align_4dof(p, q)
    c, s = np.cos(th), np.sin(th)
    p = (np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]) @ p.T).T + t
    err, dz = np.linalg.norm(p - q, axis=1), p[:, 2] - q[:, 2]
    g = np.loadtxt(ref_dir / "trajectory.tum")
    return {
        "ate_m": round(float(np.sqrt(np.mean(err**2))), 3),
        "ate_max_m": round(float(err.max()), 3),
        "height_rmse_m": round(float(np.sqrt(np.mean(dz**2))), 3),
        "height_max_m": round(float(np.abs(dz).max()), 3),
        "poses": len(p),
        "coverage": round(float(np.ptp(stamps) / np.ptp(g[:, 0])), 3),
    }


def main() -> None:
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    rows = []
    for arg in sys.argv[2:]:
        system, name, traj, ref_dir = arg.split(":")
        rows.append({"system": system, "sequence": name, **score(traj, Path(ref_dir))})
        print(rows[-1])
    with open(sys.argv[1], "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
