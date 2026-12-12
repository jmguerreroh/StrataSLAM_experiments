#!/usr/bin/env python3
"""Scores one recorded sequence against the building's control marks and levels, for StrataSLAM or any other system.

  score_sequence.py <bag> <building.yaml> (--strataslam <map_dir> [--fused] | --tum <trajectory.tum>) [--name NAME]
                    [--csv results.csv] [--joy-button N --baro TOPIC [--odom TOPIC] [--start-level L]] [--cache F]

The truth comes from the events the operator marked during the recording and from building.yaml. Two sources:
- keyboard (event_marker.py, /campaign/events): still windows "stop_begin:<mark>" ... "stop_end"; the true level at
  every time is the level of the last mark stopped on or the last "level:<n>" event, and the time between
  "elevator_enter"/"elevator_exit" and "transition_begin"/"transition_end" is in transition (no level);
- the joystick (--joy-button N, as GRABACION_SUMMIT_ASCENSOR.md asks): one press of button N on arriving at a mark,
  two (within 1.2 s) before calling the elevator (not a mark). The still window of a press is where the wheels
  (--odom) stand still around it. The level comes from the barometer (--baro, sensor_msgs/FluidPressure, any unit:
  only ratios are used): its height is snapped to the building's levels, starting on --start-level (the level whose
  height is 0 by default) and following the weather's slow drift while on a level; between levels, in transition.
  Each mark press is the mark of its level (the one marked `joy: true` when a level has several).

Metrics (no trajectory alignment is needed for the first two):
- height error at every stop: estimated height difference to the first stop minus the true one (levels' heights);
- revisit error: a mark visited several times is one physical place, so its estimates must coincide (3D and
  vertical spread between visits);
- with surveyed marks (xyz), ATE at the marks after SE(3) alignment;
- marks on one vertical (`above: <mark>` in building.yaml, as the protocol puts the elevator's marks): the horizontal
  distance between their estimates, how well the floors were laid on each other;
- StrataSLAM only: levels mapped, and the collapse rate (loop closures between keyframes on different true levels).

StrataSLAM's keyframes are placed in one continuous frame with each floor's `placement` (ADR-0064), or with --fused
by the floor transforms `strataslam fuse` wrote (<map>/fused/). A TUM file is any system's trajectory (timestamp x y z
qx qy qz qw), in the clock of the bag.
"""

import argparse
import csv
import itertools
from pathlib import Path

import numpy as np
import rosbag2_py
import yaml
from rclpy.serialization import deserialize_message
from std_msgs.msg import String

PAD_S = 3.0  # keyframes are taken on motion: a still window may hold none, so its edges are widened
MAX_GAP_S = 5.0
DOUBLE_PRESS_S = 1.2  # two presses this close: the call of the elevator, not a mark
STILL_V, STILL_W = 0.02, 0.02  # m/s, rad/s: the wheels stand still
LEVEL_TOL_M = 0.6  # the barometer within this of a level's height: on that level
LEVEL_RATE = 0.15  # m/s: faster than this the barometer is between levels
DRIFT_TAU_S = 120.0  # s: the weather's drift of the barometer, followed while on a level
RT_OVER_G = 287.05 * 288.15 / 9.80665  # m: the hypsometric scale height of dry air at 15 C


def read_topics(bag: Path, topics: dict[str, type]) -> dict[str, list]:
    """The messages of `topics` (name -> type) as (receive time s, message), in one pass over the bag."""
    r = rosbag2_py.SequentialReader()
    r.open(rosbag2_py.StorageOptions(uri=str(bag)), rosbag2_py.ConverterOptions("", ""))
    r.set_filter(rosbag2_py.StorageFilter(topics=list(topics)))
    out: dict[str, list] = {k: [] for k in topics}
    while r.has_next():
        name, data, t = r.read_next()
        out[name].append((t * 1e-9, deserialize_message(data, topics[name])))
    return out


def joy_inputs(bag: Path, button: int, baro: str, odom: str, cache: Path | None) -> dict[str, np.ndarray]:
    """What the joystick source needs, from the bag or from `cache` (a .npz written on the first read): the times of
    the presses of `button`, the barometer (t, p) and the wheels (t, |v|, |w|)."""
    if cache and cache.exists():
        z = np.load(cache)
        return {k: z[k] for k in z.files}
    from nav_msgs.msg import Odometry
    from sensor_msgs.msg import FluidPressure, Joy

    m = read_topics(bag, {"/joy": Joy, baro: FluidPressure, odom: Odometry})
    pressed = np.array([t for (t, j), (_, prev) in zip(m["/joy"][1:], m["/joy"][:-1])
                        if len(j.buttons) > button and j.buttons[button] and not prev.buttons[button]])
    d = {"presses": pressed,
         "baro": np.array([(t, x.fluid_pressure) for t, x in m[baro]]).reshape(-1, 2),
         "wheels": np.array([(t, abs(x.twist.twist.linear.x), abs(x.twist.twist.angular.z)) for t, x in m[odom]])
         .reshape(-1, 3)}
    if cache:
        np.savez(cache, **d)
    return d


