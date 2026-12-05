#!/bin/bash
# Sensitivity of the Elevator-VIGS results to five thresholds of the floor manager: the base (every scale 1) and each
# threshold scaled by 0.5, 0.75, 1.25 and 1.5, with a build of StrataSLAM patched by threshold_scales.patch (the
# experiments' StrataSLAM with the patch on top), sourced before running this. Two variants at a time, two sequences
# each, each run in a ROS domain of its own.
#
#   run_all.sh <Elevator-VIGS-ros2 dir> <out dir>      then  sensitivity_table.py <out dir> > ../data/sensitivity.csv
set -u
HERE=$(cd "$(dirname "$0")" && pwd)
EVIGS=$1
OUT=$(realpath -m "$2")
mkdir -p "$OUT"
declare -A VAR=([brake]=BRAKE_SHARE [cabin]=CABIN_SPREAD [confined]=CONFINED [depart]=DEPART_ACCEL [lift]=MIN_LIFT)
jobs_=("base 1 none")
for v in brake cabin confined depart lift; do
  for s in 0.5 0.75 1.25 1.5; do jobs_+=("${v}_$s $s ${VAR[$v]}"); done
done
run() {  # run <variant> <scale> <variable> <domain base>
  [ -f "$OUT/$1/results.csv" ] && return
  local env=()
  [ "$3" != none ] && env=("STRATA_SENS_$3=$2")
  env "${env[@]}" nice -n 19 python3 "$HERE/../elevator_vigs_batch.py" "$EVIGS" "$HERE/../profiles/elevator_vigs_lidar_imu.yaml" \
    "$OUT/$1" --jobs 2 --domain-base "$4" > "$OUT/$1.log" 2>&1
}
i=0
for j in "${jobs_[@]}"; do
  read -r name scale var <<< "$j"
  run "$name" "$scale" "$var" $((160 + 10 * (i % 2))) &
  i=$((i + 1))
  (( i % 2 == 0 )) && wait
done
wait
echo ALLDONE
