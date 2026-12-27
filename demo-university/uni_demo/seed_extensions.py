"""Seed of the extensions part of the records system: the extension rules EX-1 to EX-6, the assessments ASM-71 to
ASM-75 with their deadlines, and the extension requests EXR-5401 to EXR-5405.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at, d_ago

RULES = [
    ("EX-1", "Made in time", "The request is made on or before the assessment's deadline. A request made on the deadline "
     "day is in time."),
    ("EX-2", "Kind of assessment", "Coursework may be extended. An examination is not extended under these rules."),
    ("EX-3", "Length", "An extension is at most 7 calendar days after the deadline. A request for exactly 7 days keeps to "
     "it."),
    ("EX-4", "Grounds", "The grounds are one of: illness, bereavement, a disability adjustment, jury service. The rules say "
     "nothing of other grounds: those cases are for the extensions officer."),
    ("EX-5", "Evidence", "Illness needs a medical note; bereavement a notice of the death; a disability adjustment the "
     "student's support plan; jury service the summons. Grounds the rules do not list name no evidence."),
    ("EX-6", "Earlier extensions", "A student holds at most one extension on the same assessment."),
]

EVIDENCE = {"illness": "a medical note", "bereavement": "a notice of the death",
            "a disability adjustment": "the student's support plan", "jury service": "the summons"}

MOST_DAYS = 7  # the most days of EX-3
# The status of a request as made, and while the evidence asked for has not come.
RECEIVED, WAITING = "received, awaiting a decision", "waiting for evidence"

# id, course, title, kind, deadline in days from the university date (negative: past)
ASSESSMENTS = [
    ("ASM-71", "MOD-304", "Marketing plan report", "coursework", 0),
    ("ASM-72", "MOD-302", "Programming project 2", "coursework", 5),
    ("ASM-73", "MOD-306", "Reflective practice essay", "coursework", 4),
    ("ASM-74", "MOD-305", "Financial Accounting examination", "examination", 9),
    ("ASM-75", "MOD-307", "Source analysis essay", "coursework", 6),
]


def _exr(today, eid, student, assessment, days_asked, grounds, evidence, made_days_ago, status=RECEIVED):
    return {"id": eid, "student_id": student, "assessment_id": assessment, "days_asked": days_asked, "grounds": grounds,
            "evidence_attached": list(evidence), "made_at": at(today, made_days_ago, "09:40"), "status": status}


def extension_records(today: date) -> list[dict]:
    return [
        _exr(today, "EXR-5401", "STU-24004", "ASM-71", 7, "illness", ["a medical note"], 0),
        _exr(today, "EXR-5402", "STU-24002", "ASM-72", 10, "bereavement", ["a notice of the death"], 1),
        _exr(today, "EXR-5403", "STU-24016", "ASM-73", 5, "illness", [], 2),
        _exr(today, "EXR-5404", "STU-24019", "ASM-74", 5, "illness", ["a medical note"], 3),
        _exr(today, "EXR-5405", "STU-24018", "ASM-75", 6, "caring responsibilities", ["a letter from the student"], 1),
    ]


def build_extensions(today: date) -> dict:
    asm = {a: {"id": a, "course_id": c, "title": t, "kind": k, "deadline": d_ago(today, -days)}
           for a, c, t, k, days in ASSESSMENTS}
    return {"rc_extension_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
            "rc_assessments": asm,
            "rc_extension_requests": {r["id"]: r for r in extension_records(today)}}
