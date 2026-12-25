"""Small pieces every system shares: a record as received without its drafts, a choice as an agent writes it, and a
list written out in Chinese. Also the form of a body whose text is read without the spaces around it."""

from __future__ import annotations

from pydantic import ConfigDict

from ..common import ForgivingModel


class TrimmedModel(ForgivingModel):
    # Text of spaces alone is read as an empty value, so a required field that holds only spaces is refused. Text that
    # cannot be written out, such as half an emoji, is refused as well.
    model_config = ConfigDict(str_strip_whitespace=True)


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
