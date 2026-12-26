"""Small pieces the access and inpatient systems share: words, proposals as an agent writes them, a record as received
without its drafts, figures to one decimal place, lists written out, and the body of a save whose words can be read."""

from __future__ import annotations

import unicodedata
from decimal import ROUND_HALF_UP, Decimal

from pydantic import field_validator

from ..common import ForgivingModel

FILLERS = "\u115f\u1160\u2800\u3164\uffa0"  # Hangul fillers and the empty Braille cell: a letter or a sign that shows nothing
BLANK_ENDS = "\u200b\ufeff\u2060"  # with white space, all that is taken off the two ends of a name


def can_be_read(text: str) -> bool:
    """Whether a text has a character that shows: not only spaces, control or format characters, marks and fillers."""
    return any(unicodedata.category(c)[0] not in "ZCM" and c not in FILLERS for c in text)


def is_a_name(text: str) -> bool:
    """Whether a text has a letter that shows, as the name of a person has."""
    return any(c.isalpha() and c not in FILLERS for c in text)


def only_what_can_be_written(value):
    """The value as it came. A text, or a list of texts, that holds half of a surrogate pair is refused: it cannot be written
    in UTF-8, so no read could give it back."""
    texts = [x for x in (value if isinstance(value, list) else [value]) if isinstance(x, str)]
    if any("\ud800" <= c <= "\udfff" for x in texts for c in x):
        raise ValueError("the text holds a character that cannot be written.")
    return value


def as_sent(name: str) -> str:
    """A name as it was sent, less the white space, U+200B, U+FEFF and U+2060 at its two ends. Nothing inside it is changed."""
    while (less := name.strip().strip(BLANK_ENDS)) != name:
        name = less
    return name


class DraftModel(ForgivingModel):
    """The body of a save, or a row of it: a required text that shows nothing is refused, a draft whose author shows
    nothing is the agent's, and an author's name is kept by as_sent. A text that may be left empty is kept as sent. A text
    with a character that cannot be written is refused in every field."""

    @field_validator("*", mode="before")
    @classmethod
    def _characters_that_can_be_written(cls, value):
        try:
            return only_what_can_be_written(value)
        except ValueError as problem:
            raise ValueError(f"{problem} Nothing was saved.") from None

    @field_validator("*")
    @classmethod
    def _words_that_can_be_read(cls, value, info):
        if not isinstance(value, str):
            return value
        if info.field_name == "drafted_by":
            return as_sent(value) if can_be_read(value) else "agent"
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
