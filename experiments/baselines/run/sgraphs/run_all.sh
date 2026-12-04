#!/bin/bash
# run_all.sh <summit bag dir> <out dir>: S-Graphs 2.0 on prueba_00 and prueba_03 (the S-Graphs rows of
# data/baselines/real_collapse.csv, 2026-11-27), three runs per bag, two containers at a time (6 cores each), out in
# <out dir>/runs/sg_<bag>_r<n>/dump. These bags play in the image as they are.
S=$(cd "${1:?usage: run_all.sh <summit bag dir> <out dir>}" && pwd)
G=$(mkdir -p "${2:?usage: run_all.sh <summit bag dir> <out dir>}" && cd "$2" && pwd)
HERE=$(cd "$(dirname "$0")" && pwd)
IMAGE=${IMAGE:-sntarg/s_graphs@sha256:b024cdcaa5f0e99ce3d4556a40a048204bcae9883e8534803e525038e901ffca}
one() {  # bag rep cpus
  local b=$1 r=$2 c=$3 n=sg_${1}_r$2
  mkdir -p $G/runs/$n
  docker run --rm --name $n --network none --cpuset-cpus $c -e HOST_UID=$(id -u) \
    -v $S/$b:/bag:ro -v $G/runs/$n:/out -v $HERE/inner.sh:/inner.sh:ro \
    -v $HERE/s_graphs.yaml:/workspace/install/lidar_situational_graphs/share/lidar_situational_graphs/config/s_graphs.yaml:ro \
    $IMAGE nice -n 19 bash /inner.sh 0 > $G/runs/$n.docker.log 2>&1
}
for r in 1 2 3; do
  one prueba_00 $r 8-13 & one prueba_03 $r 14-19 & wait
done
touch $G/runs/ALL_DONE
