#!/usr/bin/env python3
"""Elevator-VIGS (Hugging Face Rui5125/Elevator-VIGS) -> rosbag2 (MCAP), read straight from the downloaded zips.

Usage (with ROS 2 Jazzy sourced):
  elevator_vigs_to_rosbag.py <dataset_dir> <out_dir> [sequence ...] [--no-images]
    dataset_dir: the download (manifest.csv, real/<Seq>.zip, real/<Seq>_lidar.zip, sim/...)
    out_dir:     writes <out_dir>/<arm>/<Seq>/bag (rosbag2, MCAP) plus the files below
  Without sequences, every sequence whose two zips are complete (<zip>.ok) and that has no bag yet.

The bag carries, every stamp on the sequence's own clock (the clock of MT-Pose.txt):
  /imu/data                     sensor_msgs/Imu, frame imu_link (the body frame), 400 Hz, no orientation
  /lidar/points                 sensor_msgs/PointCloud2, frame lidar_link, x y z intensity t (float32; t in s from
                                the scan's first point), stamped at that first point, 10 Hz
  /camera/image_raw/compressed  sensor_msgs/CompressedImage, frame camera_optical: the released JPG (real,
                                1600x1296, 10 Hz) or PNG (sim, 640x480, 20 Hz) bytes as they are, no depth
  /camera/camera_info           sensor_msgs/CameraInfo, pinhole from calib.txt, no distortion
  /tf_static                    imu_link -> lidar_link (T_bl) and imu_link -> camera_optical (T_cb^-1), from the
                                README's extrinsics
Next to the bag:
  trajectory.tum   MT-Pose.txt as TUM (t x y z qx qy qz qw): the exact ground truth on sim; on real, the rig's own
                   LiDAR-inertial solution (good on the walks, drifts through and after a ride: not a ground truth)
  floors.csv       sim only, stamp_ns,floor from events.json (rides left out), for `strataslam eval --gt`
  events.json | control_points.json, calib.txt   the sequence's labels, as released

The clocks follow the dataset's to_rosbag.py: a real scan is stamped at its first point (sensor clock, ns); a sim
scan's points are on the simulator clock and move to epoch + (t - sim_t0), and the warm-up scans before the epoch
are dropped.

Elevator-VIGS is CC BY-NC 4.0: these bags are for your own evaluation, not to be redistributed.
"""
import csv
import io
import json
import sys
import zipfile
from pathlib import Path

import numpy as np
import rosbag2_py
from builtin_interfaces.msg import Time
from geometry_msgs.msg import TransformStamped
from rclpy.serialization import serialize_message
from rosbag2_py._storage import QoS
from sensor_msgs.msg import CameraInfo, CompressedImage, Imu, PointCloud2, PointField
from tf2_msgs.msg import TFMessage

# README "Extrinsics": T_cb maps body (IMU) points into the camera frame, T_bl LiDAR points into the body frame.
EXTRINSICS = {
    "real": {
        "T_cb": [[2.38e-03, -1.0, 8.30e-04, 5.68021088e-02],
                 [-1.00e-05, -8.30e-04, -1.0, 2.70171357e-02],
                 [1.0, 2.38e-03, -1.00e-05, 2.45616807e-02],
                 [0, 0, 0, 1]],
        "T_bl": [[1, 0, 0, -0.0254], [0, 1, 0, 0.0330], [0, 0, 1, 0.0221], [0, 0, 0, 1]],
    },
    "sim": {
        "T_cb": [[0, -1, 0, 0.00], [0, 0, -1, 0.02], [1, 0, 0, -0.03], [0, 0, 0, 1]],
        "T_bl": [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0.1], [0, 0, 0, 1]],
    },
}
EPOCH_NS = {"real": 0, "sim": 1754000000000000000}
FIELDS = [PointField(name=n, offset=4 * i, datatype=PointField.FLOAT32, count=1)
          for i, n in enumerate(("x", "y", "z", "intensity", "t"))]


def stamp_ns(text: str) -> int:
    """A stamp as written in the dataset -> ns: an integer is already ns (sim), a decimal is seconds (real).
    Parsed as text: epoch ns need 61 bits, more than a float64 carries."""
    text = text.strip()
    if text.isdigit():
        return int(text)
    whole, _, frac = text.partition(".")
    return int(whole) * 1_000_000_000 + int((frac + "000000000")[:9])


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


