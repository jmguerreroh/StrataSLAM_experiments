#!/usr/bin/env python3
"""Export an S-Graphs dump (`/s_graphs/dump`) of a Summit bag for the paper's real-collapse figure.

    export_sgraphs.py <dump dir> <labels.csv> <t0 (s, bag clock)> <out.npz>

Writes: `cloud` (N x 4: x, y, z in the map frame and the reference floor of the keyframe that saw the point:
0 top, 1 between, 2 bottom; voxel 0.1 m), `kf` (time from t0, optimized height, odometry height, reference floor)
and `loops` (time and height of both ends of every loop closure, and 1 when it is cross-floor).
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from count_loops import labels, sgraphs

CODE = {"top": 0, "between": 1, "bottom": 2}


def matrix(lines):
    return np.array([[float(v) for v in line.split()[-4:]] for line in lines])


def read_pcd(path):
    with open(path, "rb") as f:
        n = 0
        while True:
            line = f.readline().decode().strip()
            if line.startswith("POINTS"):
                n = int(line.split()[1])
            if line.startswith("DATA"):
                assert line.split()[1] == "binary", path
                break
        return np.frombuffer(f.read(16 * n), dtype=np.float32).reshape(n, 4)[:, :3]


def main():
    dump, lab_path, t0, out = Path(sys.argv[1]), sys.argv[2], float(sys.argv[3]), sys.argv[4]
    t, lab, _ = labels(lab_path)
    stamp, loops, height = sgraphs(dump)
    at = {i: CODE[lab[min(np.searchsorted(t, s), len(t) - 1)]] for i, s in stamp.items()}
    pts, kf = [], []
    for d in Path(dump, "keyframes").iterdir():
        lines = (d / "kf_data.txt").read_text().split("\n")
        i = int(next(line.split()[1] for line in lines if line.startswith("id ")))
        est, odo = matrix(lines[1:5]), matrix(lines[5:9])
        p = read_pcd(d / "cloud.pcd")
        p = p[np.isfinite(p).all(1)] @ est[:3, :3].T + est[:3, 3]
        pts.append(np.c_[p, np.full(len(p), at[i])])
        kf.append((stamp[i] - t0, height[i], odo[2, 3], at[i]))
    c = np.concatenate(pts)
    _, keep = np.unique(np.floor(c[:, :3] / 0.1).astype(np.int64), axis=0, return_index=True)
    lp = [(stamp[a] - t0, height[a], stamp[b] - t0, height[b], float({at[a], at[b]} == {0, 2})) for a, b in loops]
    np.savez_compressed(out, cloud=c[keep].astype(np.float32), kf=np.array(sorted(kf)), loops=np.array(lp))


if __name__ == "__main__":
    main()
