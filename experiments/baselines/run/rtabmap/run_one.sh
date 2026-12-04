#!/bin/bash
# run_one.sh <bag> <guess_frame_id: none | odom | imu> <out dir> <ROS_DOMAIN_ID>  (imu: the example with the IMU)
# Plays the bag at real time (RTAB-Map has no offline bag reader) with /clock and stops RTAB-Map with SIGINT so that
# it writes its database.
set -u
set -m  # job control: the launch keeps SIGINT and gets its own process group (a Ctrl-C, as in a terminal)
BAG=$1; GUESS=$2; OUT=$3; export ROS_DOMAIN_ID=$4
mkdir -p "$OUT"
set +u; source /opt/ros/jazzy/setup.bash; set -u
HERE=$(cd "$(dirname "$0")" && pwd)
ros2 launch "$HERE/rtabmap_lidar.launch.py" $([ "$GUESS" = imu ] && echo use_imu:=true || echo guess_frame_id:="$GUESS") database_path:="$OUT/rtabmap.db" \
  > "$OUT/rtabmap.log" 2>&1 &
LPID=$!
TPID=""
if [ "$GUESS" = odom ] && ! python3 "$HERE/bag_has_odom_tf.py" "$BAG" 2> /dev/null; then
  python3 "$HERE/odom_tf.py" > "$OUT/odom_tf.log" 2>&1 &  # the bag has the wheel odometry but not its TF
  TPID=$!
fi
sleep 8
ros2 bag play "$BAG" ${PLAY_EXTRA:-} --clock 100 --read-ahead-queue-size 2000 \
  --topics /front_laser/points /tf /tf_static /robotnik_base_control/odom /imu/data > "$OUT/play.log" 2>&1
sleep 10
kill -INT -- -$LPID
wait $LPID
[ -n "$TPID" ] && kill -INT $TPID
echo "exit $?" > "$OUT/DONE"
