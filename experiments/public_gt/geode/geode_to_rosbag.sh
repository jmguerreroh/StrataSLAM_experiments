#!/bin/bash
# GEODE Stairs sequence (ROS 1 bag from the dataset's Drive) -> a ROS 2 MCAP bag with the LiDAR, the IMU and the rig's
# /tf_static, plus the reference trajectory as TUM (the dataset's groundtruth/traj/stairs/<file>.txt is already
# "t tx ty tz qx qy qz qw"; Gamma has none).
#   geode_to_rosbag.sh <alpha|beta|gamma> <ROS 1 bag> <reference .txt or -> <output dir>
# GEODE states no licence: the bags are used locally and never redistributed; only these tools and the numbers are.
set -euo pipefail
RIG=${1:?alpha|beta|gamma}; SRC=${2:?ROS 1 bag}; GT=${3:?reference txt or -}; OUT=${4:?output dir}
HERE=$(cd "$(dirname "$0")" && pwd)
CONVERT=${ROSBAGS_CONVERT:-rosbags-convert}  # rosbags (pip install rosbags), e.g. from a venv
PY=${ROSBAGS_PYTHON:-python3}                # a python with rosbags, for Gamma's Livox messages
mkdir -p "$OUT"; [ -d "$OUT/bag" ] && { echo "$OUT/bag exists"; exit 1; }
case $RIG in
  alpha) nice -n 19 "$CONVERT" --src "$SRC" --dst "$OUT/raw" --dst-storage mcap --include-topic /imu/data /velodyne_points ;;
  beta) nice -n 19 "$CONVERT" --src "$SRC" --dst "$OUT/raw" --dst-storage mcap --include-topic /imu/data /ouster/points ;;
  gamma) nice -n 19 "$PY" "$HERE/livox_to_ros2.py" "$SRC" "$OUT/raw" ;;  # Livox CustomMsg -> PointCloud2 /livox/points
  *) echo "unknown rig $RIG"; exit 1 ;;
esac
[ "$GT" = - ] || cp "$GT" "$OUT/trajectory.tum"
set +u; source /opt/ros/jazzy/setup.bash; set -u
nice -n 19 python3 "$HERE/geode_tf_bag.py" "$RIG" "$OUT/raw" "$OUT/bag"
rm -r "$OUT/raw"
echo CONVERTED
