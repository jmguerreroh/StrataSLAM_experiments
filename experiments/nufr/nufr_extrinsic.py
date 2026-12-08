#!/usr/bin/env python3
"""Rotation of NUFR-M3F's VN-100 and ZED 2i IMUs with respect to the Ouster's own IMU (one rigid body, and the
bags carry no TF): Kabsch over the low-passed angular rates and specific forces, R such that v_ouster = R v_imu.
Writes <out>/R_os_imu__<frame>.txt (3x3). Needs rosbags and SciPy.

  nufr_extrinsic.py <bag (ROS 1 or converted)> <out_dir>
"""
import sys
from pathlib import Path

import numpy as np
from rosbags.highlevel import AnyReader
from scipy.spatial.transform import Rotation

REFERENCE = "/ouster/imu"
OTHERS = ("/imu/imu_uncompensated", "/zed2i/zed_node/imu/data_raw")
WINDOW_S, GRID_S = 0.5, 0.02


def main() -> None:
    bag, out = Path(sys.argv[1]), Path(sys.argv[2])
    rows: dict[str, list] = {t: [] for t in (REFERENCE, *OTHERS)}
    frames = {}
    with AnyReader([bag]) as r:
        for c, _, raw in r.messages(connections=[c for c in r.connections if c.topic in rows]):
            m = r.deserialize(raw, c.msgtype)
            frames[c.topic] = m.header.frame_id
            w, a = m.angular_velocity, m.linear_acceleration
            rows[c.topic].append((m.header.stamp.sec + m.header.stamp.nanosec * 1e-9,
                                  w.x, w.y, w.z, a.x, a.y, a.z))
    data = {}
    for k, v in rows.items():
        d = np.array(v)
        data[k] = d[np.argsort(d[:, 0])]
    ref = data[REFERENCE]
    grid = np.arange(ref[0, 0] + 1, ref[-1, 0] - 1, GRID_S)

    def low_pass(d: np.ndarray) -> np.ndarray:  # moving average of WINDOW_S, sampled on the grid
        cs = np.cumsum(np.vstack([np.zeros(6), d[:, 1:]]), axis=0)
        i0 = np.searchsorted(d[:, 0], grid - WINDOW_S / 2)
        i1 = np.searchsorted(d[:, 0], grid + WINDOW_S / 2)
        return (cs[i1] - cs[i0]) / (i1 - i0)[:, None]

    b6 = low_pass(ref)
    for k in OTHERS:
        a6 = low_pass(data[k])
        # Rates in rad/s and forces in units of g, so that neither swamps the other.
        a = np.vstack([a6[:, :3], a6[:, 3:] / 9.8])
        b = np.vstack([b6[:, :3], b6[:, 3:] / 9.8])
        u, s, vt = np.linalg.svd(b.T @ a)
        d = np.sign(np.linalg.det(u @ vt))
        rot = u @ np.diag([1, 1, d]) @ vt
        rate = np.sqrt(((b6[:, :3] - a6[:, :3] @ rot.T) ** 2).sum(1).mean())
        force = np.sqrt(((b6[:, 3:] - a6[:, 3:] @ rot.T) ** 2).sum(1).mean())
        rpy = Rotation.from_matrix(rot).as_euler("xyz", degrees=True).round(2)
        print(f"{k} frame {frames[k]}: det sign {d:+.0f}, singular values {s.round(2)}, rpy deg {rpy}")
        print(f"   residual rate {rate:.4f} rad/s (signal rms {np.sqrt((b6[:, :3] ** 2).sum(1).mean()):.4f}), "
              f"force {force:.3f} m/s2")
        np.savetxt(out / f"R_os_imu__{frames[k]}.txt", rot)


if __name__ == "__main__":
    main()
