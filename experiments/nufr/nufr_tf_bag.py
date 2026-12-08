#!/usr/bin/env python3
"""A one-message rosbag2 with /tf_static os_sensor -> <frame> for each file given (frame=path): a 3x3 rotation
(translation unknown: zero) or a 4x4 transform, stamped at <stamp_ns>.

  nufr_tf_bag.py <stamp_ns> <out_dir> frame=R.txt ...
"""
import sys

import numpy as np
import rosbag2_py
from geometry_msgs.msg import TransformStamped
from rclpy.serialization import serialize_message
from rosbag2_py._storage import QoS
from scipy.spatial.transform import Rotation
from tf2_msgs.msg import TFMessage

stamp, out = int(sys.argv[1]), sys.argv[2]
tfs = []
for arg in sys.argv[3:]:
    frame, path = arg.split("=")
    tf = TransformStamped()
    tf.header.stamp.sec, tf.header.stamp.nanosec = divmod(stamp, 10**9)
    tf.header.frame_id, tf.child_frame_id = "os_sensor", frame
    T = np.loadtxt(path)
    if T.shape == (4, 4):
        t = tf.transform.translation
        t.x, t.y, t.z = map(float, T[:3, 3])
    q = tf.transform.rotation
    q.x, q.y, q.z, q.w = map(float, Rotation.from_matrix(T[:3, :3]).as_quat())
    tfs.append(tf)
w = rosbag2_py.SequentialWriter()
w.open(rosbag2_py.StorageOptions(uri=out, storage_id="mcap"), rosbag2_py.ConverterOptions("cdr", "cdr"))
w.create_topic(rosbag2_py.TopicMetadata(
    id=0, name="/tf_static", type="tf2_msgs/msg/TFMessage", serialization_format="cdr",
    offered_qos_profiles=[QoS(1).transient_local().reliable()]))
w.write("/tf_static", serialize_message(TFMessage(transforms=tfs)), stamp)
del w
