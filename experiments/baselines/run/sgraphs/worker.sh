#!/bin/bash
# worker.sh <cpuset> <dir> <converted bags dir>: S-Graphs 2.0 (Docker image IMAGE, by default the digest used for the
# paper) on the Summit bags converted for Humble (convert_bags.sh: <converted bags dir>/<name>_db3). Takes jobs
# "<name> <rep>" from <dir>/queue.txt until it is empty (several workers share it: flock on <dir>/queue.lock) and writes
# <dir>/runs/sg_<name>_r<rep> (inner.sh: the dump in .../dump). 2026-12-04: E1-E4 and RR x reps 1-3, two workers on
# cpusets 8-13 and 14-19. If the host's Docker config names a missing credential helper, set DOCKER_CONFIG to a
# directory holding a config.json with {}.
CPUS=$1
T=$(cd "${2:?usage: worker.sh <cpuset> <dir> <converted bags dir>}" && pwd)
W=$(cd "${3:?usage: worker.sh <cpuset> <dir> <converted bags dir>}" && pwd)
G=$(cd "$(dirname "$0")" && pwd)
IMAGE=${IMAGE:-sntarg/s_graphs@sha256:b024cdcaa5f0e99ce3d4556a40a048204bcae9883e8534803e525038e901ffca}
while true; do
  job=$(flock $T/queue.lock bash -c "head -1 $T/queue.txt; sed -i 1d $T/queue.txt")
  [ -z "$job" ] && break
  set -- $job; b=$1; r=$2; n=sg_${b}_r$r
  # Humble's reindex writes the bag's metadata.yaml (humble_fix.py set the Jazzy one aside)
  flock $W/reindex.lock bash -c "[ -f $W/${b}_db3/metadata.yaml ] || docker run --rm --network none -v $W/${b}_db3:/bag $IMAGE bash -c 'source /opt/ros/humble/setup.bash; ros2 bag reindex /bag -s sqlite3' > $W/reindex_$b.log 2>&1"
  mkdir -p $T/runs/$n
  docker run --rm --name $n --network none --cpuset-cpus $CPUS -e HOST_UID=$(id -u) \
    -v $W/${b}_db3:/bag:ro -v $T/runs/$n:/out -v $G/inner.sh:/inner.sh:ro \
    -v $G/s_graphs.yaml:/workspace/install/lidar_situational_graphs/share/lidar_situational_graphs/config/s_graphs.yaml:ro \
    $IMAGE nice -n 19 bash /inner.sh 0 > $T/runs/$n.docker.log 2>&1
  echo "$n done $(date +%T)"
done
echo "sg worker $CPUS finished $(date +%T)"