def single_presses(presses: np.ndarray) -> list[float]:
    """The presses that are no part of a double one (the call of the elevator)."""
    out = []
    for i, t in enumerate(presses):
        near = (i > 0 and t - presses[i - 1] < DOUBLE_PRESS_S) or \
            (i + 1 < len(presses) and presses[i + 1] - t < DOUBLE_PRESS_S)
        if not near:
            out.append(float(t))
    return out


def still_window(wheels: np.ndarray, t: float, same_place=lambda a, b: True) -> tuple[float, float]:  # type: ignore[no-untyped-def]
    """The stretch around `t` (or the nearest one within 10 s) where the wheels stand still; [t-1, t+1] without.
    `same_place(a, b)`: whether a stretch is where `t` was (a press made after leaving the mark must not take the
    elevator's ride, the wheels still in the cabin and the map still on the floor it left: E3, 4.4 m)."""
    still = (wheels[:, 1] < STILL_V) & (wheels[:, 2] < STILL_W)
    edges = np.flatnonzero(np.diff(np.r_[0, still.astype(int), 0]))
    runs = [(wheels[a, 0], wheels[b - 1, 0]) for a, b in zip(edges[::2], edges[1::2])]
    best = None
    for a, b in runs:
        d = 0.0 if a <= t <= b else min(abs(t - a), abs(t - b))
        if d <= 10.0 and (best is None or d < best[0]) and same_place(a, b):
            best = (d, a, b)
    return (best[1], best[2]) if best else (t - 1.0, t + 1.0)


def baro_levels(baro: np.ndarray, heights: dict[int, float], start_level: int,
                bands: dict[int, tuple[float, float]] | None = None) -> list[tuple[float, int | None]]:
    """The level at every barometer sample (None between levels), from its height snapped to the levels'. The
    weather moves a barometer by decimetres in half an hour: while on a level its offset follows it slowly. `bands`:
    levels without a measured height, found where the barometer settles within their band (no offset tracking)."""
    t = baro[:, 0]
    h = RT_OVER_G * np.log(baro[0, 1] / baro[:, 1])
    k = max(1, round(2.0 / max(np.median(np.diff(t)), 1e-3)))  # 2 s running median: the sensor's noise
    hs = np.array([np.median(h[max(0, i - k):i + k + 1]) for i in range(len(h))])
    rate = np.gradient(hs, t)
    cur, off = start_level, hs[0] - heights[start_level]
    out: list[tuple[float, int | None]] = []
    for i in range(len(t)):
        z = hs[i] - off
        if abs(z - heights[cur]) < LEVEL_TOL_M and abs(rate[i]) < LEVEL_RATE:
            dt = t[i] - t[i - 1] if i else 0.0
            off += (1.0 - np.exp(-dt / DRIFT_TAU_S)) * ((hs[i] - heights[cur]) - off)
            out.append((float(t[i]), cur))
            continue
        near = min(heights, key=lambda lv: abs(z - heights[lv]))
        if abs(z - heights[near]) < LEVEL_TOL_M and abs(rate[i]) < LEVEL_RATE:
            cur = near
            out.append((float(t[i]), cur))
        else:
            band = next((lv for lv, (lo, hi) in (bands or {}).items()
                         if lo <= z <= hi and abs(rate[i]) < LEVEL_RATE), None)
            out.append((float(t[i]), band))
    return out


