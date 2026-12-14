# Provenance of `data/`

Every file of `data/` is StrataSLAM 0.6.0's: the submodule `StrataSLAM/` at v0.6.0 (`addd7ba`) with
`patches/experiment_options.patch`, as `../setup.sh` leaves it, built once (`colcon build --symlink-install
--cmake-args -DCMAKE_BUILD_TYPE=Release`; its 536 tests pass). On 2026-12-05 that build produced, by the commands
below, `evigs_results.csv`, `evigs_transitions.csv`, `evigs_results_no_accel_bias.csv`, `sensor_ablation.csv`,
`real_prueba0{0,3}_*`, `height_gate.csv`, `public_gt.csv`, `scenarios/` but `tum.jsonl`, `kitti.json` and
`benchmarks.json`, and StrataSLAM's rows of `baselines/` but those of `single_level.csv`.

`sensitivity.csv`, `scenarios/tum.jsonl`, `kitti.json`, `benchmarks.json` and StrataSLAM's rows of
`baselines/single_level.csv` were not run again: 0.6.0's one change to mapping (StrataSLAM's ADR-0095) acts only on
a ride the barometer measured, and none of those runs has a barometer. The paper's sensor ablation calls `E3b` and
`E4b` E3 and E4.

Machine: Intel Core i9-13900H (20 threads), 64 GB, Ubuntu 24.04.5, kernel 6.8, ROS 2 Jazzy (rosbag2 0.26.11),
GTSAM 4.2.0, GCC 13.3, Python 3.12 (NumPy 1.26.4, SciPy 1.11.4). Every run offline (rosbag or simulator), one
thread, fixed seeds, one `ROS_DOMAIN_ID` per run at a time, none above 101 (from 102 the DDS ports fall in the ephemeral range, where a run can hang); at most six runs at a time, at `nice 19`; the benchmarks alone.

| Data | Command |
| --- | --- |
| `evigs_results.csv`, `evigs_transitions.csv` | `elevator_vigs_batch.py <Elevator-VIGS-ros2> profiles/elevator_vigs_lidar_imu.yaml <out> --jobs 3`; the transitions from each map's `transitions.yaml` |
| `evigs_results_no_accel_bias.csv` | the same on the 16 real sequences with `sensors.imu.accel_bias: false` in the profile |
| `sensor_ablation.csv` | `sensor_ablation.py <summit bags> <out> --jobs 3` (the recordings: doi:10.5281/zenodo.24899584, without the camera images, so not the LWIBC rows) |
| `real_prueba0{0,3}_*` | `prueba_00` and `prueba_03` mapped with `profiles/summit_lidar.yaml`, `multifloor.mode: floors` and `single` (`runtime.threads: 1`), then `export_real_collapse.py <floors> <single> data/real_prueba03` and `... data/real_prueba00 -12,70,-40,8,-2,3.2` |
| `height_gate.csv` | `height_gate.py <colcon build> <out> --jobs 6` (1740 runs) |
| `baselines/height_gate_real.csv` | `baselines/run/strataslam/run_gate.sh <summit bags> <out>` (16 runs, on the public recordings, doi:10.5281/zenodo.24899584), 2026-12-07 |
| `scenarios/` | `scripts/make_results.sh <colcon build> <datasets> <out> 6` with `STRATASLAM_RESULTS_STEPS=1,2,3,4`, then `... 1` with `5,6,7` (TUM, KITTI, benchmarks); `kitti.json` and `tum.jsonl` are StrataSLAM's own evaluation, `single_level.csv` the same trajectories through evo |
| `baselines/elevator_vigs_table9_*.csv` | the other methods from Table 9 of arXiv 2609.23491; StrataSLAM's columns from `evigs_results.csv` |
| `baselines/real_collapse.csv`, `elevator_collapse.csv`, `single_level.csv` | StrataSLAM's rows from the runs above (the elevator bag mapped as `prueba_00`); the other systems' rows from the authors' earlier runs, named with their versions |
| `public_gt.csv` | Odyssey's four car park sequences converted with `public_gt/odyssey_to_rosbag.py` and mapped with `profiles/odyssey_car.yaml`, then `strataslam fuse <map>`; VBR's `diag_train0` converted with `public_gt/vbr_to_rosbag.sh` and mapped with `profiles/vbr_diag.yaml`; `ros2 launch strataslam_ros strataslam.launch.py profile:=<profile> bag:=<converted>/bag`, then `public_gt/score_public_gt.py data/public_gt.csv <name>:<map>:<converted> ...` |

SHA-256 (`sha256sum` from `experiments/`):

