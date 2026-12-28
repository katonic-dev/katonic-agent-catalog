"""What the parts of the HubSpot door share: who it acts as, the text of an answer and of a refusal, values as text.

A tool of the product answers with text. When it refuses, it answers with one text as well, which is not JSON: the
tool's own prefix, then what went wrong. For a call the API refused that is the status and the API's error body.

    Refused    what the API would answer instead of a result. The parts below the tools raise it: they know what is
               wrong and not which tool was called.
    refuse     turns it into the text of the tool, for the tool to raise.
    asking     does so for a whole block of a tool: with asking(call, "<the tool's prefix>"): ...
"""

from __future__ import annotations

import difflib
import json
import uuid
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from ..door import Call, DoorError
from ..salesforce.objects import DEFAULT_USER, is_employee
from ..salesforce.shared import shown

NEVER = "1970-01-01T00:00:00.000Z"  # the time of a record the company holds no date for, as the product writes 0
_START = datetime(1970, 1, 1, tzinfo=timezone.utc)

# The product's own error texts for a call without a scope, word for word: an agent of the product reads them.
_NO_SCOPE = ("This app hasn't been granted all required scopes to make this call. Read more about required scopes "
             "here: https://developers.hubspot.com/scopes.")
_ONE_OF = "One or more of the following scopes are required."
_SCOPES_PAGE = "https://developers.hubspot.com/scopes"


# ------------------------------------------------------------------ refusals
class Refused(Exception):
    """What the API would answer instead of a result. body has no correlationId: refuse puts in that of the call.

    ours: its message is a sentence of this door and not a text of the API. why: for the list of calls, what kind of
    refusal of a write it is.
    """

    def __init__(self, status: int, words: str, body: dict, reason: str):
        super().__init__(reason)
        self.status, self.words, self.body, self.reason = status, words, body, reason
        self.ours, self.why = False, ""


def api_refusal(status: int, words: str, category: str, message: str, reason: str, **more) -> Refused:
    body = {"status": "error", "message": message, **{k: v for k, v in more.items() if v}, "category": category}
    return Refused(status, words, body, reason)


def validation(message: str, errors: list | None = None, reason: str | None = None) -> Refused:
    """A call the API would not take. reason is for the list of calls, where message is not a plain sentence."""
    return api_refusal(400, "Bad Request", "VALIDATION_ERROR", message, reason or message, errors=errors)


def missing_scope(scopes) -> Refused:
    """The app has none of these scopes. With no scope to name, the answer has no list of them."""
    named = list(scopes)
    needs = f": it needs {' or '.join(named)}" if named else ""
    errors = [{"message": _ONE_OF, "context": {"requiredGranularScopes": named}}] if named else None
    return api_refusal(403, "Forbidden", "MISSING_SCOPES", _NO_SCOPE, f"The app has no scope for this call{needs}.",
                    errors=errors, links={"scopes": _SCOPES_PAGE})


def not_found(message: str) -> Refused:
    return api_refusal(404, "Not Found", "OBJECT_NOT_FOUND", message, message)


def correlation_id(call: Call) -> str:
    """An id in the form the product uses, made from the number this call gets in the list of calls."""
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"demo-company/hubspot/{call.store.calls_made + 1}"))


def refuse(call: Call, prefix: str, refused: Refused) -> DoorError:
    """The refusal of a tool whose call the API refused: raise what this gives. prefix is the tool's own."""
    body: dict = {}
    for name, value in refused.body.items():
        body[name] = value
        if name == "message":
            body["correlationId"] = correlation_id(call)
    line = json.dumps(body, ensure_ascii=False, separators=(",", ":"))
    return DoorError(f"{prefix}HubSpot API Error: {refused.status} {refused.words} - {line}", refused.reason)


def prefixed(call: Call, prefix: str) -> str:
    """The tool's own prefix with the arguments it names put in: "... for {objectType}: ". A long one is cut."""
    return prefix.format_map({name: shown(value) for name, value in call.args.items() if isinstance(value, str)})


@contextmanager
def asking(call: Call, prefix: str):
    """What a tool asks of the API: a Refused raised inside leaves it as the refusal of the tool."""
    try:
        yield
    except Refused as refused:
        raise refuse(call, prefixed(call, prefix), refused) from None


def as_sent(value) -> str:
    """A value of a call that need not be a text, as the caller wrote it: null, true, ["DEAL"]."""
    return shown(value if isinstance(value, str) else json.dumps(value, ensure_ascii=False))


def plain(call: Call, prefix: str, message: str) -> DoorError:
    """A refusal the tool words itself, before any call of the API: raise what this gives."""
    return DoorError(f"{prefix}{message}", message)


def close_to(name, names) -> str:
    """The names that are close in spelling, as a sentence with a space before it, or nothing."""
    by_low = {str(known).lower(): str(known) for known in names}
    close = difflib.get_close_matches(str(name).lower()[:80], list(by_low), 3, 0.6)
    return f" Close in spelling: {', '.join(by_low[low] for low in close)}." if close else ""


# ------------------------------------------------------------------ who the door acts as
def acting(call: Call) -> str:
    """The key of the employee the door acts as. Someone who is not an employee is refused, on every tool."""
    user = call.option("user") or DEFAULT_USER
    if not is_employee(call.store, user):
        sentence = (f"{shown(user)} is not a user of this account: the address names the user as ?user=EMP-..., one "
                    f"of the company's employees, and without it the door acts as {DEFAULT_USER}.")
        raise DoorError(sentence, sentence)
    return user


# ------------------------------------------------------------------ values as text
def answer(value) -> str:
    """A result as the product's tools write it: JSON with two spaces of indent, every letter as it is."""
    return json.dumps(value, ensure_ascii=False, indent=2)


def as_number(value) -> str:
    """The shortest plain decimal of a number, never with an exponent: 1500, 1500.5, 0.1."""
    exact = Decimal(str(value))
    if not exact.is_finite():
        raise ValueError(f"{value!r} is not a number that can be written out.")
    text = f"{exact:f}"
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


def _moment(value) -> datetime:
    """A day or a time of the company, or a datetime of the Salesforce door. No zone named: UTC."""
    if isinstance(value, date) and not isinstance(value, datetime):
        value = value.isoformat()
    at = value if isinstance(value, datetime) else datetime.fromisoformat(str(value))
    return at.replace(tzinfo=timezone.utc) if at.tzinfo is None else at.astimezone(timezone.utc)


def as_time(value) -> str:
    """A time as the product writes one. A day is its first second: 2026-11-30T00:00:00.000Z."""
    return f"{_moment(value).replace(tzinfo=None).isoformat(timespec='milliseconds')}Z"


def as_millis(value) -> int:
    """The same time as milliseconds since the start of 1970."""
    return (_moment(value) - _START) // timedelta(milliseconds=1)


def as_day(value) -> str:
    """The day of a date or a time: 2026-11-30."""
    return _moment(value).date().isoformat()
