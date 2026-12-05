"""Seed of the CMMS for Repeat Failure Asset Review: the reliability review scopes RFR-8601 to RFR-8603, each a set of lines
(RFR-8699 is not held), and the history of corrective work orders MWH-8501 to MWH-8533, each with its asset, failure
code, the day of the failure, the downtime recorded and the cost.

The repeat failure rules RF-1 to RF-5 are kept here as text; the CMMS works them out in systems/cmms_failures.py. Every
date is built from the company date.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

RF_RULES = [
    ("RF-1", "The 12 months",
     "The corrective work orders counted are those on the assets of the scope's lines whose failure fell in the 12 months "
     "up to the company date, from the same day a year before. Earlier ones are not counted."),
    ("RF-2", "Repeat failures",
     "The work orders are grouped by asset and failure code. Three or more failures of one code on one asset are a repeat "
     "failure; fewer are under the count."),
    ("RF-3", "Time between failures and cost",
     "Each group is given with its failures, the average days between them, the downtime recorded and the cost, in total."),
    ("RF-4", "Work orders with no failure code",
     "A work order with no failure code cannot be grouped, and its asset's repeats cannot be told from it."),
    ("RF-5", "The proposal",
     "Any repeat failure: assets with repeat failures to review. Otherwise anything that cannot be told: records missing. "
     "Otherwise no repeat failure in the 12 months. The reliability review is the maintenance planner's; the list proposes "
     "no fix and raises no work order."),
]

SCOPES = [
    ("RFR-8601", "Ostler Lane machining and assembly", "PLT-1", ["LN-11", "LN-12"]),
    ("RFR-8602", "Ostler Lane test and paint", "PLT-1", ["LN-13"]),
    ("RFR-8603", "Fenmarch Works", "PLT-2", ["LN-21", "LN-22"]),
]

# id, asset, failure code, days ago, downtime hours, cost, words
HISTORY = [
    ("MWH-8501", "AST-5001", "BELT-WORN", 20, "3.0", "410.00", "Spindle belt glazed and slipping."),
    ("MWH-8502", "AST-5001", "BELT-WORN", 95, "4.5", "520.00", "Spindle belt worn through on one rib."),
    ("MWH-8503", "AST-5001", "BELT-WORN", 171, "2.5", "380.00", "Spindle belt squeal, belt replaced."),
    ("MWH-8504", "AST-5001", "BELT-WORN", 262, "3.5", "450.00", "Spindle belt cracked at the check."),
    ("MWH-8511", "AST-5002", "COOL-BLOCK", 40, "1.5", "190.00", "Coolant nozzle block clogged with fines."),
    ("MWH-8512", "AST-5002", "COOL-BLOCK", 150, "2.0", "240.00", "Coolant nozzle block replaced."),
    ("MWH-8513", "AST-5011", "BRAKE-WEAR", 60, "6.0", "1150.00", "Hoist brake lining worn to its limit."),
    ("MWH-8521", "AST-5003", "PRV-LEAK", 33, "5.0", "640.00", "Relief valve weeping at test pressure."),
    ("MWH-8522", "AST-5003", "PRV-LEAK", 118, "4.0", "610.00", "Relief valve seat worn."),
    ("MWH-8523", "AST-5003", "PRV-LEAK", 367, "4.5", "590.00", "Relief valve leaking at the seat."),
    ("MWH-8524", "AST-5004", "BRG-NOISE", 80, "3.0", "330.00", "Fan bearing noisy, bearing replaced."),
    ("MWH-8531", "AST-5007", "HYD-LEAK", 90, "2.5", "280.00", "Press cylinder rod seal leaking."),
    ("MWH-8532", "AST-5007", "HYD-LEAK", 300, "3.0", "300.00", "Press cylinder seals replaced."),
    ("MWH-8533", "AST-5009", None, 45, "8.0", "1420.00", "Mixer stopped; gearbox opened and refilled."),
]


def build_failures(today: date) -> dict:
    return {
        "cmms_rf_rules": {rid: {"id": rid, "title": t, "text": x} for rid, t, x in RF_RULES},
        "cmms_rf_scopes": {i: {"id": i, "name": n, "plant_id": p, "line_ids": list(ls), "planner_id": "EMP-409"}
                           for i, n, p, ls in SCOPES},
        "cmms_wo_history": {i: {"id": i, "asset_id": a, "failure_code": c, "failed_on": d_ago(today, ago),
                                "downtime_hours": dt, "cost": cost, "currency": "GBP", "words": w, "status": "closed"}
                            for i, a, c, ago, dt, cost, w in HISTORY},
    }
