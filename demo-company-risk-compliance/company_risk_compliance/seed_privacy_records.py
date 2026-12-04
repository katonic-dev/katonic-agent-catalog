"""Seed of the records part of the privacy and AI governance system: the records rules RX-PR-1 to RX-PR-5, the data
maps RXDM-1 to RXDM-8 (one for each system, with the personal data it holds and the vendors that process it), the
records of processing RXPR-1 to RXPR-3, and the update checks RXPU-9101 to RXPU-9105, each for a set of systems.

The data protection officer keeps the records of processing that the simulated data protection law of Meridia asks
for. Systems change faster than records: a new system handles personal data with no record, a retired system is still
named, a vendor starts processing and no record names it. Processing Records Update Check reads one check with every
system measured. The data protection officer approves each change; nothing here changes a record.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

RULES = [
    ("RX-PR-1", "A record for each system", "Every system in use that holds personal data on its data map is named in "
     "at least one record of processing."),
    ("RX-PR-2", "No retired system", "A record names no retired system."),
    ("RX-PR-3", "Every processor named", "Every vendor that processes a system's personal data on its data map is named "
     "as a processor in a record that names the system."),
    ("RX-PR-4", "No personal data", "A system whose data map holds no personal data needs no record."),
    ("RX-PR-5", "Approval", "The data protection officer approves every change to a record. The check changes none."),
]
# data map, system, personal data held (categories), whose, vendors that process it
MAPS = [
    ("RXDM-1", "RXS-1", ["supplier contact names", "bank details"], "suppliers' staff", ["RXV-3"]),
    ("RXDM-2", "RXS-2", ["names", "bank details", "salaries", "sickness absence"], "employees", ["RXV-2"]),
    ("RXDM-3", "RXS-3", ["names", "contact details", "complaints"], "customers", []),
    ("RXDM-4", "RXS-4", ["customer addresses", "engineer locations"], "customers and employees", ["RXV-3"]),
    ("RXDM-5", "RXS-5", [], "", []),
    ("RXDM-6", "RXS-6", ["names", "clock-in times"], "employees", []),
    ("RXDM-7", "RXS-7", ["prospect contact names", "call notes"], "prospects", []),
    ("RXDM-8", "RXS-8", ["names", "addresses", "order history"], "customers", ["RXV-3"]),
]
# record of processing, purpose, systems, processors, owner, last reviewed (days before the company date)
RECORDS = [
    ("RXPR-1", "Paying suppliers", ["RXS-1"], ["RXV-3"], "EMP-3002", 120),
    ("RXPR-2", "Paying and managing employees", ["RXS-2", "RXS-6"], [], "EMP-3017", 410),
    ("RXPR-3", "Serving customers", ["RXS-3", "RXS-8"], [], "EMP-3043", 260),
]
# check, title, systems
CHECKS = [
    ("RXPU-9101", "Finance", ["RXS-1"]),
    ("RXPU-9102", "People", ["RXS-2", "RXS-6"]),
    ("RXPU-9103", "Customers", ["RXS-3", "RXS-4", "RXS-8"]),
    ("RXPU-9104", "Sales and the warehouse", ["RXS-5", "RXS-7"]),
    ("RXPU-9105", "Every system", ["RXS-1", "RXS-2", "RXS-3", "RXS-4", "RXS-5", "RXS-6", "RXS-7", "RXS-8"]),
]
STATUS = "awaiting the data protection officer"
ARRIVALS = [2, 1]


def check_record(cid, title, systems) -> dict:
    return {"id": cid, "title": title, "system_ids": list(systems), "status": STATUS}


def build(today: date) -> dict:
    return {
        "pv_records_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "pv_data_maps": {m: {"id": m, "system_id": s, "personal_data": list(c), "whose": w, "vendor_ids": list(v)}
                         for m, s, c, w, v in MAPS},
        "pv_processing_records": {r: {"id": r, "purpose": p, "system_ids": list(s), "processor_ids": list(v),
                                      "owner_id": o, "last_reviewed_on": d_ago(today, n)}
                                  for r, p, s, v, o, n in RECORDS},
        "pv_update_checks": {c[0]: check_record(*c) for c in CHECKS},
    }


def counts(d: dict) -> dict:
    return {"records of processing": len(d.get("pv_processing_records", {})),
            "update checks": len(d.get("pv_update_checks", {}))}


def _arrive(store, n: int):
    """A new update check: one on file, opened again."""
    row = CHECKS[ARRIVALS[n % len(ARRIVALS)]]
    cid = f"RXPU-{9901 + n}"
    store.data["pv_update_checks"][cid] = check_record(cid, *row[1:])
    return cid, f"The data protection officer opened an update check of the records for {row[1].lower()}, in {cid}."


EVENTS = {"records-check": _arrive}
