#!/bin/bash
# convert_bags.sh <summit bag dir> <out dir>: the topics S-Graphs needs (/front_laser/points, /tf_static, /imu/data) of
# each Summit bag copied to a sqlite3 bag <out dir>/<name>_db3 (ros2 bag convert, ROS 2 Jazzy), then made readable by
# Humble (humble_fix.py); worker.sh reindexes it with Humble inside the image before the first run.
S=$(cd "${1:?usage: convert_bags.sh <summit bag dir> <out dir>}" && pwd)
W=$(mkdir -p "${2:?usage: convert_bags.sh <summit bag dir> <out dir>}" && cd "$2" && pwd)
HERE=$(cd "$(dirname "$0")" && pwd)
source "${ROS_SETUP:-/opt/ros/jazzy/setup.bash}"
conv() {  # name bag
  [ -d $W/$1_db3 ] && { echo "$1 exists"; return; }
  printf 'output_bags:\n- uri: %s\n  storage_id: sqlite3\n  topics: [/front_laser/points, /tf_static, /imu/data]\n' "$W/$1_db3" > $W/$1.yaml
  nice -n 19 ros2 bag convert -i $S/$2 -o $W/$1.yaml > $W/convert_$1.log 2>&1 && python3 $HERE/humble_fix.py $W/$1_db3 >> $W/convert_$1.log 2>&1
  echo "$1 $? $(date +%T)"
}
conv E3 summit_20261203_120119_E3
conv E4 summit_20261203_113920_E4 & conv RR summit_20261202_161738 & wait
conv E1 summit_20261130_101934_E1 & conv E2 summit_20261201_114831_E2 & wait
echo CONVERT_DONE
