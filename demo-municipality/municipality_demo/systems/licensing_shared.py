"""Small pieces every part of the licensing system uses: words, proposals as an agent writes them, and dates counted in
months the way the rules count them."""

from __future__ import annotations

from datetime import date
from decimal import ROUND_HALF_UP, Decimal


def flat(text) -> str:
    return " ".join(str(text or "").strip().lower().replace("_", " ").split())


def words(text) -> list[str]:
    return [w for w in "".join(c.lower() if c.isalnum() or c == "-" else " " for c in str(text or "")).split() if w]


def join(items) -> str:
    items = list(items)
    if not items:
        return "none"
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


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


def same_date_months_before(iso: str, months: int) -> str:
    """The same date the given number of months before (29 Feb falls back to 28 Feb). A date on or after it is inside."""
    day = date.fromisoformat(iso[:10])
    total = day.year * 12 + (day.month - 1) - months
    year, month = divmod(total, 12)
    month += 1
    for d in (day.day, 30, 29, 28):
        try:
            return date(year, month, d).isoformat()
        except ValueError:
            continue
    raise ValueError(iso)


def one_place(value) -> float:
    """A figure to one decimal place, a half rounded up."""
    return float(Decimal(str(value)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def diff(a, b) -> float:
    """a less b, to one decimal place, without the error of binary fractions."""
    return float((Decimal(str(a)) - Decimal(str(b))).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def fig(value) -> str:
    """A figure for a sentence: 3.0, 11.4, 1,200."""
    if isinstance(value, int) or (isinstance(value, float) and value.is_integer() and abs(value) >= 100):
        return f"{int(value):,}"
    return f"{value:.1f}"


def received_only(record: dict, draft_sets: dict) -> dict:
    """A record as received: the saved drafts left out, and only their count given."""
    return {**{k: v for k, v in record.items() if k not in draft_sets},
            "drafts_on_file": {label: len(record.get(field, [])) for field, label in draft_sets.items()}}


def holidays_between(first: str, last: str) -> list[str]:
    """The holidays of Meridia on a weekday after the first date, up to and including the last, written out."""
    from datetime import timedelta

    from ..seed_common import MERIDIA_HOLIDAYS, long_date
    out, day, end = [], date.fromisoformat(first[:10]), date.fromisoformat(last[:10])
    while day < end:
        day += timedelta(days=1)
        if (day.month, day.day) in MERIDIA_HOLIDAYS and day.weekday() < 5:
            out.append(f"{MERIDIA_HOLIDAYS[(day.month, day.day)]}, {long_date(day.isoformat())}")
    return out