| File | SHA-256 |
| --- | --- |
| `data/baselines/elevator_collapse.csv` | `6de846995d3137e043ef10b47eb2b0777d5337f4c752e70ea272cf940522977a` |
| `data/baselines/elevator_vigs_table9_real.csv` | `fca6dfcf424c1ab704daf2f668fa008026a459255d01c4e506bade56fce9fc34` |
| `data/baselines/elevator_vigs_table9_sim.csv` | `5d0131f07569eff21e85abecb532eb4e24fa80ba6c0c694106c7754c6b4e3ce4` |
| `data/baselines/height_gate_real.csv` | `9002f6ac80ac98b90450035c67f1d81842aebb4031363af9a2bbd8f22263f7cf` |
| `data/baselines/real_collapse.csv` | `f8db580423b1a52d788116f8a14c5d718fb21e9d3c07f1ac900bcc487cde1213` |
| `data/baselines/single_level.csv` | `eeae62c1a793d3fc40c66b033aa36dfa6aba0a1a6c57cea73a0f1ae30dad8021` |
| `data/evigs_results.csv` | `41d480c565cf7652919d94d92c663b0148836338f24da3b1c7f54cd14660a517` |
| `data/evigs_results_no_accel_bias.csv` | `ac563186f3ad7fb43699287ecc3041a7fa216951415b92a7d76174b75138dafd` |
| `data/evigs_transitions.csv` | `618c2badb25b794e46d7dfdb33639e44dd0383a410e7f5935380caac39361c1b` |
| `data/height_gate.csv` | `c417ee03230afabedf7dcbbd39aaa98f67d96e16ae984bf1673ef3977b0ee515` |
| `data/public_gt.csv` | `fd10b9da2b55c0e6f4f752c31a64938f9345390f7e30ca2544faf730831d4222` |
| `data/real_prueba00_cloud.npz` | `296697ebc2a7804ebaac7d43172d86560f89215b804ebb916d813dadc3adb20b` |
| `data/real_prueba00_keyframes.csv` | `72cc6399c282810304f60d0f5f83f9f671fe3135ccdd980db1378eb602f84957` |
| `data/real_prueba03_cloud.npz` | `d0778d93fcc7baefe965dcd8e7c7666640e6e2eb6d4837cd5bc68731be55c28f` |
| `data/real_prueba03_keyframes.csv` | `b1445ebf99d403aad61e15a53a9dced0e4260780892007d2b3c6bbe3c34a634a` |
| `data/scenarios/ablation_scenarios.jsonl` | `eeb4147a21ad7642aefe89c4bfb5467295acf247799d06beb8bab59fa910e875` |
| `data/scenarios/ablation_synthetic.jsonl` | `5ad55044fa7ac3da624800c594892c5155283bf895a9023862a65c20fb34d3be` |
| `data/scenarios/benchmarks.json` | `a3d923c33fb3b86ecee01d245aedf22cfb76a6759ecf39385717436a35360ff7` |
| `data/scenarios/kitti.json` | `3c7168a4f23d77a8db4c4c737abf9cefbba710f3569ddb5d0fce773db84d224b` |
| `data/scenarios/noise_320.jsonl` | `5dee162ea5de80bcae48e5d0ac97ad2e2be9e3708cf2c552410a7f31d206feec` |
| `data/scenarios/noise_640.jsonl` | `dea09caf150be86e88a2bc417500206d4cf1ec67c1419f5a8ab8e2d6123e6b8b` |
| `data/scenarios/results.md` | `822bae73ee367add305fc1ccb190a8ffb1aa1445c0bb060cc10841af8038b70f` |
| `data/scenarios/scenarios.md` | `6a6a54f9f2303b4d95b606b62a058cfb4fbfb28285fbf3ed8dc1a04538d40a38` |
| `data/scenarios/seeds.jsonl` | `7b2642b4fb22f401a9cd850d3b4c03e658930b0edcdc17f17851d4cfe7eb7ed8` |
| `data/scenarios/tum.jsonl` | `2a06c601e48de7edf38b9d9ed532444c6e7470ec9e827b5929ae3db39ee1a148` |
| `data/sensor_ablation.csv` | `1f27ed4994b8be8157731aca2dd2b6531e8719849b0862f682f69a3e911a753f` |

## Other systems on identical floors and public data (2026-12-04/05)

`data/baselines/elevator_identical.csv`, `ramp_roundtrip.csv`, `RR_labels.csv` and `public_gt_baselines.csv` were
produced on the same machine by the scripts now in `baselines/`: the other systems' runs on 2026-12-04 (run then
from outside the repository with absolute paths; the copies here take the paths as arguments, and give the same
files: see Checks), StrataSLAM's maps and the files themselves on 2026-12-05. Recordings: the Summit XL bags E1 (`summit_20261130_101934_E1`), E2 (`summit_20261201_114831_E2`), E3
(`summit_20261203_120119_E3`) and E4 (`summit_20261203_113920_E4`), identical floors joined by an elevator, and RR
(`summit_20261202_161738`), a ramp round trip; Odyssey's ParkingGarage1-3 and UndergroundCarPark1 and VBR's
`diag_train0`, converted as for `public_gt.csv`.

