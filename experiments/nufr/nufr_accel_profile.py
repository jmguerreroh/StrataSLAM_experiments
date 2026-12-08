#!/usr/bin/env python3
"""Vertical specific force of an IMU over a stretch of a rosbag2 recording, as means over `step` seconds minus the
stretch's median, and the rides it holds: a ride shows as a push and a brake of opposite signs (the sign of the
specific force along the IMU's gravity axis: a push up reads positive).

  nufr_accel_profile.py <bag_dir> <imu_topic> <from_s> <to_s> [step_s]
"""
import sys

import numpy as np
import rosbag2_py
from rclpy.serialization import deserialize_message
from sensor_msgs.msg import Imu

bag, topic, lo, hi = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
step = float(sys.argv[5]) if len(sys.argv) > 5 else 1.0
info = rosbag2_py.Info().read_metadata(bag, "mcap")
start = info.starting_time.nanoseconds
r = rosbag2_py.SequentialReader()
r.open(rosbag2_py.StorageOptions(uri=bag, storage_id="mcap"), rosbag2_py.ConverterOptions("", ""))
r.set_filter(rosbag2_py.StorageFilter(topics=[topic]))
r.seek(start + int(lo * 1e9))
rows = []
while r.has_next():
    _, data, t = r.read_next()
    s = (t - start) * 1e-9
    if s > hi:
        break
    a = deserialize_message(data, Imu).linear_acceleration
    rows.append((s, a.x, a.y, a.z))
a = np.array(rows)
g = np.median(a[:, 1:], axis=0)
up = g / np.linalg.norm(g)
av = a[:, 1:] @ up
edges = np.arange(lo, hi, step)
means = np.array([av[(a[:, 0] >= e) & (a[:, 0] < e + step)].mean() for e in edges])
base = np.median(means)
print(f"{topic}: {len(a)} samples, |g| {np.linalg.norm(g):.3f} m/s2; means over {step} s minus the median, m/s2")
for i in range(0, len(edges), 10):
    print(f"  {edges[i]:7.1f}s " + " ".join(f"{x - base:+.2f}" for x in means[i:i + 10]))
# A ride is a push and a brake: two pulses of opposite signs (seconds whose mean passes `PULSE` m/s2, same sign,
# consecutive) less than `PAIR_S` apart. Its height: the acceleration integrated twice between the rests around it.
PULSE, PAIR_S = 0.25, 30.0
d = means - base
pulses = []  # (first second, last second, sign)
for i, x in enumerate(d):
    if abs(x) <= PULSE:
        continue
    sign = 1 if x > 0 else -1
    if pulses and pulses[-1][2] == sign and edges[i] - pulses[-1][1] <= step * 1.5:
        pulses[-1] = (pulses[-1][0], edges[i], sign)
    else:
        pulses.append((edges[i], edges[i], sign))
k = 0
rides = []
while k + 1 < len(pulses):
    p, q = pulses[k], pulses[k + 1]
    if p[2] != q[2] and q[0] - p[1] <= PAIR_S:
        rides.append((p[0], q[1] + step, p[2]))
        k += 2
    else:
        print(f"  unpaired pulse at {p[0]:.0f}-{p[1] + step:.0f} s ({'+' if p[2] > 0 else '-'})")
        k += 1
if k < len(pulses):
    p = pulses[k]
    print(f"  unpaired pulse at {p[0]:.0f}-{p[1] + step:.0f} s ({'+' if p[2] > 0 else '-'})")
for s0, s1, sign in rides:
    b0, b1 = s0 - 1.0, s1 + 1.0
    sel = (a[:, 0] >= b0) & (a[:, 0] <= b1)
    rest = np.concatenate([av[(a[:, 0] >= b0 - 3) & (a[:, 0] < b0)], av[(a[:, 0] > b1) & (a[:, 0] <= b1 + 3)]])
    tk = a[sel, 0]
    dt = np.diff(tk, prepend=tk[0])
    vel = np.cumsum((av[sel] - rest.mean()) * dt)
    print(f"  ride {s0:.0f}-{s1:.0f} s {'up' if sign > 0 else 'down'}: height {np.sum(vel * dt):+.2f} m, "
          f"peak speed {vel[np.argmax(np.abs(vel))]:+.2f} m/s, end speed {vel[-1]:+.2f} m/s")
print("  windows: " + " ".join(f"{s0:.0f}:{s1:.0f}" for s0, s1, _ in rides))
