#!/bin/bash
# rtab_fill_poses.sh <rtabmap.db> ...: for a database whose rtabmap died on SIGINT before saving its optimized graph
# (Admin.opt_ids NULL), re-optimizes the stored graph with rtabmap-export --poses into <run dir>/rtabmap_poses.txt.
# Needs RTAB-Map's rtabmap-export (ROS 2 Jazzy, ros-jazzy-rtabmap-ros; ROS_SETUP: the setup file to source).
source "${ROS_SETUP:-/opt/ros/jazzy/setup.bash}"
for db in "$@"; do
  d=$(dirname "$db")
  [ -f "$d/DONE" ] || continue
  [ -f "$d/rtabmap_poses.txt" ] && continue
  n=$(python3 -c "import sqlite3,sys; print(sqlite3.connect(sys.argv[1]).execute('select opt_ids is null from Admin').fetchone()[0])" "$db")
  [ "$n" = 1 ] || continue
  nice -n 19 rtabmap-export --poses --poses_format 11 --output_dir "$d" "$db" > "$d/export_poses.log" 2>&1
  echo "$db: $(tail -n 1 $d/export_poses.log)"
done
