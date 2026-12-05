# Provenance of `data/`

Every file of `data/` but `public_gt.csv`, `sensitivity.csv` ([below](#sensitivity-to-the-thresholds-2026-12-0405)) and the files of the [comparison with other systems](#other-systems-on-identical-floors-and-public-data-2026-12-04) was produced on 2026-12-03/04 by the code of commit `c244d71` of this repository (the parent of
the commit that added this file), which is StrataSLAM 0.5.0 (`5399cf1`) merged in `058217d` with this fork's
evaluation code. The C++ was built once at `058217d` (`colcon build --symlink-install --cmake-args
-DCMAKE_BUILD_TYPE=Release`); `c244d71` adds only Python under `experiments/` (`sensor_ablation.py`, `summit/`, a
profile, and `export_real_collapse.py` taking the box as an argument), which ran from the working tree before it was
committed, with the same behaviour (its later edits are lint fixes; two maps of the ablation scored again give the same
numbers to the last digit).

Later commits change none of those files and no result; the one that adds `public_gt.csv` says below how it was made. `e5efaad` writes the fusion ablation's factors against StrataSLAM's GTSAM
compatibility names, so that they build on ROS 2 Lyrical (GTSAM 4.3) as well; on Jazzy they compile to the same code.

The commits cited here belong to the time this repository was a fork of StrataSLAM. Since the commit after `71a7cbc` it
holds only the evaluation: StrataSLAM is the submodule `StrataSLAM/` pinned to v0.5.1 and the evaluation code is
`patches/experiment_options.patch`; v0.5.1 with the patch is, outside `experiments/` and the CI, file for file the
tree of `71a7cbc`, so the code that produced these data is unchanged.
StrataSLAM 0.5.1 (`49758f5`), merged after it, only fixes 0.5.0's clang-tidy findings in the floor stacking search
(the same maps). The paper's sensor ablation calls `E3b` and `E4b` E3 and E4.

Machine: Intel Core i9-13900H (20 threads), 64 GB, Ubuntu 24.04.5, kernel 6.8, ROS 2 Jazzy (rosbag2 0.26.11),
GTSAM 4.2.0, GCC 13.3, Python 3.12 (NumPy 1.26.4, SciPy 1.11.4). Every run offline (rosbag or simulator), one
thread, fixed seeds, one `ROS_DOMAIN_ID` per run; at most six runs at a time, at `nice 19`; the benchmarks alone.

| Data | Command |
| --- | --- |
| `evigs_results.csv`, `evigs_transitions.csv` | `elevator_vigs_batch.py <Elevator-VIGS-ros2> profiles/elevator_vigs_lidar_imu.yaml <out> --jobs 3`; the transitions from each map's `transitions.yaml` |
| `evigs_results_no_accel_bias.csv` | the same on the 16 real sequences with `sensors.imu.accel_bias: false` in the profile |
| `sensor_ablation.csv` | `sensor_ablation.py <summit bags> <out> --jobs 3` (the recordings are not public) |
| `real_prueba0{0,3}_*` | `prueba_00` and `prueba_03` mapped with `profiles/summit_lidar.yaml`, `multifloor.mode: floors` and `single` (`runtime.threads: 1`), then `export_real_collapse.py <floors> <single> data/real_prueba03` and `... data/real_prueba00 -12,70,-40,8,-2,3.2` |
| `height_gate.csv` | `height_gate.py <colcon build> <out> --jobs 6` (1740 runs) |
| `scenarios/` | `scripts/make_results.sh <colcon build> <datasets> <out> 6` with `STRATASLAM_RESULTS_STEPS=1,2,3,4`, then `... 1` with `5,6,7` (TUM, KITTI, benchmarks); `kitti.json` and `tum.jsonl` are StrataSLAM's own evaluation, `single_level.csv` the same trajectories through evo |
| `baselines/elevator_vigs_table9_*.csv` | the other methods from Table 9 of arXiv 2609.23491; StrataSLAM's columns from `evigs_results.csv` |
| `baselines/real_collapse.csv`, `elevator_collapse.csv`, `single_level.csv` | StrataSLAM's rows from the runs above (the elevator bag mapped as `prueba_00`); the other systems' rows from the authors' earlier runs, named with their versions |
| `public_gt.csv` | produced on 2026-12-04, after the files above, by the build at `e5efaad` (`058217d` with the Lyrical fix, the same code on Jazzy): Odyssey's four car park sequences converted with `public_gt/odyssey_to_rosbag.py` and mapped with `profiles/odyssey_car.yaml`, then `strataslam fuse <map>`; VBR's `diag_train0` converted with `public_gt/vbr_to_rosbag.sh` and mapped with `profiles/vbr_diag.yaml`; `ros2 launch strataslam_ros strataslam.launch.py profile:=<profile> bag:=<converted>/bag`, then `public_gt/score_public_gt.py data/public_gt.csv <name>:<map>:<converted> ...` |

SHA-256 (`sha256sum` from `experiments/`):

| File | SHA-256 |
| --- | --- |
| `data/baselines/elevator_collapse.csv` | `b2d675c979aedecc03ec119a6308d2507e8d514d1567e1019aedf26b2a9e2035` |
| `data/baselines/elevator_vigs_table9_real.csv` | `94415ed6e2e1b6ce60102f3a1648b5841cf73d841c61121204c918018288c9d3` |
| `data/baselines/elevator_vigs_table9_sim.csv` | `b5921ba1af02a6042457b8fcd1694d6b07bdd6daf94df155373639cf4c5daa8b` |
| `data/baselines/real_collapse.csv` | `716f3bba8863c84e973b915e6a3651ee7444e166f1c4729275ff5565177d1875` |
| `data/baselines/single_level.csv` | `4cd5b1b963af3a349d587feec8766d15cea4541c4378b4f3ae69a14698e34a48` |
| `data/evigs_results.csv` | `41d480c565cf7652919d94d92c663b0148836338f24da3b1c7f54cd14660a517` |
| `data/evigs_results_no_accel_bias.csv` | `ac563186f3ad7fb43699287ecc3041a7fa216951415b92a7d76174b75138dafd` |
| `data/evigs_transitions.csv` | `618c2badb25b794e46d7dfdb33639e44dd0383a410e7f5935380caac39361c1b` |
| `data/height_gate.csv` | `c417ee03230afabedf7dcbbd39aaa98f67d96e16ae984bf1673ef3977b0ee515` |
| `data/public_gt.csv` | `fd10b9da2b55c0e6f4f752c31a64938f9345390f7e30ca2544faf730831d4222` |
| `data/real_prueba00_cloud.npz` | `296697ebc2a7804ebaac7d43172d86560f89215b804ebb916d813dadc3adb20b` |
| `data/real_prueba00_keyframes.csv` | `72cc6399c282810304f60d0f5f83f9f671fe3135ccdd980db1378eb602f84957` |
| `data/real_prueba03_cloud.npz` | `d0778d93fcc7baefe965dcd8e7c7666640e6e2eb6d4837cd5bc68731be55c28f` |
| `data/real_prueba03_keyframes.csv` | `b1445ebf99d403aad61e15a53a9dced0e4260780892007d2b3c6bbe3c34a634a` |
| `data/scenarios/ablation_scenarios.jsonl` | `4442c608b3184af9f80e002a60e45cc1dc4ddc7fae9361599be1cb2726982a5a` |
| `data/scenarios/ablation_synthetic.jsonl` | `6476880c06691a7518211a703c6b179cad0a6aa9cba154e2c1d67dbb60e77020` |
| `data/scenarios/benchmarks.json` | `a3d923c33fb3b86ecee01d245aedf22cfb76a6759ecf39385717436a35360ff7` |
| `data/scenarios/kitti.json` | `3c7168a4f23d77a8db4c4c737abf9cefbba710f3569ddb5d0fce773db84d224b` |
| `data/scenarios/noise_320.jsonl` | `5dee162ea5de80bcae48e5d0ac97ad2e2be9e3708cf2c552410a7f31d206feec` |
| `data/scenarios/noise_640.jsonl` | `dea09caf150be86e88a2bc417500206d4cf1ec67c1419f5a8ab8e2d6123e6b8b` |
| `data/scenarios/results.md` | `69028a0f995e30fc7f9fba2ac16494a802a8dd6dc3ad110b3c38f71b4d0cf232` |
| `data/scenarios/scenarios.md` | `6a6a54f9f2303b4d95b606b62a058cfb4fbfb28285fbf3ed8dc1a04538d40a38` |
| `data/scenarios/seeds.jsonl` | `7b2642b4fb22f401a9cd850d3b4c03e658930b0edcdc17f17851d4cfe7eb7ed8` |
| `data/scenarios/tum.jsonl` | `2a06c601e48de7edf38b9d9ed532444c6e7470ec9e827b5929ae3db39ee1a148` |
| `data/sensor_ablation.csv` | `5351df70914525b5dd64e22cff81e671f4ed42c6a26d5364a9bb3553781196a9` |

## Other systems on identical floors and public data (2026-12-04)

`data/baselines/elevator_identical.csv`, `ramp_roundtrip.csv`, `RR_labels.csv` and `public_gt_baselines.csv` were
produced on 2026-12-04, after the files above, on the same machine, by the scripts now in `baselines/` (run then from
outside the repository with absolute paths; the copies here take the paths as arguments, and give the same files: see
Checks). Recordings: the Summit XL bags E1 (`summit_20261130_101934_E1`), E2 (`summit_20261201_114831_E2`), E3
(`summit_20261203_120119_E3`) and E4 (`summit_20261203_113920_E4`), identical floors joined by an elevator, and RR
(`summit_20261202_161738`), a ramp round trip; Odyssey's ParkingGarage1-3 and UndergroundCarPark1 and VBR's
`diag_train0`, converted as for `public_gt.csv`.

Systems:

- StrataSLAM 0.5.0: the build of this fork used for `public_gt.csv` (`e5efaad`, not rebuilt since), offline, one
  thread. E1-E4 and RR mapped with `profiles/summit_lidar.yaml` as `multifloor.mode: floors` and `single`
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
| `elevator_identical.csv`, `ramp_roundtrip.csv` | `baselines/build_runs.py <campaign> data/baselines <ablation>` (the last argument adds the StrataSLAM rows with all the sensors, `floors+baro+RGB-D` from the sensor ablation's LWIBC maps and `single+baro+RGB-D` from `<campaign>/strata/E4_LWIBC_single`: the "+ barometer, RGB-D" summary row and the single map of the figure) |
| `RR_labels.csv` | `baselines/floor_labels_roundtrip.py <campaign>/labels/RR.npz data/baselines/RR_labels.csv` (within `dump_labels.sh`) |
| RTAB-Map on Odyssey and VBR | `baselines/run/rtabmap_public/worker.sh 2-4 174 <queue> <campaign>/rtabmap_public/runs` (queue lines `<name> <converted>/bag <frame>`), `diag_train0` again with `run_one.sh <bag> os_sensor <out> 174 false` |
| `public_gt_baselines.csv` | `baselines/score_traj_gt.py data/baselines/public_gt_baselines.csv "KISS-SLAM 0.0.2:<name>:<kiss out>/<name>/slam_output/latest/<bag>_poses_tum.txt:<converted>" ... "RTAB-Map 0.23.13:<name>:<rtabmap_public runs>/<name>/rtabmap.db:<converted>" ...` (KISS-SLAM first, Odyssey before VBR). Run then as one call per system and data set, with the system named `kiss` and `rtab`; merged here with the names and versions, every column kept |
| The per-system summary rows | `baselines/table2_summary.py` (reads `data/baselines/`) |
| The real-data figure (E4) | `fig_real/strata_export.py <ablation>/maps/E4b_LWIBC fused <campaign>/labels/E4.npz strata_E4_LWIBC_fused.npz` (the sensor ablation's LWIBC map of E4, `sensor_ablation.csv`) and `fig_real/strata_export.py <campaign>/strata/E4_LWIBC_single online <campaign>/labels/E4.npz strata_E4_LWIBC_single.npz`, then `CAMPAIGN_DIR=<campaign> fig_real/cand_pair.py fig_real_e4.png strata_E4_LWIBC_fused.npz "StrataSLAM (per-floor maps)" 0/161 strata_E4_LWIBC_single.npz "Single map, same sensors" 113/241` (and the same with `fig_real_e4.pdf`) |

Checks, from the copies in this repository on the original outputs: `build_runs.py` writes `elevator_identical.csv`
and `ramp_roundtrip.csv` byte-identical (without the ablation argument; with it, the same rows followed by the
all-sensor rows; the ORB-SLAM3 rows, added on 2026-12-05, follow them, every earlier row unchanged); `table2_summary.py` prints every row of the paper's summary; `score_all.sh` gives the per-bag scores of the campaign (E1-E4, RR, coverage)
byte-identical; `floor_labels_roundtrip.py` gives `RR_labels.csv` byte-identical; `score_traj_gt.py` gives
`public_gt_baselines.csv` byte-identical; `strata_export.py` gives both clouds of the figure array-identical, and
`cand_pair.py` its PNG pixel-identical.

SHA-256 (`sha256sum` from `experiments/`):

| File | SHA-256 |
| --- | --- |
| `data/baselines/RR_labels.csv` | `34360c1e24125c51501d3ab3f6eecc3d82bf03f3eed4458dcc54d655fb9433c4` |
| `data/baselines/elevator_identical.csv` | `031ba936c0c93d7466314256bc1fd74878cef86fd0a8a99e3dcd6d62359432dd` |
| `data/baselines/public_gt_baselines.csv` | `a9736766d9bfea442f689f373280ea6fc099d4fd005a1e7b847fd73687b2ad56` |
| `data/baselines/ramp_roundtrip.csv` | `ee58b7bdb625c2808a843d4c444f87794e556b21db82cfcae145d35bd91fcd81` |

## Sensitivity to the thresholds (2026-12-04/05)

`data/sensitivity.csv`: `sensitivity/run_all.sh` on the 32 Elevator-VIGS sequences with StrataSLAM v0.5.1 and
`patches/experiment_options.patch` (as `../setup.sh` leaves it) plus `sensitivity/threshold_scales.patch`, built as
above in a workspace of its own; then `sensitivity/sensitivity_table.py <out> > data/sensitivity.csv`. The patch only
multiplies five thresholds by the scale in their `STRATA_SENS_*` variable (1 when unset): the base variant gives
`data/evigs_results.csv` value for value. Same machine and rules (two variants at a time, two sequences each).

| File | SHA-256 |
| --- | --- |
| `data/sensitivity.csv` | `b1e68d10dff6b55485eddb5f6ffb4dd419e97584ae158f12fe4805ba9329ee62` |
