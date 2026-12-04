"""Seed of the airport system, the part of Turnaround Delay Review: the turnaround milestones the ground handler records
for each departure from Marlow Reach Airport, and the standard times of the airline's turnaround plan.

A turnaround records seven milestones in order: on blocks (the inbound aircraft's arrival on the stand), doors open,
cleaning done, fuelling done, catering done, boarding done and off blocks. The standard time of each is a number of
minutes before the scheduled departure, by the kind of aircraft. A milestone the handler did not record is empty. The
days held are the four days before the company date. Each function takes the company date, so every time is built from
it.
"""

from __future__ import annotations

from datetime import date

from .seed_airport import HANDLER
from .seed_common import at, d_ago, plus_minutes

MILESTONES = ("on blocks", "doors open", "cleaning done", "fuelling done", "catering done", "boarding done", "off blocks")
# Minutes before the scheduled departure at which each milestone is due, by the kind of aircraft.
STANDARD = {
    "narrowbody jet": (45, 42, 30, 25, 25, 8, 0),
    "regional turboprop": (30, 28, 20, 18, 18, 6, 0),
}
KIND = {"ACF-301": "narrowbody jet", "ACF-302": "narrowbody jet", "ACF-303": "narrowbody jet",
        "ACF-304": "narrowbody jet", "ACF-305": "regional turboprop", "ACF-306": "regional turboprop"}


def _tna(today: date, tid: str, days_ago: int, number: int, aircraft: str, departure: str, late: tuple) -> dict:
    """A turnaround: late gives, for each milestone, the minutes after its standard time it was recorded (negative is
    early), or None when the handler did not record it."""
    sched = at(today, days_ago, departure)
    recorded = {}
    for name, before, by in zip(MILESTONES, STANDARD[KIND[aircraft]], late):
        recorded[name] = None if by is None else plus_minutes(sched, by - before)
    return {"id": tid, "day": d_ago(today, days_ago), "flight_number": f"Wrenmoor {number}", "aircraft_id": aircraft,
            "station": "STN-11", "scheduled_departure": sched, "milestones": recorded, "handler": HANDLER}


def turnarounds(today: date) -> list[dict]:
    t = today
    return [
        # the day before the company date: every departure on time, one off blocks exactly at the scheduled time
        _tna(t, "TNA-6101", 1, 101, "ACF-301", "07:10", (-5, -4, -3, -2, -2, -1, 0)),
        _tna(t, "TNA-6102", 1, 301, "ACF-302", "09:30", (-10, -8, -6, -5, -5, -4, -2)),
        _tna(t, "TNA-6103", 1, 121, "ACF-305", "10:30", (0, 0, -1, 0, 0, 0, -1)),
        # two days back: catering the first milestone late
        _tna(t, "TNA-6111", 2, 101, "ACF-303", "07:10", (-3, -2, 0, 0, 9, 7, 6)),
        _tna(t, "TNA-6112", 2, 123, "ACF-306", "16:30", (0, 0, 0, 0, 0, 0, 0)),
        # three days back: a late inbound, a late boarding, and a late cleaning made up before off blocks
        _tna(t, "TNA-6121", 3, 301, "ACF-301", "09:30", (22, 20, 18, 15, 15, 14, 14)),
        _tna(t, "TNA-6122", 3, 131, "ACF-306", "19:10", (-2, -2, -1, 0, 0, 4, 3)),
        _tna(t, "TNA-6123", 3, 125, "ACF-305", "21:45", (0, 0, 6, 0, 0, 0, 0)),
        # four days back: a late departure with cleaning not recorded before the first late milestone
        _tna(t, "TNA-6131", 4, 305, "ACF-302", "14:10", (0, 0, None, 0, 0, 5, 8)),
        _tna(t, "TNA-6132", 4, 151, "ACF-305", "11:15", (0, -1, 0, 0, 0, 0, 0)),
    ]


def build_turnaround(today: date) -> dict:
    found = turnarounds(today)
    days: dict = {}
    for x in found:
        days.setdefault(x["day"], {"id": x["day"], "station": "STN-11", "handler": HANDLER, "turnarounds": []})
        days[x["day"]]["turnarounds"].append(x["id"])
    return {"ap_turnarounds": {x["id"]: x for x in found}, "ap_turnaround_days": days}
