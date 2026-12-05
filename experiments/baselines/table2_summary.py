#!/usr/bin/env python3
"""Table II summary: per system, over the ramp runs (prueba_00 up, prueba_03 down, RR round trip) and the elevator runs
(the 2026-11 elevator bag, E1-E4; ORB-SLAM3 only on the recordings with the camera, RR and E1-E4): runs joining the floors (any accepted cross-floor loop closure), runs completed
(map over >= 90 % of the run, not aborted), and the error of the upper floors' height (max over the upper floors of
|height above the lowest - floors x 3.92 m|), over the completed runs.

    table2_summary.py [<data/baselines dir>]

Reads real_collapse.csv, elevator_collapse.csv, ramp_roundtrip.csv and elevator_identical.csv from the directory
(default: experiments/data/baselines). Prints one LaTeX row per system: ramps joined, ramp error range (m),
elevator runs completed, elevator runs joined, elevator error range (m).
"""
import csv
import sys
from collections import defaultdict
from pathlib import Path

FLOOR = 3.92
B = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "data" / "baselines"
SYS = [("StrataSLAM 0.5.0", "floors", "StrataSLAM"),
       ("StrataSLAM 0.5.0", "floors+baro+RGB-D", "\\quad + barometer, RGB-D"),
       ("StrataSLAM 0.5.0", "single", "\\quad single map"),
       ("RTAB-Map 0.23.13", "ICP", "RTAB-Map, ICP"), ("RTAB-Map 0.23.13", "ICP+wheels", "\\quad + wheels"),
       ("RTAB-Map 0.23.13", "ICP+IMU", "\\quad + IMU"), ("KISS-SLAM 0.0.2", "LiDAR", "KISS-SLAM"),
       ("S-Graphs 2.0", None, "S-Graphs~2.0"), ("ORB-SLAM3 1.0", "RGB-D", "ORB-SLAM3, RGB-D")]


def key(r):
    for s, c, name in SYS:
        if r["system"].startswith(s.split(" 2.0")[0].split(" 0.")[0]) and (c is None or r["config"] == c):
            return name
    return None


ramps, elev = defaultdict(list), defaultdict(list)
for f, kind in ((B / "real_collapse.csv", "ramp"), (B / "ramp_roundtrip.csv", "ramp")):
    for r in csv.DictReader(f.read_text().splitlines()):
        k = key(r)
        done = r.get("coverage", "1") in ("", None) or float(r.get("coverage") or 1) >= 0.9
        ramps[k].append((int(r["cross_floor"] or 0) > 0, done, abs(float(r["gap_m"]) - FLOOR)))
for r in csv.DictReader((B / "elevator_collapse.csv").read_text().splitlines()):
    k = key(r)
    if not r["loops"]:
        elev[k].append((False, False, None))
        continue
    elev[k].append((int(r["cross_floor"]) > 0, True, abs(float(r["gap_m"]) - FLOOR)))
for r in csv.DictReader((B / "elevator_identical.csv").read_text().splitlines()):
    k = key(r)
    if not r["loops"]:
        elev[k].append((False, False, None))
        continue
    h = [float(x) for x in r["level_heights_m"].split()] if r["level_heights_m"].strip() else []
    done = float(r["coverage"]) >= 0.9 and len(h) == len(r["level_heights_m"].split(" ")) and all(r["level_heights_m"].split(" "))
    nlev = 3 if "E4" in r["bag"] else 2
    err = max(abs(h[i] - h[0] - i * FLOOR) for i in range(1, nlev)) if done and len(h) == nlev else None
    elev[k].append((int(r["cross_floor"]) > 0, done and err is not None, err))


def rng(v):
    v = sorted(x for x in v if x is not None)
    if not v:
        return "--"
    return f"{v[0]:.2f}" if len(v) == 1 or abs(v[-1] - v[0]) < 0.005 else f"{v[0]:.2f}--{v[-1]:.2f}"


for _, _, name in SYS:
    rp, ev = ramps[name], elev[name]
    print(f"{name} & {sum(j for j, _, _ in rp)}/{len(rp)} & {rng([e for _, d, e in rp if d])} & "
          f"{sum(d for _, d, _ in ev)}/{len(ev)} & {sum(j for j, _, _ in ev)}/{len(ev)} & {rng([e for _, d, e in ev if d])} \\\\")
