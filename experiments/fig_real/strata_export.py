#!/usr/bin/env python3
"""StrataSLAM map -> cloud (x, y, z, level) and keyframe heights, for the real-data figure (same format as
rtab_export.py).

    strata_export.py <map dir> <online|fused> <dump.npz> <out.npz>

Each floor is placed by its online placement or by fused/floor_transforms.yaml. Level: with several floors, the rank
of each floor by its placed median height (StrataSLAM's own levels); with one floor (single map), the elevator level of
each keyframe's stamp. Points between 0.6 m below and 1.4 m above their keyframe are kept (no ceilings), 5 cm voxels.
"""
import csv
import sys
from pathlib import Path

import numpy as np
import yaml
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # experiments/
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "baselines"))
import elevator_loops_snap as snap
from export_real_collapse import read_pcd

el = snap.el


def main(mapdir, how, npz, out):
    mapdir = Path(mapdir)
    fused = {}
    if how == "fused":
        fused = {f["floor"]: f for f in yaml.safe_load((mapdir / "fused" / "floor_transforms.yaml").read_text())["floors"]}
    floors = []
    for d in sorted(mapdir.glob("floor_*")):
        m = yaml.safe_load((d / "metadata.yaml").read_text())
        fid = int(m["floor_id"])
        pl = fused[fid] if how == "fused" else m["placement"]
        P = np.eye(4)
        P[:3, :3] = R.from_euler("z", float(pl["theta"])).as_matrix()
        P[:3, 3] = pl["t"]
        rows = list(csv.DictReader((d / "keyframes.csv").read_text().splitlines()))
        floors.append((d, P, rows, np.median([float(r["z"]) for r in rows]) + P[2, 3]))
    rank = {k: i for i, k in enumerate(np.argsort([f[3] for f in floors]))}
    rides = el.rides(npz)
    seq, n, found = [], 0, [0]
    for a, b, dz in rides:
        n += round(dz / snap.FLOOR_H)
        found.append(n)
        seq.append((a, b, n))
    lo = min(found)
    pts, kf = [], []
    for k, (d, P, rows, _) in enumerate(floors):
        for r in rows:
            s = int(r["stamp_ns"]) * 1e-9
            if len(floors) > 1:
                lv = rank[k]
            else:
                v = el.level_at(seq, s)
                lv = -1 if v is None else (v - lo if seq and s >= seq[0][0] else -lo)
            T = np.eye(4)
            T[:3, :3] = R.from_quat([float(r[q]) for q in ("qx", "qy", "qz", "qw")]).as_matrix()
            T[:3, 3] = [float(r[q]) for q in ("x", "y", "z")]
            Tw = P @ T
            kf.append((s, Tw[2, 3], lv))
            f = d / "clouds" / f"{int(r['id'])}.pcd"
            if not f.exists():  # a keyframe without a stored cloud
                continue
            c = read_pcd(f)
            w = c @ Tw[:3, :3].T + Tw[:3, 3]
            w = w[(w[:, 2] - Tw[2, 3] > -0.6) & (w[:, 2] - Tw[2, 3] < 1.4)]
            pts.append(np.c_[w, np.full(len(w), lv)])
    q = np.vstack(pts)
    _, idx = np.unique(np.floor(q[:, :3] / 0.05).astype(np.int64), axis=0, return_index=True)
    np.savez_compressed(out, cloud=q[idx].astype(np.float32), kf=np.array(sorted(kf)))
    print(len(idx), "points", len(kf), "keyframes", {k: round(f[3], 2) for k, f in enumerate(floors)})


if __name__ == "__main__":
    main(*sys.argv[1:5])
