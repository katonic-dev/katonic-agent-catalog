"""Seed of the rightsizing part of the cloud system: the rightsizing rules IT-RZ-1 to IT-RZ-5, the cloud resources
CRS-5101 to CRS-5405 with their size, tags and use, and the rightsizing scans RSZ-8601 to RSZ-8604, one for each cloud
account.

A cloud resource is a virtual machine or a database that runs in one cloud account on one size of the price list. It
carries the tags the IT policy asks for (cost centre, owner, environment), or lacks one, and the provider keeps its
highest processor use and its highest memory use over the 14 days before a scan. A rightsizing scan is the monthly scan
of one account: it lists, by id, each resource whose highest processor use in the 14 days was 40% or lower. The rules
are ITP-17 and ITP-24.
"""

from __future__ import annotations

from datetime import date

from .seed_cloud import ACCOUNTS
from .seed_common import d_ago

RULES = [
    ("IT-RZ-1", "Enough history", "A resource is measured over the 14 days before the scan. One that has run for fewer "
     "than 14 days is not measured. (ITP-24)"),
    ("IT-RZ-2", "Idle", "A resource whose highest processor use in the 14 days was 5% or lower is idle, and is proposed "
     "to be shut down. (ITP-24)"),
    ("IT-RZ-3", "Larger than its use", "A resource that is not idle, whose highest processor use and highest memory use "
     "in the 14 days were both 40% or lower, is proposed for the size below its own. (ITP-24)"),
    ("IT-RZ-4", "The saving", "The saving is counted for a month of 730 hours at the price list: the whole price of a "
     "resource shut down, and the difference between the two sizes of one resized. (ITP-24)"),
    ("IT-RZ-5", "The owner", "The owner of a resource decides whether it is resized or shut down. A resource with no "
     "owner tag goes to the owner of its account. (ITP-17, ITP-24)"),
]
HISTORY = 14
IDLE = 5
LOW = 40
HOURS = 730

# resource, account, name, size, what it runs, days it has run, cost centre tag, owner tag, highest processor use and
# highest memory use in the 14 days, in percent
RESOURCES = [
    ("CRS-5101", "CLA-1", "fieldapp-api-1", "vm-8x32", "field service app", 410, "CC-125", "EMP-3606", 40, 40),
    ("CRS-5102", "CLA-1", "fieldapp-api-2", "vm-8x32", "field service app", 410, "CC-125", "EMP-3606", 38, 41),
    ("CRS-5103", "CLA-1", "fieldapp-db", "db-8x64", "field service app", 410, "CC-125", "EMP-3603", 64, 77),
    ("CRS-5104", "CLA-1", "portal-web", "vm-4x16", "customer portal", 220, "CC-121", "EMP-3606", 72, 55),
    ("CRS-5105", "CLA-1", "portal-db", "db-8x64", "customer portal", 220, "CC-121", "EMP-3603", 22, 31),
    ("CRS-5106", "CLA-1", "order-intake-worker", "vm-16x64", "order intake", 150, "CC-122", "EMP-3606", 31, 28),
    ("CRS-5201", "CLA-2", "fieldapp-staging-api", "vm-4x16", "field service app", 13, "CC-106", "EMP-3606", 3, 10),
    ("CRS-5202", "CLA-2", "fieldapp-staging-db", "db-4x32", "field service app", 240, "CC-106", "EMP-3606", 30, 62),
    ("CRS-5203", "CLA-2", "portal-staging", "vm-4x16", "customer portal", 200, "CC-106", "EMP-3606", 55, 60),
    ("CRS-5204", "CLA-2", "restore-test-host", "vm-8x32", "restore tests", 340, None, "EMP-3604", 44, 30),
    ("CRS-5301", "CLA-3", "dev-build-runner", "vm-16x64", "build and test", 380, "CC-106", "EMP-3606", 88, 71),
    ("CRS-5302", "CLA-3", "dev-sandbox-1", "vm-4x16", "development sandboxes", 120, "CC-106", "EMP-3606", 5, 12),
    ("CRS-5303", "CLA-3", "dev-sandbox-2", "vm-4x16", "development sandboxes", 95, "CC-106", None, 2, 9),
    ("CRS-5304", "CLA-3", "dev-sandbox-3", "vm-8x32", "development sandboxes", 60, "CC-106", "EMP-3019", 6, 30),
    ("CRS-5305", "CLA-3", "dev-db", "db-4x32", "build and test", 300, "CC-106", "EMP-3606", 35, 58),
    ("CRS-5401", "CLA-4", "warehouse-etl", "vm-16x64", "reporting", 500, "CC-102", "EMP-3019", 83, 66),
    ("CRS-5402", "CLA-4", "reporting-db", "db-16x128", "reporting", 500, "CC-102", "EMP-3603", 57, 81),
    ("CRS-5403", "CLA-4", "forecast-batch", "vm-32x128", "service forecasting", 14, "CC-127", "EMP-3019", 4, 7),
    ("CRS-5404", "CLA-4", "dashboard-web", "vm-2x8", "reporting", 260, "CC-102", "EMP-3019", 20, 25),
    ("CRS-5405", "CLA-4", "report-cache", "db-4x32", "reporting", 90, "CC-140", "EMP-3603", 33, 52),
]

