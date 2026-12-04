#!/bin/bash
# VBR sequence (ROS 1 bags from vbr-devkit) -> one ROS 2 MCAP bag with the LiDAR and its IMU, zstd-compressed,
# with the rig's /tf_static, plus the ground truth as TUM (vbr *_gt.txt is already "t tx ty tz qx qy qz qw", body = LiDAR frame).
#   vbr_to_rosbag.sh <vbr sequence dir> <output dir>
set -euo pipefail
SRC=${1:?vbr sequence dir}; OUT=${2:?output dir}
CONVERT=${ROSBAGS_CONVERT:-rosbags-convert}  # rosbags (pip install rosbags), e.g. from a venv
mkdir -p "$OUT"
[ -d "$OUT/bag" ] && { echo "$OUT/bag exists"; exit 1; }
nice -n 19 "$CONVERT" --src $(ls "$SRC"/*.bag | sort) --dst "$OUT/bag" --dst-storage mcap \
  --include-topic /ouster/points /ouster/imu
cp "$SRC"/*_gt.txt "$OUT/trajectory.tum"
cp "$SRC"/vbr_calib.yaml "$OUT/"
set +u; source /opt/ros/jazzy/setup.bash; set -u
# The bags carry no TF: the rig's os_sensor -> os_imu, stamped at the bag's start, merged in (and compressed).
START=$(python3 -c "import yaml,sys; print(yaml.safe_load(open(sys.argv[1]))['rosbag2_bagfile_information']['starting_time']['nanoseconds_since_epoch'])" "$OUT/bag/metadata.yaml")
python3 "$(dirname "$0")/vbr_tf_bag.py" "$SRC/vbr_calib.yaml" "$START" "$OUT/tf_static"
printf 'output_bags:\n- uri: %s\n  storage_id: mcap\n  storage_config_uri: %s\n  all_topics: true\n' \
  "$OUT/bag_tf" "$(dirname "$0")/mcap_zstd.yaml" > "$OUT/merge.yaml"
nice -n 19 ros2 bag convert -i "$OUT/bag" -i "$OUT/tf_static" -o "$OUT/merge.yaml"
rm -r "$OUT/bag" "$OUT/tf_static" "$OUT/merge.yaml"
mv "$OUT/bag_tf" "$OUT/bag"
echo CONVERTED
