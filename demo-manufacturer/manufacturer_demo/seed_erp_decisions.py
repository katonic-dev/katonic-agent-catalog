"""Seed of the changes named staff make in the ERP: the rules DR-12, DR-13 and DR-16,
the table of reservations, empty at the start, and the arrivals that lead to a change. The rules every
system shares (DR-1 to DR-3) are in seed_decisions.py."""

from __future__ import annotations

from datetime import date

DECISION_RULES = [
    # id, title, text
    ("DR-12", "Releasing an order",
     "Only a planned order is released, by its own planner, and only when every row of its readiness check is "
     "ready. Release reserves its components for it. Stock reserved for one order is not available to another, and "
     "an order's own reservation is not counted against it."),
    ("DR-13", "Acting on an exception message",
     "A planner acts only on a message that stands, of the planner's own run, and does what the message asks. A "
     "past due order is given a new due day, on or after the company date; no other message takes a day."),
    ("DR-16", "Deciding an engineering change",
     "A change is approved only with an effectivity date and only when each component it brings in has both "
     "approvals (AS-1). Each order in progress or affected, each stock left and each purchase order affected is "
     "answered in the decision. A rejection gives its reason and answers no row."),
]
EVENTS: dict = {}  # kind of arrival -> its maker, as in the other seed files


def build_decisions(today: date) -> dict:
    """The record sets the changes of the ERP add to the starting data: name -> records by id."""
    return {"erp_reservations": {}}  # filled by release_production_order, one record for each component
