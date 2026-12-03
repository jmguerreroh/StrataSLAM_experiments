# ADR results

Per-recording results behind StrataSLAM's ADRs and changelog, removed from the public repository on 2026-11-15; the
ADR text there keeps the decision and a qualitative result. Each section below holds, verbatim, the paragraphs of
`docs/decisions.md` and `CHANGELOG.md` (StrataSLAM `b4ea167`) that were rewritten, in their order there.

The public text describes the recordings instead of naming them:

| Public description | Recording |
| --- | --- |
| A Summit XL recording with ramps; the ramp recordings | `prueba_00`, `prueba_03` |
| The Summit XL's elevator recording | `summit_20261110_150200_ascensor` |
| The hand-held rig (RoboSense Helios and OAK-D Lite) | `portable_20261110_153139`; the 2026-11-13 recording (ADR-0077) |
| The Tiago's room recording | `slam_test` |
| A Tiago corridor recording | `pasillo_Tiago` |
| An Elevator-VIGS sequence, round trip or rig | the sequence named in the text below |

## ADR-0024 · Ramps with a flickering slope, drift-following reference, unlinked keyframes

The Summit bag `prueba_00` (building with two interior floors joined by two ramps through an outdoor stretch) exposed
three faults, seen over repeated runs:

The split of a long ramp into one or two transitions still varies from run to run (the sum of the `delta_z` of the two
ramps was 4.4 to 6.3 m over six runs at 2x playback; lidarslam_ros2 reaches about 7.3 m): the outdoor stretch between the
ramps is a floor of its own for the manager, not a mezzanine (open work).

## ADR-0025 · Keyframes of a ramp or stairs stay in the map

Keyframes created while a transition was open joined no graph; ADR-0020 only rescued them when the transition ended
on the same floor. On the Summit bags `prueba_00` and `prueba_03` every real ramp lost its keyframes (about 180 and
510 of roughly 800), so the map had no climb and the chained path came out short. When a ramp or stairs tracked
continuously ends on another floor, the keyframes of the climb are now split by altitude: the lower half goes to
the floor it left, chained forward by odometry from the last keyframe there, and the rest to the floor it arrived
at, chained backwards from that floor's first keyframe (`Backend::promote_transit_before`), so the floor frame keeps
its origin on the floor. They are not loop candidates (a scan taken mid-climb is a poor place). Elevators and
restarted sessions keep dropping them. In the scenario metrics a keyframe without a true floor (mid-climb) is counted
as correct on either floor. Result: `prueba_03` went from 324 to 883 keyframes in the map, `prueba_00` to 869.

## ADR-0026 · The relative pose of a transition is measured in gravity-aligned frames

`TransitionRecord::relative` was the odometry between the last keyframe on the old floor and the first on the new
one, expressed in the full 3D body frame of the first. A ramp starts with that keyframe already tilted by the slope,
so with 16 m of travel the climb leaked into x and the height came out wrong (about -0.3 m for a real 2.4 m
ramp, `prueba_00`, `prueba_03` and the Gazebo garage). `fuse` takes `relative` as a Pose4 (yaw and translation in the
yaw-only frames), so it is now computed in those frames. Against the true poses of the Gazebo parking garage
(`/ground_truth`, three floors, 2.33 m apart) the floor frames of `fuse` came out at 0.05 and 0.15 m in xy, 0.04 and
0.01 m in z and 0.3 and 0.7 degrees from the truth, where the heights had been wrong by 2.6 and 5.0 m. The scenario
check for S08/S13 compares the recorded relative height with the climb; the simulated ramps are too gentle to fail
on the old code, so the garage run is the real regression evidence.

## ADR-0027 · Structural registration of the floors (`floor_stacking`)

Floors of a building share structure along the vertical, so `fuse` registers the structure (points between 0.4 and
3 m above the floor frame, rasterized at 0.4 m) of every pair of floors that has a floor cloud, in a window around
the pose chained through the transitions (25 m, +-30 degrees), by correlating rasters (`cv::matchTemplate`) and
refining on a finer raster. The result becomes a cross-floor constraint only if the structures overlap (score at
least 0.35 of the smaller one) and the best pose is clearly better than the best at a distinct pose (ratio 1.25);
otherwise a warning says why it was not used. Nothing in it depends on a particular shape, and floors that do not
stack (an outdoor level between two interior ones) or repetitive layouts simply contribute nothing. To let the
constraint count when it is good, the covariance of a transition grows with the distance the odometry travelled
(`transition_drift_per_m` 3 %, `transition_yaw_drift_per_m` 0.0005 rad/m). On the Gazebo garage, whose floors are
nearly identical, every pair was declared ambiguous (best 0.996 against 0.97), correctly, and the odometry chain
alone was already within 0.15 m; `--stacking off` in the `fuse` tool disables it. Tests: `stacking_test.cpp`.
On the Summit bags `prueba_00` and `prueba_03` (outdoor stretches between the floors) every pair was also declared
ambiguous (best 0.57 against 0.57, 0.68 against 0.62, 0.66 against 0.59), so on real data the registration has not yet
contributed a constraint; whether a sharper score (finer cells, weighting of distinctive features) separates them
is open work. The height fix of ADR-0026 is what changed those results.

## ADR-0029 · Offline bag processing, and the floor reference does not follow a sustained climb

With it, `prueba_00` showed a regression of ADR-0024: the reference altitude follows the signal with a 5 s time
constant, so a climb slower than 0.06 m/s (0.30 m of departure over 5 s) never leaves the reference behind and passes
for drift; the second ramp of the bag (0.03 per metre) was never detected. The reference is now also frozen while the
long slope window sees a sustained rise. Test: `ASlowSustainedClimbIsNotFollowedByTheFloorReference`.

Offline, one thread, `prueba_00`: 3 levels (+2.9 and +1.9 m) with and without the height prior; `prueba_03`: 3 levels
with the prior and 4 without (-1.0, -3.4 and +2.2 or +1.9 m); the Gazebo garage: 4 ramps (2.38, 2.41 to 2.46, -2.47 and
-2.42 m), the same as in real time.

## ADR-0030 · Drift in z cannot be told from a gentle ramp with the odometry alone (negative result)

On `prueba_03` the same level (the L-shaped lateral and the cross-shaped interior) came out as two floors 1.7 m apart:
the scan-matching odometry drifts in z by 0.5 to 0.7 m in a minute while the robot stays on one level. A real ramp tilts
the robot by its slope, so the tilt of the base against the slope measured along the travel direction was a candidate
test (`STRATASLAM_DEBUG_ALT` prints both). It does not work: over five stretches (a steep ramp, two gentle climbs and two
drifts) the tilt of the odometry agrees with the measured slope in all of them (for example +0.036 measured and +0.046
expected on the climb, -0.035 and -0.029 on a drift), because the drift tilts the whole map rigidly. An absolute
reference of gravity is needed. Enabling the IMU of the Gazebo garage bag instead produced eleven floors from
spurious elevator detections (the odometry is static at the foot of a ramp while the vertical acceleration is
sustained), so the IMU path is not a remedy yet; both facts are open work.

## ADR-0031 · Same-level candidates are reported, never applied

Registering two floors by their structure cannot tell one level seen twice from two identical levels stacked
(ADR-0027): on `prueba_03` the pair that matches best (0 and 3, residual 0.096) is two real levels. So the fusion
lists the pairs whose structure is compatible (score at least 0.3, ambiguity allowed) and whose heights differ by
at most `same_level_max_dz` (2 m, under a storey) in `same_level_candidates` and in the warnings, and applies
nothing. `FusionOptions::same_level` (`--same-level A,B;C,D` in the tool) is the user's confirmation: the frames get
the same height (sigma 0.10 m) and the height of the transition between them is released, keeping x, y and yaw.
On `prueba_03` it listed three candidates (0-1, 1-3, 2-3), one of them the pair that the user confirmed
(2 and 3 are the same level: heights -3.97 and -2.32 m before, -3.97 and -3.96 after); floor 3 then lies on floor 0 in
x and y, with the circle of the building in common, as the building has it. The other two are false: a candidate list
is advice, not a classification.

The node runs the same check while mapping (`same_level_candidate()`, the test that `fuse` applies to each pair): every
20 keyframes on a floor, that floor against the others within `same_level_max_dz` of it, and every pair at the end of a
bag. The relative pose comes in the plane from the odometry (each floor's anchor: where the odometry entered it) and in height
from the floor manager's level altitudes (`SlamSystem::floor_altitude()`, the `altitude_m` that `fuse` reads): the
odometry frame misses the height of an elevator or of a change while lost, and with it the two identical floors of
the simulated elevator (S05, 2.9 m apart by the barometer) were reported 0.05 m apart. The clouds are copied
in the node's thread and registered in a background one, so the map does not change (keyframes identical with and
without it on `prueba_03`); a candidate is a warning in the log, reported once, and nothing is applied. On `prueba_03`
it reported the same three pairs as the fusion, each about two seconds after the transition to its later floor ended.

## ADR-0045 · Three level modes: floors, single, planar

Measured on the PAL Tiago corridor (101 m, against the LiDAR map in 3D, whose own height wanders by 0.18 m): the
camera with wheel odometry and IMU went from 1.10 to 0.75 m in xy and from 0.43 to 0.12 m in z; the LiDAR profile
keeps its xy trajectory to the centimetre and becomes flat. `prueba_03` in the default mode is unchanged (keyframes
identical). Tests: `Rules.LevelModes`, `Scenario.PlanarKeepsTheBaseOnOnePlane` (S02 on a ground robot: every
keyframe within 3 cm of the plane and 1 degree of level, the scenario's criteria met).

## ADR-0058 · The IMU's heading on a ground robot comes from its accelerations; its gravity bounds the LiDAR

- **Evidence.** On the Summit XL bags (an IMU whose TF has it turned half around) the false floor of `prueba_03`
  disappears (3 floors instead of 4) and the ramps of both bags come within 0.1-0.4 m of the climb given by the wheel
  speed times the IMU's pitch; once decided, the heading stays within about 10 deg of its final value. A 2 deg bound
  left a spurious step; 1 and 0.5 deg do not.

## ADR-0059 · Elevator rides the IMU measures while the odometry is lost, or still in the cabin

- **Evidence** (offline, Elevator-VIGS: 16 real sequences with measured rises or round trips and 16 simulated ones
  with exact ground truth, CC BY-NC 4.0, not redistributed; against `aad8e44`). Every real sequence comes closer to
  its truth: one-way rises within 0.06-0.9 m, round trips closing within 0.07-2.6 m (3.2-13.9 m before). The simulated
  rides are measured (per-floor ATE 0.07-0.39 m, up to 23 m before). KITTI and the OAK bags are unchanged; of the four
  Summit ramps, which move by up to 0.4 m with the tracker turn, two come closer to the wheels-and-IMU estimate, one
  moves away and one is unchanged.

## ADR-0060 · In a confined space the rotation is the gyroscope's

- **Evidence** (offline, Elevator-VIGS, against `9fcde3d`). On the real sequences whose arrival floor was turned by
  11-162 deg against the one left, it is now within 0-13 deg (but one, whose ground truth itself drifts in the cabin),
  and the per-floor ATE is lower where it was worst (up to 17.8 -> 1.0 m). Floor changes: 3 sequences closer, 28 the
  same, 1 worse (see Limits). Bags without a confined space (KITTI, the Summit and Tiago bags, the OAK bags, the
  simulated walks) give identical maps; the scenarios with an elevator (S11, S15) change by less than a millimetre.

- **Limits.** A confined scan does not always mean an unobserved vertical: a rig laid on the floor gives confined
  scans while its lift is visible, and the IMU can take that lift for a short ride (one sequence, a false floor of
  1.5 m). Telling them apart by the agreement of the odometry's vertical motion with the IMU's fails on glass lifts,
  whose scans see out. The gyroscope's residual heading drift accumulates on long rides (2-3 deg a minute in
  simulation); estimating it more finely (a line over the window, the bias at rest) did not hold on real data. The
  3 m range is checked on a few platforms only; the exit guard (10 deg, 10 s) and the restart out of the cabin rest on
  few cases and are the least validated parameters.

