"""Seed of the operations system, the part of Disruption Recovery Options Brief: the recovery cases operations control
opened for flights of the day after the company date, LEG-4141, LEG-4142, LEG-4143 and LEG-4145.

A case names what went wrong, the passengers and cargo booked (the weight of the flight's cargo bookings in
seed_ops_cargo, empty where one of them has no weight recorded), when the flight's own aircraft is expected back (empty
where there is no estimate), when the operating crew's duty ends, the spare aircraft that can be used and from when
(empty where there is none), and the seats free on the later flights to the same destination that day (empty where not
yet counted). Each function takes the company date, so every date is built from it.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at

# From the aircraft being ready to its departure.
READY_TO_DEPART_MINUTES = 30


def _case(today: date, fid: str, problem: str, pax: int, cargo: int | None, ready: str | None, duty_ends: str,
          spare: tuple | None, later_seats: int | None) -> dict:
    return {"id": fid, "problem": problem, "booked_passengers": pax, "booked_cargo_kg": cargo,
            "aircraft_ready": at(today, -1, ready) if ready else None,
            "crew_duty_ends": at(today, -1, duty_ends) if duty_ends != "next 00:30" else at(today, -2, "00:30"),
            "spare_aircraft": ({"aircraft_id": spare[0], "available_from": at(today, -1, spare[1])} if spare else None),
            "later_seats_free": later_seats}


def recovery_cases(today: date) -> list[dict]:
    t = today
    return [
        _case(t, "LEG-4141", "A cracked windshield found on the night check; the aircraft is expected back at 11:00.",
              168, 3400, "11:00", "14:00", ("ACF-304", "07:30"), 40),
        _case(t, "LEG-4142", "A main wheel to change and no wheel in stores; a wheel is on its way.", 175, 3700, "22:10",
              "23:00", ("ACF-305", "12:00"), None),
        _case(t, "LEG-4143", "The captain reported sick and no standby captain is free; the aircraft is serviceable.", 70,
              420, None, "18:00", None, 70),
        _case(t, "LEG-4145", "A bird strike inspection on the inbound flight; the aircraft is expected back at 23:05.", 72,
              None, "23:05", "next 00:30", None, 30),
    ]


def build_recovery(today: date) -> dict:
    return {"op_recovery_cases": recovery_cases(today)}
