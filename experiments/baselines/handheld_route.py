#!/usr/bin/env python3
"""Loop closures between floors in the hand-held run portable_20261117_072640, for StrataSLAM maps.

    handheld_route.py <map> [<map> ...]  > rows.csv

The floor of each instant comes from the run's own camera images (room signs L32xx, L31xx, L30xx and the basement
doors 3S1; the run starts and ends in the same room): ROUTE, in seconds from the bag start, None on stairs and in
the elevator. A loop closure is cross-floor when both ends lie on known, different floors. For a map with several
levels, also writes how many keyframes of each real floor each level holds.
"""
import csv
import sys
from collections import Counter
from pathlib import Path

T0 = 1794896800.522446186  # bag start, s
ROUTE = [(0, 60, 'F1'), (60, 75, None), (75, 318, 'F2'), (318, 340, None), (340, 522, 'F1'), (522, 565, None),
         (565, 692, 'S'), (692, 725, None), (725, 858, 'F0'), (858, 883, None), (883, 894, 'S'), (894, 936, None),
         (936, 1016, 'F1')]


def floor(t):
    return next((f for a, b, f in ROUTE if a <= t - T0 < b), None)


def load(mapdir):
    kf, loops = {}, []
    for d in sorted(Path(mapdir).glob("floor_*")):
        k = int(d.name.split("_")[1])
        for r in csv.DictReader((d / "keyframes.csv").read_text().splitlines()):
            kf[int(r["id"])] = (int(r["stamp_ns"]) * 1e-9, k)
        loops += [(int(e["from"]), int(e["to"])) for e in csv.DictReader((d / "edges.csv").read_text().splitlines())
                  if e["type"] == "loop"]
    return kf, sorted(set(loops))


def main():
    w = csv.writer(sys.stdout, lineterminator='\n')
    w.writerow(["map", "levels", "loops", "known", "cross_floor", "pairs", "level_floors"])
    for m in sys.argv[1:]:
        kf, loops = load(m)
        known = [(a, b) for a, b in loops if floor(kf[a][0]) and floor(kf[b][0])]
        cross = [(a, b) for a, b in known if floor(kf[a][0]) != floor(kf[b][0])]
        pairs = Counter("-".join(sorted((floor(kf[a][0]), floor(kf[b][0])))) for a, b in cross)
        lv = {}
        for t, k in kf.values():
            if floor(t):
                lv.setdefault(k, Counter())[floor(t)] += 1
        w.writerow([Path(m).name, len(lv), len(loops), len(known), len(cross),
                    " ".join(f"{p}:{n}" for p, n in sorted(pairs.items())),
                    " ".join(f"{k}=" + "+".join(f"{f}:{n}" for f, n in sorted(c.items())) for k, c in sorted(lv.items()))])


if __name__ == "__main__":
    main()
