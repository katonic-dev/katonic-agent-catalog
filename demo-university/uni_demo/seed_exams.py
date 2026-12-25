"""Seed of the exams part of the timetabling system: the exam timetabling rules ECR-1 to ECR-4 and the draft exam
timetables EXS-7201 to EXS-7205, each one school's exams for the exam period of the month the spring term starts in.

An exam names a module, the student groups registered on it, a room, an exam day and a session. The candidates are the
students of those groups. The system finds the clashes, the exams back to back and the rooms too small; nothing here is
a finding written by hand.
"""

from __future__ import annotations

from datetime import date

from .seed_common import SPRING_STARTS, d_ago, month_name

SESSIONS = ("morning", "afternoon")

RULES = [
    ("ECR-1", "Clashes", "No student group sits two exams in the same session of the same exam day."),
    ("ECR-2", "Back to back", "No student group sits an exam in the morning and another in the afternoon of the same exam "
     "day. An exam in the afternoon and another the next morning are not back to back."),
    ("ECR-3", "Room capacity", "The room holds every candidate: its capacity is at or above the number of students "
     "registered on the module. A number exactly the room's capacity fits."),
    ("ECR-4", "Complete exams", "Every exam has a room, an exam day and a session. An exam without them cannot be "
     "checked."),
]


def _x(eid, module, groups, room, day, session):
    return {"id": eid, "module_id": module, "group_ids": list(groups), "room_id": room, "day": day, "session": session}


EXAM_TIMETABLES = [
    ("EXS-7201", "SCL-11", [
        _x("EXM-72011", "MOD-301", ["GRP-13"], "RM-102", "exam day 1", "morning"),
        _x("EXM-72012", "MOD-302", ["GRP-11"], "RM-101", "exam day 2", "afternoon"),
        _x("EXM-72013", "MOD-309", ["GRP-11"], "RM-103", "exam day 3", "morning"),
        _x("EXM-72014", "MOD-311", ["GRP-14"], "RM-104", "exam day 3", "afternoon"),
    ]),
    ("EXS-7202", "SCL-12", [
        _x("EXM-72021", "MOD-304", ["GRP-21"], "RM-101", "exam day 1", "morning"),
        _x("EXM-72022", "MOD-305", ["GRP-22"], "RM-102", "exam day 2", "morning"),
        _x("EXM-72023", "MOD-312", ["GRP-22", "GRP-23"], "RM-105", "exam day 2", "morning"),
    ]),
    ("EXS-7203", "SCL-11", [
        _x("EXM-72031", "MOD-309", ["GRP-12"], "RM-103", "exam day 1", "morning"),
        _x("EXM-72032", "MOD-303", ["GRP-12"], "RM-101", "exam day 1", "afternoon"),
        _x("EXM-72033", "MOD-302", ["GRP-11", "GRP-12"], "RM-103", "exam day 4", "morning"),
    ]),
    ("EXS-7204", "SCL-13", [
        _x("EXM-72041", "MOD-306", ["GRP-31"], "RM-101", "exam day 2", "morning"),
        _x("EXM-72042", "MOD-310", ["GRP-31"], None, "exam day 5", "afternoon"),
    ]),
    ("EXS-7205", "SCL-14", [
        _x("EXM-72051", "MOD-307", ["GRP-41", "GRP-23"], "RM-104", "exam day 1", "afternoon"),
        _x("EXM-72052", "MOD-308", ["GRP-42"], "RM-102", "exam day 3", "morning"),
    ]),
]


def build_exams(today: date) -> dict:
    month, year = month_name(d_ago(today, -SPRING_STARTS)[:7]).split()
    return {"tt_exam_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
            "tt_exam_timetables": {t: {"id": t, "school_id": s, "period": f"{month} exam period {year}",
                                       "status": "draft, not published", "exams": exams}
                                   for t, s, exams in EXAM_TIMETABLES}}
