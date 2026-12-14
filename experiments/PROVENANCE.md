# Provenance of `data/`

Every file of `data/` is StrataSLAM 0.9.1's, but the other systems' rows: the submodule `StrataSLAM/` at v0.9.1
(`78944a7`) with `patches/experiment_options.patch`, as `../setup.sh` leaves it, built once (`colcon build
--symlink-install --cmake-args -DCMAKE_BUILD_TYPE=Release`). The same patch on v0.9.0 (`19a0a98`) passed its tests
(`strataslam_core`, `strataslam_sim`, `strataslam_ros`, `strataslam_tools`); v0.9.1 adds to v0.9.0 a test's build fix
for GCC 15 (`55a2f77`) and the version, nothing else. On 2026-12-14 the commands below produced every file of this
section and StrataSLAM's rows of `baselines/`. The runs made first, on the v0.9.0 build (Elevator-VIGS, Odyssey and
VBR, NUFR-M3F, the sensor ablation but its LWIBC rows, and 6 of the 20 parts of `height_gate.csv`), wrote maps whose
`manifest.yaml` says 0.9.0: the mapping code is the same. The 0.6.0 files they replace are in this repository's
history (tag `ral-2026-12`). The paper's sensor ablation calls `E3b` and `E4b` E3 and E4.

Machine: Intel Core i9-13900H (20 threads), 64 GB, Ubuntu 24.04.5, kernel 6.8, ROS 2 Jazzy (rosbag2 0.26.11),
GTSAM 4.2.0, GCC 13.3, Python 3.12 (NumPy 1.26.4, SciPy 1.11.4). Every run offline (rosbag or simulator), one
thread, fixed seeds, one `ROS_DOMAIN_ID` per run at a time, none above 101 (from 102 the DDS ports fall in the
ephemeral range, where a run can hang; the sensor ablation but its LWIBC rows ran on domains 140-169, before that
rule, and every run ended); at most six runs at a time, at `nice 19`; TUM, KITTI and the benchmarks alone.

