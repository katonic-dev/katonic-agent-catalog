"""Seed of the workload part of the timetabling system: the workload model WM-1 to WM-4, and the draft workload
allocations WLD-6001 to WLD-6005 of the School of Engineering and Computing for the year, each with the hours allocated
to each member of a team by activity.

An allocation holds the hours a school manager put in. The system works out every total and share; nothing here is a
figure worked out by hand.
"""

from __future__ import annotations

from datetime import date

from .seed_common import academic_year, year_short

FULL_TIME_HOURS = 1650
LOW, HIGH = 90.0, 110.0
RESEARCH_AT_LEAST = 20.0
ACTIVITIES = ("teaching", "assessment", "research", "administration")
CONTRACTS = ("teaching and research", "teaching only")

RULES = [
    ("WM-1", "Contracted hours", "A full-time contract is 1,650 hours a year; a part-time contract is that share of it."),
    ("WM-2", "Range of the load", "The hours allocated are from 90% to 110% of the contracted hours, both ends included."),
    ("WM-3", "Research time", "On a teaching and research contract at least 20% of the contracted hours are for "
     "research; exactly 20% keeps to it. On a teaching only contract the rule does not apply."),
    ("WM-4", "Contracts the model covers", "The model covers teaching and research contracts and teaching only "
     "contracts. It says nothing of other contracts, such as a visiting fellow's: those cases are for the head of "
     "school."),
]


def _who(sid, contract, fraction, hours):
    return {"staff_id": sid, "contract": contract, "fraction": fraction, "hours": dict(zip(ACTIVITIES, hours))}


ALLOCATIONS = [
    ("WLD-6001", "Civil Engineering teaching team", [
        _who("STF-421", "teaching and research", 1.0, (700, 250, 450, 250)),
        _who("STF-429", "teaching and research", 1.0, (800, 300, 400, 315)),
        _who("STF-432", "teaching and research", 0.5, (350, 100, 200, 150)),
    ]),
    ("WLD-6002", "Computing teaching team", [
        _who("STF-422", "teaching and research", 1.0, (900, 350, 350, 250)),
        _who("STF-423", "teaching and research", 1.0, (650, 250, 450, 300)),
        _who("STF-438", "teaching and research", 1.0, (700, 250, 400, 250)),
    ]),
    ("WLD-6003", "Structures research group", [
        _who("STF-431", "teaching and research", 1.0, (500, 200, 400, 300)),
        _who("STF-433", "teaching and research", 1.0, (850, 350, 250, 250)),
        _who("STF-436", "teaching and research", 1.0, (700, 250, 450, 250)),
    ]),
    ("WLD-6004", "Teaching and visiting fellows", [
        _who("STF-434", "visiting fellow", 0.2, (150, 50, 0, 0)),
        _who("STF-435", "teaching only", 1.0, (1000, 400, 0, 250)),
    ]),
    ("WLD-6005", "Geotechnics group", [
        _who("STF-437", "teaching and research", 1.0, (700, 250, 400, None)),
    ]),
]


def build_workload(today: date) -> dict:
    return {"tt_workload_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
            "tt_workload_allocations": {a: {"id": a, "school_id": "SCL-11", "team": team,
                                            "year": year_short(academic_year(today)),
                                            "status": "draft, not agreed", "staff": staff}
                                        for a, team, staff in ALLOCATIONS}}
