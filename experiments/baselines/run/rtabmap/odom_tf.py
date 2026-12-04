#!/usr/bin/env python3
"""Publish the wheel odometry (/robotnik_base_control/odom) as the TF odom -> base_footprint, for bags that recorded
the topic but not its TF (RTAB-Map's `odom` guess needs the TF)."""
import rclpy
from geometry_msgs.msg import TransformStamped
from nav_msgs.msg import Odometry
from rclpy.node import Node
from tf2_ros import TransformBroadcaster


class OdomTf(Node):
    def __init__(self):
        super().__init__("odom_tf", parameter_overrides=[rclpy.parameter.Parameter("use_sim_time", value=True)])
        self.br = TransformBroadcaster(self)
        self.create_subscription(Odometry, "/robotnik_base_control/odom", self.cb, 100)

    def cb(self, m):
        t = TransformStamped()
        t.header = m.header
        t.child_frame_id = m.child_frame_id
        p, q = m.pose.pose.position, m.pose.pose.orientation
        t.transform.translation.x, t.transform.translation.y, t.transform.translation.z = p.x, p.y, p.z
        t.transform.rotation = q
        self.br.sendTransform(t)


rclpy.init()
rclpy.spin(OdomTf())
