#!/usr/bin/env python3
"""Exit 0 when the bag's /tf carries odom -> base_footprint within its first messages, 1 otherwise."""
import sys

import rosbag2_py
from rclpy.serialization import deserialize_message
from tf2_msgs.msg import TFMessage

r = rosbag2_py.SequentialReader()
r.open(rosbag2_py.StorageOptions(uri=sys.argv[1]), rosbag2_py.ConverterOptions("", ""))
r.set_filter(rosbag2_py.StorageFilter(topics=["/tf"]))
for _ in range(2000):
    if not r.has_next():
        break
    for x in deserialize_message(r.read_next()[1], TFMessage).transforms:
        if (x.header.frame_id, x.child_frame_id) == ("odom", "base_footprint"):
            sys.exit(0)
sys.exit(1)
