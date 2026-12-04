#!/usr/bin/env python3
"""KISS-SLAM on an elevator bag, scored as elevator_loops_snap.py scores the other systems.

    kiss_elevator.py <dump.npz> <slam_output run dir> [...]  > rows.csv

KISS-SLAM's loop closures are the edges of local_maps/local_map_graph.g2o between non-consecutive local maps. Local map
k spans the scans between the k-th and (k+1)-th FIX lines of trajectory.g2o (its fine-grained optimization fixes one
pose at the end of each local map); a closure end takes the level most of its local map's scans are on (none if a
ride or another level holds more than a fifth of them). Level heights: median height of the poses (<seq>_poses_tum.txt) on each level.
"""
import csv
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import elevator_loops_snap as snap

el = snap.el


def main():
    rides = el.rides(sys.argv[1])
    seq, heights = snap.levels(rides)
    found, n = [0], 0
    for _, _, dz in rides:
        n += round(dz / snap.FLOOR_H)
        found.append(n)
    snap.START = -min(found)
    w = csv.writer(sys.stdout)
    w.writerow(["map", "poses", "loops", "cross_floor", "pairs"] + [f"level{k}_height_m" for k in range(len(heights))])
    for run in sys.argv[2:]:
        run = Path(run)
        p = np.loadtxt(next(run.glob("*_poses_tum.txt")))
        lv = np.array([snap.level_at(seq, t) if snap.level_at(seq, t) is not None else -1 for t in p[:, 0]])
        graph = (run / "local_maps" / "local_map_graph.g2o").read_text().splitlines()
        loops = [(int(f[1]), int(f[2])) for f in map(str.split, graph)
                 if f and f[0] == "EDGE_SE3:QUAT" and abs(int(f[1]) - int(f[2])) != 1]
        traj = (run / "trajectory.g2o").read_text().splitlines()
        fix = [int(f[1]) for f in map(str.split, traj) if f and f[0] == "FIX"] + [len(p)]

        def level(k, lv=lv, fix=fix):
            v, c = np.unique(lv[fix[k]:fix[k + 1] + 1], return_counts=True)
            return int(v[np.argmax(c)]) if v[np.argmax(c)] >= 0 and c.max() >= 0.8 * c.sum() else None

        lm = {k: level(k) for k in {x for e in loops for x in e}}
        cross = [(a, b) for a, b in loops if None not in (lm[a], lm[b]) and lm[a] != lm[b]]
        pairs = sorted({tuple(sorted((lm[a], lm[b]))) for a, b in cross})
        med = [f"{np.median(p[lv == k, 3]):.2f}" if np.any(lv == k) else "" for k in range(len(heights))]
        w.writerow([str(run), len(p), len(loops), len(cross), " ".join(f"{x}-{y}" for x, y in pairs)] + med)


if __name__ == "__main__":
    main()
