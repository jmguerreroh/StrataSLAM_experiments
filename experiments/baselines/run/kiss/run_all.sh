#!/bin/bash
# run_all.sh <bag list> <out dir>: KISS-SLAM 0.0.2, default configuration, offline, one bag after another on cores 0-1.
# Each line of the list is "<name> <bag>" (2026-12-04: E1, E2, E3, E4, RR, the Summit bags of build_runs.py's BAGS);
# out: <out dir>/<name>/{run.log,DONE,slam_output/}. KISS_BIN: the directory of the venv's python (default: the python3
# on PATH, with kiss-slam==0.0.2 installed). The Summit bags store no message definitions: kiss_slam_old_bag.py.
L=$(realpath "${1:?usage: run_all.sh <bag list> <out dir>}")
T=$(mkdir -p "${2:?usage: run_all.sh <bag list> <out dir>}" && cd "$2" && pwd)
PY=${KISS_BIN:+$KISS_BIN/}python3
W=$(cd "$(dirname "$0")" && pwd)/kiss_slam_old_bag.py
while read -r name bag; do
  out=$T/$name; [ -f $out/DONE ] && continue
  mkdir -p $out; cd $out || exit 1
  nice -n 19 taskset -c 0-1 $PY $W $bag --topic /front_laser/points > run.log 2>&1
  echo "exit $?" > DONE; echo "$name $(cat DONE) $(date +%T)"
done < $L
echo KISS_ALL_DONE
