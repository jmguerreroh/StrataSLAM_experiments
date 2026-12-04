#!/usr/bin/env python3
"""Real-data figure candidate: E4 (three identical floors joined by an elevator), StrataSLAM partition vs single map.
Also the levels, the elevator reference and the cloud renderer that cand_pair.py (the final figure) uses.

    cand_e4.py <az> <el> <span> <cx> <cy> <cz> <out.png>

Reads E4_cloud.npz and E4_keyframes.csv (export_real_collapse.py on the E4 floors and single maps) from the current
directory, and from CAMPAIGN_DIR (env, default: the current directory) labels/E4.npz (baselines/dump_bag.py) and
strata/E4_single (the single map).
"""
import csv
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))  # experiments/
sys.path.insert(0, str(HERE.parent / "baselines"))
import elevator_loops as el
import make_figures as mf
from count_loops import strataslam

H = Path.cwd()
T = Path(os.environ.get("CAMPAIGN_DIR", "."))
FLOOR_H = 3.92
LEVELS = {0: ("floor 1", "#1f77b4"), 1: ("floor 2 (identical)", "#d62728"), 2: ("floor 3 (identical)", "#2ca02c")}


def render_cloud(q: np.ndarray, az: float, el: float, width: int, span: float, center: np.ndarray,
                 aspect: float = 0.62) -> np.ndarray:
    """Orthographic view of a cloud, as a point-cloud viewer draws it: each pixel shows its nearest point,
    coloured by level (LEVELS) and darkened with depth. The renderer the figure was made with (make_figures.py's
    render_cloud draws a mirrored, lighter, 2x2-pixel view and colours by its own levels)."""
    a, e = np.radians(az), np.radians(el)
    f = np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), -np.sin(e)])  # viewing direction
    r = np.array([-np.sin(a), np.cos(a), 0.0])
    u = np.cross(f, r)  # up on the image
    xyz = q[:, :3].astype(np.float64) - center
    s = width / span
    h = int(width * aspect)
    px = (xyz @ r * s + width / 2).astype(int)
    py = (h / 2 - xyz @ u * s).astype(int)
    d = xyz @ f
    ok = (px >= 0) & (px < width) & (py >= 0) & (py < h)
    px, py, d, lv = px[ok], py[ok], d[ok], q[ok, 3].astype(int)
    rgb = np.array([[int(LEVELS[k][1][i:i + 2], 16) for i in (1, 3, 5)] for k in sorted(LEVELS)], float)
    shade = 1.0 - 0.5 * (d - d.min()) / (np.ptp(d) + 1e-9)
    col = np.clip(rgb[lv] * shade[:, None], 0, 255).astype(np.uint8)
    img = np.full((h, width, 3), 255, np.uint8)
    order = np.argsort(-d)  # far first: the nearest point of each pixel is drawn last
    img[py[order], px[order]] = col[order]
    return img


def reference(t0, t_end):
    """Whole floors reached, stepped through each IMU ride: (time from t0, height)."""
    n, ref = 0, [(0.0, 0.0)]
    for a, b, dz in el.rides(str(T / "labels" / "E4.npz")):
        ref.append((a - t0, n * FLOOR_H))
        n += round(dz / FLOOR_H)
        ref.append((b - t0, n * FLOOR_H))
    ref.append((t_end + 5, n * FLOOR_H))
    return np.array(ref)


