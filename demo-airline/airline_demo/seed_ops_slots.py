"""Seed of the operations system, the part of Slot Usage Report: the airline's slot series at the slot-coordinated
stations this season, each with the slots held so far, the slots operated and the slots not operated for a reason that
counts as used (weather, an airport closure, a strike by others).

The day of the week is a number, 1 to 7, as slot coordination writes it. A count not yet recorded is left
empty. The season began on the date given here, counted back from the company date, and is the
summer season when it began from April to September, else the winter season.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

# A series is kept when the slots operated, with those not operated for a reason that counts as used, are at least this
# share of the slots held so far. Exactly this share keeps it.
USAGE_THRESHOLD_PCT = 80


def _sls(sid: str, station: str, number: int, way: str, day_of_week: int, clock: str, held: int, operated: int | None,
         justified: int = 0) -> dict:
    return {"id": sid, "station_id": station, "flight_number": f"Wrenmoor {number}", "movement": way,
            "day_of_week": day_of_week,
            "slot_time": clock, "slots_held_to_date": held, "slots_operated": operated, "slots_justified": justified}


def slot_series(today: date) -> list[dict]:
    return [
        # STN-11: every series kept, one exactly on 80%
        _sls("SLS-7101", "STN-11", 101, "departure", 1, "07:10", 5, 5),
        _sls("SLS-7102", "STN-11", 102, "arrival", 1, "09:40", 5, 4, 1),
        _sls("SLS-7103", "STN-11", 301, "departure", 5, "09:30", 5, 4),
        # STN-12: a series under 80%
        _sls("SLS-7111", "STN-12", 101, "arrival", 3, "08:05", 5, 3),
        _sls("SLS-7112", "STN-12", 102, "departure", 3, "08:45", 5, 5),
        # STN-14: a series with the operated count not recorded, one kept by justified slots
        _sls("SLS-7121", "STN-14", 301, "arrival", 5, "12:00", 5, None),
        _sls("SLS-7122", "STN-14", 302, "departure", 5, "13:10", 5, 3, 2),
    ]


def build_slots(today: date) -> dict:
    series = slot_series(today)
    began = d_ago(today, 36)
    season = "summer season" if 4 <= int(began[5:7]) <= 9 else "winter season"
    return {"op_slot_series": {x["id"]: x for x in series},
            "op_slot_season": {"name": season, "began": began},
            "op_slot_stations": [{"id": sid} for sid in sorted({x["station_id"] for x in series})]}
