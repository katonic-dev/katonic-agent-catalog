"""Seed of the fact sheet part of the security incident register: the fact sheet rules SE-FS-1 to SE-FS-7 and the
notice details of each incident, SEND-7101 and up.

A notice about an incident, to a customer, an insurer or a regulator, is written by other people from a short list of
facts. The notice details hold what the incident lead recorded for that list beside the incident's facts: the alert
that detected it, the types of data affected and the minute it was contained. A detail not yet known is held as
unknown. Security Incident Fact Sheet reads one incident with each fact stated or marked not yet known.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at

RULES = [
    ("SE-FS-1", "When it was detected", "The minute of the alert that detected the incident. Where no alert is named, "
     "the minute the case was opened."),
    ("SE-FS-2", "Earliest known activity", "The first minute of the incident's window."),
    ("SE-FS-3", "Systems affected", "The business systems, hosts and accounts the incident affects."),
    ("SE-FS-4", "Types of data affected", "The types of data affected, as the incident lead recorded them. None is a "
     "known fact; not recorded is not yet known."),
    ("SE-FS-5", "People whose data has left the company", "The count of people. A count of 0 is a known fact; no count "
     "is not yet known."),
    ("SE-FS-6", "People whose data is exposed", "The count of people. A count of 0 is a known fact; no count is not yet "
     "known."),
    ("SE-FS-7", "Containment", "The minute the incident was contained, or that it is not yet contained."),
]

# notice details: incident, detecting alert, data types (None: unknown), contained (days ago, minute) or None
DETAILS = [
    ("SEND-7101", "SEIN-7101", "SEA-7204", ["mail contents", "contact details"], (3, "10:40")),
    ("SEND-7102", "SEIN-7102", "SEA-7211", None, None),
    ("SEND-7103", "SEIN-7103", None, [], (12, "16:30")),
    ("SEND-7104", "SEIN-7104", "SEA-7231", ["customer names", "order values"], None),
    ("SEND-7105", "SEIN-7105", "SEA-7264", [], None),
    ("SEND-7106", "SEIN-7106", None, ["customer names"], (8, "10:30")),
    ("SEND-7107", "SEIN-7107", None, ["customer names"], (9, "11:30")),
    ("SEND-7108", "SEIN-7108", "SEA-7267", [], (6, "12:20")),
]


def build(today: date) -> dict:
    return {
        "ir_fact_sheet_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "ir_notice_details": {n: {"id": n, "incident_id": inc, "detected_by_alert_id": alert,
                                  "data_types": None if types is None else list(types),
                                  "contained_at": at(today, *contained) if contained else None}
                              for n, inc, alert, types, contained in DETAILS},
    }


def counts(d: dict) -> dict:
    return {"notice details": len(d.get("ir_notice_details", {}))}
