"""Small pieces the parts of the people system share: dates counted in months, weeks and working days, the payroll month of
a day, the facts the people system holds beside the register, the holder of a position, the grade table, a rule measured,
a row model for a draft, and the words of an answer."""

from __future__ import annotations

from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction
from typing import Annotated

from fastapi import HTTPException
from pydantic import AfterValidator, Field, create_model, field_validator

from ..common import ForgivingModel
from ..seed_common import add_working_days, is_working_day, long_date, long_time, working_days_after
from ..seed_registry import employee_of, named, position_of
from .payables_shared import Author, clean_proposal, join, measure, plural, shows_nothing, words
from .payables_shared import read_date as date_read
from .receivables_shared import add_months

FULL_MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
               "November", "December")
YEARS = (2000, 2100)  # the years a date or a month is read in


# ------------------------------------------------------------------ dates
def odd_digits(text: str) -> bool:
    """True when a text holds a digit other than 0 to 9, such as a raised 2."""
    return any(ch.isdigit() and not ch.isascii() for ch in text)


def read_date(value, today: date) -> tuple[str, str]:
    """A date as an agent writes it, in the years 2000 to 2100. Returns the date as YYYY-MM-DD and a sentence naming what was
    read. Anything else is refused with 422 and a sentence."""
    text = str(value or "").strip()
    iso, read = date_read(text, today) if not odd_digits(text) else ("", "")
    if not iso or not YEARS[0] <= int(iso[:4]) <= YEARS[1]:
        raise HTTPException(422, f"{text!r} cannot be read as a date. Send 2026-12-01, 1 Dec 2026, today, a hyphen or "
                                 f"nothing, in the years {YEARS[0]} to {YEARS[1]}. Nothing was saved.")
    return iso, read


def day_after(iso: str, n: int = 1) -> str:
    return (date.fromisoformat(iso[:10]) + timedelta(days=n)).isoformat()


def years_before(iso: str, n: int) -> str:
    """The same day of the month n years before; 28 Feb for a 29 Feb the earlier year does not have."""
    day = date.fromisoformat(iso[:10])
    try:
        return day.replace(year=day.year - n).isoformat()
    except ValueError:  # 29 Feb
        return day.replace(year=day.year - n, day=28).isoformat()


def weeks_after(iso: str, weeks: int) -> str:
    return day_after(iso, 7 * weeks)


def probation_end(start: str, months: int) -> str:
    """The day before the same day of the month that many months after the start."""
    return day_after(add_months(start, months), -1)


def working_days_before(iso: str, n: int) -> str:
    """The date n working days before the date given (the date itself left out)."""
    day = date.fromisoformat(iso[:10])
    while n > 0:
        day -= timedelta(days=1)
        if is_working_day(day):
            n -= 1
    return day.isoformat()


def next_working_day_after(iso: str) -> str:
    return add_working_days(iso, 1)


def last_working_day_on_or_before(iso: str) -> str:
    day = date.fromisoformat(iso[:10])
    while not is_working_day(day):
        day -= timedelta(days=1)
    return day.isoformat()


def wd(first: str, second: str) -> int:
    """Working days after the first date up to and including the second (public holidays of Meridia left out)."""
    return working_days_after(first, second)


def days_late(n: int) -> str:
    """'2 working days late', or in words when only days that are not worked lie between."""
    return f"{plural(n, 'working day')} late" if n else "late, with no working day since"


def days_past(n: int, what: str) -> str:
    """'2 working days after the last day', or in words when only days that are not worked lie between."""
    return f"{plural(n, 'working day')} after {what}" if n else f"after {what}, with no working day between"


def working_days_in(first: str, last: str) -> list[str]:
    """The working days from the first date to the last, both counted."""
    out, day, end = [], date.fromisoformat(first[:10]), date.fromisoformat(last[:10])
    while day <= end:
        if is_working_day(day):
            out.append(day.isoformat())
        day += timedelta(days=1)
    return out


def holidays_in(first: str, last: str) -> list[str]:
    from ..seed_common import MERIDIA_HOLIDAYS
    out, day, end = [], date.fromisoformat(first[:10]), date.fromisoformat(last[:10])
    while day <= end:
        if (day.month, day.day) in MERIDIA_HOLIDAYS and day.weekday() < 5:
            out.append(f"{MERIDIA_HOLIDAYS[(day.month, day.day)]}, {long_date(day.isoformat())}")
        day += timedelta(days=1)
    return out


