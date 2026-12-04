#!/usr/bin/env python3
"""A one-message rosbag2 with the VBR rig's /tf_static (os_sensor -> os_imu from vbr_calib.yaml's os_imu.T_b: the
LiDAR is the body), stamped at a given time, to merge into a converted VBR bag with `ros2 bag convert -i a -i b`.

  vbr_tf_bag.py <vbr_calib.yaml> <stamp_ns> <out_dir>
"""
import sys
from pathlib import Path

import numpy as np
import rosbag2_py
import yaml
from geometry_msgs.msg import TransformStamped
from rclpy.serialization import serialize_message
from rosbag2_py._storage import QoS
from scipy.spatial.transform import Rotation
from tf2_msgs.msg import TFMessage

calib, stamp, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
T = np.array(yaml.safe_load(Path(calib).read_text())["os_imu"]["T_b"])
tf = TransformStamped()
tf.header.stamp.sec, tf.header.stamp.nanosec = divmod(stamp, 10**9)
tf.header.frame_id, tf.child_frame_id = "os_sensor", "os_imu"
tf.transform.translation.x, tf.transform.translation.y, tf.transform.translation.z = map(float, T[:3, 3])
q = Rotation.from_matrix(T[:3, :3]).as_quat()
tf.transform.rotation.x, tf.transform.rotation.y, tf.transform.rotation.z, tf.transform.rotation.w = map(float, q)
w = rosbag2_py.SequentialWriter()
w.open(rosbag2_py.StorageOptions(uri=out, storage_id="mcap"), rosbag2_py.ConverterOptions("cdr", "cdr"))
qos = [QoS(1).transient_local().reliable()]
w.create_topic(rosbag2_py.TopicMetadata(id=0, name="/tf_static", type="tf2_msgs/msg/TFMessage",
                                        serialization_format="cdr", offered_qos_profiles=qos))
w.write("/tf_static", serialize_message(TFMessage(transforms=[tf])), stamp)
del w
