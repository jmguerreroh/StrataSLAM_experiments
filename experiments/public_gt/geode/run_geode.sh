#!/bin/bash
# GEODE Stairs, the three guards (the paper's GEODE paragraph): each sequence mapped with the per-floor partition
# (profiles/geode_stairs_<rig>.yaml as is) and, for Alpha and Beta, with the partition disabled
# (STRATASLAM_EXP_NO_PARTITION=1, an experiment option of the node) without a guard (_single) and with the 1.5 m height
# gate (STRATASLAM_EXP_HEIGHT_GATE_M=1.5, _gate). Each map fused, then scored against the reference
# (../score_public_gt.py) and its loop closures between heights counted (cross_height_loops.py). One run at a time.
#   run_geode.sh <converted root: <root>/stairs_<rig>/{bag,trajectory.tum}> <out dir>
set -euo pipefail
R=$(cd "${1:?converted root}" && pwd); T=$(mkdir -p "${2:?out dir}" && cd "$2" && pwd)
HERE=$(cd "$(dirname "$0")" && pwd); P=$HERE/../../profiles
export OMP_NUM_THREADS=1 RCUTILS_COLORIZED_OUTPUT=0
one() {  # rig variant partition_off gate_m
  local n=stairs_$1_$2
  python3 - "$P/geode_stairs_$1.yaml" "$T/$n.yaml" "$T/map_$n" <<'PY'
import sys, yaml
p = yaml.safe_load(open(sys.argv[1])); p["output"]["map_dir"] = sys.argv[3]
open(sys.argv[2], "w").write(yaml.safe_dump(p, sort_keys=False))
PY
  STRATASLAM_EXP_NO_PARTITION=$3 STRATASLAM_EXP_HEIGHT_GATE_M=$4 nice -n 19 ros2 launch strataslam_ros strataslam.launch.py \
    profile:="$T/$n.yaml" bag:="$R/stairs_$1/bag" > "$T/$n.log" 2>&1
  nice -n 19 strataslam fuse "$T/map_$n" > "$T/$n.fuse.log" 2>&1
}
for s in alpha beta; do one $s floors 0 0; one $s single 1 0; one $s gate 1 1.5; done
one gamma floors 0 0
args=()
for s in alpha beta; do for v in floors single gate; do args+=("${s}_$v:$T/map_stairs_${s}_$v:$R/stairs_$s"); done; done
python3 "$HERE/../score_public_gt.py" "$T/geode.csv" "${args[@]}"
for s in alpha beta; do
  python3 "$HERE/cross_height_loops.py" "$R/stairs_$s/trajectory.tum" "$T"/map_stairs_${s}_{floors,single,gate}
done > "$T/geode_loops.txt"
for n in alpha beta gamma; do  # the partition's floor changes (Gamma has no reference: only these)
  grep -h "floor transition ended" "$T/stairs_${n}_floors.log" | sed "s/.*\]: /$n: /"
done > "$T/geode_transitions.txt"
