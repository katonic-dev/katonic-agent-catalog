"""Seed of the graduation part of the records system: the graduation requirements GRQ-1 to GRQ-4, each programme's
requirements (total credits, credits in the final year, required modules), and the graduation applications GRA-6301 to
GRA-6305 with the credits each student has passed, has in progress or holds as provisional, the required modules and
any hold on the record.

A graduation application holds what the record shows. The system works out every requirement; nothing here is a
finding written by hand.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

RULES = [
    ("GRQ-1", "Total credits", "The student has passed at least the programme's total credits. Credits still being "
     "studied are in progress. A mark not yet confirmed by an exam board is provisional: where the total turns on "
     "provisional credits, it cannot be told until the board confirms them."),
    ("GRQ-2", "Required modules", "The student has passed every module the programme requires. A required module the "
     "university no longer offers, with no substitute named, is not covered by the requirements: that case is for the "
     "awards officer."),
    ("GRQ-3", "Final-year credits", "The student has passed at least the programme's credits in the final year of "
     "study."),
    ("GRQ-4", "Holds", "The record carries no hold. A hold is listed with its id and the office that placed it; the "
     "awards officer decides what follows."),
]

# programme: total credits, final-year credits, final year, required modules (id, title, offered)
REQUIREMENTS = {
    "PRG-23": (360, 120, 3, [("MOD-304", "Principles of Marketing", True), ("MOD-305", "Financial Accounting", True),
                             ("MOD-312", "Organisational Behaviour", True)]),
    "PRG-25": (360, 120, 3, [("MOD-307", "Early Modern Europe", True), ("MOD-315", "Archival Methods", False)]),
    "PRG-27": (180, 180, 1, [("MOD-310", "Statistics for Data Analytics", True)]),
}


def _app(today, gid, student, programme, applied_days, credits, required, holds=()):
    """credits: (year, passed, in progress, provisional); required: module -> passed, failed, in progress or not taken."""
    return {"id": gid, "student_id": student, "programme_id": programme, "applied_on": d_ago(today, applied_days),
            "credits": [{"year": y, "passed": p, "in_progress": i, "provisional": v} for y, p, i, v in credits],
            "required_modules": dict(required),
            "holds": [{"id": h, "placed_by": o, "reason": r} for h, o, r in holds],
            "status": "received, awaiting the awards officer"}


def graduation_records(today: date) -> list[dict]:
    return [
        _app(today, "GRA-6301", "STU-24019", "PRG-23", 20, [(1, 120, 0, 0), (2, 120, 0, 0), (3, 120, 0, 0)],
             [("MOD-304", "passed"), ("MOD-305", "passed"), ("MOD-312", "passed")]),
        _app(today, "GRA-6302", "STU-24005", "PRG-23", 18, [(1, 120, 0, 0), (2, 100, 0, 0), (3, 120, 0, 0)],
             [("MOD-304", "passed"), ("MOD-305", "failed"), ("MOD-312", "passed")],
             holds=[("RHD-6321", "the library", "two items not returned")]),
        _app(today, "GRA-6303", "STU-24009", "PRG-27", 15, [(1, 120, 60, 0)], [("MOD-310", "passed")]),
        _app(today, "GRA-6304", "STU-24017", "PRG-27", 14, [(1, 160, 0, 20)], [("MOD-310", "passed")]),
        _app(today, "GRA-6305", "STU-24007", "PRG-25", 22, [(1, 120, 0, 0), (2, 120, 0, 0), (3, 120, 0, 0)],
             [("MOD-307", "passed"), ("MOD-315", "not taken")]),
    ]


def build_graduation(today: date) -> dict:
    return {"rc_graduation_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
            "rc_programme_requirements": {"requirements of " + p: {"programme_id": p, "total_credits": t, "final_year_credits": f,
                                              "final_year": y,
                                              "required_modules": [{"module_id": m, "title": n, "offered": o}
                                                                   for m, n, o in req]}
                                          for p, (t, f, y, req) in REQUIREMENTS.items()},
            "rc_graduation_applications": {g["id"]: g for g in graduation_records(today)}}
