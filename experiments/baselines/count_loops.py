#!/usr/bin/env python3
"""Loop closures between the two identical stacked floors of a Summit bag, for RTAB-Map and StrataSLAM maps.

    count_loops.py <labels.csv from floor_labels.py> <map> [<map> ...]  > rows.csv

A map is an RTAB-Map database (*.db), a StrataSLAM map directory or an S-Graphs dump (`/s_graphs/dump`, a directory
with graph.g2o; its loop closures are its EDGE_LOOP_CLOSURE edges, and any keyframe-keyframe edge between keyframes
that are not consecutive in time). Every accepted loop closure takes, at each end,
the floor of the instant its node or keyframe was taken (the independent labels: 'top', 'bottom', 'between'); it is
cross-floor when one end is 'top' and the other 'bottom'. RTAB-Map's loop closures are its links of type 1-4
(global, local space, local time, user); StrataSLAM's the edges of type loop. Also writes, per map, the height gap
between the floors in the final map: median height of the 'top' nodes minus that of the 'bottom' ones (the labels'
gap is the wheel x pitch height), so a collapse shows as a gap pulled towards 0.
"""
import csv
import sqlite3
import sys
import zlib
from itertools import pairwise
from pathlib import Path

import numpy as np
import yaml
from scipy.spatial.transform import Rotation as R


def labels(path):
    rows = list(csv.DictReader(Path(path).read_text().splitlines()))
    t = np.array([float(r["t"]) for r in rows])
    lab = np.array([r["label"] for r in rows])
    z = np.array([float(r["z"]) for r in rows])
    return t, lab, z


def rtabmap(db):
    c = sqlite3.connect(db)
    stamp = dict(c.execute("select id, stamp from Node"))
    loops = [(a, b) for a, b, ty in c.execute("select from_id, to_id, type from Link") if 1 <= ty <= 4]
    loops = list({tuple(sorted(p)) for p in loops})
    ids, poses = c.execute("select opt_ids, opt_poses from Admin").fetchone()
    height = {}
    if ids:
        ids = np.frombuffer(zlib.decompress(ids), dtype=np.int32)  # zlib-compressed raw arrays
        p = np.frombuffer(zlib.decompress(poses), dtype=np.float32).reshape(-1, 3, 4)
        height = {int(i): float(p[k, 2, 3]) for k, i in enumerate(ids)}
    return stamp, loops, height


def strataslam(mapdir):
    stamp, height, loops = {}, {}, []
    for d in sorted(Path(mapdir).glob("floor_*")):
        m = yaml.safe_load((d / "metadata.yaml").read_text())
        P = np.eye(4)
        P[:3, :3] = R.from_euler("z", float(m["placement"]["theta"])).as_matrix()
        P[:3, 3] = m["placement"]["t"]
        for r in csv.DictReader((d / "keyframes.csv").read_text().splitlines()):
            i = int(r["id"])
            stamp[i] = int(r["stamp_ns"]) * 1e-9
            height[i] = float((P @ np.r_[float(r["x"]), float(r["y"]), float(r["z"]), 1.0])[2])
        loops += [(int(e["from"]), int(e["to"])) for e in csv.DictReader((d / "edges.csv").read_text().splitlines())
                  if e["type"] == "loop"]
    return stamp, sorted(set(loops)), height


def sgraphs(dump):
    stamp, height = {}, {}
    for d in Path(dump, "keyframes").iterdir():
        lines = (d / "kf_data.txt").read_text().split("\n")
        i = int(next(line.split()[1] for line in lines if line.startswith("id ")))
        stamp[i] = int(lines[0].split()[2]) * 1e-9
        height[i] = float(lines[3].split()[3])  # estimate, third row, translation
    order = sorted(stamp, key=stamp.get)
    nxt = {a: b for a, b in pairwise(order)}
    loops = []
    for line in Path(dump, "graph.g2o").read_text().splitlines():
        f = line.split()
        if f and f[0] in ("EDGE_SE3:QUAT", "EDGE_LOOP_CLOSURE"):
            a, b = int(f[1]), int(f[2])
            if a in stamp and b in stamp and nxt.get(a) != b and nxt.get(b) != a:
                loops.append(tuple(sorted((a, b))))
    return stamp, sorted(set(loops)), height


def main():
    t, lab, z = labels(sys.argv[1])
    gap_truth = np.median(z[lab == "top"]) - np.median(z[lab == "bottom"])
    w = csv.writer(sys.stdout)
    w.writerow(["map", "nodes", "loops", "cross_floor", "with_between", "cross_rate", "gap_m", "gap_truth_m"])
    for m in sys.argv[2:]:
        stamp, loops, height = (rtabmap(m) if m.endswith(".db") else
                                 sgraphs(m) if Path(m, "graph.g2o").exists() else strataslam(m))
        at = {i: lab[min(np.searchsorted(t, s), len(t) - 1)] for i, s in stamp.items()}
        cross = sum(1 for a, b in loops if {at[a], at[b]} == {"top", "bottom"})
        between = sum(1 for a, b in loops if "between" in (at[a], at[b]))
        top = [h for i, h in height.items() if at.get(i) == "top"]
        bottom = [h for i, h in height.items() if at.get(i) == "bottom"]
        gap = np.median(top) - np.median(bottom) if top and bottom else float("nan")
        w.writerow([m, len(stamp), len(loops), cross, between, f"{cross / len(loops):.3f}" if loops else "",
                    f"{gap:.2f}", f"{gap_truth:.2f}"])


if __name__ == "__main__":
    main()
