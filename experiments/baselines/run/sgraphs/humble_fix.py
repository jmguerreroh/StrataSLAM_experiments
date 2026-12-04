#!/usr/bin/env python3
"""Make a Jazzy sqlite3 bag readable by Humble: QoS in Humble's numeric form (empty = defaults for sensors;
transient_local for /tf_static), and drop metadata.yaml so that Humble's `ros2 bag reindex` writes its own.

    humble_fix.py <bag dir>
"""
import sqlite3
import sys
from pathlib import Path

d = Path(sys.argv[1])
TF_STATIC = ("- history: 1\n  depth: 1\n  reliability: 1\n  durability: 1\n  deadline:\n    sec: 2147483647\n"
             "    nsec: 4294967295\n  lifespan:\n    sec: 2147483647\n    nsec: 4294967295\n  liveliness: 1\n"
             "  liveliness_lease_duration:\n    sec: 2147483647\n    nsec: 4294967295\n"
             "  avoid_ros_namespace_conventions: false")
for db in d.glob("*.db3"):
    c = sqlite3.connect(db)
    for (name,) in c.execute("SELECT name FROM topics").fetchall():
        c.execute("UPDATE topics SET offered_qos_profiles=? WHERE name=?",
                  (TF_STATIC if name == "/tf_static" else "", name))
    c.commit()
    c.close()
(d / "metadata.yaml").rename(d / "metadata.jazzy.yaml")
print("fixed", d)
