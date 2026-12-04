#!/bin/bash
# dump_labels.sh <summit bag dir> <out dir>: the wheel odometry and IMU of the five Summit bags of the 2026-12-04
# campaign (E1-E4, RR) dumped to <out dir>/<name>.npz (../dump_bag.py, the input of the elevator scorers), and RR's
# floor labels <out dir>/RR_labels.csv (../floor_labels_roundtrip.py).
S=$(cd "${1:?usage: dump_labels.sh <summit bag dir> <out dir>}" && pwd)
L=$(mkdir -p "${2:?usage: dump_labels.sh <summit bag dir> <out dir>}" && cd "$2" && pwd)
B=$(cd "$(dirname "$0")/.." && pwd)
source "${ROS_SETUP:-/opt/ros/jazzy/setup.bash}"
for p in E1:summit_20261130_101934_E1 E2:summit_20261201_114831_E2 E3:summit_20261203_120119_E3 E4:summit_20261203_113920_E4 RR:summit_20261202_161738; do
  nice -n 19 python3 $B/dump_bag.py $S/${p#*:} $L/${p%%:*}.npz > $L/${p%%:*}.dump.log 2>&1; echo "${p%%:*} $?"
done
nice -n 19 python3 $B/floor_labels_roundtrip.py $L/RR.npz $L/RR_labels.csv
echo DUMPS_DONE
