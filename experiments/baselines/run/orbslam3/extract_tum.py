#!/usr/bin/env python3
"""A Summit bag's ZED 2 RGB-D stream as a TUM RGB-D sequence, for ORB-SLAM3's rgbd_summit.

    extract_tum.py <bag> <out dir>

Writes <out>/rgb/<t>.png (the left image, rectified, its colour as is), <out>/depth/<t>.png (the registered depth, uint16 in
millimetres, 0 where the ZED gives none), <out>/associations.txt ("t rgb/<t>.png t depth/<t>.png", the pairs with
the same header stamp) and <out>/base_T_camera.txt (4x4, the camera's optical frame in base_link, from /tf_static),
which places the camera's frames along gravity for the scorer. Stamps are the messages' header stamps, the clock of
the floor labels (dump_bag.py).
"""
import sys
from pathlib import Path

import cv2
import numpy as np
import rosbag2_py
from rclpy.serialization import deserialize_message
from sensor_msgs.msg import Image
from tf2_msgs.msg import TFMessage

RGB, DEPTH = "/zed2/zed_node/left/image_rect_color", "/zed2/zed_node/depth/depth_registered"
BASE = "base_link"


def transform(t):
    q, p = t.rotation, t.translation
    x, y, z, w = q.x, q.y, q.z, q.w
    T = np.eye(4)
    T[:3, :3] = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                 [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                 [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
    T[:3, 3] = [p.x, p.y, p.z]
    return T


def chain(edges, child):
    """base_T_child from the static transforms (parent -> child)."""
    parent_of = {c: (p, T) for p, c, T in edges}
    T = np.eye(4)
    frame = child
    while frame != BASE:
        if frame not in parent_of:
            sys.exit(f"no static transform from {BASE} to {child} (stopped at {frame})")
        p, Tp = parent_of[frame]
        T = Tp @ T
        frame = p
    return T


def main():
    bag, out = sys.argv[1], Path(sys.argv[2])
    (out / "rgb").mkdir(parents=True, exist_ok=True)
    (out / "depth").mkdir(exist_ok=True)
    reader = rosbag2_py.SequentialReader()
    reader.open(rosbag2_py.StorageOptions(uri=bag), rosbag2_py.ConverterOptions("", ""))
    reader.set_filter(rosbag2_py.StorageFilter(topics=[RGB, DEPTH, "/tf_static"]))
    rgb, depth, edges, frame = set(), set(), [], None
    while reader.has_next():
        topic, data, _ = reader.read_next()
        if topic == "/tf_static":
            for t in deserialize_message(data, TFMessage).transforms:
                edges.append((t.header.frame_id.lstrip("/"), t.child_frame_id.lstrip("/"), transform(t.transform)))
            continue
        m = deserialize_message(data, Image)
        stamp = f"{m.header.stamp.sec}.{m.header.stamp.nanosec:09d}"
        if topic == RGB:
            img = np.frombuffer(m.data, np.uint8).reshape(m.height, m.step)[:, : m.width * 4].reshape(m.height, m.width, 4)
            cv2.imwrite(str(out / "rgb" / f"{stamp}.png"), img[:, :, :3])  # BGRA: BGR, as cv2 writes it
            rgb.add(stamp)
            frame = m.header.frame_id
        else:
            d = np.frombuffer(m.data, np.float32).reshape(m.height, m.step // 4)[:, : m.width]
            mm = np.where(np.isfinite(d) & (d > 0), np.round(d * 1000.0), 0).clip(0, 65535).astype(np.uint16)
            cv2.imwrite(str(out / "depth" / f"{stamp}.png"), mm)
            depth.add(stamp)
    both = sorted(rgb & depth, key=float)
    with open(out / "associations.txt", "w") as f:
        f.writelines(f"{s} rgb/{s}.png {s} depth/{s}.png\n" for s in both)
    np.savetxt(out / "base_T_camera.txt", chain(edges, frame))
    print(f"{len(both)} RGB-D pairs ({len(rgb)} colour, {len(depth)} depth), camera frame {frame}")


if __name__ == "__main__":
    main()
