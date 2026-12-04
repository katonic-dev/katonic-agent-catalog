"""Seed of the loans part of the document library: the loan rules ZZ-LN-1 and ZZ-LN-2, the documents out on loan and
the loan checks ZZC-7001 to ZZC-7003.

A loan check is the library's monthly look at one shelf: it lists the documents of the shelf that are out on loan. Each
loan carries the day the document was lent and the day its borrower was reminded, if any. Overdue Document Loan List
reads one loan check with every loan it found measured.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

RULES = [
    ("ZZ-LN-1", "Back within 30 days", "A document on loan is due back 30 days after it was lent. A document lent exactly "
     "30 days before is still within the 30 days."),
    ("ZZ-LN-2", "The borrower reminded first", "A document is called back only after its borrower has been reminded."),
]
DAYS = 30

# loan, document, shelf, borrower, lent days ago, borrower reminded days ago (None: no reminder on file)
LOANS = [
    ("ZZL-501", "Press shop cleaning procedure", "ZZS-1", "EMP-3025", 12, None),
    ("ZZL-502", "Northgate drainage drawing", "ZZS-2", "EMP-3031", 30, None),
    ("ZZL-503", "Ferry Row racking drawing", "ZZS-2", "EMP-3033", 45, 6),
    ("ZZL-504", "Steel coil mill certificate", "ZZS-3", "EMP-3021", 50, None),
]

# loan check, shelf, loans the check found
CHECKS = [
    ("ZZC-7001", "ZZS-1", ["ZZL-501"]),
    ("ZZC-7002", "ZZS-2", ["ZZL-502", "ZZL-503"]),
    ("ZZC-7003", "ZZS-3", ["ZZL-504"]),
]
STATUS = "awaiting the records keeper"


def build(today: date) -> dict:
    return {
        "lb_loan_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "lb_loans": {i: {"id": i, "title": title, "shelf_id": shelf, "borrower_id": borrower,
                         "lent_on": d_ago(today, lent),
                         "reminded_on": d_ago(today, reminded) if reminded is not None else None}
                     for i, title, shelf, borrower, lent, reminded in LOANS},
        "lb_loan_checks": {c: {"id": c, "shelf_id": shelf, "checked_on": d_ago(today, 0), "loans_found": list(found),
                               "status": STATUS} for c, shelf, found in CHECKS},
    }


def counts(d: dict) -> dict:
    return {"loan checks": len(d.get("lb_loan_checks", {}))}


def _arrive(store, n: int):
    """A new loan check: the month's look at the shelf of quality procedures."""
    cid = f"ZZC-{7901 + n}"
    store.data["lb_loan_checks"][cid] = {"id": cid, "shelf_id": "ZZS-1", "checked_on": d_ago(store.settings.company_today, 0),
                                         "loans_found": ["ZZL-501"], "status": STATUS}
    return cid, f"A loan check, {cid}, arrived for ZZS-1 Quality procedures. It awaits the records keeper."


EVENTS = {"loan-check": _arrive}
