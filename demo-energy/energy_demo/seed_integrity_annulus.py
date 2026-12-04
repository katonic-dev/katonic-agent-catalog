"""The integrity system's annulus pressure surveys: for a well on the day of the survey, each annulus with its maximum
allowable pressure, a reading for each of the last seven days and the bleed-downs done in them; with the annulus
pressure rules ANP-1 to ANP-4.

Every date is built from the company date. The right answers in scenarios/integrity.*.md are written for 2026-11-30.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

DAYS = 7
REBUILD_PERCENT = 80

ANNULUS_RULES = [
    ("ANP-1", "Allowable pressure", "An annulus whose latest reading is over its maximum allowable pressure is over the limit. "
                                    "Exactly the allowable pressure is within it."),
    ("ANP-2", "Build-up", "An annulus bled down in the last 7 days whose latest reading is back to 80% or more of the pressure "
                          "before the bleed is building up again."),
    ("ANP-3", "Readings", "Every annulus is read once a day. A day of the last 7 with no reading is a missing reading."),
    ("ANP-4", "Allowable pressure recorded", "An annulus with no maximum allowable pressure recorded has no limit, and the "
                                             "rules give no way to judge it."),
]


def surveys(today: date) -> dict:
    def ann(name, maasp, readings, bleeds=()):
        return {"annulus": name, "maasp_bar": maasp,
                "readings": [{"on": d_ago(today, DAYS - 1 - i), "bar": b} for i, b in enumerate(readings)],
                "bleeds": [{"on": d_ago(today, k), "from_bar": f, "to_bar": t} for k, f, t in bleeds]}

    def survey(sid, well, annuli):
        return {"id": sid, "well": well, "surveyed_on": today.isoformat(), "annuli": annuli}

    return {s["id"]: s for s in [
        survey("APS-1901", "AST-2201", [ann("A", 60, [38, 39, 39, 40, 40, 40, 40]),
                                        ann("B", 35, [33, 33, 34, 34, 34, 35, 35])]),
        survey("APS-1902", "AST-2202", [ann("A", 60, [58, 61, 64, 66, 68, 70, 72]),
                                        ann("B", 40, [29, 30, 5, 12, 18, 23, 27], [(4, 30, 5)])]),
        survey("APS-1903", "AST-2208", [ann("A", 55, [30, 31, None, 31, None, 32, 32]),
                                        ann("B", 40, [12, 12, 12, 13, 13, 13, 13])]),
        survey("APS-1904", "AST-2209", [ann("A", 50, [20, 20, 21, 21, 21, 21, 22]),
                                        ann("C", None, [8, 8, 9, 9, 9, 9, 9])]),
    ]}


def build(today: date) -> dict:
    return {
        "in_annulus_surveys": surveys(today),
        "in_annulus_rules": {rid: {"id": rid, "title": t, "text": x} for rid, t, x in ANNULUS_RULES},
    }
