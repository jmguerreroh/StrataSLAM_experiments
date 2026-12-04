#!/bin/bash
# run_all.sh <summit bag dir> <out root>: prueba_00 and prueba_03, ICP odometry alone and with the wheel odometry
# guess, 3 repetitions, 4 runs at a time, each on its own 3 cores and ROS_DOMAIN_ID (real-time playback: no contention
# between runs). The RTAB-Map rows of data/baselines/real_collapse.csv (2026-11-27).
BAGS=$1; ROOT=$2; HERE=$(cd "$(dirname "$0")" && pwd)
jobs=()
for rep in 1 2 3; do for b in prueba_00 prueba_03; do for g in none odom; do jobs+=("$b $g $rep"); done; done; done
cores=("2-4" "5-7" "8-10" "11-13")
i=0
while [ $i -lt ${#jobs[@]} ]; do
  pids=()
  for slot in 0 1 2 3; do
    [ $i -ge ${#jobs[@]} ] && break
    set -- ${jobs[$i]}
    name="${1}_${2}_r${3}"
    nice -n 19 taskset -c ${cores[$slot]} "$HERE/run_one.sh" "$BAGS/$1" "$2" "$ROOT/$name" $((140 + slot)) &
    pids+=($!); i=$((i + 1))
  done
  wait "${pids[@]}"
  echo "wave done $(date +%T)"
done
echo ALL_DONE
