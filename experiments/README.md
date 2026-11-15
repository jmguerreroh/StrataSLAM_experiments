# StrataSLAM experiments

This repository is [StrataSLAM](https://github.com/EasyNavigation/StrataSLAM) plus what only the evaluation needs:
debug controls a user never sets, the scripts that run the experiments, and the data they produced. Everything
outside `experiments/` is StrataSLAM, with these additions:

| Addition | Where | Notes |
| --- | --- | --- |
| A single map guarded by a metric height gate | `BackendConfig::debug_height_gate_m`; an `accept` filter of `BowDatabase::query` and `ScanContextDatabase::query`; runner `--no-partition --height-gate m` | [E1](NOTES.md#e1--a-single-map-with-a-height-gate-as-a-control-for-the-partition) |
| Missing and wrong heights | runner `--no-height-sensors`, `--accel-bias sigma` | E1 |
| Two fixes of the single-map control (a keyframe inserted twice, an unlinked keyframe left as an island) | `backend.cpp` | E1 |
| A vertical drift of the odometry | `SystemTuning::debug_vertical_drift`; runner `--vertical-drift fraction` | [E2](NOTES.md#e2--a-vertical-drift-of-the-odometry) |

Keeping up with StrataSLAM:

```bash
git remote add upstream https://github.com/EasyNavigation/StrataSLAM.git   # once
git fetch upstream && git merge upstream/main
```

StrataSLAM later removed two pieces of evaluation code that this fork keeps: the fusion ablation (`se3soft` and `euler`,
`strataslam fuse --formulation`, `strataslam_fusion_ablation*`, `strataslam_tools/bench/fusion_ablation.py`) and the
negative control S04 with `BackendConfig::debug_disable_floor_gating` (ADR-0079 there). When a merge brings that
removal, resolve it keeping this side: those files and branches stay.
Per-recording numbers removed from StrataSLAM's ADRs are in [ADR_RESULTS.md](ADR_RESULTS.md).

Elevator-VIGS (CC BY-NC 4.0) and KITTI (CC BY-NC-SA 3.0) are not redistributed here: only the tools that download
and convert them, and the numbers obtained on them.

## Contents

| Path | What it is |
| --- | --- |
| `height_gate.py` | Partition against a single map with and without a 1.5 m height gate, over the simulated scenarios (1740 runs). |
| `elevator_vigs_batch.py` | StrataSLAM on every Elevator-VIGS sequence, offline and one thread, scored with the dataset authors' protocol. |
| `export_real_collapse.py` | From two maps of one bag (`multifloor.mode: floors` and `single`): the cloud where identical floors stack, and keyframe heights. |
| `make_figures.py` | The figures, from `data/`, into `figures/` (not versioned). |
| `elevator_vigs/` | `download_elevator_vigs.sh` (resumable download, SHA-256 checked) and `elevator_vigs_to_rosbag.py` (zips to rosbag2 MCAP). |
| `profiles/` | `summit_lidar.yaml` (Summit XL: 3D LiDAR, IMU, wheel odometry) and `elevator_vigs_lidar_imu.yaml` (hand-held, LiDAR + IMU). |
| `data/height_gate.csv` | Output of `height_gate.py`. |
| `data/evigs_results.csv`, `data/evigs_transitions.csv` | Output of `elevator_vigs_batch.py` (per sequence; per floor change). |
| `data/baselines/elevator_vigs_table9_{real,sim}.csv` | The per-sequence values of the other methods, from Table 9 of the Elevator-VIGS paper (arXiv 2609.23491). |
| `data/real_prueba03_cloud.npz`, `data/real_prueba03_keyframes.csv` | Output of `export_real_collapse.py` on the bag `prueba_03`. |
| [NOTES.md](NOTES.md) | Decisions and results of the experiment-only code (E1, E2). |

## Reproducing

Everything runs offline (rosbag or simulator), one thread, with fixed seeds. Build the workspace as StrataSLAM's
[installation guide](../docs/user/install.md) says; Python needs `numpy`, `scipy`, `pyyaml` and `matplotlib`.

| Result | How |
| --- | --- |
| Simulated scenarios S01-S17, 20 seeds; KITTI, TUM, runtimes | `scripts/make_results.sh` (writes `docs/results.md` and `docs/benchmarks.md`) |
| Partition against a height gate | `experiments/height_gate.py <colcon build dir> <out> --jobs 16`; `--summary-only` rebuilds the CSV from the JSONL of a previous run |
| Elevator-VIGS | `experiments/elevator_vigs/download_elevator_vigs.sh <dataset dir>`, then `elevator_vigs_to_rosbag.py <dataset dir> <ros2 dir>` (ROS 2 sourced), then `experiments/elevator_vigs_batch.py <ros2 dir> experiments/profiles/elevator_vigs_lidar_imu.yaml <out> --jobs 8` (about 25 min) |
| Real collapse (bag `prueba_03`) | Map the bag twice with `experiments/profiles/summit_lidar.yaml`, once as it is (`multifloor.mode: floors`) and once with `multifloor.mode: single`, each with its own `output.map_dir`: `ros2 launch strataslam_ros strataslam.launch.py profile:=<profile> bag:=<bag>` (one `ROS_DOMAIN_ID` per run). Then `experiments/export_real_collapse.py <floors map> <single map> <out>` |
| Figures | `experiments/make_figures.py [--evigs <elevator_vigs_batch out>]`. `fig_gate.pdf` (S03 against S04) also needs `strataslam_dump_scenario S03 experiments/data/dump_S03` and the same for S04 |

Notes on the runs:

- The Elevator-VIGS score follows the dataset authors' protocol (arXiv 2609.23491, Appendix D.1): the median of the
  poses inside each control point's still window, the nearest pose within 5 s when the window holds none (a sequence
  with none fails), and the simulated ATE after a Sim(3) alignment of the whole trajectory (SE(3) in `ate_se3_m`).
  The code of this repository at the commit that added `experiments/` gives `data/evigs_results.csv` exactly.
- `height_gate.py` runs each case three ways: the partition, a single map (`--no-partition`), and a single map with
  the gate; heights are made wrong by an accelerometer bias (rides), a vertical drift (stairs, ramps), or no height
  sensor at all. The one-sided Fisher test asks whether the gate collapses in more seeds than the partition. Aborted
  runs are counted apart and left out of the means.
- `prueba_03` (Summit XL, the authors' own bag, not published): from a floor down a ramp to a mezzanine and down a
  second ramp to a floor identical to the first. Mapped as a single map, 2 of its 29 loop closures join the two
  identical floors and pull the lower one 3.4 m up; with the partition, none of 24. `prueba_00` shows the same
  collapse, but its identical floors end 0.9 m apart horizontally (odometry drift over the outdoor mezzanine; the
  structural stacking refuses the repetitive corridors as ambiguous), so it is not used.
