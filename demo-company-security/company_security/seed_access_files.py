"""Seed of the file exposure part of access security: the file exposure rules SE-FE-1 to SE-FE-5, the file stores
SEFS-1 and up, the approved partner domains SEPN-1 and up, the scanned files SEFL-9801 and up and the file scans
SEFX-9901 and up.

A data scan reads the files of one file store and records, for each, how many personal records and payment records it
found. Each file has a label, or none, an owner, and its sharing settings: a public link, the outside domains it is
shared with, and whether everyone in the company can open it. Sensitive File Exposure Report reads one scan with each
file measured.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

BULK_RECORDS = 10
RULES = [
    ("SE-FE-1", "Sensitive", "A file is sensitive when the data scan found personal or payment records in it, or it "
     "is labelled confidential or restricted."),
    ("SE-FE-2", "Exposed", "A sensitive file is exposed when it has a public link, is shared with an outside domain "
     "that is not an approved partner, or can be opened by everyone in the company while it holds personal or payment "
     "records."),
    ("SE-FE-3", "Proposed sharing change", "For a public link, remove the link. For an outside domain that is not an "
     "approved partner, remove that share. For a file everyone can open, limit it to the owner's department."),
    ("SE-FE-4", "Proposed label", "A file with payment records, or with 10 personal records or more, is labelled "
     "restricted; exactly 10 counts. A file with fewer personal records is labelled confidential. A label is proposed "
     "only where the file's own label is lower or missing."),
    ("SE-FE-5", "Owner", "Each change is proposed to the file's owner. A file with no owner goes to the owner of its "
     "file store."),
]

# file store: id, name, owner
STORES = [
    ("SEFS-1", "Finance team share", "EMP-3002"),
    ("SEFS-2", "Sales team site", "EMP-3039"),
    ("SEFS-3", "Plant engineering share", "EMP-3030"),
]
PARTNERS = [("SEPN-1", "harlow-freight.example", "the company's freight partner")]

# file: id, store, name, owner, label, personal records, payment records, public link, outside domains, everyone
FILES = [
    ("SEFL-9801", "SEFS-1", "supplier-bank-details.xlsx", "EMP-3006", "confidential", 0, 42, True, [], False),
    ("SEFL-9802", "SEFS-1", "payroll-run-november.csv", "EMP-3017", "restricted", 310, 0, False, [], True),
    ("SEFL-9803", "SEFS-1", "customer-contacts.xlsx", "EMP-3012", None, 10, 0, False, [], False),
    ("SEFL-9804", "SEFS-1", "canteen-menu.pdf", "EMP-3008", None, 0, 0, True, [], True),
    ("SEFL-9811", "SEFS-2", "price-list-freight.xlsx", "EMP-3039", "confidential", 0, 0, False,
     ["harlow-freight.example"], False),
    ("SEFL-9812", "SEFS-2", "order-export-third-quarter.csv", "EMP-3043", "internal", 9, 0, False,
     ["mailbox.example"], False),
    ("SEFL-9813", "SEFS-2", "trade-fair-contacts.xlsx", None, None, 25, 0, True, [], False),
    ("SEFL-9821", "SEFS-3", "press-line-drawings.pdf", "EMP-3030", "confidential", 0, 0, False, [], False),
    ("SEFL-9822", "SEFS-3", "maintenance-rota.xlsx", "EMP-3031", "internal", 0, 0, False, [], True),
]

# scan: id, store, ran (days ago), files
SCANS = [
    ("SEFX-9901", "SEFS-1", 1, ["SEFL-9801", "SEFL-9802", "SEFL-9803", "SEFL-9804"]),
    ("SEFX-9902", "SEFS-2", 1, ["SEFL-9811", "SEFL-9812", "SEFL-9813"]),
    ("SEFX-9903", "SEFS-3", 0, ["SEFL-9821", "SEFL-9822"]),
]


def scan_record(today: date, sid, store, days, files) -> dict:
    return {"id": sid, "store_id": store, "ran_on": d_ago(today, days), "file_ids": list(files)}


def build(today: date) -> dict:
    return {
        "ac_file_exposure_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "ac_file_stores": {s: {"id": s, "name": n, "owner_id": o} for s, n, o in STORES},
        "ac_partner_domains": {p: {"id": p, "domain": dom, "what": w} for p, dom, w in PARTNERS},
        "ac_scanned_files": {f: {"id": f, "store_id": s, "name": n, "owner_id": o, "label": label,
                                 "scan": {"personal_records": pr, "payment_records": pay},
                                 "sharing": {"public_link": link, "outside_domains": list(out), "everyone": everyone}}
                             for f, s, n, o, label, pr, pay, link, out, everyone in FILES},
        "ac_file_scans": {s[0]: scan_record(today, *s) for s in SCANS},
    }


def counts(d: dict) -> dict:
    return {"file scans": len(d.get("ac_file_scans", {})), "scanned files": len(d.get("ac_scanned_files", {}))}


def _arrive(store, n: int):
    """A new data scan of the plant engineering share, with the same two files."""
    sid = f"SEFX-{9991 + n}"
    store.data["ac_file_scans"][sid] = scan_record(store.settings.company_today, sid, "SEFS-3", 0,
                                                   ["SEFL-9821", "SEFL-9822"])
    return sid, f"A data scan, {sid}, of the plant engineering share is in. Its exposure report awaits drafting."


EVENTS = {"file-scan": _arrive}
