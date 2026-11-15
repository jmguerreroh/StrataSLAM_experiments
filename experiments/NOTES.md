# Experiment notes

Decisions about the experiment-only code of this fork, kept out of `docs/decisions.md` so that its ADR numbers stay
those of [StrataSLAM](https://github.com/EasyNavigation/StrataSLAM). Neither control is reachable from a profile: they
are set by the scenario runner (`strataslam_sim/tools/scenario_runner.cpp`).

## E1 · A single map with a height gate, as a control for the partition

A single map can keep identical floors apart without a partition by a metric rule: no loop closure between keyframes
whose heights differ by more than a gate (the rule of Elevator-VIGS, 1.5 m). The negative control
(`debug_disable_floor_gating`, scenario S04) measured a single map without any rule; nothing measured one with it, so
where the partition does better than the rule was not known.

**Decision.** `BackendConfig::debug_height_gate_m` (debug only, not in the profile YAML): above 0, a loop candidate is
dropped when the heights of its two keyframes in the optimized map (with the rides the IMU or the barometer measured,
and the loop closures' corrections) differ by more than it; a keyframe whose floor is still pending has its recorded
odometry. The floor manager's altitudes were tried first: they carry the odometry's drift, which the optimized map
corrects, and a single-map system has only the map's heights. The drop happens inside the place-recognition query,
through an optional `accept` filter of `BowDatabase::query` and `ScanContextDatabase::query`, before the database
keeps its best candidates, in the loop closures and in the relocalization of a session lost. Dropped after that cap,
the identical floor's candidates took the places of the right ones, and the gate lost 25-40 % of its loop closures:
a weakness of where it was applied, not of the rule. The scenario runner's `--no-partition`, `--height-gate m`,
`--no-height-sensors` (no IMU, no barometer) and `--accel-bias sigma` (initial accelerometer bias per axis, m/s^2;
default 0.02) set up the comparison.

The same work fixed the control mode itself, twice. `promote_to_floor` inserted again keyframes that the single graph
already held, and the run aborted (`gtsam::ValuesKeyAlreadyExists`) whenever a session was resolved onto a floor (S04
in 3 of 5 seeds with 1 px of camera noise). And a keyframe that no odometry or bridge linked (a new session after a
tracking loss, a frontend restarted by a ride) started an island of the single graph held only by the weak prior: the
ride's height was lost (S05, seed 1008: the floor reached optimized 0.9 m under the one left, not 2.9 m over it), the
gate admitted the floor below in 3 of 20 seeds, and two runs aborted on an ill-conditioned graph
(`gtsam::IndeterminantLinearSystem`). `Backend::add_keyframe` now gives such a keyframe, in that mode only, the weak
bridge to the keyframe before it that the partition gives a session it resolves.

**Result.** The default path is unchanged: the scenarios over seeds 1001-1020 (`docs/results.md`) and the
Elevator-VIGS sequences give the same values. With a 1.5 m gate on two to four identical floors reached by stairs,
ramps and elevators (S03, S05, S06, S11, S15, S16, S17; 20 seeds), the single map accepts no loop closure between
floors and as many within floors as the partition; without the gate it collapses (0.17-0.88 of its loop closures).
They part when the heights are wrong. With an accelerometer bias that mis-measures the ride, the gate closes loops
between floors in 17 of 80 S06 runs at sigma 0.3 m/s^2 and 29 of 80 at 0.45, against 3 and 5 with the partition, and
in 31 of 80 S11 runs at 0.45 against 13; with a vertical drift of the odometry (E2) of -2 % on the stairs, in 20 of
20 S03 runs against 3. The partition's wrong heights mostly become extra levels (2.27 for 2 in S06 at 0.45). Without
IMU and barometer, the elevator of S06 is not seen and all three collapse in every seed. The full table is
`data/height_gate.csv` (`height_gate.py`).

**Tests.** `visual_test.cpp` and `lidar_test.cpp`: with one candidate allowed, a filter that refuses a place's twin
still returns the place (and the reverse).

## E2 · A vertical drift of the odometry

E1 made heights wrong only by an accelerometer bias, which touches elevator rides. Stairs and ramps are measured by
the odometry, whose error there is a vertical drift.

**Decision.** `SystemTuning::debug_vertical_drift` (debug only, never in the profile): metres of height added to the
odometry per metre walked horizontally, applied to each frontend result after the planar projection. A frontend
restarted from a drifted pose already carries the drift accumulated so far, which is then not added twice. The
scenario runner sets it with `--vertical-drift fraction`. The ramps between identical floors it is run on are
StrataSLAM's scenarios S16 and S17 (ADR-0078 there).

**Result.** With -2 % of drift, the partition itself collapses in 13 of 20 S17 runs: the measured rise falls under
the floor-change threshold and the two floors become one level (1.25 on average). The single map without partition
collapses on both ramps (0.68 and 0.61 of its loop closures); for the gate, see E1.
