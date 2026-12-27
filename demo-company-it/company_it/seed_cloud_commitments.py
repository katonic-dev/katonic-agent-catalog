"""Seed of the commitment part of the cloud system: the commitment rules IT-CM-1 to IT-CM-5, the commitments the
company holds, CMT-1 to CMT-3, and the commitment proposals CCP-8601 to CCP-8610.

A commitment is capacity bought ahead: the company pays at the start for a number of units of one size in one cloud
account for 12 months, at a price below the price list. A commitment proposal is raised for one size in one account: it
lists, by id, the resources of that size the account runs, so that the units worth committing can be counted. The rules
are ITP-17 and ITP-27.
"""

from __future__ import annotations

from datetime import date

from .seed_cloud_rightsizing import RESOURCES
from .seed_common import d_ago

RULES = [
    ("IT-CM-1", "Steady use", "The steady use of a size in an account is the resources of that size that have run for 90 "
     "days or more before the proposal. Exactly 90 days counts. (ITP-27)"),
    ("IT-CM-2", "Not on the rightsizing list", "A resource on the rightsizing scan's list, one whose highest processor "
     "use in the 14 days was 40% or lower, is not counted until its owner has decided: its size may change. (ITP-24, "
     "ITP-27)"),
    ("IT-CM-3", "Commitments held", "The units under a commitment the account holds for the size are taken off. A "
     "commitment that ends in 30 days or fewer counts as ended. (ITP-27)"),
    ("IT-CM-4", "The term and the price", "A commitment is for 12 months of 730 hours, paid at the start, at 30% below "
     "the price list. It breaks even after 8.4 months of full use. (ITP-27)"),
    ("IT-CM-5", "Approval", "A commitment is proposed by the cloud cost lead and approved by the IT finance manager. A "
     "commitment of USD 10,000 or more is approved by the chief financial officer as well. (ITP-17, ITP-27)"),
]
STEADY_DAYS = 90
ENDS_DAYS = 30
MONTHS = 12
HOURS = 730
BELOW_PERCENT = 30
TERM_DAYS = 365  # from the day a commitment starts to the day it ends
CFO_FROM = 10000
CFO = "EMP-3001"

# commitment, account, size, units, started days ago, ends in days
HELD = [
    ("CMT-1", "CLA-4", "vm-16x64", 1, 335, 30),
    ("CMT-2", "CLA-1", "vm-8x32", 2, 165, 200),
    ("CMT-3", "CLA-3", "vm-16x64", 1, 334, 31),
]

# proposal, account, size, the resources of the size the account runs
PROPOSALS = [
    ("CCP-8601", "CLA-1", "db-8x64", ["CRS-5103", "CRS-5105"]),
    ("CCP-8602", "CLA-4", "db-16x128", ["CRS-5402"]),
    ("CCP-8603", "CLA-4", "vm-16x64", ["CRS-5401"]),
    ("CCP-8604", "CLA-4", "db-4x32", ["CRS-5405"]),
    ("CCP-8605", "CLA-2", "vm-4x16", ["CRS-5201", "CRS-5203"]),
    ("CCP-8606", "CLA-1", "vm-8x32", ["CRS-5101", "CRS-5102"]),
    ("CCP-8607", "CLA-3", "vm-16x64", ["CRS-5301"]),
    ("CCP-8608", "CLA-2", "vm-8x32", ["CRS-5204"]),
    ("CCP-8609", "CLA-4", "db-16x128", ["CRS-5402"]),
    ("CCP-8610", "CLA-1", "vm-4x16", ["CRS-5104"]),
]
ARRIVALS = [("CLA-1", "db-8x64"), ("CLA-4", "vm-16x64"), ("CLA-2", "vm-4x16")]


def of_size(held: list, account: str, size: str) -> list:
    """The resources of a size an account runs, by id."""
    return sorted(x["id"] for x in held if x["cloud_account_id"] == account and x["size"] == size)


def commitment(today: date, cid: str, account: str, size: str, units: int, started: int, ends: int) -> dict:
    return {"id": cid, "cloud_account_id": account, "size": size, "units": units, "term_months": MONTHS,
            "started_on": d_ago(today, started), "ends_on": d_ago(today, -ends)}


def proposal(today: date, pid: str, account: str, size: str, ids: list) -> dict:
    return {"id": pid, "cloud_account_id": account, "size": size, "raised_on": d_ago(today, 0), "term_months": MONTHS,
            "resources": list(ids), "status": "awaiting the IT finance manager"}


def build(today: date) -> dict:
    held = [{"id": r[0], "cloud_account_id": r[1], "size": r[3]} for r in RESOURCES]
    proposals = {}
    for pid, account, size, ids in PROPOSALS:
        runs = of_size(held, account, size)
        if runs != ids:
            raise ValueError(f"{pid} lists {ids}, and the account runs {runs}")
        proposals[pid] = proposal(today, pid, account, size, ids)
    return {
        "cl_commitment_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "cl_commitments": {r[0]: commitment(today, *r) for r in HELD},
        "cl_commitment_proposals": proposals,
    }


def counts(d: dict) -> dict:
    return {"commitments held": len(d.get("cl_commitments", {})),
            "commitment proposals": len(d.get("cl_commitment_proposals", {}))}


def _arrive(store, n: int):
    """A new commitment proposal: one size in one cloud account, raised again."""
    from .seed_cloud_rightsizing import resources
    account, size = ARRIVALS[n % len(ARRIVALS)]
    pid = f"CCP-{8901 + n}"
    ids = of_size(resources(store.data), account, size)
    store.data["cl_commitment_proposals"][pid] = proposal(store.settings.company_today, pid, account, size, ids)
    return pid, f"A commitment proposal, {pid}, was raised for {size} in {account}. It awaits the IT finance manager."


EVENTS = {"commitment-proposal": _arrive}
