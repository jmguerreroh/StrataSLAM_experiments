#!/bin/bash
# run_isec.sh <vn100|zed|ouster_imu> <ros_domain_id> <isec_bag> <out>: StrataSLAM (the evaluation's build, no
# experiment option set) on the whole ISEC sequence, offline, one thread, with profiles/nufr_isec_<name>.yaml
# -> <out>/map_isec_<name>, log <out>/isec_<name>.log (ends with the wall time, the peak memory and EXIT=<code>).
# ROS 2 and the build sourced. One domain per run.
set -uo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
name=${1:?vn100, zed or ouster_imu}; domain=${2:?ROS_DOMAIN_ID}; bag=${3:?isec_bag}; out=${4:?output dir}
unset STRATASLAM_EXP_NO_PARTITION STRATASLAM_EXP_HEIGHT_GATE_M
export ROS_DOMAIN_ID=$domain RCUTILS_COLORIZED_OUTPUT=0
mkdir -p "$out"
sed "s#^  map_dir: .*#  map_dir: $out/map_isec_$name#" "$HERE/../profiles/nufr_isec_$name.yaml" \
  > "$out/nufr_isec_$name.yaml"
/usr/bin/time -f "WALL %e s, RSS %M kB" nice -n 19 ros2 launch strataslam_ros strataslam.launch.py \
  profile:="$out/nufr_isec_$name.yaml" bag:="$bag" > "$out/isec_$name.log" 2>&1
echo "EXIT=$?" >> "$out/isec_$name.log"
