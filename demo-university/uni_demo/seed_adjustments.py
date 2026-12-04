"""Seed of the exam adjustments part of the timetabling system: the exam adjustment rules EAR-1 to EAR-4, what each exam
room provides, the adjustments recorded for students (EAJ-7311 to EAJ-7351) and the adjustment lists EAD-7301 to
EAD-7305, each one draft exam timetable with the students who have an adjustment and the exam each sits.

An adjustment holds what the disability adviser recorded. The system measures whether the room booked provides each
arrangement; nothing here is a finding written by hand.
"""

from __future__ import annotations

from datetime import date

SMALL_ROOM_MOST = 30
# what each arrangement asks of the room booked; None is an arrangement that asks nothing of the room
NEEDS = {"step-free access": "step-free access", "a computer": "computers", "rest breaks": "rest area",
         "a small room": None, "25% extra time": None}

RULES = [
    ("EAR-1", "Due at every exam", "An approved adjustment is due at every exam the student sits."),
    ("EAR-2", "The room provides it", "The room booked provides each arrangement: step-free access, computers for a "
     "computer, a rest area for rest breaks, and a capacity of 30 or fewer for a small room. A room of exactly 30 is a "
     "small room. Extra time asks nothing of the room: the invigilator times it."),
    ("EAR-3", "Approved only", "An adjustment awaiting approval is not yet due; it is listed for the disability adviser."),
    ("EAR-4", "A room booked", "An exam without a room booked cannot be checked."),
]

FACILITIES = {"RM-101": ["step-free access"], "RM-102": ["step-free access"],
              "RM-103": ["computers", "step-free access"], "RM-104": ["rest area"],
              "RM-105": ["step-free access", "rest area"]}

# id, student, arrangements, status
ADJUSTMENTS = [
    ("EAJ-7311", "STU-24001", ["step-free access", "25% extra time"], "approved"),
    ("EAJ-7312", "STU-24002", ["a small room"], "approved"),
    ("EAJ-7321", "STU-24010", ["a computer", "rest breaks"], "approved"),
    ("EAJ-7322", "STU-24013", ["a small room", "25% extra time"], "approved"),
    ("EAJ-7331", "STU-24006", ["rest breaks"], "approved"),
    ("EAJ-7332", "STU-24016", ["step-free access"], "approved"),
    ("EAJ-7341", "STU-24007", ["a small room"], "awaiting approval"),
    ("EAJ-7342", "STU-24008", ["a computer"], "approved"),
    ("EAJ-7351", "STU-24004", ["25% extra time"], "approved"),
]

# id, exam timetable, (adjustment, exam) for each student with an adjustment
LISTS = [
    ("EAD-7301", "EXS-7201", [("EAJ-7311", "EXM-72012"), ("EAJ-7312", "EXM-72011")]),
    ("EAD-7302", "EXS-7203", [("EAJ-7321", "EXM-72033"), ("EAJ-7322", "EXM-72032")]),
    ("EAD-7303", "EXS-7204", [("EAJ-7331", "EXM-72042"), ("EAJ-7332", "EXM-72041")]),
    ("EAD-7304", "EXS-7205", [("EAJ-7341", "EXM-72051"), ("EAJ-7342", "EXM-72052")]),
    ("EAD-7305", "EXS-7202", [("EAJ-7351", "EXM-72021")]),
]


def build_adjustments(today: date) -> dict:
    return {"tt_adjustment_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
            "tt_room_facilities": {f"facilities of {r}": {"room_id": r, "provides": f} for r, f in FACILITIES.items()},
            "tt_exam_adjustments": {i: {"id": i, "student_id": s, "arrangements": a, "status": st,
                                        "recorded_by": "the disability adviser"} for i, s, a, st in ADJUSTMENTS},
            "tt_adjustment_lists": {i: {"id": i, "exam_timetable_id": t, "status": "to prepare for the exams office",
                                        "entries": [{"adjustment_id": a, "exam_id": x} for a, x in e]}
                                    for i, t, e in LISTS}}
