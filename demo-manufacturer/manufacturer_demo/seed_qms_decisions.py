"""Seed of the changes named staff make in the QMS: the rules DR-4, DR-5, DR-6, DR-7 and DR-15,
the record sets a change needs at the start, and the arrivals that lead to one. The rules every
system shares (DR-1 to DR-3) are in seed_decisions.py."""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago, d_ahead, first_free, long_date
from .seed_erp import who

DECISION_RULES = [
    # id, title, text
    ("DR-4", "The disposition",
     "A containment and a disposition are recorded on an open report, and containment comes first. Rework needs a released rework instruction. Return to supplier "
     "needs a supplier recorded. Use as is needs written grounds. With no measurement outside, the only "
     "disposition is release of the lot, which is open to no other report; with a measurement that cannot be "
     "told, there is none until it is taken again."),
    ("DR-5", "A critical characteristic",
     "On a critical characteristic the material review board decides, and the quality manager records the "
     "decision with the reference of the board's minute."),
    ("DR-6", "The supplier notice",
     "A supplier notice is sent once, when nothing is missing. It opens one corrective action request, due on "
     "the day the notice gives. Where a measurement was taken with a gauge out of calibration, the sender "
     "writes why the evidence stands. The notice of a closed report may still be sent."),
    ("DR-7", "The effectiveness check",
     "A corrective action is verified only after the supplier has answered, on or after the day of the answer. "
     "Not effective keeps it open with a new due day, 10 working days on."),
    ("DR-15", "The warranty claim",
     "A claim out of warranty, made late, or with no commissioning recorded is not accepted. A claim accepted "
     "with a non-conformance on the build names it. A claim is rejected, with its reason, only when out of "
     "warranty or late."),
]
ANSWERED_FIRST = ("SCA-8503", "SCA-8509")  # the overdue requests the first two answers are for
ANSWERS = {"SCA-8503": "Grease grade printed on every box label and checked at packing.",
           "SCA-8509": "Balancing rig set again and every impeller balanced before dispatch."}
ANSWER = "Cause found at our works, the process corrected and the stock checked."
ANSWERED_AT_ONCE = [
    # supplier, problem, the answer
    ("SUP-3104", "Bolt sets packed without the size on the bag.", "Size printed on every bag."),
    ("SUP-3106", "Bar stock delivered with the end caps missing.", "End caps added to the packing check."),
]


def supplier_response_received(store, n: int):
    """A supplier answers a corrective action request: SCA-8503, then SCA-8509, then the others that wait, the highest
    number first. When none waits, a request raised and answered on the company date arrives, from SCA-8570."""
    today, d = store.settings.plant_today, store.data
    scars = d["qms_scars"]
    waiting = [i for i, x in scars.items() if x["status"] == "open" and not x["response_received_on"]]
    sid = next((i for i in ANSWERED_FIRST if i in waiting), max(waiting, default=None, key=lambda i: int(i[4:])))
    if sid is None:
        supplier, problem, answer = ANSWERED_AT_ONCE[n % len(ANSWERED_AT_ONCE)]
        sid = f"SCA-{first_free(scars, 'SCA-', 8570)}"
        scars[sid] = {"id": sid, "supplier_id": supplier, "ncr_id": None, "problem": problem, "raised_on": d_ago(today, 0),
                      "response_due": d_ahead(today, 14), "response_received_on": None, "response": None,
                      "verified_on": None, "verified_by": None, "status": "open"}
    else:
        answer = ANSWERS.get(sid, ANSWER) if not scars[sid].get("earlier_responses") else ANSWER
    x = scars[sid]
    x["response"], x["response_received_on"] = answer, d_ago(today, 0)
    return sid, f"{who(d, x['supplier_id'])} answers {sid} on {long_date(x['response_received_on'])}: \"{answer}\""


EVENTS: dict = {"supplier-response-received": supplier_response_received}


def build_decisions(today: date) -> dict:
    """The record sets the changes of the QMS add to the starting data: name -> records by id."""
    return {}
