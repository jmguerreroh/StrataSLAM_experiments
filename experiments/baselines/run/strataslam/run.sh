#!/bin/bash
# run.sh <dir> <name> <bag> <domain>: StrataSLAM (the build the top setup.sh prepares, its workspace sourced, or WS: the
# workspace whose install/setup.bash to source) on a Summit bag with the profile <dir>/<name>.yaml (run_all.sh writes
# it, with its map_dir); log in <dir>/<name>.log.
T=$(cd "${1:?usage: run.sh <dir> <name> <bag> <domain>}" && pwd)
[ -n "${WS:-}" ] && source "$WS/install/setup.bash"
export ROS_DOMAIN_ID=$4
/usr/bin/time -f "%e s" nice -n 19 ros2 launch strataslam_ros strataslam.launch.py profile:=$T/$2.yaml bag:=$3 > $T/$2.log 2>&1
echo "EXIT=$?" >> $T/$2.log; echo RUNDONE >> $T/$2.log
