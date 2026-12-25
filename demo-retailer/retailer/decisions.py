"""What a change made in the name of a member of staff needs, whichever system it is in: the types of its fields, a
refusal in the company's words, the check that it rests on the latest saved draft, a day that can be so, working days,
the record of who did what and when, and the answer.

The company keeps no register of staff. A person is named in free text, and the description of an operation and the
rule behind it say which role decides. A change makes every check before its first write, inside "with st.lock:".
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Annotated

from fastapi import HTTPException
from pydantic import AfterValidator, BeforeValidator, Field

from .common import conflict
from .store import Store, now_iso
from .systems import MOST, is_date

NOTHING = "Nothing was changed."


# ---------------------------------------------------------------- the types of a body's fields
def _can_be_written(text: str) -> str:
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        raise ValueError(f"it holds half of a character, which no answer can carry. {NOTHING}") from None
    return text


def _not_a_yes_or_no(value):
    if isinstance(value, bool):  # true would pass as 1
        raise ValueError(f"it needs a number, not true or false. {NOTHING}")
    return value


# A name, or words that a change rests on, is Filled of retailer/systems/__init__.py. Every other text is Text.
Text = Annotated[str, AfterValidator(_can_be_written)]  # a text that may be empty: a note, a date, an id
# The limits stand before the validator: behind it, they do not reach the OpenAPI document in its own words.
DraftVersion = Annotated[int, Field(ge=1, le=MOST), BeforeValidator(_not_a_yes_or_no)]
Amount = Annotated[float, Field(allow_inf_nan=False, ge=0, le=MOST), BeforeValidator(_not_a_yes_or_no)]  # US dollars


# ---------------------------------------------------------------- refusals
def _in_full(why: str, then: str) -> str:
    why = why.strip()
    return f"{why if why.endswith('.') else why + '.'} {NOTHING} {then}".strip()


def refuse(why: str, then: str = "") -> HTTPException:
    """409, for a rule or the state of a record: the reason, that nothing was changed, then what to use first, if
    anything. A reason that rests on a rule names the document or the id of the rule and gives the figure."""
    return conflict(_in_full(why, then))


def does_not_fit(why: str, then: str = "") -> HTTPException:
    """422, for a body that does not fit the record: the same words in the same order."""
    return HTTPException(422, _in_full(why, then))


# ---------------------------------------------------------------- checks
def latest_draft(versions: list[dict], version: int, noun: str, record: str, save_with: str) -> dict:
    """The latest saved draft, when version is its number. A change is refused when no draft is saved, and when the
    person looked at a version that is not the latest. noun and record are words of the refusal, for example
    "assessment" and "return request RR-2611-01"; save_with is the operation that saves the draft."""
    if not versions:
        raise refuse(f"No {noun} is saved for {record}", f"Use {save_with} first.")
    latest = versions[-1]
    if version != latest["version"]:
        raise refuse(f"Version {version} is not the latest {noun} saved for {record}: the latest is version "
                     f"{latest['version']}", "Read the latest version, then send its number as draft_version.")
    return latest


def real_day(text: str, field: str) -> str:
    """The day as YYYY-MM-DD, or a refusal with 422 when it is written another way or does not exist."""
    if not is_date(text):
        raise does_not_fit(f"{field} {text} is not a date. Write it as YYYY-MM-DD")
    return text


def day_done(st: Store, text: str, field: str, not_before: str = "", what_was_then: str = "") -> str:
    """A day on which something was done: it exists, it is not after the retailer date, and it is not before
    not_before, a day of the record. what_was_then says what that day is, for example "the day the claim was sent"."""
    real_day(text, field)
    today = st.settings.retailer_today.isoformat()
    if text > today:
        raise does_not_fit(f"{field} {text} is after the retailer date, {today}")
    if not_before and text < not_before:
        raise does_not_fit(f"{field} {text} is before {not_before}, {what_was_then}")
    return text


def working_days_after(day: str, days: int) -> str:
    """The day that is so many working days after a day, which itself is not counted. Monday to Friday are working
    days: the company's records name no public holiday."""
    found = date.fromisoformat(day)
    while days > 0:
        found += timedelta(days=1)
        if found.weekday() < 5:
            days -= 1
    return found.isoformat()


def same_amount(given: float, worked_out: float) -> bool:
    """Whether an amount is the one worked out, to the cent. The record then keeps the amount worked out."""
    return abs(given - worked_out) < 0.005


# ---------------------------------------------------------------- the record and the answer
def who_and_when(st: Store, verb: str, person: str, **facts) -> dict:
    """The record of a step: who took it, on which retailer date, at what clock time, then its facts, such as the draft
    version, a reason and the note. verb "paid" gives paid_by, paid_on and paid_at. The company works by paid_on: the
    clock runs on another date whenever RETAILER_TODAY is set, so no rule compares paid_at with a day."""
    return {f"{verb}_by": person, f"{verb}_on": st.settings.retailer_today.isoformat(), f"{verb}_at": now_iso(), **facts}


def applied(status: str, **records) -> dict:
    """The answer of a change that was made: its status, then the records as they stand after it."""
    return {"applied": True, "kind": "change", "status": status, **records}
