"""Helpers every seed file and system uses: dates built from the company date, the way the company writes a date, a
time and a sum, a number with its noun, working days, and the counts between dates.

The company has a pinned date and no clock. A date in the data is a day counted back from the company date (or ahead
of it), written out. Nothing in the data counts time from the day it is read or names a day of the week: no record says
أمس, الأسبوع الماضي, قبل 3 أيام or الاثنين. Every date is Gregorian.
"""

from __future__ import annotations

import calendar
from datetime import date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal

MONTHS = ("يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر")
DAYS_OFF = (4, 5)  # Friday and Saturday, as date.weekday() counts them
# A noun beside a number: one, two, two after a preposition, 3 to 10, 11 to 99, and 100, 200, 300 and the like.
COUNTED_FORMS = {
    "يوم": ("يوم واحد", "يومان", "يومين", "أيام", "يومًا", "يوم"),
    "شهر": ("شهر واحد", "شهران", "شهرين", "أشهر", "شهرًا", "شهر"),
    "سنة": ("سنة واحدة", "سنتان", "سنتين", "سنوات", "سنة", "سنة"),
    "يوم عمل": ("يوم عمل واحد", "يوما عمل", "يومي عمل", "أيام عمل", "يوم عمل", "يوم عمل"),
}


def d_ago(today: date, n: int) -> str:
    """The date n days before the company date, as YYYY-MM-DD."""
    return (today - timedelta(days=n)).isoformat()


def d_ahead(today: date, n: int) -> str:
    """The date n days after the company date, as YYYY-MM-DD."""
    return (today + timedelta(days=n)).isoformat()


def is_working_day(iso: str) -> bool:
    """Whether a date is a working day of the company: every day but Friday and Saturday."""
    return date.fromisoformat(str(iso)[:10]).weekday() not in DAYS_OFF


def w_ago(today: date, n: int) -> str:
    """The n-th working day strictly before the company date, as YYYY-MM-DD. n is 1 or more."""
    if n < 1:
        raise ValueError("n counts from 1: the first working day before the company date")
    day = today
    while n:
        day -= timedelta(days=1)
        if day.weekday() not in DAYS_OFF:
            n -= 1
    return day.isoformat()


def add_months(iso: str, n: int) -> str:
    """The same day n months later (earlier with a negative n), or the last day of that month where it is shorter."""
    day = date.fromisoformat(str(iso)[:10])
    months = day.year * 12 + day.month - 1 + n
    year, month = months // 12, months % 12 + 1
    return date(year, month, min(day.day, calendar.monthrange(year, month)[1])).isoformat()


def at(today: date, days_ago: int, clock: str) -> str:
    """A time: the day days_ago before the company date (a negative number is a day ahead) at HH:MM. ISO, no zone."""
    hour, minute = clock.split(":")
    day = today - timedelta(days=days_ago)
    return datetime(day.year, day.month, day.day, int(hour), int(minute)).isoformat(timespec="minutes")


def ar_date(iso: str) -> str:
    """2026-11-27 or 2026-11-27T14:05 -> 27 نوفمبر 2026, with no leading zero."""
    day = date.fromisoformat(str(iso)[:10])
    return f"{day.day} {MONTHS[day.month - 1]} {day.year}"


def ar_time(iso: str) -> str:
    """2026-11-29T10:20 -> 29 نوفمبر 2026 الساعة 10:20."""
    return f"{ar_date(iso)} الساعة {str(iso)[11:16]}"


def days_between(first: str, second: str) -> int:
    """Calendar days from the first date to the second."""
    return (date.fromisoformat(str(second)[:10]) - date.fromisoformat(str(first)[:10])).days


def counted(n: int, noun: str, after_preposition: bool = False) -> str:
    """A number with its noun in the right form: يوم واحد, يومان, 3 أيام, 18 يومًا, 100 يوم, 105 أيام, 113 يومًا.

    noun is a key of COUNTED_FORMS. After a preposition two days are يومين. Above 100 the last two digits decide, and
    101 and 102 are written with the singular: 101 يوم.
    """
    one, two, two_after, few, many, plain = COUNTED_FORMS[noun]
    if n == 1:
        return one
    if n == 2:
        return two_after if after_preposition else two
    last = n % 100
    return f"{n:,} " + (few if 3 <= last <= 10 else many if last >= 11 else plain)


def riyals(amount, halalas: bool | None = None) -> str:
    """A sum in ريال: 12,500 ريال, or 1,196.50 ريال where it has halalas. halalas=True always writes the two decimals,
    as the finance and service systems do: 1,196.00 ريال."""
    value = Decimal(str(amount)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if halalas is None:
        halalas = value != value.to_integral_value()
    return f"{value:,.2f} ريال" if halalas else f"{value.quantize(Decimal('1'), rounding=ROUND_HALF_UP):,} ريال"
