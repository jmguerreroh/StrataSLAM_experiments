#!/bin/bash
# worker.sh <cores> <domain> <dir>: takes jobs "<name> <bag> <guess> <rep>" from <dir>/queue.txt (guess: none | odom |
# imu, see run_one.sh) until it is empty, and maps each into <dir>/runs/<name>_<guess>_r<rep> with run_one.sh, on the
# cores given (taskset) and its own ROS_DOMAIN_ID. Several workers share one queue (flock on <dir>/queue.lock).
# The 2026-12-04 campaign: E1-E4 and RR x none, odom, imu x reps 1-3 (45 jobs), workers 170 (cores 2-4) and 171,
# then 172 and 173 (more_workers.sh).
CORES=$1; DOMAIN=$2
T=$(cd "${3:?usage: worker.sh <cores> <domain> <dir>}" && pwd)
RT=$(cd "$(dirname "$0")" && pwd)/run_one.sh
while true; do
  job=$(flock $T/queue.lock bash -c "head -1 $T/queue.txt; sed -i 1d $T/queue.txt")
  [ -z "$job" ] && break
  set -- $job
  out=$T/runs/${1}_${3}_r$4
  [ -f $out/DONE ] && continue
  mkdir -p $out
  nice -n 19 taskset -c $CORES $RT $2 $3 $out $DOMAIN
  echo "$1_$3_r$4 done $(date +%T)"
done
echo "worker $DOMAIN finished $(date +%T)"
