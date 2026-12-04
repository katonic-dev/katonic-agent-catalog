"""Seed of the data warehouse system, the base: the compute pools.

A part adds its own records beside these, each in a module seed_warehouse_<part>.py, found by file name. A part never
changes a record of this file.
"""

from __future__ import annotations

from datetime import date

SET = "wh_pools"
FIELDS = ("id", "name", "size", "owner_id")
# compute pool: id, name, size, owner_id
ROWS = [
    ("DTW-1", "Reporting pool", "medium", "EMP-3733"),
    ("DTW-2", "Loading pool", "large", "EMP-3733"),
    ("DTW-3", "Data science pool", "small", "EMP-3729"),
]


def build(today: date) -> dict:
    return {SET: {row[0]: dict(zip(FIELDS, row)) for row in ROWS}}


def counts(d: dict) -> dict:
    return {"compute pools": len(d.get(SET, {}))}


EVENTS: dict = {}
