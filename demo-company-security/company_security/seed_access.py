"""Seed of the access security system, the base: the privileged roles.

A part adds its own records beside these, each in a module seed_access_<part>.py, found by file name. A part never
changes a record of this file.
"""

from __future__ import annotations

from datetime import date

SET = "ac_privileged_roles"
FIELDS = ("id", "name", "scope", "owner_id")
# privileged role: id, name, scope, owner_id
ROWS = [
    ("SEPR-1", "Directory administrator", "the whole directory", "EMP-3018"),
    ("SEPR-2", "Server administrator", "the servers at Northgate and Ferry Row", "EMP-3018"),
    ("SEPR-3", "Cloud subscription owner", "the company's cloud subscription", "EMP-3018"),
    ("SEPR-4", "Mail administrator", "the mail gateway and the mailboxes", "EMP-3018"),
    ("SEPR-5", "Firewall administrator", "the firewalls of the three sites", "EMP-3018"),
    ("SEPR-6", "Backup operator", "the backup server and its copies", "EMP-3135"),
    ("SEPR-7", "ERP administrator", "the ERP system", "EMP-3002"),
    ("SEPR-8", "Payroll administrator", "the payroll and HR system", "EMP-3014"),
]


def build(today: date) -> dict:
    return {SET: {row[0]: dict(zip(FIELDS, row)) for row in ROWS}}


def counts(d: dict) -> dict:
    return {"privileged roles": len(d.get(SET, {}))}


EVENTS: dict = {}
