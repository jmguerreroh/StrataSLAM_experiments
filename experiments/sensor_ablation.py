#!/usr/bin/env python3
"""Sensor ablation on the Summit XL recordings: every sequence mapped with a subset of its sensors, and scored.

  sensor_ablation.py <summit bag dir> <out_dir> [--profile P] [--configs L,LW,...] [--jobs 3] [--domain-base 20]
                     [--cache-dir D] [Seq ...]

Sequences (the authors' recordings, Robotnik Summit XL with a 3D LiDAR, wheel odometry, its IMU and a ZED 2 with its
barometer; on Zenodo, doi:10.5281/zenodo.24899584, without the camera images): E1 and E2, two floors by elevator
(2026-11-30/12-01); E3b and E4b, two and three floors by elevator (2026-12-03, the camera working); RR, a ramp round
trip between the floors (2026-12-02).

Configurations: the letters of the sensors kept, L the 3D LiDAR, W the wheel odometry, I the IMU, B the barometer,
C the camera. The base profile (`profiles/summit_lidar_camera_baro.yaml`) is LWIBC; without C the map has no colour
and the loop closures are the LiDAR's. Offline, one thread, the floors fused when the map is saved.

Scored by `summit/score_sequence.py` against the building (`summit/building_summit_l3.yaml`) and the marks the
operator pressed on the move (joystick button 3, levels from the ZED 2's barometer), unfused and fused. Writes
<out_dir>/sensor_ablation.csv (one row per sequence, configuration and map: the scorer's columns plus `sequence`,
`config`, `fused`). --cache-dir holds <Seq>.npz, the scorer's cache of each bag's truth (it is written there on the
first run).
"""

import argparse
import csv
import os
import queue
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
# name: (bag directory, the level the recording starts on)
SEQUENCES = {
    "E1": ("summit_20261130_101934_E1", 1),
    "E2": ("summit_20261201_114831_E2", 1),
    "E3b": ("summit_20261203_120119_E3", 1),
    "E4b": ("summit_20261203_113920_E4", 1),
    "RR": ("summit_20261202_161738", 2),
}
CONFIGS = ["L", "LW", "LWI", "LWB", "LWIB", "LWIBC"]
SENSORS = {"L": "lidar", "W": "external_odometry", "I": "imu", "B": "barometer", "C": "camera"}


def ablated(profile: dict, config: str, map_dir: Path) -> dict:
    """The profile with only the sensors of `config` (letters of SENSORS) enabled."""
    unknown = set(config) - set(SENSORS)
    if unknown or "L" not in config:
        raise ValueError(f"configuration {config!r}: letters of {''.join(SENSORS)}, with L")
    p = yaml.safe_load(yaml.safe_dump(profile))
    for letter, sensor in SENSORS.items():
        p["sensors"][sensor]["enabled"] = letter in config
    if "C" not in config:  # no colour, the LiDAR's loop closures only
        f = p["fusion"]
        f["colorize_cloud"] = False
        f.pop("colorize_image_scale", None)
        f.pop("vocabulary", None)
        f["loop_closure_from"] = "lidar"
    p.setdefault("output", {})["map_dir"] = str(map_dir)
    p["output"]["fuse_on_save"] = True
    p.setdefault("runtime", {})["threads"] = 1
    return p


def domain_pool(base: int, jobs: int) -> queue.Queue[int]:
    """One ROS_DOMAIN_ID per worker, taken by a run and given back when it ends: no two runs at a time share one.
    Domains above 101 are refused: from 102 the DDS ports fall in the ephemeral range (32768-60999), where another
    program can hold one and a run hangs."""
    if base < 0 or base + jobs - 1 > 101:
        raise SystemExit(f"ROS_DOMAIN_ID {base}-{base + jobs - 1}: keep them within 0-101")
    pool: queue.Queue[int] = queue.Queue()
    for d in range(base, base + jobs):
        pool.put(d)
    return pool


def with_domain(pool: queue.Queue[int], f, *args):
    d = pool.get()
    try:
        return f(*args, d)
    finally:
        pool.put(d)


