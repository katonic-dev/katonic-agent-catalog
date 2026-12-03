"""Seed of the QMS for Supplier Corrective Action Follow-Up: the corrective action requests to suppliers SCA-8501 to
SCA-8512, kept in one file for each supplier (the files of SUP-3101 to SUP-3106; SUP-3199 is not held).

The follow-up rules SC-1 to SC-6 are kept here as text; the QMS works them out in systems/qms_scar.py.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago, d_ahead
from .seed_erp import SUPPLIERS

SC_RULES = [
    ("SC-1", "Which requests are followed up",
     "Every request to the supplier that is open, and every request closed in the 90 days before the company date, is "
     "listed. A request closed earlier is not."),
    ("SC-2", "Overdue",
     "An open request with no response received after its response due date is overdue; the working days since the due "
     "date are counted. A request due on the company date is not yet overdue."),
    ("SC-3", "Awaiting response",
     "An open request with no response received whose due date has not passed is awaiting response, with the working days "
     "left."),
    ("SC-4", "Answered, not verified",
     "A request whose response is received but whose effectiveness check is not recorded is answered, not verified. Only a "
     "recorded effectiveness check closes a request."),
    ("SC-5", "Closed and missing dates",
     "A request with its effectiveness check recorded is closed. An open request with no response due date recorded cannot "
     "be told."),
    ("SC-6", "The proposal",
     "Any request overdue: chase the overdue responses. Otherwise any request answered, not verified: verify the answered "
     "requests. Otherwise any request that cannot be told: due dates missing. Otherwise nothing to follow up. The supplier "
     "quality engineer decides; the follow-up sends nothing to a supplier."),
]


def _sca(sid, supplier, ncr, words, raised_ago, due_in, today, response_ago=None, response=None, verified_ago=None,
         verified_by=None):
    return {"id": sid, "supplier_id": supplier, "ncr_id": ncr, "problem": words, "raised_on": d_ago(today, raised_ago),
            "response_due": d_ahead(today, due_in) if due_in is not None else None,
            "response_received_on": d_ago(today, response_ago) if response_ago is not None else None,
            "response": response,
            "verified_on": d_ago(today, verified_ago) if verified_ago is not None else None, "verified_by": verified_by,
            "status": "closed" if verified_ago is not None else "open"}


def scar_records(today: date) -> list[dict]:
    return [
        _sca("SCA-8501", "SUP-3101", "NCR-8111", "Porosity in the bore of CP-40 housing castings.", 60, -40, today, 45,
             "Pouring temperature window narrowed and checked each shift.", 20, "EMP-408"),
        _sca("SCA-8502", "SUP-3101", None, "Flash on the flange face of CP-65 housing castings.", 9, 5, today),
        _sca("SCA-8512", "SUP-3101", None, "Wrong heat number on the delivery note.", 160, -140, today, 145,
             "Delivery note checked against the cast tag.", 120, "EMP-408"),
        _sca("SCA-8503", "SUP-3102", None, "Bearings delivered without the grease grade marked on the box.", 24, -6, today),
        _sca("SCA-8504", "SUP-3102", None, "Two cartons of bearings short on one delivery.", 6, 8, today),
        _sca("SCA-8505", "SUP-3103", "NCR-8102", "Seal faces scratched in transit.", 30, -16, today, 12,
             "Seals now packed in separate trays with a foam layer."),
        _sca("SCA-8506", "SUP-3103", None, "Spring missing from one seal assembly.", 70, -50, today, 55,
             "Spring presence added to the final check.", 31, "EMP-408"),
        _sca("SCA-8507", "SUP-3104", None, "Bolt sets with mixed lengths in one bag.", 10, None, today),
        _sca("SCA-8508", "SUP-3104", None, "Thread damage on two bolts of one set.", 5, 9, today),
        _sca("SCA-8509", "SUP-3105", None, "Impeller vanes out of balance beyond the drawing limit.", 35, -11, today),
        _sca("SCA-8510", "SUP-3105", None, "Impeller bore with machining marks.", 28, -14, today, 9,
             "Finishing pass added on the impeller bore."),
        _sca("SCA-8511", "SUP-3105", None, "Certificate of conformity missing on one delivery.", 12, 0, today),
    ]


def build_scar(today: date) -> dict:
    files = {}
    for sid, _, _ in SUPPLIERS:
        files[f"SQF-{sid[4:]}"] = {"id": sid, "file": f"SQF-{sid[4:]}"}
    return {
        "qms_sc_rules": {rid: {"id": rid, "title": t, "text": x} for rid, t, x in SC_RULES},
        "qms_scars": {r["id"]: r for r in scar_records(today)},
        "qms_supplier_files": files,
    }
