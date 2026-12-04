#!/usr/bin/env python3
"""Dump the wheel odometry and the IMU of a Summit bag to an .npz (for the independent floor labels).

    dump_bag.py <bag> <out.npz>
"""
import sys

import numpy as np
import rosbag2_py
from nav_msgs.msg import Odometry
from rclpy.serialization import deserialize_message
from sensor_msgs.msg import Imu

reader = rosbag2_py.SequentialReader()
reader.open(rosbag2_py.StorageOptions(uri=sys.argv[1]), rosbag2_py.ConverterOptions("", ""))
reader.set_filter(rosbag2_py.StorageFilter(topics=["/imu/data", "/robotnik_base_control/odom"]))
imu, odom = [], []
while reader.has_next():
    topic, data, _ = reader.read_next()
    if topic == "/imu/data":
        m = deserialize_message(data, Imu)
        o, a = m.orientation, m.linear_acceleration
        imu.append((m.header.stamp.sec + m.header.stamp.nanosec * 1e-9, o.x, o.y, o.z, o.w, a.x, a.y, a.z))
    else:
        m = deserialize_message(data, Odometry)
        p, t = m.pose.pose.position, m.twist.twist
        odom.append((m.header.stamp.sec + m.header.stamp.nanosec * 1e-9, p.x, p.y, t.linear.x, t.angular.z))
np.savez(sys.argv[2], imu=np.array(imu), odom=np.array(odom))
print(len(imu), len(odom))
