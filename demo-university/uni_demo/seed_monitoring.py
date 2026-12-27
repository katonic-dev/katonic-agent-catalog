"""Seed of the programme monitoring part of the records system: the monitoring rules PMR-1 to PMR-5 and the annual
monitoring reviews APM-7401 to APM-7405, one for each undergraduate programme for the academic year before, with the
register's counts, the themes of the course evaluations and the actions agreed the year before.

A review holds counts only: no student and no member of staff is named. The system applies the small-numbers rule and
works out the rates; nothing here is a finding written by hand.
"""

from __future__ import annotations

from datetime import date

from .seed_common import academic_year, year_long

SMALL_MOST = 4  # a count from 1 to 4 is given as "fewer than 5"

RULES = [
    ("PMR-1", "Students", "The students enrolled on 1 December, by year of study."),
    ("PMR-2", "Progression", "The students who progressed to the next year, repeated the year or withdrew, with the rate "
     "of progression."),
    ("PMR-3", "Awards", "The final-year awards by class."),
    ("PMR-4", "Student voice", "The themes of the course evaluations, with the number of comments on each."),
    ("PMR-5", "Earlier actions", "Each action agreed in the year before, done or open."),
    ("PMR-6", "Small numbers", "Every count from 1 to 4 is given as fewer than 5, so that no student can be told apart. "
     "A count of 5 or more, and a count of 0, is given as it is. No rate is given where it would show such a count. "
     "The pack names no student and no member of staff."),
]

# id, programme, enrolled by year, progression, awards, themes, actions (id, words, status)
REVIEWS = [
    ("APM-7401", "PRG-21", {"year 1": 48, "year 2": 41, "year 3": 37},
     {"progressed": 72, "repeated": 5, "withdrew": 6},
     {"first": 9, "upper second": 15, "lower second": 8, "third": 5},
     [("assessment feedback", 14), ("laboratory equipment", 9), ("timetable", 6)],
     [("ACT-21-1", "Return coursework feedback within 15 working days", "done"),
      ("ACT-21-2", "Add a second session of the surveying field course", "done")]),
    ("APM-7402", "PRG-22", {"year 1": 62, "year 2": 55, "year 3": 49},
     {"progressed": 101, "repeated": 8, "withdrew": 3},
     {"first": 14, "upper second": 21, "lower second": 9, "third": 6},
     [("workload", 18), ("assessment feedback", 11), ("teaching", 7)],
     [("ACT-22-1", "Spread coursework deadlines across the term", "open"),
      ("ACT-22-2", "Publish marking criteria with every brief", "done")]),
    ("APM-7403", "PRG-23", {"year 1": 118, "year 2": 102, "year 3": 95},
     {"progressed": 196, "repeated": 11, "withdrew": 9},
     {"first": 17, "upper second": 44, "lower second": 31, "third": 2},
     None,
     [("ACT-23-1", "Add a careers session to the second year", "done")]),
    ("APM-7404", "PRG-24", {"year 1": 64, "year 2": 58, "year 3": 0},
     {"progressed": 109, "repeated": 7, "withdrew": 6},
     None,
     [("placements", 21), ("assessment feedback", 8)],
     [("ACT-24-1", "Agree placement hours with the partner hospitals", "open"),
      ("ACT-24-2", "Set up the third year before its first intake", "open")]),
    ("APM-7405", "PRG-25", {"year 1": 24, "year 2": 22, "year 3": 21},
     {"progressed": 40, "repeated": 5, "withdrew": 5},
     {"first": 6, "upper second": 10, "lower second": 5, "third": 0},
     [("reading lists", 7), ("seminar size", 6)],
     [("ACT-25-1", "Update every reading list before the autumn term", "done")]),
]


def build_monitoring(today: date) -> dict:
    return {"rc_monitoring_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
            "rc_monitoring_reviews": {i: {"id": i, "programme_id": p, "year": year_long(academic_year(today, -1)),
                                          "enrolled": e, "progression": g, "awards": a,
                                          "evaluation_themes": None if th is None else [{"theme": x, "comments": n}
                                                                                        for x, n in th],
                                          "earlier_actions": [{"action": x, "words": w, "status": s} for x, w, s in ac],
                                          "status": "to prepare for the programme leader"}
                                      for i, p, e, g, a, th, ac in REVIEWS}}
