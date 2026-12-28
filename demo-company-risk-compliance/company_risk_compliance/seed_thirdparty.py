"""Seed of the third-party risk system, the base: the third parties.

A part adds its own records beside these, each in a module seed_thirdparty_<part>.py, found by file name. A part never
changes a record of this file.
"""

from __future__ import annotations

from datetime import date

SET = "tp_parties"
FIELDS = ("id", "name", "tier", "owner_id", "company_number")
# third party: id, name, tier, owner_id, company_number (its number in the simulated company registry of Meridia)
ROWS = [
    ("RXV-1", "Corvane Coil Supplies", "tier 2", "EMP-3300", "31877402"),
    ("RXV-2", "Pellworth Payroll Bureau", "tier 1", "EMP-3017", "22904415"),
    ("RXV-3", "Hallcombe Data Centres", "tier 1", "EMP-3018", "40518826"),
    ("RXV-4", "Brindlecombe Haulage", "tier 2", "EMP-3036", "48213307"),
    ("RXV-5", "Ostrey Office Cleaning", "tier 3", "EMP-3301", "17760931"),
    ("RXV-6", "Quarrel Bay Galvanising", "tier 2", "EMP-3300", "29934518"),
    ("RXV-7", "Oxmere Lift Servicing", "tier 2", "EMP-3050", "55120384"),
    ("RXV-8", "Thornwick Field Systems", "tier 1", "EMP-3050", "61947720"),
]


def build(today: date) -> dict:
    return {SET: {row[0]: dict(zip(FIELDS, row)) for row in ROWS}}


def counts(d: dict) -> dict:
    return {"third parties": len(d.get(SET, {}))}


EVENTS: dict = {}
