#!/bin/bash
# run_one.sh <bag> <frame_id> <out dir> <ROS_DOMAIN_ID> [deskewing true|false]: RTAB-Map ICP alone on a public sequence,
# bag played with /clock at RATE (default 0.3, to give its ICP odometry, ~0.25 s per 128-beam scan, more time per
# scan). Even so it does not keep up: on the 2026-12-04 runs the odometry processed 51-68 % of the scans (Odyssey
# 51-55 %, VBR diag_train0 68 %) and dropped the rest. Otherwise as ../rtabmap/run_one.sh.
set -u
set -m
BAG=$1; FRAME=$2; OUT=$3; export ROS_DOMAIN_ID=$4; DESKEW=${5:-true}
mkdir -p "$OUT"
set +u; source /opt/ros/jazzy/setup.bash; set -u
HERE=$(cd "$(dirname "$0")" && pwd)
ros2 launch "$HERE/rtabmap_lidar_public.launch.py" guess_frame_id:=none frame_id:="$FRAME" deskewing:="$DESKEW" \
  database_path:="$OUT/rtabmap.db" > "$OUT/rtabmap.log" 2>&1 &
LPID=$!
sleep 8
ros2 bag play "$BAG" --rate "${RATE:-0.3}" --clock 100 --read-ahead-queue-size 2000 --topics /ouster/points /tf_static > "$OUT/play.log" 2>&1
sleep 10
kill -INT -- -$LPID
wait $LPID
echo "exit $?" > "$OUT/DONE"
