"""Helpers every seed file uses: dates and times built from the operator date, and the counts between them.

The operator has a pinned date and no clock. A time in the data is a day counted back from the operator date
and a time of day, written out. Nothing in the data says "yesterday" or names a weekday.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta

HOME_COUNTRY = "Meridia"
REGIONS = ("Port Ilvane", "Marlow Reach", "Tallowby")
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def d_ago(today: date, n: int) -> str:
    """The date n days before the operator date, as YYYY-MM-DD."""
    return (today - timedelta(days=n)).isoformat()


def d_ahead(today: date, n: int) -> str:
    """The date n days after the operator date, as YYYY-MM-DD."""
    return (today + timedelta(days=n)).isoformat()


def at(today: date, days_ago: int, clock: str) -> str:
    """A time: the day days_ago before the operator date (a negative number is a day ahead) at HH:MM. ISO, no zone."""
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


def usd(amount: float) -> str:
    return f"USD {amount:,.2f}"
