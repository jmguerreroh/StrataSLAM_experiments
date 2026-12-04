#!/usr/bin/env python3
"""RTAB-Map database -> cloud (x, y, z, level) and node heights, for the real-data figure candidates.

    rtab_export.py <rtabmap.db> <dump.npz> <out.npz>

Each node's LiDAR scan (Data.scan: zlib of float32 XYZI, scan_info: format, ranges, angles, max points, then the
3x4 local transform) is placed by the node's optimized pose, in the first node's frame; points between 0.6 m below and 1.4 m above the base are
kept (no ceilings), on a 5 cm voxel grid. A node's level is the elevator level of its stamp (elevator_loops_snap).
"""
import sqlite3
import sys
import zlib
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "baselines"))
import elevator_loops_snap as snap

el = snap.el


def main(db, npz, out):
    rides = el.rides(npz)
    seq, n, found = [], 0, [0]
    for a, b, dz in rides:
        n += round(dz / snap.FLOOR_H)
        found.append(n)
        seq.append((a, b, n))
    lo = min(found)
    c = sqlite3.connect(db)
    stamp = dict(c.execute("select id, stamp from Node"))
    ids, poses = c.execute("select opt_ids, opt_poses from Admin").fetchone()
    ids = np.frombuffer(zlib.decompress(ids), dtype=np.int32)
    P = np.frombuffer(zlib.decompress(poses), dtype=np.float32).reshape(-1, 3, 4).astype(float)
    pose = {int(i): P[k] for k, i in enumerate(ids)}
    first = min(pose, key=lambda i: stamp[i])  # express the map in the first node's frame, as StrataSLAM's
    R0, t0_ = pose[first][:, :3], pose[first][:, 3]
    pose = {i: np.c_[R0.T @ p[:, :3], R0.T @ (p[:, 3] - t0_)] for i, p in pose.items()}
    t0 = min(stamp.values())
    pts, kf = [], []
    for i, scan, info in c.execute("select id, scan, scan_info from Data where scan is not null"):
        if i not in pose:
            continue
        lv = el.level_at(seq, stamp[i])
        lv = -1 if lv is None else (lv - lo if seq and stamp[i] >= seq[0][0] else -lo)
        kf.append((stamp[i], pose[i][2, 3], lv))
        x = np.frombuffer(zlib.decompress(scan), dtype=np.float32).reshape(-1, 4)[:, :3].astype(float)
        L = np.frombuffer(info, dtype=np.float32)[7:19].astype(float).reshape(3, 4)
        b = x @ L[:, :3].T + L[:, 3]
        b = b[(b[:, 2] > -0.6) & (b[:, 2] < 1.4)]
        w = b @ pose[i][:, :3].T + pose[i][:, 3]
        pts.append(np.c_[w, np.full(len(w), lv)])
    q = np.vstack(pts)
    key = np.floor(q[:, :3] / 0.05).astype(np.int64)
    _, idx = np.unique(key, axis=0, return_index=True)
    np.savez_compressed(out, cloud=q[idx].astype(np.float32), kf=np.array(sorted(kf)), t0=t0)
    print(len(idx), "points", len(kf), "nodes")


if __name__ == "__main__":
    main(*sys.argv[1:4])
