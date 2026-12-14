#!/usr/bin/env python3
"""The guard comparison on the Summit recordings: per recording and guard, the loop closures between floors.

    height_gate_real.py <dir of run/strataslam/run_gate.sh>  > height_gate_real.csv

<dir> holds <rec>_nogate and <rec>_gate (StrataSLAM maps, every floor in one graph, without a guard and with the
1.5 m height gate) and labels/ (the independent floors: wheels and IMU). The elevator recordings are scored by
elevator_loops_snap.py, the round trip by count_loops_rt.py and the one-way ramps by count_loops.py.
upper_floor_height_err_m: the largest |height of an upper floor above the lowest - floors x 3.92 m| (Table II).
"""
import csv
import io
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FLOOR = 3.92
BAGS = {"P00": "prueba_00", "P03": "prueba_03", "RR": "summit_20261202_161738",
        "EA": "summit_20261110_150200_ascensor", "E1": "summit_20261130_101934_E1",
        "E2": "summit_20261201_114831_E2", "E3": "summit_20261203_120119_E3", "E4": "summit_20261203_113920_E4"}
GUARDS = {"nogate": "none", "gate": "1.5 m height gate"}


def run(d, script, *args):
    out = subprocess.run([sys.executable, str(HERE / script), *args], cwd=d, capture_output=True, text=True,
                         check=True).stdout
    return next(csv.DictReader(io.StringIO("\n".join(ln for ln in out.splitlines() if not ln.startswith("#")))))


def version(d, m):
    """The StrataSLAM version that wrote the map, from its manifest."""
    for ln in (d / m / "manifest.yaml").read_text().splitlines():
        if ln.startswith("strataslam_version:"):
            return ln.split(":", 1)[1].strip()
    raise ValueError(f"{m}: no strataslam_version in its manifest")


def row(d, rec, guard):
    m = f"{rec}_{guard}"
    if rec in ("P00", "P03"):
        r = run(d, "count_loops.py", f"labels/{rec}_labels.csv", m)
        err = abs(float(r["gap_m"]) - FLOOR)
    elif rec == "RR":
        r = run(d, "count_loops_rt.py", "labels/RR_labels.csv", m)
        err = abs(float(r["gap_m"]) - FLOOR)
    else:
        r = run(d, "elevator_loops_snap.py", f"labels/{rec}.npz", m)
        lv = [float(r[k]) for k in r if k.startswith("level") and r[k]]
        err = max(abs(h - lv[0] - FLOOR * i) for i, h in enumerate(lv) if i)
    return {"bag": BAGS[rec], "system": f"StrataSLAM {version(d, m)}", "config": "one graph", "guard": GUARDS[guard],
            "nodes": r["nodes"], "loops": r["loops"], "cross_floor": r["cross_floor"],
            "upper_floor_height_err_m": f"{err:.2f}"}


def main():
    d = Path(sys.argv[1]).resolve()
    rows = [row(d, rec, guard) for rec in BAGS for guard in GUARDS]
    w = csv.DictWriter(sys.stdout, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)


if __name__ == "__main__":
    main()
