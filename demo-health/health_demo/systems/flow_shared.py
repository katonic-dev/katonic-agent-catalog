"""Small pieces the access and inpatient systems share: words, proposals as an agent writes them, a record as received
without its drafts, figures to one decimal place, lists written out, and the body of a save whose words can be read."""

from __future__ import annotations

import unicodedata
from decimal import ROUND_HALF_UP, Decimal

from pydantic import field_validator

from ..common import ForgivingModel

FILLERS = "\u115f\u1160\u2800\u3164\uffa0"  # Hangul fillers and the empty Braille cell: a letter or a sign that shows nothing
JOINERS = "\u200c\u200d"
SELECTORS = frozenset(map(chr, (0x34f, 0x17b4, 0x17b5, *range(0x180b, 0x1810), *range(0xfe00, 0xfe10), *range(0xe0100, 0xe01f0))))


def can_be_read(text: str) -> bool:
    """Whether a text has a character that shows: not only spaces, control or format characters, marks and fillers."""
    return any(unicodedata.category(c)[0] not in "ZCM" and c not in FILLERS for c in text)


def is_a_name(text: str) -> bool:
    """Whether a text has a letter that shows, as the name of a person has."""
    return any(c.isalpha() and c not in FILLERS for c in text)


def _shapes(before: str, c: str, after: str) -> bool:
    """Whether a joiner or a selector, which shows nothing itself, changes how the character beside it is drawn: a joiner
    after an Indic virama, between Arabic letters or between two signs, a selector after a CJK character or a sign."""
    if c in JOINERS:
        return bool(unicodedata.combining(before) == 9
                    or unicodedata.bidirectional(before) in ("AL", "NSM") and unicodedata.bidirectional(after or " ") == "AL"
                    or (unicodedata.category(before) in ("So", "Sk") or before in SELECTORS)
                    and unicodedata.category(after or " ") == "So")
    return unicodedata.category(before) == "So" or unicodedata.name(before, "").startswith("CJK")


def as_shown(text: str) -> str:
    """A name as a reader sees it: no character that shows nothing at its ends or inside it, and one plain space for each
    gap. An accent stays with its letter, and a joiner or selector stays where it changes how a character is drawn."""
    seen = "".join(" " if c in FILLERS or c.isspace() else c for c in text
                   if c.isspace() or c in JOINERS or unicodedata.category(c) not in ("Cc", "Cf"))
    out = ""
    for n, c in enumerate(seen):
        before = out[-1:] or " "
        if c in JOINERS or c in SELECTORS:
            if not _shapes(before, c, seen[n + 1:n + 2]):
                continue
        elif before == " " and unicodedata.category(c)[0] == "M":  # an accent with no letter under it
            continue
        out += c
    return " ".join(out.split())


class DraftModel(ForgivingModel):
    """The body of a save, or a row of it: a required text that shows nothing is refused, a draft whose author shows
    nothing is the agent's, and an author is kept as a reader sees the name. A text that may be left empty is kept as sent."""

    @field_validator("*")
    @classmethod
    def _words_that_can_be_read(cls, value, info):
        if not isinstance(value, str):
            return value
        if info.field_name == "drafted_by":
            return as_shown(value) if can_be_read(value) else "agent"
        if can_be_read(value):
            return value
        if cls.model_fields[info.field_name].is_required():
            raise ValueError("the text is blank. Nothing was saved.")
        return value


def flat(text) -> str:
    return " ".join(str(text or "").strip().lower().replace("_", " ").replace("-", " ").split())


def words(text) -> list[str]:
    return [w for w in "".join(c.lower() if c.isalnum() or c == "-" else " " for c in str(text or "")).split() if w]


def join(items) -> str:
    items = [str(x) for x in items]
    if not items:
        return "none"
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def plural(n: int, one: str, many: str | None = None) -> str:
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


def received_only(record: dict, draft_sets: dict) -> dict:
    """A record as received: the saved drafts left out, and only their count given."""
    return {**{k: v for k, v in record.items() if k not in draft_sets},
            "drafts_on_file": {label: len(record.get(field, [])) for field, label in draft_sets.items()}}


def one_place(value) -> float:
    """A figure to one decimal place, a half rounded up."""
    return float(Decimal(str(value)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def percent(part: int, whole: int) -> float | None:
    if not whole:
        return None
    return one_place(Decimal(part) * 100 / Decimal(whole))
