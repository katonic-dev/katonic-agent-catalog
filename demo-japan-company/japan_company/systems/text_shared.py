"""Small pieces every system shares: a record as received without its drafts, a choice as an agent writes it, and a
list written out in Japanese."""

from __future__ import annotations


def received_only(record: dict, draft_sets: dict) -> dict:
    """A record as received: the saved drafts left out, and only their count given."""
    return {**{k: v for k, v in record.items() if k not in draft_sets},
            "drafts_on_file": {label: len(record.get(field, [])) for field, label in draft_sets.items()}}


def as_held(record: dict, draft_sets: dict) -> dict:
    """A record as held: the saved drafts left out, and no count of them."""
    return {k: v for k, v in record.items() if k not in draft_sets}


def clean_choice(value, choices):
    """A mark or a proposal as the agent wrote it: with 提案： or Proposal: in front, a full stop at the end, or with
    spaces. A value that differs from a choice only in these is read as that choice; anything else is left as sent, for
    the check of the body to refuse."""
    if not isinstance(value, str):
        return value
    text = value.strip()
    for head in ("提案：", "提案:", "proposal:", "Proposal:"):
        if text.startswith(head):
            text = text[len(head):].strip()
    text = text.rstrip("。.").strip()
    bare = "".join(text.split()).replace(":", "：")
    for choice in choices:
        if "".join(choice.split()) == bare:
            return choice
    return text


def joined(items) -> str:
    """A list written out: 甲、乙および丙. An empty list is なし."""
    items = [str(x) for x in items]
    if not items:
        return "なし"
    return items[0] if len(items) == 1 else "、".join(items[:-1]) + "および" + items[-1]
