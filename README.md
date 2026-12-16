# StrataSLAM experiments

The data and scripts behind the evaluation of [StrataSLAM](https://github.com/EasyNavigation/StrataSLAM): every table
and figure of its paper comes from the files in [`experiments/`](experiments/README.md), and
[`experiments/PROVENANCE.md`](experiments/PROVENANCE.md) records the commit, versions, machine and commands that
produced each of them, with the SHA-256 of every data file.

| Path | What it is |
| --- | --- |
| `StrataSLAM/` | StrataSLAM itself, as a git submodule pinned to its release v0.9.2 (`373db8d`), unmodified. |
| `patches/experiment_options.patch` | What only the evaluation needs, on top of v0.9.2 (below). |
| `setup.sh` | Fetches the submodule and applies the patch; running it again does nothing. |
| `experiments/` | The data, the scripts that produced and scored them, the profiles, and the provenance. |

## The experiment options

StrataSLAM maps with a per-floor partition and nothing else; the patch adds the controls a user never sets, which the
evaluation compares it with, and the evaluation code that StrataSLAM later removed (its ADR-0079):

- A single map with no partition (`BackendConfig::debug_disable_floor_gating`, runner `--no-partition`) and the
  negative control S04 that uses it, with two fixes of that single map (a keyframe inserted twice, an unlinked keyframe
  left as an island).
- A single map guarded by a metric height gate (`BackendConfig::debug_height_gate_m`, an `accept` filter of the BoW and
  Scan Context queries, runner `--height-gate m`), also on a real bag (the node reads `STRATASLAM_EXP_NO_PARTITION` and
  `STRATASLAM_EXP_HEIGHT_GATE_M` from the environment).
- Missing and wrong heights (runner `--no-height-sensors`, `--accel-bias sigma`) and a vertical drift of the odometry
  (`SystemTuning::debug_vertical_drift`, runner `--vertical-drift fraction`).
- The fusion ablation: the `se3soft` and `euler` formulations (`strataslam fuse --formulation`, `ablation_factors.hpp`),
  `strataslam_fusion_ablation`, `strataslam_fusion_ablation_synthetic` and `strataslam_tools/bench/fusion_ablation.py`.
- Their tests, and StrataSLAM's results and scenario reports regenerated with S04 and the ablation
  (`docs/results.md`, `docs/scenarios.md`, `scripts/make_results.sh`).

With none of them set, the mapping path is v0.9.2's: when StrataSLAM removed them (ADR-0079) it checked that the
scenarios and the recordings map the same without them. [`experiments/NOTES.md`](experiments/NOTES.md) gives the design and results of each option.

## Getting started

```bash
mkdir -p ws/src && cd ws/src
git clone --recursive https://github.com/jmguerreroh/StrataSLAM_experiments.git
StrataSLAM_experiments/setup.sh
cd .. && colcon build --cmake-args -DCMAKE_BUILD_TYPE=Release
```

StrataSLAM's [installation guide](https://github.com/EasyNavigation/StrataSLAM/blob/v0.9.2/docs/user/install.md) lists
the dependencies (`StrataSLAM/scripts/install_deps.sh ros` installs them). [`experiments/README.md`](experiments/README.md)
says how to reproduce each table. The CI builds the patched v0.9.2 and runs its tests on ROS 2 Jazzy and Lyrical.

## History

Until commit `71a7cbc` this repository was a fork of StrataSLAM with these options in place; that history remains.

## Data licences

Elevator-VIGS (CC BY-NC 4.0), KITTI (CC BY-NC-SA 3.0), Odyssey (CC BY 4.0), VBR (CC BY-SA 4.0), NUFR-M3F and GEODE (no
licence stated) are not redistributed here: only the tools that download or convert them, and the numbers obtained on them. The Summit XL
recordings are published apart under CC BY 4.0
([doi:10.5281/zenodo.24899584](https://doi.org/10.5281/zenodo.24899584)) without the camera images, in which people
appear, so the rows that need the RGB-D camera cannot be rerun from them. The code is under the
[Apache 2.0 licence](LICENSE).
