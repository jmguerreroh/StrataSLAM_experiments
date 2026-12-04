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

Elevator-VIGS (CC BY-NC 4.0), KITTI (CC BY-NC-SA 3.0), Odyssey (CC BY 4.0) and VBR (CC BY-SA 4.0) are not
redistributed here: only the tools that download or convert them, and the numbers obtained on them.

## Contents

| Path | What it is |
| --- | --- |
| `height_gate.py` | Partition against a single map with and without a 1.5 m height gate, over the simulated scenarios (1740 runs). |
| `elevator_vigs_batch.py` | StrataSLAM on every Elevator-VIGS sequence, offline and one thread, scored with the dataset authors' protocol. |
| `sensor_ablation.py` | The Summit XL recordings (E1, E2, E3b, E4b, RR) mapped with subsets of their sensors (L, LW, LWI, LWB, LWIB, LWIBC) and scored against the building's marks and levels. |
| `export_real_collapse.py` | From two maps of one bag (`multifloor.mode: floors` and `single`): the cloud where identical floors stack (a box, by default that of `prueba_03`), and keyframe heights. |
| `public_gt/` | `odyssey_to_rosbag.py` and `vbr_to_rosbag.sh` (with `vbr_tf_bag.py`, `mcap_zstd.yaml`) convert Odyssey and VBR sequences to rosbag2 MCAP with the reference as TUM; `score_public_gt.py` scores fused maps against it (4-DoF ATE, height error). |
| `make_figures.py` | The figures, from `data/`, into `figures/` (not versioned). |
| `summit/` | `score_sequence.py` (scores a map of a Summit XL recording against the marks the operator pressed and the levels of the barometer) and `building_summit_l3.yaml` (the building's levels and marks). |
| `elevator_vigs/` | `download_elevator_vigs.sh` (resumable download, SHA-256 checked) and `elevator_vigs_to_rosbag.py` (zips to rosbag2 MCAP). |
| `profiles/` | `summit_lidar.yaml` (Summit XL: 3D LiDAR, IMU, wheel odometry), `summit_lidar_camera_baro.yaml` (the same plus the ZED 2's camera and barometer), `elevator_vigs_lidar_imu.yaml` (hand-held, LiDAR + IMU), `odyssey_car.yaml` (Odyssey's car, LiDAR + IMU) and `vbr_diag.yaml` (VBR's hand-held rig, LiDAR + IMU). |
| `data/height_gate.csv` | Output of `height_gate.py`. |
| `data/public_gt.csv` | Output of `score_public_gt.py` on Odyssey (ParkingGarage1-3, UndergroundCarPark1) and VBR (`diag_train0`). |
| `data/evigs_results.csv`, `data/evigs_transitions.csv` | Output of `elevator_vigs_batch.py` (per sequence; per floor change). |
| `data/baselines/elevator_vigs_table9_{real,sim}.csv` | The per-sequence values of the other methods, from Table 9 of the Elevator-VIGS paper (arXiv 2609.23491). |
| `data/real_prueba03_cloud.npz`, `data/real_prueba03_keyframes.csv` | Output of `export_real_collapse.py` on the bag `prueba_03`. |
| `data/sensor_ablation.csv` | Output of `sensor_ablation.py` (per sequence, configuration and map, unfused and fused). |
| `data/evigs_results_no_accel_bias.csv` | `elevator_vigs_batch.py` on the 16 real sequences with `imu.accel_bias: false`. |
| `data/real_prueba00_*` | Output of `export_real_collapse.py` on the bag `prueba_00`. |
| `data/scenarios/` | Output of `scripts/make_results.sh`: `results.md` and `scenarios.md` (S01-S17 over seeds 1001-1020, camera noise, fusion ablation, real data, runtimes), the per-run JSONL of each part, `kitti.json` and `tum.jsonl` (StrataSLAM's own ATE) and `benchmarks.json`. |
| `data/baselines/real_collapse.csv`, `elevator_collapse.csv`, `single_level.csv` | The Summit XL runs (prueba_00, prueba_03, the elevator) and KITTI/TUM: StrataSLAM's rows from the runs above, and the other systems' (RTAB-Map, KISS-SLAM, KISS-ICP, S-Graphs 2.0; system, version and configuration in each row), run by the authors. The tools that ran those are not in this repository. |
| [PROVENANCE.md](PROVENANCE.md) | The commit, versions, machine and commands that produced `data/`, with the SHA-256 of every file. |
| [NOTES.md](NOTES.md) | Decisions and results of the experiment-only code (E1, E2). |

## Reproducing

Everything runs offline (rosbag or simulator), one thread, with fixed seeds. Build the workspace as StrataSLAM's
[installation guide](../docs/user/install.md) says; Python needs `numpy`, `scipy`, `pyyaml` and `matplotlib`.

| Result | How |
| --- | --- |
| Simulated scenarios S01-S17, 20 seeds; KITTI, TUM, runtimes | `scripts/make_results.sh` (writes `docs/results.md` and `docs/benchmarks.md`) |
| Partition against a height gate | `experiments/height_gate.py <colcon build dir> <out> --jobs 16`; `--summary-only` rebuilds the CSV from the JSONL of a previous run |
| Elevator-VIGS | `experiments/elevator_vigs/download_elevator_vigs.sh <dataset dir>`, then `elevator_vigs_to_rosbag.py <dataset dir> <ros2 dir>` (ROS 2 sourced), then `experiments/elevator_vigs_batch.py <ros2 dir> experiments/profiles/elevator_vigs_lidar_imu.yaml <out> --jobs 8` (about 25 min) |
| Real collapse (bags `prueba_00`, `prueba_03`) | Map each bag twice with `experiments/profiles/summit_lidar.yaml`, once as it is (`multifloor.mode: floors`) and once with `multifloor.mode: single`, each with its own `output.map_dir`: `ros2 launch strataslam_ros strataslam.launch.py profile:=<profile> bag:=<bag>` (one `ROS_DOMAIN_ID` per run). Then `experiments/export_real_collapse.py <floors map> <single map> experiments/data/real_prueba03` and, for `prueba_00`, the same with `experiments/data/real_prueba00 -12,70,-40,8,-2,3.2` (its box) |
| Sensor ablation (Summit XL) | `experiments/sensor_ablation.py <summit bag dir> <out> --jobs 3` (30 runs, about an hour at 3 jobs). The recordings are the authors' own and not public |
| Public data with ground truth (Odyssey, VBR) | Download the sequences from their sites; `experiments/public_gt/odyssey_to_rosbag.py <extracted sequence> <out>` (ROS 2 sourced) or `experiments/public_gt/vbr_to_rosbag.sh <vbr sequence dir> <out>` (needs `rosbags-convert`); map with `experiments/profiles/odyssey_car.yaml` (then `strataslam fuse <map>`) or `vbr_diag.yaml`; then `experiments/public_gt/score_public_gt.py <out.csv> <name>:<map>:<out> ...` |
| Figures | `experiments/make_figures.py [--evigs <elevator_vigs_batch out>]`. `fig_gate.pdf` (S03 against S04) also needs `strataslam_dump_scenario S03 experiments/data/dump_S03` and the same for S04 |

Notes on the runs:

- The Elevator-VIGS score follows the dataset authors' protocol (arXiv 2609.23491, Appendix D.1): the median of the
  poses inside each control point's still window, the nearest pose within 5 s when the window holds none (a sequence
  with none fails), and the simulated ATE after a Sim(3) alignment of the whole trajectory (SE(3) in `ate_se3_m`).
  [PROVENANCE.md](PROVENANCE.md) names the commit whose code gave `data/`.
- `height_gate.py` runs each case three ways: the partition, a single map (`--no-partition`), and a single map with
  the gate; heights are made wrong by an accelerometer bias (rides), a vertical drift (stairs, ramps), or no height
  sensor at all. The one-sided Fisher test asks whether the gate collapses in more seeds than the partition. Aborted
  runs are counted apart and left out of the means.
- `prueba_03` (Summit XL, the authors' own bag, not published): from a floor down a ramp to a mezzanine and down a
  second ramp to a floor identical to the first (3.92 m below, measured). Mapped as a single map, 1 of its 28 loop
  closures joins the two identical floors and leaves the lower one 0.07 m above the upper; with the partition, none
  of 28, and the floors 3.78 m apart. `prueba_00` climbs the same way: as a single map 1 of 29 loop closures joins
  the floors (0.02 m apart), with the partition none of 25 (1.35 m apart: the gentle slope through the
  mezzanine is measured as a descent).
