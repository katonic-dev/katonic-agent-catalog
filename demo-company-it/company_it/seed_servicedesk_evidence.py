"""Seed of the control evidence part of the service desk system: the evidence rules IT-CE-1 to IT-CE-4, the IT
controls CTL-1 to CTL-4, the evidence records CEP-1 to CEP-11, and the evidence requests EVP-8601 to EVP-8605.

An IT control is something the IT policy asks to be done and shown: an access review each quarter, an approval before a
change is made, a restore test that passed, a leaver's accounts disabled in time. An evidence record is what was saved
when it was done: the control, what it is about, the record that shows it, the day it is dated and who signed it. An
evidence request asks for the evidence of some controls for a period, and lists for each control what must be shown.
The rules are ITP-29.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

RULES = [
    ("IT-CE-1", "In the period", "A record is evidence for a period when it is dated in it. The first day and the last "
     "day of the period count. (ITP-29)"),
    ("IT-CE-2", "Every item shown", "A control is evidenced when each item the request lists for it has a record. An "
     "item with no record is a gap. (ITP-29)"),
    ("IT-CE-3", "Signed", "A record counts when it names who signed it. A record that nobody signed is a gap. (ITP-29)"),
    ("IT-CE-4", "What is submitted", "The IT compliance lead decides what is submitted, and a pack with a gap is not "
     "submitted until the gap is closed. (ITP-29)"),
]
PERIOD_ENDS = 30
PERIOD_DAYS = 92

# control, title, what it asks for, the clause of the IT policy
CONTROLS = [
    ("CTL-1", "Access reviews", "a signed access review of each business system on the list", "ITP-11"),
    ("CTL-2", "Changes approved before the work", "the approval of each change sampled, dated before its work began",
     "ITP-15"),
    ("CTL-3", "Restore tests", "a restore test that passed for each configuration item on the list", "ITP-23"),
    ("CTL-4", "Leavers disabled in time", "the record that each leaver's accounts were disabled by the end of the last "
     "working day", "ITP-9"),
]

# evidence record, control, what it is about, the record that shows it, dated days before the company date, who signed
EVIDENCE = [
    ("CEP-1", "CTL-1", "ERP finance roles", "access review of the ERP finance roles", 60, "EMP-3002"),
    ("CEP-2", "CTL-1", "Payroll and HR system", "access review of the payroll and HR system", 58, "EMP-3014"),
    ("CEP-3", "CTL-1", "Warehouse management", "access review of warehouse management", 55, "EMP-3033"),
    ("CEP-4", "CTL-3", "ERP database", "restore test of the ERP database, passed", 30, "EMP-3604"),
    ("CEP-5", "CTL-3", "File server", "restore test of the file server, passed", 121, "EMP-3604"),
    ("CEP-6", "CTL-3", "Warehouse database", "restore test of the warehouse database, passed", 29, "EMP-3604"),
    ("CEP-7", "CTL-2", "Firewall rule change for the east warehouse", "approval by the change manager", 90, "EMP-3607"),
    ("CEP-8", "CTL-2", "ERP patch for the tax tables", "approval by the change manager", 75, "EMP-3607"),
    ("CEP-9", "CTL-2", "New wifi controller at the plant", "approval by the change manager", 44, None),
    ("CEP-10", "CTL-3", "Payroll database", "restore test of the payroll database, passed", 70, "EMP-3604"),
    ("CEP-11", "CTL-1", "Field service app", "access review of the field service app", 50, "EMP-3100"),
]

# request, who asks, the controls with the items each must show
REQUESTS = [
    ("EVP-8601", "internal audit", [("CTL-1", ["ERP finance roles", "Payroll and HR system", "Warehouse management"]),
                                    ("CTL-3", ["ERP database", "Payroll database"])]),
    ("EVP-8602", "the external auditor", [("CTL-1", ["ERP finance roles", "Field service app"]),
                                          ("CTL-2", ["Firewall rule change for the east warehouse",
                                                     "ERP patch for the tax tables",
                                                     "Move of the print server to the new host"])]),
    ("EVP-8603", "internal audit", [("CTL-3", ["File server", "Warehouse database"])]),
    ("EVP-8604", "the external auditor", [("CTL-2", ["Firewall rule change for the east warehouse",
                                                     "New wifi controller at the plant"])]),
    ("EVP-8605", "internal audit", [("CTL-1", ["Payroll and HR system"]), ("CTL-4", [])]),
]
ARRIVALS = [0, 2, 3]


def request(today: date, rid: str, asked_by: str, controls: list) -> dict:
    return {"id": rid, "asked_by": asked_by, "raised_on": d_ago(today, 0),
            "period_from": d_ago(today, PERIOD_ENDS + PERIOD_DAYS - 1), "period_to": d_ago(today, PERIOD_ENDS),
            "controls": [{"control_id": c, "items": list(items)} for c, items in controls],
            "status": "awaiting the IT compliance lead"}


def build(today: date) -> dict:
    return {
        "sd_evidence_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "sd_controls": {i: {"id": i, "title": t, "asks_for": a, "policy_clause": p} for i, t, a, p in CONTROLS},
        "sd_evidence": {i: {"id": i, "control_id": c, "about": about, "record": record, "dated_on": d_ago(today, ago),
                            "signed_by": signer} for i, c, about, record, ago, signer in EVIDENCE},
        "sd_evidence_requests": {r[0]: request(today, *r) for r in REQUESTS},
    }


def counts(d: dict) -> dict:
    return {"IT controls": len(d.get("sd_controls", {})), "evidence requests": len(d.get("sd_evidence_requests", {}))}


def _arrive(store, n: int):
    """A new evidence request: one of the requests on file, asked again."""
    _, asked_by, controls = REQUESTS[ARRIVALS[n % len(ARRIVALS)]]
    rid = f"EVP-{8901 + n}"
    store.data["sd_evidence_requests"][rid] = request(store.settings.company_today, rid, asked_by, controls)
    return rid, f"An evidence request, {rid}, arrived from {asked_by}. It awaits the IT compliance lead."


EVENTS = {"evidence-request": _arrive}
