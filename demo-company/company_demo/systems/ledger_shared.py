"""Small pieces the parts of the ledger and receivables systems share: amounts in cents, a percent to one decimal rounded
half up, a month read from an agent's words, a list answer with its sentence, and the pieces of the payables parts that
apply here as well (words, a proposal as an agent writes it, a rule measured, a date read)."""

from __future__ import annotations

from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from fastapi import HTTPException

from ..seed_common import long_date, long_time, usd
from .payables_shared import clean_proposal, ending, flat, join, masked, measure, plural, read_date, words

MONTH_WORDS = ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec")
FULL_MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
               "November", "December")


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
    raw = raw.strip()
    period = None
    if len(raw) >= 7 and raw[4] == "-" and raw[:4].isdigit() and raw[5:7].isdigit():
        period = raw[:7]
    else:
        parts = raw.replace(",", " ").split()
        if len(parts) >= 2 and parts[0][:3].lower() in MONTH_WORDS and parts[-1].isdigit():
            period = f"{int(parts[-1]):04d}-{MONTH_WORDS.index(parts[0][:3].lower()) + 1:02d}"
    if period is None or not (1 <= int(period[5:7]) <= 12):
        raise HTTPException(422, f"{text!r} cannot be read as a month. Send October 2026, Oct 2026, 2026-10, today, a "
                                 "hyphen or nothing. Nothing was saved.")
    return period, f"Read {month_label(period)} from {text!r}."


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


__all__ = ["c", "amt", "money", "money_c", "one_decimal", "percent", "pct_text", "signed_money", "month_label", "read_month",
           "found", "looked_for", "drafts_listing", "first_mark", "clean_proposal", "ending", "flat", "join", "masked",
           "measure", "plural", "read_date", "words", "long_date", "long_time", "usd", "FULL_MONTHS"]
