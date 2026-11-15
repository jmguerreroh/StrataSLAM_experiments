#!/usr/bin/env python3
"""Figures of the paper, from the data in experiments/data (see README.md for how each input is produced), written
to experiments/figures.

  python3 make_figures.py [--evigs <batch out dir>]

fig_gate.pdf (when data/dump_S03 and data/dump_S04 exist): estimated keyframe height against time in S03 (floor
gate on) and S04 (gate off), with the true height.
fig_evigs.pdf: per-sequence height error on the real Elevator-VIGS sequences (needs --evigs).
fig_real.pdf: a real run (Summit XL, LiDAR + IMU + wheels, bag prueba_03) mapped with the floors and as a single map:
each map's cloud where the two identical floors are stacked, and keyframe height against time (data from
export_real_collapse.py).
"""

import argparse
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import yaml

HERE = Path(__file__).resolve().parent
FIG = HERE / "figures"
COL_W = 3.45  # in, one IEEE column

plt.rcParams.update({
    "font.family": "serif", "font.serif": ["Times New Roman", "Times", "Nimbus Roman", "DejaVu Serif"],
    "font.size": 8, "axes.labelsize": 8, "legend.fontsize": 7, "xtick.labelsize": 7, "ytick.labelsize": 7,
    "axes.linewidth": 0.6, "lines.linewidth": 1.0, "pdf.fonttype": 42, "ps.fonttype": 42,
})
FLOOR_COLORS = ["#1f77b4", "#d62728", "#2ca02c", "#9467bd"]


def placed_heights(dump: Path) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """time, estimated height (each floor placed as the odometry left it), true height, assigned floor."""
    kf = np.loadtxt(dump / "keyframes.csv", delimiter=",", skiprows=1, ndmin=2)
    place = {}
    for meta in sorted((dump / "map").glob("floor_*/metadata.yaml")):
        m = yaml.safe_load(meta.read_text())
        place[int(m["floor_id"])] = float(m["placement"]["t"][2])
    floor, t, ez, gz = kf[:, 0].astype(int), kf[:, 2], kf[:, 5], kf[:, 12]
    est = ez + np.array([place[f] for f in floor])
    return t, est, gz - gz[0], floor


def fig_gate() -> None:
    fig, axes = plt.subplots(2, 1, figsize=(COL_W, 2.55), sharex=True)
    for ax, (name, label) in zip(axes, (("S03", "Floor gate on (S03)"), ("S04", "Floor gate off (S04)"))):
        t, est, truth, floor = placed_heights(HERE / "data" / f"dump_{name}")
        ax.plot(t, truth, color="0.55", lw=1.6, label="Ground truth", zorder=1)
        for f in np.unique(floor):
            m = floor == f
            ax.scatter(t[m], est[m], s=1.6, color=FLOOR_COLORS[f % 4], label=f"Keyframes, floor map {f}", zorder=2)
        ax.set_ylabel("Height (m)")
        ax.set_ylim(-0.6, 3.8)
        ax.set_yticks([0, 1.5, 3])
        ax.text(0.01, 0.93, label, transform=ax.transAxes, va="top", fontsize=7.5)
        ax.grid(True, lw=0.3, alpha=0.5)
        ax.legend(loc="lower right" if name == "S03" else "center right", frameon=False, handletextpad=0.3,
                  markerscale=3, ncol=1)
    axes[-1].set_xlabel("Time (s)")
    fig.tight_layout(pad=0.3, h_pad=0.4)
    fig.savefig(FIG / "fig_gate.pdf")
    plt.close(fig)


FLOOR_LEVEL_COLORS = {0: "#1f77b4", 1: "#ff7f0e", 2: "#d62728"}


def render_cloud(q: np.ndarray, az: float, el: float, width: int, span: float, center: np.ndarray,
                 aspect: float = 0.62) -> np.ndarray:
    """Orthographic view of a cloud, as a point-cloud viewer draws it: each pixel shows its nearest point,
    coloured by level and darkened with depth."""
    a, e = np.radians(az), np.radians(el)
    f = np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), -np.sin(e)])  # viewing direction
    r = np.array([np.sin(a), -np.cos(a), 0.0])  # right on the image (f x z: a right-handed view)
    u = np.cross(r, f)  # up on the image
    xyz = q[:, :3].astype(np.float64) - center
    s = width / span
    h = int(width * aspect)
    px = (xyz @ r * s + width / 2).astype(int)
    py = (h / 2 - xyz @ u * s).astype(int)
    d = xyz @ f
    ok = (px >= 0) & (px < width) & (py >= 0) & (py < h)
    px, py, d, lv = px[ok], py[ok], d[ok], q[ok, 3].astype(int)
    rgb = np.array([[int(FLOOR_LEVEL_COLORS[k][i:i + 2], 16) for i in (1, 3, 5)] for k in sorted(FLOOR_LEVEL_COLORS)], float)
    shade = 1.0 - 0.35 * (d - d.min()) / (np.ptp(d) + 1e-9)
    col = np.clip(rgb[lv] * shade[:, None], 0, 255).astype(np.uint8)
    img = np.full((h, width, 3), 255, np.uint8)
    order = np.argsort(-d)  # far first: the nearest point of each pixel is drawn last
    for dx in (0, 1):
        for dy in (0, 1):
            img[np.minimum(py[order] + dy, h - 1), np.minimum(px[order] + dx, width - 1)] = col[order]
    return img


