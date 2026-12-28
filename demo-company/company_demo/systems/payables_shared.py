"""Small pieces the parts of the payables system share: words, a proposal or a mark as an agent writes it, a text that a
draft cannot go without, a record as received without its drafts and with account numbers cut to their last four digits, a
rule measured, a date read from an agent's words, and amounts written out."""

from __future__ import annotations

import re
import unicodedata
from datetime import date
from typing import Annotated

from fastapi import HTTPException
from pydantic import AfterValidator

from ..seed_common import long_date, long_time, usd

MONTHS = ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec")
MONTH_NAMES = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november",
               "december")
FILLERS = "\u115f\u1160\u2800\u3164\uffa0"  # characters that count as letters or symbols and are drawn as nothing
CLOCK = r"([01]?\d|2[0-3]):[0-5]\d(:[0-5]\d(\.\d+)?)?"
HALF_DAY = r"(0?[1-9]|1[0-2])(:[0-5]\d(:[0-5]\d)?)?\s*[ap]\.?m\b\.?"  # 8 am, 8:00 am, 8:00 p.m.
TIME = re.compile(rf"((?<=\d)T(([01]\d|2[0-3])([0-5]\d){{0,2}}|{CLOCK})|(\s*,\s*|\s+)(at\s+)?({HALF_DAY}|{CLOCK}))"
                  r"\s*(Z|UTC|GMT|[+-]([01]\d|2[0-3])(:?[0-5]\d)?)?$", re.ASCII | re.IGNORECASE)


def flat(text) -> str:
    return " ".join(str(text or "").strip().lower().replace("_", " ").replace("-", " ").split())


def words(text) -> list[str]:
    return [w for w in "".join(c.lower() if c.isalnum() or c == "-" else " " for c in str(text or "")).split() if w]


def join(items) -> str:
    items = [str(x) for x in items]
    if not items:
        return "none"
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def plural(n, one: str, many: str | None = None) -> str:
    return f"{n} {one if n == 1 else (many or one + 's')}"


def clean_proposal(value, choices):
    """A proposal or a mark may arrive as the agent wrote it in its reply: with the word Proposal in front, a full stop at the
    end, or in capitals."""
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


def shows_nothing(text) -> bool:
    """True for a text a reader sees nothing of: empty, or only spaces, control and format characters, fillers, and marks
    that stand on no letter."""
    return all(unicodedata.category(ch)[0] in "CZM" or ch in FILLERS for ch in str(text or ""))


def blank_or_hyphen(text) -> bool:
    """True for a text that shows nothing, or nothing but hyphens and dashes: no letter, no notice and no name."""
    return shows_nothing("".join(ch for ch in str(text or "") if unicodedata.category(ch) != "Pd"))


def names_nobody(text) -> bool:
    """True for a text that holds no letter a reader sees, so that it is the name of no person."""
    return not any(ch.isalpha() and ch not in FILLERS for ch in str(text or ""))


def without_time(text: str) -> str:
    """A date without the time that follows it: 08:00, T08, 8:00 am, with a comma or at before it, with Z, UTC, GMT or an
    offset after it. Text that is no time of the day stays."""
    return TIME.sub("", text).strip()


def month_number(word: str) -> int | None:
    """1 to 12 for a month's name or its short form (October, Oct, Oct., Sept); None for any other word."""
    word = word.lower().removesuffix(".")
    return next((i for i, name in enumerate(MONTH_NAMES, start=1) if word in (name, name[:3], "sept" if i == 9 else name)),
                None)


def needed(value: str) -> str:
    """A text a draft or a send cannot go without: a blank, or a hyphen alone, is refused."""
    if blank_or_hyphen(value):
        raise ValueError("a text is needed here, not a blank or a hyphen. Nothing was saved and nothing was sent.")
    return value


NeededText = Annotated[str, AfterValidator(needed)]
Author = Annotated[str, AfterValidator(lambda value: "agent" if shows_nothing(value) else value)]


def ending(number) -> str | None:
    digits = "".join(c for c in str(number or "") if c.isdigit())
    return digits[-4:] if digits else None


def masked(value):
    """A copy with every full account number replaced by its last four digits (account_number -> account_ending)."""
    if isinstance(value, dict):
        out = {}
        for k, v in value.items():
            if k == "account_number":
                out["account_ending"] = ending(v)
            else:
                out[k] = masked(v)
        return out
    if isinstance(value, list):
        return [masked(v) for v in value]
    return value


def received_only(record: dict, draft_sets: dict) -> dict:
    """A record as received: the saved drafts left out, only their count given, account numbers cut to four digits."""
    return masked({**{k: v for k, v in record.items() if k not in draft_sets},
                   "drafts_on_file": {label: len(record.get(field, [])) for field, label in draft_sets.items()}})


def measure(item, rule, standing, sentence, source, **facts) -> dict:
    return {"item": item, "rule": rule, "standing": standing, "sentence": sentence, "source": source, "facts": facts}


def standings_sentence(measures) -> str:
    by: dict = {}
    for m in measures:
        by.setdefault(m["standing"], []).append(m.get("item") or m["rule"])
    return "; ".join(f"{k.capitalize()}: {', '.join(v)}" for k, v in by.items()) + "."


def looked_for(found_words, **filters) -> str:
    parts = [f"{k.replace('_', ' ')} {v}" for k, v in filters.items() if v]
    if found_words:
        parts.append(f"any of the words {', '.join(sorted(found_words))}")
    return "; ".join(parts) or "everything"


def found(items: list, what: str, kind: str, **extra) -> dict:
    return {"count": len(items), "items": items, **extra,
            "sentence": (f"Looked for: {what}. Found {len(items)}." if items else
                         f"Looked for: {what}. The payables system holds no {kind} that matches.")}


def read_date(value, today: date) -> tuple[str, str]:
    """A date as an agent writes it: empty, today or a hyphen is the company date; 2026-12-01, 1 Dec 2026, 1 December 2026
    and PR-2026-12-01 are read, and a time of the day after the date is passed over. Returns the date as YYYY-MM-DD and a sentence naming
    what was read. Anything else is refused with 422 and a sentence."""
    text = str(value or "").strip()
    if text.lower() in ("", "today", "-"):
        iso = today.isoformat()
        return iso, f"Read the company's date, {long_date(iso)}, from {text or 'an empty value'!r}."
    raw = text.upper()[3:] if text.upper().startswith("PR-") else text
    raw = without_time(raw)
    try:
        iso = date.fromisoformat(raw).isoformat()
    except ValueError:
        try:
            day, month, year = raw.replace(",", " ").split()
            iso = date(int(year), MONTHS.index(month[:3].lower()) + 1, int(day)).isoformat()
        except (ValueError, OverflowError):
            raise HTTPException(422, f"{text!r} cannot be read as a date. Send 2026-12-01, 1 Dec 2026, today, a hyphen or "
                                     "nothing. Nothing was saved.")
    return iso, f"Read {long_date(iso)} from {text!r}."


def money(amount) -> str:
    return usd(float(amount or 0.0))


def r2(x) -> float:
    return round(float(x) + 0.0, 2)


__all__ = ["flat", "words", "join", "plural", "clean_proposal", "shows_nothing", "blank_or_hyphen", "names_nobody", "without_time",
           "month_number", "NeededText", "Author", "ending",
           "masked", "received_only", "measure", "standings_sentence", "looked_for", "found", "read_date",
           "money", "r2", "long_date", "long_time", "usd"]
