"""Seed of the security assurance system, the base: the policies.

A part adds its own records beside these, each in a module seed_assurance_<part>.py, found by file name. A part never
changes a record of this file.
"""

from __future__ import annotations

from datetime import date

SET = "sa_policies"
FIELDS = ("id", "title", "owner_id")
# policy: id, title, owner_id
ROWS = [
    ("SEPL-1", "Information security policy", "EMP-3700"),
    ("SEPL-2", "Access control standard", "EMP-3709"),
    ("SEPL-3", "Vulnerability management standard", "EMP-3708"),
    ("SEPL-4", "Incident response standard", "EMP-3705"),
    ("SEPL-5", "Data handling standard", "EMP-3712"),
    ("SEPL-6", "Supplier security standard", "EMP-3710"),
    ("SEPL-7", "Logging and monitoring standard", "EMP-3701"),
    ("SEPL-8", "Acceptable use standard", "EMP-3711"),
]


def build(today: date) -> dict:
    return {SET: {row[0]: dict(zip(FIELDS, row)) for row in ROWS}}


def counts(d: dict) -> dict:
    return {"policies": len(d.get(SET, {}))}


EVENTS: dict = {}
