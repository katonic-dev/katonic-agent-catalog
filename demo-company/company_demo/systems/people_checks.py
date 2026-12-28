"""Small pieces the people system's later checks share: Training Compliance Check, Visa and Work Permit Expiry Watch,
Absence Pattern Review, Promotion Case Preparation, Reference Check Summary and Salary Benchmark Check.

A check of a period (a month, or a date to look forward or back from) reads every record of the period in one read, and
may be narrowed to one employee. A check of a record reads that record whole. Either way the system measures every rule
under added_by_the_company and gives the proposal its rules give; a save keeps a draft with who wrote it, a time and a
version number, and changes nothing else.
"""

from __future__ import annotations

from datetime import date, timedelta

from fastapi import HTTPException

from ..seed_common import long_date
from ..seed_registry import employee_of, named
from .people_shared import YEARS, add_months, not_held, odd_digits, read_date, who

MONTH_WORDS = ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec")
SHORT_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def month_words(period: str) -> str:
    """2026-12 -> Dec 2026."""
    return f"{SHORT_MONTHS[int(period[5:7]) - 1]} {period[:4]}"


def month_after(period: str) -> str:
    return add_months(period + "-01", 1)[:7]


def last_day_of(period: str) -> str:
    return (date.fromisoformat(month_after(period) + "-01") - timedelta(days=1)).isoformat()


def read_month(value, today: date, empty_means: str) -> tuple[str, str]:
    """A month as an agent writes it: Dec 2026, December 2026, 2026-12, or any date of the month (1 Dec 2026, 2026-12-01).
    Empty, today or a hyphen is the month empty_means names ("the month after the company's month"). Anything else,
    and a year outside 2000 to 2100, is refused with 422 and a sentence."""
    text = " ".join(str(value or "").replace(",", " ").split())
    if text.lower() in ("", "today", "-"):
        period = month_after(today.isoformat()[:7]) if empty_means == "next" else today.isoformat()[:7]
        what = "the month after the company's month" if empty_means == "next" else "the company's month"
        return period, f"Read {what}, {month_words(period)} (from {text or 'an empty value'!r})."
    parts = text.split()
    period = None
    if odd_digits(text):
        pass
    elif len(parts) == 2 and parts[0][:3].lower() in MONTH_WORDS and parts[1].isdigit() and len(parts[1]) == 4:
        period = f"{parts[1]}-{MONTH_WORDS.index(parts[0][:3].lower()) + 1:02d}"
    elif len(text) == 7 and text[4] == "-" and text[:4].isdigit() and text[5:].isdigit() and 1 <= int(text[5:]) <= 12:
        period = text
    else:
        try:
            period = read_date(text, today)[0][:7]
        except HTTPException:
            pass
    if period is None or not YEARS[0] <= int(period[:4]) <= YEARS[1]:
        raise HTTPException(422, f"{text!r} cannot be read as a month. Send Dec 2026, 2026-12, a date of the month, a "
                                 f"hyphen or nothing, in the years {YEARS[0]} to {YEARS[1]}. Nothing was checked or saved.")
    return period, f"Read the month of {month_words(period)} from {text!r}."


def read_day(value, today: date) -> tuple[str, str]:
    """A date, or the company date when empty, today or a hyphen. Returns the date and a sentence naming what was read."""
    text = str(value or "").strip()
    day, _ = read_date(text, today)
    if text.lower() in ("", "today", "-"):
        return day, f"Read the company date, {long_date(day)} (from {text or 'an empty value'!r})."
    return day, f"Read {long_date(day)} from {text!r}."


def employee_or_404(d: dict, employee_id) -> str | None:
    """The employee id as the register holds it, None when none was asked for; 404 when the register holds no such
    employee."""
    text = str(employee_id or "").strip().upper()
    if not text or text in ("-", "NULL", "NONE"):
        return None
    if employee_of(d, text) is None:
        raise not_held("employee", text, "Nothing else was looked up and nothing was saved.")
    return text


def person(d: dict, emp_id: str) -> dict:
    emp = employee_of(d, emp_id) or {}
    return {"employee": named(d, emp_id), "position_id": emp.get("position_id"), "title": emp.get("title"),
            "grade": emp.get("grade"), "entity_id": emp.get("entity_id"), "cost_centre_id": emp.get("cost_centre_id"),
            "line_manager": who(d, emp.get("manager_id")) if emp.get("manager_id") else None,
            "line_manager_id": emp.get("manager_id"), "start_date": emp.get("start_date")}


def first_of(found: list[str], order: list[tuple[str, str]], otherwise: str) -> str:
    """The proposal of the first standing in order that is found; otherwise the last proposal."""
    for standing, proposal in order:
        if standing in found:
            return proposal
    return otherwise


def period_drafts(d: dict, book: str, key: str) -> list:
    return d.get(book, {}).get(key, {}).get("drafts", [])


__all__ = ["employee_or_404", "first_of", "last_day_of", "month_after", "month_words", "period_drafts", "person",
           "read_day", "read_month"]
