"""Seed of the crew system: the crew members, the duty limits of the airline's flight time limitations scheme, and the
duty records month by month, with what Crew Duty Time Check adds.

A duty record names the crew member, the day, the time the duty started and ended (an end left empty when crew control
has not recorded it) and the flight time flown in it. The months are counted back from the company date: the company's
own month, then the three before it. Each function takes the company date, so every date is built from it.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at, d_ago, days_of_month, long_date, long_month, minutes_between, month_back

CREW = [
    # id, name, role, base
    ("CRM-2101", "Captain Idris Fallowfield", "captain"),
    ("CRM-2102", "Captain Maren Oakhurst", "captain"),
    ("CRM-2103", "First Officer Tobiah Crane", "first officer"),
    ("CRM-2104", "First Officer Lisbet Varga", "first officer"),
    ("CRM-2105", "Senior Cabin Crew Member Ottilie Brand", "cabin crew"),
]

# The duty limits of the airline's flight time limitations scheme, as crew control applies them in a month's check.
DUTY_LIMITS = [
    ("DL-1", "Longest duty period", "A duty period is at most 13 hours (13:00). Exactly 13:00 is at the limit and within it.",
     780),
    ("DL-2", "Shortest rest before a duty", "The rest before a duty is at least 12 hours (12:00). Exactly 12:00 is at the "
                                            "limit and within it.", 720),
    ("DL-3", "Flight time in the month", "The flight time in a calendar month is at most 100 hours (100:00). Exactly "
                                         "100:00 is at the limit and within it.", 6000),
]


def _duty(today: date, day: str, crew: str, start: str, end: str | None, flight: int) -> dict:
    """A duty on a day given as YYYY-MM-DD, its start and end as HH:MM (an end of None is not recorded)."""
    back = (today - date.fromisoformat(day)).days
    finish = at(today, back, end) if end else None
    if end and end < start:  # a duty that ends after midnight
        finish = at(today, back - 1, end)
    return {"crew_id": crew, "day": day, "start": at(today, back, start), "end": finish, "flight_minutes": flight}


def _month(today: date, k: int, changes: dict) -> list[dict]:
    """The duties of the month k months back: each crew member on duty every third day, from 06:00 to 15:00 with six
    hours flown, offset by one day each. changes maps (crew, day of the month) to (start, end, flight), or to None to
    leave the duty out; a key not in the pattern adds a duty. A duty is recorded once its day is past, so a change of
    the company date or a later day is left out too."""
    period = month_back(today, k)
    out = {}
    for i, (cid, _, _) in enumerate(CREW):
        for day in days_of_month(period)[i::3]:
            if date.fromisoformat(day) < today:
                out[(cid, int(day[8:]))] = ("06:00", "15:00", 360)
    for key, value in changes.items():
        if value is None:
            out.pop(key, None)
        elif date.fromisoformat(f"{period}-{key[1]:02d}") < today:
            out[key] = value
    return [_duty(today, f"{period}-{d:02d}", cid, *v) for (cid, d), v in sorted(out.items(), key=lambda kv: (kv[0][1], kv[0][0]))]


def duty_records(today: date) -> list[dict]:
    """The company's month: CRM-2101 over a limit (a duty of 13:45), CRM-2103 at the limit (a duty of exactly 13:00),
    each once its day is past. The month before: every crew member within limits. Two months back: CRM-2104 at the
    limit (a rest of exactly 12:00). Three months back: CRM-2102 cannot tell (a duty with no end recorded)."""
    return (_month(today, 0, {("CRM-2101", 13): ("06:00", "19:45", 600), ("CRM-2103", 9): ("06:00", "19:00", 590)})
            + _month(today, 1, {})
            + _month(today, 2, {("CRM-2104", 10): ("09:00", "20:00", 480), ("CRM-2104", 11): ("08:00", "15:00", 360)})
            + _month(today, 3, {("CRM-2102", 14): ("06:00", None, 360)}))


def build_crew(today: date) -> dict:
    from .seed_cr_publish import build_publish
    from .seed_cr_quals import build_quals
    from .seed_cr_roster import build_roster  # the roster's seed reads CREW from here

    duties = duty_records(today)
    months = sorted({d["day"][:7] for d in duties})
    return {
        "cr_crew": {cid: {"id": cid, "name": name, "role": role, "base": "STN-11"} for cid, name, role in CREW},
        "cr_duty_limits": {lid: {"id": lid, "title": title, "text": text, "limit_minutes": m}
                           for lid, title, text, m in DUTY_LIMITS},
        "cr_duties": duties,
        "cr_months": {m: {"id": m} for m in months},
        **build_roster(today),
        **build_quals(today),
        **build_publish(),
    }


def counts(d: dict) -> dict:
    return {"crew members": len(d.get("cr_crew", {})), "duty records": len(d.get("cr_duties", []))}


# ------------------------------------------------------------------ the arrival
REST = 720  # DL-2, which the record keeps on both sides, so that the length of the duty is what the case is about


def _new_duty_record(store, n: int):
    """A duty of exactly 13:00, from 06:00 to 19:00, on the latest past day that a crew member is free for it with the
    rest kept on both sides. A crew member within every limit in that month comes first, so that the record is what
    puts the month at the limit; once no such day is left in the months held, any free crew member is taken."""
    from .systems.crew import measure

    d, today = store.data, store.settings.airline_today
    duties, months = d.setdefault("cr_duties", []), d.setdefault("cr_months", {})
    first_held = min(months, default="")
    own = {cid: [x for x in duties if x["crew_id"] == cid] for cid in d["cr_crew"]}
    standings: dict = {}

    def within(member: dict, period: str) -> bool:
        key = (member["id"], period)
        if key not in standings:
            standings[key] = measure(d, member, period)["standing"]
        return standings[key] == "within limits"

    def place(back: int, member: dict) -> dict | None:
        duty = _duty(today, d_ago(today, back), member["id"], "06:00", "19:00", 540)
        first, last = d_ago(today, back + 2), d_ago(today, back - 2)  # no duty further away can touch the rest
        for x in own[member["id"]]:
            if not first <= x["day"] <= last:
                continue
            if x["day"] == duty["day"] or (x["end"] is None and x["day"] < duty["day"]
                                           and minutes_between(x["start"], duty["start"]) < 1440 + REST):
                return None
            if x["day"] < duty["day"] and x["end"] and minutes_between(x["end"], duty["start"]) < REST:
                return None
            if x["day"] > duty["day"] and minutes_between(duty["end"], x["start"]) < REST:
                return None
        return duty

    def look(within_limits: bool) -> tuple[dict, dict] | None:
        back = 0
        while True:
            back += 1
            period = d_ago(today, back)[:7]
            if within_limits and period < first_held:
                return None
            for member in d["cr_crew"].values():
                if within_limits and not within(member, period):
                    continue
                duty = place(back, member)
                if duty:
                    return member, duty

    member, duty = look(True) or look(False)
    period = duty["day"][:7]
    duties.append(duty)
    months.setdefault(period, {"id": period})
    return period, (f"A duty record was received for {long_month(period)}: {member['id']} {member['name']}, on duty on "
                    f"{long_date(duty['day'])} from 06:00 to 19:00. Check the crew duties for {period}.")


EVENTS: dict = {"duty-record": _new_duty_record}


# ------------------------------------------------------------------ helpers other systems import
def crew_member_of(d: dict, cid: str | None) -> dict | None:
    return d.get("cr_crew", {}).get((cid or "").strip().upper())
