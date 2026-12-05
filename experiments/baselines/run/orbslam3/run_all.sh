#!/bin/bash
# ORB-SLAM3 (RGB-D, image orbslam3-summit from this directory's Dockerfile) on Summit bags, three runs each, the
# recording replayed in real time as rgbd_tum does. One bag at a time: its frames (about 6 GB) are extracted, the
# three runs go in parallel (4 CPUs each), and the frames are deleted.
#
#   run_all.sh <list> <out dir> [<frames dir>]
#
# <list>: lines "<bag name> <bag>". Writes <out>/<bag name>_r<n>/{keyframes.txt,run.log} and
# <out>/<bag name>.base_T_camera.txt; each run.log ends with the run's exit status.
set -u
HERE=$(cd "$(dirname "$0")" && pwd)
LIST=$1
OUT=$(realpath -m "$2")
FRAMES=$(realpath -m "${3:-$OUT/frames}")
mkdir -p "$OUT"
while read -r name bag; do
  [ -z "$name" ] && continue
  if [ -f "$OUT/${name}_r1/keyframes.txt" ] && [ -f "$OUT/${name}_r2/keyframes.txt" ] && [ -f "$OUT/${name}_r3/keyframes.txt" ]; then echo "$name: done"; continue; fi
  seq="$FRAMES/$name"
  nice -n 19 python3 "$HERE/extract_tum.py" "$bag" "$seq" || exit 1
  cp "$seq/base_T_camera.txt" "$OUT/$name.base_T_camera.txt"
  pids=()
  for r in 1 2 3; do
    d="$OUT/${name}_r$r"
    mkdir -p "$d"
    (nice -n 19 docker run --rm --cpus 4 --user "$(id -u):$(id -g)" -v "$seq:/seq:ro" -v "$d:/out" -v "$HERE/summit_zed2.yaml:/settings.yaml:ro" \
      orbslam3-summit ./Examples/RGB-D/rgbd_summit Vocabulary/ORBvoc.txt /settings.yaml /seq /seq/associations.txt \
      /out/keyframes.txt > "$d/run.log" 2>&1; echo "exit status $?" >> "$d/run.log") &
    pids+=($!)
  done
  for p in "${pids[@]}"; do wait "$p"; done
  rm -rf "${seq:?}"
done < "$LIST"
