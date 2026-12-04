#!/bin/bash
# run_imu.sh <summit bag dir> <out root>: the example with the IMU on prueba_00 and prueba_03, 3 repetitions, 3 runs
# at a time.
BAGS=$1; ROOT=$2; HERE=$(cd "$(dirname "$0")" && pwd)
cores=("8-10" "11-13" "14-16")
for wave in "prueba_00 1|prueba_03 1|prueba_00 2" "prueba_03 2|prueba_00 3|prueba_03 3"; do
  IFS='|' read -ra jobs <<< "$wave"; pids=()
  for slot in 0 1 2; do
    set -- ${jobs[$slot]}
    nice -n 19 taskset -c ${cores[$slot]} "$HERE/run_one.sh" "$BAGS/$1" imu "$ROOT/${1}_imu_r$2" $((146 + slot)) &
    pids+=($!)
  done
  wait "${pids[@]}"; echo "wave done $(date +%T)"
done
echo ALL_DONE
