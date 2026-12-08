#!/bin/bash
# assemble_isec.sh <dir>: one rosbag2 of several files (<dir>/isec_bag) from the pieces of fetch_isec.sh, in time
# order, with the rig's /tf_static first: os_sensor -> os_imu from Ouster's factory values, -> imu (VN-100) and
# -> zed2i_imu_link from nufr_extrinsic.py (rotation only), all three in tf/. The pieces are hard-linked, not
# copied. ROS 2 sourced.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
N=${1:?dir of fetch_isec.sh}
B=$N/isec_bag
[ -e "$B" ] && { echo "$B exists"; exit 1; }
mkdir -p "$B"
first=$(ls "$N"/isec_pieces/*.mcap | sort | head -1)
START=$(ros2 bag info "$first" | sed -n 's/.*Start:.*(\([0-9]*\)\.\([0-9]*\)).*/\1\2/p')
python3 "$HERE/nufr_tf_bag.py" "$START" "$B/tf" os_imu="$HERE/tf/T_os_sensor__os_imu.txt" \
  imu="$HERE/tf/R_os_imu__imu.txt" zed2i_imu_link="$HERE/tf/R_os_imu__zed2i_imu_link.txt"
mv "$B"/tf/*.mcap "$B/isec_000.mcap"; rm -r "${B:?}/tf"
i=1
for p in $(ls "$N"/isec_pieces/*.mcap | sort); do ln "$p" "$B/isec_$(printf %03d $i).mcap"; i=$((i + 1)); done
ros2 bag reindex "$B" -s mcap
ros2 bag info "$B"
