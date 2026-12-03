"""Seed of the operations system, the part of Slot and Schedule Change Review: the schedule change requests SCH-6101 to
SCH-6105 that network planning has raised for the coming season. SCH-6199 is not held.

A change moves a flight's daily departure from one time of day to another for a run of days. It carries the slots the
coordinators have confirmed for the new times (by station, the time of day the slot is for), the connections at the home
base that the flight feeds, and the aircraft's next departure after it lands. Times of day are HH:MM; a next departure on
the day after carries day_after. Each function takes the company date, so every date is built from it.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ahead

# The shortest turnaround network planning plans for each kind of aircraft, in minutes.
TURNAROUND_MINUTES = {"narrowbody jet": 40, "regional turboprop": 25}


def _sch(today: date, cid, number, origin, dest, now, new, block, aircraft, slots, connections, next_dep, why) -> dict:
    return {"id": cid, "flight_number": f"Wrenmoor {number}", "origin": origin, "destination": dest,
            "current_departure": now, "new_departure": new, "block_minutes": block, "aircraft_id": aircraft,
            "from_day": d_ahead(today, 21), "to_day": d_ahead(today, 110), "slots_confirmed": slots,
            "connections_at_home": connections, "next_departure": next_dep, "reason": why, "raised_by": "network planning"}


def schedule_changes(today: date) -> list[dict]:
    t = today
    return [
        # every constraint kept; a station that coordinates no slots and has no curfew
        _sch(t, "SCH-6101", 121, "STN-11", "STN-13", "10:30", "10:50", 60, "ACF-305",
             {"STN-11": "10:50"}, [], {"flight_number": "Wrenmoor 122", "departs": "12:30"},
             "To give the morning bank at the home base twenty minutes more."),
        # the slot at the destination is for the old time
        _sch(t, "SCH-6102", 301, "STN-11", "STN-14", "09:30", "10:15", 150, "ACF-302",
             {"STN-11": "10:15", "STN-14": "12:00"}, [], {"flight_number": "Wrenmoor 302", "departs": "13:40"},
             "To leave room for a later inbound connection."),
        # the new arrival falls in the destination's curfew
        _sch(t, "SCH-6103", 611, "STN-11", "STN-16", "17:20", "18:20", 300, "ACF-303",
             {"STN-11": "18:20", "STN-16": "23:20"}, [], {"flight_number": "Wrenmoor 612", "departs": "09:00", "day_after": True},
             "To take the evening connections from the domestic flights."),
        # an inbound to the home base: one connection broken, one exactly on the minimum connection time
        _sch(t, "SCH-6104", 316, "STN-14", "STN-11", "15:20", "16:05", 150, "ACF-304",
             {"STN-14": "16:05", "STN-11": "18:35"},
             [{"flight_number": "Wrenmoor 123", "to": "STN-13", "departs": "19:10"},
              {"flight_number": "Wrenmoor 125", "to": "STN-12", "departs": "19:20"}],
             {"flight_number": "Wrenmoor 317", "departs": "19:30"},
             "To match the later slot the Ostravale coordinator offered."),
        # a departure exactly at the end of the home base's curfew; no aircraft assigned yet
        _sch(t, "SCH-6105", 103, "STN-11", "STN-12", "06:30", "06:00", 55, None,
             {"STN-11": "06:00", "STN-12": "06:55"}, [], None,
             "To reach Port Ilvane before the morning business flights."),
    ]
