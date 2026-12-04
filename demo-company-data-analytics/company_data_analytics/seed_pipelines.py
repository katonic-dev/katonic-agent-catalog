"""Seed of the pipelines and data quality system, the base: the pipelines.

A part adds its own records beside these, each in a module seed_pipelines_<part>.py, found by file name. A part never
changes a record of this file.
"""

from __future__ import annotations

from datetime import date

SET = "pi_pipelines"
FIELDS = ("id", "name", "schedule", "owner_id")
# pipeline: id, name, schedule, owner_id
ROWS = [
    ("DTP-1", "Order lines load", "every hour", "EMP-3726"),
    ("DTP-2", "Ledger load", "every night", "EMP-3727"),
    ("DTP-3", "Stock movements load", "every hour", "EMP-3735"),
    ("DTP-4", "Service visits load", "every night", "EMP-3726"),
    ("DTP-5", "Customer records load", "every night", "EMP-3727"),
    ("DTP-6", "Supplier records load", "every night", "EMP-3735"),
    ("DTP-7", "Forecast features build", "every night", "EMP-3730"),
    ("DTP-8", "Price list load", "every night", "EMP-3726"),
]


def build(today: date) -> dict:
    return {SET: {row[0]: dict(zip(FIELDS, row)) for row in ROWS}}


def counts(d: dict) -> dict:
    return {"pipelines": len(d.get(SET, {}))}


EVENTS: dict = {}
