#!/usr/bin/env python3
"""Odyssey (University of Göttingen, CC BY 4.0) -> rosbag2 (MCAP, zstd chunks), from an extracted sequence.

Usage (with ROS 2 Jazzy sourced):
  odyssey_to_rosbag.py <sequence_dir> <out_dir>
    sequence_dir: the extracted archive (ouster/, m300/, refsys/, metadata/)
    out_dir:      writes <out_dir>/bag and <out_dir>/trajectory.tum

Format, as read from the data (ParkingGarage1, 2026-12-02) and the devkit's odyssey_dataloader.py:
  ouster/<stamp_ns>.bin   float32 x 6 per point, a 128 x 2048 image row by row: x y z (m, LiDAR frame, z up),
                          t (ns from the scan's stamp, 0..~100 ms), reflectivity, near infrared; NaN x y z = no return
  metadata/lidar_timestamps.txt   the scans' stamps (ns, epoch), one per line
  m300/imu.txt            iNAT M300 at 250 Hz: t (ns) qx qy qz qw cov(3) gyro xyz (rad/s) cov(3) accel xyz (m/s^2)
                          cov(3); already in the LiDAR's frame ("all outputs have already been transformed into the
                          same coordinate system")
  refsys/lidar_poses_ref.txt  the reference INS's LiDAR poses (3x4 row-major per line), one per scan, in order

The bag carries:
  /ouster/points  sensor_msgs/PointCloud2, frame os_lidar, x y z intensity t (float32; t in s from the scan's stamp),
                  the returns only (no NaN), stamped at the scan's stamp, 10 Hz
  /imu/data       sensor_msgs/Imu, frame os_lidar, 250 Hz, gyro and accelerometer only: the orientation the M300
                  fuses with RTK GNSS is left out (orientation_covariance[0] = -1), so the run does not lean on it
  /tf_static      base_link -> os_lidar (identity: the base is the LiDAR)
Next to the bag, trajectory.tum (t x y z qx qy qz qw): the reference LiDAR poses at the scans' stamps.
"""
import sys
from pathlib import Path

import numpy as np
import rosbag2_py
from builtin_interfaces.msg import Time
from geometry_msgs.msg import TransformStamped
from rclpy.serialization import serialize_message
from rosbag2_py._storage import QoS
from sensor_msgs.msg import Imu, PointCloud2, PointField
from tf2_msgs.msg import TFMessage

FIELDS = [PointField(name=n, offset=4 * i, datatype=PointField.FLOAT32, count=1)
          for i, n in enumerate(("x", "y", "z", "intensity", "t"))]
MCAP_ZSTD = Path(__file__).with_name("mcap_zstd.yaml")