def main(view, out, right="single"):
    cloud = np.load(H / "E4_cloud.npz")
    t0 = float(cloud["t0"])
    kfs = list(csv.DictReader((H / "E4_keyframes.csv").read_text().splitlines()))
    rides = el.rides(str(T / "labels" / "E4.npz"))
    # reference: whole floors reached, stepped through each ride
    n, ref = 0, [(0.0, 0.0)]
    for a, b, dz in rides:
        ref.append((a - t0, n * FLOOR_H))
        n += round(dz / FLOOR_H)
        ref.append((b - t0, n * FLOOR_H))
    ref.append((float(kfs[-1]["time_s"]) + 5, n * FLOOR_H))
    ref = np.array(ref)
    stamp, loops, height = strataslam(str(T / "strata" / "E4_single"))
    seq, n = [], 0
    for a, b, dz in rides:
        n += round(dz / FLOOR_H)
        seq.append((a, b, n))
    lv = {i: el.level_at(seq, s) for i, s in stamp.items()}
    cross = [(stamp[a] - t0, height[a], stamp[b] - t0, height[b]) for a, b in loops
             if lv[a] is not None and lv[b] is not None and lv[a] != lv[b]]
    panels = []
    for name, label in (("floors", "StrataSLAM"), ("single", "Single map")):
        kf = {k: [(float(r["time_s"]), float(r["height_m"])) for r in kfs if r["map"] == name and int(r["level"]) == k]
              for k in LEVELS}
        q = cloud[name].astype(np.float64)
        h = np.array([float(np.median([z for _, z in kf[k]])) if kf[k] else 0.0 for k in LEVELS])[q[:, 3].astype(int)]
        keep = (q[:, 0] > -16) & (q[:, 0] < 14) & (q[:, 1] > -30) & (q[:, 1] < 10) & (q[:, 2] - h < 1.4) & (q[:, 2] - h > -0.6)
        panels.append((label, q[keep], kf, cross if name == "single" else []))
    az, elv, span, center = view
    fig = plt.figure(figsize=(mf.COL_W, 2.9))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 0.9], hspace=0.2, wspace=0.06,
                          left=0.105, right=0.99, top=0.86, bottom=0.10)
    for col, (label, q, *_) in enumerate(panels):
        ax = fig.add_subplot(gs[0, col])
        ax.imshow(render_cloud(q, az, elv, 1500, span, np.array(center), aspect=0.75),
                  interpolation="antialiased")
        ax.set_axis_off()
        ax.set_title(label, fontsize=7, pad=1.5)
    first = None
    for col, (label, _, kf, cr) in enumerate(panels):
        ax = fig.add_subplot(gs[1, col], sharey=first)
        first = first or ax
        ax.plot(ref[:, 0], ref[:, 1], color="k", lw=0.7, ls="--", zorder=0)
        for k, (_, c) in LEVELS.items():
            if kf[k]:
                ax.scatter(*np.transpose(kf[k]), s=1.0, color=c, lw=0, zorder=2)
        n_loops = (218, 117) if col else (183, 0)
        ax.text(0.03, 0.96, f"{n_loops[1]} of {n_loops[0]} loops\njoin two floors", transform=ax.transAxes,
                va="top", fontsize=6)
        ax.set_xlabel("Time (s)", labelpad=1, fontsize=7)
        ax.grid(True, lw=0.3, alpha=0.5)
        ax.set_ylim(-1, 9)
        ax.tick_params(length=2, pad=1, labelleft=col == 0, labelsize=6)
        if col == 0:
            ax.set_ylabel("Height (m)", labelpad=1, fontsize=7)
    from matplotlib.lines import Line2D
    handles = [Line2D([], [], ls="", marker="o", ms=3, color=c, label=n) for n, c in LEVELS.values()]
    handles.append(Line2D([], [], color="k", lw=0.7, ls="--", label="elevator rides (IMU)"))
    fig.legend(handles=handles, loc="upper center", ncol=3, frameon=False, fontsize=6, handletextpad=0.2,
               columnspacing=0.9, handlelength=1.3, bbox_to_anchor=(0.53, 1.0), borderaxespad=0.1)
    fig.savefig(out, dpi=300)
    print(out, len(cross), "cross loops")


if __name__ == "__main__":
    a = [float(x) for x in sys.argv[1:4]]
    c = [float(x) for x in sys.argv[4:7]]
    main((a[0], a[1], a[2], c), sys.argv[7])
