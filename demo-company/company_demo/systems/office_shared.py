"""Pieces the three parts of the office system share: people named from the register, the words of a text held to a
quote, the dates and figures a text holds read out as values, and the refusal of a draft that does not hold to its record.

The office system reads and numbers. It finds the dates, amounts and numbers written in a line and gives each with its
value, so that code can compare them; it never says what a line means, which is the agents' reading."""

from __future__ import annotations

import re
import unicodedata
from datetime import date
from decimal import Decimal

from fastapi import HTTPException

from ..seed_common import MONTHS, long_date
from ..seed_office_common import ARABIC_MONTHS, FULL_MONTHS
from ..seed_registry import employee_of
from .payables_shared import clean_proposal, join, plural
from .procurement_shared import drafts_listing

NOTHING_SAVED = "Nothing was saved."


def upper(x) -> str:
    return str(x or "").strip().upper()


def person(d: dict, ident) -> dict:
    """{"employee_id": "EMP-3033", "name": "Fergus Wainhouse", "title": "warehouse manager"} from the register."""
    ident = upper(ident)
    e = employee_of(d, ident)
    if not e:
        return {"employee_id": ident, "name": None, "title": None}
    return {"employee_id": ident, "name": e["name"], "title": e["title"]}


def named(d: dict, ident) -> str:
    """EMP-3033 Fergus Wainhouse, warehouse manager."""
    p = person(d, ident)
    return f"{p['employee_id']} {p['name']}, {p['title']}" if p["name"] else f"{p['employee_id']} (not in the register)"


def not_held(kind: str, ident: str, hint: str) -> HTTPException:
    return HTTPException(404, f"No {kind} with id {ident} is held by the office system. {hint}")


def refuse(ident: str, faults: list[str]) -> HTTPException:
    """422 with every fault of a draft named, and nothing saved."""
    return HTTPException(422, f"The draft does not hold to {ident}: " + " ".join(f"{i}. {f.rstrip('.')}." for i, f in
                                                                              enumerate(faults, 1)) + f" {NOTHING_SAVED}")


# ---------------------------------------------------------------- the words of a text, held to a quote
_MARKS = ".,;:!?\"'()[]،؛؟…-"
_ARABIC_MARKS = re.compile("[ً-ْٰـ]")  # the short vowels and the stretching mark


def normal(text) -> str:
    """A text compared by its words: the case, curly quotes, Arabic short vowels, runs of spaces and the marks at either
    end set aside."""
    t = unicodedata.normalize("NFC", str(text or ""))
    t = t.replace("‘", "'").replace("’", "'").replace("“", '"').replace("”", '"')
    t = _ARABIC_MARKS.sub("", t)
    t = " ".join(t.casefold().split())
    return t.strip(_MARKS + " ")


def holds(text, quote) -> bool:
    """True when the quote stands in the text, word for word, compared as normal() compares."""
    q = normal(quote)
    return bool(q) and q in normal(text)


# ---------------------------------------------------------------- dates and figures read out of a text
_MONTH_NO = {**{m.lower(): i + 1 for i, m in enumerate(MONTHS)}, **{m.lower(): i + 1 for i, m in enumerate(FULL_MONTHS)},
             **{m: i + 1 for i, m in enumerate(ARABIC_MONTHS)}}
_MONTH_WORDS = "|".join(sorted((re.escape(k) for k in _MONTH_NO), key=len, reverse=True))
DATE_RE = re.compile(rf"(?<![\w-])(\d{{1,2}}) ({_MONTH_WORDS})(?: (\d{{4}}))?(?![\w])", re.IGNORECASE)
AMOUNT_RE = re.compile(r"\bUSD (\d{1,3}(?:,\d{3})*(?:\.\d{2})?|\d+(?:\.\d{2})?)")
TIME_RE = re.compile(r"(?<![\w.,])(\d{1,2}):(\d{2})(?![\d])")
NUMBER_RE = re.compile(r"(?<![\w.,-])(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d+))?(?![\w])")


def _resolve(day: int, month: int, year: int | None, from_day: date | None) -> str | None:
    """A date written with no year is the first such day on or after from_day (the day of the meeting)."""
    try:
        if year:
            return date(year, month, day).isoformat()
        if from_day is None:
            return None
        found = date(from_day.year, month, day)
        if found < from_day:
            found = date(from_day.year + 1, month, day)
        return found.isoformat()
    except ValueError:
        return None


def dates_in(text, from_day: date | None = None) -> list[dict]:
    """Every date written in a text, in order, each with its words and its value as YYYY-MM-DD."""
    out = []
    for m in DATE_RE.finditer(str(text or "")):
        month = _MONTH_NO.get(m.group(2).lower(), _MONTH_NO.get(m.group(2)))
        value = _resolve(int(m.group(1)), month, int(m.group(3)) if m.group(3) else None, from_day)
        if value:
            out.append({"kind": "date", "text": m.group(0), "value": value})
    return out


def figures_in(text, from_day: date | None = None) -> list[dict]:
    """Every date, amount, clock time and number written in a text, in the order they stand, each with its words and its
    value: a date as YYYY-MM-DD, an amount as a decimal text with its currency, a number as a number. A number inside a
    date, an amount or a clock time is not given again."""
    text = str(text or "")
    found: list[tuple[int, int, dict]] = []
    taken: list[tuple[int, int]] = []

    def free(a: int, b: int) -> bool:
        return all(b <= x or a >= y for x, y in taken)

    for m in DATE_RE.finditer(text):
        month = _MONTH_NO.get(m.group(2).lower(), _MONTH_NO.get(m.group(2)))
        value = _resolve(int(m.group(1)), month, int(m.group(3)) if m.group(3) else None, from_day)
        if value:
            found.append((m.start(), m.end(), {"kind": "date", "text": m.group(0), "value": value}))
            taken.append((m.start(), m.end()))
    for m in AMOUNT_RE.finditer(text):
        if free(m.start(), m.end()):
            value = Decimal(m.group(1).replace(",", "")).quantize(Decimal("0.01"))
            found.append((m.start(), m.end(), {"kind": "amount", "text": m.group(0), "currency": "USD",
                                               "value": f"{value}"}))
            taken.append((m.start(), m.end()))
    for m in TIME_RE.finditer(text):
        if free(m.start(), m.end()):
            found.append((m.start(), m.end(), {"kind": "time", "text": m.group(0), "value": m.group(0)}))
            taken.append((m.start(), m.end()))
    for m in NUMBER_RE.finditer(text):
        if free(m.start(), m.end()):
            whole = m.group(1).replace(",", "")
            value = float(f"{whole}.{m.group(2)}") if m.group(2) else int(whole)
            found.append((m.start(), m.end(), {"kind": "number", "text": m.group(0), "value": value}))
            taken.append((m.start(), m.end()))
    return [f for _, _, f in sorted(found, key=lambda x: x[0])]


def amount_of(text) -> Decimal | None:
    m = AMOUNT_RE.search(str(text or ""))
    return Decimal(m.group(1).replace(",", "")) if m else None


def usd_text(amount: Decimal) -> str:
    return f"USD {amount:,.2f}"


def sentences_of(text) -> list[str]:
    """A text split into its sentences: a full stop, a question mark or an exclamation mark, then a space."""
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", str(text or "").strip()) if s.strip()]


__all__ = ["NOTHING_SAVED", "upper", "person", "named", "not_held", "refuse", "normal", "holds", "dates_in",
           "figures_in", "amount_of", "usd_text", "sentences_of", "clean_proposal", "join", "plural", "drafts_listing",
           "long_date"]
