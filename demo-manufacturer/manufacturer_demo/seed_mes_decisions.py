"""Seed of the changes named staff make in the MES: the rule DR-8,
the record sets a change needs at the start, and the arrivals that lead to one. The rules every
system shares (DR-1 to DR-3) are in seed_decisions.py."""

from __future__ import annotations

from datetime import date

DECISION_RULES = [
    # id, title, text
    ("DR-8", "The batch record",
     "A batch is released only on a complete record. A test outside its limits is rejected and never released. "
     "A record incomplete, or a result missing, goes back for correction and is neither released nor rejected. "
     "A rejection and a record sent back give the reason."),
]
EVENTS: dict = {}  # kind of arrival -> its maker, as in the other seed files


def build_decisions(today: date) -> dict:
    """The record sets the changes of the MES add to the starting data: name -> records by id."""
    return {}
