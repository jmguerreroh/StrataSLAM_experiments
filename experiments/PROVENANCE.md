# Provenance of `data/`

Every file of `data/` but `public_gt.csv` was produced on 2026-12-03/04 by the code of commit `c244d71` of this repository (the parent of
the commit that added this file), which is StrataSLAM 0.5.0 (`5399cf1`) merged in `058217d` with this fork's
evaluation code. The C++ was built once at `058217d` (`colcon build --symlink-install --cmake-args
-DCMAKE_BUILD_TYPE=Release`); `c244d71` adds only Python under `experiments/` (`sensor_ablation.py`, `summit/`, a
profile, and `export_real_collapse.py` taking the box as an argument), which ran from the working tree before it was
committed, with the same behaviour (its later edits are lint fixes; two maps of the ablation scored again give the same
numbers to the last digit).

Later commits change none of those files and no result; the one that adds `public_gt.csv` says below how it was made. `e5efaad` writes the fusion ablation's factors against StrataSLAM's GTSAM
compatibility names, so that they build on ROS 2 Lyrical (GTSAM 4.3) as well; on Jazzy they compile to the same code.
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
