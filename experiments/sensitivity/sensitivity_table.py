#!/usr/bin/env python3
"""Sensitivity of the Elevator-VIGS results to the floor manager's thresholds (each scaled by 0.5, 0.75, 1.25, 1.5).

    sensitivity_table.py <runs dir> > ../data/sensitivity.csv

<runs dir>/<variant>/results.csv come from run_all.sh: elevator_vigs_batch.py with the experiments' StrataSLAM
patched by threshold_scales.patch and STRATA_SENS_<NAME>=<scale>; `base` is every scale at 1 (it reproduces
data/evigs_results.csv). Per variant: one-way and round-trip height error (sum of |err| over the real
sequences), simulated ATE (sum), sequences mapped with their true number of levels (simulated: against the truth;
real: 2), failed sequences, sequences changed against the base, and the largest change of one sequence's error;
sequences whose error changes by more than 1 m, and whose number of levels changes.
"""
import csv
import sys
from pathlib import Path


def load(p: Path) -> dict:
    return {r["seq"]: r for r in csv.DictReader(open(p / "results.csv"))}


def f(r, k):
    try:
        return float(r[k])
    except (KeyError, TypeError, ValueError):
        return None


def summary(rows: dict, base: dict) -> dict:
    s = {"oneway_err_sum": 0.0, "roundtrip_err_sum": 0.0, "sim_ate_sum": 0.0, "levels_ok": 0, "failed": 0,
         "changed": 0, "max_change_m": 0.0, "max_change_seq": "", "changed_1m": 0, "levels_changed": 0}
    for seq, r in rows.items():
        if r["status"] != "ok":
            s["failed"] += 1
            continue
        true_lv = int(r["true_levels"]) if r["true_levels"] else 2
        s["levels_ok"] += int(r["levels"]) == true_lv
        if r["kind"] == "one-way":
            s["oneway_err_sum"] += abs(f(r, "err_m"))
        elif r["kind"] == "round trip":
            s["roundtrip_err_sum"] += abs(f(r, "err_m"))
        else:
            s["sim_ate_sum"] += f(r, "ate_m")
        b = base.get(seq)
        key = "ate_m" if r["kind"] == "sim" else "err_m"
        if b and (b["levels"] != r["levels"] or b[key] != r[key]):
            s["changed"] += 1
            d = abs(abs(f(r, key)) - abs(f(b, key))) if f(b, key) is not None else float("inf")
            s["changed_1m"] += d > 1.0
            s["levels_changed"] += b["levels"] != r["levels"]
            if d > s["max_change_m"]:
                s["max_change_m"], s["max_change_seq"] = d, seq
    return s


def main():
    runs = Path(sys.argv[1])
    base = load(runs / "base")
    w = csv.writer(sys.stdout)
    cols = ["oneway_err_sum", "roundtrip_err_sum", "sim_ate_sum", "levels_ok", "failed", "changed", "max_change_m",
            "max_change_seq", "changed_1m", "levels_changed"]
    w.writerow(["variant"] + cols)
    for d in sorted(p for p in runs.iterdir() if (p / "results.csv").exists()):
        s = summary(load(d), base)
        w.writerow([d.name] + [f"{s[c]:.3f}" if isinstance(s[c], float) else s[c] for c in cols])


if __name__ == "__main__":
    main()
