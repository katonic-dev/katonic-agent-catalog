"""Seed of the control testing system, the base: the controls.

A part adds its own records beside these, each in a module seed_controls_<part>.py, found by file name. A part never
changes a record of this file.
"""

from __future__ import annotations

from datetime import date

SET = "ct_controls"
FIELDS = ("id", "title", "owner_id", "frequency")
# control: id, title, owner_id, frequency
ROWS = [
    ("RXC-1", "Three-way match before a supplier invoice is paid", "EMP-3003", "each invoice"),
    ("RXC-2", "Call-back before a supplier's bank details change", "EMP-3006", "each change"),
    ("RXC-3", "Quarterly access review of the finance system", "EMP-3018", "quarterly"),
    ("RXC-4", "Monthly bank reconciliation", "EMP-3011", "monthly"),
    ("RXC-5", "Second approval of a journal over the limit", "EMP-3002", "each journal"),
    ("RXC-6", "Leaver's accounts disabled by the last working day", "EMP-3018", "each leaver"),
    ("RXC-7", "Final inspection before a batch is dispatched", "EMP-3028", "each batch"),
    ("RXC-8", "Forklift licences checked", "EMP-3033", "monthly"),
    ("RXC-9", "Restore test of the finance system backup", "EMP-3018", "quarterly"),
    ("RXC-10", "Price change approved before it takes effect", "EMP-3350", "each change"),
    ("RXC-11", "Due diligence before a new supplier's first order", "EMP-3020", "each new supplier"),
    ("RXC-12", "Payroll changes checked by a second person", "EMP-3017", "each payroll run"),
    ("RXC-13", "Press guards checked at the start of each shift", "EMP-3025", "each shift"),
    ("RXC-14", "Planned maintenance of the presses", "EMP-3030", "monthly"),
    ("RXC-15", "Stock count of the high-value lines", "EMP-3034", "monthly"),
    ("RXC-16", "Review of key suppliers' delivery performance", "EMP-3020", "quarterly"),
    ("RXC-17", "Conflict declaration by each member of a tender panel", "EMP-3020", "each tender"),
]


def build(today: date) -> dict:
    return {SET: {row[0]: dict(zip(FIELDS, row)) for row in ROWS}}


def counts(d: dict) -> dict:
    return {"controls": len(d.get(SET, {}))}


EVENTS: dict = {}
