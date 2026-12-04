"""Seed of the data catalogue system, the base: the data domains. It also builds the copy of the company's register,
which every system of this service reads.

A part adds its own records beside these, each in a module seed_catalogue_<part>.py, found by file name. A part never
changes a record of this file.
"""

from __future__ import annotations

from datetime import date

from .seed_register import build_register

SET = "ca_domains"
FIELDS = ("id", "name", "owner_id")
# data domain: id, name, owner_id
ROWS = [
    ("DTD-1", "Sales", "EMP-3350"),
    ("DTD-2", "Finance", "EMP-3151"),
    ("DTD-3", "Operations", "EMP-3024"),
    ("DTD-4", "Customer service", "EMP-3043"),
    ("DTD-5", "Field service", "EMP-3054"),
    ("DTD-6", "People", "EMP-3015"),
]


def build(today: date) -> dict:
    return {**build_register(today), SET: {row[0]: dict(zip(FIELDS, row)) for row in ROWS}}


def counts(d: dict) -> dict:
    return {"data domains": len(d.get(SET, {}))}


EVENTS: dict = {}