def transform(parent: str, child: str, t: np.ndarray, stamp: int) -> TransformStamped:
    """`t`: the child's pose in the parent frame (maps child points into the parent)."""
    tf = TransformStamped()
    tf.header.stamp, tf.header.frame_id, tf.child_frame_id = to_time(stamp), parent, child
    tf.transform.translation.x, tf.transform.translation.y, tf.transform.translation.z = (float(v) for v in t[:3, 3])
    (tf.transform.rotation.x, tf.transform.rotation.y, tf.transform.rotation.z,
     tf.transform.rotation.w) = quat(t[:3, :3])
    return tf


def convert(dataset: Path, arm: str, seq: str, out: Path, images: bool) -> None:
    main_zip = zipfile.ZipFile(dataset / arm / f"{seq}.zip")
    lidar_zip = zipfile.ZipFile(dataset / arm / f"{seq}_lidar.zip")
    root = f"{arm}/{seq}/"
    read = lambda name: main_zip.read(root + name)
    out.mkdir(parents=True, exist_ok=True)
    epoch = EPOCH_NS[arm]

    events: list[tuple[int, str, object]] = []
    # IMU: timestamp,gx,gy,gz,ax,ay,az (rad/s, m/s^2); real has a header line.
    for line in read("imu.txt").decode().splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        p = line.split(",")
        events.append((stamp_ns(p[0]), "/imu/data", [float(v) for v in p[1:7]]))
    n_imu = len(events)
    # LiDAR: one npz per scan, its points' absolute times in ns (sim: on the simulator clock).
    for name in sorted(n for n in lidar_zip.namelist() if n.endswith(".npz")):
        events.append((-1, "/lidar/points", name))  # stamped when read (it needs the scan's own times)
    if images:
        for name in sorted(n for n in main_zip.namelist() if n.startswith(root + "images/") and n[-4:] in (".jpg", ".png")):
            events.append((stamp_ns(Path(name).stem), "/camera/image_raw/compressed", name))

    # The scans' stamps: their first point, moved to the epoch on sim. Read once here (only the times) to sort.
    scans: list[tuple[int, str, object]] = []
    sim_t0 = None
    for stamp, topic, payload in events:
        if topic != "/lidar/points":
            continue
        d = np.load(io.BytesIO(lidar_zip.read(payload)), allow_pickle=False)
        t_first = int(d["timestamp"].min())
        if arm == "sim":
            if sim_t0 is None:
                sim_t0 = round(float(d["sim_t0"]) * 1e9)
            t_first = epoch + (t_first - sim_t0)
            if t_first < epoch:  # a warm-up scan, before the epoch
                continue
        scans.append((t_first, topic, payload))
    events = [e for e in events if e[1] != "/lidar/points"] + scans
    events.sort(key=lambda e: e[0])

    writer = rosbag2_py.SequentialWriter()
    writer.open(rosbag2_py.StorageOptions(uri=str(out / "bag"), storage_id="mcap"),
                rosbag2_py.ConverterOptions(input_serialization_format="cdr", output_serialization_format="cdr"))
    topics = [("/imu/data", "sensor_msgs/msg/Imu", []), ("/lidar/points", "sensor_msgs/msg/PointCloud2", []),
              ("/tf_static", "tf2_msgs/msg/TFMessage", [QoS(1).transient_local().reliable()])]
    if images:
        topics += [("/camera/image_raw/compressed", "sensor_msgs/msg/CompressedImage", []),
                   ("/camera/camera_info", "sensor_msgs/msg/CameraInfo", [])]
    for i, (name, kind, qos) in enumerate(topics):
        writer.create_topic(rosbag2_py.TopicMetadata(id=i, name=name, type=kind, serialization_format="cdr",
                                                     offered_qos_profiles=qos))

    ext = EXTRINSICS[arm]
    t0 = events[0][0]
    writer.write("/tf_static", serialize_message(TFMessage(transforms=[
        transform("imu_link", "lidar_link", np.asarray(ext["T_bl"], dtype=float), t0),
        transform("imu_link", "camera_optical", np.linalg.inv(np.asarray(ext["T_cb"], dtype=float)), t0),
    ])), t0)

    fx, fy, cx, cy = (float(v) for v in read("calib.txt").decode().split()[:4])
    info = CameraInfo(distortion_model="plumb_bob", d=[0.0] * 5)
    info.k = [fx, 0.0, cx, 0.0, fy, cy, 0.0, 0.0, 1.0]
    info.r = [1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0]
    info.p = [fx, 0.0, cx, 0.0, 0.0, fy, cy, 0.0, 0.0, 0.0, 1.0, 0.0]
    info.header.frame_id = "camera_optical"
    image_size = None

    n_scan = n_img = 0
    for stamp, topic, payload in events:
        if topic == "/imu/data":
            g = payload
            m = Imu()
            m.header.stamp, m.header.frame_id = to_time(stamp), "imu_link"
            m.orientation_covariance[0] = -1.0  # no orientation
            m.angular_velocity.x, m.angular_velocity.y, m.angular_velocity.z = g[0], g[1], g[2]
            m.linear_acceleration.x, m.linear_acceleration.y, m.linear_acceleration.z = g[3], g[4], g[5]
            writer.write(topic, serialize_message(m), stamp)
        elif topic == "/lidar/points":
            d = np.load(io.BytesIO(lidar_zip.read(payload)), allow_pickle=False)
            ts = d["timestamp"].astype(np.int64)
            pts = np.zeros((len(ts), 5), dtype=np.float32)
            pts[:, :3] = d["data"]
            pts[:, 3] = d["intensity"] if "intensity" in d.files else 1.0
            pts[:, 4] = (ts - ts.min()) * 1e-9
            c = PointCloud2()
            c.header.stamp, c.header.frame_id = to_time(stamp), "lidar_link"
            c.height, c.width = 1, pts.shape[0]
            c.fields, c.is_bigendian, c.point_step = FIELDS, False, 20
            c.row_step, c.is_dense = 20 * pts.shape[0], True
            c.data = pts.tobytes()
            writer.write(topic, serialize_message(c), stamp)
            n_scan += 1
        else:
            data = main_zip.read(payload)
            if image_size is None:  # from the first image's header, without decoding it
                import cv2
                img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_UNCHANGED)
                image_size = (img.shape[1], img.shape[0])
                info.width, info.height = image_size
            m = CompressedImage(format="jpeg" if payload.endswith(".jpg") else "png", data=data)
            m.header.stamp, m.header.frame_id = to_time(stamp), "camera_optical"
            writer.write(topic, serialize_message(m), stamp)
            info.header.stamp = m.header.stamp
            writer.write("/camera/camera_info", serialize_message(info), stamp)
            n_img += 1
    del writer

    # Ground truth (sim) / the rig's own solution (real): MT-Pose t x y z qw qx qy qz -> TUM t x y z qx qy qz qw.
    with open(out / "trajectory.tum", "w") as tum:
        for line in read("MT-Pose.txt").decode().splitlines():
            p = line.split()
            if len(p) == 8:
                tum.write(" ".join([p[0], p[1], p[2], p[3], p[5], p[6], p[7], p[4]]) + "\n")
    labels = "events.json" if arm == "sim" else "control_points.json"
    (out / labels).write_bytes(read(labels))
    (out / "calib.txt").write_bytes(read("calib.txt"))
    if arm == "sim":  # the floor of every ground-truth pose that is not inside a ride
        ev = json.loads(read("events.json"))
        legs = sorted(ev["legs"], key=lambda leg: leg["t_start_ns"])
        with open(out / "floors.csv", "w") as f:
            f.write("stamp_ns,floor\n")
            for line in read("MT-Pose.txt").decode().splitlines():
                p = line.split()
                if len(p) != 8:
                    continue
                t = stamp_ns(p[0])
                floor = legs[0]["from_floor"] if legs else 0
                riding = False
                for leg in legs:
                    if t >= leg["t_stop_ns"]:
                        floor = leg["to_floor"]
                    elif t >= leg["t_start_ns"]:
                        riding = True
                if not riding:
                    f.write(f"{t},{floor}\n")
    print(f"{arm}/{seq}: imu={n_imu} scans={n_scan} images={n_img} -> {out / 'bag'}", flush=True)


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) < 2:
        print(__doc__, file=sys.stderr)
        return 2
    dataset, out_root, wanted = Path(args[0]), Path(args[1]), set(args[2:])
    images = "--no-images" not in sys.argv
    with open(dataset / "manifest.csv", newline="") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        seq, arm = row["sequence"].strip(), row["arm"].strip()
        if wanted and seq not in wanted:
            continue
        out = out_root / arm / seq
        if (out / "bag").exists():
            if wanted:
                print(f"{out / 'bag'} exists: remove it first", file=sys.stderr)
            continue
        if not all((dataset / arm / f"{seq}{s}.zip.ok").exists() for s in ("", "_lidar")):
            if wanted:
                print(f"{arm}/{seq}: its zips are not downloaded (and checked) yet", file=sys.stderr)
            continue
        convert(dataset, arm, seq, out, images)
    return 0


if __name__ == "__main__":
    sys.exit(main())
