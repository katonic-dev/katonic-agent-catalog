"""Seed of the reporting and metrics system, the base: the dashboards.

A part adds its own records beside these, each in a module seed_reporting_<part>.py, found by file name. A part never
changes a record of this file.
"""

from __future__ import annotations

from datetime import date

SET = "rp_dashboards"
FIELDS = ("id", "name", "owner_id")
# dashboard: id, name, owner_id
ROWS = [
    ("DTB-1", "Daily orders", "EMP-3350"),
    ("DTB-2", "Stock cover", "EMP-3033"),
    ("DTB-3", "Service visit performance", "EMP-3054"),
    ("DTB-4", "Month-end close", "EMP-3151"),
]


def build(today: date) -> dict:
    return {SET: {row[0]: dict(zip(FIELDS, row)) for row in ROWS}}


def counts(d: dict) -> dict:
    return {"dashboards": len(d.get(SET, {}))}


EVENTS: dict = {}
