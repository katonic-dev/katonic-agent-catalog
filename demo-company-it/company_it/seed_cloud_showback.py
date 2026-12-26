"""Seed of the showback part of the cloud system: the showback rules IT-SB-1 to IT-SB-4, the provider's bill lines
CBL-1 to CBL-24, and the showback runs CSB-8801 to CSB-8807.

A bill line is what the provider charged one cloud account in one month for one resource, or for a charge of the account
that belongs to no resource, such as the support plan. A showback run is the monthly run of one account: it lists, by
id, the bill lines of the account for the month, so that the cost is shown to the cost centres. The amounts are the
provider's and do not move with the company date; the month does. The rules are ITP-17 and ITP-26.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago, period_of

RULES = [
    ("IT-SB-1", "By tag", "The cost of a resource for the month goes to the cost centre its tag names on the day of the "
     "report. (ITP-17, ITP-26)"),
    ("IT-SB-2", "Shared charges", "A charge of the account that belongs to no resource is shared among the cost centres "
     "in proportion to the cost that goes to each, each share rounded down to the cent; the cents left over go to the "
     "largest. (ITP-26)"),
    ("IT-SB-3", "Untagged", "The cost of resources with no cost centre tag is shown on its own line and takes no share. "
     "Where it is more than 5% of the account's bill, the owner of the account tags the resources before the next "
     "report. (ITP-17, ITP-26)"),
    ("IT-SB-4", "A tag that is not valid", "The cost of a resource whose tag names no cost centre of the register is "
     "shown on its own line, and the report is not signed off until the tag is put right. (ITP-26)"),
]
UNTAGGED_PERCENT = 5

# bill line, account, months back (1: the last full month), resource (None: a charge of the account), what the charge
# is where it belongs to no resource, cost in USD
BILL = [
    ("CBL-1", "CLA-1", 1, "CRS-5101", None, 301.44), ("CBL-2", "CLA-1", 1, "CRS-5102", None, 301.44),
    ("CBL-3", "CLA-1", 1, "CRS-5103", None, 742.10), ("CBL-4", "CLA-1", 1, "CRS-5104", None, 152.36),
    ("CBL-5", "CLA-1", 1, "CRS-5105", None, 731.80), ("CBL-6", "CLA-1", 1, "CRS-5106", None, 588.20),
    ("CBL-7", "CLA-1", 1, None, "support plan", 100.00),
    ("CBL-8", "CLA-2", 2, "CRS-5202", None, 398.70), ("CBL-9", "CLA-2", 2, "CRS-5203", None, 171.30),
    ("CBL-10", "CLA-2", 2, "CRS-5204", None, 30.00),
    ("CBL-11", "CLA-2", 1, "CRS-5202", None, 398.70), ("CBL-12", "CLA-2", 1, "CRS-5203", None, 171.30),
    ("CBL-13", "CLA-2", 1, "CRS-5204", None, 36.00),
    ("CBL-14", "CLA-4", 1, "CRS-5401", None, 598.30), ("CBL-15", "CLA-4", 1, "CRS-5402", None, 1455.20),
    ("CBL-16", "CLA-4", 1, "CRS-5404", None, 81.40), ("CBL-17", "CLA-4", 1, "CRS-5405", None, 362.90),
    ("CBL-18", "CLA-4", 1, None, "support plan", 120.00),
    ("CBL-19", "CLA-3", 1, "CRS-5301", None, 612.40), ("CBL-20", "CLA-3", 1, "CRS-5302", None, 148.90),
    ("CBL-21", "CLA-3", 1, "CRS-5303", None, 148.90), ("CBL-22", "CLA-3", 1, "CRS-5304", None, 296.10),
    ("CBL-23", "CLA-3", 1, "CRS-5305", None, 371.20), ("CBL-24", "CLA-3", 1, "CRS-5306", None, 61.30),
]

# run, account, months back
RUNS = [("CSB-8801", "CLA-1", 1), ("CSB-8802", "CLA-2", 2), ("CSB-8803", "CLA-2", 1), ("CSB-8804", "CLA-4", 1),
        ("CSB-8805", "CLA-3", 1), ("CSB-8806", "CLA-1", 1), ("CSB-8807", "CLA-4", 1)]
ARRIVAL_ACCOUNTS = ["CLA-1", "CLA-4", "CLA-3"]


def billed(lines: list, account: str, period: str) -> list:
    """The bill lines of an account for a month, in the bill's order."""
    return [x["id"] for x in lines if x["cloud_account_id"] == account and x["period"] == period]


def run(today: date, rid: str, account: str, period: str, ids: list) -> dict:
    return {"id": rid, "cloud_account_id": account, "period": period, "run_on": d_ago(today, 0),
            "bill_lines": list(ids), "status": "awaiting the IT finance manager"}


def build(today: date) -> dict:
    bill = {i: {"id": i, "cloud_account_id": account, "period": period_of(today, back), "resource_id": resource,
                "charge": what, "cost": cost} for i, account, back, resource, what, cost in BILL}
    runs = {}
    for rid, account, back in RUNS:
        period = period_of(today, back)
        runs[rid] = run(today, rid, account, period, billed(list(bill.values()), account, period))
    return {
        "cl_showback_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "cl_bill_lines": bill,
        "cl_showback_runs": runs,
    }


def counts(d: dict) -> dict:
    return {"bill lines": len(d.get("cl_bill_lines", {})), "showback runs": len(d.get("cl_showback_runs", {}))}


def _arrive(store, n: int):
    """A new showback run: the monthly run of one cloud account, for the last full month, run again."""
    account = ARRIVAL_ACCOUNTS[n % len(ARRIVAL_ACCOUNTS)]
    today = store.settings.company_today
    period = period_of(today, 1)
    rid = f"CSB-{8901 + n}"
    ids = billed(list(store.data["cl_bill_lines"].values()), account, period)
    store.data["cl_showback_runs"][rid] = run(today, rid, account, period, ids)
    return rid, f"A showback run, {rid}, arrived for {account}. It awaits the IT finance manager."


EVENTS = {"showback-run": _arrive}
