"""Seed of the security incident register system, the base: the severity levels.

A part adds its own records beside these, each in a module seed_incidents_<part>.py, found by file name. A part never
changes a record of this file.
"""

from __future__ import annotations

from datetime import date

SET = "ir_severity_levels"
FIELDS = ("id", "name", "meaning")
# severity level: id, name, meaning
ROWS = [
    ("SESV-1", "Severity 1", "A critical incident: a core system is down, or data of many people has left the company. The head of information security leads it."),
    ("SESV-2", "Severity 2", "A major incident: one site or one business system is affected, or data of a few people is exposed. The incident response lead leads it."),
    ("SESV-3", "Severity 3", "A contained incident: one host or one account is affected, and no data is known to have left. A senior security analyst leads it."),
    ("SESV-4", "Severity 4", "A minor incident: a breach of policy or a blocked attempt with no effect on any system. A security analyst handles it."),
]


def build(today: date) -> dict:
    return {SET: {row[0]: dict(zip(FIELDS, row)) for row in ROWS}}


def counts(d: dict) -> dict:
    return {"severity levels": len(d.get(SET, {}))}


EVENTS: dict = {}
