#!/usr/bin/env python3
"""Loop closures of a StrataSLAM map that join places at different heights of a GEODE stairwell.

    cross_height_loops.py <trajectory.tum> <map_dir> [<map_dir> ...]

Each loop's two keyframes are given the reference height at their stamps (nearest pose within 0.05 s); a loop joins
two heights when they differ by more than 1.5 m (half a storey of the ~3 m stairwell), the height gate's threshold.
Prints one line per map: levels, loops, loops with both ends matched, and those joining heights (worst difference).
"""
import csv
import sys
from pathlib import Path

import numpy as np

gt = np.loadtxt(sys.argv[1])
for m in map(Path, sys.argv[2:]):
    stamp, loops = {}, set()
    floors = sorted(m.glob("floor_*"))
    for d in floors:
        with open(d / "keyframes.csv") as f:
            for r in csv.DictReader(f):
                stamp[int(r["id"])] = int(r["stamp_ns"]) * 1e-9
        with open(d / "edges.csv") as f:
            loops |= {(int(e["from"]), int(e["to"])) for e in csv.DictReader(f) if e["type"] == "loop"}

    def z(t):
        i = int(np.clip(np.searchsorted(gt[:, 0], t), 1, len(gt) - 1))
        j = i if abs(gt[i, 0] - t) < abs(gt[i - 1, 0] - t) else i - 1
        return gt[j, 3] if abs(gt[j, 0] - t) < 0.05 else None

    dz = [abs(z(stamp[a]) - z(stamp[b])) for a, b in loops if z(stamp[a]) is not None and z(stamp[b]) is not None]
    cross = [d for d in dz if d > 1.5]
    print(f"{m.name}: levels {len(floors)}, loops {len(loops)}, matched {len(dz)}, joining heights {len(cross)}"
          + (f" (worst {max(cross):.1f} m)" if cross else ""))