## ADR-0061 · A degenerate LiDAR registration moves no further than a physical acceleration allows

- **Evidence** (seeds 1001-1020, against `c7eaa80`). S15 passes on 20 of 20 seeds (16 before; its failures, like the 3
  of `3fe1a90`, share one signature, and the five looked into were that slide); S11 20 of 20 (19), its fused error
  unchanged on average (0.069 m) and lower at worst (0.101 -> 0.092 m); every other scenario identical. 10 and 20
  m/s^2 also fix S15, but leave a seed of S11 just over its 0.10 m threshold. KITTI 0027, the Summit bags prueba_00
  and prueba_03 and the Tiago bag: identical maps. Elevator-VIGS: 19 of 32 sequences change, through a few bounded
  scans each (0.3-0.7 m, mostly in cabins), and their effect downstream goes both ways: floor changes 1 closer
  (Residential3, 3.4 -> 1.7 m), 29 the same, 2 further (Station3 2.2 -> 2.6 m; simulated Mall-M, 0.25 -> 1.3 m, an
  extra floor on its last ramp); the arrival floor's heading better on 4 sequences (Station2 13 -> 1 deg) and worse on
  3 (Station3 5.5 -> 13.6 deg).

## ADR-0064 · The map keeps the building as the odometry left it

A map held every floor in its own frame and, of their placement, only each floor's height: the building the live
view shows at the end of a run (every floor where the odometry left it) could not be rebuilt from the saved map, and
the only whole cloud was `strataslam fuse`'s. Fusing with the defaults at save time was considered and set aside: it
is not always better than the odometry (the Elevator-VIGS map: floor 1 at 15.93 m in the live view, 14.51 m fused,
no ground truth to tell which), and a floor no constraint links it left at the origin, on top of floor 0, which would
read as the building.

## ADR-0066 · A planar laser scanner (`lidar.type: 2d`)

