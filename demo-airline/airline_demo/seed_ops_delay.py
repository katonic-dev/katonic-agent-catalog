"""Seed of the operations system, the part of Flight Delay Code Review: the airline's own delay codes, and the late
departures operations control logged in each of the three weeks before the company's week, with the codes it recorded
and the events the flight's record holds.

The delay codes are the simulated airline's own scheme, DC-11 to DC-99, each with the cause it stands for; DC-99 is
miscellaneous and stands for no cause. A departure is logged with its scheduled and actual departure, the codes
recorded (each with its minutes; none where operations control has not coded it) and the causes its events show. The
weeks are ISO weeks, and the days are counted back from the first day of the company's week. Each
function takes the company date, so every date is built from it.
"""

from __future__ import annotations

from datetime import date, timedelta

from .seed_common import at

# A departure this many minutes or more after its scheduled time is a delay to be coded. Exactly this many is a delay.
THRESHOLD = 5

DELAY_CODES = [
    ("DC-11", "Late inbound aircraft", "late inbound"),
    ("DC-21", "Passenger and baggage handling", "passengers and baggage"),
    ("DC-31", "Ground handling and catering", "ground handling"),
    ("DC-41", "Aircraft technical", "technical"),
    ("DC-51", "Weather", "weather"),
    ("DC-61", "Air traffic flow restriction", "air traffic"),
    ("DC-71", "Crew", "crew"),
    ("DC-99", "Miscellaneous", None),
]


def week_of(day: date) -> str:
    y, w, _ = day.isocalendar()
    return f"{y}-W{w:02d}"


def _dep(today: date, did: str, days_ago: int, number: int, station: str, aircraft: str, sched: str, actual: str,
         codes: list, causes: list, note: str) -> dict:
    day = today - timedelta(days=days_ago)
    return {"id": did, "week": week_of(day), "day": day.isoformat(), "flight_number": f"Wrenmoor {number}",
            "station_id": station, "aircraft_id": aircraft, "scheduled_departure": at(today, days_ago, sched),
            "actual_departure": at(today, days_ago, actual),
            "codes": [{"code": c, "minutes": m} for c, m in codes], "event_causes": causes, "events_note": note}


def delayed_departures(today: date) -> list[dict]:
    t = today - timedelta(days=today.weekday())  # the first day of the company's week
    return [
        # The week before the company's week: one uncoded, one miscellaneous, one under the threshold
        _dep(t, "DLY-7101", 7, 101, "STN-11", "ACF-301", "07:10", "07:32", [("DC-11", 22)], ["late inbound"],
             "The inbound aircraft arrived on the stand 25 minutes late."),
        _dep(t, "DLY-7102", 6, 301, "STN-11", "ACF-302", "09:30", "10:05", [], ["technical"],
             "A cabin pressure indication was checked by line maintenance before departure."),
        _dep(t, "DLY-7103", 4, 302, "STN-14", "ACF-302", "13:10", "13:28", [("DC-99", 18)], ["ground handling"],
             "The catering load arrived at the aircraft 20 minutes late."),
        _dep(t, "DLY-7104", 2, 123, "STN-11", "ACF-305", "16:30", "16:34", [], ["passengers and baggage"],
             "Two passengers boarded late."),
        # Two weeks back: a code that disagrees with the events, and minutes that do not add up
        _dep(t, "DLY-7111", 14, 131, "STN-11", "ACF-306", "19:10", "19:40", [("DC-51", 30)], ["technical"],
             "A hydraulic leak was found on the walk-round and fixed."),
        _dep(t, "DLY-7112", 12, 102, "STN-12", "ACF-301", "08:45", "09:10", [("DC-11", 15), ("DC-31", 10)],
             ["late inbound", "ground handling"], "The inbound aircraft was late and the fuel bowser came late."),
        _dep(t, "DLY-7113", 10, 314, "STN-14", "ACF-302", "12:30", "12:52", [("DC-71", 12)], ["crew"],
             "A first officer reported late from the hotel."),
        # Three weeks back: every delay coded, one exactly on the threshold, one under it
        _dep(t, "DLY-7121", 20, 101, "STN-11", "ACF-301", "07:10", "07:15", [("DC-21", 5)], ["passengers and baggage"],
             "A bag of a passenger who did not board was offloaded."),
        _dep(t, "DLY-7122", 18, 141, "STN-12", "ACF-306", "08:15", "08:55", [("DC-61", 40)], ["air traffic"],
             "A flow restriction held the departure at the gate."),
        _dep(t, "DLY-7123", 17, 123, "STN-11", "ACF-305", "16:30", "16:33", [], ["passengers and baggage"],
             "One passenger boarded late."),
    ]


def build_delay(today: date) -> dict:
    deps = delayed_departures(today)
    return {"op_delay_codes": {c: {"id": c, "title": title, "cause": cause} for c, title, cause in DELAY_CODES},
            "op_delayed_departures": {x["id"]: x for x in deps},
            "op_delay_weeks": {w: {"id": w} for w in sorted({x["week"] for x in deps})}}
