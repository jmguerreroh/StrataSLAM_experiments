#!/bin/bash
# run_public.sh <bag list> <out dir>: KISS-SLAM 0.0.2, default configuration, on the public sequences (/ouster/points),
# one after another on cores 0-1 (2026-12-04: after run_all.sh). Each line of the list is "<name> <bag>"
# (ParkingGarage1-3, UndergroundCarPark1, diag_train0: <converted dir>/bag from public_gt/); out:
# <out dir>/<name>/{run.log,DONE,slam_output/}, scored with ../../score_traj_gt.py. KISS_BIN: as run_all.sh.
L=$(realpath "${1:?usage: run_public.sh <bag list> <out dir>}")
T=$(mkdir -p "${2:?usage: run_public.sh <bag list> <out dir>}" && cd "$2" && pwd)
while read -r name bag; do
  out=$T/$name; [ -f $out/DONE ] && continue
  mkdir -p $out; cd $out || exit 1
  nice -n 19 taskset -c 0-1 ${KISS_BIN:+$KISS_BIN/}kiss_slam_pipeline $bag --topic /ouster/points > run.log 2>&1
  echo "exit $?" > DONE; echo "$name $(cat DONE) $(date +%T)"
done < $L
echo KISS_PUBLIC_DONE