def fig_real() -> None:
    cloud = np.load(HERE / "data" / "real_prueba03_cloud.npz")
    kfs = list(csv.DictReader((HERE / "data" / "real_prueba03_keyframes.csv").read_text().splitlines()))
    names = {0: "upper floor", 1: "mezzanine", 2: "lower (identical)"}
    odo = [(float(k["time_s"]), float(k["odometry_height_m"])) for k in kfs if k["map"] == "single"]
    center = np.array([2.0, -6.0, -1.0])
    fig = plt.figure(figsize=(COL_W, 2.4))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.55, 1.0], hspace=0.22, wspace=0.04,
                          left=0.105, right=0.99, top=0.9, bottom=0.125)
    for col, (m, label) in enumerate((("floors", "StrataSLAM"), ("single", "Single map"))):
        ax = fig.add_subplot(gs[0, col])
        ax.imshow(render_cloud(cloud[m], 150, 25, 1000, 66.0, center, aspect=0.66), interpolation="antialiased")
        ax.set_axis_off()
        ax.set_title(label, fontsize=7, pad=1.5)
    for col, (m, label) in enumerate((("floors", "StrataSLAM"), ("single", "Single map"))):
        ax = fig.add_subplot(gs[1, col], sharey=fig.axes[-1] if col else None)
        for lv in (0, 1, 2):
            k = [(float(r["time_s"]), float(r["height_m"])) for r in kfs if r["map"] == m and int(r["level"]) == lv]
            ax.scatter(*zip(*k), s=1.0, color=FLOOR_LEVEL_COLORS[lv], lw=0)
        ax.plot(*zip(*odo), color="0.55", lw=0.9, zorder=0)
        ax.set_xlabel("Time (s)", labelpad=1, fontsize=7)
        ax.grid(True, lw=0.3, alpha=0.5)
        ax.set_ylim(-4.5, 3.0)
        ax.set_yticks([-4, -2, 0, 2])
        ax.tick_params(length=2, pad=1, labelleft=col == 0, labelsize=6)
        if col == 0:
            ax.set_ylabel("Height (m)", labelpad=1, fontsize=7)
    from matplotlib.lines import Line2D
    handles = [Line2D([], [], ls="", marker="o", ms=3, color=FLOOR_LEVEL_COLORS[lv], label=names[lv]) for lv in (0, 1, 2)]
    handles.append(Line2D([], [], color="0.55", lw=1, label="odometry alone"))
    fig.legend(handles=handles, loc="upper center", ncol=4, frameon=False, fontsize=6, handletextpad=0.2,
               columnspacing=0.9, handlelength=1.3, bbox_to_anchor=(0.53, 1.0), borderaxespad=0.1)
    fig.savefig(FIG / "fig_real.pdf", dpi=600)
    plt.close(fig)


def fig_evigs(batch: Path) -> None:
    rows = [r for r in csv.DictReader((batch / "results.csv").read_text().splitlines()) if r["arm"] == "real" and r["status"] == "ok"]
    rows.sort(key=lambda r: (r["kind"], r["seq"]))
    names = [r["seq"] for r in rows]
    err = np.array([float(r["err_m"]) for r in rows])
    kind = [r["kind"] for r in rows]
    fig, ax = plt.subplots(figsize=(COL_W, 1.9))
    colors = ["#1f77b4" if k == "one-way" else "#ff7f0e" for k in kind]
    ax.bar(range(len(rows)), err, color=colors, width=0.7)
    ax.set_xticks(range(len(rows)))
    ax.set_xticklabels(names, rotation=60, ha="right", fontsize=6.5)
    ax.set_ylabel("Height error (m)")
    ax.grid(True, axis="y", lw=0.3, alpha=0.5)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color="#1f77b4", label="One-way: |rise - H|"),
                       Patch(color="#ff7f0e", label="Round trip: |closure|")], frameon=False, loc="upper left")
    fig.tight_layout(pad=0.3)
    fig.savefig(FIG / "fig_evigs.pdf")
    plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--evigs", type=Path)
    a = ap.parse_args()
    FIG.mkdir(parents=True, exist_ok=True)
    if all((HERE / "data" / f"dump_{s}").is_dir() for s in ("S03", "S04")):
        fig_gate()
    fig_real()
    if a.evigs:
        fig_evigs(a.evigs)


if __name__ == "__main__":
    main()
