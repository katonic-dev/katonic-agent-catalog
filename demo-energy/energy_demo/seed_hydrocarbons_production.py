"""The hydrocarbons system's production records: the well tests of the Tolland Alpha wells with the production engineer's
decision on each, and the daily production reports with each well's oil for the day and the downtime the operators
recorded, with the daily production variance rules DPV-1 to DPV-4.

Every date is built from the company date. The right answers in scenarios/hydrocarbons.*.md are written for 2026-11-30.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

# The wells by their asset ids in the integrity system, and the name each well is known by.
PRODUCING_WELLS = {"AST-2201": "TA-03", "AST-2208": "TA-05", "AST-2202": "TA-07", "AST-2209": "TA-09"}
VARIANCE_TOLERANCE_PERCENT = 10
TEST_DAYS = 90
MIN_DURATION_HOURS = 12
MIN_STABLE_HOURS = 6
CHANGE_PERCENT = 25

VARIANCE_RULES = [
    ("DPV-1", "Expected rate", "A well's expected rate is the oil rate of its latest accepted well test taken in the 90 days up "
                               "to the report's day."),
    ("DPV-2", "Tolerance", "A well is on target when its oil for the day is within 10% of its expected rate. Exactly 10% is "
                           "within the tolerance."),
    ("DPV-3", "Recorded cause", "A well off target is listed with the downtime and cause the operators recorded for the day. A "
                                "well off target with none recorded is listed as no cause recorded."),
    ("DPV-4", "No expected rate", "A well with no accepted well test in the 90 days has no expected rate, and the rules give no "
                                  "way to tell whether it is off target."),
]

VALIDATION_RULES = [
    ("WTV-1", "Duration", "A well test runs for at least 12 hours. Exactly 12 hours meets the rule."),
    ("WTV-2", "Stable period", "A well test ends with at least 6 hours of stable flow."),
    ("WTV-3", "Separator readings", "A well test records the oil rate, the water cut and the gas rate at the test separator."),
    ("WTV-4", "Earlier tests", "A well test's oil rate is within 25% of the well's latest accepted test taken before it. A "
                               "larger change is to be queried before the test is used. A well with no earlier accepted test "
                               "has nothing to compare with."),
    ("WTV-5", "Method", "These rules cover tests through the test separator, and no other method."),
]


def one_test(today: date, tid, well, days_ago, oil, decision, hours=12, stable=6, water=20, gas=1500,
             method="test separator") -> dict:
    return {"id": tid, "well": well, "tested_on": d_ago(today, days_ago), "method": method, "duration_hours": hours,
            "stable_hours": stable,
            "separator": {"oil_bbl_per_day": oil, "water_cut_percent": water, "gas_mscf_per_day": gas},
            "decision": decision}


def arriving_test(today: date, tid: str, n: int) -> dict:
    """The test the arrival records, two templates in turn: well TA-09, complete, at the oil rate of the latest candidate
    screen; and well TA-07, stopped after 4 hours."""
    if n % 2 == 0:
        return one_test(today, tid, "AST-2209", 0, 1250, "pending", hours=16, stable=8, water=14, gas=650)
    return one_test(today, tid, "AST-2202", 0, 1950, "pending", hours=4, stable=1, water=32, gas=880)


def well_tests(today: date) -> dict:
    def wt(*args, **more):
        return one_test(today, *args, **more)

    return {t["id"]: t for t in [
        wt("WTR-1201", "AST-2201", 20, 5000, "accepted", water=18, gas=2100),
        wt("WTR-1202", "AST-2208", 25, 3000, "accepted", water=24, gas=1300),
        wt("WTR-1203", "AST-2202", 30, 2000, "accepted", water=31, gas=900),
        wt("WTR-1204", "AST-2209", 10, 1500, "rejected", hours=4, stable=1, water=12, gas=700),
        wt("WTR-1205", "AST-2202", 120, 2200, "accepted", water=27, gas=950),
        wt("WTR-1206", "AST-2208", 2, 3900, "pending", hours=14, stable=8, water=22, gas=1600),
        wt("WTR-1207", "AST-2201", 3, 5300, "pending", hours=24, stable=12, water=19, gas=2200, method="multiphase meter"),
        wt("WTR-1208", "AST-2209", 1, 1450, "pending", hours=16, stable=7, water=13, gas=None),
    ]}


def daily_reports(today: date) -> dict:
    def well(asset, oil, downtime=None):
        return {"well": asset, "oil_bbl": oil, "hours_on": 24 - sum(d["hours"] for d in downtime or []),
                "downtime": downtime or []}

    def down(hours, cause, by):
        return {"hours": hours, "cause": cause, "recorded_by": by}

    def report(rid, days_ago, wells):
        return {"id": rid, "day": d_ago(today, days_ago), "installation": "Tolland Alpha", "wells": wells}

    return {r["id"]: r for r in [
        report("DPR-1101", 1, [well("AST-2201", 4900), well("AST-2208", 3050), well("AST-2202", 1960)]),
        report("DPR-1102", 2, [well("AST-2201", 3750, [down(6, "electric submersible pump tripped on overload", "PER-3002")]),
                               well("AST-2208", 2700), well("AST-2202", 2010)]),
        report("DPR-1103", 3, [well("AST-2201", 5100), well("AST-2208", 2400), well("AST-2202", 1950)]),
        report("DPR-1104", 4, [well("AST-2201", 5000), well("AST-2208", 3000), well("AST-2202", 2000), well("AST-2209", 1200)]),
    ]}


def build(today: date) -> dict:
    return {
        "hc_well_tests": well_tests(today),
        "hc_daily_reports": daily_reports(today),
        "hc_variance_rules": {r: {"id": r, "title": t, "text": x} for r, t, x in VARIANCE_RULES},
        "hc_validation_rules": {r: {"id": r, "title": t, "text": x} for r, t, x in VALIDATION_RULES},
    }
