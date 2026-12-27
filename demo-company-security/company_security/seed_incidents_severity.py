"""Seed of the severity part of the security incident register: the severity criteria SE-SC-1 to SE-SC-6 and the facts
of each incident, SEIF-7101 and up.

An incident's facts are what the incident lead knows of its effect: whether a core system is down, how many sites and
which business systems are affected, how many hosts and accounts, how many people's data is known to have left the
company and how many people's data is exposed, and whether the attempt was blocked. A fact not yet known is held as
unknown. Security Incident Severity Check reads one incident with each criterion measured on its facts.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at

MANY_PEOPLE = 100
RULES = [
    ("SE-SC-1", "SESV-1", "A core system is down."),
    ("SE-SC-2", "SESV-1", "Data of 100 people or more has left the company. Exactly 100 counts."),
    ("SE-SC-3", "SESV-2", "One site or one business system is affected."),
    ("SE-SC-4", "SESV-2", "Data of 1 to 99 people is exposed."),
    ("SE-SC-5", "SESV-3", "One host or one account, or a few, are affected."),
    ("SE-SC-6", "SESV-4", "An attempt was blocked with no effect on any system."),
]

# facts: incident, core system down, sites, business systems, hosts, accounts, people's data left, people's data
# exposed, blocked, updated (days ago, minute). None: unknown.
FACTS = [
    ("SEIF-7101", "SEIN-7101", False, 0, ["mail"], 1, 1, None, None, False, (3, "10:45")),
    ("SEIF-7102", "SEIN-7102", False, 0, [], 2, 1, 0, None, False, (1, "03:20")),
    ("SEIF-7103", "SEIN-7103", False, 0, [], 0, 0, 0, 0, True, (12, "16:35")),
    ("SEIF-7104", "SEIN-7104", False, 0, ["cloud storage"], 1, 1, 100, 100, False, (0, "07:15")),
    ("SEIF-7105", "SEIN-7105", False, 0, [], 1, 0, 0, 0, False, (3, "20:10")),
    ("SEIF-7106", "SEIN-7106", False, 0, ["customer service"], 1, 1, 100, 100, False, (8, "12:00")),
    ("SEIF-7107", "SEIN-7107", False, 0, ["service planning"], 1, 1, None, 40, False, (9, "12:10")),
    ("SEIF-7108", "SEIN-7108", False, 0, [], 1, 0, 0, 0, False, (6, "12:40")),
]


def build(today: date) -> dict:
    return {
        "ir_severity_criteria": {i: {"id": i, "level_id": lvl, "words": w} for i, lvl, w in RULES},
        "ir_incident_facts": {f: {"id": f, "incident_id": inc, "core_system_down": core, "sites_affected": sites,
                                  "business_systems_affected": list(systems), "hosts_affected": hosts,
                                  "accounts_affected": accounts, "people_data_left": left,
                                  "people_data_exposed": exposed, "blocked": blocked,
                                  "updated_at": at(today, *updated)}
                              for f, inc, core, sites, systems, hosts, accounts, left, exposed, blocked, updated
                              in FACTS},
    }


def counts(d: dict) -> dict:
    return {"incident facts": len(d.get("ir_incident_facts", {}))}
