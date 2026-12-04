#!/usr/bin/env python3
"""Data of the real-collapse figure: one bag mapped with `multifloor.mode: floors` and with `single`.

    export_real_collapse.py <floors map dir> <single map dir> <out prefix> [x0,x1,y0,y1,z0,z1]

Writes <out prefix>_cloud.npz (each map's points in the box CROP of the first floor's frame, where the two identical
floors are stacked, VOXEL voxels: x, y, z, level, per map; the default box is that of prueba_03) and
<out prefix>_keyframes.csv (time, height, level, map; for `single` also the height of its odometry chained alone).
The level of a keyframe is the floor the `floors` run assigned it at that time; a point takes its keyframe's level.
"""
import csv
import sys
from pathlib import Path

import numpy as np
import yaml
from scipy.spatial.transform import Rotation as R

CROP = ((-34.0, 38.0), (-44.0, 32.0), (-5.0, 3.5))  # m, x y z: where the two identical floors of prueba_03 stack
VOXEL = 0.05


def read_pcd(path):
    with open(path, "rb") as f:
        n = 0
        while True:
            line = f.readline().decode()
            if line.startswith("POINTS"):
                n = int(line.split()[1])
            if line.startswith("FIELDS"):
                fields = line.split()[1:]
            if line.startswith("DATA"):
                break
        return np.frombuffer(f.read(n * 4 * len(fields)), dtype=np.float32).reshape(n, len(fields))[:, :3]


def pose(r):
    T = np.eye(4)
    T[:3, :3] = R.from_quat([float(r[k]) for k in ("qx", "qy", "qz", "qw")]).as_matrix()
    T[:3, 3] = [float(r[k]) for k in ("x", "y", "z")]
    return T


def floors_of(mapdir):
    for d in sorted(Path(mapdir).glob("floor_*")):
        m = yaml.safe_load((d / "metadata.yaml").read_text())
        P = np.eye(4)
        P[:3, :3] = R.from_euler("z", float(m["placement"]["theta"])).as_matrix()
        P[:3, 3] = m["placement"]["t"]
        yield d, int(m["floor_id"]), P


def main(floors_dir, single_dir, out, crop=None):
    crop = CROP if crop is None else tuple(zip(*[iter(map(float, crop.split(",")))] * 2))
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    level_at = []
    for d, fid, _ in floors_of(floors_dir):
        level_at += [(int(r["stamp_ns"]), fid) for r in csv.DictReader((d / "keyframes.csv").read_text().splitlines())]
    level_at.sort()
    st = np.array([s for s, _ in level_at])
    lv = np.array([f for _, f in level_at])
    t0 = st[0]

    def level(s):
        return int(lv[min(np.searchsorted(st, s), len(st) - 1)])

    pts, kfs = [], []
    for name, mapdir in (("floors", floors_dir), ("single", single_dir)):
        for d, fid, P in floors_of(mapdir):
            rows = list(csv.DictReader((d / "keyframes.csv").read_text().splitlines()))
            odom = {}
            if name == "single":  # its odometry alone: the odometry edges chained
                rel = {}
                for e in csv.DictReader((d / "edges.csv").read_text().splitlines()):
                    if e["type"] == "odometry":
                        m = [float(v) for v in e["measurement"].split(";")]
                        T = np.eye(4)
                        T[:3, :3] = R.from_quat(m[3:7]).as_matrix()
                        T[:3, 3] = m[:3]
                        rel[int(e["to"])] = (int(e["from"]), T)
                for r in rows:
                    i = int(r["id"])
                    odom[i] = odom[rel[i][0]] @ rel[i][1] if i in rel and rel[i][0] in odom else pose(r)
            for r in rows:
                s, i = int(r["stamp_ns"]), int(r["id"])
                Tw = P @ pose(r)
                kfs.append(((s - t0) * 1e-9, Tw[2, 3], level(s), name, (P @ odom[i])[2, 3] if odom else ""))
                c = read_pcd(d / "clouds" / f"{i}.pcd")
                w = c @ Tw[:3, :3].T + Tw[:3, 3]
                w = w[np.all([(w[:, k] > crop[k][0]) & (w[:, k] < crop[k][1]) for k in range(3)], axis=0)]
                pts.append(np.c_[w, np.full(len(w), level(s)), np.full(len(w), name == "single")])
    pts = np.vstack(pts)
    sec = {}
    for m in (False, True):
        q = pts[pts[:, 4] == m]
        key = np.c_[np.floor(q[:, :3] / VOXEL), q[:, 3]].astype(np.int64)
        _, idx = np.unique(key, axis=0, return_index=True)
        sec["single" if m else "floors"] = q[idx][:, :4].astype(np.float16)
    np.savez_compressed(out.with_name(out.name + "_cloud.npz"), t0=np.float64(t0 * 1e-9), **sec)  # t0: time 0, bag clock
    with open(out.with_name(out.name + "_keyframes.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["time_s", "height_m", "level", "map", "odometry_height_m"])
        for k in kfs:
            w.writerow([f"{k[0]:.2f}", f"{k[1]:.3f}", k[2], k[3], f"{k[4]:.3f}" if k[4] != "" else ""])
    print({k: len(v) for k, v in sec.items()}, "points,", len(kfs), "keyframes")


if __name__ == "__main__":
    main(*sys.argv[1:5])
