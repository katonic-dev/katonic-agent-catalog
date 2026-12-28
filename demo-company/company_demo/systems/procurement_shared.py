"""Small pieces the parts of the procurement system share: amounts in cents, a percent to one decimal and a score to two
decimals (both rounded half up), a search that matches any word, a list answer with its sentence, the first proposal
that applies, and the pieces of the payables and ledger parts that apply here as well."""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal
from typing import Annotated

from pydantic import AfterValidator

from ..seed_common import days_between, long_date, long_time, minutes_between, usd
from .ledger_shared import amt, c, money, money_c, percent
from .payables_shared import (blank_or_hyphen, clean_proposal, flat, join, masked, measure, plural, read_date, shows_nothing,
                              standings_sentence, words)

LIMIT_SENTENCE = "Every percentage is worked out in exact decimals, so a value exactly on a limit falls the way the rule says."


def seen(value: str) -> str:
    """A text of a draft that a reader must see something of: spaces, control characters and fillers alone are refused."""
    if shows_nothing(value):
        raise ValueError("a text that shows something is needed here, not a blank. Nothing was saved.")
    return value


# A text a draft cannot go without (a hyphen counts as one), and the draft's author, where an empty text means the agent.
NeededText = Annotated[str, AfterValidator(seen)]
Author = Annotated[str, AfterValidator(lambda value: seen(value) if value else "agent")]


def dec(x) -> Decimal:
    return Decimal(str(x if x is not None else 0))


def cents_of(quantity, unit_price) -> int:
    """quantity times unit price, in whole cents, rounded half up."""
    return c(dec(quantity) * dec(unit_price))


def two(x) -> float:
    """A score to two decimals, rounded half up."""
    return float(dec(x).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def pct_c(part_cents: int, whole_cents: int) -> float | None:
    """part over whole, in percent to one decimal, rounded half up. None when the whole is zero."""
    return percent(part_cents, whole_cents)


def pct_words(p) -> str:
    return "cannot be told" if p is None else f"{p:.1f}%"


def any_word(query, *texts) -> bool:
    """A search matches any word of the query in the texts. An empty query matches everything."""
    wanted = set(words(query))
    if not wanted:
        return True
    have = set(words(" ".join(str(t or "") for t in texts)))
    return bool(wanted & have)


def found(items: list, what: str, kind: str, **extra) -> dict:
    return {"count": len(items), "items": items, **extra,
            "sentence": (f"Looked for: {what}. Found {len(items)}." if items else
                         f"Looked for: {what}. The procurement system holds no {kind} that matches.")}


def looked_for(query=None, **filters) -> str:
    parts = [f"{k.replace('_', ' ')} {v}" for k, v in filters.items() if v]
    if query and words(query):
        parts.append(f"any of the words {', '.join(sorted(set(words(query))))}")
    return "; ".join(parts) or "everything"


def received_only(record: dict, draft_sets: dict) -> dict:
    """A record as received: the saved drafts left out, only their count given."""
    return masked({**{k: v for k, v in record.items() if k not in draft_sets},
                   "drafts_on_file": {label: len(record.get(field, [])) for field, label in draft_sets.items()}})


def first_that_applies(marks: list[str], order: list[tuple[tuple, str]], otherwise: str) -> str:
    """The proposal of the first group of marks that is among the marks, else the last one."""
    for group, proposal in order:
        if any(m in marks for m in group):
            return proposal
    return otherwise


def drafts_listing(items: list, ident: str, what: str) -> dict:
    return {"count": len(items), "items": items, "id": ident,
            "sentence": f"{plural(len(items), what)} saved on {ident}." if items else f"No {what} is saved on {ident}."}


def upper(ident) -> str:
    return str(ident or "").strip().upper()


__all__ = ["LIMIT_SENTENCE", "dec", "cents_of", "two", "pct_c", "pct_words", "any_word", "found", "looked_for",
           "received_only", "first_that_applies", "drafts_listing", "upper", "amt", "c", "money", "money_c", "percent",
           "clean_proposal", "flat", "join", "measure", "plural", "read_date", "standings_sentence", "words", "days_between",
           "long_date", "long_time", "minutes_between", "usd", "NeededText",
           "Author", "blank_or_hyphen"]


def months_before(iso: str, months: int) -> str:
    """The same day of the month, the given number of months earlier (the last day of a shorter month)."""
    from datetime import date
    day = date.fromisoformat(iso[:10])
    total = day.year * 12 + (day.month - 1) - months
    y, m = divmod(total, 12)
    m += 1
    last = [31, 29 if y % 4 == 0 and (y % 100 or y % 400 == 0) else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][m - 1]
    return date(y, m, min(day.day, last)).isoformat()


def first_upper(text: str) -> str:
    return text[:1].upper() + text[1:] if text else text
