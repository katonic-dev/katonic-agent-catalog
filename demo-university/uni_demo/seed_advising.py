"""Seed of the advising part of the records system: the brief rules ADB-1 to ADB-4, each student's advising record
(credits earned and expected, assessment deadlines and holds) and the advising appointments ADA-7901 to ADA-7905.

An advising record holds facts only. The system reads them with the student's open requests, held elsewhere in the
records system, and sets out each section of the brief; nothing here is a finding written by hand, and nothing here
rates a student.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

DEADLINE_DAYS = 14  # deadlines within this many days of the appointment, the 14th day included

RULES = [
    ("ADB-1", "Progress", "The credits earned against the credits expected by this point of the programme. Exactly the "
     "credits expected is on track. Without the credits earned, progress cannot be told."),
    ("ADB-2", "Deadlines", "The assessment deadlines within 14 days of the appointment, the 14th day included."),
    ("ADB-3", "Holds", "Any hold on the student's record, with who placed it and why."),
    ("ADB-4", "Open requests", "Any extension or interruption request the records system holds for the student that "
     "awaits a decision."),
    ("ADB-5", "Facts only", "The brief gives facts only. It gives no risk rating and no view of the student, and it "
     "contacts no one."),
]

# student, credits earned (None is not recorded), credits expected, deadlines (module, assessment, days after the
# appointment), holds (placed by, reason)
RECORDS = [
    ("STU-24012", 60, 60, [("MOD-305", "Financial Accounting coursework", 6)], []),
    ("STU-24003", 100, 120, [("MOD-309", "Databases project", 3), ("MOD-303", "Discrete Mathematics test", 11)],
     [("the student finance office", "a tuition payment overdue")]),
    ("STU-24010", 120, 120, [("MOD-302", "Programming portfolio", 20)], []),
    ("STU-24018", None, 120, [("MOD-307", "Source analysis essay", 9)],
     [("the registry", "credits from a previous institution awaiting confirmation")]),
    ("STU-24014", 0, 0, [("MOD-301", "Structural Analysis 1 test", 14)], []),
]

# id, student, advisor, days until the appointment
APPOINTMENTS = [
    ("ADA-7901", "STU-24012", "STF-425", 2),
    ("ADA-7902", "STU-24003", "STF-422", 1),
    ("ADA-7903", "STU-24010", "STF-422", 3),
    ("ADA-7904", "STU-24018", "STF-427", 2),
    ("ADA-7905", "STU-24014", "STF-429", 0),
]


def build_advising(today: date) -> dict:
    appt_day = {s: n for _, s, _, n in APPOINTMENTS}
    return {"rc_advising_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
            "rc_advising_records": {f"advising record of {s}": {
                "student_id": s, "credits_earned": e, "credits_expected": x,
                "deadlines": [{"module_id": mo, "assessment": a, "due_on": d_ago(today, -(appt_day[s] + n))}
                              for mo, a, n in dl],
                "holds": [{"placed_by": p, "reason": r} for p, r in holds]}
                for s, e, x, dl, holds in RECORDS},
            "rc_advising_appointments": {i: {"id": i, "student_id": s, "advisor_id": a, "on": d_ago(today, -n),
                                             "status": "booked"} for i, s, a, n in APPOINTMENTS}}
