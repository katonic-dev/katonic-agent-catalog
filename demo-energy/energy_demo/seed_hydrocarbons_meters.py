"""The hydrocarbons system's fiscal meter verification records: for each meter on the day of the review, its provings with
the meter factor each gave and the calibrations of its secondary instruments; with the meter verification rules FMV-1 to
FMV-5.

Every date is built from the company date. The right answers in scenarios/hydrocarbons.*.md are written for 2026-11-30.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

PROVING_DAYS = 30
CALIBRATION_DAYS = 90
FACTOR_LOW, FACTOR_HIGH = "0.9950", "1.0050"
DRIFT_PERCENT = "0.25"
COVERED = "fiscal oil meter"

METER_RULES = [
    ("FMV-1", "Proving", "A fiscal oil meter is proved at least every 30 days. A meter whose latest proving is more than 30 "
                         "days before the review is out of date; exactly 30 days is in date."),
    ("FMV-2", "Meter factor", "The latest meter factor lies between 0.9950 and 1.0050."),
    ("FMV-3", "Drift", "The latest meter factor differs from the one before it by no more than 0.25%."),
    ("FMV-4", "Secondary instruments", "The meter's temperature and pressure transmitters are calibrated at least every 90 "
                                       "days."),
    ("FMV-5", "Meters covered", "These rules cover fiscal oil meters, and no other meter."),
]


def reviews(today: date) -> dict:
    def proving(pid, days_ago, factor):
        return {"proving": pid, "on": d_ago(today, days_ago), "meter_factor": factor}

    def cal(instrument, days_ago):
        return {"instrument": instrument, "calibrated_on": d_ago(today, days_ago)}

    def review(rid, meter, kind, provings, calibrations):
        return {"id": rid, "meter": meter, "meter_kind": kind, "reviewed_on": today.isoformat(), "provings": provings,
                "calibrations": calibrations}

    return {r["id"]: r for r in [
        review("FMR-2101", "FM-01 export oil meter", COVERED,
               [proving("MPV-2111", 60, "1.0008"), proving("MPV-2112", 30, "1.0012")],
               [cal("TT-101 temperature transmitter", 40), cal("PT-101 pressure transmitter", 40)]),
        review("FMR-2102", "FM-02 export oil meter, second run", COVERED,
               [proving("MPV-2121", 35, "1.0021"), proving("MPV-2122", 6, "1.0061")],
               [cal("TT-102 temperature transmitter", 20), cal("PT-102 pressure transmitter", 20)]),
        review("FMR-2103", "FM-03 export oil meter, third run", COVERED,
               [proving("MPV-2131", 70, "0.9991"), proving("MPV-2132", 41, "0.9988")],
               [cal("TT-103 temperature transmitter", 50), cal("PT-103 pressure transmitter", 120)]),
        review("FMR-2104", "FM-04 fuel gas meter", "gas meter",
               [proving("MPV-2141", 15, "1.0102")], [cal("TT-104 temperature transmitter", 30)]),
    ]}


def build(today: date) -> dict:
    return {
        "hc_meter_reviews": reviews(today),
        "hc_meter_rules": {r: {"id": r, "title": t, "text": x} for r, t, x in METER_RULES},
    }
