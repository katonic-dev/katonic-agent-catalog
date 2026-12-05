"""Seed of the QMS for Warranty Failure Trend Report: the warranty trend scopes WFT-8801 to WFT-8803, one for each finished
item, each with its build lots and the units built in each, and its component threshold (WFT-8899 is not held), and the
history of warranty claims WCH-8901 to WCH-8923, each with the finished item, the failed component, the build lot, the
day the unit was commissioned and the day it failed.

The warranty trend rules WT-1 to WT-5 are kept here as text; the QMS works them out in systems/qms_trends.py. WCH-8907
falls before the six months, WCH-8922 has no failed component recorded and WCH-8923 names a build lot the scope does not
hold, on purpose. Every date is built from the company date.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

WT_RULES = [
    ("WT-1", "The six months",
     "The claims counted are those on the scope's finished item whose failure fell in the six months up to the company "
     "date, from the same day six months before. Earlier ones are not counted."),
    ("WT-2", "Components",
     "The claims are counted by the component that failed. A component with as many claims as the scope's component "
     "threshold, or more, is over threshold; fewer is under threshold."),
    ("WT-3", "Build lots",
     "The claims of each build lot are set against the units built in it. A claim rate of 2 per cent or more is over "
     "threshold; less is under threshold. A lot the scope does not hold has no units built, so its rate cannot be told."),
    ("WT-4", "Months in service",
     "Each component and lot is given with the months in service of its claims, from the day the unit was commissioned to "
     "the day it failed, in whole months. A claim with no failed component recorded cannot be counted by component, and "
     "cannot be told."),
    ("WT-5", "The proposal",
     "Anything over threshold: components or lots over threshold to review. Otherwise anything that cannot be told: records "
     "missing. Otherwise nothing over threshold in the six months. The quality manager reviews the report; it accepts or "
     "rejects no claim."),
]

# id, name, finished item, component threshold, build lots with the units built
SCOPES = [
    ("WFT-8801", "CP-40 centrifugal pump", "ITM-1001", 3, [("LOT-25401", 150), ("LOT-25402", 200), ("LOT-25403", 80)]),
    ("WFT-8802", "CP-65 centrifugal pump", "ITM-1002", 3, [("LOT-25411", 60), ("LOT-25412", 90)]),
    ("WFT-8803", "GV-50 gate valve", "ITM-1003", 3, [("LOT-25421", 120)]),
]

# id, finished item, failed component, build lot, days ago commissioned, days ago failed
HISTORY = [
    ("WCH-8901", "ITM-1001", "ITM-2204", "LOT-25401", 200, 20),
    ("WCH-8902", "ITM-1001", "ITM-2204", "LOT-25401", 250, 45),
    ("WCH-8903", "ITM-1001", "ITM-2204", "LOT-25401", 300, 90),
    ("WCH-8904", "ITM-1001", "ITM-2204", "LOT-25402", 280, 122),
    ("WCH-8905", "ITM-1001", "ITM-2205", "LOT-25402", 403, 60),
    ("WCH-8906", "ITM-1001", "ITM-2202", "LOT-25403", 150, 31),
    ("WCH-8907", "ITM-1001", "ITM-2204", "LOT-25401", 400, 220),
    ("WCH-8911", "ITM-1002", "ITM-2214", "LOT-25411", 101, 17),
    ("WCH-8912", "ITM-1002", "ITM-2205", "LOT-25412", 210, 52),
    ("WCH-8921", "ITM-1003", "ITM-2223", "LOT-25421", 180, 25),
    ("WCH-8922", "ITM-1003", None, "LOT-25421", 262, 40),
    ("WCH-8923", "ITM-1003", "ITM-2223", "LOT-25429", 332, 75),
]


def build_trends(today: date) -> dict:
    return {
        "qms_wt_rules": {rid: {"id": rid, "title": t, "text": x} for rid, t, x in WT_RULES},
        "qms_wt_scopes": {i: {"id": i, "name": n, "item_id": item, "component_threshold": th,
                              "lots": [{"lot": lot, "units_built": u} for lot, u in lots], "manager_id": "EMP-415"}
                          for i, n, item, th, lots in SCOPES},
        "qms_warranty_history": {i: {"id": i, "item_id": item, "component_id": comp, "build_lot": lot,
                                     "commissioned_on": d_ago(today, comm), "failed_on": d_ago(today, failed),
                                     "status": "closed"}
                                 for i, item, comp, lot, comm, failed in HISTORY},
    }
