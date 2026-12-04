"""Seed of the security monitoring system, the base: the log sources. It also builds the copy of the company's register,
which every system of this service reads.

A part adds its own records beside these, each in a module seed_monitoring_<part>.py, found by file name. A part never
changes a record of this file.
"""

from __future__ import annotations

from datetime import date

from .seed_register import build_register

SET = "mo_log_sources"
FIELDS = ("id", "name", "kind", "owner_id")
# log source: id, name, kind, owner_id
ROWS = [
    ("SELS-1", "Endpoint agent", "endpoint", "EMP-3706"),
    ("SELS-2", "Directory sign-in log", "identity", "EMP-3709"),
    ("SELS-3", "Mail gateway log", "email", "EMP-3701"),
    ("SELS-4", "Cloud audit log", "cloud", "EMP-3706"),
    ("SELS-5", "Firewall log", "network", "EMP-3706"),
    ("SELS-6", "Data loss tool", "data", "EMP-3712"),
]


def build(today: date) -> dict:
    return {**build_register(today), SET: {row[0]: dict(zip(FIELDS, row)) for row in ROWS}}


def counts(d: dict) -> dict:
    return {"log sources": len(d.get(SET, {}))}


EVENTS: dict = {}
