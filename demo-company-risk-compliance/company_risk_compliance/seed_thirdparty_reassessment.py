"""Seed of the reassessment part of the third-party risk system: the reassessment rules RX-RD-1 to RX-RD-4, the last
assessment of each third party, the third-party incidents, the contract changes, and the due lists of each relationship
owner RXDL-7101 to RXDL-7106.

Each third party is reassessed on a cycle set by its tier, and sooner where a serious incident or a change of scope to
its contract comes after its last assessment. The third-party risk analyst sends each relationship owner a list of the
third parties due or overdue, with the trigger for each. Certificate and insurance expiry are not read here. Third-Party
Reassessment Due List reads one owner's list with every third party measured.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

CYCLE_DAYS = {"tier 1": 365, "tier 2": 730, "tier 3": 1095}
SOON_DAYS = 60

RULES = [
    ("RX-RD-1", "Cycle", "A third party is reassessed every 365 days at tier 1, 730 days at tier 2 and 1,095 days at "
     f"tier 3 from its last assessment. Past that day it is overdue; within {SOON_DAYS} days of it, it is due soon. A "
     "third party never assessed is overdue."),
    ("RX-RD-2", "Incident", "An incident of high severity involving the third party, after its last assessment, "
     "triggers a reassessment now. An incident of lower severity does not."),
    ("RX-RD-3", "Contract change", "A change to the scope of the contract after the last assessment (a new service, new "
     "data or a new place it is delivered from) triggers a reassessment now. A change of price only does not."),
    ("RX-RD-4", "Not read here", "Certificate and insurance expiry are not read: they stay with the procurement team's "
     "own check."),
]

# assessment, third party, last assessed (days before the company date) or None
ASSESSMENTS = [("RXAS-1", "RXV-1", 800), ("RXAS-2", "RXV-2", 200), ("RXAS-3", "RXV-3", 330), ("RXAS-4", "RXV-4", 400),
               ("RXAS-5", "RXV-5", None), ("RXAS-6", "RXV-6", 300), ("RXAS-7", "RXV-7", 731), ("RXAS-8", "RXV-8", 360)]

# incident, third party, days before the company date, severity, what happened
INCIDENTS = [
    ("RXTI-1", "RXV-2", 30, "high", "Payslips of 14 employees were posted to the wrong addresses."),
    ("RXTI-2", "RXV-3", 50, "low", "The customer portal was slow for an afternoon."),
    ("RXTI-3", "RXV-4", 500, "high", "A trailer of fittings was left unattended overnight and broken into."),
]

# change, third party, days before the company date, kind (scope or price), what changed
CHANGES = [
    ("RXCC-1", "RXV-4", 20, "scope", "Night trunking of pallets to Port Ilvane added to the haulage contract."),
    ("RXCC-2", "RXV-6", 40, "price", "The price per tonne of galvanising raised by 4 per cent."),
]

# list, relationship owner
LISTS = [
    ("RXDL-7101", "EMP-3300"),
    ("RXDL-7102", "EMP-3017"),
    ("RXDL-7103", "EMP-3018"),
    ("RXDL-7104", "EMP-3036"),
    ("RXDL-7105", "EMP-3301"),
    ("RXDL-7106", "EMP-3050"),
]
STATUS = "awaiting the third-party risk analyst"
ARRIVALS = [0, 2]


def list_record(today: date, lid, owner) -> dict:
    return {"id": lid, "owner_id": owner, "as_of": today.isoformat(), "status": STATUS}


def build(today: date) -> dict:
    return {
        "tp_reassessment_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "tp_assessments": {a: {"id": a, "third_party_id": v,
                               "last_assessed_on": d_ago(today, n) if n is not None else None}
                           for a, v, n in ASSESSMENTS},
        "tp_incidents": {i: {"id": i, "third_party_id": v, "on": d_ago(today, n), "severity": s, "what": w}
                         for i, v, n, s, w in INCIDENTS},
        "tp_contract_changes": {c: {"id": c, "third_party_id": v, "on": d_ago(today, n), "kind": k, "what": w}
                                for c, v, n, k, w in CHANGES},
        "tp_due_lists": {r[0]: list_record(today, *r) for r in LISTS},
    }


def counts(d: dict) -> dict:
    return {"reassessment due lists": len(d.get("tp_due_lists", {}))}


def _arrive(store, n: int):
    """A new month's list for an owner on file."""
    row = LISTS[ARRIVALS[n % len(ARRIVALS)]]
    lid = f"RXDL-{7901 + n}"
    store.data["tp_due_lists"][lid] = list_record(store.settings.company_today, lid, row[1])
    return lid, f"The reassessment due list {lid} for {row[1]} was opened. It awaits the third-party risk analyst."


EVENTS = {"reassessment-list": _arrive}
