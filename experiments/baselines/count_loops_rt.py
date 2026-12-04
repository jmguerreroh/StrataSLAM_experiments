#!/usr/bin/env python3
"""count_loops.py with the rtabmap_poses.txt fallback of elevator_loops_snap.py (for RR). Same arguments.

    count_loops_rt.py <labels.csv> <map> [<map> ...]  > rows.csv
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import count_loops
import elevator_loops_snap as snap

count_loops.rtabmap = snap.rtabmap
count_loops.main()
