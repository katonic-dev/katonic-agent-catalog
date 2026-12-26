"""Seed of the access part of the data warehouse: the check rules DT-AR-1 to DT-AR-4, the access policy by
classification (DTZ-1 to DTZ-3) and the access requests DTY-801 to DTY-809, each for read access to one table.

The policy says, for each classification, which departments may be granted read access, for how long at most, who
approves, and, for personal data, which personal columns each purpose needs. Data Set Access Request Check reads one
request with the policy measured against it. DTY-805 to DTY-809 are for the customer service tables: they are the
requests a named member of staff decides on (systems/warehouse_decisions.py).
"""

from __future__ import annotations

from datetime import date

from .seed_common import at

RULES = [
    ("DT-AR-1", "Policy", "The access policy allows the request where the requester's department is one the policy "
     "lists for the table's classification."),
    ("DT-AR-2", "Least access", "The least access is the columns asked, all of the table's columns where all are asked, "
     "less every personal column the stated purpose does not need. Where it is less than was asked, it is narrower."),
    ("DT-AR-3", "Duration", "The access asked is within the policy where its days are no more than the most the policy "
     "allows for the classification. Exactly the most is within."),
    ("DT-AR-4", "Approvals", "The approvals required are the data owner of the table and, for restricted data, the data "
     "governance lead, and for personal data, the privacy steward."),
]

# policy row, classification, departments allowed, most days, approvers beyond the data owner
POLICY = [
    ("DTZ-1", "internal", "every department", 365, []),
    ("DTZ-2", "restricted", ["DEP-11", "DEP-13", "DEP-25"], 180, ["EMP-3723"]),
    ("DTZ-3", "personal", ["DEP-12", "DEP-13", "DEP-20", "DEP-21"], 90, ["EMP-3731"]),
]
# the personal columns each purpose needs
PURPOSES = {"reporting": [], "customer contact": ["Name", "Email", "Phone"], "payroll": ["EmployeeId"]}
STATUS = "awaiting the data owner"

# request, requester, table, columns asked (None for all), purpose, days, days back, clock
REQUESTS = [
    ("DTY-801", "EMP-3039", "DTT-13", None, "reporting", 90, 0, "08:40"),
    ("DTY-802", "EMP-3021", "DTT-15", ["AccountCode", "Amount", "CostCentre"], "reporting", 30, 1, "15:20"),
    ("DTY-803", "EMP-3043", "DTT-13", ["CustomerId", "Name", "Email"], "customer contact", 120, 0, "09:10"),
    ("DTY-804", "EMP-3050", "DTT-20", None, "reporting", 180, 2, "11:00"),
    ("DTY-805", "EMP-3040", "DTT-24", ["CaseId", "Name", "Phone"], "customer contact", 90, 0, "09:30"),
    ("DTY-806", "EMP-3055", "DTT-24", ["CaseId", "Topic"], "reporting", 60, 0, "09:40"),
    ("DTY-807", "EMP-3041", "DTT-24", None, "reporting", 120, 1, "14:00"),
    ("DTY-808", "EMP-3731", "DTT-24", ["CaseId", "Topic"], "reporting", 30, 1, "16:10"),
    ("DTY-809", "EMP-3050", "DTT-25", ["CallbackId", "ContactName", "Region"], "reporting", 365, 0, "10:20"),
]


def build(today: date) -> dict:
    return {
        "wh_access_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "wh_access_policy": {p: {"id": p, "classification": c, "departments": deps, "most_days": most,
                                 "approvers": list(more), "purposes": PURPOSES if c == "personal" else None}
                             for p, c, deps, most, more in POLICY},
        "wh_access_requests": {r: {"id": r, "requested_by": who, "table_id": t, "columns": list(cols) if cols else None,
                                   "purpose": purpose, "days": days, "requested_at": at(today, back, clock),
                                   "status": STATUS}
                               for r, who, t, cols, purpose, days, back, clock in REQUESTS},
    }


def counts(d: dict) -> dict:
    return {"access requests": len(d.get("wh_access_requests", {}))}


def _arrive(store, n: int):
    """A new request for read access to sales.Customers for reporting."""
    rid = f"DTY-{901 + n}"
    store.data["wh_access_requests"][rid] = {"id": rid, "requested_by": "EMP-3039", "table_id": "DTT-13",
                                             "columns": None, "purpose": "reporting", "days": 90,
                                             "requested_at": at(store.settings.company_today, 0, "10:00"),
                                             "status": STATUS}
    return rid, f"An access request, {rid}, was made for DTT-13 sales.Customers. It awaits the data owner."


EVENTS = {"access-request": _arrive}