def joy_stops_and_levels(d: dict[str, np.ndarray], marks: dict, heights: dict[int, float],  # type: ignore[no-untyped-def]
                         start_level: int, moving: bool = False, bands: dict[int, tuple[float, float]] | None = None):
    """[(t0, t1, mark)], [(t, level or None)] from the joystick, the wheels and the barometer. `moving`: the presses
    were made driving over the mark, without stopping: the stop is the press's instant (t0 = t1)."""
    timeline = baro_levels(d["baro"], heights, start_level, bands)
    times = np.array([t for t, _ in timeline])
    by_level: dict[int, list] = {}
    for m in marks.values():
        by_level.setdefault(m["level"], []).append(m)
    def level_near(t: float):  # type: ignore[no-untyped-def]
        """The barometer's level at `t`; between levels, the nearest settled one."""
        lv = timeline[int(np.argmin(np.abs(times - t)))][1]
        if lv is None or lv not in heights:  # the marks are on measured levels
            settled = [(abs(tt - t), x) for tt, x in timeline if x is not None and x in heights]
            lv = min(settled)[1] if settled else None
        return lv

    stops = []
    for p in single_presses(d["presses"]):
        level = level_near(p)
        # The stillness taken for the mark is on the level of the press, and wholly settled there.
        t0, t1 = (p, p) if moving else still_window(
            d["wheels"], p, lambda a, b, level=level: level_near(a) == level and level_near(b) == level and
            all(lv == level for tt, lv in timeline if a <= tt <= b))
        cands = by_level.get(level, [])
        if len(cands) > 1:
            cands = [m for m in cands if m.get("joy")] or cands
        if len(cands) != 1:
            raise SystemExit(f"press at {p:.1f} s on level {level}: {len(cands)} marks of that level in the building "
                             "file (mark one `joy: true`)")
        stops.append((t0, t1, cands[0]["id"]))
    return stops, timeline


def read_events(bag: Path) -> list[tuple[float, str]]:
    r = rosbag2_py.SequentialReader()
    r.open(rosbag2_py.StorageOptions(uri=str(bag)), rosbag2_py.ConverterOptions("", ""))
    r.set_filter(rosbag2_py.StorageFilter(topics=["/campaign/events"]))
    out = []
    while r.has_next():
        _, data, t = r.read_next()
        out.append((t * 1e-9, deserialize_message(data, String).data))
    return out


def stops_and_levels(events, marks):  # type: ignore[no-untyped-def]
    """[(t0, t1, mark)], [(t, level or None)] (None: in transition)."""
    stops, open_stop, timeline = [], None, []
    for t, e in events:
        if e.startswith("stop_begin:"):
            open_stop = (t, e.split(":", 1)[1])
            timeline.append((t, marks[open_stop[1]]["level"]))
        elif e == "stop_end" and open_stop:
            stops.append((open_stop[0], t, open_stop[1]))
            open_stop = None
        elif e.startswith("level:"):
            timeline.append((t, int(e.split(":", 1)[1])))
        elif e in ("elevator_enter", "transition_begin"):
            timeline.append((t, None))
        elif e in ("elevator_exit", "transition_end"):
            pass  # the level is set by the next "level:" event or stop
    return stops, sorted(timeline, key=lambda x: x[0])


def level_at(timeline, t):  # type: ignore[no-untyped-def]
    lv = None
    for tt, l in timeline:
        if tt > t:
            break
        lv = l
    return lv


def strataslam_trajectory(map_dir: Path, fused: bool = False) -> tuple[np.ndarray, dict[int, float], dict]:
    """Rows t, x, y, z (placed keyframes); keyframe id -> stamp; and the map's loops and level count. `fused`: placed
    by the fused floor transforms instead of each floor's placement."""
    manifest = yaml.safe_load((map_dir / "manifest.yaml").read_text())
    transforms = {}
    if fused:
        path = map_dir / "fused" / "floor_transforms.yaml"
        if not path.exists():
            raise SystemExit(f"{path}: the map was not fused (strataslam fuse {map_dir})")
        transforms = {f["floor"]: f for f in yaml.safe_load(path.read_text())["floors"]}
    rows, stamp_of, loops = [], {}, []
    for fl in manifest["floors"]:
        d = map_dir / fl["dir"]
        if fused:
            if fl["id"] not in transforms:
                continue
            pl = transforms[fl["id"]]
        else:
            pl = yaml.safe_load((d / "metadata.yaml").read_text()).get("placement") or {"theta": 0.0, "t": [0, 0, 0]}
        c, s = np.cos(pl["theta"]), np.sin(pl["theta"])
        R, tr = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]), np.asarray(pl["t"])
        for r in np.loadtxt(d / "keyframes.csv", delimiter=",", skiprows=1, ndmin=2):
            rows.append([r[1] * 1e-9, *(R @ r[3:6] + tr)])
            stamp_of[int(r[0])] = r[1] * 1e-9
        for line in (d / "edges.csv").read_text().splitlines()[1:]:
            typ, a, b = line.split(",")[:3]
            if typ == "loop":
                loops.append((int(a), int(b)))
    return np.array(sorted(rows)), stamp_of, {"loops": loops, "levels": len(manifest["floors"])}


