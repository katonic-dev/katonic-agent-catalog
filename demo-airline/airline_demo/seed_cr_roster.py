"""Seed of the crew system, the part of Crew Roster Rule Check: the draft rosters crew planning has prepared for the
months after the company's month, each a list of planned duties.

A planned duty names the crew member, the day, the planned start and end of the duty (an end left empty where crew
planning has not planned it yet) and the flight time planned in it. A draft roster is not published. The months are
counted forward from the company date: the month after the company's month, then the two after that. Each function takes
the company date, so every date is built from it.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta

from .seed_common import days_of_month
from .seed_crew import CREW


def month_ahead(today: date, k: int) -> str:
    """The month k months after the company date's month, as YYYY-MM."""
    n = today.year * 12 + today.month - 1 + k
    return f"{n // 12:04d}-{n % 12 + 1:02d}"


def _when(day: str, clock: str) -> str:
    hour, minute = clock.split(":")
    d = date.fromisoformat(day)
    return datetime(d.year, d.month, d.day, int(hour), int(minute)).isoformat(timespec="minutes")


def planned_times(day: str, start: str, end: str | None) -> tuple[str, str | None]:
    """The start and the end of a duty of a day from two times of day. An end at or before the start is on the day after."""
    if not end:
        return _when(day, start), None
    last = day if end > start else (date.fromisoformat(day) + timedelta(days=1)).isoformat()
    return _when(day, start), _when(last, end)


def _planned(day: str, crew: str, start: str, end: str | None, flight: int) -> dict:
    begin, finish = planned_times(day, start, end)
    return {"crew_id": crew, "day": day, "start": begin, "end": finish, "flight_minutes": flight}


def _roster(period: str, changes: dict) -> list[dict]:
    """The planned duties of a month: each crew member on duty every third day, from 06:00 to 15:00 with six hours
    flown, offset by one day each. changes maps (crew, day of the month) to (start, end, flight), or to None to leave the
    duty out; a key not in the pattern adds a duty."""
    out = {}
    for i, (cid, _, _) in enumerate(CREW):
        for day in days_of_month(period)[i::3]:
            out[(cid, int(day[8:]))] = ("06:00", "15:00", 360)
    for key, value in changes.items():
        if value is None:
            out.pop(key, None)
        else:
            out[key] = value
    return [_planned(f"{period}-{d:02d}", cid, *v) for (cid, d), v in sorted(out.items(), key=lambda kv: (kv[0][1], kv[0][0]))]


def planned_duties(today: date) -> dict:
    """The month after the company's month: CRM-2102 over a limit (a rest of 11:00 between two planned duties), CRM-2104
    at the limit (a planned duty of exactly 13:00). The month after that: every crew member within limits, CRM-2101 with
    a planned duty of 12:59. The third: CRM-2101 cannot tell (a planned duty with no end planned), CRM-2103 at the limit
    (planned flight time of exactly 100:00)."""
    first, second, third = (month_ahead(today, k) for k in (1, 2, 3))
    hundred_hours = {("CRM-2103", d): ("06:00", "17:00", 600) for d in (1, 3, 6, 9, 12, 15, 18, 21, 24, 27)}
    hundred_hours[("CRM-2103", 30)] = None  # the pattern's duty of day 30, in a month that has one
    return {
        first: _roster(first, {("CRM-2102", 8): ("10:00", "19:00", 360), ("CRM-2102", 9): ("06:00", "15:00", 360),
                               ("CRM-2104", 10): ("06:00", "19:00", 540)}),
        second: _roster(second, {("CRM-2101", 1): ("06:00", "18:59", 500)}),
        third: _roster(third, {("CRM-2101", 13): ("06:00", None, 360), **hundred_hours}),
    }


def build_roster(today: date) -> dict:
    months = planned_duties(today)
    return {
        "cr_rosters": {m: {"id": m, "status": "draft", "prepared_by": "crew planning", "published": False}
                       for m in months},
        "cr_planned_duties": [x for m in months for x in months[m]],
    }
