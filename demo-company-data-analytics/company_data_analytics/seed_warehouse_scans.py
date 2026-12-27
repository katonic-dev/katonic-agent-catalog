"""Seed of the scans part of the data warehouse: the personal data rules DT-PD-1 to DT-PD-4, the personal data
patterns, and the field scans DTPF-401 to DTPF-404, each of a new or changed table with a few sampled values of each of
its columns as it now stands.

The classification register is the data catalogue's: a column it holds as personal is classified. Personal Data Field
Check reads one scan with each column measured against the patterns and the register. DTPF-404 is the scan a named member
of staff decides on (systems/warehouse_decisions.py).
"""

from __future__ import annotations

from datetime import date, timedelta

from .seed_common import at

RULES = [
    ("DT-PD-1", "Patterns", "A column matches a personal data pattern by its name (a person's name or a date of birth) "
     "or where every sampled value matches the pattern of an email address, a phone number or a staff number."),
    ("DT-PD-2", "Classified", "A column that matches a pattern and that the classification register holds as personal "
     "is classified."),
    ("DT-PD-3", "Not classified", "A column that matches a pattern and that the register does not hold as personal, or "
     "does not hold at all, is not classified. The privacy steward confirms whether it is personal data."),
    ("DT-PD-4", "No pattern", "A column that matches no pattern is listed as such; the scan says nothing more of it."),
]
# pattern, how it is matched, what it matches: a column name, or a regular expression every sampled value matches
PATTERNS = [
    ("person's name", "name", ["Name", "FullName", "FirstName", "LastName", "ContactName"]),
    ("date of birth", "name", ["BirthDate", "DateOfBirth", "Dob"]),
    ("email address", "values", r"^[^@\s]+@[^@\s]+\.[a-z]+$"),
    ("phone number", "values", r"^\+?[0-9][0-9 ]{7,}$"),
    ("staff number", "values", r"^EMP-[0-9]{4}$"),
]
# scan, table, why scanned, days back, clock, columns as (name, sampled values)
SCANS = [
    ("DTPF-401", "DTT-19", "changed: the column ContactPhone was added", 0, "05:40", [
        ("VisitId", ["880101", "880102", "880117", "880120", "880131"]),
        ("TechnicianId", ["EMP-3051", "EMP-3052", "EMP-3051", "EMP-3053", "EMP-3052"]),
        ("ArrivedAt", ["{d1} 09:10", "{d1} 11:25", "{d2} 08:40", "{d2} 13:05", "{d3} 10:00"]),
        ("FinishedAt", ["{d1} 10:02", "{d1} 12:40", "{d2} 09:55", "{d2} 14:30", "{d3} 11:15"]),
        ("Outcome", ["fixed", "second visit", "fixed", "fixed", "parts ordered"]),
        ("ContactPhone", ["+44 7700 900112", "+44 7700 900245", "+44 7700 900318", "+44 7700 900467",
                          "+44 7700 900590"]),
    ]),
    ("DTPF-402", "DTT-13", "changed: the column Phone was added", 0, "05:45", [
        ("CustomerId", ["30011", "30024", "30107", "30218", "30302"]),
        ("Name", ["Rowan Pellow", "Jory Kitto", "Ellis Vosper", "Tamsin Rowe", "Kerensa Hosken"]),
        ("Email", ["rowan@pellow.example", "jory@kitto.example", "ellis@vosper.example", "tamsin@rowe.example",
                   "kerensa@hosken.example"]),
        ("Phone", ["01632 960112", "01632 960245", "01632 960318", "01632 960467", "01632 960590"]),
        ("Region", ["North", "South", "East", "West", "North"]),
        ("Segment", ["retail", "trade", "retail", "key account", "trade"]),
    ]),
    ("DTPF-403", "DTT-17", "new to the scan", 0, "05:50", [
        ("MovementId", ["990011", "990012", "990013", "990014", "990015"]),
        ("ProductCode", ["PR-1001", "PR-1017", "PR-1240", "PR-1002", "PR-1310"]),
        ("Site", ["Northgate", "Riverside", "Northgate", "Eastfield", "Riverside"]),
        ("Quantity", ["12", "40", "6", "100", "24"]),
        ("MovedAt", ["{d1} 06:10", "{d1} 07:45", "{d1} 09:20", "{d2} 10:05", "{d2} 14:50"]),
    ]),
    # ServicePhone is new to the register, and every value of it is the company's own support line
    ("DTPF-404", "DTT-25", "changed: the column ServicePhone was added", 0, "05:55", [
        ("CallbackId", ["71001", "71002", "71003"]),
        ("ContactName", ["Tegen Rosewarne", "Piran Hocking", "Loveday Skewes"]),
        ("ContactPhone", ["01632 960701", "01632 960702", "01632 960703"]),
        ("ServicePhone", ["01632 960700", "01632 960700", "01632 960700"]),
        ("Region", ["North", "East", "North"]),
    ]),
]
STATUS = "scanned, awaiting the privacy steward"
STEWARD = "EMP-3731"


def _fill(value: str, today: date) -> str:
    for n in range(10):
        value = value.replace("{d%d}" % n, (today - timedelta(days=n)).isoformat())
    return value


def build(today: date) -> dict:
    return {
        "wh_field_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "wh_field_patterns": {p: {"id": p, "matched_by": how, "match": what} for p, how, what in PATTERNS},
        "wh_field_scans": {s: {"id": s, "table_id": t, "why": why, "scanned_at": at(today, back, clock),
                               "steward_id": STEWARD, "status": STATUS,
                               "columns": [{"name": c, "samples": [_fill(v, today) for v in vals]} for c, vals in cols]}
                           for s, t, why, back, clock, cols in SCANS},
    }


def counts(d: dict) -> dict:
    return {"field scans": len(d.get("wh_field_scans", {}))}


def _arrive(store, n: int):
    """A new field scan, a copy of DTPF-401."""
    sid = f"DTPF-{901 + n}"
    source = build(store.settings.company_today)["wh_field_scans"]["DTPF-401"]  # as at the start, undecided
    store.data["wh_field_scans"][sid] = {**source,
                                         "id": sid, "scanned_at": at(store.settings.company_today, 0, "06:20")}
    return sid, f"A field scan, {sid}, of DTT-19 service.Visits was made. It awaits the privacy steward."


EVENTS = {"field-scan": _arrive}