# scan, account, the resources the scan finds
SCANS = [
    ("RSZ-8601", "CLA-3", ["CRS-5302", "CRS-5303", "CRS-5304", "CRS-5305"]),
    ("RSZ-8602", "CLA-1", ["CRS-5101", "CRS-5102", "CRS-5105", "CRS-5106"]),
    ("RSZ-8603", "CLA-2", ["CRS-5201", "CRS-5202"]),
    ("RSZ-8604", "CLA-4", ["CRS-5403", "CRS-5404", "CRS-5405"]),
]
ARRIVAL_ACCOUNTS = ["CLA-3", "CLA-1", "CLA-4"]


def resources(d: dict) -> list:
    """Every cloud resource on file: this part's and those of any part that names its set cl_resources_<part>."""
    out = []
    for name in sorted(d):
        if name == "cl_resources" or name.startswith("cl_resources_"):
            out.extend(d[name].values())
    return out


def resource_of(d: dict, resource_id) -> dict | None:
    return next((x for x in resources(d) if x["id"] == resource_id), None)


def found(held: list, account: str) -> list:
    """What the scan lists: the resources of the account whose highest processor use was 40% or lower."""
    return sorted(x["id"] for x in held
                  if x["cloud_account_id"] == account and x["use"]["highest_processor_percent"] <= LOW)


def scan(today: date, sid: str, account: str, ids: list) -> dict:
    return {"id": sid, "cloud_account_id": account, "scanned_on": d_ago(today, 0), "history_days": HISTORY,
            "resources_found": list(ids), "status": "awaiting the cloud cost lead"}


def build(today: date) -> dict:
    environment = {a: e for a, _, e, _, _ in ACCOUNTS}
    held = {}
    for rid, account, name, size, runs, days, cost_centre, owner, processor, memory in RESOURCES:
        held[rid] = {"id": rid, "cloud_account_id": account, "name": name,
                     "kind": "database" if size.startswith("db-") else "virtual machine", "size": size, "runs": runs,
                     "started_on": d_ago(today, days),
                     "tags": {"cost_centre_id": cost_centre, "owner_id": owner, "environment": environment[account]},
                     "use": {"days": HISTORY, "highest_processor_percent": processor,
                             "highest_memory_percent": memory}}
    scans = {}
    for sid, account, ids in SCANS:
        scanned = found(list(held.values()), account)
        if scanned != ids:
            raise ValueError(f"{sid} lists {ids}, and the scan finds {scanned}")
        scans[sid] = scan(today, sid, account, ids)
    return {
        "cl_rightsizing_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "cl_resources": held,
        "cl_rightsizing_scans": scans,
    }


def counts(d: dict) -> dict:
    return {"cloud resources": len(resources(d)), "rightsizing scans": len(d.get("cl_rightsizing_scans", {}))}


def _arrive(store, n: int):
    """A new rightsizing scan: the monthly scan of one cloud account run again."""
    account = ARRIVAL_ACCOUNTS[n % len(ARRIVAL_ACCOUNTS)]
    sid = f"RSZ-{8901 + n}"
    ids = found(resources(store.data), account)
    store.data["cl_rightsizing_scans"][sid] = scan(store.settings.company_today, sid, account, ids)
    return sid, f"A rightsizing scan, {sid}, arrived for {account}. It awaits the cloud cost lead."


EVENTS = {"rightsizing-scan": _arrive}
