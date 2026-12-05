#!/usr/bin/env python3
"""ORB-SLAM3 (RGB-D, run/orbslam3/) on the Summit recordings, scored as the other systems.

    orbslam3_score.py <labels> <base_T_camera.txt> <run dir> [<run dir> ...]  > rows.csv

<labels>: an elevator bag's dump (.npz, levels as elevator_loops_snap.py makes them) or a round trip's
RR_labels.csv (top, bottom, between: count_loops.py). A run dir holds keyframes.txt (every keyframe of every map of
ORB-SLAM3's atlas: "map t x y z qx qy qz qw", the camera in its map's frame) and run.log, whose PLACE_RECOGNITION lines
are the loop closures and the map merges, each with the stamps of its two keyframes. Both count as closures.

A map's frame is the camera's at its first keyframe, on a ground robot standing on a floor: base_T_camera (the
camera's mounting) turns it into a gravity-aligned base frame, whose z is the height. Heights are comparable only
within one map: a level is placed if its keyframes are in the map that holds most of the first level's (`main`),
otherwise its height is left empty (the run kept it in a map of its own, unrelated to the others).

Columns: nodes (keyframes), maps (maps with keyframes), loops (closures and merges), cross_floor (between two
levels, or top and bottom), pairs, then the level heights (elevator) or the gap between the floors (round trip).
"""
import csv
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import count_loops as cl
import elevator_loops_snap as snap

PR = re.compile(r"PLACE_RECOGNITION (loop|merge) ([0-9.]+) ([0-9.]+)")


def read_run(run, base_T_camera):
    k = np.loadtxt(Path(run) / "keyframes.txt", ndmin=2)
    R = base_T_camera[:3, :3]
    z = (k[:, 2:5] @ R.T)[:, 2]
    stamp = {i: float(t) for i, t in enumerate(k[:, 1])}
    by_t = {round(float(t), 6): i for i, t in enumerate(k[:, 1])}
    loops = []
    for m in PR.finditer((Path(run) / "run.log").read_text(errors="replace")):
        a, b = by_t.get(round(float(m.group(2)), 6)), by_t.get(round(float(m.group(3)), 6))
        loops.append((m.group(1), a, b, float(m.group(2)), float(m.group(3))))
    return k[:, 0].astype(int), stamp, z, loops


def elevator(npz, base_T_camera, runs):
    rides = snap.el.rides(npz)
    seq, heights = snap.levels(rides)
    found, n = [0], 0
    for _, _, dz in rides:
        n += round(dz / snap.FLOOR_H)
        found.append(n)
    snap.START = -min(found)
    w = csv.writer(sys.stdout)
    w.writerow(["map", "nodes", "maps", "loops", "cross_floor", "pairs"] +
               [f"level{k}_height_m" for k in range(len(heights))])
    for run in runs:
        maps, stamp, z, loops = read_run(run, base_T_camera)
        lv = np.array([snap.level_at(seq, t) if snap.level_at(seq, t) is not None else -1 for t in stamp.values()])
        at = lambda t: snap.level_at(seq, t)
        cross = [(at(ta), at(tb)) for _, _, _, ta, tb in loops
                 if at(ta) is not None and at(tb) is not None and at(ta) != at(tb)]
        pairs = sorted({tuple(sorted(p)) for p in cross})
        first = maps[lv == 0]
        main = np.bincount(first).argmax() if len(first) else -1
        med = []
        for k in range(len(heights)):
            sel = (lv == k) & (maps == main)
            # placed: most of the level's keyframes are in the main map
            placed = sel.sum() > 0 and sel.sum() >= 0.5 * (lv == k).sum()
            med.append(f"{np.median(z[sel]) - np.median(z[(lv == 0) & (maps == main)]):.2f}" if placed else "")
        w.writerow([run, len(stamp), len(set(maps)), len(loops), len(cross), " ".join(f"{p}-{q}" for p, q in pairs)]
                   + med)


def roundtrip(labels, base_T_camera, runs):
    t, lab, zt = cl.labels(labels)
    gap_truth = np.median(zt[lab == "top"]) - np.median(zt[lab == "bottom"])
    w = csv.writer(sys.stdout)
    w.writerow(["map", "nodes", "maps", "loops", "cross_floor", "with_between", "cross_rate", "gap_m", "gap_truth_m"])
    for run in runs:
        maps, stamp, z, loops = read_run(run, base_T_camera)
        at = lambda s: lab[min(np.searchsorted(t, s), len(t) - 1)]
        kf = np.array([at(s) for s in stamp.values()])
        cross = sum(1 for _, _, _, ta, tb in loops if {at(ta), at(tb)} == {"top", "bottom"})
        between = sum(1 for _, _, _, ta, tb in loops if "between" in (at(ta), at(tb)))
        main = np.bincount(maps[kf == "bottom"]).argmax() if (kf == "bottom").any() else -1
        top, bottom = (kf == "top") & (maps == main), (kf == "bottom") & (maps == main)
        placed = top.sum() >= 0.5 * (kf == "top").sum() and top.any() and bottom.any()
        gap = f"{np.median(z[top]) - np.median(z[bottom]):.2f}" if placed else ""
        w.writerow([run, len(stamp), len(set(maps)), len(loops), cross, between,
                    f"{cross / len(loops):.3f}" if loops else "", gap, f"{gap_truth:.2f}"])


def main():
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    base_T_camera = np.loadtxt(sys.argv[2])
    (elevator if sys.argv[1].endswith(".npz") else roundtrip)(sys.argv[1], base_T_camera, sys.argv[3:])


if __name__ == "__main__":
    main()
