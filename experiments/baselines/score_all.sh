#!/bin/bash
# score_all.sh <campaign dir> [<out dir>]: scores every finished run (DONE) of RTAB-Map and S-Graphs under the campaign
# dir (rtabmap/runs/, sgraphs/runs/, labels/: see build_runs.py) into <out dir> (default <campaign dir>/scores), with
# each map's time coverage. Map paths in the CSVs are relative to the campaign dir.
HERE=$(cd "$(dirname "$0")" && pwd)
T=$(cd "${1:?usage: score_all.sh <campaign dir> [<out dir>]}" && pwd)
OUT=$(mkdir -p "${2:-$T/scores}" && cd "${2:-$T/scores}" && pwd)
cd "$T" || exit 1
"$HERE/rtab_fill_poses.sh" rtabmap/runs/*/rtabmap.db > /dev/null
for s in E1 E2 E3 E4; do
  m=$(ls -d rtabmap/runs/${s}_*/ sgraphs/runs/sg_${s}_*/ 2>/dev/null | while read d; do [ -f $d/DONE ] && { [ -f $d/rtabmap.db ] && echo $d/rtabmap.db || echo $d/dump; }; done)
  [ -n "$m" ] && python3 "$HERE/elevator_loops_snap.py" labels/$s.npz $m > "$OUT/$s.csv" 2>/dev/null
done
m=$(ls -d rtabmap/runs/RR_*/ sgraphs/runs/sg_RR_*/ 2>/dev/null | while read d; do [ -f $d/DONE ] && { [ -f $d/rtabmap.db ] && echo $d/rtabmap.db || echo $d/dump; }; done)
[ -n "$m" ] && python3 "$HERE/count_loops_rt.py" labels/RR_labels.csv $m > "$OUT/RR.csv"
OUT="$OUT" python3 - <<'PY'
import glob, os, sqlite3, numpy as np
from pathlib import Path
rows = ["map,coverage"]
for d in sorted(glob.glob("rtabmap/runs/*/DONE") + glob.glob("sgraphs/runs/*/DONE")):
    d = Path(d).parent
    bag = d.name.replace("sg_", "")[:2]
    o = np.load(f"labels/{bag}.npz")["odom"]
    if (d / "rtabmap.db").exists():
        s = [x for (x,) in sqlite3.connect(d / "rtabmap.db").execute("select stamp from Node")]
    else:
        s = [int(open(k / "kf_data.txt").read().split("\n")[0].split()[2]) * 1e-9 for k in (d / "dump" / "keyframes").iterdir()]
    rows.append(f"{d.name},{(max(s) - min(s)) / (o[-1, 0] - o[0, 0]):.2f}")
open(os.path.join(os.environ["OUT"], "coverage.csv"), "w").write("\n".join(rows) + "\n")
PY
