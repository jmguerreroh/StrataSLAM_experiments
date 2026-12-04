#!/bin/bash
# Inside the container: S-Graphs on one bag, played at real time; dump the graph at the end.
DUR=${1:-0}
source /workspace/install/setup.bash
export RCUTILS_COLORIZED_OUTPUT=0
ros2 launch lidar_situational_graphs s_graphs_launch.py lidar_topic:=/front_laser/points imu_topic:=/imu/data \
  base_frame:=base_footprint compute_odom:=true odom_topic:=/sg/odom > /out/launch.log 2>&1 &
L=$!
sleep 20
ros2 bag record -o /out/rec /s_graphs/odom_path_corrected /floor_plan/floor_data /sg/odom > /out/record.log 2>&1 &
R=$!
sleep 3
T=""; [ "$DUR" != 0 ] && T="timeout -s INT $DUR"
$T ros2 bag play /bag --clock 100 --read-ahead-queue-size 2000 --topics /front_laser/points /tf_static /imu/data > /out/play.log 2>&1
sleep 30
timeout 300 ros2 service call /s_graphs/dump situational_graphs_msgs/srv/DumpGraph "{destination: ''}" > /out/dump.log 2>&1
cp -r /tmp/s_graphs_data_* /out/dump 2>> /out/dump.log
sleep 5
kill -INT $R; sleep 3
kill -INT $L; sleep 10
kill -9 $L 2>/dev/null
chown -R ${HOST_UID:-0}:${HOST_UID:-0} /out
echo DONE > /out/DONE