def position_at(traj: np.ndarray, t0: float, t1: float) -> tuple[np.ndarray | None, float]:
    if t0 == t1:  # an instant (a press on the move): between the keyframes around it, both within MAX_GAP_S
        i = int(np.searchsorted(traj[:, 0], t0))
        if 0 < i < len(traj) and max(t0 - traj[i - 1, 0], traj[i, 0] - t0) <= MAX_GAP_S:
            f = (t0 - traj[i - 1, 0]) / max(traj[i, 0] - traj[i - 1, 0], 1e-9)
            return (1 - f) * traj[i - 1, 1:4] + f * traj[i, 1:4], 0.0
    inside = traj[(traj[:, 0] >= t0 - PAD_S) & (traj[:, 0] <= t1 + PAD_S)]
    if len(inside):
        return np.median(inside[:, 1:4], axis=0), 0.0
    gap = np.minimum(np.abs(traj[:, 0] - t0), np.abs(traj[:, 0] - t1))
    i = int(np.argmin(gap))
    return (traj[i, 1:4], float(gap[i])) if gap[i] <= MAX_GAP_S else (None, float(gap[i]))


def umeyama_rmse(p: np.ndarray, q: np.ndarray) -> float:
    mp, mq = p.mean(0), q.mean(0)
    U, _, Vt = np.linalg.svd((q - mq).T @ (p - mp))
    R = U @ np.diag([1, 1, np.sign(np.linalg.det(U @ Vt))]) @ Vt
    return float(np.sqrt(np.mean(np.sum(((p - mp) @ R.T + mq - q) ** 2, axis=1))))