def run(bag: Path, profile: dict, name: str, out: Path, domain: int) -> Path:
    map_dir = out / "maps" / name
    prof = out / "profiles" / f"{name}.yaml"
    prof.parent.mkdir(parents=True, exist_ok=True)
    prof.write_text(yaml.safe_dump(profile, sort_keys=False))
    log = out / "logs" / f"{name}.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    if not (map_dir / "manifest.yaml").exists():
        with open(log, "w") as f:
            subprocess.run(["ros2", "launch", "strataslam_ros", "strataslam.launch.py", f"profile:={prof}",
                            f"bag:={bag}"], stdout=f, stderr=subprocess.STDOUT, check=False,
                           env={**os.environ, "ROS_DOMAIN_ID": str(domain), "RCUTILS_COLORIZED_OUTPUT": "0"})
    if map_dir.exists() and not (map_dir / "fused" / "floor_transforms.yaml").exists():
        subprocess.run(["strataslam", "fuse", str(map_dir)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       check=False)
    return map_dir


def score(bag: Path, map_dir: Path, start_level: int, cache: Path, fused: bool, csv_path: Path) -> None:
    cmd = [sys.executable, str(HERE / "summit" / "score_sequence.py"), str(bag),
           str(HERE / "summit" / "building_summit_l3.yaml"), "--strataslam", str(map_dir), "--joy-button", "3",
           "--moving", "--baro", "/zed2/zed_node/atm_press", "--start-level", str(start_level), "--cache", str(cache),
           "--name", map_dir.name + ("-fused" if fused else ""), "--csv", str(csv_path)]
    if fused:
        cmd.append("--fused")
    subprocess.run(cmd, stdout=subprocess.DEVNULL, check=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("bags", type=Path, help="directory holding the Summit bags")
    ap.add_argument("out", type=Path)
    ap.add_argument("sequences", nargs="*", default=list(SEQUENCES))
    ap.add_argument("--profile", type=Path, default=HERE / "profiles" / "summit_lidar_camera_baro.yaml")
    ap.add_argument("--configs", default=",".join(CONFIGS))
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--domain-base", type=int, default=20, help="ROS_DOMAIN_ID of the first worker (one per worker)")
    ap.add_argument("--cache-dir", type=Path, default=None)
    a = ap.parse_args()
    base = yaml.safe_load(a.profile.read_text())
    configs = a.configs.split(",")
    cache_dir = a.cache_dir or a.out / "cache"
    cache_dir.mkdir(parents=True, exist_ok=True)
    jobs = [(s, c) for s in a.sequences for c in configs]
    pool = domain_pool(a.domain_base, a.jobs)

    def one(k: int) -> tuple[str, str, Path]:
        seq, cfg = jobs[k]
        name = f"{seq}_{cfg}"
        prof = ablated(base, cfg, a.out / "maps" / name)
        return seq, cfg, with_domain(pool, run, a.bags / SEQUENCES[seq][0], prof, name, a.out)

    with ThreadPoolExecutor(max_workers=a.jobs) as ex:
        maps = list(ex.map(one, range(len(jobs))))

    raw = a.out / "scores_raw.csv"
    raw.unlink(missing_ok=True)
    keys = []
    for seq, cfg, map_dir in maps:  # one at a time: the scorer reads the bag when its cache is missing
        for fused in (False, True):
            if not (map_dir / "manifest.yaml").exists():
                continue
            score(a.bags / SEQUENCES[seq][0], map_dir, SEQUENCES[seq][1], cache_dir / f"{seq}.npz", fused, raw)
            keys.append((seq, cfg, int(fused)))
    rows = list(csv.DictReader(raw.read_text().splitlines())) if raw.exists() else []
    if len(rows) != len(keys):
        raise SystemExit(f"{len(rows)} scores for {len(keys)} maps")
    out_csv = a.out / "sensor_ablation.csv"
    with open(out_csv, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["sequence", "config", "fused"] + [k for k in rows[0] if k not in ("bag", "system")] if rows else [])
        for (seq, cfg, fused), r in zip(keys, rows):
            w.writerow([seq, cfg, fused] + [v for k, v in r.items() if k not in ("bag", "system")])
    print(f"{len(rows)} rows -> {out_csv}")
    for (seq, cfg, fused), r in zip(keys, rows):
        print(f"{seq:4s} {cfg:6s} {'fused' if fused else '     '}  height {float(r['height_err_rmse_m']):6.2f} m"
              f"  stacked marks {r['stacked_marks_xy_m']:>8s} m  levels {r['levels_mapped']}/{r['true_levels']}")


if __name__ == "__main__":
    main()
