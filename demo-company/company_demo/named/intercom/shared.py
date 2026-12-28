"""What the parts of the Intercom door share: a refusal, the teammate of a call, times, text as HTML, card numbers."""

from __future__ import annotations

import html as _html
import re
from datetime import datetime, timedelta, timezone

from ...systems.support_shared import has_passed, mask_cards
from ..door import Call, DoorError

API = "2.19"                 # the version of the product's public API whose layouts the answers follow
DEFAULT_USER = "EMP-3384"    # the teammate the door acts as when the address names none
DEPARTMENT = "DEP-21"        # customer service: its employees are the teammates of the workspace
_TAG = re.compile(r"<[A-Za-z/!][^<>]*>")   # a tag starts with a letter, / or ! : "stock < 5 and price > 3" has none
_LINE = re.compile(r"(?i)<br\s*/?>")
# Where a block begins or ends, what stands on either side is kept apart: a cell, an item, a paragraph without its
# closing tag. Without that, two words or two numbers would run together into one.
_BLOCKS = ("p|div|li|ul|ol|h[1-6]|table|thead|tbody|tfoot|tr|td|th|blockquote|pre|hr|dl|dt|dd|section|article|"
           "header|footer")
_BREAK = re.compile(rf"(?i)</?(?:{_BLOCKS})\b[^<>]*>")


def refuse(code: str, message: str, reason: str | None = None) -> DoorError:
    """A refusal in the product's error layout: raise what this gives.

    code is one of the product's error codes. message is ours. request_id is null: the product gives a random
    one, and nothing here is random.
    """
    return DoorError({"type": "error.list", "request_id": None, "errors": [{"code": code, "message": message}]},
                     reason or message)


def teammates(store) -> dict:
    """The teammates of the workspace: the employees of customer service, by employee key."""
    return {key: person for key, person in store.data["rg_employees"].items()
            if person.get("department_id") == DEPARTMENT}


def acting(call: Call) -> str:
    """The employee key of the teammate a call acts as. Anyone who is not a teammate is refused."""
    user = call.option("user") or DEFAULT_USER
    if user not in teammates(call.store):
        raise refuse("unauthorized",
                     f"{user} is not a teammate of this workspace. The address names the teammate as ?user=EMP-..., "
                     f"an employee of the company's customer service. Without it the door acts as {DEFAULT_USER}.")
    return user


def unix(moment) -> int | None:
    """A time of the company (2026-11-30T08:30, or a date alone) as Unix seconds, read as UTC. None stays None."""
    if not moment:
        return None
    text = str(moment)
    parsed = datetime.fromisoformat(text if len(text) > 10 else f"{text}T00:00:00")
    return int(parsed.replace(tzinfo=timezone.utc).timestamp())


def moment(seconds: int) -> str:
    """Unix seconds as the company writes a time: to the minute, and with seconds only when there are some."""
    at = datetime(1970, 1, 1, tzinfo=timezone.utc) + timedelta(seconds=seconds)  # no limit of the operating system
    return at.strftime("%Y-%m-%dT%H:%M" if at.second == 0 else "%Y-%m-%dT%H:%M:%S")


def stamp(latest, today) -> str:
    """The time a door writes on a record. The company keeps no clock, so the time is worked out, never read.

    It is the minute after the latest moment at which something happened on the record, or the start of the
    company's date when that is later. So what a door writes always comes last on its record, and two calls on
    one record never share a minute. latest is a time of the company, or nothing when the record holds none.
    """
    start = f"{str(today)[:10]}T00:00"
    if not latest:
        return start
    return max(start, moment((unix(latest) // 60 + 1) * 60))


def still_ahead(time, today) -> bool:
    """Whether a time held on a record has not passed, by the company's own rule SV-3: it keeps no clock, a time on
    the company's date has not passed and one on an earlier date has."""
    return bool(time) and not has_passed(str(time), str(today))


def card_endings(*texts) -> list[str]:
    """The last four digits of every run that the company's rule EM-6 takes for a card number, in these texts."""
    return [ending for text in texts if text for ending in mask_cards(str(text))[1]]


def masked(text):
    """A customer's text as the company's own read gives it: a card number cut down to its last four digits (EM-6)."""
    return None if text is None else mask_cards(str(text))[0]


def as_html(text) -> str | None:
    """Plain text of the company as the product gives a body: one <p> per paragraph. None stays None."""
    if text is None:
        return None
    parts = [part.strip() for part in re.split(r"\n\s*\n", str(text)) if part.strip()]
    return "".join(f"<p>{_html.escape(part, quote=False).replace(chr(10), '<br>')}</p>" for part in parts)


def spaced(body) -> str | None:
    """A body with a space in place of every tag: the second form in which a card number is looked for (EM-6).

    The stored text has the tags taken off, so a number between two tags stands right against the words beside it,
    and the company's pattern, which wants a number to stand alone, would not see it there.
    """
    if body is None:
        return None
    text = _html.unescape(_TAG.sub(" ", _BREAK.sub("\n\n", _LINE.sub("\n", str(body)))))
    return "\n".join(" ".join(line.split()) for line in text.split("\n"))  # one space: the pattern allows no more


def as_text(body) -> str:
    """The plain text of a body given as HTML or as plain text: tags taken off, paragraphs and lines kept apart.

    A < that no tag follows is text and stays: only what starts like a tag is taken off.
    """
    text = _BREAK.sub("\n\n", _LINE.sub("\n", str(body or "")))
    text = _html.unescape(_TAG.sub("", text))
    lines = [" ".join(line.split()) for line in text.split("\n")]
    out: list[str] = []
    for line in lines:
        if line:
            out.append(line)
        elif out and out[-1] != "":
            out.append("")
    return "\n".join(out).strip().replace("\n\n\n", "\n\n")