def month_label(period: str) -> str:
    return f"{FULL_MONTHS[int(period[5:7]) - 1]} {period[:4]}"


def cut_off_of(d: dict, period: str) -> dict:
    """The cut-off and pay day of a payroll month (YYYY-MM): from the payroll calendar when the payroll system holds it,
    otherwise by its rule (18:00 on the 20th, or on the working day before when the 20th is not a working day; pay day the
    last working day)."""
    held = d.get("py_payroll_calendar", {}).get(period) or next(
        (x for x in d.get("py_payroll_calendar", {}).values() if isinstance(x, dict) and x.get("period") == period), None)
    if held and held.get("cut_off"):
        return {"period": period, "cut_off": held["cut_off"], "pay_day": held.get("pay_day"), "source": "the payroll calendar"}
    y, m = int(period[:4]), int(period[5:7])
    cut = last_working_day_on_or_before(date(y, m, 20).isoformat())
    nxt = date(y + (m == 12), m % 12 + 1, 1)
    pay = last_working_day_on_or_before((nxt - timedelta(days=1)).isoformat())
    return {"period": period, "cut_off": f"{cut}T18:00", "pay_day": pay, "source": "the payroll calendar's rule"}


def payroll_month_of(d: dict, day: str) -> dict:
    """The payroll month a day falls in: its own month when the day is on or before that month's cut-off date, else the
    next month."""
    period = day[:7]
    cut = cut_off_of(d, period)
    if day[:10] > cut["cut_off"][:10]:
        y, m = int(period[:4]), int(period[5:7])
        period = f"{y + (m == 12)}-{m % 12 + 1:02d}"
        cut = cut_off_of(d, period)
    return cut