Many ground robots carry a planar laser scanner and no 3D LiDAR (a Tiago's base laser, a Kobuki's RPLidar), and
v1 refused `type: 2d`: such a robot was mapped by its camera alone. On the Tiago's `slam_test` (137 s, 30 m around a
room with tables, 5.4 turns, `/scan` 190 deg at 10 Hz) the camera's map is worse than the odometry it is given
(PAL's own laser odometry in `odom -> base_footprint`): its walls come out doubled, 0.3 deg of noise per keyframe.

- **Sampling of an indoor map.** Voxels of 5 cm (the scanner's own spacing at a few metres; 0.4 m for a 3D LiDAR),
  correspondences within 0.5 m, a local map within twice the range. A sweep facing an obstacle at arm's length keeps
  some 60 cells: the minimum to track is 30 (100 for a 3D LiDAR). With 100, `slam_test` lost 13 sweeps at 77 s while
  the robot turned 16 deg, and the registration that followed converged 12 deg wrong.

- **Loop closures.** A camera's candidates are verified and refined by the scans (`auto`), their guess put in the
  scan's plane first: the camera's estimate has centimetres and tenths of a degree out of it, which the registration
  would hold and the graph's consistency check refused (the right loop of `slam_test`, fitness 0.99, was refused
  until then). Without a camera, Scan Context on the sweeps (`lidar`).

- **Result** (`slam_test`, one thread; no ground truth: the consistency of the walls, cells of 5 cm the sweeps
  occupy placed by each trajectory, fewer is sharper): camera only 15137, PAL's laser odometry 9133, scan and camera
  8623 (1 loop), scan alone 8659 (19 loops). The camera-only and 3D LiDAR runs are unchanged to the bit
  (`tiago_camera_only` on `slam_test`, `tiago_lidar_camera` on `pasillo_Tiago`).

## ADR-0067 · An occupancy grid per floor for navigation (`strataslam export --format grid`)

- **Free space: the rays from the sensor, in layers.** A ray goes from the sensor (its position in the base frame is
  in the floor's metadata, ADR-0068) to its point, and clears at each step the layer of 0.1 m it is at: the scan
  passing under a table at 0.3 m and the camera's rays passing over it to the wall do not clear the table top the
  camera saw (with one layer for the whole band, `slam_test`'s tables came out free). Rays to points outside the band
  clear the layers they cross. A cell counts once per keyframe; one that a keyframe saw as an obstacle is not also
  free for it (rays grazing a wall cross its other cells). In each layer a cell is as dark as the fraction of its
  observations that hit it (a person who walked by leaves it free); the cell is the darkest of its layers, unknown
  where none was observed. A map written before the sensors' positions has its rays start at the base, horizontal at
  each point's height: right for a planar scanner, an approximation for a 3D sensor.

- **Result.** `slam_test` with the scanner alone: 383 x 340 cells of 5 cm in 0.5 s, the walls and the legs of the
  tables; with the camera's depth (ADR-0068) the table tops too, in 4.7 s; `pasillo_Tiago` (3D LiDAR and camera):
  corridors and doorways. Not loaded in nav2 in these tests.

## ADR-0068 · A planar scanner with a camera maps in 3D; a camera's map has its colours

With a planar scanner (ADR-0066) the scan tracks and the camera only proposed loop closures: the map was the scan's
slice at 9 cm, the camera's depth was thrown away, and `colorize_cloud` coloured the few slice points the camera saw.
With camera odometry `colorize_cloud` did nothing at all: the map had no colour. On `slam_test` the camera's depth
placed by the scan's poses is the room in 3D with straight walls, where the camera's own poses fan them out (an
offline composition first, to check that it was worth it).

- **Decision: a second cloud per keyframe.** With a planar scanner and a camera, each keyframe keeps, beside its
  scan, the camera's depth (every 8th pixel, as a camera keyframe's cloud) in its base frame and with its pixels'
  colours: `depth_clouds/<id>.pcd`, an optional folder of the map. The scan stays the keyframe's cloud for the loop
  verification and Scan Context; the floor and global clouds, the live view and the grid take both. Nothing in the
  tracking or the graph changes: the keyframes and edges of `slam_test` are the same to the bit with it.

- **The image nearest in time, moved to it.** The camera's stamps can run ahead of the scanner's (100 ms on the
  TIAGo): the newest image was within 60 ms of a sweep for 8 % of the keyframes. The frames of the last half second
  are kept and the nearest one within 150 ms is taken (175 of 196 keyframes); the keyframe's base is moved to its
  time along the motion of the last scan interval (at 0.5 rad/s, 50 ms is 1.4 deg, 12 cm on a wall 5 m away). The
  loop candidates keep their pairing (the newest image within 60 ms), so that the 3D LiDAR mode does not change.
  Composed offline, the walls are sharpest with the camera's stamps 50 ms earlier, 3 % fewer cells than without:
  a profile option for a camera-to-scanner time offset was left for a case that needs it.

## ADR-0069 · The camera's colours: from the images around, and in the live view

With a 3D LiDAR and a camera the saved map was coloured, but only the points inside the camera's field of view at
each keyframe's own instant (31 % of `pasillo_Tiago`'s cloud), and the live view never showed colours: the node
published the floor cloud as x y z, and the viewer coloured it by floor or by height. It read as `colorize_cloud`
doing nothing.

- **Result.** The keyframes and edges of `slam_test` (camera only, scanner and camera) and `pasillo_Tiago` (3D LiDAR
  and camera) are the same to the bit. `pasillo_Tiago`'s coloured share went from 31.4 % to 33.6 % only: its camera
  depth has 20 % valid pixels in the corridor, and the LiDAR's points and the camera's depth disagree by 0.6 m
  (median) even with each keyframe's own image, whatever the time offset, so that the surface test turns most views
  down. That is the bag's camera-LiDAR alignment (the head camera's extrinsic or its depth registration), which the
  test is there to catch; a rule without it would have spread wrong colours. On `slam_test` with the scanner 97 % of
  the cloud is coloured (the camera's depth carries its own colours), and the live view received it.

- **Its cost, in the profile.** The images of the other keyframes are those already kept for colouring at save time
  (a whole RGB-D frame per keyframe, about 2 MB at 640x480), and trying them takes time at save. Two options trade
  colour for resources, never the geometry: `fusion.colorize_views` (8; 0: each keyframe's own image only) and
  `fusion.colorize_image_scale` (1.0; 0.5, 0.333, 0.25: the kept images decimated, the intrinsics to match; a
  keyframe's own colours always come from its full image). `pasillo_Tiago`, one thread, the same trajectory in all:

  | Setting | Run (s) | Peak memory | Coloured |
  | --- | --- | --- | --- |
  | `colorize_views: 8`, `colorize_image_scale: 1.0` (default) | 131 | 1.18 GB | 33.6 % |
  | `colorize_views: 8`, `colorize_image_scale: 0.5` | 127 | 0.55 GB | 33.6 % |
  | `colorize_views: 0` (no images kept) | 108 | 0.34 GB | 31.4 % |

  The defaults keep the colours as they were; at 0.5 this bag loses no colour for half the memory, and a long run
  is where it matters (the images grow with the keyframes).

## ADR-0070 · A ground robot rides an elevator standing still; its IMU bounds the size of a tilt before its heading

A Summit XL with a 3D LiDAR and an IMU rode an elevator one floor up, drove around and rode back down
(`summit_20261110_150200_ascensor`, 262 s, no barometer). With `imu.floor_changes: false`, as its profile had it
(ADR-0032), nothing measured the rides: the LiDAR odometry was lost in the cabin, the session after it relocalized
on floor 0, whose elevator lobby looks the same, and the floor reached was mapped into floor 0. With
`floor_changes: true` the IMU measured both rides (+3.66 and -3.59 m: the cabin's pushes and brakes stand out of a
still robot's 0.04 m/s^2 of noise), but `prueba_03` gained a false 3.4 m elevator and the two ramps of each `prueba_*`
bag merged into one. Three rules for `robot.platform: ground` (`FloorManagerConfig::ground_platform`), and one for
its LiDAR:

- **A cabin carries a ground robot standing still.** The IMU opens a ride, or takes over a transition the odometry
  opened, only while the base has not travelled 0.3 m in the last 2 s (or the odometry is lost). A ride that has not
  braked when the odometry has driven 3 m (deeper than a cabin) was none: it goes back to the odometry. On
  `prueba_03` the base's vibration held the 1 s mean at -0.1 to -0.35 m/s^2 for 27 s while it drove 24 m. The
  travel counted is out of confined spaces: in a cabin a degenerate registration slides while the robot stands
  (with the gyroscope holding its rotation there, ADR-0060, the Summit XL's odometry tracked the cabin and slid 1 m
  during a ride, which started the ride late and measured 2.7 m of 3.7).

- **The LiDAR's tilt, bounded in size.** The IMU's gravity bounds the LiDAR's roll and pitch once the IMU's heading
  is known (ADR-0058). This bag is too short to show it (the accelerometer explained a third of the base's
  acceleration, half is needed), and out of the cabin the odometry took 7 deg of pitch on the level floor: a 2.7 m
  ramp in 55 s and a third, false floor. The size of the IMU's tilt (its angle to the base's z axis) does not depend
  on that heading: until the heading is learned, the registration's tilt is kept within it plus
  `max_tilt_error_deg` (1 deg), in the direction the registration has it (`SensorFrame::up_tilt_only`).

- **Result** (offline, one thread, Summit profile with `floor_changes: true`): the elevator bag has its two rides and
  no other transition (floors 0, 1 at +3.66 m, back on 0); `prueba_00` +2.71 and +1.62 m (+2.49 and +1.71 before;
  the wheel speed times the IMU's pitch gives about +3.0 and +1.65); `prueba_03` -1.24 and -2.84 m (-1.18 and -3.02
  before; about -1.3 and -3.0); both `prueba_*` the same with `floor_changes: false`. `slam_test` with the Tiago's camera and with
  its scanner and camera: keyframes and edges the same to the bit; the simulator's scenarios unchanged (none is a
  ground robot).

- **The floors' placement.** Floor 1 lies on floor 0 only as the ride's transition places it: no structure aligns
  stacked floors (ADR-0031), and this building's are alike. Its walls lie up to 3 m or about 10 deg off floor 0's.
  Against the gyroscope's heading the ride adds 2 deg; the rest comes on floor 1, driven once without a loop: the
  LiDAR odometry miscounts a fast turn in place (1 rad/s) by about 5 deg, with either sign from run to run, and
  ends there 10 to 17 deg off. Turning the restarts in the cabin by the gyroscope's turn about the vertical (which
  the IMU's unknown heading does not change) moved that 2 deg by as much the other way and was not kept. The robot's
  wheels, as the LiDAR's prior, bring floor 1 onto floor 0 (ADR-0071).

- **Limits.** The heading learned from the accelerations stays fragile: on `prueba_03`, the run's slightly different
  odometry left it undecided until the second ramp, where the gravity taken out with the odometry's pitch made it
  117 deg instead of about 175 (decided near the end of the bag, no effect on its floors). Leaving the windows on a
  slope out fixed `prueba_03` and kept `prueba_00` from ever deciding it, so it was not done: open work. The ground
  rules rest on one robot's bags; a robot that drives in a cabin, or one lost while driving, is not covered.

## ADR-0071 · The wheel odometry as the LiDAR's motion prior, when the profile says so

`external_odometry` was the camera tracking's prior only (ADR-0043): with LiDAR odometry it was ignored, on the
ground that a LiDAR does not lose the motion. The Summit XL's elevator bag (ADR-0070) shows where it does: lost in
the cabin (sessions opened and relocalized), out of it with a tilted attitude, and on its fast turns in place
(1 rad/s) off by about 5 deg each time; floor 1, driven once without a loop, ended 10 to 17 deg and up to 3 m off
the floor below it. Its wheels knew: 0 m/s and 0 deg in the cabin, the gyroscope's turn within a degree.

- **Result** (offline, one thread). Summit XL elevator bag with `/robotnik_base_control/odom` and `prior: true`: no
  tracking loss and no session opened (there were twelve, then four with the wheels before a local map was carried),
  the same rides (+3.67 and -3.59 m), and floor 1's walls within 15 cm of floor 0's for 68 % of their points (38 %
  without the wheels; beyond 12 m of the elevator the median offset 0.25 m, 2.09 before). `prueba_00` +2.82 and
  +1.61 m (+2.71 and +1.62 without; about +3.0 and +1.65 by the wheel speed and the IMU's pitch), `prueba_03` -1.21
  and -2.84 m (-1.24 and -2.84). The simulated Kobuki (Gazebo, 42 m route, ground truth), whose simulated wheels
  slip on turns (6.3 m off the start at the end of a closed route): the scan alone 0.003 m ATE, with those wheels as
  its prior 0.003 m (and with a real odometry's errors added, 0.003 m): the veto leaves a well-registered scan alone.
  `slam_test` with the Tiago's camera (its odometry `auto`) and with its scanner and camera: keyframes and edges the
  same to the bit.

## ADR-0072 · The accelerometer's offset, measured against the floors; a sensor picked up from a table

The portable rig (a RoboSense Helios on a mast with an OAK-D Lite in front, hand-held, `portable_20261110_153139`:
picked up from a table, floor 0, stairs up, floor 1, other stairs down to a part of floor 0 already mapped, back to
the table) came out as three floors: the start on the table, a floor 1 4.9 m up and floor 0 again as a third floor
2 m up, with no loop closure.

- **The accelerometer's offset.** Each floor rose about a metre: 2.5 cm per metre walked, in every direction, with
  or without the camera. On the table the IMU's up was 1.73 deg (mostly pitch) from the floor's normal by the LiDAR,
  and along the walks the difference stayed at that, the floor below 1.50 m all along: the floors are level, the
  IMU's gravity is not. A BMI270 is specified to +-20 mg of offset: 0.3 m/s^2 is 1.75 deg, and since the IMU bounds
  the LiDAR's roll and pitch (ADR-0058; the start is levelled by it), every metre walked climbs tan(1.75 deg) = 3 cm.
  Without the IMU the floors rose too (the start's attitude is the sensor's, and nothing levels it), so the IMU is
  right to bound the attitude; it needs its offset. `imu.accel_bias: [x, y, z]` (m/s^2, the IMU's own frame) is
  subtracted from every sample before anything reads it. Estimating it online was tried: the IMU's specific force
  against the gravity turned by the gyroscope over 5-40 s windows, which separates an offset fixed in the body from
  gravity fixed in the world as the body turns, gave the lateral component wrong by 0.15-0.25 m/s^2 (a walk's
  centripetal accelerations in the turns), and an offset learned after the start would need the map re-levelled. So
  the node measures it and says so, and the profile applies it: once a second, the accelerometer's mean over the last
  2 s against the normal of the floor below the LiDAR (the gravity tracker's up turns an offset round with the
  gyroscope at each turn), both in the base frame; over a minute of scans at all headings (a sloping floor turns with
  the heading, an offset does not) the median is said in the log, with the `accel_bias` it asks for, or that the IMU
  agrees. It applies nothing: a floor that is not level, or a LiDAR mounted off its TF, would read the same. On
  Elevator-VIGS it reads 0.5-1.5 deg on the real rigs (Station1-3 1.2-1.5) and agreement on most simulated ones.
  Tests: `AnAccelerometerOffsetTiltsTheStartAndItsCalibrationLevelsIt`,
  `TheAccelerometerOffsetIsMeasuredAgainstTheFloorAndSaid`, `TheAccelerometerBiasIsThreeNumbersInMetresPerSecondSquared`.

- **Picked up from a table (tried, reverted).** Lifted 0.47 m (the floor 1.03 m under the LiDAR on the table, 1.50 m
  in the hand), the rig opened a transition that stayed open until the stairs, 120 s later. The keyframes of floor
  0's walk still end on floor 0 when the climb closes (they are under half its height, ADR-0025), but the walk is
  out of the map and of the loop closures meanwhile, and floor 1 is measured from the table. A plateau under 1 m,
  lived on 20 s and 10 m by the odometry's calm (a carried IMU never calms) and through 2 s flickers, closed such a
  transition on its floor. On Elevator-VIGS it closed transitions the odometry's drift had opened, so the rides that
  followed started on the floor instead of being taken over by the IMU in the open transition: Factory-M 0.69 m ATE
  became 1.78, Campus1's rise error 0.08 m 0.50, Office3 2.40 m 3.43. Restricting it to a step (the height kept
  since the first 3 s) and keeping it out of a ride the IMU had taken left Factory-H 1.13 m at 1.71, so it was
  removed. With the offset calibrated, floor 1's half metre from the table no longer keeps the return from floor 0
  (ADR-0073).

- **Result** (offline, one thread). The portable rig with `accel_bias: [-0.038, -0.010, -0.293]` (its rest on the
  table against the floor; the node's estimate over the run, uncalibrated, was [-0.016, 0.000, -0.305] and 1.8 deg,
  calibrated it says 0.3 deg): floor 0 walked level (0.49-0.69 m), stairs +3.51 m (with the 0.5 m lift), stairs down
  -3.66 m back to floor 0: two floors. The Summit XL's bags and Elevator-VIGS (no `accel_bias` in their profiles)
  are unchanged. Core 248 tests, simulator 50, node 51.

- **Limits.** The offset is said, not applied (ADR-0074 applies it). A hand-held sensor's transition closes only once the IMU calms (the
  person stands) or after `max_transition_s` (ADR-0076 tells a lift from a floor change): the portable rig's walks are in the map, but out of its loop closures,
  until then (no loop closure on its return to floor 0), and in the live view they are a transition's (Elevator-VIGS
  Office4: lifted 1.2 m off the ground, put down at the control point and lifted again, 50 s before the ride).
  Closing it when the sensor rests (5 s calm, odometry and IMU, under 0.5 m travelled, under 1 m from where it
  started) was tried too: Office4 closed at its control point, but the next storey was then placed from the ground
  and the rises measured worse (Campus1 0.08 m error to 1.13, Residential3 0.86 to 2.08, Office4 0.01 to 0.12), so it
  was removed.

## ADR-0073 · A calibrated IMU's gravity on every keyframe; a level near an existing one is decided by the place

Two defects of the portable rig's map (ADR-0072) once its accelerometer was calibrated.

- **A floor bent by the graph.** Floor 0 sank from +0.8 m at the table to -1.5 m 40 m away (3 deg), while the
  odometry had it level, and the climb to floor 1 began with a 2.25 m jump. Its graph held a cycle that did not
  close in height by 0.7 m (the two staircases): the odometry out, the bridge from the foot of the first stairs to
  the return (42 m through floor 1; 0.2 rad and 1 m sigmas) and the loop at the table. The cheapest way to close it
  was to tilt the chain: a systematic bend over 220 odometry edges costs almost nothing, and 3 deg over the bridge's
  42 m lever is 2.2 m. Nothing in the graph held the attitude: a keyframe got the IMU's gravity only quasi-static
  (`quasi_static_up`), which a walk never is (0 % of the rig's walking keyframes, 96 % on the table). Holding the
  bridge's roll and pitch (0.035 rad) did not stop it: the chain behind it bent instead. With a calibrated
  accelerometer (`imu.accel_bias` given) a keyframe in motion now takes the accelerometer's mean over the last 2 s as
  its up, with `moving_gravity_sigma` (0.05 rad, against 0.02 at rest); not in a ride the IMU measures, nor on a
  ground robot before its IMU's heading is learned. Not the gravity tracker's up: with an offset it turns the offset
  round with the gyroscope at each turn and brings it back over its time constant, a heading-dependent tilt. And
  not with an uncalibrated accelerometer: on Elevator-VIGS (offsets of 0.5-1.5 deg) the prior tilted every floor by
  its offset, where the frontend's 1 deg bound leaves the LiDAR room to find the level (the tracker's up: Campus1's
  rise error 0.27 m became 0.74, Station1 0.49 0.79, Mall-M's ATE 0.62 1.03; the accelerometer's mean: Campus1 0.99,
  Factory-M 0.69 1.26). Floor 0 stays level (0.49-0.69 m) and the jump is gone.

- **A floor reached again opened a level.** Up one staircase and down another, the arrival can be farther from the
  level it left than the 0.6 m tolerance without a height prior (the portable rig: 0.70 m, its staircases measured
  that far apart by the odometry); the node reported it as the same level (ADR-0031) but applied nothing. Widening
  the tolerance by the stairs' height (an uncertainty of 10 % of each climb, as ADR-0059 gives a ride the IMU
  measures) was rejected: it accumulates level after level (two storeys apart in a tall building) and would merge a
  mezzanine within a metre of a floor. The height now decides in three bands: within the tolerance it is that level;
  a whole level's change or more (`min_vertical_change`, or half the prior) away it is never that level (two
  identical floors stacked are a storey apart); in between, the manager opens the new level but flags the near one
  (`FloorEvent::near_level`), and the pipeline looks for the place: the last keyframes of the transition against
  that level's (scan context and the LiDAR registration, or BoW and PnP), accepted only if the registration itself
  puts them within the tolerance of its keyframe in height. That height is measured against the structure, not
  through the odometry's stairs, so a mezzanine looking down onto the floor below registers a metre or more above it
  and stays a level (`prueba_03`'s, 1.21 m under floor 0). Accepted, `FloorManager::revise_arrival` withdraws the
  new level and the transition ends on the old one; no factor joins two floors. With the portable rig's lift still
  in floor 1 the return falls within the tolerance (-0.15 m); measured from the hand it is the band's case ("floor 0
  reached again: its place is seen -0.13 m from it (the stairs measured -0.70 m)"). Test:
  `AFloorReachedAgainByOtherStairsIsFlaggedNearItAndCanBeRevised`.

- **Result** (offline, one thread, against `ec705b1`; ADR-0070 to ADR-0072 included). Elevator-VIGS with the paper's
  protocol (`paper/experiments/elevator_vigs_batch.py`): the 32 sequences identical to the published results. The
  Summit XL's `prueba_00`, `prueba_03` and elevator bag unchanged; the portable rig, calibrated, two floors and floor
  0 level. Core 248 tests, simulator 50, node 51.

## ADR-0074 · The accelerometer's offset measured against the floors is applied by default

The worst round trips of Elevator-VIGS (Campus6 4.39 m, Office3 2.40, Station3 2.16, Campus4 2.09, Campus5 1.83)
were examined against the rig's own LIO (`trajectory.tum`, level within a floor, though it drifts in the cabins).
Their "ramps" (a third level 2 m under the floor returned to) were not ramps: the odometry's height drifted 1.5-2.5 %
of the distance walked while the LIO stayed level. That is the IMU's gravity 0.5-1.4 deg off, which the node already
measured (ADR-0072: "its gravity is 0.7 deg from the floors the LiDAR sees ... set imu.accel_bias") and only said; the
frontend's roll and pitch are bounded by it, so every metre walked climbs or sinks, at the 2.5 % that the floor manager
takes for a gentle ramp (`calm_slope_long`). Once a transition opens (0.3 m) its keyframes are in no graph, so no
loop closure corrects it.

- **Decision.** `imu.accel_bias` is `auto` by default: the offset measured against the floors (the IMU's mean up
  against the LiDAR's ground plane, once a second, median over 60 scans at headings all round) is applied from then
  on, and said in the log with the list to set so that the next run has it from the start. The objection of ADR-0072
  does not hold: a sloping floor is fixed in the world and turns with the heading, so over headings all round it
  cancels and cannot read as an offset; a LiDAR mounted off its TF does read as one, and then levelling the IMU on
  the LiDAR's floors is still what keeps the floors level in the map (unapplied, the map climbs as it does now).
  Beyond 3 deg it is no accelerometer's offset (an OAK-D Lite's BMI270: 1.8) but a TF to fix: only said. What is
  already held moves with it: the samples of the last seconds and the gravity tracker's up (`GravityTracker::shift_up`),
  which would otherwise take three time constants (30 s). With the offset known, ADR-0073's gravity on every keyframe
  applies from then on. `accel_bias: false` keeps ADR-0072's behaviour (only said); a list is the calibration.

- **Tried and reverted first.** (1) A gate on loop closures that tilt two keyframes against gravity: 30 of 132 LiDAR
  loops on the real sequences were 3-14 deg off in tilt against the LIO, and the worst (10-14 deg, Campus6, Office3,
  Residential2/3) pass the Mahalanobis check, the odometry chain being loose in rotation, and tilt the floor behind
  them (Campus6's floor 1 by 11 deg, sinking 4.3 m). The loop's tilt against the two keyframes' odometry up (bounded
  by the IMU) tracks the LIO's (correlation 0.81), but the simulator's IMU errs 2-5 deg on walks: at 3 deg it refused
  right loops (Factory-M 0.69 -> 2.12 m ATE), at 6 deg the drift above made Residential3's false ramps fall elsewhere
  (0.86 -> 3.36). (2) Handing the floor graph's height corrections to the manager: the ramp opens before a loop
  corrects anything. Both measured with the paper's protocol, both worse in sum.

- **A level reached again at the end of the run.** With the transition decided by `resolve_at_end` and its arrival
  revised to a level seen again (ADR-0073), the climb's keyframes went to the new level the manager had withdrawn,
  and the transition was not recorded: `on_floor_event` revised its own copy of the event. It now returns the event
  as decided. Elevator-VIGS Campus4: the return by stairs is on floor 0 and recorded (two levels, not three).

- **Result** (offline, one thread, against ADR-0073). Elevator-VIGS with the paper's protocol: the offset measured in
  12 of the 16 real sequences (0.5-1.5 deg; the other four never see the floor at all headings, and are unchanged);
  the sum of the 16 real errors 22.18 -> 17.53 m (11 better: Office3 2.40 -> 0.38, Campus5 1.83 -> 1.26, Campus4
  2.09 -> 1.60 with 2 levels, Station3 2.16 -> 1.66, Station2 1.04 -> 0.72, Campus6 4.39 -> 3.64; Residential3 0.86
  -> 0.59 with 3 levels, not 4), the sum of the 16 simulated ATEs 7.16 -> 6.54 m (Mall-H 0.63 -> 0.26, Office2-Walk
  0.83 -> 0.41). Worse: Campus1 0.08 -> 0.61 (its ride is measured 1.0 m short, 12.65 for 13.65, and the floor's
  climb used to make it up),
  Factory-Walk 0.50 -> 0.69 (the simulator's IMU), Office4 0.01 -> 0.07. The paper's Table I (run_seeds 1001-1020)
  identical. Summit XL: `prueba_00`'s mezzanine 1.61 -> 1.04 m, `prueba_03` the same, which measures the same
  building's mezzanine at 1.21 m and the whole climb at 4.05 (`prueba_00` now 3.86, was 4.43); the elevator bag, the
  portable rig (calibrated in its profile), the Tiago and OAK bags (no 3D LiDAR) unchanged. Tests:
  `ImuMount.TheAccelerometerOffsetMeasuredAgainstTheFloorIsAppliedByDefault` (1.6 deg of offset: 0.59 deg left in the
  odometry without it, 0.07 with it).

## ADR-0075 · `floor_<k> -> odom` carries the graph's correction

The node published `floor_<k> -> odom` as the floor's anchor: where the odometry was when the floor was opened, fixed
from then on. The loop closures corrected the floor's graph but never reached the TF, so everything that draws the robot
through it (the live view, RViz, a navigation stack) showed it off the optimized map by the drift corrected so far. On
the Summit's elevator bag the robot stood 0.5 m off on floor 0 before the ride and 4.5 m off after it, while 24 loop
closures had put the keyframes right; in the live view it looked as if the robot did not move with the loops.

**Decision.** As `map -> odom` in slam_toolbox, Cartographer or RTAB-Map (REP-105), `floor_<k> -> odom` is the graph's
correction of the odometry: the heading and position that take the odometry's pose of the floor's latest keyframe to
its optimized pose (`SlamSystem::floor_from_odom()`). It changes with every loop closure. Level: the keyframes' own roll
and pitch differ between the two (a robot on a ramp), and in the correction they tilted the whole odometry frame about
the keyframe (3.5 deg on the Summit's prueba_03, metres of height for a robot 40 m from the odometry's origin). The
anchor (`floor_anchor_from_odom()`) stays for the relative placement of two floors in the node's same-level check.
The map itself does not change: the TF is only published.

`map -> floor_<k>` places each floor once, when it appears: the first floor is `map`, and any other goes where the floor
the robot came from has the robot then, through that floor's correction at the departure and the odometry across the
transition (`map -> floor_from -> odom` of that moment times the new floor's anchor). Placed by the anchors, the floors
carried the odometry's drift since the start against the corrected map, and the robot's height jumped by it where the
floor changed: on prueba_03 1.44 m and 0.66 m with the tilt, 0.35 m and 0.65 m without it, none with this placement
(the floors at -1.00 m and -4.24 m, the floor manager's levels -1.21 m and -4.05 m). A floor reached again keeps its
placement: the jump there is the drift the floor's loop closures correct (Elevator-VIGS Office4: 2.1 m on the stairs
back to floor 0, whose lower half joined floor 0 and was corrected, the upper half drawn as the odometry left it).

The live view drew everything in the odometry frame, each floor moved with its `floor_<k> -> odom`: with the
correction in it, each floor would sit where the odometry was on its last visit, and the odometry's drift between
visits came between the floors (on the Summit's bag 11 deg and 4.6 m, gathered over the two rides, turned floor 0
against floor 1). It draws in `map` instead, as the TF tree has it: each floor with `map -> floor_<k>` (the anchors:
the floors keep their placement against each other) and the robot and the sensors through `map -> floor_<k> -> odom`
(the correction: the robot on the optimized map). Without `map` (`output.publish_tf: false`) it places each floor as
the node does, from the floor the robot came from and the new floor's first `floor_<k> -> odom` (its anchor).

**Result.** The Summit's elevator bag: the robot within 0.01 m of its latest optimized keyframe all along (4.56 m at
most before), the same map (346 keyframes, 24 loop closures), the floors as before in the live view. The saved maps of
the three bags (prueba_03, the elevator, Office4) are byte for byte the same.

## ADR-0076 · A hand-held rig picked up or put down is no floor change

A hand-held rig is picked up from a table or the floor and put down again: the portable rig at its start (0.5 m off a
table), the Elevator-VIGS rigs at each control point (1.1-1.25 m off the floor). The odometry measures the height and
the floor manager opened a transition on it, which a carried IMU, jolted by the steps, never let calm down: the
portable rig's walk on floor 0 stayed 120 s in a transition (out of the map's loop closures, and in the live view), and
an Elevator-VIGS rig's elevator ride was measured inside it. ADR-0072 tried closing such transitions by their plateau
and by rest and reverted both.

**The signal.** The LiDAR sees the floor under the rig. Picked up or put down, the sensor's height changes and the
floor's does not; on stairs or a ramp the floor goes with the sensor (or, in a stairwell, jumps to another flight); in
a cabin the odometry sees no vertical motion at all. Office4 off-line: picked up 0.94 m in 0.6 s, the floor under it
0.07 m apart; six lifts of 1.11-1.23 m, none on its 15 m of stairs.

- *Detection* (`SlamSystem::detect_lift`, hand-held platforms with a LiDAR). The floor under the LiDAR: the lowest dense
  horizontal layer of returns within 2.5 m around and at least 0.2 m below it, past `min_range`. Triggered strictly:
  within 0.8 s the sensor moved 0.3 m or more up or down, at least twice as much as across, the floor within 0.10 m
  (stairs go at 0.2-0.3 m/s and mostly across; a lift at 1-1.5 m/s). Then measured whole, from the rest before it
  (lowest or highest height in the 2 s before) to where the sensor settles (0.4 s within 6 cm), less what the floor
  under it moved, up to 0.4 m (a sensor put on the floor sees it at a grazing angle). Also in confined scans: a sensor
  on the floor sees only what is near (Residential3).

- *Effect* (`FloorManager::device_lifted`). The altitude is held (as for a rebased odometry); a transition the lift
  opened (since 3 s before its start: the IMU's window opens on its push) ends on its floor; in one open before it,
  the lift is taken out of its height. The IMU opens no ride for 2 s: a rig picked up in a cabin made its brake a 9 m
  ride (Residential1).

- *A carried rig's stairs end when its bearer walks on.* The transition's calm no longer waits for the IMU's when its
  1 s spread is the steps' (`kCabinSpread`), no ride's push begun and the odometry level: the portable rig's climb up
  and the one down had made one transition, floor 1 lost, once its start no longer kept a transition open.

- *A ride brakes as it pushed.* Braked now also means no more than 1/0.6 of the push: a cabin loses the speed it
  gained. Residential1, a rig handled in a standing cabin: 0.66 m/s pushed, 1.36 braked, a 2.1 m ride and a level;
  the rides measured 0.9-1.3.

**Result** (offline, one thread). Elevator-VIGS: the 16 real errors sum to 13.3 m instead of 17.5 m, no false level
(eleven better: Residential1 1.54 to 0.29 m, Campus4 1.60 to 0.53, Campus6 3.64 to 2.51, Station3 1.66 to 1.11); the 16
simulated ATEs are unchanged (6.54 m), Table I is identical. Five lose 0.05-0.52 m: Station1 0.41 to 0.93 (its last
floor misses a loop closure, 223-244, that left 0.55 m of drift), Station2 0.72 to 1.00, Residential2 0.95 to 1.20,
Office1 0.42 to 0.51, Office4 0.07 to 0.12: the floors open at other times, and with them the anchors and the loop
closures. The portable rig: the lift detected (0.45 m), the stairs 0->1 +3.00 m (+3.51 with the table's half metre),
floor 0 reached again by its place, two floors, five loop closures instead of four. The Summit XL's bags (a ground
robot) are unchanged.

Tried on the way: no lift taken out of a transition open before it (Residential3's false level went, Campus6, Station3
and Office3 lost what they had gained: 18.4 m in all), and the lift detection without confined scans (Residential3's
put-down unseen: a ramp and a level).

**Limits.** A rig whose floor is not visible (a camera alone, a LiDAR looking up) is not covered. The per-sequence
results move with the times the floors open; Table II changes (`paper/README.md`).

## ADR-0077 · A height sensor that falls silent is said, and sees no floor change

The portable rig, 2026-11-13: its camera and IMU (one device, the OAK-D Lite) stopped sending 20 s before an elevator
ride three floors down. Nothing said so, and the session lost in the cabin was kept on the floor it left, as a height
sensor that saw no change keeps it: a height sensor was one the profile declared, not one that sent.

**Result.** The scenarios (`docs/results.md`) and the Elevator-VIGS sequences are unchanged: their sensors never stop. The portable rig's bag says that its
IMU stopped; its session lost in the cabin is still relocalized, by the place, onto the identical lobby it left,
which is the ambiguity no sensor was left to resolve.

## CHANGELOG

### [Unreleased] · Added

- A hand-held rig picked up or put down (from a table, the floor) is told from a floor change by the floor the LiDAR
  sees under it staying, and opens no transition: the portable rig's walk on floor 0 was 120 s in a transition, and
  Elevator-VIGS rigs are put down at every control point. A carried rig's stairs end when its bearer walks on, and a ride
  the IMU detects must brake as it pushed. Elevator-VIGS: the 16 real errors sum to 13.3 m instead of 17.5 m, no false
  level, simulated sequences and Table I unchanged (ADR-0076).

- `imu.accel_bias: auto | false | [x, y, z]` (ADR-0072, ADR-0074): the accelerometer's offset in its own frame,
  subtracted from every sample. With a LiDAR the node compares the IMU's gravity with the floors it sees at all
  headings: an uncalibrated accelerometer tilts the map and every metre walked climbs (the portable rig's OAK-D Lite:
  1.8 deg, 3 cm per metre), which opened false ramps on Elevator-VIGS. `auto` (the default) applies the offset it
  measures, up to 3 deg, and says the list to set; `false` only says it. Known, the IMU's gravity also holds the roll
  and pitch of every keyframe in the graph (ADR-0073). Elevator-VIGS real sequences: the sum of the height errors 22.2
  -> 17.5 m.

- Same-level candidates while mapping: the node checks each floor against the others as `fuse` does
  (`same_level_candidate()`, ADR-0031) in a background thread and logs the pairs that could be one level; nothing
  is applied and the map is unchanged. On `prueba_03` it reports the same three pairs as the fusion. The height
  between two floors comes from the floor manager (`SlamSystem::floor_altitude()`), not from the odometry frame,
  which misses an elevator.

- `multifloor.mode: floors | single | planar` (ADR-0045). `planar` keeps a ground robot on one plane: no drift in
  height reaches the map (the Tiago corridor: 0.12 m in z, 0.75 m in xy with the camera, wheels and IMU).
  `enabled: false` still means `single`.

### [Unreleased] · Changed

- With an IMU, the LiDAR odometry keeps its roll and pitch within 1 deg of gravity (`max_tilt_error_deg` of the
  LiDAR frontend), as the visual one did: its pitch drift no longer turns a flat drive into a climb (ADR-0058).
  On a ground robot this waits until the IMU's heading is learned from the accelerations. With the Summit XL's IMU,
  `prueba_03` has 3 floors instead of 4, without the floor 2.2 m under floor 0.

### [Unreleased] · Fixed

- The robot's height jumped where it reached a new floor (1.44 m and 0.66 m on the Summit's prueba_03, in the live view
  as in RViz): the correction in `floor_<k> -> odom` carried the latest keyframe's roll and pitch (3.5 deg on a ramp),
  which tilted the whole odometry frame, and each new floor was placed in `map` by its anchor, with the odometry's
  drift since the start. The correction is level now (heading and position), and a new floor is placed where the floor
  the robot came from had it on its corrected map (ADR-0075). The saved maps do not change.

- The live view's path broke at an elevator: in the cabin the odometry stays at the floor it left and the ride's height
  comes at once with the next floor, which started a new piece of path. The pieces are joined where the floor changed,
  to the floors' optimized paths and the transitions' trail as drawn, nearest in time (the floor state and the
  odometry's jump do not arrive together: on the Summit the first pose on the new floor was still at the old height,
  on Elevator-VIGS Office4 the ride's 14.7 m came while the transition was open). Where a floor's path took over part
  of a transition's trail (stairs whose lower half joined the floor reached), the trail is joined to it at the cut:
  the step there is what that floor's loop closures corrected (Office4's stairs down, 2.1 m; prueba_03 at 211 s, 3.1 m,
  where floor 2's map came out tilted). Transitions are drawn in cyan and lost
  tracking in grey, each with its own name in the level line (they were white like the rest on the path, and both
  "transition / lost" in grey in the level line).

- The live view drew the floors in the odometry frame, each with its `floor_<k> -> odom`: since that TF carries the
  correction (ADR-0075), each floor sat where the odometry was on its last visit, and on the Summit's elevator bag
  floor 0 turned 11 deg against floor 1. It draws in `map` now: the floors with `map -> floor_<k>` (their anchors),
  the robot and the sensors through `map -> floor_<k> -> odom` (on the optimized map).

- The TF `floor_<k> -> odom` was the floor's fixed anchor: the loop closures corrected the map but never the TF, so the
  live view, RViz and a navigation stack showed the robot off the optimized map by the drift corrected so far (4.5 m
  after the ride on the Summit's elevator bag). It now carries the graph's correction at the floor's latest keyframe;
  `map -> floor_<k>` keeps the anchors (ADR-0075).

- A level reached again identified at the end of the run (ADR-0073) left the climb's keyframes on the level it had
  withdrawn, without recording the transition (ADR-0074; Elevator-VIGS Campus4).

- A floor bent by the graph and a floor reached again opening a level (ADR-0073). With a calibrated accelerometer
  (`imu.accel_bias`) every keyframe now carries the IMU's gravity (in motion, the accelerometer's 2 s mean, 0.05 rad),
  so a loop that does not close in height is no longer closed by tilting the floor (the portable rig's floor 0 sank
  2.3 m over 40 m). A new level nearer an existing one than a whole level's change is that level when its place is
  found there at the same height by the registration (a mezzanine registers a metre or more above the floor it
  overlooks and stays a level).

- After an elevator ride the floor reached was mapped turned against the one left (Elevator-VIGS: 29-162 deg on the
  real sequences that had it): the LiDAR odometry turns wrong in a cabin. In a confined space (95 % of the scan within
  3 m) the rotation is now the gyroscope's and the registration solves the translation only; the floor manager holds
  the odometry's height there (ADR-0060). Those floors are within 0-13 deg; maps without a cabin are identical. The
  gyroscope's record no longer loses up to 20 ms of turn at each scan.

- Elevator rides were lost when the odometry had opened a transition before them (its drift while walking, a jump as
  the doors closed) and was then lost in the cabin or saw it still: the IMU now takes such a ride, measures it from its
  onset to the cabin's stop, and leaves what came before on the floor it left (ADR-0059). On Elevator-VIGS the 16 real
  sequences come closer to their measured rises and round trips (Office4: up by elevator, down by the stairs, a loop
  closed with its start) and the simulated rides are measured (per-floor ATE 0.07-0.39 m, before up to 23 m). Stairs
  and steps the odometry tracks are not taken for rides (the IMU's spread), nor is a jolt or a lone brake: the ride
  whose gentle push a brake ended is found back in 60 s of history.

  - The start was never levelled: it was tried once, on the first frame, before the IMU had reached the pipeline
    (0.3 s in). When the first frame does not show the floor either, the start now waits for the IMU at rest over
    half a second, up to 2 s, and says so when it gives up. It does not wait when the floor is in view: a start that
    is already moving accelerates in a straight line, which the IMU cannot tell from a tilt (S06 walks off at
    0.8 m/s^2: 4.7 deg of pitch, a corridor climbed as a 2.3 m ramp). A ground robot's start is still levelled by the ground plane it stands on: until the accelerations show its
    heading, a TF with the IMU turned half around reads its tilt backwards (the Summit's `prueba_03` got a fourth
    floor that way).

## 2026-11-27: ADR and changelog text that named Elevator-VIGS or its scores

StrataSLAM `e3bde35`: these paragraphs of `docs/decisions.md` and `CHANGELOG.md` were rewritten so that each ADR
keeps the problem, the decision, its reasons and its limits, without the public dataset's per-sequence outcomes or
the scores that kept or reverted a variant. Verbatim, in their order there.

### docs/decisions.md: ADR-0059 · Elevator rides the IMU measures while the odometry is lost, or still in the cabin

- **Evidence** (offline, Elevator-VIGS: real sequences with measured rises or round trips and simulated ones with exact
  ground truth, CC BY-NC 4.0, not redistributed; against `aad8e44`). Every real sequence comes closer to its truth, and
  the simulated rides, lost before, are measured. KITTI and the hand-held camera recordings are unchanged; of the Summit
  XL's four ramps, which move by decimetres with the tracker turn, two come closer to the wheels-and-IMU estimate, one
  moves away and one is unchanged.

### docs/decisions.md: ADR-0060 · In a confined space the rotation is the gyroscope's

- **Evidence** (offline, Elevator-VIGS, against `9fcde3d`). The real sequences whose arrival floor was turned by tens of
  degrees against the one left now arrive much closer to it (but one, whose ground truth itself drifts in the cabin),
  and the per-floor ATE is lower where it was worst, by metres. The floor changes are mostly the same, a few closer, one
  worse (see Limits). Recordings without a confined space (KITTI, the Summit XL's and the Tiago's, hand-held cameras,
  the simulated walks) give identical maps; the scenarios with an elevator (S11, S15) change by less than a millimetre.

### docs/decisions.md: ADR-0061 · A degenerate LiDAR registration moves no further than a physical acceleration allows

- **Evidence** (seeds 1001-1020, against `c7eaa80`). S15 passes on 20 of 20 seeds (16 before; its failures, like the 3
  of `3fe1a90`, share one signature, and the five looked into were that slide); S11 20 of 20 (19), its fused error
  unchanged on average (0.069 m) and lower at worst (0.101 -> 0.092 m); every other scenario identical. 10 and 20 m/s^2
  also fix S15, but leave a seed of S11 just over its 0.10 m threshold. KITTI 0027, two Summit XL recordings and a Tiago
  recording: identical maps. Elevator-VIGS: more than half of the sequences change, through a few bounded scans each
  (mostly in cabins), and their effect downstream goes both ways: most floor changes the same, one closer, two further
  (a simulated sequence gains a floor on its last ramp); the arrival floor's heading better on some sequences and worse
  on others.

### docs/decisions.md: ADR-0064 · The map keeps the building as the odometry left it

A map held every floor in its own frame and, of their placement, only each floor's height: the building the live view
shows at the end of a run (every floor where the odometry left it) could not be rebuilt from the saved map, and the only
whole cloud was `strataslam fuse`'s. Fusing with the defaults at save time was considered and set aside: it is not
always better than the odometry (on an Elevator-VIGS map a floor's fused height and its height in the live view
differed, with no ground truth to tell which), and a floor no constraint links it left at the origin, on top of floor 0,
which would read as the building.

### docs/decisions.md: ADR-0072 · The accelerometer's offset, measured against the floors; a sensor picked up from a table

- **The accelerometer's offset.** Each floor rose with the distance walked, in every direction, with or without the
  camera. On the table the IMU's up was off the floor's normal by the LiDAR (mostly in pitch), and along the walks the
  difference stayed the same, the floor below at the same distance all along: the floors are level, the IMU's gravity is
  not. A BMI270 is specified to +-20 mg of offset: 0.3 m/s^2 is 1.75 deg, and since the IMU bounds the LiDAR's roll and
  pitch (ADR-0058; the start is levelled by it), every metre walked climbs tan(1.75 deg) = 3 cm. Without the IMU the
  floors rose too (the start's attitude is the sensor's, and nothing levels it), so the IMU is right to bound the
  attitude; it needs its offset. `imu.accel_bias: [x, y, z]` (m/s^2, the IMU's own frame) is subtracted from every
  sample before anything reads it. Estimating it online was tried: the IMU's specific force against the gravity turned
  by the gyroscope over 5-40 s windows, which separates an offset fixed in the body from gravity fixed in the world as
  the body turns, gave the lateral components wrong by more than the offset itself (a walk's centripetal accelerations
  in the turns), and an offset learned after the start would need the map re-levelled. So the node measures it and says
  so, and the profile applies it: once a second, the accelerometer's mean over the last 2 s against the normal of the
  floor below the LiDAR (the gravity tracker's up turns an offset round with the gyroscope at each turn), both in the
  base frame; over a minute of scans at all headings (a sloping floor turns with the heading, an offset does not) the
  median is said in the log, with the `accel_bias` it asks for, or that the IMU agrees. It applies nothing: a floor that
  is not level, or a LiDAR mounted off its TF, would read the same. On Elevator-VIGS it reads an offset of about a
  degree on the real rigs and agreement on most simulated ones. Tests:
  `AnAccelerometerOffsetTiltsTheStartAndItsCalibrationLevelsIt`,
  `TheAccelerometerOffsetIsMeasuredAgainstTheFloorAndSaid`,
  `TheAccelerometerBiasIsThreeNumbersInMetresPerSecondSquared`.

- **Picked up from a table (tried, reverted).** Lifted from the table, the rig opened a transition that stayed open
  until the stairs. The keyframes of floor 0's walk still end on floor 0 when the climb closes (they are under half its
  height, ADR-0025), but the walk is out of the map and of the loop closures meanwhile, and floor 1 is measured from the
  table. A plateau under 1 m, lived on 20 s and 10 m by the odometry's calm (a carried IMU never calms) and through 2 s
  flickers, closed such a transition on its floor. On Elevator-VIGS it closed transitions the odometry's drift had
  opened, so the rides that followed started on the floor instead of being taken over by the IMU in the open transition,
  and the errors of several sequences grew. Restricting it to a step (the height kept since the first 3 s) and keeping
  it out of a ride the IMU had taken still left one sequence worse, so it was removed. With the offset calibrated, the
  table's lift carried into floor 1 no longer keeps the return from floor 0 (ADR-0073).

- **Result** (offline, one thread). The hand-held rig with the `accel_bias` of its rest on the table against the floor
  (the node's estimate over the run, uncalibrated, close to it; calibrated, it says a fraction of a degree): floor 0
  walked level, stairs up, stairs down back to floor 0: two floors. The Summit XL's recordings and Elevator-VIGS (no
  `accel_bias` in their profiles) are unchanged. Core 248 tests, simulator 50, node 51.

- **Limits.** The offset is said, not applied (ADR-0074 applies it). A hand-held sensor's transition closes only once
  the IMU calms (the person stands) or after `max_transition_s` (ADR-0076 tells a lift from a floor change): the
  hand-held rig's walks are in the map, but out of its loop closures, until then (no loop closure on its return to floor
  0), and in the live view they are a transition's (an Elevator-VIGS rig is lifted off the ground, put down at a control
  point and lifted again before a ride). Closing it when the sensor rests (5 s calm, odometry and IMU, under 0.5 m
  travelled, under 1 m from where it started) was tried too: it closed at the control point, but the next storey was
  then placed from the ground and the rises measured worse, so it was removed.

### docs/decisions.md: ADR-0073 · A calibrated IMU's gravity on every keyframe; a level near an existing one is decided by the place

- **A floor bent by the graph.** Floor 0 sank by metres from the table to its far end (degrees), while the odometry had
  it level, and the climb to floor 1 began with a jump. Its graph held a cycle that did not close in height (the two
  staircases): the odometry out, the bridge from the foot of the first stairs to the return (tens of metres through
  floor 1; 0.2 rad and 1 m sigmas) and the loop at the table. The cheapest way to close it was to tilt the chain: a
  systematic bend over hundreds of odometry edges costs almost nothing, and a few degrees over the bridge's lever are
  metres. Nothing in the graph held the attitude: a keyframe got the IMU's gravity only quasi-static
  (`quasi_static_up`), which a walk never is (none of the rig's walking keyframes, nearly all on the table). Holding the
  bridge's roll and pitch (0.035 rad) did not stop it: the chain behind it bent instead. With a calibrated accelerometer
  (`imu.accel_bias` given) a keyframe in motion now takes the accelerometer's mean over the last 2 s as its up, with
  `moving_gravity_sigma` (0.05 rad, against 0.02 at rest); not in a ride the IMU measures, nor on a ground robot before
  its IMU's heading is learned. Not the gravity tracker's up: with an offset it turns the offset round with the
  gyroscope at each turn and brings it back over its time constant, a heading-dependent tilt. And not with an
  uncalibrated accelerometer: on Elevator-VIGS (offsets of about a degree) the prior tilted every floor by its offset,
  where the frontend's 1 deg bound leaves the LiDAR room to find the level: with the tracker's up or the accelerometer's
  mean as the prior, rise errors and ATEs grew. Floor 0 stays level and the jump is gone.

- **Result** (offline, one thread, against `ec705b1`; ADR-0070 to ADR-0072 included). Elevator-VIGS, scored with the
  dataset authors' protocol: every sequence as before. The Summit XL's recordings unchanged; the hand-held rig,
  calibrated, two floors and floor 0 level. Core 248 tests, simulator 50, node 51.

### docs/decisions.md: ADR-0074 · The accelerometer's offset measured against the floors is applied by default

The worst round trips of Elevator-VIGS were examined against the rig's own LIO (`trajectory.tum`, level within a floor,
though it drifts in the cabins). Their "ramps" (a third level under the floor returned to) were not ramps: the
odometry's height drifted with the distance walked while the LIO stayed level. That is the IMU's gravity about a degree
off, which the node already measured (ADR-0072: "its gravity is ... deg from the floors the LiDAR sees ... set
imu.accel_bias") and only said; the frontend's roll and pitch are bounded by it, so every metre walked climbs or sinks,
up to the 2.5 % that the floor manager takes for a gentle ramp (`calm_slope_long`). Once a transition opens (0.3 m) its
keyframes are in no graph, so no loop closure corrects it.

- **Tried and reverted first.** (1) A gate on loop closures that tilt two keyframes against gravity: on the real
  sequences a share of the LiDAR loops were degrees off in tilt against the LIO, and the worst pass the Mahalanobis
  check, the odometry chain being loose in rotation, and tilt the floor behind them (by degrees, sinking it by metres).
  The loop's tilt against the two keyframes' odometry up (bounded by the IMU) tracks the LIO's, but the simulator's IMU
  errs 2-5 deg on walks: at 3 deg it refused right loops, at 6 deg the drift above made false ramps fall elsewhere. (2)
  Handing the floor graph's height corrections to the manager: the ramp opens before a loop corrects anything. Both
  scored with the dataset authors' protocol, both worse in sum.

- **A level reached again at the end of the run.** With the transition decided by `resolve_at_end` and its arrival
  revised to a level seen again (ADR-0073), the climb's keyframes went to the new level the manager had withdrawn, and
  the transition was not recorded: `on_floor_event` revised its own copy of the event. It now returns the event as
  decided. On an Elevator-VIGS round trip the return by stairs is now on floor 0 and recorded (two levels, not three).

- **Result** (offline, one thread, against ADR-0073). Elevator-VIGS, scored with the dataset authors' protocol: the
  offset measured on most real sequences (about a degree; the others never see the floor at all headings, and are
  unchanged); the real sequences' height errors fell, most of them, and so did the simulated ATEs; a few sequences are
  worse (a ride measured short whose floor's climb used to make it up, a simulated IMU's walk, a small loss). The
  scenarios over seeds 1001-1020 (`docs/results.md`) are unchanged. Summit XL: one recording's mezzanine now comes
  closer to the height another recording of the same building measures; the elevator recording, the hand-held rig
  (calibrated in its profile), and the Tiago's and hand-held cameras' recordings (no 3D LiDAR) unchanged. Tests:
  `ImuMount.TheAccelerometerOffsetMeasuredAgainstTheFloorIsAppliedByDefault` (1.6 deg of offset: 0.59 deg left in the
  odometry without it, 0.07 with it).

### docs/decisions.md: ADR-0075 · `floor_<k> -> odom` carries the graph's correction

`map -> floor_<k>` places each floor once, when it appears: the first floor is `map`, and any other goes where the floor
the robot came from has the robot then, through that floor's correction at the departure and the odometry across the
transition (`map -> floor_from -> odom` of that moment times the new floor's anchor). Placed by the anchors, the floors
carried the odometry's drift since the start against the corrected map, and the robot's height jumped by it where the
floor changed: on a Summit XL ramp recording by decimetres to more than a metre, with the tilt and without it, and not
at all with this placement (the floors within decimetres of the floor manager's levels). A floor reached again keeps its
placement: the jump there is the drift the floor's loop closures correct (on an Elevator-VIGS round trip, metres on the
stairs back to floor 0, whose lower half joined floor 0 and was corrected, the upper half drawn as the odometry left
it).

**Result.** The Summit XL's elevator recording: the robot on its latest optimized keyframe all along (metres off at most
before), the same map, the floors as before in the live view. The saved maps of the three recordings checked (a Summit
XL ramp recording, its elevator recording, an Elevator-VIGS round trip) are byte for byte the same.

### docs/decisions.md: ADR-0076 · A hand-held rig picked up or put down is no floor change

A hand-held rig is picked up from a table or the floor and put down again: a hand-held rig recording at its start (off a
table), the Elevator-VIGS rigs at each control point (off the floor). The odometry measures the height and the floor
manager opened a transition on it, which a carried IMU, jolted by the steps, never let calm down: that recording's walk
on floor 0 stayed minutes in a transition (out of the map's loop closures, and in the live view), and an Elevator-VIGS
rig's elevator ride was measured inside it. ADR-0072 tried closing such transitions by their plateau and by rest and
reverted both.

**The signal.** The LiDAR sees the floor under the rig. Picked up or put down, the sensor's height changes and the
floor's does not; on stairs or a ramp the floor goes with the sensor (or, in a stairwell, jumps to another flight); in a
cabin the odometry sees no vertical motion at all. On an Elevator-VIGS sequence, off-line: a pick-up of about a metre in
under a second with the floor under it within centimetres, every lift of the sequence alike, and none on its stairs.

- *A ride brakes as it pushed.* Braked now also means no more than 1/0.6 of the push: a cabin loses the speed it gained.
  On Elevator-VIGS a rig handled in a standing cabin braked twice the speed it pushed: a false ride and a level; the
  real rides brake within that bound.

**Result** (offline, one thread). Elevator-VIGS: the real sequences' height errors fell, most of them, with no false
level; the simulated sequences are unchanged, and so are the scenarios over seeds 1001-1020 (`docs/results.md`). A few
real sequences lose a little: the floors open at other times, and with them the anchors and the loop closures. The
hand-held rig: the lift detected, the first staircase measured without the table's lift, floor 0 reached again by its
place, two floors, one loop closure more. The Summit XL's recordings (a ground robot) are unchanged.

Tried on the way: no lift taken out of a transition open before it (a false level went, but other sequences lost what
they had gained), and the lift detection without confined scans (a rig put down on the floor unseen: a ramp and a
level).

### docs/decisions.md: ADR-0077 · A height sensor that falls silent is said, and sees no floor change

**Result.** The scenarios (`docs/results.md`) and the Elevator-VIGS sequences are unchanged: their sensors never stop.
The hand-held rig's recording says that its IMU stopped; its session lost in the cabin is still relocalized, by the
place, onto the identical lobby it left, which is the ambiguity no sensor was left to resolve.

### docs/decisions.md: ADR-0079 · Code that only evaluated the method leaves the repository

**Result.** The mapping path is unchanged: the scenarios over seeds 1001-1020 and the camera-noise runs give the
tables of `docs/results.md` line for line (without S04's rows), and the Elevator-VIGS sequences the same levels and
errors. The core's line coverage goes from 87.4 % to 87.3 % (the ablation's factors were tested); every area stays
over its threshold (spec 12.9).

### docs/decisions.md: ADR-0080 · Out of confined spaces the gyroscope vetoes the turns it did not see

- Tried and dropped: the tight bound everywhere (after a fast turn of a hand-held rig it locked in the registration's
  error, which the local map corrects over the next scans); an allowance for the turn made in the cabin (10 % of it)
  on top of the tight bound, which won back the simulated sequences but lost most of what the tight bound gained on
  real ones; holding the drift across a mounting learned instead of turning the record (it kept a drift measured over
  a few seconds).

- *Elevator-VIGS.* The simulated sequences: the same levels, the ATE lower in sum (four sequences by 5-12 cm, two
  higher by 3-8 cm, the rest about the same). The real ones: three fewer round trips left open on a third level,
  the height error a little lower in sum; single sequences move both ways, by up to a metre and a half, as the floors
  open at other times (ADR-0061).

### docs/decisions.md: ADR-0082 · A hand-held rig's plateau is lived on, whatever its calm

- *Elevator-VIGS*: with ADR-0083 and ADR-0084, every simulated sequence has its true number of floors, and of the real
  ones all but one, where the head's version had four sequences and two with a floor too many.

### docs/decisions.md: ADR-0083 · The IMU's gravity is not tilted by a person's gait

- *Elevator-VIGS*: the three simulated walks without a ride, which kept a false floor (ADR-0059's limit), have one floor;
  the simulated sequences' trajectory errors fall by a third (with ADR-0082 and ADR-0084).

### docs/decisions.md: ADR-0084 · A ride the IMU opens late is counted from where its push began

**Evidence.** Elevator-VIGS (with ADR-0082 and ADR-0083): the simulated rides lost with ADR-0083 alone measured again
within decimetres; the scenarios are the same.

### CHANGELOG.md: [Unreleased]

- A hand-held rig picked up or put down (from a table, the floor) is told from a floor change by the floor the LiDAR
  sees under it staying, and opens no transition: a hand-held rig's walk on its first floor stayed minutes in a
  transition, and the Elevator-VIGS rigs are put down at every control point. A carried rig's stairs end when its bearer
  walks on, and a ride the IMU detects must brake as it pushed. On Elevator-VIGS the real sequences' height errors fall,
  with no false level; the simulated sequences and the scenarios over seeds 1001-1020 are unchanged (ADR-0076).

- `imu.accel_bias: auto | false | [x, y, z]` (ADR-0072, ADR-0074): the accelerometer's offset in its own frame,
  subtracted from every sample. With a LiDAR the node compares the IMU's gravity with the floors it sees at all
  headings: an uncalibrated accelerometer tilts the map and every metre walked climbs (a hand-held OAK-D Lite's: about 3
  cm per metre), which opened false ramps on Elevator-VIGS. `auto` (the default) applies the offset it measures, up to 3
  deg, and says the list to set; `false` only says it. Known, the IMU's gravity also holds the roll and pitch of every
  keyframe in the graph (ADR-0073). On the real Elevator-VIGS sequences the height errors fall.

- Out of confined spaces the gyroscope vetoes the LiDAR's turns it did not see: a scan turned about the vertical 10 deg
  and half the turn away from it takes the gyroscope's rotation and registers the translation only (2 deg and a fifth
  of the turn for 10 s after a confined space). A ground robot's IMU gives its turn about the vertical before its
  heading is learned. The gyroscope's heading drift survives a frontend restart, and a learned IMU mounting turns the
  gyroscope's record instead of clearing it. A ground robot backing into an elevator cabin had turned the floor it
  reached by 21 deg; the floors of its elevator recordings now lie square with each other. The Elevator-VIGS
  sequences leave fewer round trips open, and S15's worst ATE goes from 0.089 to 0.062 m; one run of S15 with camera
  noise at 320x240 (of five) now fails, by the stairwell slide of ADR-0061's Limits (ADR-0080).

- The IMU's gravity is no longer tilted by a person's gait. The gravity tracker corrects the gyroscope with the specific
  force low-passed over 1 s in the turning body, where it took single samples near 1 g, only some phases of each step:
  walking, its up went 5-8 deg off the floor and the LiDAR's attitude, bounded within 1 deg of it, followed. The
  keyframes' gravity in motion (ADR-0073) is corrected by what the accelerometer has differed from the floors the
  LiDAR sees in motion over the last minutes, at headings all round (`TiltOffset`), also when the profile sets
  `accel_bias`. A hand-held rig's corridors, which went down 2-3 cm a metre and opened false ramps and floors, are
  level; the simulated Elevator-VIGS walks without a ride lose their false floor. Over seeds 1001-1020 S11 and S15
  pass on 19 of 20 (fragile seeds: both pass all of 1021-1040, with the tracker as before and as now) (ADR-0083).

- The live view's path broke at an elevator: in the cabin the odometry stays at the floor it left and the ride's height
  comes at once with the next floor, which started a new piece of path. The pieces are joined where the floor changed,
  to the floors' optimized paths and the transitions' trail as drawn, nearest in time (the floor state and the
  odometry's jump do not arrive together: on a Summit XL recording the first pose on the new floor was still at the old
  height, on an Elevator-VIGS sequence the ride's height came while the transition was open). Where a floor's path took
  over part of a transition's trail (stairs whose lower half joined the floor reached), the trail is joined to it at the
  cut: the step there is what that floor's loop closures corrected (metres on an Elevator-VIGS sequence's stairs down,
  and on a Summit XL recording where a floor's map came out tilted). Transitions are drawn in cyan and lost tracking in
  grey, each with its own name in the level line (they were white like the rest on the path, and both "transition /
  lost" in grey in the level line).

- After an elevator ride the floor reached was mapped turned against the one left (on Elevator-VIGS by tens of degrees
  on the real sequences that had it): the LiDAR odometry turns wrong in a cabin. In a confined space (95 % of the scan
  within 3 m) the rotation is now the gyroscope's and the registration solves the translation only; the floor manager
  holds the odometry's height there (ADR-0060). Those floors now arrive much closer to the one left; maps without a
  cabin are identical. The gyroscope's record no longer loses up to 20 ms of turn at each scan.

- Elevator rides were lost when the odometry had opened a transition before them (its drift while walking, a jump as the
  doors closed) and was then lost in the cabin or saw it still: the IMU now takes such a ride, measures it from its
  onset to the cabin's stop, and leaves what came before on the floor it left (ADR-0059). On Elevator-VIGS every real
  sequence comes closer to its measured rise or round trip (one that goes up by elevator and down by the stairs closes
  its loop with its start) and the simulated rides, lost before, are measured. Stairs and steps the odometry tracks are
  not taken for rides (the IMU's spread), nor is a jolt or a lone brake: the ride whose gentle push a brake ended is
  found back in 60 s of history.


## 2026-12-04: ADR and changelog text that named public benchmarks

StrataSLAM `a46affa`: as on 2026-11-27, these paragraphs of `docs/decisions.md` and `CHANGELOG.md` and these code
comments were rewritten without the public datasets' names (Elevator-VIGS, VBR, Odyssey) and their per-sequence
scores. Verbatim, in their order there.

### docs/decisions.md: ADR-0086 · An elevator ride is one frame for its relative pose, its arrival height and the link back

- *Elevator-VIGS* (32 hand-held sequences) against 0.3.0: the real ones' height errors sum 8.15 m (12.32 m; Residential3
  0.53 m instead of 4.19 m and a level fewer, a false one), the simulated ones' ATE 3.75 m (12.83 m; Office1-M 0.45 m
  instead of 9.54 m): ADR-0085 had loosened the link across their rides too.

### docs/decisions.md: ADR-0088 · The transitions decide a stacking that the structure alone leaves ambiguous

- *Elevator-VIGS* (its 32 maps fused): the stacking is used in 13, none before; the simulated sequences' ATE against
  their truth sums 4.91 m instead of 4.99 m (none worse by more than 0.01 m), the real ones' against the rig's LIO 31.00
  m instead of 30.99 m (Station3 0.11 m better, Campus3 0.14 m worse); the heights are the same (the stacking leaves z
  to the transitions and the barometer).

### docs/decisions.md: ADR-0089 · A ground robot's sustained turn is taken out of the IMU's gravity

- car park (Odyssey's ParkingGarage1: an Ouster OS1-128 and an automotive IMU, a navigation-grade reference) turns at

### docs/decisions.md: ADR-0089 · A ground robot's sustained turn is taken out of the IMU's gravity

- as 21 m for 14 and never came back down to the floor it started on (height error 8.6 m RMSE). Without the IMU the same
  run was right within 0.8 m.

### docs/decisions.md: ADR-0089 · A ground robot's sustained turn is taken out of the IMU's gravity

- **Why not every turn, or every platform.** On Elevator-VIGS (hand-held) every variant tried moved the sequences both
  ways and opened a false level, with no gain in all: taking out the gyroscope's rate of the moment times the odometry's
  velocity (which lags it) gave a simulated ATE sum of 6.81 m for 3.75; the mean turn, 4.50; holding the accelerometer
  back through every large turn let the real rigs' MEMS gyroscope bias tilt the vertical (real sum 26.1 m for 8.15);
  taking out only sustained turns, 9.00 m with a false level.

### docs/decisions.md: ADR-0089 · A ground robot's sustained turn is taken out of the IMU's gravity

- *Odyssey ParkingGarage1*: the spiral climbs 12.2 m (reference 12.3 there, 14.3 at the top deck), the descent comes
  back to the start floor (-13.7 m), height error 0.90 m RMSE and 1.7 m at worst instead of 8.6 and 12.4;
  *ParkingGarage2* and *3*: 0.48 and 0.74 m instead of 8.8 and 8.7, back on the start floor (they ended 13 m above it, a
  fourth level opened); *UndergroundCarPark1* (within 1 m of flat): the same, one level. *Elevator-VIGS* (32 sequences):
  identical to before.

### docs/decisions.md: ADR-0090 · With a barometer, a walked climb it did not see is the odometry's drift

- *Elevator-VIGS* has no barometer: unchanged by construction.

### docs/decisions.md: ADR-0091 · The frontend restarted for a ride starts a session of its own

- joined the floor they never left, the odometry edge across the restart carried the graph's correction as motion. On
  VBR DIAG (a hand-held Ouster walked 1 km over the roofs, stairs and courtyard of a building, 14 rides suspected by its
  IMU) loop closures

### docs/decisions.md: ADR-0091 · The frontend restarted for a ride starts a session of its own

- **Evidence** (offline, one thread). *VBR diag_train0*: height error 1.01 m RMSE instead of 2.27, ending 0.27 m from
  its start instead of 1.72.

### docs/decisions.md: ADR-0091 · The frontend restarted for a ride starts a session of its own

- *Elevator-VIGS* real: Office1, which never reached its second floor, now does (0.24 m); the sum 8.05 m over 16 instead
  of 7.91 over 15; Residential3 opens a level 1.07 m under its floor where before it closed 0.97 m over it (the rig put
  down, a level threshold between the two); sim ATE sum 3.72 m instead of 3.75.

### docs/decisions.md: ADR-0092 · A floor reached again takes its level, not the odometry's height

- *Elevator-VIGS* real: error sum 6.43 m over 16 instead of 8.05: Residential3 0.35 m with two levels instead of 1.33
  with three, Campus6 0.66 instead of 1.37, Station2 and Office3 0.04 and 0.03 worse. Sim ATE sum 3.73 m, as before.
  *VBR diag_train0*: ATE 0.98 m RMSE instead of 0.99.

### docs/decisions.md: ADR-0093 · A bridge loosens across the floor with the distance the odometry went

- *Elevator-VIGS* real: error sum 6.22 m over 16 instead of 6.43 (Campus6 0.24 instead of 0.66, Office3 1.19 instead of
  1.01); sim ATE sum 3.73 m, as before. *VBR diag_train0*: ATE 0.97 m RMSE as before.

### CHANGELOG.md: [0.5.0] (ADR-0091)

- (a hand-held rig jumped 4.4 m in 0.2 s on VBR DIAG)

### CHANGELOG.md: [0.3.1] (ADR-0086)

- a wrong loop closure turned the whole return by 100 degrees on a recorded run, and on Elevator-VIGS it had raised the
  summed height error of the real sequences from 8.15 m to 12.32 m. Only

### CHANGELOG.md: [0.3.0] (fuse, barometric height between floor frames)

- which then rejected it as an outlier. On Elevator-VIGS Office2 the upper floor was 3.34 m low. The map

### docs/decisions.md: ADR-0094 · A stacking competitor needs a peak of its own

- **Evidence**, public sequences (against `daefaf6`, the validation of 2026-12-04): Elevator-VIGS (32 sequences)
  gives a `results.csv` identical to ADR-0093's; VBR DIAG (train0) ATE 0.935 m instead of 0.974 m.
