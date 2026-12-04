"""Helpers every seed file uses: dates and times built from the company date, and the counts between them.

The company has a pinned date and no clock. A date in the data is a day counted back from the company date, or a
time of day on such a day, written out. Nothing in the data says "yesterday" or names a weekday.
"""

from __future__ import annotations

from datetime import date, datetime, time, timedelta
from decimal import ROUND_HALF_UP, Decimal

HOME_COUNTRY = "Meridia"
CITY = "Marlow Reach"
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
MONTH_NAMES = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
               "November", "December")
# The four public holidays of Meridia, each year, as (month, day).
MERIDIA_HOLIDAYS = {(3, 9): "Founding Day", (6, 22): "Harbour Day", (10, 12): "Lantern Day", (11, 16): "Charter Day"}


def d_ago(today: date, n: int) -> str:
    """The date n days before the company date (a negative n is a day ahead), as YYYY-MM-DD."""
    return (today - timedelta(days=n)).isoformat()


def at(today: date, days_ago: int, clock: str) -> str:
    """A time: the day days_ago before the company date at HH:MM. ISO, no zone."""
    hour, minute = clock.split(":")
    day = today - timedelta(days=days_ago)
    return datetime(day.year, day.month, day.day, int(hour), int(minute)).isoformat(timespec="minutes")


def born(today: date, years: int, days_after_birthday: int) -> str:
    """A date of birth: the person turns `years` old `days_after_birthday` days before the company date."""
    day = today - timedelta(days=days_after_birthday)
    try:
        return day.replace(year=day.year - years).isoformat()
    except ValueError:
        return day.replace(year=day.year - years, day=28).isoformat()


def long_date(iso: str) -> str:
    """2026-11-27 or 2026-11-27T14:05 -> 27 Nov 2026."""
    day = date.fromisoformat(iso[:10])
    return f"{day.day} {MONTHS[day.month - 1]} {day.year}"


def long_time(iso: str) -> str:
    """2026-11-27T14:05 -> 27 Nov 2026 at 14:05."""
    return f"{long_date(iso)} at {iso[11:16]}"


def month_name(period: str) -> str:
    """2026-10 -> October 2026."""
    year, month = period.split("-")
    return f"{MONTH_NAMES[int(month) - 1]} {year}"


def period_of(today: date, months_back: int) -> str:
    """The calendar month months_back before the company date's month, as YYYY-MM."""
    y, m = today.year, today.month - months_back
    while m < 1:
        y, m = y - 1, m + 12
    while m > 12:
        y, m = y + 1, m - 12
    return f"{y:04d}-{m:02d}"


def days_between(first: str, second: str) -> int:
    """Calendar days from the first date to the second."""
    return (date.fromisoformat(second[:10]) - date.fromisoformat(first[:10])).days


def minutes_between(first: str, second: str) -> int:
    return int((datetime.fromisoformat(second) - datetime.fromisoformat(first)).total_seconds() // 60)


def is_working_day(day: date) -> bool:
    """A working day is not a Saturday, not a Sunday and not a public holiday of Meridia."""
    return day.weekday() < 5 and (day.month, day.day) not in MERIDIA_HOLIDAYS


def working_days_after(first: str, second: str) -> int:
    """Working days after the first date, up to and including the second."""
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


WORKING_HOURS = (time(8, 0), time(18, 0))


def working_minutes_between(first: str, second: str) -> int:
    """Minutes of working hours, 08:00 to 18:00 on working days, from the first time to the second."""
    a, b = datetime.fromisoformat(first), datetime.fromisoformat(second)
    total, day = 0, a.date()
    while day <= b.date():
        if is_working_day(day):
            lo = max(a, datetime.combine(day, WORKING_HOURS[0]))
            hi = min(b, datetime.combine(day, WORKING_HOURS[1]))
            if hi > lo:
                total += int((hi - lo).total_seconds() // 60)
        day += timedelta(days=1)
    return total


def working_minutes_back(last: str, minutes: int) -> str:
    """The time that lies the given minutes of working hours before the last time."""
    t = datetime.fromisoformat(last)
    while True:
        day = t.date()
        if is_working_day(day):
            lo, hi = datetime.combine(day, WORKING_HOURS[0]), datetime.combine(day, WORKING_HOURS[1])
            cur = min(t, hi)
            if cur > lo:
                room = int((cur - lo).total_seconds() // 60)
                if room >= minutes:
                    return (cur - timedelta(minutes=minutes)).isoformat(timespec="minutes")
                minutes -= room
        t = datetime.combine(day - timedelta(days=1), time(23, 59))


def working_day_back(today: date, n: int) -> str:
    """The date that is n working days before the company date."""
    day = today
    while n > 0:
        day -= timedelta(days=1)
        if is_working_day(day):
            n -= 1
    return day.isoformat()


def whole_years_on(born_on: str, on: str) -> int:
    """Age in whole years on a date. A birthday on that date gives the new age."""
    a, b = date.fromisoformat(born_on[:10]), date.fromisoformat(on[:10])
    return b.year - a.year - ((b.month, b.day) < (a.month, a.day))


def one_place(value) -> float:
    """A figure to one decimal place, a half rounded up."""
    return float(Decimal(str(value)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def percent(part, whole) -> float | None:
    if not whole:
        return None
    return one_place(Decimal(str(part)) * 100 / Decimal(str(whole)))


def usd(amount: float) -> str:
    return f"USD {amount:,.2f}"
