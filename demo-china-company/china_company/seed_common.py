"""Helpers every seed file uses: dates built from the company date, the way the company writes a date and a sum, and
the counts between dates.

The company has a pinned date and no clock. A date in the data is a day counted back from the company date (or ahead
of it), written out. Nothing in the data counts time from the day it is read or names a day of the week: no record says
昨天, 上周, 三天前 or 星期一.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal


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


def cn_date(iso: str) -> str:
    """2026-11-27 or 2026-11-27T14:05 -> 2026年11月27日."""
    day = date.fromisoformat(str(iso)[:10])
    return f"{day.year}年{day.month}月{day.day}日"


def cn_time(iso: str) -> str:
    """2026-11-27T14:05 -> 2026年11月27日 14:05."""
    return f"{cn_date(iso)} {str(iso)[11:16]}"


def season_of(iso: str) -> str:
    """The season of a date by its month, winter from December: 冬."""
    return "冬春夏秋"[int(str(iso)[5:7]) % 12 // 3]


def days_between(first: str, second: str) -> int:
    """Calendar days from the first date to the second."""
    return (date.fromisoformat(str(second)[:10]) - date.fromisoformat(str(first)[:10])).days


def yuan(amount) -> str:
    """A sum of 人民币 as the company writes it: 1,280,000.00元."""
    value = Decimal(str(amount)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return f"{value:,.2f}元"
