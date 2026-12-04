#!/usr/bin/env python3
"""Loop closures between floors joined by an elevator, in a Summit bag, for RTAB-Map, S-Graphs and StrataSLAM maps.

    elevator_loops.py <dump.npz from dump_bag.py> <map> [<map> ...]  > rows.csv

Floors without any SLAM: an elevator ride is a stretch of at least MIN_STILL s with the wheels still (|v|, |w| below
STILL) over which the IMU's vertical specific force, rotated by its orientation and with the median of the stretch's
first and last 1.5 s removed, integrates twice (vertical speed forced to 0 at both ends, linearly) to more than
MIN_RIDE m with a peak vertical speed above MIN_SPEED m/s. Each ride moves to the level whose height
(the sum of the rides so far) is nearest, within LEVEL_TOL, or to a new one; the instants of a ride belong to no
level. A map is read as in count_loops.py (RTAB-Map database, StrataSLAM map directory or S-Graphs dump); a loop
closure is cross-floor when its two ends are on different levels. Also writes each level's median keyframe height.
"""
import csv
import sys

import numpy as np
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from pathlib import Path

from count_loops import rtabmap, sgraphs, strataslam

STILL, MIN_STILL, MIN_RIDE, MIN_SPEED, LEVEL_TOL = 0.005, 8.0, 1.5, 0.4, 1.5


def rides(npz):
    d = np.load(npz)
    imu, odo = d["imu"], d["odom"]
    still = (np.abs(odo[:, 3]) < STILL) & (np.abs(odo[:, 4]) < STILL)
    az_w = R.from_quat(imu[:, 1:5]).apply(imu[:, 5:8])[:, 2]
    out, i = [], 0
    while i < len(odo):
        if not still[i]:
            i += 1
            continue
        j = i
        while j + 1 < len(odo) and still[j + 1]:
            j += 1
        a, b = odo[i, 0], odo[j, 0]
        if b - a >= MIN_STILL:
            m = (imu[:, 0] >= a) & (imu[:, 0] <= b)
            t, az = imu[m, 0], az_w[m]
            ends = (t < a + 1.5) | (t > b - 1.5)
            az = az - np.median(az[ends])
            dt = np.diff(t, prepend=t[0])
            vz = np.cumsum(az * dt)
            vz -= vz[-1] * (t - t[0]) / (t[-1] - t[0])  # the cabin is still at both ends: zero vertical speed
            dz = float(np.sum(vz * dt))
            if abs(dz) > MIN_RIDE and np.abs(vz).max() > MIN_SPEED:
                out.append((a, b, dz))
        i = j + 1
    return out


def levels(rides_):
    """[(t_start, t_end, level_after)], level heights."""
    heights, cur, h, seq = [0.0], 0, 0.0, []
    for a, b, dz in rides_:
        h = heights[cur] + dz
        k = int(np.argmin([abs(h - x) for x in heights]))
        if abs(heights[k] - h) > LEVEL_TOL:
            heights.append(h)
            k = len(heights) - 1
        cur = k
        seq.append((a, b, cur))
    return seq, heights


def level_at(seq, t):
    lv = 0
    for a, b, k in seq:
        if t < a:
            return lv
        if t <= b:
            return None
        lv = k
    return lv


def main():
    rd = rides(sys.argv[1])
    seq, heights = levels(rd)
    for a, b, dz in rd:
        print(f"# ride {a:.1f}-{b:.1f} (bag clock) IMU {dz:+.2f} m", file=sys.stderr)
    w = csv.writer(sys.stdout)
    w.writerow(["map", "nodes", "loops", "cross_floor", "pairs"] + [f"level{k}_height_m" for k in range(len(heights))])
    for m in sys.argv[2:]:
        stamp, loops, height = (rtabmap(m) if m.endswith(".db") else sgraphs(m) if Path(m, "graph.g2o").exists()
                                else strataslam(m))
        lv = {i: level_at(seq, s) for i, s in stamp.items()}
        cross = [(a, b) for a, b in loops if lv.get(a) is not None and lv.get(b) is not None and lv[a] != lv[b]]
        pairs = sorted({tuple(sorted((lv[a], lv[b]))) for a, b in cross})
        med = []
        for k in range(len(heights)):
            z = [height[i] for i in height if lv.get(i) == k]
            med.append(f"{np.median(z):.2f}" if z else "")
        w.writerow([m, len(stamp), len(loops), len(cross), " ".join(f"{p}-{q}" for p, q in pairs)] + med)


if __name__ == "__main__":
    main()
