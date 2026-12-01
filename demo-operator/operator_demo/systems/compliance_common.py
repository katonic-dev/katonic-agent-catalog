"""Helpers the four parts of the compliance system share: plain words, counts of days, percentages and proposals."""

from __future__ import annotations

from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from ..seed_common import days_between, long_date

DRAFT_NOTE = "A saved draft is not part of this read: drafts_on_file only counts them."


def flat(text: str) -> str:
    return " ".join(str(text).strip().lower().replace("_", " ").split())


def clean_proposal(value, choices):
    """A proposal may arrive as the agent wrote it in its reply: with the word Proposal in front, or a full stop at the end."""
    if not isinstance(value, str):
        return value
    text = value.strip()
    if text.lower().startswith("proposal:"):
        text = text[len("proposal:"):].strip()
    text = text.rstrip(".").strip()
    for choice in choices:
        if flat(choice) == flat(text):
            return choice
    return text


def words(text: str) -> list[str]:
    return [w for w in "".join(c.lower() if c.isalnum() or c == "-" else " " for c in text).split() if w]


def days_from(today: date, iso: str) -> int:
    """Calendar days from the operator date to a date: negative when the date is before the operator date."""
    return days_between(today.isoformat(), iso[:10])


def days_words(n: int) -> str:
    if n == 0:
        return "on the operator date"
    if n > 0:
        return f"{n} day{'s' if n != 1 else ''} after the operator date"
    return f"{-n} day{'s' if n != -1 else ''} before the operator date"


def dated(today: date, iso: str) -> dict:
    """A date written out, with the days from the operator date as a figure and in words."""
    n = days_from(today, iso)
    return {"date": iso[:10], "written_out": long_date(iso), "days_from_the_operator_date": n,
            "sentence": f"{long_date(iso)}, {days_words(n)}."}


def percent(part: int, whole: int) -> str:
    """A percentage with two decimals, a half rounded up: 3,887 of 4,180 is 92.99."""
    if not whole:
        return ""
    return str((Decimal(part) * 100 / Decimal(whole)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def one_decimal(value: float) -> str:
    return str(Decimal(str(value)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def n_of(n: int, noun: str, plural: str | None = None) -> str:
    return f"{n:,} {noun if n == 1 else (plural or noun + 's')}"
