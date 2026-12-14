#!/usr/bin/env python3
"""Per-run CSVs of the identical-floor campaign (2026-12-04), in the format of the experiments' baselines CSVs.

    build_runs.py [--strataslam-only] <campaign dir> [<out dir> [<ablation dir>]]
        -> <out dir>/elevator_identical.csv (E1-E4), <out dir>/ramp_roundtrip.csv (RR)

<campaign dir> holds the runs (run/ makes them): labels/<bag>.npz and labels/RR_labels.csv (run/dump_labels.sh),
strata/<bag>_{floors,single} (run/strataslam/), rtabmap/runs/<bag>_<none|odom|imu>_r<n>/rtabmap.db (run/rtabmap/),
sgraphs/runs/sg_<bag>_r<n>/dump (run/sgraphs/), kiss/<bag>/ (run/kiss/) and orbslam3/<bag>_r<n>/ with
orbslam3/<bag>.base_T_camera.txt (run/orbslam3/). <out dir> defaults to experiments/data/baselines.

E1-E4 scored by elevator_loops_snap.py (StrataSLAM's online placement; RTAB-Map's optimized graph, re-optimized by
rtab_fill_poses.sh when rtabmap did not save it; S-Graphs' dump), KISS-SLAM by kiss_elevator.py, ORB-SLAM3 by
orbslam3_score.py; RR by count_loops.py on floor_labels_roundtrip.py's labels (ORB-SLAM3: orbslam3_score.py). coverage: span of the map's node stamps over the bag's duration; a run that
aborts has no row values.

With <ablation dir> (the sensor ablation's output, sensor_ablation.py), the StrataSLAM rows with all the sensors
(LiDAR, wheels, IMU, barometer, camera) follow: config floors+baro+RGB-D from its maps/<bag>_LWIBC (E3b and E4b are
the E3 and E4 recordings), and single+baro+RGB-D from strata/E4_LWIBC_single (E4 as one map with the same sensors).

With --strataslam-only, StrataSLAM's rows alone, for a campaign that maps StrataSLAM again and keeps the other systems'
rows: they take the place of StrataSLAM's rows of data/baselines/, matched by bag, config and run.
"""
import csv
import io
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import count_loops as cl

ONLY = "--strataslam-only" in sys.argv  # StrataSLAM's rows alone
ARGS = [a for a in sys.argv[1:] if a != "--strataslam-only"]
H = Path(ARGS[0]).resolve() if len(ARGS) > 0 else None  # the campaign dir
OUT = Path(ARGS[1]) if len(ARGS) > 1 else HERE.parent / "data" / "baselines"
ABL = Path(ARGS[2]).resolve() if len(ARGS) > 2 else None  # the sensor ablation's dir
ABL_MAP = {"E1": "E1", "E2": "E2", "E3": "E3b", "E4": "E4b", "RR": "RR"}
ALL = "+baro+RGB-D"
BAGS = {"E1": "summit_20261130_101934_E1", "E2": "summit_20261201_114831_E2", "E3": "summit_20261203_120119_E3",
        "E4": "summit_20261203_113920_E4", "RR": "summit_20261202_161738"}
CFG = {"none": "ICP", "odom": "ICP+wheels", "imu": "ICP+IMU"}
ORB = "ORB-SLAM3 1.0"


def run(script, *args):
    cmd = [sys.executable, str(HERE / script), *args]
    return list(csv.DictReader(io.StringIO(subprocess.run(cmd, cwd=H, capture_output=True, text=True,
                                                          check=True).stdout)))


def coverage(bag, stamps):
    o = np.load(H / "labels" / f"{bag}.npz")["odom"]
    return round((max(stamps) - min(stamps)) / (o[-1, 0] - o[0, 0]), 3)


def stamps_of(path):
    p = Path(path)
    if p.suffix == ".db":
        return list(cl.rtabmap(str(p))[0].values())
    if (p / "graph.g2o").exists():
        return list(cl.sgraphs(str(p))[0].values())
    return list(cl.strataslam(str(p))[0].values())


def strata(m):
    """StrataSLAM and the version that wrote the map m (relative to the campaign dir, or absolute), from its manifest."""
    for ln in (H / m / "manifest.yaml").read_text().splitlines():
        if ln.startswith("strataslam_version:"):
            return "StrataSLAM " + ln.split(":", 1)[1].strip()
    raise ValueError(f"{m}: no strataslam_version in its manifest")


def maps(bag):
    out = [(strata(m), c, 1, m) for c, m in (("floors", f"strata/{bag}_floors"), ("single", f"strata/{bag}_single"))]
    if ONLY:
        return out
    for g in ("none", "odom", "imu"):
        out += [("RTAB-Map 0.23.13", CFG[g], r, f"rtabmap/runs/{bag}_{g}_r{r}/rtabmap.db") for r in (1, 2, 3)]
    out += [("S-Graphs 2.0", "default", r, f"sgraphs/runs/sg_{bag}_r{r}/dump") for r in (1, 2, 3)]
    return out


def all_sensor_maps(bag):
    if ABL is None:
        return []
    m = str(ABL / "maps" / f"{ABL_MAP[bag]}_LWIBC")
    out = [(strata(m), "floors" + ALL, 1, m)]
    if bag == "E4":
        out.append((strata("strata/E4_LWIBC_single"), "single" + ALL, 1, "strata/E4_LWIBC_single"))
    return out