def output_jumps(path: Path) -> dict[str, float | int]:
    """How far the robot StrataSLAM published in map jumped without moving (StrataSLAM ADR-0137): the largest
    jump on one floor, the largest where the floor changed, and how many were 0.1 m or more. The file lists the
    jumps of 0.05 m (or 1 deg) and more: 0 is under that. Empty without the file (a StrataSLAM before it)."""
    if not path.exists():
        return {}
    on_floor, at_change = [0.0], [0.0]
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            size = float(np.hypot(float(r["horizontal_m"]), float(r["vertical_m"])))
            (on_floor if r["from_floor"] == r["to_floor"] else at_change).append(size)
    return {"output_jump_max_m": max(on_floor), "output_floor_change_jump_m": max(at_change),
            "output_jumps_over_0_1m": sum(x >= 0.1 for x in on_floor + at_change)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("bag", type=Path)
    ap.add_argument("building", type=Path)
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--strataslam", type=Path)
    src.add_argument("--tum", type=Path)
    ap.add_argument("--fused", action="store_true", help="StrataSLAM: the keyframes placed by <map>/fused/")
    ap.add_argument("--name", default="")
    ap.add_argument("--csv", type=Path)
    ap.add_argument("--joy-button", type=int,
                    help="the marks from this joystick button (and --baro), not /campaign/events")
    ap.add_argument("--baro", help="barometer topic (sensor_msgs/FluidPressure) giving the levels with --joy-button")
    ap.add_argument("--odom", default="/robotnik_base_control/odom", help="wheel odometry giving the still windows")
    ap.add_argument("--start-level", type=int, help="level of the first sample (default: the level of height 0)")
    ap.add_argument("--cache", type=Path, help="with --joy-button: keep what was read of the bag here (.npz)")
    ap.add_argument("--moving", action="store_true",
                    help="with --joy-button: the presses were made driving over the marks, without stopping")
    a = ap.parse_args()

    b = yaml.safe_load(a.building.read_text())
    height = {lv["id"]: lv["height"] for lv in b["levels"]}
    marks = {m["id"]: m for m in b["marks"]}
    if a.joy_button is not None:
        if not a.baro:
            raise SystemExit("--joy-button needs --baro: the levels come from the barometer")
        known = {k: v for k, v in height.items() if v is not None}
        start = a.start_level if a.start_level is not None else next(k for k, v in known.items() if v == 0.0)
        bands = {lv["id"]: (float(lv["band"][0]), float(lv["band"][1])) for lv in b["levels"]
                 if lv.get("height") is None and lv.get("band")}
        stops, timeline = joy_stops_and_levels(joy_inputs(a.bag, a.joy_button, a.baro, a.odom, a.cache), marks,
                                                known, start, a.moving, bands)
    else:
        stops, timeline = stops_and_levels(read_events(a.bag), marks)
    if not stops:
        raise SystemExit("no stop windows in the events")

    extra = {}
    if a.strataslam:
        traj, stamp_of, extra = strataslam_trajectory(a.strataslam, a.fused)
        name = a.name or ("strataslam (fused)" if a.fused else "strataslam")
    else:
        traj = np.loadtxt(a.tum, ndmin=2)[:, :4]
        name = a.name or a.tum.stem

    rows = []
    for t0, t1, mark in stops:
        p, gap = position_at(traj, t0, t1)
        rows.append({"mark": mark, "level": marks[mark]["level"], "t0": t0, "t1": t1, "p": p, "gap_s": gap})
    ref = next(r for r in rows if r["p"] is not None)
    h_err = []
    for r in rows:
        if r["p"] is None or height.get(r["level"]) is None or height.get(ref["level"]) is None:
            r["height_err"] = None
            continue
        est = r["p"][2] - ref["p"][2]
        true = height[r["level"]] - height[ref["level"]]
        r["height_err"] = est - true
        if r is not ref:  # the reference stop has no error by definition
            h_err.append(abs(est - true))

    revisit, revisit_z = [], []
    for mark, group in itertools.groupby(sorted((r for r in rows if r["p"] is not None), key=lambda r: r["mark"]),
                                         key=lambda r: r["mark"]):
        ps = [r["p"] for r in group]
        for p, q in itertools.combinations(ps, 2):
            revisit.append(float(np.linalg.norm(p - q)))
            revisit_z.append(float(abs(p[2] - q[2])))

    mean_of = {}
    for mark, group in itertools.groupby(sorted((r for r in rows if r["p"] is not None), key=lambda r: r["mark"]),
                                         key=lambda r: r["mark"]):
        mean_of[mark] = np.mean([r["p"] for r in group], axis=0)
    stacked = [float(np.linalg.norm(mean_of[m["id"]][:2] - mean_of[m["above"]][:2])) for m in marks.values()
               if m.get("above") and m["id"] in mean_of and m["above"] in mean_of]

    surveyed = [(r["p"], np.asarray(marks[r["mark"]]["xyz"])) for r in rows
                if r["p"] is not None and marks[r["mark"]].get("xyz")]
    ate_marks = umeyama_rmse(np.array([s[0] for s in surveyed]), np.array([s[1] for s in surveyed])) \
        if len(surveyed) >= 3 else None

    summary = {"system": name, "stops": len(rows), "stops_without_pose": sum(r["p"] is None for r in rows),
               "height_err_rmse_m": float(np.sqrt(np.mean(np.square(h_err)))) if h_err else None,
               "height_err_max_m": max(h_err) if h_err else None,
               "revisit_err_mean_m": float(np.mean(revisit)) if revisit else None,
               "revisit_err_max_m": max(revisit) if revisit else None,
               "revisit_z_err_max_m": max(revisit_z) if revisit_z else None,
               "ate_marks_m": ate_marks,
               "stacked_marks_xy_m": max(stacked) if stacked else None,
               "true_levels": len({r["level"] for r in rows} | {lv for _, lv in timeline if lv is not None})}
    if a.strataslam:
        on_level = []
        for i, j in extra["loops"]:
            li, lj = level_at(timeline, stamp_of.get(i, -1)), level_at(timeline, stamp_of.get(j, -1))
            if li is not None and lj is not None:
                on_level.append(li != lj)
        summary.update(levels_mapped=extra["levels"], loops=len(extra["loops"]),
                       collapse_rate=float(np.mean(on_level)) if on_level else 0.0)
        summary.update(output_jumps(a.strataslam / "output_jumps.csv"))

    print(f"{name}: {a.bag}")
    for r in rows:
        he = "" if r["height_err"] is None else f"height err {r['height_err']:+.3f} m"
        where = "no pose" if r["p"] is None else f"z {r['p'][2]:+.3f}"
        print(f"  {r['mark']:<8} level {r['level']:>3}  {where:<12} {he}" + (f"  (gap {r['gap_s']:.1f} s)" if r["gap_s"] else ""))
    for k, v in summary.items():
        print(f"  {k}: {round(v, 4) if isinstance(v, float) else v}")
    if a.csv:
        new = not a.csv.exists()
        with open(a.csv, "a", newline="") as f:
            fields = ["bag", "system", "stops", "stops_without_pose", "height_err_rmse_m", "height_err_max_m",
                      "revisit_err_mean_m", "revisit_err_max_m", "revisit_z_err_max_m", "ate_marks_m",
                      "stacked_marks_xy_m", "true_levels",
                      "levels_mapped", "loops", "collapse_rate",
                      "output_jump_max_m", "output_floor_change_jump_m", "output_jumps_over_0_1m"]
            w = csv.DictWriter(f, fieldnames=fields, restval="")
            if new:
                w.writeheader()
            w.writerow({"bag": str(a.bag), **summary})


if __name__ == "__main__":
    main()