Systems:

- StrataSLAM 0.6.0: the build above, offline, one thread, mapped on 2026-12-05. E1-E4 and RR mapped with `profiles/summit_lidar.yaml` as `multifloor.mode: floors` and `single`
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

Checks, from the copies in this repository on the original outputs: `build_runs.py` wrote `elevator_identical.csv`
and `ramp_roundtrip.csv` as they are here; `table2_summary.py` prints every row of the paper's summary; `score_all.sh` gives the per-bag scores of the campaign (E1-E4, RR, coverage)
byte-identical; `floor_labels_roundtrip.py` gives `RR_labels.csv` byte-identical; `score_traj_gt.py` gives
`public_gt_baselines.csv` byte-identical; `strata_export.py` gives both clouds of the figure array-identical, and
`cand_pair.py` its PNG pixel-identical.

SHA-256 (`sha256sum` from `experiments/`):

| File | SHA-256 |
| --- | --- |
| `data/baselines/RR_labels.csv` | `34360c1e24125c51501d3ab3f6eecc3d82bf03f3eed4458dcc54d655fb9433c4` |
| `data/baselines/elevator_identical.csv` | `6866fece11d0557799b8832d58dd2ea0e757f8d6f98fa4a4b9d64a271a7f14d5` |
| `data/baselines/public_gt_baselines.csv` | `a9736766d9bfea442f689f373280ea6fc099d4fd005a1e7b847fd73687b2ad56` |
| `data/baselines/ramp_roundtrip.csv` | `6b8c564c1307607db77e13d9f737c9cd942bd32ed8e1ca2a08e06375a86d68e7` |

## Sensitivity to the thresholds (2026-12-04/05)

`data/sensitivity.csv`: `sensitivity/run_all.sh` on the 32 Elevator-VIGS sequences with StrataSLAM v0.6.0 and
`patches/experiment_options.patch` (as `../setup.sh` leaves it) plus `sensitivity/threshold_scales.patch`, built as
above in a workspace of its own; then `sensitivity/sensitivity_table.py <out> > data/sensitivity.csv`. The patch only
multiplies five thresholds by the scale in their `STRATA_SENS_*` variable (1 when unset): the base variant gives
`data/evigs_results.csv` value for value. Same machine and rules (two variants at a time, two sequences each).

| File | SHA-256 |
| --- | --- |
| `data/sensitivity.csv` | `b1e68d10dff6b55485eddb5f6ffb4dd419e97584ae158f12fe4805ba9329ee62` |

## Data never used in development: NUFR-M3F, ISEC (2026-12-08)

`data/nufr_isec_rides.csv`: the ISEC sequence of NUFR-M3F (Kaveti et al., CASE 2023; a Clearpath Ridgeback with an
Ouster OS1-128 and three IMUs, 1540 s through five floors of a building by elevator, back to its start; no wheel
odometry, no barometer, no TF and no reference trajectory), mapped by the build above (StrataSLAM 0.6.0, no
experiment option set), offline, one thread, once with each IMU. StrataSLAM 0.6.0 was released on 2026-12-06 and
the first of these bags was read on 2026-12-07: no code and no threshold has seen this recording.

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

Notes from the logs: with the VN-100 and the ZED 2i's IMU the node confirms the fitted mounting (1.7 and 1.6
degrees from it). The ZED 2i's IMU stream has gaps of 5.5 to 9.4 s; its false transition is a `ramp` of +1.03 m
on floor 4 (1049-1131 s), which opens a sixth level. With the LiDAR's own IMU the node replaces Ouster's factory
transform by a mounting it estimates 48.5 degrees away, after which the IMU's gravity is 3.3 degrees off the
floors the LiDAR sees; four false `ramp` transitions follow (-4.93, -3.11, -2.51 and -3.22 m), two of them into a
level already mapped, so two levels of the map hold more than one floor, and the arrival at the start is not
recognised.

The copies of the scripts here take the paths as arguments; with them, `score_rides.py` on the three maps gives
this file byte for byte and `nufr_extrinsic.py` on the three pieces of `transit_4_to_2` gives `nufr/tf/R_os_imu__*`
value for value. Same machine as above.

| File | SHA-256 |
| --- | --- |
| `data/nufr_isec_rides.csv` | `fa23e43fb10aafad59f028d27093fdb6b96f2385a89e8d0a7cddadfdfd66317f` |
