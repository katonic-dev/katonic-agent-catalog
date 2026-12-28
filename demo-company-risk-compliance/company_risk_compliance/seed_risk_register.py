"""Seed of the register part of the risk system: the risks of each risk unit, RXR-1 to RXR-19, the key risk indicators
with their readings, RXK-1 to RXK-6, and the incident log, RXI-1 to RXI-4.

A risk belongs to a unit, has an owner and the controls of the control library that treat it, and the day it was last
reviewed. An indicator belongs to a risk and has a threshold and a reading at each month end. An incident is logged
against a risk. Every agent of the risk system reads these records; none changes them.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

# risk, unit, title, category, owner, controls, last reviewed and added (days before the company date)
RISKS = [
    ("RXR-1", "RXU-1", "Injury at the presses", "health and safety", "EMP-3024", ["RXC-13"], 91, 900),
    ("RXR-2", "RXU-1", "A batch dispatched with a defect", "product quality", "EMP-3025", ["RXC-7"], 91, 1100),
    ("RXR-3", "RXU-1", "A press breakdown stops a line", "operations", "EMP-3024", ["RXC-14"], 91, 700),
    ("RXR-4", "RXU-2", "A forklift collision in the warehouse", "health and safety", "EMP-3034", ["RXC-8"], 91, 800),
    ("RXR-5", "RXU-2", "Late deliveries to key accounts", "operations", "EMP-2981", ["RXC-15"], 91, 640),
    ("RXR-6", "RXU-2", "Stock damaged in storage", "operations", "EMP-3033", ["RXC-15"], 380, 1200),
    ("RXR-7", "RXU-4", "Payment to a fraudulent supplier bank account", "fraud", "EMP-3003", ["RXC-2", "RXC-1"], 91, 1000),
    ("RXR-8", "RXU-4", "A misstatement in the monthly accounts", "financial reporting", "EMP-3011", ["RXC-4", "RXC-5"], 365,
     1300),
    ("RXR-9", "RXU-4", "Fraudulent supplier bank account payment", "fraud", "EMP-3006", ["RXC-2"], 200, 200),
    ("RXR-10", "RXU-4", "A tax return filed late", "compliance", "EMP-3151", [], 91, 500),
    ("RXR-11", "RXU-5", "A supplier fails to deliver direct materials", "supply", "EMP-3020", ["RXC-16"], 91, 950),
    ("RXR-12", "RXU-5", "A single source for galvanising", "supply", "EMP-3021", ["RXC-11"], 50, 50),
    ("RXR-13", "RXU-5", "Bribery in the award of a contract", "conduct", "EMP-3020", ["RXC-17"], 91, 1000),
    ("RXR-14", "RXU-6", "Loss of the finance system", "technology", "EMP-3018", ["RXC-9"], 91, 1000),
    ("RXR-15", "RXU-6", "Unauthorised access to the finance system", "technology", "EMP-3018", ["RXC-3"], 91, 1000),
    ("RXR-16", "RXU-6", "Access kept by a leaver", "technology", "EMP-3019", ["RXC-6"], 91, 600),
    ("RXR-17", "RXU-3", "An installation job started with defective brackets", "product quality", "EMP-3046", ["RXC-7"], 365,
     900),
    ("RXR-18", "RXU-3", "A fall from height on a customer's site", "health and safety", "EMP-3047", [], 91, 900),
    ("RXR-19", "RXU-3", "A job stopped because fittings are short", "operations", "EMP-3046", ["RXC-15"], 91, 50),
]

# The month-end readings of every indicator, days before the company date.
READ_ON = (152, 122, 91, 61, 30, 2)
# indicator, risk, title, threshold (over it is a breach), the readings in the order of READ_ON
INDICATORS = [
    ("RXK-1", "RXR-1", "Lost-time injuries in the month", 0, (0, 0, 0, 0, 1, 1)),
    ("RXK-2", "RXR-2", "Batches returned by customers in the month", 3, (1, 2, 2, 3, 2, 2)),
    ("RXK-3", "RXR-4", "Forklift near misses in the month", 5, (2, 4, 3, 4, 4, 5)),
    ("RXK-4", "RXR-14", "Hours the finance system was down in the month", 4, (2, 0, 1, 0, 1, 0)),
    ("RXK-5", "RXR-7", "Bank detail changes with no call-back record in the month", 0, (0, 0, 0, 1, 2, 2)),
    ("RXK-6", "RXR-11", "Direct-material deliveries late in the month", 4, (3, 2, 2, 5, 6, 6)),
]

# incident, risk, logged (days before the company date), title, loss in USD
INCIDENTS = [
    ("RXI-1", "RXR-1", 40, "A lost-time injury at press 4: a hand caught while clearing a jam", 0),
    ("RXI-2", "RXR-2", 91, "A batch of brackets returned for a coating defect", 3400),
    ("RXI-3", "RXR-6", 20, "Pallets of fittings crushed in aisle 6", 12800),
    ("RXI-4", "RXR-11", 25, "A coil delivery missed, and the press shop slowed for two shifts", 21500),
]


def build(today: date) -> dict:
    return {
        "rk_risks": {r: {"id": r, "unit_id": u, "title": t, "category": c, "owner_id": o, "control_ids": list(k),
                         "last_reviewed_on": d_ago(today, rev), "added_on": d_ago(today, add), "status": "open"}
                     for r, u, t, c, o, k, rev, add in RISKS},
        "rk_indicators": {i: {"id": i, "risk_id": r, "title": t, "threshold": th, "breach_when": "over the threshold",
                              "readings": [{"on": d_ago(today, n), "value": v} for n, v in zip(READ_ON, vals)]}
                          for i, r, t, th, vals in INDICATORS},
        "rk_incidents": {i: {"id": i, "risk_id": r, "logged_on": d_ago(today, n), "title": t, "loss_usd": loss}
                         for i, r, n, t, loss in INCIDENTS},
    }


def counts(d: dict) -> dict:
    return {"risks": len(d.get("rk_risks", {})), "key risk indicators": len(d.get("rk_indicators", {})),
            "incidents": len(d.get("rk_incidents", {}))}


EVENTS: dict = {}
