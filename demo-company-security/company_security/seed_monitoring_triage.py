"""Seed of the triage part of security monitoring: the triage rules SE-AT-1 to SE-AT-7, the hosts SEH-1 and up the alert
queue names, with their role, criticality and owner, and the closed cases SEC-6101 and up with their disposition.

Security Alert Triage Preparation reads one new alert: a model picks what the alert and its events show and whether their
words name a known task, and the system gives the host's context, the events on the same host or account within 60
minutes of the alert, the closed cases of the same rule on the same host or account in the 90 days before, a proposed
verdict and a proposed severity. The new alerts it reads are SEA-7251 to SEA-7256 of the alert queue.
The hosts of Ferry Row and the closed case SEC-6141 belong to the alerts SEA-7261 to SEA-7264.
"""

from __future__ import annotations

import copy
from datetime import date

from .seed_common import d_ago

NEAR_MINUTES = 60
SIMILAR_DAYS = 90
RULES = [
    ("SE-AT-1", "Activity", "What the alert and its events show, from their own words."),
    ("SE-AT-2", "Known task", "Whether the words of the alert and its events name a scheduled job, a ticket, a change, "
     "a scan or a trip on record."),
    ("SE-AT-3", "Host and account", "The host's role, criticality and owner, and the kind of account."),
    ("SE-AT-4", "Related events", "The events on the same host or account within 60 minutes of the alert, before or "
     "after. Exactly 60 minutes counts."),
    ("SE-AT-5", "Similar cases", "The closed cases of the same detection rule on the same host or account in the 90 "
     "days before the alert. Exactly 90 days counts."),
    ("SE-AT-6", "Proposed verdict", "An activity that runs code, signs in from a new place or moves data in bulk, with "
     "no known task named, is proposed a true positive. A known task with at least one similar case closed as expected "
     "activity, and none closed as a true positive, is proposed benign. Anything else is not worked out."),
    ("SE-AT-7", "Proposed severity", "A true positive is high on a critical host or a service or administrator "
     "account, and medium otherwise. A benign alert is low. Not worked out where the verdict is not."),
]

# host: role, criticality, owner
HOSTS = {
    "DC-01": ("directory server", "critical", "EMP-3018"),
    "BK-SRV-01": ("backup server", "high", "EMP-3018"),
    "VS-SCAN-01": ("vulnerability scanner", "normal", "EMP-3708"),
    "FIN-LT-07": ("finance laptop", "normal", "EMP-3010"),
    "HR-LT-03": ("human resources laptop", "normal", "EMP-3016"),
    "PRN-01": ("office printer", "normal", "EMP-3019"),
    "OPS-WS-05": ("plant engineering workstation", "normal", "EMP-3031"),
    "FR-BK-01": ("backup server of Ferry Row", "high", "EMP-3135"),
    "FR-WS-03": ("warehouse office workstation", "normal", "EMP-3033"),
}

# closed case: detection rule, host, account, disposition, closed days ago (from the company date)
CLOSED = [
    ("SEC-6101", "SEDR-28", "BK-SRV-01", "svc-backup", "expected activity", 11),
    ("SEC-6102", "SEDR-28", "BK-SRV-01", "svc-backup", "expected activity", 41),
    ("SEC-6103", "SEDR-28", "BK-SRV-01", "svc-backup", "expected activity", 71),
    ("SEC-6111", "SEDR-18", "VS-SCAN-01", "svc-scanner", "expected activity", 91),
    ("SEC-6112", "SEDR-18", "OPS-WS-05", "EMP-3031", "true positive", 20),
    ("SEC-6121", "SEDR-27", "HR-LT-03", "EMP-3019", "expected activity", 92),
    ("SEC-6131", "SEDR-13", None, "EMP-3010", "true positive", 40),
    ("SEC-6132", "SEDR-13", None, "EMP-3010", "expected activity", 15),
    ("SEC-6141", "SEDR-28", "FR-BK-01", "svc-frbackup", "expected activity", 30),
]


def build(today: date) -> dict:
    return {
        "mo_triage_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "mo_hosts": {f"SEH-{i}": {"id": f"SEH-{i}", "host": h, "role": role, "criticality": crit, "owner_id": owner}
                     for i, (h, (role, crit, owner)) in enumerate(HOSTS.items(), start=1)},
        "mo_closed_cases": {c: {"id": c, "rule_id": rule, "host": host, "account": acc, "disposition": disp,
                                "closed_on": d_ago(today, days)}
                            for c, rule, host, acc, disp, days in CLOSED},
    }


def counts(d: dict) -> dict:
    return {"hosts": len(d.get("mo_hosts", {})), "closed cases": len(d.get("mo_closed_cases", {}))}


def _arrive(store, n: int):
    """A new alert: the scheduled task of SEA-7251 seen again on DC-01, raised on the company date."""
    aid = f"SEA-{7901 + n}"
    seen = {k: v for k, v in store.data["mo_alerts"]["SEA-7251"].items() if k != "decision" and not k.endswith("_drafts")}
    store.data["mo_alerts"][aid] = {**copy.deepcopy(seen), "id": aid, "status": "new"}
    return aid, f"A detection rule raises a new alert, {aid}. It awaits triage."


EVENTS = {"alert-raised": _arrive}
