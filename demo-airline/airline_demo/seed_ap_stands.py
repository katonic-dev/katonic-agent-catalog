"""Seed of the airport system, the part of Stand Allocation Plan Check: the stands of Marlow Reach Airport with the
largest wingspan each takes and any day it is closed, and the stand plan of the three days after the company date.

An allocation names the flight, the aircraft, the stand and the times on blocks and off blocks. An aircraft or a stand not
yet allocated is left empty. Each function takes the company date, so every date is built from it.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at, d_ahead

# Between one aircraft's off blocks and the next one's on blocks on the same stand. Exactly this many minutes is enough.
BUFFER_MINUTES = 15
# The wingspan in metres of each kind of aircraft in the fleet.
WINGSPAN = {"narrowbody jet": 36, "regional turboprop": 27}


def stands(today: date) -> list[dict]:
    return [
        {"id": "SND-01", "name": "Stand 1", "station_id": "STN-11", "max_wingspan_m": 36, "closed_on": []},
        {"id": "SND-02", "name": "Stand 2", "station_id": "STN-11", "max_wingspan_m": 36, "closed_on": []},
        {"id": "SND-03", "name": "Stand 3", "station_id": "STN-11", "max_wingspan_m": 27, "closed_on": []},
        {"id": "SND-04", "name": "Stand 4", "station_id": "STN-11", "max_wingspan_m": 36,
         "closed_on": [d_ahead(today, 2)], "closure_reason": "resurfacing"},
    ]


def _sal(today: date, sid: str, ahead: int, number: int, aircraft: str | None, stand: str | None, on: str,
         off: str) -> dict:
    return {"id": sid, "day": d_ahead(today, ahead), "flight_number": f"Wrenmoor {number}", "aircraft_id": aircraft,
            "stand_id": stand, "on_blocks": at(today, -ahead, on), "off_blocks": at(today, -ahead, off)}


def allocations(today: date) -> list[dict]:
    t = today
    return [
        # The day after the company date: every allocation fits, two turns on Stand 1 exactly 15 minutes apart
        _sal(t, "SAL-6101", 1, 101, "ACF-301", "SND-01", "06:20", "07:10"),
        _sal(t, "SAL-6102", 1, 301, "ACF-302", "SND-01", "07:25", "09:30"),
        _sal(t, "SAL-6103", 1, 501, "ACF-305", "SND-03", "07:00", "07:45"),
        # Two days after: a jet on a turboprop stand, a stand closed, two turns 10 minutes apart
        _sal(t, "SAL-6111", 2, 103, "ACF-303", "SND-03", "08:00", "08:50"),
        _sal(t, "SAL-6112", 2, 303, "ACF-304", "SND-04", "09:00", "10:05"),
        _sal(t, "SAL-6113", 2, 101, "ACF-301", "SND-01", "06:30", "07:10"),
        _sal(t, "SAL-6114", 2, 301, "ACF-302", "SND-01", "07:20", "08:30"),
        _sal(t, "SAL-6115", 2, 503, "ACF-306", "SND-02", "07:40", "08:20"),
        # Three days after: an allocation with no aircraft assigned
        _sal(t, "SAL-6121", 3, 105, None, "SND-02", "10:00", "10:50"),
        _sal(t, "SAL-6122", 3, 101, "ACF-301", "SND-01", "06:20", "07:10"),
    ]


def build_stands(today: date) -> dict:
    alls = allocations(today)
    return {"ap_stands": {s["id"]: s for s in stands(today)},
            "ap_stand_allocations": {x["id"]: x for x in alls},
            "ap_stand_plan_days": [{"id": day} for day in sorted({x["day"] for x in alls})]}
