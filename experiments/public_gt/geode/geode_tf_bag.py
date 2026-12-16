"""Copy of a converted GEODE bag with one /tf_static message first: the LiDAR -> imu_link transform, the published
T_IMU_LiDAR of the rig's calibration file inverted (the bags carry no TF; a static publisher alongside the node is not
heard within its 3 s wait). geode_tf_bag.py <alpha|beta|gamma> <in bag> <out bag>"""
import sys

import rosbag2_py
from geometry_msgs.msg import TransformStamped
from rclpy.serialization import serialize_message
from rosbag2_py._storage import QoS
from tf2_msgs.msg import TFMessage

# parent (the LiDAR's frame), translation, quaternion xyzw: inverse of T_IMU_LiDAR in <rig>_config.yaml
TF = {
    "alpha": ("velodyne", (-0.01515, 0.08473, -0.06251), (-0.012609, 0.00294, 0.022288, 0.999668)),
    "beta": ("os_sensor", (0.02501, 0.03709, -0.06227), (0.006892, 0.002319, 0.025994, 0.999636)),
    "gamma": ("livox_frame", (-0.04954, 0.01182, -0.02674), (0.012716, -0.001048, 0.013747, 0.999824)),
}
rig, src, dst = sys.argv[1:4]
parent, t, q = TF[rig]
r = rosbag2_py.SequentialReader()
r.open(rosbag2_py.StorageOptions(uri=src), rosbag2_py.ConverterOptions("", ""))
topics = r.get_all_topics_and_types()
w = rosbag2_py.SequentialWriter()
w.open(rosbag2_py.StorageOptions(uri=dst, storage_id="mcap"), rosbag2_py.ConverterOptions("cdr", "cdr"))
for i, tp in enumerate(topics):
    w.create_topic(rosbag2_py.TopicMetadata(id=i, name=tp.name, type=tp.type, serialization_format="cdr"))
w.create_topic(rosbag2_py.TopicMetadata(id=len(topics), name="/tf_static", type="tf2_msgs/msg/TFMessage",
                                        serialization_format="cdr",
                                        offered_qos_profiles=[QoS(1).transient_local().reliable()]))
first = True
while r.has_next():
    topic, data, stamp = r.read_next()
    if first:
        tf = TransformStamped()
        tf.header.stamp.sec, tf.header.stamp.nanosec = divmod(stamp, 10**9)
        tf.header.frame_id, tf.child_frame_id = parent, "imu_link"
        tf.transform.translation.x, tf.transform.translation.y, tf.transform.translation.z = t
        tf.transform.rotation.x, tf.transform.rotation.y, tf.transform.rotation.z, tf.transform.rotation.w = q
        w.write("/tf_static", serialize_message(TFMessage(transforms=[tf])), stamp)
        first = False
    w.write(topic, data, stamp)
del w
