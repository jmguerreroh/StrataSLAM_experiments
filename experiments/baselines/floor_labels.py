#!/usr/bin/env python3
"""Floor of every instant of a Summit bag, without any SLAM: height = integral of wheel speed x IMU pitch.

    floor_labels.py <dump.npz from dump_bag.py> <out.csv>

The Summit's IMU has x and y reversed (yaw 180 deg), so forward is -x and the pitch (nose up positive) is
asin(-a_x / g) over a 1 s mean; its mounting offset is the median pitch while the base moves (> 0.2 m/s), most of it
on level floors. The two stacked floors are the bag's first and last 20 s plateaus (prueba_00 climbs, prueba_03
descends); an instant within BAND of either plateau takes that floor ('top' or 'bottom'), any other is 'between'
(the outdoor mezzanine and the ramps). Writes t (s, bag time), z (m), label.
"""
import csv
import sys

import numpy as np

BAND = 0.75  # m: half the gap would be 2 m; the mezzanine lies 1.3 m from one floor and 2.7 m from the other

d = np.load(sys.argv[1])
imu, odom = d["imu"], d["odom"]
t, ax = imu[:, 0], imu[:, 5]
k = int(round(1 / np.median(np.diff(t))))  # noqa: RUF046 (a NumPy 1.x float64 rounds to a float64)
pitch = np.arcsin(np.clip(-np.convolve(ax, np.ones(k) / k, "same") / 9.81, -1, 1))
v = np.interp(t, odom[:, 0], odom[:, 3])
pitch -= np.median(pitch[np.abs(v) > 0.2])
z = np.cumsum(v * np.sin(pitch) * np.diff(t, prepend=t[0]))
first, last = np.median(z[t < t[0] + 20]), np.median(z[t > t[-1] - 20])
top, bottom = max(first, last), min(first, last)
label = np.where(np.abs(z - top) < BAND, "top", np.where(np.abs(z - bottom) < BAND, "bottom", "between"))
with open(sys.argv[2], "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["t", "z", "label"])
    for i in range(0, len(t), 10):  # 10 Hz
        w.writerow([f"{t[i]:.3f}", f"{z[i]:.3f}", label[i]])
print(f"top {top:+.2f} bottom {bottom:+.2f} m;", {s: round(float(np.mean(label == s)), 3) for s in ("top", "bottom", "between")})
