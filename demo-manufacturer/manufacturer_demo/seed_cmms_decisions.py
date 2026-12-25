"""Seed of the changes named staff make in the CMMS: the rules DR-9, DR-10 and DR-11,
the record sets a change needs at the start, and the arrivals that lead to one. The rules every
system shares (DR-1 to DR-3) are in seed_decisions.py."""

from __future__ import annotations

from datetime import date

DECISION_RULES = [
    # id, title, text
    ("DR-9", "The permit to work",
     "A permit is issued by the safety manager, once, for an open work order, with a validity that begins "
     "on the company date or later and holds the planned day."),
    ("DR-10", "Scheduling a work order",
     "An open work order is scheduled only when the job pack for the day chosen is ready, on the company date or "
     "later. A repeat failure needs a word from the planner. The technician named holds the maintenance skill."),
    ("DR-11", "The maintenance request",
     "A request is accepted only with every detail recorded and no possible duplicate open, at the priority "
     "MX-5 gives, with a planned day, a failure code of the list and its hazards stated. A decline gives its reason; a "
     "decline as duplicate names the open work order or request."),
]
EVENTS: dict = {}  # kind of arrival -> its maker, as in the other seed files


def build_decisions(today: date) -> dict:
    """The record sets the changes of the CMMS add to the starting data: name -> records by id."""
    return {}
