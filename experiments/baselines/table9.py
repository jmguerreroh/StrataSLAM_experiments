#!/usr/bin/env python3
"""table9.py <evigs_results.csv> <table9_real.csv> <table9_sim.csv> <version>: rewrites StrataSLAM's columns of the
Elevator-VIGS Table 9 files in place (real: err_m in cm; sim: ate_m and ate_se3_m in cm, one decimal; "F" when the
run failed) and the version in their header comments. The other methods' columns are kept as they are."""
import csv
import io
import re
import sys

with open(sys.argv[1]) as fr:
    res = {r["seq"]: r for r in csv.DictReader(fr)}
ver = sys.argv[4]


def cm(r, k):
    return "F" if r is None or r["status"] != "ok" or not r[k] else f"{float(r[k]) * 100:.1f}"


def rewrite(path, cols):
    with open(path, newline="") as f:
        text = f.read()
    nl = "\r\n" if "\r\n" in text else "\n"
    lines = text.splitlines()
    head = [re.sub(r"StrataSLAM \d+\.\d+\.\d+", f"StrataSLAM {ver}", ln) for ln in lines if ln.startswith("#")]
    rows = list(csv.DictReader(ln for ln in lines if not ln.startswith("#")))
    for row in rows:
        for col, key in cols.items():
            row[col] = cm(res.get(row["seq"]), key)
    out = io.StringIO()
    w = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator=nl)
    w.writeheader()
    w.writerows(rows)
    with open(path, "w", newline="") as f:
        f.write(nl.join(head) + nl + out.getvalue())


rewrite(sys.argv[2], {"strataslam_their_protocol": "err_m"})
rewrite(sys.argv[3], {"strataslam_sim3": "ate_m", "strataslam_se3": "ate_se3_m"})
