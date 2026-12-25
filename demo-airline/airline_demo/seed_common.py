"""Helpers every seed file uses: dates and times built from the company date, and the counts between them.

The company has a pinned date and no clock. A time in the data is a day counted back from the company date
and a time of day, written out. Nothing in the data says "yesterday" or names a weekday.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta

HOME_COUNTRY = "Meridia"
REGIONS = ("Port Ilvane", "Marlow Reach", "Tallowby")
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def d_ago(today: date, n: int) -> str:
    """The date n days before the company date, as YYYY-MM-DD."""
    return (today - timedelta(days=n)).isoformat()


def d_ahead(today: date, n: int) -> str:
    """The date n days after the company date, as YYYY-MM-DD."""
    return (today + timedelta(days=n)).isoformat()


def at(today: date, days_ago: int, clock: str) -> str:
    """A time: the day days_ago before the company date (a negative number is a day ahead) at HH:MM. ISO, no zone."""
    hour, minute = clock.split(":")
    day = today - timedelta(days=days_ago)
    return datetime(day.year, day.month, day.day, int(hour), int(minute)).isoformat(timespec="minutes")


def long_date(iso: str) -> str:
    """2026-11-27 or 2026-11-27T14:05 -> 27 Nov 2026."""
    day = date.fromisoformat(iso[:10])
    return f"{day.day} {MONTHS[day.month - 1]} {day.year}"


def clock(iso: str) -> str:
    """2026-11-27T14:05 -> 14:05."""
    return iso[11:16]


def long_time(iso: str) -> str:
    """2026-11-27T14:05 -> 27 Nov 2026 at 14:05."""
    return f"{long_date(iso)} at {clock(iso)}"


def minutes_between(first: str, second: str) -> int:
    """Whole minutes from the first time to the second. Negative when the second is the earlier one."""
    return int((datetime.fromisoformat(second) - datetime.fromisoformat(first)).total_seconds() // 60)


def hours_between(first: str, second: str) -> int:
    """Whole hours from the first time to the second, rounded down."""
    return minutes_between(first, second) // 60


def days_between(first: str, second: str) -> int:
    """Calendar days from the first date to the second."""
    return (date.fromisoformat(second[:10]) - date.fromisoformat(first[:10])).days


def working_days_between(first: str, second: str) -> int:
    """Working days from the first date to the second: the days after the first, up to and including the
    second, that are not the sixth or seventh day of the week. The operator keeps no list of public holidays."""
    start, end = date.fromisoformat(first[:10]), date.fromisoformat(second[:10])
    n, day = 0, start
    while day < end:
        day += timedelta(days=1)
        if day.weekday() < 5:
            n += 1
    return n


def whole_months_between(first: str, second: str) -> int:
    """Whole months from the first date to the second: a month counts once its day of the month is reached."""
    a, b = date.fromisoformat(first[:10]), date.fromisoformat(second[:10])
    months = (b.year - a.year) * 12 + (b.month - a.month)
    return months - 1 if b.day < a.day else months


# The four public holidays of Meridia, each year, as (month, day): Founding Day, Harbour Day, Lantern Day, Charter Day.
MERIDIA_HOLIDAYS = {(3, 9): "Founding Day", (6, 22): "Harbour Day", (10, 12): "Lantern Day", (11, 16): "Charter Day"}


def is_working_day(day: date) -> bool:
    """A working day is not a Saturday, not a Sunday and not a public holiday of Meridia."""
    return day.weekday() < 5 and (day.month, day.day) not in MERIDIA_HOLIDAYS


def working_days_after(first: str, second: str) -> int:
    """Working days after the first date, up to and including the second, with the public holidays of Meridia passed over.
    The change rules count their working days with working_days_between, which knows no holiday: that rule is theirs."""
    start, end = date.fromisoformat(first[:10]), date.fromisoformat(second[:10])
    n, day = 0, start
    while day < end:
        day += timedelta(days=1)
        if is_working_day(day):
            n += 1
    return n


def add_working_days(first: str, n: int) -> str:
    """The date that is n working days after the first date."""
    day = date.fromisoformat(first[:10])
    while n > 0:
        day += timedelta(days=1)
        if is_working_day(day):
            n -= 1
    return day.isoformat()


def usd(amount: float) -> str:
    return f"USD {amount:,.2f}"


def plus_minutes(iso: str, minutes: int) -> str:
    """A time moved by a number of minutes. ISO, no zone."""
    return (datetime.fromisoformat(iso) + timedelta(minutes=minutes)).isoformat(timespec="minutes")


def month_back(today: date, k: int) -> str:
    """The month k months before the company date's month, as YYYY-MM (k = 0 is the company date's own month)."""
    year, month = today.year, today.month - k
    while month < 1:
        month += 12
        year -= 1
    return f"{year:04d}-{month:02d}"


def long_month(period: str) -> str:
    """2026-11 -> November 2026."""
    names = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
             "November", "December")
    return f"{names[int(period[5:7]) - 1]} {period[:4]}"


def days_of_month(period: str) -> list[str]:
    """Every date of a month given as YYYY-MM, as YYYY-MM-DD."""
    first = date(int(period[:4]), int(period[5:7]), 1)
    out, day = [], first
    while day.month == first.month:
        out.append(day.isoformat())
        day += timedelta(days=1)
    return out


def hm(minutes: int) -> str:
    """A number of minutes as hours and minutes: 780 -> 13:00."""
    sign = "-" if minutes < 0 else ""
    minutes = abs(minutes)
    return f"{sign}{minutes // 60}:{minutes % 60:02d}"


def rules_by_id(rules: list[tuple]) -> dict:
    """The rules of a system as records: each is (id, title, text), or (id, title, text, facts) with the figures it sets."""
    return {r[0]: {"id": r[0], "title": r[1], "text": r[2], **(r[3] if len(r) > 3 else {})} for r in rules}
