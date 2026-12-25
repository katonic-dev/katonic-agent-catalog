"""Seed of the changes named staff make in the EHS system: the rule DR-14,
the record sets a change needs at the start, and the arrivals that lead to one. The rules every
system shares (DR-1 to DR-3) are in seed_decisions.py."""

from __future__ import annotations

from datetime import date

DECISION_RULES = [
    # id, title, text
    ("DR-14", "The incident record",
     "Days lost are recorded for an injury only, are never more than the days since the incident, and are only "
     "corrected upward, until a report to the regulator is on file. A regulator's report is recorded once, only "
     "for a reportable incident, with a filing day from the day it happened to the company date."),
]
EVENTS: dict = {}  # kind of arrival -> its maker, as in the other seed files


def build_decisions(today: date) -> dict:
    """The record sets the changes of the EHS system add to the starting data: name -> records by id."""
    return {}
