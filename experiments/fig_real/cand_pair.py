#!/usr/bin/env python3
"""The real-data figure on E4: two maps side by side (strata_export.py / rtab_export.py outputs), each map's cloud
over its keyframe heights against time and the elevator reference.

    cand_pair.py <out.png|pdf> <left.npz> <left title> <left cross>/<left loops> <right.npz> <right title> <cross>/<loops>

The reference reads CAMPAIGN_DIR/labels/E4.npz (env, default: the current directory; see cand_e4.py). YLIM
("lo,hi") and FIG3D ("aspect,figure height,3D height") override the layout.
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cand_e4

mf = cand_e4.mf
LEVELS = cand_e4.LEVELS
VIEW = (135.0, 30.0, 33.0, np.array([-1.0, -9.0, 3.6]))
YLIM = (-1.5, 9.5)
BOX = ((-16, 14), (-30, 10))
ASPECT, H_FIG, H_3D = 1.0, 2.9, 1.0


def trim(imgs, pad=8):
    """The renders cut to the union of their drawn pixels, plus a margin, so the clouds fill their panels alike."""
    ys, xs = np.nonzero(np.any([(i < 250).any(axis=2) for i in imgs], axis=0))
    r0, r1, c0, c1 = max(ys.min() - pad, 0), ys.max() + pad + 1, max(xs.min() - pad, 0), xs.max() + pad + 1
    return [i[r0:r1, c0:c1] for i in imgs]


def crop(q):
    return q[(q[:, 0] > BOX[0][0]) & (q[:, 0] < BOX[0][1]) & (q[:, 1] > BOX[1][0]) & (q[:, 1] < BOX[1][1])
             & (q[:, 3] >= 0)]


def main(out, panels):
    t0 = min(float(np.load(p)["kf"][0, 0]) for p, _, _ in panels)
    t_end = max(float(np.load(p)["kf"][-1, 0]) for p, _, _ in panels) - t0
    ref = cand_e4.reference(t0, t_end)
    fig = plt.figure(figsize=(mf.COL_W, H_FIG))
    split = 0.10 + (0.895 - 0.10) * 0.9 / (0.9 + H_3D)  # top of the height plots
    top = fig.add_gridspec(1, 2, wspace=0.02, left=0.0, right=1.0, top=0.895, bottom=split + 0.02)
    bot = fig.add_gridspec(1, 2, wspace=0.06, left=0.105, right=0.99, top=split - 0.03, bottom=0.10)
    data = [np.load(p) for p, _, _ in panels]
    imgs = trim([cand_e4.render_cloud(crop(d["cloud"].astype(np.float64)), VIEW[0], VIEW[1], 1500, VIEW[2], VIEW[3],
                                 aspect=ASPECT) for d in data])
    first = None
    for col, ((_, title, loops), d, img) in enumerate(zip(panels, data, imgs)):
        ax = fig.add_subplot(top[0, col])
        ax.imshow(img, interpolation="antialiased")
        ax.set_axis_off()
        ax.set_title(title, fontsize=7, pad=1.5)
        ax = fig.add_subplot(bot[0, col], sharey=first)
        first = first or ax
        ax.plot(ref[:, 0], ref[:, 1], color="k", lw=0.7, ls="--", zorder=0)
        kf = d["kf"]
        for k, (_, c) in LEVELS.items():
            m = kf[:, 2] == k
            ax.scatter(kf[m, 0] - t0, kf[m, 1], s=1.0, color=c, lw=0, zorder=2)
        c, n = loops.split("/")
        ax.text(0.03, 0.96, f"{c} of {n} loops\njoin two floors", transform=ax.transAxes, va="top", fontsize=6)
        ax.set_xlabel("Time (s)", labelpad=1, fontsize=7)
        ax.grid(True, lw=0.3, alpha=0.5)
        ax.set_ylim(*YLIM)
        ax.tick_params(length=2, pad=1, labelleft=col == 0, labelsize=6)
        if col == 0:
            ax.set_ylabel("Height (m)", labelpad=1, fontsize=7)
    handles = [Line2D([], [], ls="", marker="o", ms=3, color=c, label=n) for n, c in LEVELS.values()]
    handles.append(Line2D([], [], color="k", lw=0.7, ls="--", label="elevator rides (IMU)"))
    fig.legend(handles=handles, loc="upper center", ncol=4, frameon=False, fontsize=6, handletextpad=0.2,
               columnspacing=0.8, handlelength=1.3, bbox_to_anchor=(0.53, 1.0), borderaxespad=0.1)
    fig.savefig(out, dpi=600 if out.endswith(".pdf") else 300)
    print(out)


if __name__ == "__main__":
    import os
    if os.environ.get("YLIM"):
        YLIM = tuple(float(v) for v in os.environ["YLIM"].split(","))
    if os.environ.get("FIG3D"):
        ASPECT, H_FIG, H_3D = (float(v) for v in os.environ["FIG3D"].split(","))
    a = sys.argv[2:]
    main(sys.argv[1], [tuple(a[i:i + 3]) for i in range(0, len(a), 3)])
