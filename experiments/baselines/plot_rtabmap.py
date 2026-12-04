#!/usr/bin/env python3
"""Figures of RTAB-Map's maps of a Summit bag: one column per configuration.

    plot_rtabmap.py <labels.csv> <out.png> <name>=<rtabmap.db>[:<cloud.ply>] [...]

Row 1: side view (x-z) of the exported LiDAR cloud (grey) and the optimized node positions, coloured by the
independent floor label of the instant each node was taken (top / bottom / between), loop closures as lines.
Row 2: optimized node height against time, over the wheel x pitch height of the labels (black), shifted to
start at the first node's height.
"""
import sqlite3
import sys
import zlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from count_loops import labels

COL = {"top": "#d62728", "bottom": "#1f77b4", "between": "#999999"}


def read_db(db):
    c = sqlite3.connect(db)
    stamp = dict(c.execute("select id, stamp from Node"))
    ids, poses = c.execute("select opt_ids, opt_poses from Admin").fetchone()
    ids = np.frombuffer(zlib.decompress(ids), dtype=np.int32)
    p = np.frombuffer(zlib.decompress(poses), dtype=np.float32).reshape(-1, 3, 4)
    pos = {int(i): p[k, :, 3].astype(float) for k, i in enumerate(ids)}
    loops = {tuple(sorted((a, b))) for a, b, ty in c.execute("select from_id, to_id, type from Link") if 1 <= ty <= 4}
    return stamp, pos, sorted(loops)


def read_ply(path, max_pts=150000):
    with open(path, "rb") as f:
        n, props = 0, []
        while True:
            line = f.readline().decode().strip()
            if line.startswith("element vertex"):
                n = int(line.split()[-1])
            elif line.startswith("property"):
                props.append(line.split()[-1])
            elif line == "end_header":
                break
        xyz = np.loadtxt(f, max_rows=n, usecols=[props.index(k) for k in "xyz"])
    if len(xyz) > max_pts:
        xyz = xyz[np.random.default_rng(0).choice(len(xyz), max_pts, replace=False)]
    return xyz


def main():
    t, lab, z = labels(sys.argv[1])
    out = sys.argv[2]
    runs = [a.split("=", 1) for a in sys.argv[3:]]
    fig, ax = plt.subplots(2, len(runs), figsize=(5.2 * len(runs), 7.5), squeeze=False)
    for k, (name, spec) in enumerate(runs):
        db, _, ply = spec.partition(":")
        stamp, pos, loops = read_db(db)
        nid = sorted(pos)
        at = {i: lab[min(np.searchsorted(t, stamp[i]), len(t) - 1)] for i in nid}
        P = np.array([pos[i] for i in nid])
        a = ax[0, k]
        if ply:
            c = read_ply(ply)
            a.scatter(c[:, 0], c[:, 2], s=0.05, c="0.75", rasterized=True)
        for a_, b_ in loops:
            if a_ in pos and b_ in pos:
                cross = {at[a_], at[b_]} == {"top", "bottom"}
                a.plot([pos[a_][0], pos[b_][0]], [pos[a_][2], pos[b_][2]], "-", lw=1.2 if cross else 0.5,
                       color="k" if cross else "#2ca02c", alpha=0.9 if cross else 0.5)
        for L in ("bottom", "between", "top"):
            m = np.array([at[i] == L for i in nid])
            a.scatter(P[m, 0], P[m, 2], s=6, c=COL[L], label=L, zorder=3)
        a.set_title(f"{name}: {len(loops)} loops")
        a.set_xlabel("x [m]")
        a.set_ylabel("z [m]")
        a.set_ylim(min(P[:, 2].min(), 0) - 3, max(P[:, 2].max(), 4.5) + 3)
        a.set_xlim(P[:, 0].min() - 25, P[:, 0].max() + 25)
        if k == 0:
            a.legend(loc="upper left", markerscale=3, fontsize=8)
        b = ax[1, k]
        ts = np.array([stamp[i] for i in nid])
        b.plot(t - t[0], z - z[0] + P[0, 2], "k-", lw=1, label="wheel x pitch")
        for L in ("bottom", "between", "top"):
            m = np.array([at[i] == L for i in nid])
            b.scatter(ts[m] - t[0], P[m, 2], s=6, c=COL[L], zorder=3)
        b.set_xlabel("time [s]")
        b.set_ylabel("node z [m]")
        if k == 0:
            b.legend(loc="upper left", fontsize=8)
    fig.tight_layout()
    fig.savefig(out, dpi=110)


if __name__ == "__main__":
    main()
