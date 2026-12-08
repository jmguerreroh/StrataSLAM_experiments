#!/usr/bin/env python3
"""Scores a StrataSLAM map of a recording whose route through the floors is known but that has no reference
trajectory and no published floor heights, by what the route alone implies:

1. rides: the route's rides that the map records as transitions between floors, and the transitions between floors
   it records that the route does not have (false ones). A transition is the ride whose time window it overlaps most.
2. closure: a route that ends on the floor it started on must sum to zero height: the sum of the rides' heights, and
   the sum of every transition between floors the map records (the false ones too).
3. identity: the map's floors against the route's, stay by stay (a false transition leaves the route on the floor
   it was on): the route's floors that the map holds as more than one of its own (split), and the map's floors that
   hold stays on more than one of the route's (mixed).
4. coherence: with floors equally apart, every ride's height is its number of floors times one separation; the
   separation that fits best (least squares) and what each ride departs from it.

usage: score_rides.py <out.csv> name:map_dir ... --route 5 4 1 3 4 2 5 --windows 471:476 486:496 824:831 ...
       --start-ns <the recording's start>

--route: the floors in the order visited (a ride between each two). --windows: start:end of each ride, in seconds from
the recording's start, in order (nufr_accel_profile.py prints them from an IMU's raw vertical acceleration); `--margin`
seconds are allowed around each. --start-ns: the recording's start (default: the map's first keyframe).
"""
from __future__ import annotations

import argparse
import csv
import itertools
import sys
from pathlib import Path

import yaml


def load_map(map_dir: Path) -> tuple[dict[int, tuple[int, int]], list[dict], dict[int, float]]:
    """keyframe id -> (stamp_ns, floor); the transitions; floor -> altitude_m."""
    manifest = yaml.safe_load((map_dir / "manifest.yaml").read_text())
    keyframes: dict[int, tuple[int, int]] = {}
    altitude: dict[int, float] = {}
    for f in manifest["floors"]:
        d = map_dir / f["dir"]
        altitude[int(f["id"])] = float(yaml.safe_load((d / "metadata.yaml").read_text()).get("altitude_m") or 0.0)
        with open(d / "keyframes.csv") as fh:
            for row in csv.DictReader(fh):
                keyframes[int(row["id"])] = (int(row["stamp_ns"]), int(f["id"]))
    transitions = (yaml.safe_load((map_dir / manifest["transitions"]).read_text()) or {}).get("transitions") or []
    return keyframes, transitions, altitude


