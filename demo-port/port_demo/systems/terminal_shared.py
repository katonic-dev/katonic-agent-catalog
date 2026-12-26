"""Small pieces the parts of the terminal share: words, proposals as an agent writes them, a record as received without its
drafts, a rule measured, times written out, lists written out, and the texts a draft may not leave blank."""

from __future__ import annotations

import unicodedata
from datetime import datetime

from pydantic import field_validator

from ..common import ForgivingModel
from ..seed_common import long_date, long_time

# signs that print as nothing though they are counted as letters or symbols: the Hangul fillers and the empty braille sign
PRINT_NOTHING = "\u115f\u1160\u3164\uffa0\u2800"


def flat(text) -> str:
    return " ".join(str(text or "").strip().lower().replace("_", " ").replace("-", " ").split())


def words(text) -> list[str]:
    return [w for w in "".join(c.lower() if c.isalnum() or c == "-" else " " for c in str(text or "")).split() if w]


def visible(text) -> str:
    """The characters of a text that a reader can see: no space, no control or zero-width sign, no filler."""
    return "".join(c for c in str(text or "") if unicodedata.category(c)[0] in "LNPS" and c not in PRINT_NOTHING)


def writable(value):
    """A text of a body, refused where it cannot be written as UTF-8, as half an emoji cannot: a record that held it could not
    be read again. Any other value passes as it is."""
    if isinstance(value, str) and any("\ud800" <= c <= "\udfff" for c in value):
        raise ValueError("this text holds half a character, such as half an emoji, and cannot be written")
    return value


class DraftModel(ForgivingModel):
    """The body of a saved draft, or one of its rows. A needed text with nothing to see in it is refused as an empty one is;
    a writer's name with nothing to see in it is read as none given. A text that cannot be written is refused."""

    @field_validator("*")
    @classmethod
    def _something_to_see(cls, value, info):
        if not isinstance(writable(value), str) or visible(value):
            return value
        if info.field_name == "drafted_by":
            return "agent"
        if cls.model_fields[info.field_name].is_required():
            raise ValueError("a text is needed: this one is blank")
        return value


def join(items) -> str:
    items = [str(x) for x in items]
    if not items:
        return "none"
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def plural(n, one: str, many: str | None = None) -> str:
    return f"{n:g} {one if n == 1 else (many or one + 's')}" if isinstance(n, float) else f"{n} {one if n == 1 else (many or one + 's')}"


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


def received_only(record: dict, draft_sets: dict) -> dict:
    """A record as received: the saved drafts left out, and only their count given."""
    return {**{k: v for k, v in record.items() if k not in draft_sets},
            "drafts_on_file": {label: len(record.get(field, [])) for field, label in draft_sets.items()}}


def measure(rule, standing, sentence, source, item=None, **facts) -> dict:
    out = {"rule": rule, "standing": standing, "sentence": sentence, "source": source, "facts": facts}
    if item is not None:
        out = {"item": item, **out}
    return out


def standings_sentence(measures) -> str:
    by: dict = {}
    for m in measures:
        by.setdefault(m["standing"], []).append(m.get("item") or m["rule"])
    return "; ".join(f"{k.capitalize()}: {', '.join(v)}" for k, v in by.items()) + "."


def hours(first: str, second: str) -> float:
    """Hours from the first time to the second, to one decimal place."""
    return round((datetime.fromisoformat(second) - datetime.fromisoformat(first)).total_seconds() / 3600, 1)


def n_text(value: float) -> str:
    """A figure as written: 72 rather than 72.0 for whole hours; one decimal otherwise."""
    return f"{value:g}" if float(value).is_integer() else f"{value:.1f}"


def window_text(start: str, end: str) -> str:
    """'1 Dec 2026 01:00 to 06:00' within one day, '30 Nov 2026 22:00 to 1 Dec 2026 01:00' across two."""
    if start[:10] == end[:10]:
        return f"{long_date(start)} {start[11:16]} to {end[11:16]}"
    return f"{long_date(start)} {start[11:16]} to {long_date(end)} {end[11:16]}"


def at_text(iso: str) -> str:
    return long_time(iso)


def metres(value: float) -> str:
    return f"{value:.1f} m"


def looked_for(found_words, **filters) -> str:
    parts = [f"{k.replace('_', ' ')} {v}" for k, v in filters.items() if v]
    if found_words:
        parts.append(f"any of the words {', '.join(sorted(found_words))}")
    return "; ".join(parts) or "everything"
