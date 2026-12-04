#!/bin/bash
# more_workers.sh <rtabmap dir> <sgraphs dir>: when both S-Graphs workers are done with their cores (their logs
# <sgraphs dir>/worker_a.log and worker_b.log say "finished"), two more RTAB-Map workers join the queue of
# <rtabmap dir> (worker.sh), on cores 8-10 and 11-13.
R=$(cd "${1:?usage: more_workers.sh <rtabmap dir> <sgraphs dir>}" && pwd)
G=$(cd "${2:?usage: more_workers.sh <rtabmap dir> <sgraphs dir>}" && pwd)
HERE=$(cd "$(dirname "$0")" && pwd)
until grep -q finished $G/worker_a.log 2>/dev/null && grep -q finished $G/worker_b.log 2>/dev/null; do sleep 60; done
$HERE/worker.sh 8-10 172 $R > $R/worker172.log 2>&1 &
sleep 20
$HERE/worker.sh 11-13 173 $R > $R/worker173.log 2>&1 &
wait