def to_time(ns: int) -> Time:
    return Time(sec=ns // 1_000_000_000, nanosec=ns % 1_000_000_000)


def quat(r: np.ndarray) -> tuple[float, float, float, float]:
    """Rotation matrix -> (x, y, z, w)."""
    w = np.sqrt(max(0.0, 1.0 + r[0, 0] + r[1, 1] + r[2, 2])) / 2
    x = np.copysign(np.sqrt(max(0.0, 1.0 + r[0, 0] - r[1, 1] - r[2, 2])) / 2, r[2, 1] - r[1, 2])
    y = np.copysign(np.sqrt(max(0.0, 1.0 - r[0, 0] + r[1, 1] - r[2, 2])) / 2, r[0, 2] - r[2, 0])
    z = np.copysign(np.sqrt(max(0.0, 1.0 - r[0, 0] - r[1, 1] + r[2, 2])) / 2, r[1, 0] - r[0, 1])
    n = np.sqrt(w * w + x * x + y * y + z * z)
    return float(x / n), float(y / n), float(z / n), float(w / n)


def read_stamps(path: Path) -> list[int]:
    """Integer ns stamps read as text: epoch ns need 61 bits, more than a float64 carries."""
    return [int(line.split()[0]) for line in path.read_text().splitlines() if line.strip()]


def convert(seq: Path, out: Path) -> None:
    scans = read_stamps(seq / "metadata" / "lidar_timestamps.txt")
    assert scans == sorted(scans), "lidar_timestamps.txt is not sorted"
    imu_lines = [line.split() for line in (seq / "m300" / "imu.txt").read_text().splitlines() if line.strip()]
    poses = np.loadtxt(seq / "refsys" / "lidar_poses_ref.txt").reshape(-1, 3, 4)
    if len(poses) != len(scans):
        raise SystemExit(f"{len(poses)} reference poses for {len(scans)} scans")

    out.mkdir(parents=True, exist_ok=True)
    storage = rosbag2_py.StorageOptions(uri=str(out / "bag"), storage_id="mcap",
                                        storage_config_uri=str(MCAP_ZSTD) if MCAP_ZSTD.exists() else "")
    writer = rosbag2_py.SequentialWriter()
    writer.open(storage, rosbag2_py.ConverterOptions(input_serialization_format="cdr",
                                                     output_serialization_format="cdr"))
    topics = [("/imu/data", "sensor_msgs/msg/Imu", []), ("/ouster/points", "sensor_msgs/msg/PointCloud2", []),
              ("/tf_static", "tf2_msgs/msg/TFMessage", [QoS(1).transient_local().reliable()])]
    for i, (name, kind, qos) in enumerate(topics):
        writer.create_topic(rosbag2_py.TopicMetadata(id=i, name=name, type=kind, serialization_format="cdr",
                                                     offered_qos_profiles=qos))

    t0 = min(scans[0], int(imu_lines[0][0]))
    tf = TransformStamped()
    tf.header.stamp, tf.header.frame_id, tf.child_frame_id = to_time(t0), "base_link", "os_lidar"
    tf.transform.rotation.w = 1.0
    writer.write("/tf_static", serialize_message(TFMessage(transforms=[tf])), t0)

    # Merge the two streams in time order.
    events = [(int(p[0]), 0, i) for i, p in enumerate(imu_lines)] + [(s, 1, i) for i, s in enumerate(scans)]
    events.sort()
    n_imu = n_scan = 0
    for stamp, kind, i in events:
        if kind == 0:
            p = imu_lines[i]
            m = Imu()
            m.header.stamp, m.header.frame_id = to_time(stamp), "os_lidar"
            m.orientation_covariance[0] = -1.0  # no orientation: the M300's is fused with RTK GNSS
            m.angular_velocity.x, m.angular_velocity.y, m.angular_velocity.z = (float(v) for v in p[8:11])
            m.linear_acceleration.x, m.linear_acceleration.y, m.linear_acceleration.z = (float(v) for v in p[14:17])
            m.angular_velocity_covariance = [float(p[11]), 0.0, 0.0, 0.0, float(p[12]), 0.0, 0.0, 0.0, float(p[13])]
            m.linear_acceleration_covariance = [float(p[17]), 0.0, 0.0, 0.0, float(p[18]), 0.0, 0.0, 0.0,
                                                float(p[19])]
            writer.write("/imu/data", serialize_message(m), stamp)
            n_imu += 1
        else:
            raw = np.fromfile(seq / "ouster" / f"{stamp}.bin", dtype="<f4").reshape(-1, 6)
            raw = raw[np.isfinite(raw[:, :3]).all(axis=1)]
            pts = np.empty((len(raw), 5), dtype=np.float32)
            pts[:, :3] = raw[:, :3]
            pts[:, 3] = raw[:, 4]  # reflectivity
            pts[:, 4] = raw[:, 3] * 1e-9  # ns -> s from the scan's stamp
            c = PointCloud2()
            c.header.stamp, c.header.frame_id = to_time(stamp), "os_lidar"
            c.height, c.width = 1, len(pts)
            c.fields, c.is_bigendian, c.point_step = FIELDS, False, 20
            c.row_step, c.is_dense = 20 * len(pts), True
            c.data = pts.tobytes()
            writer.write("/ouster/points", serialize_message(c), stamp)
            n_scan += 1
    del writer

    with open(out / "trajectory.tum", "w") as tum:
        for stamp, p in zip(scans, poses):
            x, y, z, w = quat(p[:, :3])
            tum.write(f"{stamp // 1_000_000_000}.{stamp % 1_000_000_000:09d} "
                      f"{p[0, 3]:.6f} {p[1, 3]:.6f} {p[2, 3]:.6f} {x:.9f} {y:.9f} {z:.9f} {w:.9f}\n")
    print(f"{seq.name}: imu={n_imu} scans={n_scan} -> {out / 'bag'}", flush=True)


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__, file=sys.stderr)
        return 2
    seq, out = Path(sys.argv[1]), Path(sys.argv[2])
    if (out / "bag").exists():
        print(f"{out / 'bag'} exists: remove it first", file=sys.stderr)
        return 1
    convert(seq, out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
