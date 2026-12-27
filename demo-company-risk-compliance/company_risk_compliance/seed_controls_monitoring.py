"""Seed of the monitoring part of the control testing system: the monitoring rules RX-CM-1 to RX-CM-5, the automated
control checks RXM-1 to RXM-10 with their runs, and the daily digests RXD-4101 to RXD-4106.

An automated check runs each day against a system and records pass, fail or drift from its baseline. Each day the
compliance monitoring analyst reads a digest of the checks: each check that failed or drifted, with its control, the
control's owner and the last good result, and a ticket drafted for the owner. Control Monitoring Exceptions Digest
reads one digest with every check measured. Nothing fixes anything in a system. The digest RXD-4106 holds the checks a
control issue is raised from, or refused on.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

RULES = [
    ("RX-CM-1", "Failed", "A check whose run on the day of the digest records a fail has failed."),
    ("RX-CM-2", "Drifted", "A check whose run on the day of the digest records a drift from its baseline has drifted."),
    ("RX-CM-3", "Ran on the day", "A check with no run on the day of the digest did not run. It is never counted as passed."),
    ("RX-CM-4", "One ticket for one problem",
     "Where an issue of the issue tracker is open for the check's control, no new ticket is drafted."),
    ("RX-CM-5", "The last good result",
     "The last good result is the last pass before the day of the digest. A check that failed on an earlier day and "
     "passed on the day of the digest has passed."),
]

# check, control, title, the system it reads, runs as (days before the company date, result, what it found)
CHECKS = [
    ("RXM-1", "RXC-3", "Accounts of the finance system with no review in the quarter", "RXS-1",
     [(3, "pass", ""), (2, "pass", ""), (1, "pass", ""), (0, "fail", "3 accounts have had no review in the quarter")]),
    ("RXM-2", "RXC-6", "Accounts of leavers still enabled", "RXS-2",
     [(2, "pass", ""), (1, "pass", ""), (0, "pass", "")]),
    ("RXM-3", "RXC-9", "Backup job of the finance system", "RXS-1", [(2, "pass", ""), (1, "pass", "")]),
    ("RXM-4", "RXC-2", "Bank detail changes with no call-back record", "RXS-1",
     [(3, "pass", ""), (2, "fail", "1 bank detail change has no call-back record"),
      (1, "fail", "2 bank detail changes have no call-back record"),
      (0, "fail", "2 bank detail changes have no call-back record")]),
    ("RXM-5", "RXC-5", "Journals over the limit with one approval", "RXS-1", [(1, "pass", ""), (0, "pass", "")]),
    ("RXM-6", "RXC-12", "Payroll changes with no second check", "RXS-2",
     [(3, "pass", ""), (2, "pass", ""), (1, "fail", "1 payroll change has no second check"), (0, "pass", "")]),
    ("RXM-7", "RXC-10", "Price changes live before their approval", "RXS-7", [(1, "pass", ""), (0, "pass", "")]),
    ("RXM-8", "RXC-3", "Admin rights of the finance system against the baseline", "RXS-1",
     [(2, "pass", ""), (1, "pass", ""), (0, "drift", "2 accounts hold admin rights that the baseline does not list")]),
    ("RXM-9", "RXC-16", "Key suppliers with no delivery review in the quarter", "RXS-1",
     [(2, "pass", ""), (1, "pass", ""), (0, "fail", "2 key suppliers have had no delivery review in the quarter")]),
    ("RXM-10", "RXC-15", "High-value lines with no count in the month", "RXS-1",
     [(2, "pass", ""), (1, "fail", "1 high-value line has had no count in the month"), (0, "pass", "")]),
]

# digest, day (days before the company date), checks
DIGESTS = [
    ("RXD-4101", 0, ["RXM-1", "RXM-7"]),
    ("RXD-4102", 0, ["RXM-8", "RXM-5"]),
    ("RXD-4103", 0, ["RXM-4", "RXM-6"]),
    ("RXD-4104", 0, ["RXM-3", "RXM-2"]),
    ("RXD-4105", 0, ["RXM-2", "RXM-6", "RXM-7"]),
    ("RXD-4106", 0, ["RXM-9", "RXM-10", "RXM-4", "RXM-3"]),
]
STATUS = "awaiting the compliance monitoring analyst"
ARRIVALS = [0, 2]


def digest_record(today: date, did: str, day: int, checks: list) -> dict:
    return {"id": did, "day": d_ago(today, day), "checks": list(checks), "status": STATUS}


def build(today: date) -> dict:
    return {
        "ct_monitoring_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "ct_checks": {c: {"id": c, "control_id": k, "title": t, "system_id": s,
                          "runs": [{"on": d_ago(today, n), "result": r, "found": f} for n, r, f in runs]}
                      for c, k, t, s, runs in CHECKS},
        "ct_monitoring_digests": {r[0]: digest_record(today, *r) for r in DIGESTS},
    }


def counts(d: dict) -> dict:
    return {"automated checks": len(d.get("ct_checks", {})), "monitoring digests": len(d.get("ct_monitoring_digests", {}))}


def _arrive(store, n: int):
    """A new digest: the checks of one digest on file, on the company date."""
    row = DIGESTS[ARRIVALS[n % len(ARRIVALS)]]
    did = f"RXD-{4901 + n}"
    store.data["ct_monitoring_digests"][did] = digest_record(store.settings.company_today, did, 0, row[2])
    return did, f"A monitoring digest, {did}, was opened for the automated checks of the day. It awaits the compliance monitoring analyst."


EVENTS = {"monitoring-digest": _arrive}
