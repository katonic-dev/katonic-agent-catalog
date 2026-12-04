"""Seed of the model registry system, the base: the models.

A part adds its own records beside these, each in a module seed_models_<part>.py, found by file name. A part never
changes a record of this file.
"""

from __future__ import annotations

from datetime import date

SET = "mo_models"
FIELDS = ("id", "name", "owner_id")
# model: id, name, owner_id
ROWS = [
    ("DTM-1", "Weekly demand forecast", "EMP-3730"),
    ("DTM-2", "Late delivery risk", "EMP-3736"),
    ("DTM-3", "Service visit duration", "EMP-3730"),
    ("DTM-4", "Stock-out risk", "EMP-3736"),
]


def build(today: date) -> dict:
    return {SET: {row[0]: dict(zip(FIELDS, row)) for row in ROWS}}


def counts(d: dict) -> dict:
    return {"models": len(d.get(SET, {}))}


EVENTS: dict = {}
