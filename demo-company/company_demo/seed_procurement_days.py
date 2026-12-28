"""The days procurement's records are placed on where a check reads a whole month or quarter: a day of the last complete
quarter (the scorecards), of the company's month (the price checks) or of a month before it (the spend lines and the savings
claims), and the ids of arrivals.

Each of these days is written as it falls on 30 Nov 2026 and is placed by its month or quarter, never as a plain count of
days, so a case keeps its answer on every company date."""

from __future__ import annotations

from datetime import date, timedelta

from .seed_common import add_working_days, is_working_day
from .seed_ledger_days import last_day, month_back

DESIGN_DATE = date(2026, 11, 30)     # the company date the days are written for
QUARTER_END = date(2026, 9, 30)      # the end of its last complete quarter
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November",
          "December")


def in_last_quarter(today: date, days: int) -> int:
    """The days before the company date of a record written so many days before 30 Nov 2026, placed as far from the end of the
    last complete quarter as the written day is from 30 Sep 2026."""
    end = date(today.year, 3 * ((today.month - 1) // 3) + 1, 1) - timedelta(days=1)
    return (today - end).days + days - (DESIGN_DATE - QUARTER_END).days


def in_month(today: date, back: int, day: int) -> str:
    """The day of the month so many months before the company's month, or that month's last day when it is shorter."""
    month = month_back(today, back)
    return f"{month}-{min(day, last_day(month).day):02d}"


def in_this_month(today: date, day: int) -> int:
    """The days before the company date of a day of the company's month, the company date itself when the day has not come."""
    return max(today.day - day, 0)


def month_name(today: date, back: int) -> str:
    return MONTHS[int(month_back(today, back)[5:7]) - 1]


def gas_term(today: date) -> tuple[str, str, str]:
    """The first start, the term start and the term end of CTR-8601. The end is counted out from its notice date, 40 working
    days before it: the 60th day after the company date, or the working day before that day when it is not one."""
    notice = today + timedelta(days=60)
    while not is_working_day(notice):
        notice -= timedelta(days=1)
    end = add_working_days(notice.isoformat(), 40)
    after = date.fromisoformat(end) + timedelta(days=1)
    return in_month(after, 48, after.day), in_month(after, 12, after.day), end


def arrival_id(prefix: str, hundred: int):
    """The id of an arrival by its counter. A number ending in 99 is passed over: those ids stand for records not held."""
    return lambda k: f"{prefix}-{k + (k - hundred) // 99}"
