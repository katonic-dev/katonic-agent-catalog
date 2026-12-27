"""Seed of the reporting and metrics system, the base: the dashboards, the company's inventory of BI assets. Each
dashboard has its owner (None where the inventory names none) and the tables of the warehouse it reads.

A part adds its own records beside these, each in a module seed_reporting_<part>.py, found by file name. A part never
changes a record of this file.
"""

from __future__ import annotations

from datetime import date

SET = "rp_dashboards"
FIELDS = ("id", "name", "owner_id", "reads")
# dashboard: id, name, owner_id, the tables it reads
ROWS = [
    ("DTB-1", "Daily orders", "EMP-3350", ["DTT-14", "DTT-11"]),
    ("DTB-2", "Stock cover", "EMP-3033", ["DTT-18"]),
    ("DTB-3", "Service visit performance", "EMP-3054", ["DTT-20"]),
    ("DTB-4", "Month-end close", "EMP-3151", ["DTT-16"]),
    ("DTB-5", "Regional sales against target", "EMP-3350", ["DTT-14", "DTT-11", "DTT-21"]),
    ("DTB-6", "Technician league table", None, ["DTT-20"]),
    ("DTB-7", "Site stock board", "EMP-3034", ["DTT-18"]),
    ("DTB-8", "Quarterly target tracker", "EMP-3350", ["DTT-14", "DTT-21"]),
    ("DTB-9", "Legacy customer segment report", "EMP-3350", ["DTT-13"]),
    ("DTB-10", "Campaign response tracker", None, ["DTT-13"]),
    ("DTB-11", "Headcount by grade trial", "EMP-3730", ["DTT-22"]),
]


def build(today: date) -> dict:
    return {SET: {row[0]: {**dict(zip(FIELDS, row)), "reads": list(row[3])} for row in ROWS}}


def counts(d: dict) -> dict:
    return {"dashboards": len(d.get(SET, {}))}


def dashboards_reading(d: dict, table_ids) -> list:
    """The dashboards that read any of the tables, in id order of the inventory."""
    wanted = set(table_ids)
    return [b for b in d.get(SET, {}).values() if wanted & set(b["reads"])]


EVENTS: dict = {}
