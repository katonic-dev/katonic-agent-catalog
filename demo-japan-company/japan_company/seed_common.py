"""Helpers every seed file uses: dates built from the company date, the way the company writes a date, a time and a
sum, the fiscal year, and the counts between dates.

The company has a pinned date and no clock. A date in the data is a day counted back from the company date (or ahead
of it), written out. Nothing in the data counts time from the day it is read or names a day of the week: no record says
昨日, 先週, 3日前 or 月曜日.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal

# The first day of the era a date written with an era name counts from, and its name.
ERA_START, ERA_NAME = date(2019, 5, 1), "令和"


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


def jp_date(iso: str) -> str:
    """2026-11-27 or 2026-11-27T14:05 -> 2026年11月27日: the western year, no leading zeros, no era name."""
    day = date.fromisoformat(str(iso)[:10])
    return f"{day.year}年{day.month}月{day.day}日"


def jp_time(iso: str) -> str:
    """2026-11-27T14:05 -> 2026年11月27日 14:05."""
    return f"{jp_date(iso)} {str(iso)[11:16]}"


def jp_month_day(iso: str) -> str:
    """2026-11-27 -> 11月27日, a date as a customer writes it in a message."""
    day = date.fromisoformat(str(iso)[:10])
    return f"{day.month}月{day.day}日"


def era_date(iso: str) -> str:
    """2026-11-27 -> 令和8年11月27日, a date written with an era name (its first year is 元年). The company dates its
    own documents in the western year; this form is for a record that writes a date the other way."""
    day = date.fromisoformat(str(iso)[:10])
    if day < ERA_START:
        raise ValueError(f"{iso} is before the era this writes")
    year = day.year - ERA_START.year + 1
    return f"{ERA_NAME}{'元' if year == 1 else year}年{day.month}月{day.day}日"


def fiscal_year(iso: str) -> int:
    """The fiscal year a date falls in. It starts on 1 April and is named by the year it starts in."""
    day = date.fromisoformat(str(iso)[:10])
    return day.year if day.month >= 4 else day.year - 1


def jp_fiscal_year(iso: str) -> str:
    """2026-11-27 -> 2026年度; 2027-02-10 -> 2026年度."""
    return f"{fiscal_year(iso)}年度"


def days_between(first: str, second: str) -> int:
    """Calendar days from the first date to the second."""
    return (date.fromisoformat(str(second)[:10]) - date.fromisoformat(str(first)[:10])).days


def yen(amount) -> str:
    """A sum in 円 as the company writes it: 1,280,000円. Whole yen, no decimals."""
    value = Decimal(str(amount)).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return f"{value:,.0f}円"
