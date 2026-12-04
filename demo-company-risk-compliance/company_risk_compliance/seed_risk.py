"""Seed of the risk system, the base: the risk units.

A part adds its own records beside these, each in a module seed_risk_<part>.py, found by file name. A part never
changes a record of this file.
"""

from __future__ import annotations

from datetime import date

SET = "rk_units"
FIELDS = ("id", "name", "department_id", "head_id")
# risk unit: id, name, department_id, head_id
ROWS = [
    ("RXU-1", "Production", "DEP-15", "EMP-3024"),
    ("RXU-2", "Warehouse and transport", "DEP-18", "EMP-3033"),
    ("RXU-3", "Installation", "DEP-22", "EMP-3046"),
    ("RXU-4", "Finance", "DEP-11", "EMP-3002"),
    ("RXU-5", "Procurement", "DEP-14", "EMP-3020"),
    ("RXU-6", "Information technology", "DEP-13", "EMP-3018"),
]


def build(today: date) -> dict:
    return {SET: {row[0]: dict(zip(FIELDS, row)) for row in ROWS}}


def counts(d: dict) -> dict:
    return {"risk units": len(d.get(SET, {}))}


EVENTS: dict = {}
