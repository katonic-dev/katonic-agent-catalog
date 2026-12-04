"""Seed of the privacy and AI governance system, the base: the systems.

A part adds its own records beside these, each in a module seed_privacy_<part>.py, found by file name. A part never
changes a record of this file.
"""

from __future__ import annotations

from datetime import date

SET = "pv_systems"
FIELDS = ("id", "name", "owner_id", "status")
# system: id, name, owner_id, status
ROWS = [
    ("RXS-1", "Finance and ERP system", "EMP-3002", "in use"),
    ("RXS-2", "Payroll and HR system", "EMP-3017", "in use"),
    ("RXS-3", "Customer service desk", "EMP-3043", "in use"),
    ("RXS-4", "Field service app", "EMP-3100", "in use"),
    ("RXS-5", "Warehouse management system", "EMP-3033", "in use"),
    ("RXS-6", "Time and attendance system", "EMP-3017", "retired"),
    ("RXS-7", "Sales pipeline system", "EMP-3350", "in use"),
    ("RXS-8", "Customer portal", "EMP-3039", "in use"),
]


def build(today: date) -> dict:
    return {SET: {row[0]: dict(zip(FIELDS, row)) for row in ROWS}}


def counts(d: dict) -> dict:
    return {"systems": len(d.get(SET, {}))}


EVENTS: dict = {}
