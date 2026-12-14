#!/bin/bash
# run_all.sh <summit bag dir> <out dir>: StrataSLAM on E1-E4 and RR, each mapped twice with
# experiments/profiles/summit_lidar.yaml, multifloor.mode floors and single (<out dir>/<bag>_<mode>), five runs at a
# time, one ROS_DOMAIN_ID each; then `strataslam fuse` on the E1-E4 floors maps (the fused heights, for comparison;
# Table II takes the online placement). E4_LWIBC_single: E4 mapped as a single map with all the sensors
# (experiments/profiles/summit_lidar_camera_baro.yaml, multifloor.mode single, output.fuse_on_save false), the right
# panel of the real-data figure; its left panel is the sensor ablation's E4b LWIBC map (sensor_ablation.py).
S=$(cd "${1:?usage: run_all.sh <summit bag dir> <out dir>}" && pwd)
T=$(mkdir -p "${2:?usage: run_all.sh <summit bag dir> <out dir>}" && cd "$2" && pwd)
HERE=$(cd "$(dirname "$0")" && pwd)
P=$HERE/../../../profiles
declare -A BAG=([E1]=summit_20261130_101934_E1 [E2]=summit_20261201_114831_E2 [E3]=summit_20261203_120119_E3 [E4]=summit_20261203_113920_E4 [RR]=summit_20261202_161738)
profile() {  # base profile, name, mode, extra output key=value
  python3 - "$1" "$T/$2.yaml" "$3" "$T/$2" "${4:-}" <<'PY'
import sys, yaml
base, out, mode, map_dir, extra = sys.argv[1:6]
p = yaml.safe_load(open(base))
p["multifloor"]["mode"] = mode
p["output"]["map_dir"] = map_dir
if extra:
    k, v = extra.split("=")
    p["output"][k] = yaml.safe_load(v)
open(out, "w").write(yaml.safe_dump(p, sort_keys=False))
PY
}
J=(); for s in E1 E2 E3 E4 RR; do for m in floors single; do
  profile $P/summit_lidar.yaml ${s}_$m $m; J+=("${s}_$m:$S/${BAG[$s]}")
done; done
profile $P/summit_lidar_camera_baro.yaml E4_LWIBC_single single fuse_on_save=false; J+=("E4_LWIBC_single:$S/${BAG[E4]}")
d=50; running=0  # domains 50-60: from 102 the DDS ports fall in the ephemeral range
for j in "${J[@]}"; do
  $HERE/run.sh $T ${j%%:*} ${j#*:} $d & d=$((d+1)); running=$((running+1))
  if [ $running -ge 5 ]; then wait -n; running=$((running-1)); fi
done
wait
for s in E1 E2 E3 E4; do strataslam fuse $T/${s}_floors > $T/${s}_floors.fuse.log 2>&1; done
echo ALL_DONE > $T/ALL_DONE
