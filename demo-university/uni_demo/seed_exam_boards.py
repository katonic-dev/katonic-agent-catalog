"""Seed of the exam boards part of the records system: the readiness rules EBR-1 to EBR-4 and the exam boards EXB-6701 to
EXB-6705, each with the modules it considers, the students enrolled on each, the marks entered, the moderation record
and the log of mark changes.

A board holds what the records hold. The system measures each module; nothing here is a finding written by hand.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

RULES = [
    ("EBR-1", "Marks entered", "Every student enrolled on the module has a mark entered. A student without a mark is "
     "named."),
    ("EBR-2", "Moderation", "The module's marks are moderated, with the day and the moderator recorded."),
    ("EBR-3", "Changes after moderation", "No mark is changed on a later day than the moderation. A change made before "
     "the moderation is part of what was moderated."),
    ("EBR-4", "Records to confirm", "A moderation still in progress, or a mark change on the day of the moderation, which "
     "the log gives no time for, cannot be told from the records."),
]


def _m(module, enrolled, missing, moderation, changes=()):
    return {"module_id": module, "enrolled": enrolled, "missing_marks": list(missing), "moderation": moderation,
            "changes": list(changes)}


def _mod(today, status, days=None, by=None):
    return {"status": status, "on": None if days is None else d_ago(today, days), "by": by}


def _chg(today, student, old, new, days, by, reason):
    return {"student_id": student, "from": old, "to": new, "on": d_ago(today, days), "by": by, "reason": reason}


def board_records(today: date) -> list[dict]:
    def b(bid, programme, year, ahead, modules):
        return {"id": bid, "programme_id": programme, "year_of_study": year, "meets_on": d_ago(today, -ahead),
                "modules": modules, "status": "scheduled, papers in preparation"}

    return [
        b("EXB-6701", "PRG-22", 1, 12, [
            _m("MOD-302", 40, [], _mod(today, "moderated", 9, "STF-423"),
               [_chg(today, "STU-24010", 55, 58, 14, "STF-422", "a marking error in question 3 corrected")]),
            _m("MOD-303", 40, [], _mod(today, "moderated", 8, "STF-422")),
            _m("MOD-309", 40, [], _mod(today, "moderated", 8, "STF-423"))]),
        b("EXB-6702", "PRG-23", 2, 10, [
            _m("MOD-304", 26, ["STU-24012", "STU-24004"], _mod(today, "moderated", 6, "STF-425")),
            _m("MOD-305", 26, [], _mod(today, "moderated", 6, "STF-424")),
            _m("MOD-312", 26, [], _mod(today, "not moderated"))]),
        b("EXB-6703", "PRG-21", 2, 9, [
            _m("MOD-301", 28, [], _mod(today, "moderated", 11, "STF-429"),
               [_chg(today, "STU-24011", 52, 58, 4, "STF-421", "a late submission accepted")]),
            _m("MOD-311", 28, [], _mod(today, "moderated", 10, "STF-421"))]),
        b("EXB-6704", "PRG-24", 1, 14, [
            _m("MOD-306", 60, [], _mod(today, "in progress, no outcome recorded", None, "STF-426"))]),
        b("EXB-6705", "PRG-25", 2, 11, [
            _m("MOD-307", 22, [], _mod(today, "moderated", 7, "STF-428"),
               [_chg(today, "STU-24018", 61, 64, 7, "STF-427", "a page of the script found unmarked")]),
            _m("MOD-308", 22, [], _mod(today, "moderated", 7, "STF-427"))]),
    ]


def build_exam_boards(today: date) -> dict:
    return {"rc_board_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
            "rc_exam_boards": {b["id"]: b for b in board_records(today)}}
