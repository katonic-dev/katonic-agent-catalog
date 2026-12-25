"""Small pieces every system shares: a record as received without its drafts, a choice as an agent writes it, and a
list written out in Chinese. Also the form of a body whose text is read without the spaces around it, and the one
exception to it: a text of paragraphs keeps the full-width indent of its first paragraph."""

from __future__ import annotations

import unicodedata
from typing import Any

from pydantic import ConfigDict, WrapValidator, model_validator

from ..common import ForgivingModel

INDENT = "\u3000"   # the full-width space that opens a Chinese paragraph, two of them as a rule
# Characters that show nothing although Unicode counts them as letters, symbols or marks: the fillers of the Korean
# script, the blank braille cell, the grapheme joiner and the variation selectors.
SHOWN_AS_NOTHING = frozenset("\u115f\u1160\u3164\uffa0\u2800\u034f") | {chr(n) for n in range(0xFE00, 0xFE10)}


def blank_character(ch: str) -> bool:
    """A space of any width, a line end, a control character or a character of no width."""
    return unicodedata.category(ch) in ("Zs", "Zl", "Zp", "Cc", "Cf")


def is_blank(text: str) -> bool:
    """Whether a text shows nothing at all."""
    return all(blank_character(ch) or ch in SHOWN_AS_NOTHING for ch in text)


class TrimmedModel(ForgivingModel):
    # A text that shows nothing, such as spaces or characters of no width, is read as an empty value, so a required
    # field that holds only such a text is refused. Text that cannot be written out, such as half an emoji, is refused
    # as well.
    model_config = ConfigDict(str_strip_whitespace=True)

    @model_validator(mode="before")
    @classmethod
    def _read_unseen_text_as_empty(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        return {name: "" if isinstance(value, str) and is_blank(value) else value for name, value in data.items()}


def _keep_the_indent(value: Any, handler) -> Any:
    """The text as the field reads it, with the full-width spaces that stood right before its first word put back."""
    text = handler(value)
    if not (isinstance(value, str) and isinstance(text, str) and text):
        return text
    before = value[:value.find(text)] if text in value else ""
    return INDENT * (len(before) - len(before.rstrip(INDENT))) + text


# Added to a text of paragraphs: a summary, a corrected version or a reply. A name, an id or a quotation goes without it.
KEEPS_INDENT = WrapValidator(_keep_the_indent)


def received_only(record: dict, draft_sets: dict) -> dict:
    """A record as received: the saved drafts left out, and only their count given."""
    return {**{k: v for k, v in record.items() if k not in draft_sets},
            "drafts_on_file": {label: len(record.get(field, [])) for field, label in draft_sets.items()}}


def as_held(record: dict, draft_sets: dict) -> dict:
    """A record as held: the saved drafts left out, and no count of them."""
    return {k: v for k, v in record.items() if k not in draft_sets}


def clean_choice(value, choices):
    """A mark or a proposal as the agent wrote it: with 提议： or Proposal: in front, a full stop at the end, or with
    spaces. A value that differs from a choice only in these is read as that choice; anything else is left as sent, for
    the check of the body to refuse."""
    if not isinstance(value, str):
        return value
    text = value.strip()
    for head in ("提议：", "提议:", "proposal:", "Proposal:"):
        if text.startswith(head):
            text = text[len(head):].strip()
    text = text.rstrip("。.").strip()
    bare = "".join(text.split()).replace(":", "：")
    for choice in choices:
        if "".join(choice.split()) == bare:
            return choice
    return text


def joined(items) -> str:
    """A list written out: 甲、乙和丙."""
    items = [str(x) for x in items]
    if not items:
        return "无"
    return items[0] if len(items) == 1 else "、".join(items[:-1]) + "和" + items[-1]
