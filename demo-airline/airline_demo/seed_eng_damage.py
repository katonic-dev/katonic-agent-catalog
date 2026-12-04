"""Seed of the engineering system, the part of Ground Damage Event Review: the ground damage events of the three months
before the company's month, each with what the ramp recorded and what engineering and the safety office did after.

An event names the aircraft, the station, what touched the aircraft, the damage class (minor or structural, or not
recorded), when a certifying engineer inspected the aircraft, when it was released to service, the repair reference for
structural damage, and the day the safety report was filed. A step not taken is left empty. The months are counted back
from the company date.
"""

from __future__ import annotations

from datetime import date, timedelta

from .seed_common import month_back

# The safety report is filed by the third day after the event; exactly the third day is in time.
REPORT_WITHIN_DAYS = 3


def _when(period: str, day: int, clock: str) -> str:
    return f"{period}-{day:02d}T{clock}"


def _day_after(period: str, day: int, n: int) -> str:
    return (date(int(period[:4]), int(period[5:7]), day) + timedelta(days=n)).isoformat()


def _gdm(gid: str, period: str, day: int, clock: str, aircraft: str, station: str, cause: str, damage: str,
         damage_class: str | None, inspected: str | None, released: str | None, repair: str | None,
         report_after: int | None) -> dict:
    return {"id": gid, "month": period, "occurred": _when(period, day, clock), "aircraft_id": aircraft,
            "station_id": station, "cause": cause, "damage": damage, "damage_class": damage_class,
            "inspected": _when(period, day, inspected) if inspected else None,
            "released_to_service": _when(period, day, released) if released else None, "repair_reference": repair,
            "safety_report_filed_on": _day_after(period, day, report_after) if report_after is not None else None}


def damage_events(today: date) -> list[dict]:
    m1, m2, m3 = month_back(today, 1), month_back(today, 2), month_back(today, 3)
    return [
        # The month before the company's month: one in order, one released before inspection, one report late, one on
        # the third day exactly
        _gdm("GDM-4101", m1, 6, "07:40", "ACF-301", "STN-11", "baggage belt loader contact",
             "Scuff to the paint below the forward cargo door.", "minor", "08:15", "09:05", None, 1),
        _gdm("GDM-4102", m1, 12, "13:20", "ACF-302", "STN-14", "catering truck contact",
             "Dent in the right rear service door frame.", "minor", "16:30", "14:10", None, 2),
        _gdm("GDM-4103", m1, 19, "06:55", "ACF-305", "STN-11", "tow bar shear during pushback",
             "Nose gear tow fitting scored.", "minor", "07:30", "08:20", None, 4),
        _gdm("GDM-4104", m1, 25, "18:10", "ACF-303", "STN-12", "ground power unit cable strike",
             "Ground power receptacle cover bent.", "minor", "18:40", "19:30", None, 3),
        # Two months before: every event in order, one structural with its repair
        _gdm("GDM-4111", m2, 4, "10:05", "ACF-304", "STN-11", "passenger steps contact",
             "Crease in the skin below the forward passenger door.", "structural", "10:40", "21:15", "REP-2611", 0),
        _gdm("GDM-4112", m2, 17, "15:25", "ACF-306", "STN-13", "baggage cart contact",
             "Scratch to the left wing root fairing.", "minor", "15:50", "16:30", None, 1),
        # Three months before: no damage class, structural with no repair reference, no inspection recorded
        _gdm("GDM-4121", m3, 8, "09:15", "ACF-301", "STN-12", "jet bridge contact",
             "Mark on the skin beside the forward passenger door.", None, "09:50", "10:40", None, 1),
        _gdm("GDM-4122", m3, 14, "20:05", "ACF-302", "STN-11", "tug contact during towing",
             "Dent in the nose gear door.", "structural", "20:45", "23:30", None, 1),
        _gdm("GDM-4123", m3, 27, "11:30", "ACF-304", "STN-14", "fuel bowser contact",
             "Scrape on the left wing trailing edge flap fairing.", "minor", None, None, None, 2),
    ]


def build_damage(today: date) -> dict:
    events = damage_events(today)
    return {"en_ground_damage": {x["id"]: x for x in events},
            "en_damage_months": [{"id": m} for m in sorted({x["month"] for x in events})]}