# ------------------------------------------------------------------ amounts
def cents(x) -> int:
    return int((Decimal(str(x or 0)) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def money(x) -> str:
    return f"USD {float(x or 0):,.2f}"


def whole(x) -> str:
    """50000.0 -> '50,000'."""
    return f"{float(x):,.0f}"


def one_decimal(x) -> float:
    return float(Decimal(str(x)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def frac_to_float(f: Fraction, places: str = "0.01") -> float:
    return float((Decimal(f.numerator) / Decimal(f.denominator)).quantize(Decimal(places), rounding=ROUND_HALF_UP))


def days_text(x: float) -> str:
    return f"{x:.1f}" if abs(x * 10 - round(x * 10)) < 1e-9 else f"{x:.2f}"


# ------------------------------------------------------------------ the people system's facts beside the register
def facts_of(d: dict, employee_id) -> dict:
    return d.get("pp_employee_facts", {}).get(f"EF-{str(employee_id or '').strip().upper()}", {})


def leaving_date_of(d: dict, employee_id) -> str | None:
    return facts_of(d, employee_id).get("leaving_date")


def has_left(d: dict, employee_id, on: str) -> bool:
    left = leaving_date_of(d, employee_id)
    return bool(left) and left < on


def grade_row(d: dict, grade) -> dict:
    return d.get("pp_grade_table", {}).get(str(grade or "").strip().upper(), {})


def position_facts(d: dict, position_id) -> dict:
    return d.get("pp_position_facts", {}).get(f"PF-{str(position_id or '').strip().upper()}", {})


def position_info(d: dict, position_id, today: str) -> dict | None:
    """The position as the register holds it, with its grade and cost centre (the holder's where the position has a
    holder), and the holder as of today: a holder whose leaving date has passed holds it no longer, and is its last
    holder."""
    pos = position_of(d, position_id)
    if pos is None:
        return None
    holder = employee_of(d, pos.get("employee_id")) if pos.get("employee_id") else None
    out = {**pos, "grade": pos.get("grade") or (holder or {}).get("grade"),
           "cost_centre_id": pos.get("cost_centre_id") or (holder or {}).get("cost_centre_id"),
           "holder_id": None, "last_holder_id": None, "holder_leaving_date": None, "holder_left_on": None,
           "holder_leave_category": None}
    if holder:
        left = leaving_date_of(d, holder["id"])
        if left and left < today:
            out["last_holder_id"], out["holder_left_on"] = holder["id"], left
        else:
            out["holder_id"], out["holder_leaving_date"] = holder["id"], left
            out["holder_leave_category"] = facts_of(d, holder["id"]).get("leave_category")
    return out


def who(d: dict, any_id) -> str:
    """'Hadley Marrish (EMP-3100), head of service operations', or the id alone when the register holds no name."""
    emp = employee_of(d, any_id)
    return f"{named(d, any_id)}, {emp['title']}" if emp else str(any_id)


def strip(record: dict, *hidden: str) -> dict:
    return {k: v for k, v in record.items() if k not in hidden}


def drafts_on_file(record: dict, field: str, label: str) -> dict:
    return {label: len(record.get(field, []))}


def first_that_applies(found: list[str], order: list[tuple[str, str]]) -> str:
    """order: (what applies, proposal); the last pair is the proposal when nothing before it applies."""
    for what, proposal in order:
        if what in found:
            return proposal
    return order[-1][1]


def not_held(kind: str, ident: str, hint: str = "") -> HTTPException:
    return HTTPException(404, f"No {kind} with id {ident}. The people system holds no {kind} with that id. {hint}".strip())


def _shown(value: str) -> str:
    if shows_nothing(value):
        raise ValueError("a text is needed here, not a blank. Nothing was saved and nothing was sent.")
    return value


ShownText = Annotated[str, AfterValidator(_shown)]  # a text a draft cannot go without


def row_model(name: str, first: str, first_desc: str, middle: str, last: str, last_desc: str, marks: tuple,
              last_choices: tuple | None = None):
    """A row of a draft table: a name that is never a hyphen, what the records show, a third cell, and the mark."""
    from typing import Literal

    mark_t = Literal[marks]  # type: ignore[valid-type]
    third_t = Literal[last_choices] if last_choices else str  # type: ignore[valid-type]

    def _mark(cls, value):
        return clean_proposal(value, marks)

    def _third(cls, value):
        return clean_proposal(value, last_choices) if last_choices else value

    validators = {"_mark_as_written": field_validator("mark", mode="before")(_mark)}
    if last_choices:
        validators["_third_as_written"] = field_validator(last, mode="before")(_third)
    return create_model(
        name, __base__=ForgivingModel, __validators__=validators,
        **{first: (ShownText, Field(..., min_length=1, description=first_desc)),
           middle: (ShownText, Field(..., min_length=1, description=(
               "What the records show, in one line, with figures and dates as the system gave them. Where nothing was "
               "found, say so in plain words."))),
           last: (third_t, Field(... if last_choices else "-", description=last_desc)),
           "mark": (mark_t, Field(..., description="One of: " + ", ".join(marks) + "."))})


def draft_model(name: str, row, proposals: tuple, rows_desc: str, extra: dict | None = None):
    def _proposal(cls, value):
        return clean_proposal(value, proposals)

    from typing import Literal
    fields = {"rows": (list[row], Field(..., min_length=1, description=rows_desc)),
              "proposal": (Literal[proposals], Field(..., description=(  # type: ignore[valid-type]
                  "Exactly one of: " + "; ".join(proposals) + ". Send the words without the word Proposal in front."))),
              "summary": (str, Field("", description="The few lines of summary. May be left empty.")),
              "drafted_by": (Author, Field("agent", description="Who wrote the draft. Free text."))}
    fields.update(extra or {})
    return create_model(name, __base__=ForgivingModel,
                        __validators__={"_proposal_as_written": field_validator("proposal", mode="before")(_proposal)},
                        **fields)


__all__ = ["ShownText", "add_months", "add_working_days", "cents", "clean_proposal", "cut_off_of", "day_after", "days_late",
           "days_past", "days_text",
           "draft_model", "drafts_on_file", "facts_of", "first_that_applies", "frac_to_float", "grade_row", "has_left",
           "holidays_in", "is_working_day", "join", "last_working_day_on_or_before", "leaving_date_of", "long_date",
           "long_time", "measure", "money", "month_label", "next_working_day_after", "not_held", "odd_digits", "one_decimal",
           "payroll_month_of", "plural", "position_facts", "position_info", "probation_end", "read_date", "row_model",
           "shows_nothing", "strip", "wd", "weeks_after", "who", "whole", "words", "working_days_before", "working_days_in",
           "years_before"]
