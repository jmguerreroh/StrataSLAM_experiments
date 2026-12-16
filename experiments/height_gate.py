#!/usr/bin/env python3
"""Partition against a single map guarded by a metric height gate (Table II).

    height_gate.py <build dir> <out dir> [--jobs 16] [--summary-only] [--variants part,single,gate]

Runs, with the scenario runner of <build dir>/strataslam_sim, each case three ways: the partition (default), a
single map (`--no-partition`, the S04 control) and a single map with a 1.5 m height gate (`--no-partition
--height-gate 1.5`: loop candidates whose keyframes' altitudes differ by more than 1.5 m are dropped before the
place-recognition database keeps its best ones; heights of the optimized map). Wrong heights come from a biased
accelerometer (`--accel-bias`, sigma per axis in m/s^2, default 0.02: rides mis-measured) or from a vertical drift
of the odometry (`--vertical-drift`, metres per metre walked: stairs, ramps and floors); `--no-height-sensors`
removes the IMU and the barometer. Writes
<out dir>/height_gate.csv (the paper's data/height_gate.csv); the one-sided tests ask whether the gate collapses in
more seeds than the partition: exact McNemar on the seeds paired (the papers' p), and Fisher as if they were not. Aborted runs are reported and left out of the means.
"""
import argparse
import csv
import json
import math
import statistics as st
import subprocess
import sys
from pathlib import Path

GATE = "--no-partition --height-gate 1.5"
THREE = {"part": "", "single": "--no-partition", "gate": GATE}


def two(extra):
    return {"part": extra, "gate": f"{GATE} {extra}"}


# (case name, scenarios, seeds, {variant: runner args}); variants: part, single, gate.
CASES = [
    ("none", "S03,S05,S06,S07,S11,S15,S16,S17", "1001-1020", THREE),
    ("no IMU/baro", "S06", "1001-1020", {k: f"{v} --no-height-sensors".strip() for k, v in THREE.items()}),
    ("accel bias 0.3", "S06", "1001-1080", two("--accel-bias 0.3")),
    ("accel bias 0.45", "S06,S11,S15", "1001-1080", two("--accel-bias 0.45")),
    ("accel bias 0.6", "S06,S15", "1001-1020", two("--accel-bias 0.6")),
] + [(f"drift {d}", "S03,S16,S17", "1001-1020", two(f"--vertical-drift {d}")) for d in ("-0.02", "-0.01", "0.01", "0.02")]


def run(build, out, jobs, only):
    runner = Path(build) / "strataslam_sim" / "strataslam_scenario_runner"
    seeds_py = Path(__file__).resolve().parents[1] / "StrataSLAM" / "scripts" / "run_seeds.py"
    for name, scen, seeds, variants in CASES:
        for var, args in variants.items():
            if only and var not in only:
                continue
            stem = out / f"{name.replace(' ', '_').replace('/', '')}_{var}"
            cmd = [sys.executable, str(seeds_py), "--runner", str(runner), "--seeds", seeds, "--scenarios", scen,
                   "--jobs", str(jobs), "--out", f"{stem}.jsonl", "--table", f"{stem}.md"]
            if args:
                cmd.append(f"--runner-args={args}")
            print(" ".join(cmd), flush=True)
            with open(f"{stem}.log", "w") as log:
                subprocess.run(cmd, check=False, stdout=log, stderr=subprocess.STDOUT)


def stats(rows):
    ok = [r for r in rows if "collapse_rate" in r["values"]]
    col = [r["values"]["collapse_rate"] for r in ok]
    mean = lambda k: st.mean(r["values"][k] for r in ok) if ok else math.nan
    return {"n": len(ok), "aborted": len(rows) - len(ok), "collapse": st.mean(col) if col else math.nan,
            "seeds": sum(c > 0 for c in col), "loops": mean("loops_accepted"), "levels": mean("floors")}


def fisher_greater(a, n1, b, n2):
    """P(the second group has >= b of the a+b collapsing seeds), fixed margins."""
    k = a + b
    return sum(math.comb(n2, x) * math.comb(n1, k - x) for x in range(b, min(k, n2) + 1)) / math.comb(n1 + n2, k)


def mcnemar_greater(gate_rows, part_rows):
    """Exact one-sided McNemar p that the gate collapses in more seeds: each seed is run with both guards, so the pairs
    are matched and only the seeds where one collapses and the other does not count."""
    collapsed = lambda rows: {r["seed"]: r["values"]["collapse_rate"] > 0 for r in rows if "collapse_rate" in r["values"]}
    g, p = collapsed(gate_rows), collapsed(part_rows)
    seeds = g.keys() & p.keys()
    b = sum(g[s] and not p[s] for s in seeds)
    c = sum(p[s] and not g[s] for s in seeds)
    return sum(math.comb(b + c, x) for x in range(b, b + c + 1)) / 2 ** (b + c) if b + c else 1.0


def summarize(out):
    rows = []
    for name, scen, _, variants in CASES:
        for sc in scen.split(","):
            s, raw = {}, {}
            for var in variants:
                f = out / f"{name.replace(' ', '_').replace('/', '')}_{var}.jsonl"
                raw[var] = [r for r in map(json.loads, f.read_text().splitlines()) if r["scenario"] == sc]
                s[var] = stats(raw[var])
            p, g, single = s["part"], s["gate"], s.get("single")
            fisher = fisher_greater(p["seeds"], p["n"], g["seeds"], g["n"])
            rows.append({
                "scenario": sc, "condition": name, "seeds": p["n"] + p["aborted"],
                "partition_collapse": round(p["collapse"], 4), "partition_seeds_collapsed": p["seeds"],
                "partition_loops": round(p["loops"], 1), "partition_levels": round(p["levels"], 2),
                "single_map_collapse": round(single["collapse"], 4) if single else "",
                "single_map_seeds_collapsed": single["seeds"] if single else "",
                "gate_collapse": round(g["collapse"], 4), "gate_seeds_collapsed": g["seeds"],
                "gate_loops": round(g["loops"], 1), "gate_runs_aborted": g["aborted"],
                "fisher_p_gate_more": round(fisher, 4),
                "mcnemar_p_gate_more": round(mcnemar_greater(raw["gate"], raw["part"]), 4)})
            print(rows[-1])
    with open(out / "height_gate.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("build")
    ap.add_argument("out")
    ap.add_argument("--jobs", type=int, default=16)
    ap.add_argument("--summary-only", action="store_true")
    ap.add_argument("--variants", default="", help="comma-separated subset to run (part,single,gate); all by default")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    if not a.summary_only:
        run(a.build, out, a.jobs, set(filter(None, a.variants.split(","))))
    summarize(out)