def elevator_row(bag, system, cfg, r, m):
    s = run("elevator_loops_snap.py", f"labels/{bag}.npz", m)[0]
    lv = [s[k] for k in s if k.startswith("level")]
    return {"bag": BAGS[bag], "system": system, "config": cfg, "run": r, "nodes": s["nodes"], "loops": s["loops"],
            "cross_floor": s["cross_floor"], "pairs": s["pairs"], "coverage": coverage(bag, stamps_of(H / m)),
            "level_heights_m": " ".join(lv)}


def roundtrip_row(system, cfg, r, m):
    s = run("count_loops_rt.py", "labels/RR_labels.csv", m)[0]
    return {"bag": BAGS["RR"], "system": system, "config": cfg, "run": r, **{k: s[k] for k in s if k != "map"},
            "coverage": coverage("RR", stamps_of(H / m))}


def orb_rows(bag):
    """ORB-SLAM3's three runs of a bag: a run without keyframes.txt (stopped: it hung) has no row values."""
    rows = []
    for r in (1, 2, 3):
        d = f"orbslam3/{bag}_r{r}"
        row = {"bag": BAGS[bag], "system": ORB, "config": "RGB-D", "run": r}
        if (H / d / "keyframes.txt").exists():
            labels = "labels/RR_labels.csv" if bag == "RR" else f"labels/{bag}.npz"
            s = run("orbslam3_score.py", labels, f"orbslam3/{bag}.base_T_camera.txt", d)[0]
            t = np.loadtxt(H / d / "keyframes.txt", ndmin=2)[:, 1]
            if bag == "RR":
                row.update({k: s[k] for k in s if k not in ("map", "maps")})
            else:
                row.update({"nodes": s["nodes"], "loops": s["loops"], "cross_floor": s["cross_floor"],
                            "pairs": s["pairs"], "level_heights_m": " ".join(s[k] for k in s if k.startswith("level"))})
            row["coverage"] = coverage(bag, t)
        rows.append(row)
    return rows


def kiss_row(bag):
    run_dir = H / "kiss" / bag / "slam_output" / "latest"
    if not (run_dir / "trajectory.g2o").exists():
        frac = [x for x in (H / "kiss" / bag / "run.log").read_text().replace("\r", "\n").split("\n") if "/" in x and "[" in x]
        return None, frac
    return run_dir, None


def main():
    if H is None:
        sys.exit(__doc__)
    rows = []
    for bag in ("E1", "E2", "E3", "E4"):
        for system, cfg, r, m in maps(bag):
            rows.append(elevator_row(bag, system, cfg, r, m))
        if ONLY:
            continue
        d, _ = kiss_row(bag)
        if d is None:
            rows.append({"bag": BAGS[bag], "system": "KISS-SLAM 0.0.2", "config": "LiDAR", "run": 1})
        else:
            s = run("kiss_elevator.py", f"labels/{bag}.npz", str(d))[0]
            t = np.loadtxt(next(d.glob("*_poses_tum.txt")))[:, 0]
            rows.append({"bag": BAGS[bag], "system": "KISS-SLAM 0.0.2", "config": "LiDAR", "run": 1, "nodes": s["poses"],
                         "loops": s["loops"], "cross_floor": s["cross_floor"], "pairs": s["pairs"],
                         "coverage": coverage(bag, t),
                         "level_heights_m": " ".join(s[k] for k in s if k.startswith("level"))})
    for bag in ("E1", "E2", "E3", "E4"):
        rows += [elevator_row(bag, *a) for a in all_sensor_maps(bag)]
    for bag in ("E1", "E2", "E3", "E4"):
        rows += [] if ONLY else orb_rows(bag)
    keys = ["bag", "system", "config", "run", "nodes", "loops", "cross_floor", "pairs", "coverage", "level_heights_m"]
    with open(OUT / "elevator_identical.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)
    rr = []
    for system, cfg, r, m in maps("RR"):
        rr.append(roundtrip_row(system, cfg, r, m))
    rr += [] if ONLY else kiss_rr(rr[0]["gap_truth_m"])
    rr += [roundtrip_row(*a) for a in all_sensor_maps("RR")]
    rr += [] if ONLY else orb_rows("RR")
    with open(OUT / "ramp_roundtrip.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rr[0]))
        w.writeheader()
        w.writerows(rr)
    print(len(rows), "elevator rows,", len(rr), "round-trip rows")


def kiss_rr(gap_truth):
    """KISS-SLAM's row of RR: its poses labelled by the round trip's labels, the gap between the two floors."""
    d, _ = kiss_row("RR")
    p = np.loadtxt(next(d.glob("*_poses_tum.txt")))
    lab = list(csv.DictReader((H / "labels" / "RR_labels.csv").read_text().splitlines()))
    t = np.array([float(x["t"]) for x in lab])
    L = np.array([x["label"] for x in lab])[np.minimum(np.searchsorted(t, p[:, 0]), len(t) - 1)]
    gap = np.median(p[L == "top", 3]) - np.median(p[L == "bottom", 3])
    return [{"bag": BAGS["RR"], "system": "KISS-SLAM 0.0.2", "config": "LiDAR", "run": 1, "nodes": len(p), "loops": 0,
             "cross_floor": 0, "with_between": 0, "cross_rate": "", "gap_m": f"{gap:.2f}", "gap_truth_m": gap_truth,
             "coverage": coverage("RR", p[:, 0])}]


if __name__ == "__main__":
    main()
