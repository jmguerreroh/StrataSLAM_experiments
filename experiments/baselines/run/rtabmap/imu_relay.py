#!/usr/bin/env python3
"""Republishes the Summit's /imu/data as /imu/fixed in frame imu_fixed: the bag's TF puts imu_link = base_link, but the
IMU reads x and y reversed (yaw 180 deg); the launch publishes base_link -> imu_fixed with that yaw."""
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Imu


class Relay(Node):
    def __init__(self):
        super().__init__("imu_relay")
        self.pub = self.create_publisher(Imu, "/imu/fixed", 200)
        self.create_subscription(Imu, "/imu/data", self.cb, 200)

    def cb(self, m):
        m.header.frame_id = "imu_fixed"
        self.pub.publish(m)


rclpy.init()
rclpy.spin(Relay())
