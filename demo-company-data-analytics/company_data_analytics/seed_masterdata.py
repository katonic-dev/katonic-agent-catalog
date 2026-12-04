"""Seed of the master data hub system, the base: the master data entities.

A part adds its own records beside these, each in a module seed_masterdata_<part>.py, found by file name. A part never
changes a record of this file.
"""

from __future__ import annotations

from datetime import date

SET = "ma_entities"
FIELDS = ("id", "name", "steward_id")
# master data entity: id, name, steward_id
ROWS = [
    ("DTE-1", "Customer", "EMP-3732"),
    ("DTE-2", "Supplier", "EMP-3732"),
    ("DTE-3", "Product", "EMP-3737"),
]


def build(today: date) -> dict:
    return {SET: {row[0]: dict(zip(FIELDS, row)) for row in ROWS}}


def counts(d: dict) -> dict:
    return {"master data entities": len(d.get(SET, {}))}


EVENTS: dict = {}