| Data | Command |
| --- | --- |
| `evigs_results.csv`, `evigs_transitions.csv` | `elevator_vigs_batch.py <Elevator-VIGS-ros2> profiles/elevator_vigs_lidar_imu.yaml <out> --jobs 3 --domain-base 40`, then `evigs_transitions.py <out> > data/evigs_transitions.csv` |
| `evigs_results_no_accel_bias.csv` | the same on the 16 real sequences (named after `<out>`) with `sensors.imu.accel_bias: false` in the profile, `--jobs 2 --domain-base 30` |
| `sensor_ablation.csv` | `sensor_ablation.py <summit bags> <out> --jobs 3` on the public recordings (doi:10.5281/zenodo.24899584), and `sensor_ablation.py <summit bags with the camera> <out> --configs LWIBC --jobs 3 --domain-base 20` for the LWIBC rows (the camera images are not published); rows in the order of the 0.6.0 file. Three columns more than 0.6.0's: how far the published pose jumps (`output_jump_max_m`, `output_floor_change_jump_m`, `output_jumps_over_0_1m`) |
| `real_prueba0{0,3}_*` | `prueba_00` and `prueba_03` mapped with `profiles/summit_lidar.yaml`, `multifloor.mode: floors` and `single` (`runtime.threads: 1`), then `export_real_collapse.py <floors> <single> data/real_prueba03` and `... data/real_prueba00 -12,70,-40,8,-2,3.2` |
| `height_gate.csv` | `height_gate.py <colcon build> <out> --jobs 5` (1740 runs); stopped once by a shutdown, the parts not finished were run again with the very commands it builds, then `height_gate.py <colcon build> <out> --summary-only` |
| `baselines/height_gate_real.csv` | `baselines/run/strataslam/run_gate.sh <summit bags> <out>` (16 runs, on the public recordings, doi:10.5281/zenodo.24899584) |
| `scenarios/` | `scripts/make_results.sh <colcon build> <datasets> <out> 6` with `STRATASLAM_RESULTS_STEPS=1,2`, then `3,4`, then `... 1` with `5,6,7` (TUM, KITTI, benchmarks); `kitti.json` and `tum.jsonl` are StrataSLAM's own evaluation |
| `baselines/single_level.csv` | StrataSLAM's rows: the trajectories `make_results.sh` writes (`kitti_0027.{gt,est}.tum`, `rgbd_dataset_freiburg{1,2}_xyz.tum` against the datasets' references) through evo 1.38.2: `evo_ape tum <reference> <estimate> -a` (TUM) and `... -a --t_max_diff 0.05` (KITTI) |
| `baselines/elevator_vigs_table9_*.csv` | the other methods from Table 9 of arXiv 2609.23491; StrataSLAM's columns by `baselines/table9.py data/evigs_results.csv <real> <sim> 0.9.1` |
| `baselines/real_collapse.csv`, `elevator_collapse.csv` | StrataSLAM's rows: `count_loops.py <labels>/P0{0,3}_labels.csv <bag>_floors <bag>_single` on `real_prueba0{0,3}`'s maps, and `elevator_loops.py <labels>/EA.npz <bag>_floors <bag>_single` on the 2026-11 elevator bag mapped as `prueba_00` (labels: `run_gate.sh`'s dumps); the other systems' rows from the authors' earlier runs, named with their versions |
| `public_gt.csv` | Odyssey's four car park sequences converted with `public_gt/odyssey_to_rosbag.py` and mapped with `profiles/odyssey_car.yaml`, then `strataslam fuse <map>`; VBR's `diag_train0` converted with `public_gt/vbr_to_rosbag.sh` and mapped with `profiles/vbr_diag.yaml`; `ros2 launch strataslam_ros strataslam.launch.py profile:=<profile> bag:=<converted>/bag`, then `public_gt/score_public_gt.py data/public_gt.csv <name>:<map>:<converted> ...` |

SHA-256 (`sha256sum` from `experiments/`):

| File | SHA-256 |
| --- | --- |
| `data/baselines/elevator_collapse.csv` | `b451e61086e20a90a5f1fd9533f5a7cadcb9977947ab208721ab48d3ee49a0fb` |
| `data/baselines/elevator_vigs_table9_real.csv` | `026f0fe50e3b0cd0efde810206e3ba05e9ada37018caf9426f5db683ef8e6441` |
| `data/baselines/elevator_vigs_table9_sim.csv` | `5064b8928d0d22406644815bcfd9b39420dd55efea32cf910042c97436394fe2` |
| `data/baselines/height_gate_real.csv` | `ba8d1131b1b9415865a068e844d3ef7ff88bda6dceaab318e754a2c6d9947fec` |
| `data/baselines/real_collapse.csv` | `11b1d74f45c966d6e6f5b20344a86bb34f82453bc504d33261b6ced795582a69` |
| `data/baselines/single_level.csv` | `99d67229b574e68d02d6eda0b34cbc1c313b8603336d671381ff35eccfb3e49b` |
| `data/evigs_results.csv` | `dc1183b2798cf4f8ff7898f25a6605a212ba26b5830355c5839380e951866ef8` |
| `data/evigs_results_no_accel_bias.csv` | `20ac3a0f1f82032b250cf6b6fb15dd035a20ed48f598d4db65c9f7051e7d2de9` |
| `data/evigs_transitions.csv` | `949c5e97e9b626f0dd0e55a22e295774f337b1492383ea2559a23146f68cde03` |
| `data/height_gate.csv` | `ee798956922e8c1eae46aaf92606442de94ca64a4ccac2b8eb522d8c48b8ba2e` |
| `data/public_gt.csv` | `57d18d533a3537a47bcec782c87c783c6a2e60d010a5c66e73b1a81f75b2ef46` |
| `data/real_prueba00_cloud.npz` | `f4b83e2e6e02dab2f02a33f088eb10aed3f49cec699b2a90fff7f992fa87c1cb` |
| `data/real_prueba00_keyframes.csv` | `49d44ca249aaf36ee46198b30dbb7dc424db0fdb2af6e09c41fbea3821fa9c41` |
| `data/real_prueba03_cloud.npz` | `03a131dc075bfee81dae8ecbf373ab505cd48f55570f00eb470c69eae17f174a` |
| `data/real_prueba03_keyframes.csv` | `9166784893d995dfcc7da4e24abccdfcb1e144382c066636ad24c2c39eb14149` |
| `data/scenarios/ablation_scenarios.jsonl` | `8b8737191691de9523aefcfc0ac0fec15a73ebedfdb6f20cc03444ac80afa814` |
| `data/scenarios/ablation_synthetic.jsonl` | `a648c56d47b4016f068fbcc3710273e65bbe0ae830fe311047fa75a8c86660c3` |
| `data/scenarios/benchmarks.json` | `3e3480374d3c7da53334c3b80573f84a7fe73ce255edaf3d2423f6157a49df91` |
| `data/scenarios/kitti.json` | `03d2cd808995ab514133e9bdc7b82a5159d3eb7e1cd339c2a600d030ab301f04` |
| `data/scenarios/noise_320.jsonl` | `849c76278472f0596c95be46e02575b20fee25db8b4f0023bc7c4bfffd7aced4` |
| `data/scenarios/noise_640.jsonl` | `23441d12e131a66a0a0ca66ea88880406d6f54071635e1f1a8c5ce0bd3d6eb03` |
| `data/scenarios/results.md` | `b34f538cf27b70d58dda432b6733c95b680f0f5c8f5a4eb44a8a49824c9056ae` |
| `data/scenarios/scenarios.md` | `282b1db19c429be2143afa5a10c11a4ceded3b09c595198bf371d0e8f7cf9fbd` |
| `data/scenarios/seeds.jsonl` | `4832e2043aeaf47243cc8bd6eb7f08c06eade8686c526807107c5d1d8da6af74` |
| `data/scenarios/tum.jsonl` | `2a06c601e48de7edf38b9d9ed532444c6e7470ec9e827b5929ae3db39ee1a148` |
| `data/sensor_ablation.csv` | `9aae3538336030f612dd1a781c3fb062c16452801cc1729c7fb4b58cb301e2c6` |

## Other systems on identical floors and public data (2026-12-04/05)

`data/baselines/elevator_identical.csv`, `ramp_roundtrip.csv`, `RR_labels.csv` and `public_gt_baselines.csv` were
produced on the same machine by the scripts now in `baselines/`: the other systems' runs on 2026-12-04 (run then
from outside the repository with absolute paths; the copies here take the paths as arguments, and give the same
files: see Checks), StrataSLAM's maps and the files themselves on 2026-12-05. Recordings: the Summit XL bags E1 (`summit_20261130_101934_E1`), E2 (`summit_20261201_114831_E2`), E3
(`summit_20261203_120119_E3`) and E4 (`summit_20261203_113920_E4`), identical floors joined by an elevator, and RR
(`summit_20261202_161738`), a ramp round trip; Odyssey's ParkingGarage1-3 and UndergroundCarPark1 and VBR's
`diag_train0`, converted as for `public_gt.csv`.

