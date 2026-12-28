"""Small pieces the parts of the ledger and receivables systems share: amounts in cents, a percent to one decimal rounded
half up, a month read from an agent's words, the rows of a draft each sent once, a list answer with its sentence, and the pieces of the payables parts that
apply here as well (words, a proposal as an agent writes it, a rule measured, a date read)."""

from __future__ import annotations

import re
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from fastapi import HTTPException
from pydantic import AfterValidator

from ..seed_common import long_date, long_time, usd
from .payables_shared import (Author, NeededText, clean_proposal, ending, flat, join, masked, measure, plural, read_date,
                              without_time, words)

MONTH_WORDS = ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec")
FULL_MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
               "November", "December")
YEARS = (2000, 2100)  # the years a month or a quarter is read in


def c(x) -> int:
    """An amount in whole cents."""
    return int((Decimal(str(x or 0)) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def amt(cents: int) -> float:
    return float(Decimal(cents) / 100)


def money(x) -> str:
    return usd(float(x or 0.0))


def money_c(cents: int) -> str:
    return usd(amt(cents))


def one_decimal(numerator, denominator) -> float | None:
    """numerator over denominator, to one decimal, rounded half up (away from zero). None when the denominator is zero."""
    if not denominator:
        return None
    q = Decimal(str(numerator)) / Decimal(str(denominator))
    return float(q.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def percent(numerator, denominator) -> float | None:
    if not denominator:
        return None
    q = Decimal(str(numerator)) * 100 / Decimal(str(denominator))
    return float(q.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def pct_text(p) -> str:
    return "cannot be told" if p is None else f"{p:.1f}%"


def signed_money(cents: int) -> str:
    return ("+" if cents > 0 else "-" if cents < 0 else "") + money_c(abs(cents))[4:]


def month_label(period: str) -> str:
    return f"{FULL_MONTHS[int(period[5:7]) - 1]} {period[:4]}"


def month_in(text: str) -> str | None:
    """The month a text names, as YYYY-MM: 2026-10, a whole date with or without a time (2026-10-12, 2026-10-12T10:00),
    October 2026, October of 2026 or Oct 2026. None when it names none, or a year outside 2000 to 2100."""
    raw = " ".join(without_time(text.strip()).replace(",", " ").split()).lower()
    if m := re.fullmatch(r"([0-9]{4})-([0-9]{2})(?:-([0-9]{2}))?", raw):
        year, month, day = int(m[1]), int(m[2]), int(m[3] or 1)
    elif (m := re.fullmatch(r"([a-z]+)\.?(?: ([0-9]{1,2})| of)? ([0-9]{4})", raw)) and m[1][:3] in MONTH_WORDS:
        year, month, day = int(m[3]), MONTH_WORDS.index(m[1][:3]) + 1, int(m[2] or 1)
    else:
        return None
    try:
        return date(year, month, day).isoformat()[:7] if YEARS[0] <= year <= YEARS[1] else None
    except ValueError:
        return None


def read_month(value, today: date) -> tuple[str, str]:
    """A month as an agent writes it: empty, today or a hyphen is the company's month; October 2026, Oct 2026, 2026-10 and
    IC-2026-10 are read. Returns YYYY-MM and a sentence naming what was read. Anything else is refused with 422."""
    text = str(value or "").strip()
    if text.lower() in ("", "today", "-"):
        period = today.isoformat()[:7]
        return period, f"Read the company's current month, {month_label(period)}, from {text or 'an empty value'!r}."
    raw = text.upper()
    for prefix in ("IC-", "CLK-", "BUD-"):
        if raw.startswith(prefix):
            raw = raw[len(prefix):]
    period = month_in(raw)
    if period is None:
        raise HTTPException(422, f"{text!r} cannot be read as a month. Send October 2026, Oct 2026, 2026-10, today, a "
                                 "hyphen or nothing. Nothing was saved.")
    return period, f"Read {month_label(period)} from {text!r}."


def once(column: str, record: str | None = None):
    """A check on the rows of a draft: no two rows are about the same thing. Two names are the same when they differ only in
    case or spaces, or, with `record` (a pattern), when each names that one record. A personal data point has a row of its
    own beside the row it belongs to."""
    def name_of(row) -> tuple:
        text = " ".join(getattr(row, column).lower().split())
        ids = set(re.findall(record, text, re.IGNORECASE)) if record else set()
        return ids.pop() if len(ids) == 1 else text, row.mark == "personal data point"

    def check(rows: list) -> list:
        seen = set()
        for row in rows:
            name = name_of(row)
            if name in seen:
                raise ValueError(f"two rows are about {getattr(row, column).strip()!r}. Send one row for each. Nothing was saved")
            seen.add(name)
        return rows

    return AfterValidator(check)


def found(items: list, what: str, kind: str, system: str, **extra) -> dict:
    return {"count": len(items), "items": items, **extra,
            "sentence": (f"Looked for: {what}. Found {len(items)}." if items else
                         f"Looked for: {what}. The {system} system holds no {kind} that matches.")}


def looked_for(**filters) -> str:
    parts = [f"{k.replace('_', ' ')} {v}" for k, v in filters.items() if v]
    return "; ".join(parts) or "everything"


def drafts_listing(items: list, key: str, ident: str, what: str) -> dict:
    return {"count": len(items), "items": items, key: ident,
            "sentence": f"{plural(len(items), what)} saved on {ident}." if items else f"No {what} is saved on {ident}."}


def first_mark(marks: list[str], order: list[str]) -> str:
    for m in order:
        if m in marks:
            return m
    return order[-1]


__all__ = ["c", "amt", "money", "money_c", "one_decimal", "percent", "pct_text", "signed_money", "month_label", "month_in",
           "read_month", "YEARS", "once", "Author", "NeededText", "found", "looked_for", "drafts_listing", "first_mark", "clean_proposal", "ending", "flat", "join", "masked",
           "measure", "plural", "read_date", "words", "long_date", "long_time", "usd", "FULL_MONTHS"]
