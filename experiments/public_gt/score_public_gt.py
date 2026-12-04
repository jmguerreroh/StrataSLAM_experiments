#!/usr/bin/env python3
"""Fused maps of public sequences against their reference trajectory.

  score_public_gt.py <out.csv> <name>:<map_dir>:<converted_dir> [...]

Each map must be fused (`fused/floor_transforms.yaml`; `strataslam fuse <map_dir>` when the profile does not fuse on
save). Its keyframes are placed in the building by each floor's fused transform, matched to the reference
(`<converted_dir>/trajectory.tum`) at their stamps, and aligned to it in 4 DoF (yaw and translation). Writes one row
per sequence: the reference's length and height span, the ATE and its maximum, the RMSE and maximum of the height
error, the floors mapped and the keyframes matched.
"""

import csv
import sys
from pathlib import Path

import numpy as np
import yaml

from strataslam_tools import evaluation as ev


def placed_keyframes(map_dir: Path) -> np.ndarray:
    """(stamp s, floor, x, y, z) of every keyframe, in the fused building, sorted by time."""
    fused = yaml.safe_load((map_dir / "fused" / "floor_transforms.yaml").read_text())
    transform = {f["floor"]: f for f in fused["floors"]}
    rows = []
    for d in sorted(map_dir.glob("floor_*")):
        floor = int(d.name.split("_")[-1])
        k = np.genfromtxt(d / "keyframes.csv", delimiter=",", names=True)
        th, t = transform[floor]["theta"], np.array(transform[floor]["t"])
        c, s = np.cos(th), np.sin(th)
        p = (np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]) @ np.vstack([k["x"], k["y"], k["z"]])).T + t
        rows += [(st * 1e-9, floor, *q) for st, q in zip(np.atleast_1d(k["stamp_ns"]), p)]
    return np.array(sorted(rows))


def score(map_dir: Path, ref_dir: Path) -> dict:
    gt = ev.read_tum(str(ref_dir / "trajectory.tum"))
    kf = placed_keyframes(map_dir)
    matched = [(r, ev.interpolate(gt, r[0])) for r in kf]
    est = np.array([r[2:5] for r, g in matched if g is not None])
    ref = np.array([g[0] for _, g in matched if g is not None])
    th, t = ev.align_4dof(est, ref)
    c, s = np.cos(th), np.sin(th)
    est = (np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]) @ est.T).T + t
    err, dz = np.linalg.norm(est - ref, axis=1), est[:, 2] - ref[:, 2]
    g = np.loadtxt(ref_dir / "trajectory.tum")
    return {
        "length_m": round(float(np.linalg.norm(np.diff(g[:, 1:4], axis=0), axis=1).sum()), 1),
        "span_m": round(float(np.ptp(g[:, 3])), 2),
        "ate_m": round(float(np.sqrt(np.mean(err**2))), 3),
        "ate_max_m": round(float(err.max()), 3),
        "height_rmse_m": round(float(np.sqrt(np.mean(dz**2))), 3),
        "height_max_m": round(float(np.abs(dz).max()), 3),
        "floors": len(np.unique(kf[:, 1])),
        "keyframes": len(est),
    }


def main() -> None:
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    out, rows = Path(sys.argv[1]), []
    for arg in sys.argv[2:]:
        name, map_dir, ref_dir = arg.split(":")
        rows.append({"sequence": name, **score(Path(map_dir), Path(ref_dir))})
        print(rows[-1])
    with out.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
