#!/usr/bin/env python3
"""elevator_loops.py with each ride snapped to a whole number of floors of a measured height (default 3.92 m, the
Summit building's, from its stairs), so that the error of one IMU-integrated ride does not carry into the next level.

    elevator_loops_snap.py <dump.npz> <map> [<map> ...]  > rows.csv     (FLOOR_H env: the floor height, m)
"""
import os
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import elevator_loops as el

FLOOR_H = float(os.environ.get("FLOOR_H", "3.92"))


def levels(rides_):
    """[(t_start, t_end, level_after)], level heights: a level per whole number of floors reached, the lowest
    level 0."""
    n, seq, found = 0, [], {0}
    for a, b, dz in rides_:
        n += round(dz / FLOOR_H)
        found.add(n)
        seq.append((a, b, n))
    seq = [(a, b, f - min(found)) for a, b, f in seq]
    heights = [f * FLOOR_H for f in sorted(found)]
    return seq, heights


def rtabmap(db):
    """count_loops.rtabmap, with the heights from rtabmap_poses.txt (rtab_fill_poses.sh) when the database has no
    optimized poses (rtabmap died on SIGINT before saving them)."""
    stamp, loops, height = _rtabmap(db)
    f = Path(db).with_name("rtabmap_poses.txt")
    if not height and f.exists():
        p = np.loadtxt(f)
        height = {int(r[8]): float(r[3]) for r in p}
    return stamp, loops, height


_rtabmap = el.rtabmap
el.rtabmap = rtabmap
el.levels = levels
_level_at = el.level_at


def level_at(seq, t):
    lv = _level_at(seq, t)
    if lv == 0 and (not seq or t < seq[0][0]):
        return START
    return lv


if __name__ == "__main__":
    rides = el.rides(sys.argv[1])
    found = [0]
    n = 0
    for _, _, dz in rides:
        n += round(dz / FLOOR_H)
        found.append(n)
    START = 0 - min(found)
    el.level_at = level_at
    el.main()
