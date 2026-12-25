"""Seed of the changes named staff make in the QMS: the rules DR-4, DR-5, DR-6, DR-7 and DR-15,
the record sets a change needs at the start, and the arrivals that lead to one. The rules every
system shares (DR-1 to DR-3) are in seed_decisions.py."""

from __future__ import annotations

from datetime import date

DECISION_RULES = [
    # id, title, text
    ("DR-4", "The disposition",
     "Containment comes before a disposition. Rework needs a released rework instruction. Return to supplier "
     "needs a supplier recorded. Use as is needs written grounds. With no measurement outside, the only "
     "disposition is release of the lot; with a measurement that cannot be told, there is none until it is "
     "taken again."),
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
     "with a non-conformance on the build names it."),
]
EVENTS: dict = {}  # kind of arrival -> its maker, as in the other seed files


def build_decisions(today: date) -> dict:
    """The record sets the changes of the QMS add to the starting data: name -> records by id."""
    return {}
