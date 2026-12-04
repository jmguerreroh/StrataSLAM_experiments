#!/usr/bin/env python3
"""kiss_slam_pipeline for rosbag2 files without message definitions (the 2026-01 Summit bags, sqlite3 written before
type descriptions were stored): rosbags' AnyReader gets the ROS 2 Jazzy typestore as default. Same arguments as
kiss_slam_pipeline.

    kiss_slam_old_bag.py <bag> [kiss_slam_pipeline options]
"""
import sys

import rosbags.highlevel
from rosbags.highlevel import anyreader
from rosbags.typesys import Stores, get_typestore

_init = anyreader.AnyReader.__init__


def _init_with_typestore(self, paths, *args, **kwargs):
    kwargs.setdefault("default_typestore", get_typestore(Stores.ROS2_JAZZY))
    _init(self, paths, *args, **kwargs)


anyreader.AnyReader.__init__ = _init_with_typestore
rosbags.highlevel.AnyReader.__init__ = _init_with_typestore

from kiss_slam.tools.cli import run

sys.exit(run())
