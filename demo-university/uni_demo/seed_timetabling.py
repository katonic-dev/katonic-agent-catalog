"""Seed of the timetabling system: the rooms, the student groups, the timetabling rules TT-1 to TT-6 and the draft
timetables TTB-5601 to TTB-5605, each one school's teaching week for the spring term, with its events.

An event names a course, its kind, a room, a member of staff, a student group, a day and a start and end time. The
system finds the clashes; nothing here is a clash written by hand.
"""

from __future__ import annotations

from datetime import date

from .seed_common import spring_term

RULES = [
    ("TT-1", "Rooms", "No room holds two events at times that overlap on the same day of the teaching week, day 1 to day 5. An event that starts when another ends does not "
     "overlap it."),
    ("TT-2", "Staff", "No member of staff teaches two events at times that overlap on the same day of the teaching week, day 1 to day 5."),
    ("TT-3", "Student groups", "No student group is in two events at times that overlap on the same day of the teaching week, day 1 to day 5."),
    ("TT-4", "Room size", "The room holds the group: its capacity is at or above the group's size. A group exactly the "
     "room's capacity fits."),
    ("TT-5", "Complete events", "Every event has a room, a member of staff, a day and a time. An event without them cannot "
     "be checked."),
    ("TT-6", "Kind of event", "The rules are written for lectures, seminars and laboratory classes. They say nothing of "
     "other kinds of event: those are for the timetabling officer."),
]

ROOMS = {"RM-101": ("Hartwell Lecture Theatre", 120), "RM-102": ("Seminar Room 2.04", 30),
         "RM-103": ("Computing Lab 1", 40), "RM-104": ("Seminar Room 3.11", 30), "RM-105": ("Fernley Hall", 200)}

GROUPS = {"GRP-11": ("BSc Computer Science year 1", 40), "GRP-12": ("BSc Computer Science year 2", 36),
          "GRP-13": ("BEng Civil Engineering year 1", 30), "GRP-14": ("BEng Civil Engineering year 2", 28),
          "GRP-21": ("BA Business Management year 1", 110), "GRP-22": ("BA Business Management year 2", 26),
          "GRP-23": ("BA Business Management year 3", 20),
          "GRP-31": ("BSc Nursing year 1", 60), "GRP-41": ("BA History year 2", 22), "GRP-42": ("BA Fine Art year 1", 18)}


def _e(eid, course, kind, room, staff, group, day, start, end):
    return {"id": eid, "course_id": course, "kind": kind, "room_id": room, "staff_id": staff, "group_id": group,
            "day": day, "start": start, "end": end}


TIMETABLES = [
    ("TTB-5601", "SCL-11", [
        _e("EVT-60101", "MOD-302", "lecture", "RM-101", "STF-422", "GRP-11", "day 1", "09:00", "11:00"),
        _e("EVT-60102", "MOD-303", "lecture", "RM-101", "STF-423", "GRP-11", "day 1", "11:00", "12:00"),
        _e("EVT-60103", "MOD-309", "laboratory class", "RM-103", "STF-422", "GRP-11", "day 2", "10:00", "12:00"),
        _e("EVT-60104", "MOD-301", "seminar", "RM-102", "STF-421", "GRP-13", "day 2", "14:00", "15:00"),
        _e("EVT-60105", "MOD-311", "lecture", "RM-101", "STF-429", "GRP-14", "day 3", "09:00", "10:00"),
    ]),
    ("TTB-5602", "SCL-12", [
        _e("EVT-60201", "MOD-304", "lecture", "RM-105", "STF-424", "GRP-21", "day 1", "10:00", "12:00"),
        _e("EVT-60202", "MOD-305", "seminar", "RM-104", "STF-425", "GRP-22", "day 2", "09:00", "11:00"),
        _e("EVT-60203", "MOD-312", "seminar", "RM-104", "STF-430", "GRP-23", "day 2", "10:00", "11:00"),
        _e("EVT-60204", "MOD-312", "lecture", "RM-105", "STF-430", "GRP-21", "day 4", "13:00", "14:00"),
    ]),
    ("TTB-5603", "SCL-11", [
        _e("EVT-60301", "MOD-302", "lecture", "RM-101", "STF-422", "GRP-11", "day 1", "09:00", "11:00"),
        _e("EVT-60302", "MOD-309", "laboratory class", "RM-103", "STF-422", "GRP-12", "day 1", "10:00", "12:00"),
        _e("EVT-60303", "MOD-303", "seminar", "RM-101", "STF-423", "GRP-12", "day 1", "11:00", "12:00"),
        _e("EVT-60304", "MOD-301", "seminar", "RM-104", "STF-421", "GRP-13", "day 3", "14:00", "15:00"),
    ]),
    ("TTB-5604", "SCL-13", [
        _e("EVT-60401", "MOD-306", "lecture", "RM-101", "STF-426", "GRP-31", "day 1", "09:00", "11:00"),
        _e("EVT-60402", "MOD-306", "seminar", None, "STF-426", "GRP-31", "day 3", "10:00", "12:00"),
        _e("EVT-60403", "MOD-306", "laboratory class", "RM-105", "STF-426", "GRP-31", "day 4", "14:00", "16:00"),
    ]),
    ("TTB-5605", "SCL-14", [
        _e("EVT-60501", "MOD-307", "lecture", "RM-102", "STF-427", "GRP-41", "day 2", "09:00", "10:00"),
        _e("EVT-60502", "MOD-308", "studio session", "RM-104", "STF-428", "GRP-42", "day 2", "13:00", "17:00"),
        _e("EVT-60503", "MOD-307", "seminar", "RM-104", "STF-427", "GRP-41", "day 4", "10:00", "11:00"),
    ]),
]


def build_timetabling(today: date) -> dict:
    from .seed_adjustments import build_adjustments
    from .seed_exams import build_exams
    from .seed_timetabling_decisions import build_timetabling_decisions
    from .seed_workload import build_workload
    return {
        "tt_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "tt_rooms": {r: {"id": r, "name": n, "capacity": c} for r, (n, c) in ROOMS.items()},
        "tt_groups": {g: {"id": g, "name": n, "size": s} for g, (n, s) in GROUPS.items()},
        "tt_timetables": {t: {"id": t, "school_id": s, "term": spring_term(today), "status": "draft, not published",
                              "events": events} for t, s, events in TIMETABLES},
        **build_workload(today),
        **build_exams(today),
        **build_adjustments(today),
        **build_timetabling_decisions(today),
    }


def counts(d: dict) -> dict:
    return {"draft timetables": sum(1 for t in d.get("tt_timetables", {}).values() if not t.get("publication")),
            "draft workload allocations": len(d.get("tt_workload_allocations", {}))}
