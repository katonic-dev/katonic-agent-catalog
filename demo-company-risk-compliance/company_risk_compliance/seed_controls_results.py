"""Seed of the results part of the control testing system: the results of the tests done, RXT-61 and RXT-62, and the
issue tracker, RXJ-1 to RXJ-3.

A test result names the control tested, the day it was tested and what the control tester recorded. An issue is
raised against a control, has an owner, and is open until the day it is closed. Every agent that reads test results or
issues reads these records; none changes them.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

# test, control, tested (days before the company date), the result the control tester recorded
RESULTS = [
    ("RXT-61", "RXC-2", 45, "exceptions found: 2 of the 25 bank detail changes sampled have no call-back record"),
    ("RXT-62", "RXC-9", 95, "effective: the finance system was restored from its backup within the target time"),
]

# issue, control, title, owner, opened and closed (days before the company date; None: still open)
ISSUES = [
    ("RXJ-1", "RXC-14", "Planned maintenance of press 2 not done in the month", "EMP-3030", 30, None),
    ("RXJ-2", "RXC-2", "No call-back record for two bank detail changes", "EMP-3006", 44, None),
    ("RXJ-3", "RXC-8", "Two forklift licences past their renewal date", "EMP-3034", 120, 60),
]


def build(today: date) -> dict:
    return {
        "ct_test_results": {t: {"id": t, "control_id": c, "tested_on": d_ago(today, n), "result": r}
                            for t, c, n, r in RESULTS},
        "ct_issues": {i: {"id": i, "control_id": c, "title": t, "owner_id": o, "opened_on": d_ago(today, op),
                          "closed_on": d_ago(today, cl) if cl is not None else None,
                          "status": "closed" if cl is not None else "open"}
                      for i, c, t, o, op, cl in ISSUES},
    }


def counts(d: dict) -> dict:
    return {"test results": len(d.get("ct_test_results", {})), "issues": len(d.get("ct_issues", {}))}


EVENTS: dict = {}
