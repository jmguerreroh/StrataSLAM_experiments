#!/bin/bash
# run_gate.sh <summit bag dir> <out dir>: the simulated guard comparison (height_gate.py) on the eight Summit
# recordings. Every floor in one graph and one place-recognition database, the floor manager still measuring the
# changes (STRATASLAM_EXP_NO_PARTITION=1, an experiment option of the node), without a guard (<out dir>/<rec>_nogate)
# and with the 1.5 m height gate (STRATASLAM_EXP_HEIGHT_GATE_M=1.5, <out dir>/<rec>_gate); profile
# experiments/profiles/summit_lidar.yaml (LiDAR, wheels, IMU), four runs at a time, one ROS_DOMAIN_ID each. Before,
# the independent labels: <out dir>/labels (dump_labels.sh for E1-E4 and RR; here the two one-way ramps and the first
# elevator bag). Then ../../height_gate_real.py <out dir> writes the table.
S=$(cd "${1:?usage: run_gate.sh <summit bag dir> <out dir>}" && pwd)
T=$(mkdir -p "${2:?usage: run_gate.sh <summit bag dir> <out dir>}" && cd "$2" && pwd)
HERE=$(cd "$(dirname "$0")" && pwd)
B=$HERE/../..
P=$B/../profiles/summit_lidar.yaml
declare -A BAG=([E1]=summit_20261130_101934_E1 [E2]=summit_20261201_114831_E2 [E3]=summit_20261203_120119_E3 [E4]=summit_20261203_113920_E4 [RR]=summit_20261202_161738 [EA]=summit_20261110_150200_ascensor [P00]=prueba_00 [P03]=prueba_03)
"$HERE/../dump_labels.sh" "$S" "$T/labels"
for s in P00 P03 EA; do nice -n 19 python3 "$B/dump_bag.py" "$S/${BAG[$s]}" "$T/labels/$s.npz" > "$T/labels/$s.dump.log" 2>&1; done
for s in P00 P03; do python3 "$B/floor_labels.py" "$T/labels/$s.npz" "$T/labels/${s}_labels.csv"; done
one() {  # name bag domain gate
  python3 - "$P" "$T/$1.yaml" "$T/$1" <<'PY'
import sys, yaml
base, out, map_dir = sys.argv[1:4]
p = yaml.safe_load(open(base))
p["output"]["map_dir"] = map_dir
open(out, "w").write(yaml.safe_dump(p, sort_keys=False))
PY
  STRATASLAM_EXP_NO_PARTITION=1 STRATASLAM_EXP_HEIGHT_GATE_M=$4 ROS_DOMAIN_ID=$3 RCUTILS_COLORIZED_OUTPUT=0 \
    nice -n 19 ros2 launch strataslam_ros strataslam.launch.py profile:="$T/$1.yaml" bag:="$S/$2" > "$T/$1.log" 2>&1
  echo "EXIT=$?" >> "$T/$1.log"
}
d=70; running=0  # domains 70-85: from 102 the DDS ports fall in the ephemeral range
for s in P00 P03 E3 EA RR E4 E1 E2; do for g in gate nogate; do
  [ $g = gate ] && G=1.5 || G=0
  one ${s}_$g "${BAG[$s]}" $d $G & d=$((d+1)); running=$((running+1))
  if [ $running -ge 4 ]; then wait -n; running=$((running-1)); fi
done; done
wait
python3 "$B/height_gate_real.py" "$T" > "$T/height_gate_real.csv"
echo ALL_DONE > "$T/ALL_DONE"
