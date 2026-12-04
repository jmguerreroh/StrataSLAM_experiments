#!/usr/bin/env python3
"""floor_labels.py for a run that leaves a floor and comes back to it (ramp down and back up): the two stacked floors
are the first 20 s plateau and the 20 s window farthest from it in height, instead of the first and last plateaus.

    floor_labels_roundtrip.py <dump.npz from dump_bag.py> <out.csv>
"""
import csv
import sys

import numpy as np

BAND = 0.75  # m, as floor_labels.py
WIN = 20.0  # s


def heights(npz):
    """t (s), z (m): integral of wheel speed x IMU pitch, as floor_labels.py."""
    d = np.load(npz)
    imu, odom = d["imu"], d["odom"]
    t, ax = imu[:, 0], imu[:, 5]
    k = int(round(1 / np.median(np.diff(t))))  # noqa: RUF046 (as floor_labels.py)
    pitch = np.arcsin(np.clip(-np.convolve(ax, np.ones(k) / k, "same") / 9.81, -1, 1))
    v = np.interp(t, odom[:, 0], odom[:, 3])
    pitch -= np.median(pitch[np.abs(v) > 0.2])
    return t, np.cumsum(v * np.sin(pitch) * np.diff(t, prepend=t[0]))


def floors(t, z):
    """Height of the start plateau and of the window farthest from it."""
    start = np.median(z[t < t[0] + WIN])
    meds = [np.median(z[(t >= s) & (t < s + WIN)]) for s in np.arange(t[0], t[-1] - WIN, WIN / 2)]
    far = max(meds, key=lambda h: abs(h - start))
    return max(start, far), min(start, far)


def main():
    t, z = heights(sys.argv[1])
    top, bottom = floors(t, z)
    label = np.where(np.abs(z - top) < BAND, "top", np.where(np.abs(z - bottom) < BAND, "bottom", "between"))
    with open(sys.argv[2], "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["t", "z", "label"])
        for i in range(0, len(t), 10):
            w.writerow([f"{t[i]:.3f}", f"{z[i]:.3f}", label[i]])
    print(f"top {top:+.2f} bottom {bottom:+.2f} m;",
          {s: round(float(np.mean(label == s)), 3) for s in ("top", "bottom", "between")})


if __name__ == "__main__":
    main()
