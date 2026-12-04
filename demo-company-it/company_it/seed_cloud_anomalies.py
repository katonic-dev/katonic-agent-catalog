"""Seed of the cost anomalies part of the cloud system: the cost anomaly rules IT-CA-1 to IT-CA-4, the daily cost
lines CSL-1 to CSL-9, the deployments DPL-7701 to DPL-7703, one tag change, and the daily cost reports CDR-8701 to
CDR-8705.

A cost line is what one cost centre's resources cost in one cloud account, day by day: the provider adds up the cost
of every resource that carries the cost centre tag, and keeps one line for the resources that carry none. A deployment
is a change the cloud engineer made to an account, with the cost centres of the resources it touched. A tag change is a
change of the cost centre tag of one resource. A daily cost report is what the provider writes for one account and one
day: it lists, by id, each cost line whose cost that day was 25% or more above the average of the days before. The
rules are ITP-17 and ITP-25.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from .seed_common import d_ago

RULES = [
    ("IT-CA-1", "The expected range", "The expected cost of a cost centre in an account for a day is the average of its "
     "cost on the 14 days before. A cost more than 25% above it, and USD 20 or more above it, breaks the range. (ITP-25)"),
    ("IT-CA-2", "A deployment", "A deployment to the account that touched resources tagged with the cost centre, made on "
     "the day or on one of the 2 days before, matches the cost. (ITP-25)"),
    ("IT-CA-3", "A tag change", "A change of the cost centre tag of a resource in the account to the cost centre, made "
     "on the day or the day before, matches the cost. (ITP-25)"),
    ("IT-CA-4", "The owner", "The note on a cost that breaks its range goes to the manager of the cost centre. A cost "
     "with no cost centre tag, or with a tag that names no cost centre, goes to the owner of its account. (ITP-17, "
     "ITP-25)"),
]
WINDOW = 14
ABOVE_PERCENT = 25
ABOVE_USD = 20
DEPLOY_DAYS = 2
TAG_DAYS = 1
DAYS_KEPT = 16

# what a usual day differs by, in USD, over 14 days: it adds up to nothing, so the average of 14 days is the usual cost
WOBBLE = (0.4, -0.4, 0.9, -0.9, 0.0, 0.3, -0.3, 1.2, -1.2, 0.6, -0.6, 0.0, 0.5, -0.5)

# line, account, cost centre tag (None: no tag), the cost of a usual day, the days it has had a cost (None: every day
# kept), the days that were not usual {days back from the company date: cost}
LINES = [
    ("CSL-1", "CLA-1", "CC-125", 60.00, None, {1: 96.00}),
    ("CSL-2", "CLA-1", "CC-121", 40.00, None, {1: 50.00}),
    ("CSL-3", "CLA-1", "CC-122", 22.00, None, {1: 44.00}),
    ("CSL-4", "CLA-2", "CC-106", 30.00, None, {1: 39.00}),
    ("CSL-5", "CLA-2", None, 9.20, None, {2: 46.00}),
    ("CSL-6", "CLA-3", "CC-106", 48.00, None, {1: 68.00}),
    ("CSL-7", "CLA-4", "CC-102", 78.00, None, {}),
    ("CSL-8", "CLA-4", "CC-127", 36.86, 14, {1: 73.72}),
    ("CSL-9", "CLA-4", "CC-140", 11.40, None, {1: 14.82}),
]

# deployment, account, days back from the company date, who made it, what it was, the cost centres of the resources
# it touched
DEPLOYMENTS = [
    ("DPL-7701", "CLA-1", 3, "EMP-3606", "field service app release 4.12, with the route export moved from nightly to "
     "hourly", ["CC-125"]),
    ("DPL-7702", "CLA-3", 4, "EMP-3606", "build runners moved to a larger disk", ["CC-106"]),
    ("DPL-7703", "CLA-2", 2, "EMP-3606", "customer portal staging refreshed from production", ["CC-106"]),
]

# tag change, resource, the cost centre tag before (None: it carried none) and after, days back, who changed it
TAG_CHANGES = [("TGC-7801", "CRS-5106", None, "CC-122", 2, "EMP-3606")]

# report, account, the day it is for in days back from the company date, the cost lines it lists
REPORTS = [
    ("CDR-8701", "CLA-1", 1, ["CSL-1", "CSL-2", "CSL-3"]),
    ("CDR-8702", "CLA-3", 1, ["CSL-6"]),
    ("CDR-8703", "CLA-2", 1, ["CSL-4"]),
    ("CDR-8704", "CLA-4", 1, ["CSL-8", "CSL-9"]),
    ("CDR-8705", "CLA-2", 2, ["CSL-5"]),
]
ARRIVAL_ACCOUNTS = ["CLA-1", "CLA-3", "CLA-4"]


def costs_of(line: dict) -> dict:
    return {c["day"]: c["cost"] for c in line["days"]}


def days_before(day: str, n: int) -> list:
    """The n days before a day, the nearest first."""
    return [d_ago(date.fromisoformat(day), k) for k in range(1, n + 1)]


def listed(lines: list, account: str, day: str) -> list:
    """What the provider's report lists: the lines of the account whose cost that day was 25% or more above the average
    of the days before that have a cost."""
    out = []
    for line in lines:
        if line["cloud_account_id"] != account:
            continue
        costs = costs_of(line)
        have = [Decimal(str(costs[x])) for x in days_before(day, WINDOW) if x in costs]
        if day not in costs or not have:
            continue
        average = sum(have) / len(have)
        if (Decimal(str(costs[day])) - average) * 100 >= average * ABOVE_PERCENT:
            out.append(line["id"])
    return sorted(out)


def report(today: date, rid: str, account: str, back: int, ids: list) -> dict:
    return {"id": rid, "cloud_account_id": account, "day": d_ago(today, back), "written_on": d_ago(today, back - 1),
            "lines_listed": list(ids), "status": "awaiting the cloud cost lead"}


def build(today: date) -> dict:
    lines = {}
    for lid, account, cost_centre, usual, had, other in LINES:
        days = []
        for back in range(1, (had or DAYS_KEPT) + 1):
            cost = other.get(back, round(usual + WOBBLE[back % len(WOBBLE)], 2))
            days.append({"day": d_ago(today, back), "cost": cost})
        lines[lid] = {"id": lid, "cloud_account_id": account, "cost_centre_id": cost_centre, "days": days}
    reports = {}
    for rid, account, back, ids in REPORTS:
        found = listed(list(lines.values()), account, d_ago(today, back))
        if found != ids:
            raise ValueError(f"{rid} lists {ids}, and the provider's report lists {found}")
        reports[rid] = report(today, rid, account, back, ids)
    return {
        "cl_anomaly_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "cl_cost_lines": lines,
        "cl_deployments": {i: {"id": i, "cloud_account_id": a, "made_on": d_ago(today, back), "made_by": by, "what": what,
                               "cost_centre_ids": list(ccs)} for i, a, back, by, what, ccs in DEPLOYMENTS},
        "cl_tag_changes": {i: {"id": i, "resource_id": r, "tag": "cost centre", "was": was, "now": now,
                               "changed_on": d_ago(today, back), "changed_by": by}
                           for i, r, was, now, back, by in TAG_CHANGES},
        "cl_cost_reports": reports,
    }


def counts(d: dict) -> dict:
    return {"daily cost lines": len(d.get("cl_cost_lines", {})), "daily cost reports": len(d.get("cl_cost_reports", {}))}


def _arrive(store, n: int):
    """A new daily cost report: the provider's report of one account for the day before, written again."""
    account = ARRIVAL_ACCOUNTS[n % len(ARRIVAL_ACCOUNTS)]
    today = store.settings.company_today
    rid = f"CDR-{8901 + n}"
    ids = listed(list(store.data["cl_cost_lines"].values()), account, d_ago(today, 1))
    store.data["cl_cost_reports"][rid] = report(today, rid, account, 1, ids)
    return rid, f"A daily cost report, {rid}, arrived for {account}. It awaits the cloud cost lead."


EVENTS = {"cost-report": _arrive}
