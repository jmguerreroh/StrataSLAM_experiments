#!/bin/bash
# worker.sh <cores> <domain> <queue file> <out root>: runs each line "<name> <bag> <frame>" of the queue file with
# run_one.sh into <out root>/<name>, on the cores given (taskset). WAIT_LOG: a log to wait for until it says
# "finished" (2026-12-04: the Summit RTAB-Map worker 170's, whose cores 2-4 this worker took). The campaign's queue:
# ParkingGarage1, ParkingGarage2, ParkingGarage3, UndergroundCarPark1 (Odyssey, frame base_link) and diag_train0
# (VBR, frame os_sensor), each <converted dir>/bag from public_gt/; diag_train0 was run again by hand with deskewing
# false (run_one.sh's fifth argument), see PROVENANCE.md.
Q=$(realpath "${3:?usage: worker.sh <cores> <domain> <queue file> <out root>}")
OUT=$(mkdir -p "${4:?usage: worker.sh <cores> <domain> <queue file> <out root>}" && cd "$4" && pwd)
HERE=$(cd "$(dirname "$0")" && pwd)
[ -n "${WAIT_LOG:-}" ] && until grep -q finished "$WAIT_LOG" 2>/dev/null; do sleep 60; done
while read -r name bag frame; do
  out=$OUT/$name; [ -f $out/DONE ] && continue
  mkdir -p $out
  nice -n 19 taskset -c $1 $HERE/run_one.sh $bag $frame $out $2
  echo "$name done $(date +%T)"
done < $Q
echo "public worker finished $(date +%T)"