def score(name: str, map_dir: Path, route: list[int], windows: list[tuple[float, float]], margin: float,
          start_ns: int | None) -> dict:
    keyframes, transitions, altitude = load_map(map_dir)
    t0 = start_ns if start_ns is not None else min(s for s, _ in keyframes.values())
    order = sorted(keyframes.values())
    first_floor, last_floor = order[0][1], order[-1][1]
    rides = len(route) - 1
    assert len(windows) == rides, "one window per ride of the route"

    found = []
    for t in transitions:
        a, b = keyframes.get(int(t["kf_before"])), keyframes.get(int(t["kf_after"]))
        when = [(k[0] - t0) * 1e-9 for k in (a, b) if k is not None]
        found.append({"t0": min(when) if when else float("nan"), "t1": max(when) if when else float("nan"),
                      "type": t["type"], "from": int(t["from"]), "to": int(t["to"]), "ride": None,
                      "dz": None if t.get("delta_z") is None else float(t["delta_z"])})
    found.sort(key=lambda t: t["t0"])
    changes = [t for t in found if t["from"] != t["to"]]

    # 1. Each ride is the floor change that overlaps its window most; the changes left are false.
    matched: list[dict | None] = []
    for k, (lo, hi) in enumerate(windows):
        best, most = None, 0.0
        for t in changes:
            overlap = min(t["t1"], hi + margin) - max(t["t0"], lo - margin)
            if t["ride"] is None and overlap > most:
                best, most = t, overlap
        if best is not None:
            best["ride"] = k
        matched.append(best)
    false = [t for t in changes if t["ride"] is None]
    detected = sum(m is not None for m in matched)
    as_elevator = sum(m is not None and m["type"] == "elevator" for m in matched)

    # 2. Closure: the rides' heights, and every floor change's.
    def total(ts: list) -> float:
        return sum(t["dz"] for t in ts) if all(t is not None and t["dz"] is not None for t in ts) else float("nan")
    rides_sum, closure = total(matched), total(changes)
    route_closes = route[0] == route[-1]

    # 3. Identity: the route's floor and the map's after every floor change (a false one stays on the route's floor).
    real = route[0]
    stays = [(real, first_floor)]  # (the route's floor, the map's)
    for t in changes:
        if t["ride"] is not None:
            real = route[t["ride"] + 1]
        stays.append((real, t["to"]))
    split = sum(len({m for r, m in stays if r == f}) > 1 for f in {r for r, _ in stays})
    mixed = sum(len({r for r, m in stays if m == f}) > 1 for f in {m for _, m in stays})
    identity = "ok" if not (split or mixed) and detected == rides else f"{split} split, {mixed} mixed"

    # 4. Coherence: dz = floors * separation.
    separation = worst = float("nan")
    residuals: list[float] = []
    if detected == rides and all(m["dz"] is not None for m in matched):  # type: ignore[index]
        n = [b - a for a, b in itertools.pairwise(route)]
        dz = [m["dz"] for m in matched]  # type: ignore[index]
        separation = sum(x * y for x, y in zip(n, dz)) / sum(x * x for x in n)
        residuals = [y - x * separation for x, y in zip(n, dz)]
        worst = max(abs(r) for r in residuals)

    print(f"\n== {name}: {map_dir}")
    print(f"   floors in the map: {len(altitude)} (the route visits {len(set(route))}); transitions recorded: {len(found)}, "
          f"{len(changes)} between floors")
    for k, m in enumerate(matched):
        real_ride = f"{route[k]}->{route[k + 1]}, {windows[k][0]:.0f}-{windows[k][1]:.0f} s"
        if m is None:
            print(f"   ride {k + 1} ({real_ride}): NOT DETECTED")
        else:
            dz = "no height" if m["dz"] is None else f"{m['dz']:+.2f} m"
            extra = f", {residuals[k]:+.2f} m from {route[k + 1] - route[k]:+d} x {separation:.2f}" if residuals else ""
            print(f"   ride {k + 1} ({real_ride}): {m['type']} {m['from']}->{m['to']} at {m['t0']:.0f}-{m['t1']:.0f} s, {dz}{extra}")
    for t in false:
        dz = "no height" if t["dz"] is None else f"{t['dz']:+.2f} m"
        print(f"   FALSE: {t['type']} {t['from']}->{t['to']} at {t['t0']:.0f}-{t['t1']:.0f} s, {dz}")
    same = [t for t in found if t["from"] == t["to"]]
    if same:
        print(f"   {len(same)} transitions that stayed on their floor: "
              + ", ".join(f"{t['type']} at {t['t0']:.0f} s" for t in same))
    print("   stays (route floor on map floor): " + ", ".join(f"{r} on {m}" for r, m in stays))
    print(f"   rides {detected}/{rides} ({as_elevator} as elevator), false {len(false)}; rides sum {rides_sum:+.2f} m, "
          f"closure {closure:+.2f} m{'' if route_closes else ' (the route does not close)'}; ends on map floor "
          f"{last_floor} (started on {first_floor}); identity {identity}; separation {separation:.2f} m, "
          f"worst departure {worst:.2f} m")
    return {"name": name, "rides": rides, "detected": detected, "as_elevator": as_elevator, "false_transitions": len(false),
            "map_floors": len(altitude), "route_floors": len(set(route)), "rides_sum_m": round(rides_sum, 3),
            "closure_m": round(closure, 3), "ends_on_start_floor": int(last_floor == first_floor),
            "floors_split": split, "floors_mixed": mixed,
            "separation_m": round(separation, 3), "worst_departure_m": round(worst, 3),
            "ride_heights_m": " ".join("nan" if m is None or m["dz"] is None else f"{m['dz']:.3f}" for m in matched)}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out_csv")
    ap.add_argument("--route", type=int, nargs="+", required=True)
    ap.add_argument("--windows", nargs="+", required=True)
    ap.add_argument("--margin", type=float, default=5.0)
    ap.add_argument("--start-ns", type=int, default=None)
    ap.add_argument("maps", nargs="+", help="name:map_dir")
    a = ap.parse_args()
    windows = [(float(w.split(":")[0]), float(w.split(":")[1])) for w in a.windows]
    rows = []
    for m in a.maps:
        name, path = m.split(":", 1)
        rows.append(score(name, Path(path), a.route, windows, a.margin, a.start_ns))
    with open(a.out_csv, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"\nwrote {a.out_csv}", file=sys.stderr)


if __name__ == "__main__":
    main()
