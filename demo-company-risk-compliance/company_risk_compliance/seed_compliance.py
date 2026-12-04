"""Seed of the compliance system, the base: the business lines. It also builds the copy of the company's register,
which every system of this service reads.

A part adds its own records beside these, each in a module seed_compliance_<part>.py, found by file name. A part never
changes a record of this file.
"""

from __future__ import annotations

from datetime import date

from .seed_register import build_register

SET = "cp_business_lines"
FIELDS = ("id", "name", "entity_id", "owner_id")
# business line: id, name, entity_id, owner_id
ROWS = [
    ("RXB-1", "Metal fittings manufacturing", "ENT-1", "EMP-3023"),
    ("RXB-2", "Warehousing and road delivery", "ENT-2", "EMP-3032"),
    ("RXB-3", "Installation and field maintenance", "ENT-3", "EMP-3045"),
    ("RXB-4", "Trade sales and key accounts", "ENT-2", "EMP-3039"),
]


def build(today: date) -> dict:
    return {**build_register(today), SET: {row[0]: dict(zip(FIELDS, row)) for row in ROWS}}


def counts(d: dict) -> dict:
    return {"business lines": len(d.get(SET, {}))}


EVENTS: dict = {}
