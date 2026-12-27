"""Seed of the timetabling decision rules TDR-1 to TDR-7: who makes each change, on which draft, and what stops it.

A rule that names who decides holds the roles for each operation under roles. The words and the figures are
read from here by the operations, so that a rule and what the service does cannot differ.
"""

from __future__ import annotations

from datetime import date

from .seed_common import rule_rows

RULES = [
    ("TDR-1", "Who decides", "The timetabling officer moves an event and publishes a timetable, and the exams officer changes "
     "the booking of an exam.",
     {"roles": {"move_timetable_event": ["timetabling officer"], "publish_timetable": ["timetabling officer"],
                "change_exam_booking": ["exams officer"]}}),
    ("TDR-2", "Moving an event",
     "A moved event clashes with nothing in its new place, in its own timetable or in a published one of the same "
     "term, and its room holds its group."),
    ("TDR-3", "Publishing",
     "A timetable is published once, on a saved clash review named by its version whose marks agree with the "
     "records at that time, when no rule finds a clash and every event is complete. For an event of a kind the "
     "rules do not cover the timetabling officer gives a reason. A school has one published timetable for a term."),
    ("TDR-4", "Between timetables", "A published timetable shares no room, member of staff or student group with another "
     "published timetable at overlapping times."),
    ("TDR-5", "After publication", "A published timetable is not changed."),
    ("TDR-6", "Changing an exam",
     "A changed booking puts no two exams in one room in one session and no student group in two exams in one "
     "session or back to back, across all the exam timetables, and a new room holds every candidate. A fault the "
     "exam had before, and the change does not make, does not stop it."),
    ("TDR-7", "Exam adjustments", "The new room of an exam provides every approved adjustment, or the exams officer says how "
     "it is met another way."),
]


def build_timetabling_decisions(today: date) -> dict:
    return {"tt_decision_rules": rule_rows(RULES)}
