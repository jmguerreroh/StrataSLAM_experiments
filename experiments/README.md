# StrataSLAM experiments

The data of StrataSLAM's evaluation and the scripts that produced and scored them. They run on StrataSLAM v0.9.2 (the
submodule `../StrataSLAM`) with `../patches/experiment_options.patch` applied by `../setup.sh` (see the
[repository's README](../README.md)), which adds debug controls a user never sets:

| Addition | Where | Notes |
| --- | --- | --- |
| A single map guarded by a metric height gate | `BackendConfig::debug_height_gate_m`; an `accept` filter of `BowDatabase::query` and `ScanContextDatabase::query`; runner `--no-partition --height-gate m`; on a real bag, the node's environment variables `STRATASLAM_EXP_NO_PARTITION=1` and `STRATASLAM_EXP_HEIGHT_GATE_M=m` | [E1](NOTES.md#e1--a-single-map-with-a-height-gate-as-a-control-for-the-partition) |
| Missing and wrong heights | runner `--no-height-sensors`, `--accel-bias sigma` | E1 |
| Two fixes of the single-map control (a keyframe inserted twice, an unlinked keyframe left as an island) | `backend.cpp` | E1 |
| A vertical drift of the odometry | `SystemTuning::debug_vertical_drift`; runner `--vertical-drift fraction` | [E2](NOTES.md#e2--a-vertical-drift-of-the-odometry) |
| The negative control S04, a single map without the floor gate | `BackendConfig::debug_disable_floor_gating`; exempt from the per-scenario checks of StrataSLAM's ADR-0099 (one floor per level, no false loop, placement), which came after v0.6.0 and which the control is to fail | StrataSLAM's ADR-0079 removed it |
| The fusion ablation (`se3soft` and `euler`) | `strataslam fuse --formulation`, `strataslam_fusion_ablation*`, `strataslam_tools/bench/fusion_ablation.py` | StrataSLAM's ADR-0079 removed it |

Per-recording numbers removed from StrataSLAM's ADRs are in [ADR_RESULTS.md](ADR_RESULTS.md).

Elevator-VIGS (CC BY-NC 4.0), KITTI (CC BY-NC-SA 3.0), Odyssey (CC BY 4.0), VBR (CC BY-SA 4.0) and NUFR-M3F (no
licence stated) are not redistributed here: only the tools that download or convert them, and the numbers obtained on them.

## Contents

| Path | What it is |
| --- | --- |
| `height_gate.py` | Partition against a single map with and without a 1.5 m height gate, over the simulated scenarios (1740 runs). |
| `elevator_vigs_batch.py` | StrataSLAM on every Elevator-VIGS sequence, offline and one thread, scored with the dataset authors' protocol. |
| `sensor_ablation.py` | The Summit XL recordings (E1, E2, E3b, E4b, RR) mapped with subsets of their sensors (L, LW, LWI, LWB, LWIB, LWIBC) and scored against the building's marks and levels. |
| `export_real_collapse.py` | From two maps of one bag (`multifloor.mode: floors` and `single`): the cloud where identical floors stack (a box, by default that of `prueba_03`), and keyframe heights. |
| `public_gt/` | `odyssey_to_rosbag.py` and `vbr_to_rosbag.sh` (with `vbr_tf_bag.py`, `mcap_zstd.yaml`) convert Odyssey and VBR sequences to rosbag2 MCAP with the reference as TUM; `score_public_gt.py` scores fused maps against it (4-DoF ATE, height error). |
| `nufr/` | The ISEC sequence of NUFR-M3F (a wheeled robot through five floors by elevator; no reference trajectory): `fetch_isec.sh` (downloads it bag by bag with rclone and keeps the LiDAR and the three IMUs; `isec_files.txt` is its list), `nufr_extrinsic.py` (the rotation between the IMUs, which the bags lack; its output is in `tf/`), `assemble_isec.sh` (with `nufr_tf_bag.py`: one rosbag2 with `/tf_static`), `run_isec.sh` (StrataSLAM with one of the IMUs), `nufr_accel_profile.py` (the rides in an IMU's raw vertical acceleration) and `score_rides.py` (scores a map by what the route through the floors implies: rides found and false ones, height closure, floors split or mixed, one floor separation). |
| `sensitivity/` | `run_all.sh` runs `elevator_vigs_batch.py` with five thresholds of the floor manager each scaled by 0.5, 0.75, 1.25 and 1.5 (21 variants with the base), on a build patched by `threshold_scales.patch` (the scales read from `STRATA_SENS_*`); `sensitivity_table.py` summarizes them. |
| `make_figures.py` | The figures, from `data/`, into `figures/` (not versioned). |
| `summit/` | `score_sequence.py` (scores a map of a Summit XL recording against the marks the operator pressed and the levels of the barometer) and `building_summit_l3.yaml` (the building's levels and marks). |
| `elevator_vigs/` | `download_elevator_vigs.sh` (resumable download, SHA-256 checked) and `elevator_vigs_to_rosbag.py` (zips to rosbag2 MCAP). |
| `profiles/` | `summit_lidar.yaml` (Summit XL: 3D LiDAR, IMU, wheel odometry), `summit_lidar_camera_baro.yaml` (the same plus the ZED 2's camera and barometer), `elevator_vigs_lidar_imu.yaml` (hand-held, LiDAR + IMU), `odyssey_car.yaml` (Odyssey's car, LiDAR + IMU), `vbr_diag.yaml` (VBR's hand-held rig, LiDAR + IMU) and `nufr_isec_{vn100,zed,ouster_imu}.yaml` (NUFR-M3F's Ridgeback, LiDAR + one of its three IMUs). |
| `data/height_gate.csv` | Output of `height_gate.py`. |
| `data/baselines/height_gate_real.csv` | Output of `baselines/height_gate_real.py`: the eight Summit XL recordings with every floor in one graph, without a guard and with the 1.5 m height gate (loop closures between floors, height error of the upper floors). |
| `data/public_gt.csv` | Output of `score_public_gt.py` on Odyssey (ParkingGarage1-3, UndergroundCarPark1) and VBR (`diag_train0`). |
| `data/nufr_isec_rides.csv` | Output of `nufr/score_rides.py` on NUFR-M3F's ISEC sequence, one row per IMU. |
| `data/evigs_results.csv`, `data/evigs_transitions.csv` | Output of `elevator_vigs_batch.py` (per sequence) and `evigs_transitions.py` on its maps (per floor change). |
| `data/baselines/elevator_vigs_table9_{real,sim}.csv` | The per-sequence values of the other methods, from Table 9 of the Elevator-VIGS paper (arXiv 2609.23491); StrataSLAM's columns written from `data/evigs_results.csv` by `baselines/table9.py`. |
| `data/real_prueba03_cloud.npz`, `data/real_prueba03_keyframes.csv` | Output of `export_real_collapse.py` on the bag `prueba_03`. |
| `data/sensor_ablation.csv` | Output of `sensor_ablation.py` (per sequence, configuration and map, unfused and fused). |
| `data/sensitivity.csv` | Output of `sensitivity/sensitivity_table.py`: per variant, the Elevator-VIGS errors summed, levels right, sequences changed against the base, the largest change, and the sequences changed by over 1 m or in their number of levels. |
| `data/evigs_results_no_accel_bias.csv` | `elevator_vigs_batch.py` on the 16 real sequences with `imu.accel_bias: false`. |
| `data/real_prueba00_*` | Output of `export_real_collapse.py` on the bag `prueba_00`. |
| `data/scenarios/` | Output of `StrataSLAM/scripts/make_results.sh`: `results.md` and `scenarios.md` (S01-S17 over seeds 1001-1020, camera noise, fusion ablation, real data, runtimes), the per-run JSONL of each part, `kitti.json` and `tum.jsonl` (StrataSLAM's own ATE) and `benchmarks.json`. |
| `data/baselines/real_collapse.csv`, `elevator_collapse.csv`, `single_level.csv` | The Summit XL runs (prueba_00, prueba_03, the elevator) and KITTI/TUM: StrataSLAM's rows from the runs above, and the other systems' (RTAB-Map, KISS-SLAM, KISS-ICP, S-Graphs 2.0; system, version and configuration in each row), run by the authors. The tools that ran and scored the Summit XL runs are in `baselines/` (runners in `baselines/run/`); those of the KITTI/TUM rows are not in this repository. |
| `data/baselines/elevator_identical.csv`, `ramp_roundtrip.csv` | Output of `baselines/build_runs.py`: one row per run of StrataSLAM (floors and single map; also with all the sensors, barometer and RGB-D camera included), RTAB-Map (ICP, + wheels, + IMU; three runs each), S-Graphs 2.0 (three runs), KISS-SLAM (one run) and ORB-SLAM3 (RGB-D, three runs) on E1-E4 (identical floors joined by an elevator) and RR (a ramp round trip): loop closures, those across floors, coverage of the run, and level heights (E1-E4) or the gap between the floors (RR). |
| `data/baselines/RR_labels.csv` | Output of `baselines/floor_labels_roundtrip.py` on RR: the floor of every instant (10 Hz), from the wheels and the IMU, without any SLAM. |
| `data/baselines/public_gt_baselines.csv` | Output of `baselines/score_traj_gt.py`: KISS-SLAM and RTAB-Map on Odyssey (ParkingGarage1-3, UndergroundCarPark1) and VBR (`diag_train0`), scored as `public_gt.csv` scores StrataSLAM. |
| `baselines/dump_bag.py`, `floor_labels.py`, `floor_labels_roundtrip.py` | The reference floors of a Summit XL bag without any SLAM: the wheel odometry and IMU dumped to an `.npz`, then the height from wheel speed x IMU pitch labelled `top`, `bottom` or `between` (first and last plateaus; for a round trip, the start and the farthest plateau). CSV of `t`, `z`, `label`. |
| `baselines/count_loops.py`, `count_loops_rt.py`, `elevator_loops.py`, `elevator_loops_snap.py`, `kiss_elevator.py`, `handheld_route.py` | Scorers of a map (RTAB-Map database, S-Graphs dump, StrataSLAM map directory; KISS-SLAM output for `kiss_elevator.py`): loop closures, those between floors, level heights. Ramps against the floor labels; elevators against the IMU's rides, each snapped to whole floors of 3.92 m (`_snap`); the hand-held run against a route read from its camera images. CSV on stdout. |
| `baselines/build_runs.py`, `score_all.sh`, `rtab_fill_poses.sh`, `table2_summary.py` | `build_runs.py` scores every run of the 2026-12-04 campaign into the two CSVs above; `score_all.sh` scores the RTAB-Map and S-Graphs runs per bag (with their coverage); `rtab_fill_poses.sh` re-optimizes the graph of an RTAB-Map database that was not saved; `table2_summary.py` prints the per-system summary rows (runs joining floors, runs completed, height error) from `data/baselines/`. |
| `baselines/orbslam3_score.py` | Scores ORB-SLAM3's runs (every keyframe of every map of its atlas, its loop closures and map merges) as the scorers above: E1-E4 against the IMU's rides, RR against the floor labels. |
| `baselines/score_traj_gt.py` | Scores a KISS-SLAM trajectory or an RTAB-Map database against a public sequence's reference (4-DoF ATE, height error, coverage). |
| `baselines/export_sgraphs.py`, `plot_rtabmap.py` | An S-Graphs dump to a cloud and keyframe heights (`.npz`); RTAB-Map maps of a Summit XL bag drawn against the floor labels (`.png`). |
| `baselines/run/` | The runners: `dump_labels.sh` (the `.npz` dumps and RR's labels), `strataslam/` (StrataSLAM, floors and single map), `rtabmap/` (RTAB-Map 0.23.13 on the Summit XL bags: the launch, a job queue, run and scheduling scripts, the IMU and odometry relays), `rtabmap_public/` (RTAB-Map on Odyssey and VBR), `sgraphs/` (S-Graphs 2.0 in Docker: bag conversion for Humble, its config, the in-container script, a job queue) `kiss/` (KISS-SLAM 0.0.2) and `orbslam3/` (ORB-SLAM3 1.0 in Docker, RGB-D: the `Dockerfile` with `orbslam3.patch`, which adds a runner without viewer, the stamps of each loop closure and merge, every keyframe saved, and three fixes to its loop closing; `extract_tum.py` turns a bag's ZED 2 stream into a TUM sequence; `run_all.sh` runs it). Paths are arguments. |
| `fig_real/` | The real-data figure on E4: `strata_export.py` and `rtab_export.py` turn a map into a cloud and keyframe heights coloured by level (`.npz`), `cand_pair.py` draws two of them side by side (the figure), `cand_e4.py` an earlier candidate and the renderer `cand_pair.py` uses. |
| [PROVENANCE.md](PROVENANCE.md) | The commit, versions, machine and commands that produced `data/`, with the SHA-256 of every file. |
| [NOTES.md](NOTES.md) | Decisions and results of the experiment-only code (E1, E2). |

## Reproducing

Everything runs offline (rosbag or simulator), one thread, with fixed seeds. Build the workspace as StrataSLAM's
[installation guide](../StrataSLAM/docs/user/install.md) (after `../setup.sh`) says; Python needs `numpy`, `scipy`, `pyyaml` and `matplotlib`.

| Result | How |
| --- | --- |
| Simulated scenarios S01-S17, 20 seeds; KITTI, TUM, runtimes | `StrataSLAM/scripts/make_results.sh` (writes `docs/results.md` and `docs/benchmarks.md` in `StrataSLAM/`) |
| Partition against a height gate | `experiments/height_gate.py <colcon build dir> <out> --jobs 16`; `--summary-only` rebuilds the CSV from the JSONL of a previous run |
| Height gate on the Summit XL recordings | `baselines/run/strataslam/run_gate.sh <summit bag dir> <out>` (16 runs, four at a time, about 25 min; it ends with `baselines/height_gate_real.py <out>`) |
| Elevator-VIGS | `experiments/elevator_vigs/download_elevator_vigs.sh <dataset dir>`, then `elevator_vigs_to_rosbag.py <dataset dir> <ros2 dir>` (ROS 2 sourced), then `experiments/elevator_vigs_batch.py <ros2 dir> experiments/profiles/elevator_vigs_lidar_imu.yaml <out> --jobs 8` (about 25 min) |
| Real collapse (bags `prueba_00`, `prueba_03`) | Map each bag twice with `experiments/profiles/summit_lidar.yaml`, once as it is (`multifloor.mode: floors`) and once with `multifloor.mode: single`, each with its own `output.map_dir`: `ros2 launch strataslam_ros strataslam.launch.py profile:=<profile> bag:=<bag>` (one `ROS_DOMAIN_ID` per run). Then `experiments/export_real_collapse.py <floors map> <single map> experiments/data/real_prueba03` and, for `prueba_00`, the same with `experiments/data/real_prueba00 -12,70,-40,8,-2,3.2` (its box) |
| Sensitivity to the thresholds | Apply `sensitivity/threshold_scales.patch` to `StrataSLAM/` (after `../setup.sh`), build, source, then `experiments/sensitivity/run_all.sh <Elevator-VIGS-ros2 dir> <out>` (21 variants, two at a time, about 3 h) and `sensitivity_table.py <out> > data/sensitivity.csv` |
| Sensor ablation (Summit XL) | `experiments/sensor_ablation.py <summit bag dir> <out> --jobs 3` (30 runs, about an hour at 3 jobs). The recordings are on Zenodo ([doi:10.5281/zenodo.24899584](https://doi.org/10.5281/zenodo.24899584)), without the camera images: the rows that need the RGB-D camera cannot be rerun |
| Public data with ground truth (Odyssey, VBR) | Download the sequences from their sites; `experiments/public_gt/odyssey_to_rosbag.py <extracted sequence> <out>` (ROS 2 sourced) or `experiments/public_gt/vbr_to_rosbag.sh <vbr sequence dir> <out>` (needs `rosbags-convert`); map with `experiments/profiles/odyssey_car.yaml` (then `strataslam fuse <map>`) or `vbr_diag.yaml`; then `experiments/public_gt/score_public_gt.py <out.csv> <name>:<map>:<out> ...` |
| Data never used in development (NUFR-M3F, ISEC) | `experiments/nufr/fetch_isec.sh experiments/nufr/isec_files.txt <dir>` (an rclone remote of Google Drive; 54 bags of 11 GB, one at a time, 40 GB kept), `nufr/assemble_isec.sh <dir>` (ROS 2 sourced), `nufr/run_isec.sh <vn100\|zed\|ouster_imu> <ROS_DOMAIN_ID> <dir>/isec_bag <out>` (12 min each), then `nufr/score_rides.py <out.csv> vn100:<out>/map_isec_vn100 zed:<out>/map_isec_zed ouster_imu:<out>/map_isec_ouster_imu --route 5 4 1 3 4 2 5 --windows 471:476 486:496 824:831 988:993 1179:1187 1497:1507 --start-ns 1678809382136824793`; the windows are those `nufr/nufr_accel_profile.py <dir>/isec_bag /imu/imu_uncompensated 0 1540` prints |
| Figures | `experiments/make_figures.py [--evigs <elevator_vigs_batch out>]`. `fig_gate.pdf` (S03 against S04) also needs `strataslam_dump_scenario S03 experiments/data/dump_S03` and the same for S04 |
| Other systems on the Summit XL recordings (E1-E4, RR) | `baselines/run/dump_labels.sh <summit bag dir> <campaign>/labels`; then the runners of `baselines/run/` into `<campaign>/strata`, `<campaign>/rtabmap`, `<campaign>/sgraphs`, `<campaign>/kiss` and `<campaign>/orbslam3` (each script's header says how); then `baselines/build_runs.py <campaign> data/baselines <ablation>` (writes `data/baselines/elevator_identical.csv` and `ramp_roundtrip.csv`) and `baselines/table2_summary.py`. The recordings are on Zenodo ([doi:10.5281/zenodo.24899584](https://doi.org/10.5281/zenodo.24899584)), without the camera images: the rows that need the RGB-D camera cannot be rerun |
| Other systems on Odyssey and VBR | `baselines/run/kiss/run_public.sh <list> <out>` and `baselines/run/rtabmap_public/worker.sh <cores> <domain> <queue> <out>` on the converted sequences, then `baselines/score_traj_gt.py <out.csv> <system>:<name>:<trajectory or rtabmap.db>:<converted> ...` (needs `strataslam_tools`) |
| Real-data figure (E4) | `fig_real/strata_export.py <map> fused\|online <campaign>/labels/E4.npz <out.npz>` for each map, then, from the directory of the `.npz`, `CAMPAIGN_DIR=<campaign> fig_real/cand_pair.py <out.png> <left.npz> <title> <cross>/<loops> <right.npz> <title> <cross>/<loops>`; [PROVENANCE.md](PROVENANCE.md) has the exact command |

Notes on the runs:

- The Elevator-VIGS score follows the dataset authors' protocol (arXiv 2609.23491, Appendix D.1): the median of the
  poses inside each control point's still window, the nearest pose within 5 s when the window holds none (a sequence
  with none fails), and the simulated ATE after a Sim(3) alignment of the whole trajectory (SE(3) in `ate_se3_m`).
  [PROVENANCE.md](PROVENANCE.md) names the commit whose code gave `data/`.
- `height_gate.py` runs each case three ways: the partition, a single map (`--no-partition`), and a single map with
  the gate; heights are made wrong by an accelerometer bias (rides), a vertical drift (stairs, ramps), or no height
  sensor at all. The one-sided exact McNemar test, on the seeds paired (each is run with both guards), asks whether
  the gate collapses in more seeds than the partition (`mcnemar_p_gate_more`, the papers' p); `fisher_p_gate_more`
  is the same question with the seeds taken as unpaired. Aborted
  runs are counted apart and left out of the means.
- `prueba_03` (Summit XL, on Zenodo: [doi:10.5281/zenodo.24899584](https://doi.org/10.5281/zenodo.24899584)): from a
  floor down a ramp to a mezzanine and down a second ramp to a floor identical to the first (3.92 m below, measured).
  Mapped as a single map, 1 of its 28 loop closures joins the two identical floors and leaves the lower one 0.07 m
  above the upper; with the partition, none of 28, and the floors 3.78 m apart. `prueba_00` climbs the same way: as a
  single map 1 of 29 loop closures joins the floors (0.02 m apart), with the partition none of 25 (1.35 m apart: the
  gentle slope through the mezzanine is measured as a descent).
