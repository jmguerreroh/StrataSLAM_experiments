#!/usr/bin/env python3
"""GEODE Stairs_Gamma (ROS 1, Livox Avia CustomMsg) to a ROS 2 MCAP bag that StrataSLAM reads.

    livox_to_ros2.py <in.bag> <out_dir>

Writes /imu/data (the Xsens, unchanged) and /livox/points (sensor_msgs/PointCloud2: x y z intensity t, with t the
point's offset from the message stamp in ns, uint32), no TF: geode_tf_bag.py gamma adds livox_frame -> imu_link (the
published T_IMU_LiDAR inverted) with its latched QoS. Run with a python that has rosbags (geode_to_rosbag.sh does).
"""
import struct
import sys

import numpy as np
from rosbags.rosbag1 import Reader
from rosbags.rosbag2 import StoragePlugin, Writer
from rosbags.typesys import Stores, get_types_from_msg, get_typestore


def main(src, dst):
    ros1 = get_typestore(Stores.ROS1_NOETIC)
    ros2 = get_typestore(Stores.ROS2_JAZZY)
    with Reader(src) as r:
        for c in r.connections:
            if c.msgtype.startswith("livox_ros_driver"):
                ros1.register(get_types_from_msg(c.msgdef.data, c.msgtype))
        PointCloud2 = ros2.types["sensor_msgs/msg/PointCloud2"]
        PointField = ros2.types["sensor_msgs/msg/PointField"]
        Header = ros2.types["std_msgs/msg/Header"]
        fields = [PointField(name=n, offset=o, datatype=d, count=1)
                  for n, o, d in (("x", 0, 7), ("y", 4, 7), ("z", 8, 7), ("intensity", 12, 7), ("t", 16, 6))]
        with Writer(dst, version=8, storage_plugin=StoragePlugin.MCAP) as w:
            imu_c = w.add_connection("/imu/data", "sensor_msgs/msg/Imu", typestore=ros2)
            pc_c = w.add_connection("/livox/points", "sensor_msgs/msg/PointCloud2", typestore=ros2)
            conns = [c for c in r.connections if c.topic in ("/imu/data", "/livox/lidar")]
            n = 0
            for c, t, raw in r.messages(connections=conns):
                if c.topic == "/imu/data":
                    m = ros1.deserialize_ros1(raw, c.msgtype)
                    w.write(imu_c, t, ros2.serialize_cdr(m, "sensor_msgs/msg/Imu"))
                    continue
                m = ros1.deserialize_ros1(raw, c.msgtype)
                pts = m.points
                # offset_time counts from timebase, which is the LiDAR's own clock (488 s since power-on on
                # Stairs_Gamma) and not the header's: the point's offset from the stamp is offset_time itself.
                # Subtracting the stamp made every t negative, clamped to 0: no deskew.
                buf = bytearray()
                k = 0
                for p in pts:
                    if p.x == 0.0 and p.y == 0.0 and p.z == 0.0:
                        continue
                    buf += struct.pack("<ffffI", p.x, p.y, p.z, float(p.reflectivity), int(p.offset_time))
                    k += 1
                pc = PointCloud2(header=Header(stamp=m.header.stamp, frame_id="livox_frame"), height=1, width=k,
                                 fields=fields, is_bigendian=False, point_step=20, row_step=20 * k,
                                 data=np.frombuffer(bytes(buf), dtype=np.uint8), is_dense=True)
                w.write(pc_c, t, ros2.serialize_cdr(pc, "sensor_msgs/msg/PointCloud2"))
                n += 1
    print(f"{n} scans written to {dst}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
