"""Seed of the request part of the internal audit system: the request list rules RX-AR-1 to RX-AR-4, the request lists
of the engagements, the ones closed, RXL-5001 to RXL-5005, and the ones sent for this year, RXL-5101 to RXL-5105, the
items requested in the prior year, RXY-1 to RXY-13, and the receipts log, RXZ-1 to RXZ-7.

At the start of an engagement the auditor sends the area's owner a request list: the items of the prior year's list
whose topic is in this year's scope, due by a date. The receipts log keeps each file the owner gives, with the
engagement it was given for. Audit Request List Tracker reads one request list with every item measured. The auditor
accepts what arrives.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

RULES = [
    ("RX-AR-1", "In scope", "An item of the prior year's list goes on this year's list when its topic is in this year's "
     "scope. An item whose topic is not in scope is left off."),
    ("RX-AR-2", "Received", "An item is received when the receipts log holds a file for it given for this engagement. A "
     "file given for the prior year's engagement does not count."),
    ("RX-AR-3", "The due date", "An item not received is overdue from the day after the list's due date. On the due date "
     "itself it is not yet overdue."),
    ("RX-AR-4", "The auditor accepts", "A file received is not accepted until the auditor accepts it."),
]

# prior list, area, closed (days before the company date)
CLOSED = [("RXL-5001", "RXA-1"), ("RXL-5002", "RXA-2"), ("RXL-5003", "RXA-4"), ("RXL-5004", "RXA-3"), ("RXL-5005", "RXA-9")]

# item, prior list, the item, its topic
ITEMS = [
    ("RXY-1", "RXL-5001", "the supplier master change log for the period", "supplier set-up"),
    ("RXY-2", "RXL-5001", "the invoice approval matrix in force", "invoice approval"),
    ("RXY-3", "RXL-5001", "the payment run reports with their approvals", "payment runs"),
    ("RXY-4", "RXL-5001", "the petty cash count sheets", "petty cash"),
    ("RXY-5", "RXL-5002", "the list of starters and leavers in the period", "starters and leavers"),
    ("RXY-6", "RXL-5002", "the payroll change reports with their second checks", "payroll changes"),
    ("RXY-7", "RXL-5003", "the access review sign-offs of the period", "access reviews"),
    ("RXY-8", "RXL-5003", "the backup restore test reports", "backups"),
    ("RXY-9", "RXL-5004", "the stock count results with their recounts", "stock counts"),
    ("RXY-10", "RXL-5004", "the stock write-offs with their approvals", "write-offs"),
    ("RXY-11", "RXL-5005", "the vehicle check sheets of the weeks sampled", "vehicle checks"),
    ("RXY-12", "RXL-5005", "the driver licence checks", "driver licences"),
    ("RXY-13", "RXL-5005", "the fuel card statements", "fuel cards"),
]

# list, area, auditor, prior list, sent and due (days before the company date; negative: after it), scope
LISTS = [
    ("RXL-5101", "RXA-1", "EMP-3695", "RXL-5001", 19, 5, ["supplier set-up", "invoice approval", "payment runs"]),
    ("RXL-5102", "RXA-2", "EMP-3694", "RXL-5002", 14, 0, ["starters and leavers", "payroll changes"]),
    ("RXL-5103", "RXA-4", "EMP-3696", "RXL-5003", 17, 3, ["access reviews", "backups"]),
    ("RXL-5104", "RXA-3", "EMP-3695", "RXL-5004", 8, -6, ["stock counts", "write-offs"]),
    ("RXL-5105", "RXA-9", "EMP-3694", "RXL-5005", 15, 1, ["vehicle checks", "driver licences"]),
]

# receipt, list, item, file, arrived (days before the company date)
RECEIPTS = [
    ("RXZ-1", "RXL-5101", "RXY-1", "supplier-master-changes.xlsx", 6),
    ("RXZ-2", "RXL-5101", "RXY-2", "approval-matrix.pdf", 4),
    ("RXZ-3", "RXL-5102", "RXY-5", "starters-leavers.xlsx", 2),
    ("RXZ-4", "RXL-5003", "RXY-7", "access-review-signoffs.pdf", 370),
    ("RXZ-5", "RXL-5103", "RXY-8", "restore-tests.pdf", 5),
    ("RXZ-6", "RXL-5105", "RXY-11", "vehicle-checks.pdf", 1),
    ("RXZ-7", "RXL-5105", "RXY-12", "licence-checks.xlsx", 2),
]
STATUS = "awaiting the auditor"
ARRIVALS = [0, 3]


def list_record(today: date, lid, area, auditor, prior, sent, due, scope) -> dict:
    return {"id": lid, "area_id": area, "auditor_id": auditor, "prior_list_id": prior, "sent_on": d_ago(today, sent),
            "due_on": d_ago(today, due), "scope": list(scope), "status": STATUS}


def build(today: date) -> dict:
    closed = {i: {"id": i, "area_id": a, "closed_on": d_ago(today, 360), "status": "closed"} for i, a in CLOSED}
    return {
        "au_request_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "au_request_lists": {**closed, **{r[0]: list_record(today, *r) for r in LISTS}},
        "au_prior_requests": {i: {"id": i, "list_id": l, "item": t, "topic": p} for i, l, t, p in ITEMS},
        "au_receipts": {i: {"id": i, "list_id": l, "item_id": t, "file": f, "arrived_on": d_ago(today, n)}
                        for i, l, t, f, n in RECEIPTS},
    }


def counts(d: dict) -> dict:
    return {"request lists": len(d.get("au_request_lists", {})), "receipts": len(d.get("au_receipts", {}))}


def _arrive(store, n: int):
    """A new request list: one of the lists on file, sent again with its due date ten days on."""
    row = LISTS[ARRIVALS[n % len(ARRIVALS)]]
    lid = f"RXL-{5901 + n}"
    store.data["au_request_lists"][lid] = list_record(store.settings.company_today, lid, row[1], row[2], row[3], 0, -10,
                                                      row[6])
    area = store.data["au_areas"][row[1]]["name"]
    return lid, f"A request list, {lid}, was sent for the audit of {area}. It awaits the auditor."


EVENTS = {"request-list": _arrive}
