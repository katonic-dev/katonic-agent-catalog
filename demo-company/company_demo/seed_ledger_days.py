"""The days the ledger's records are placed on: the working days of a month and of its close, the working days before the
company date, the month whose close is open, the last month closed, and the days of the intercompany journals.

The journals, the bank statements and the closes are placed on such a day, or on the company date, so a case keeps its answer
on every company date: a statement is of a working day, a journal is approved on one, a lock date is the last day of a
month, and none of them is dated after the company date. scenarios/ledger-readme.md names the journals with a date on a day
off.
"""

from __future__ import annotations

from datetime import date, timedelta

from .seed_common import is_working_day


def month_back(today: date, k: int) -> str:
    """The month k months before the company date's month, as YYYY-MM."""
    y, m = today.year, today.month - k
    while m < 1:
        m += 12
        y -= 1
    return f"{y:04d}-{m:02d}"


def month_before(period: str, k: int = 1) -> str:
    """The month k months before a month."""
    return month_back(date(int(period[:4]), int(period[5:7]), 1), k)


def next_month(period: str) -> str:
    y, m = int(period[:4]), int(period[5:7]) + 1
    return f"{y + (m > 12):04d}-{(m - 1) % 12 + 1:02d}"


def last_day(period: str) -> date:
    return date.fromisoformat(next_month(period) + "-01") - timedelta(days=1)


def working_day_of(period: str, wd: str) -> str:
    """The date of WD-2, WD-1, WD0 (counted back from the month's last working day) or WD1 to WD5 (the next month's first
    working days), as YYYY-MM-DD."""
    k = int(wd[2:])
    day = last_day(period)
    if k <= 0:
        while not is_working_day(day):
            day -= timedelta(days=1)
        while k < 0:
            day -= timedelta(days=1)
            if is_working_day(day):
                k += 1
        return day.isoformat()
    while k > 0:
        day += timedelta(days=1)
        if is_working_day(day):
            k -= 1
    return day.isoformat()


def window_of(period: str) -> tuple[str, str]:
    """The close window of a month: from its WD-2 to the close day, WD5 of the next month."""
    return working_day_of(period, "WD-2"), working_day_of(period, "WD5")


def period_whose_window_holds(today: date) -> str:
    """The month whose close window holds the day, or the company's month when none does."""
    this = today.isoformat()[:7]
    prev = month_back(today, 1)
    start, end = window_of(prev)
    if start <= today.isoformat() <= end:
        return prev
    return this


def last_month_closed(today: date) -> str:
    """The last month whose close day has passed: the month before the one whose close is open."""
    return month_before(period_whose_window_holds(today))


def last_working_day(today: date) -> date:
    """The company date, or the working day before it when it is not a working day."""
    while not is_working_day(today):
        today -= timedelta(days=1)
    return today


def working_days_back(today: date, n: int) -> date:
    """The working day n working days before the day."""
    while n > 0:
        today -= timedelta(days=1)
        if is_working_day(today):
            n -= 1
    return today


def ago(today: date, day) -> int:
    """How many days before the company date a day is. The day is a date or YYYY-MM-DD."""
    return (today - (date.fromisoformat(day) if isinstance(day, str) else day)).days


def intercompany_days(today: date) -> dict:
    """The days, as YYYY-MM-DD, of the intercompany journals and of the bank lines of their settlements, each counted from
    the month end of the balance it explains. The other side of last month's settlement and charge comes on the first and
    the second working day after the month end, or on the company date when that day has not come. A journal posted on a company
    date that is not a working day is entered and approved on the last working day before it.

    The bank cases stand on the last two statement days alone. So in the first days of a month the settlement leaves the
    bank two working days earlier, and it reaches the other account on the company date, with no statement yet."""
    one, two, three, four, six = (month_back(today, k) for k in (1, 2, 3, 4, 6))
    now = today.isoformat()
    paid = working_day_of(one, "WD0")
    if paid > working_days_back(today, 3).isoformat():
        paid = working_day_of(one, "WD-2")
    received = working_day_of(one, "WD1")
    if received > working_days_back(today, 2).isoformat():
        received = now
    return {
        "JE-8131": paid, "JE-8132": received,
        "JE-8133": working_day_of(one, "WD-1"), "JE-8134": min(working_day_of(one, "WD2"), now),
        "JE-8135": working_day_of(two, "WD4"), "JE-8136": working_day_of(two, "WD15"),
        "JE-8137": working_day_of(two, "WD0"), "JE-8138": working_day_of(two, "WD1"),
        "JE-8139": working_day_of(three, "WD6"), "JE-8140": working_day_of(three, "WD15"),
        "JE-8141": working_day_of(three, "WD0"), "BSL-8261": working_day_of(three, "WD2"),
        "JE-8142": working_day_of(three, "WD3"),
        "JE-8143": working_day_of(four, "WD-3"), "the note on JE-8143": working_day_of(four, "WD-1"),
        "JE-8145": working_day_of(six, "WD0"),
    }


def month_end_case(today: date) -> str:
    """The month whose last working day the bank case of a month end stands on: the last month closed, or the month before it
    in the few days when a cheque of the cases that follow was issued on or before that day."""
    closed = last_month_closed(today)
    if working_days_back(today, 10).isoformat() <= working_day_of(closed, "WD0"):
        return month_before(closed)
    return closed