Systems:

- StrataSLAM 0.9.1: the build above, offline, one thread, mapped on 2026-12-14 (0.6.0's rows of 2026-12-05 replaced). E1-E4 and RR mapped with `profiles/summit_lidar.yaml` as `multifloor.mode: floors` and `single`
  (`baselines/run/strataslam/run_all.sh` writes those profiles, adding only `output.map_dir`); `E4_LWIBC_single` with
  `profiles/summit_lidar_camera_baro.yaml`, `multifloor.mode: single`, `output.fuse_on_save: false`. The rows score
  the online placement of each floor.
- RTAB-Map 0.23.13 (`ros-jazzy-rtabmap-ros` 0.23.13 from apt; its core library package `ros-jazzy-rtabmap` is
  0.23.14): `baselines/run/rtabmap/rtabmap_lidar.launch.py`, the example `rtabmap_examples/lidar3d.launch.py` with its
  default parameters (changes in its header), in three configurations: ICP odometry alone, with the wheel odometry as
  its guess, and with the IMU. RTAB-Map has no offline bag reader: the bag plays at real time with `/clock`, three cores
  per run (`taskset`). Three runs per recording and configuration (45).
- S-Graphs 2.0: Docker image `sntarg/s_graphs@sha256:b024cdcaa5f0e99ce3d4556a40a048204bcae9883e8534803e525038e901ffca`
  (the image pulled for the `real_collapse.csv` rows, ROS 2 Humble), `baselines/run/sgraphs/s_graphs.yaml` (the
  package's config with the plane frames set to `base_footprint`), its own LiDAR odometry, the bag at real time with
  `/clock`, six cores per container. Three runs per recording (15).
- KISS-SLAM 0.0.2 (pip, in a venv: Python 3.12, rosbags 0.11.11, Open3D 0.20.0, KISS-ICP 1.3.0), default
  configuration, offline, cores 0-1. One run per recording; on E1, E2 and E4 it aborts soon after an elevator ride, while
  validating a loop closure (Open3D: "Source and/or Target pointcloud is empty"), which the CSV keeps as a row
  without values.
- ORB-SLAM3 1.0 (`4452a3c`), RGB-D, in Docker (`baselines/run/orbslam3/`, Ubuntu 22.04, Eigen 3.4, Pangolin 0.8,
  built without upstream's `-march=native`, which crashed it as the first map was created). `orbslam3.patch` adds the
  runner `rgbd_summit` (`rgbd_tum` without the viewer, the recording replayed in real time), prints the stamps of each
  loop closure and map merge and saves every keyframe of every map, and fixes three faults of its loop closing, each of
  which ended runs on these recordings: an endless loop in `OptimizeEssentialGraph` after a map merge (a hang), g2o
  dereferencing an edge to a keyframe left out of the essential graph (a crash), and `Sim3Solver` passing a NaN
  rotation from degenerate points to Sophus (an abort). Input: the ZED 2's left image (rectified) and registered depth,
  672x376 (`extract_tum.py`), its `camera_info` in `summit_zed2.yaml`, ORB parameters as `TUM1.yaml`. Three runs per
  recording, in parallel, 4 CPUs each (15). E2 run 3 was stopped after 22 min with its tracking blocked after a loop
  closure, two global bundle adjustments running: a row without values. The recordings without the camera
  (`prueba_00`, `prueba_03`, the 2026-11 elevator bag) were not run. Produced on 2026-12-05.
- On Odyssey and VBR, RTAB-Map runs ICP alone (`baselines/run/rtabmap_public/`, the same launch with the frame,
  cloud topic and deskewing as arguments: Odyssey `base_link`, VBR `os_sensor`, `/ouster/points`), the bag played at
  0.3x on cores 2-4. Even so its odometry did not keep up and processed only part of the scans: 1149 of 2239 (51 %) on
  ParkingGarage1, 1449/2721 (53 %) on ParkingGarage2, 1456/2669 (55 %) on ParkingGarage3, 988/1783 (55 %) on
  UndergroundCarPark1 and 6867/10033 (68 %) on `diag_train0`. VBR runs without deskewing: with it (the example's
  setting), the ICP odometry lost track at about 25 s into the sequence and did not recover. On ParkingGarage2 (and on
  the Summit runs E1 odom r1, E2 imu r1 and r2, E2 odom r2, RR odom r3) rtabmap died on SIGINT before saving its
  optimized graph; `baselines/rtab_fill_poses.sh` re-optimized the stored graph with `rtabmap-export --poses`
  (RTAB-Map's own optimizer) into `rtabmap_poses.txt`, which the scorers read in that case. KISS-SLAM ran on the
  same sequences (`baselines/run/kiss/run_public.sh`), offline.

Scoring: E1-E4 by `baselines/elevator_loops_snap.py` (levels from the IMU's elevator rides, each snapped to a whole
number of floors of 3.92 m; KISS-SLAM by `kiss_elevator.py`), against `baselines/dump_bag.py`'s dump of each bag's
wheel odometry and IMU; RR by `baselines/count_loops.py` (through `count_loops_rt.py`) against
`baselines/floor_labels_roundtrip.py`'s labels (`RR_labels.csv`); the public sequences by
`baselines/score_traj_gt.py`, as `public_gt/score_public_gt.py` scores StrataSLAM (4-DoF alignment). The other
systems' rows of `real_collapse.csv` and `elevator_collapse.csv` (2026-11-27/28) came from the earlier versions of
the same tools: `count_loops.py`, `elevator_loops.py`, `floor_labels.py`, and the runners `run/rtabmap/run_all.sh`,
`run_imu.sh` and `run/sgraphs/run_all.sh`; they were not scored again here.

| Data | Command |
| --- | --- |
| dumps and RR labels (`labels/`, not versioned: the dumps are the bags' raw IMU and wheel odometry) | `baselines/run/dump_labels.sh <summit bags> <campaign>/labels` |
| StrataSLAM maps | `baselines/run/strataslam/run_all.sh <summit bags> <campaign>/strata` (five at a time, one `ROS_DOMAIN_ID` each) |
| RTAB-Map maps | `baselines/run/rtabmap/worker.sh <cores> <domain> <campaign>/rtabmap` (domains 170-173, sharing `queue.txt`: lines `<bag name> <bag> <none\|odom\|imu> <run>`), two more workers by `more_workers.sh` |
| S-Graphs maps | `baselines/run/sgraphs/convert_bags.sh <summit bags> <converted>`, then `baselines/run/sgraphs/worker.sh 8-13 <campaign>/sgraphs <converted>` and the same on `14-19` (`queue.txt`: lines `<bag name> <run>`) |
| KISS-SLAM | `baselines/run/kiss/run_all.sh <list> <campaign>/kiss` (lines `<bag name> <bag>`); `run_public.sh <list> <campaign>/kiss/public` |
| ORB-SLAM3 | `docker build -t orbslam3-summit baselines/run/orbslam3`, then `baselines/run/orbslam3/run_all.sh <list> <campaign>/orbslam3` (lines `<bag name> <bag>`, ROS 2 sourced for the extraction) |
| `elevator_identical.csv`, `ramp_roundtrip.csv` | `baselines/build_runs.py <campaign> data/baselines <ablation>`; StrataSLAM's rows of 2026-12-14 by `build_runs.py --strataslam-only <campaign> <out> <ablation>` in place of 0.6.0's, matched by bag, config and run, as the other systems' raw runs of 2026-12-04 are no longer at hand (the last argument adds the StrataSLAM rows with all the sensors, `floors+baro+RGB-D` from the sensor ablation's LWIBC maps and `single+baro+RGB-D` from `<campaign>/strata/E4_LWIBC_single`: the "+ barometer, RGB-D" summary row and the single map of the figure) |
| `RR_labels.csv` | `baselines/floor_labels_roundtrip.py <campaign>/labels/RR.npz data/baselines/RR_labels.csv` (within `dump_labels.sh`) |
| RTAB-Map on Odyssey and VBR | `baselines/run/rtabmap_public/worker.sh 2-4 174 <queue> <campaign>/rtabmap_public/runs` (queue lines `<name> <converted>/bag <frame>`), `diag_train0` again with `run_one.sh <bag> os_sensor <out> 174 false` |
| `public_gt_baselines.csv` | `baselines/score_traj_gt.py data/baselines/public_gt_baselines.csv "KISS-SLAM 0.0.2:<name>:<kiss out>/<name>/slam_output/latest/<bag>_poses_tum.txt:<converted>" ... "RTAB-Map 0.23.13:<name>:<rtabmap_public runs>/<name>/rtabmap.db:<converted>" ...` (KISS-SLAM first, Odyssey before VBR). Run then as one call per system and data set, with the system named `kiss` and `rtab`; merged here with the names and versions, every column kept |
| The per-system summary rows | `baselines/table2_summary.py` (reads `data/baselines/`) |
| The real-data figure (E4) | `fig_real/strata_export.py <ablation>/maps/E4b_LWIBC fused <campaign>/labels/E4.npz strata_E4_LWIBC_fused.npz` (the sensor ablation's LWIBC map of E4, `sensor_ablation.csv`) and `fig_real/strata_export.py <campaign>/strata/E4_LWIBC_single online <campaign>/labels/E4.npz strata_E4_LWIBC_single.npz`, then `CAMPAIGN_DIR=<campaign> fig_real/cand_pair.py fig_real_e4.png strata_E4_LWIBC_fused.npz "StrataSLAM (per-floor maps)" 0/161 strata_E4_LWIBC_single.npz "Single map, same sensors" 113/241` (and the same with `fig_real_e4.pdf`) |

Checks, from the copies in this repository on the original outputs: `build_runs.py` wrote `elevator_identical.csv`
and `ramp_roundtrip.csv` as they were on 2026-12-05 (the other systems' rows here); `table2_summary.py` prints every row of the paper's summary; `score_all.sh` gives the per-bag scores of the campaign (E1-E4, RR, coverage)
byte-identical; `floor_labels_roundtrip.py` gives `RR_labels.csv` byte-identical; `score_traj_gt.py` gives
`public_gt_baselines.csv` byte-identical; `strata_export.py` gives both clouds of the figure array-identical, and
`cand_pair.py` its PNG pixel-identical.

SHA-256 (`sha256sum` from `experiments/`):

| File | SHA-256 |
| --- | --- |
| `data/baselines/RR_labels.csv` | `34360c1e24125c51501d3ab3f6eecc3d82bf03f3eed4458dcc54d655fb9433c4` |
| `data/baselines/elevator_identical.csv` | `124c7b64e3dfba15491c219165b199dee6e9ff69845c3b520ba559c0b9734da0` |
| `data/baselines/public_gt_baselines.csv` | `a9736766d9bfea442f689f373280ea6fc099d4fd005a1e7b847fd73687b2ad56` |
| `data/baselines/ramp_roundtrip.csv` | `f655dba9545b6ac48d8fbd69df2f88fe347c07714657a94d15ab9c72538b9305` |

## Sensitivity to the thresholds (2026-12-14)

`data/sensitivity.csv`: `sensitivity/run_all.sh` on the 32 Elevator-VIGS sequences with StrataSLAM v0.9.1 and
`patches/experiment_options.patch` (as `../setup.sh` leaves it) plus `sensitivity/threshold_scales.patch`, built as
above in a workspace of its own; then `sensitivity/sensitivity_table.py <out> > data/sensitivity.csv`. The patch only
multiplies five thresholds by the scale in their `STRATA_SENS_*` variable (1 when unset): the base variant gives
`data/evigs_results.csv` value for value. Same machine and rules (two variants at a time, two sequences each).

| File | SHA-256 |
| --- | --- |
| `data/sensitivity.csv` | `56fd91f5ca305b7f861f949b24947f6878fdc164d3db2f5c352a91134bb1dac8` |

## NUFR-M3F, ISEC: never used in development up to 0.6.0 (2026-12-08); 0.9.1 (2026-12-14)

`data/nufr_isec_rides.csv`: the ISEC sequence of NUFR-M3F (Kaveti et al., CASE 2023; a Clearpath Ridgeback with an
Ouster OS1-128 and three IMUs, 1540 s through five floors of a building by elevator, back to its start; no wheel
odometry, no barometer, no TF and no reference trajectory), mapped by the build above (StrataSLAM 0.9.1, no
experiment option set), offline, one thread, once with each IMU. StrataSLAM 0.6.0 was released on 2026-12-06 and
the first of these bags was read on 2026-12-07: no code and no threshold of 0.6.0 had seen this recording. 0.9.1's
has: StrataSLAM 0.7.0's check of the IMU's calibration (its ADR-0102) was validated on this recording among others,
the Ouster's IMU included, which 0.6.0 had mislearned (below). For 0.9.1 these are not held-out data.

What was fixed on it before the runs: the three source bags of `transit_4_to_2` (65 s, one ride) were converted
first, to check the topics, to fit the rotation between the IMUs (`nufr/nufr_extrinsic.py`: `nufr/tf/R_os_imu__*.txt`;
`T_os_sensor__os_imu.txt` is Ouster's factory transform) and to write the profiles, which the whole sequence then
ran unchanged. They set the topics, the platform (`ground`), the LiDAR's range (0.8-50 m) and the map's voxel
(0.1 m); the three differ in the IMU's topic alone.

Commands: `nufr/fetch_isec.sh nufr/isec_files.txt <dir>` (54 source bags, 39.6 GiB kept as 54 pieces),
`nufr/assemble_isec.sh <dir>` (1539.72 s, start 1678809382.136824793, 15397 scans), `nufr/run_isec.sh <name>
<domain> <dir>/isec_bag <out>` for `vn100`, `zed` and `ouster_imu` (the three at once, each on its own domain;
697-708 s and 0.9 GB each), then

```
nufr/score_rides.py data/nufr_isec_rides.csv vn100:<out>/map_isec_vn100 zed:<out>/map_isec_zed \
  ouster_imu:<out>/map_isec_ouster_imu --route 5 4 1 3 4 2 5 \
  --windows 471:476 486:496 824:831 988:993 1179:1187 1497:1507 --start-ns 1678809382136824793
```

The route and the windows are the reference, and they come from the dataset's description and from the raw data,
not from any map. The dataset names its transits 5 to 1, 1 to 4 (by floor 3: two elevators), 4 to 2 and 2 to 5:
five rides by its description. `nufr/nufr_accel_profile.py <dir>/isec_bag /imu/imu_uncompensated 0 1540` (the VN-100's specific force
along gravity, 1 s means; a ride is a push and a brake of opposite signs, its height the acceleration integrated
twice between the rests around it) finds six, because the cabin of the first stops for 8 s one floor down:

| Ride | Window [s] | Height from the raw acceleration [m] |
| --- | --- | --- |
| 5 to 4 | 471-476 | -4.25 |
| 4 to 1 | 486-496 | -13.48 |
| 1 to 3 | 824-831 | +9.20 |
| 3 to 4 | 988-993 | +4.45 |
| 4 to 2 | 1179-1187 | -8.70 |
| 2 to 5 | 1497-1507 | +13.42 |

The windows are from the VN-100, one of the three IMUs under test; the rides themselves are the cabin's, the same
for the three. A transition between floors of the map is the ride whose window (5 s around it) it overlaps most;
the others count as false. Columns: `detected` and `as_elevator` of `rides`; `false_transitions`; `map_floors`
against `route_floors`; `rides_sum_m` (the six rides' heights; the route closes, so zero) and `closure_m` (every
transition between floors, the false ones too); `ends_on_start_floor`; `floors_split` (floors of the route that
the map holds as more than one of its own) and `floors_mixed` (floors of the map that hold stays on more than one
of the route's; a false transition leaves the route on its floor); `separation_m` (the floor separation that
fits the six heights best) and `worst_departure_m` (the ride farthest from its number of floors times it).

Notes from the logs (0.9.1): the node keeps the TF of the VN-100 and of the ZED 2i's IMU (the motion puts them 1.2
and 1.5 degrees from it) and confirms the Ouster's IMU 0.3 degrees from Ouster's factory transform; the IMU's
gravity is 1.3-1.4 degrees off the floors the LiDAR sees, and the node levels on the floors. The ZED 2i's IMU stream
has gaps of 5.5 to 9.4 s; its false transition is a `ramp` of +1.08 m on floor 4, which opens a sixth level (and two
`unknown` transitions of 0.04 and 0 m, which change no floor). With 0.6.0 the node replaced Ouster's factory
transform by a mounting it estimated 48.5 degrees away, after which four false `ramp` transitions followed, two
levels of the map held more than one floor, and the arrival at the start was not recognised (0.6.0's file, in this
repository's history).

The copies of the scripts here take the paths as arguments; with them, `score_rides.py` on the three maps gives
this file byte for byte and `nufr_extrinsic.py` on the three pieces of `transit_4_to_2` gives `nufr/tf/R_os_imu__*`
value for value. Same machine as above.

| File | SHA-256 |
| --- | --- |
| `data/nufr_isec_rides.csv` | `c99cfb99201de30ff7fc9bf8f961aab810dcb3b53439daec81ead9b51c28f0c2` |
