"""Seed of the internal audit system, the base: the auditable areas.

A part adds its own records beside these, each in a module seed_audit_<part>.py, found by file name. A part never
changes a record of this file.
"""

from __future__ import annotations

from datetime import date

SET = "au_areas"
FIELDS = ("id", "name", "owner_id")
# auditable area: id, name, owner_id
ROWS = [
    ("RXA-1", "Purchase to pay", "EMP-3003"),
    ("RXA-2", "Payroll", "EMP-3017"),
    ("RXA-3", "Inventory and warehouse", "EMP-3033"),
    ("RXA-4", "IT general controls", "EMP-3018"),
    ("RXA-5", "Health and safety at the plant", "EMP-3024"),
    ("RXA-6", "Order to cash", "EMP-3012"),
    ("RXA-7", "Treasury", "EMP-3010"),
    ("RXA-8", "Installation projects", "EMP-3046"),
    ("RXA-9", "Fleet and transport", "EMP-3036"),
]


def build(today: date) -> dict:
    return {SET: {row[0]: dict(zip(FIELDS, row)) for row in ROWS}}


def counts(d: dict) -> dict:
    return {"auditable areas": len(d.get(SET, {}))}


EVENTS: dict = {}
