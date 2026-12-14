#!/usr/bin/env python3
"""evigs_transitions.py <elevator_vigs_batch out dir> > evigs_transitions.csv: one row per floor change of each map."""
import csv
import sys
from pathlib import Path

import yaml

w = csv.writer(sys.stdout)
w.writerow(["seq", "type", "from", "to", "delta_z", "continuous"])
for m in sorted((Path(sys.argv[1]) / "maps").iterdir()):
    t = m / "transitions.yaml"
    if not t.exists():
        continue
    for tr in (yaml.safe_load(t.read_text()) or {}).get("transitions") or []:
        w.writerow([m.name, tr["type"], tr["from"], tr["to"], repr(float(tr["delta_z"])), tr["continuous_tracking"]])
