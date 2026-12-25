"""What every change made by a named member of staff needs: the person looked up by employee id, the saved draft the
decision rests on, a decision taken once, a refusal in the company's words, and who did what on which day.

A change reads the facts again, makes every check, and only then writes. A refusal is 409: the reason with its figures,
the rule in brackets, and last that nothing was done. A record not held is 404. A body that cannot be read is 422.
"""

from __future__ import annotations

import copy
import re
import unicodedata
from contextlib import contextmanager
from datetime import date
from typing import Annotated, Any

from fastapi import HTTPException
from pydantic import BeforeValidator, Field

from ..common import Ctx, conflict, listing, not_found, reg
from ..seed_common import long_date
from ..seed_erp import line_of, person_of, plant_of, who, work_centre_of
from .checks import flat, plural

NOTHING = "Nothing was changed."
# Letters, symbols and combining marks that show as a blank; the last are the variation selectors.
BLANKS = frozenset("\u034f\u115f\u1160\u17b4\u17b5\u180b\u180c\u180d\u180f\u2800\u3164\uffa0").union(
    map(chr, range(0xFE00, 0xFE10)), map(chr, range(0xE0100, 0xE01F0)))


# ---------------------------------------------------------------- the fields of a body

def clean(text: Any) -> Any:
    """The text without blanks at either end: spaces, tabs, line ends, non-breaking and zero-width spaces, marks
    that show nothing. What is not text is given back as it came; nothing at all is an empty text."""
    if text is None:
        return ""
    if not isinstance(text, str):
        return text

    def blank(c: str) -> bool:
        return c in BLANKS or unicodedata.category(c) in ("Cc", "Cf", "Zs", "Zl", "Zp")

    first, last = 0, len(text)
    while first < last and blank(text[first]):
        first += 1
    while last > first and blank(text[last - 1]):
        last -= 1
    return text[first:last]


def _readable(value: Any) -> Any:
    """Text without blanks at the ends. Half of a character pair is refused: no answer could be written with it."""
    if isinstance(value, str) and any("\ud800" <= c <= "\udfff" for c in value):
        raise ValueError(f"the text holds a character that cannot be read. {NOTHING}")
    return clean(value)


def _staff_id(value: Any) -> Any:
    value = _readable(value)
    if not isinstance(value, str) or not value:
        raise ValueError(f"name the person by employee id, for example EMP-406; a blank names nobody. {NOTHING}")
    return value.upper()


def _written(value: Any) -> Any:
    value = _readable(value)
    if not isinstance(value, str) or not value:
        raise ValueError(f"write it out; a blank says nothing. {NOTHING}")
    return value


def _day(value: Any) -> Any:
    value = clean(value)
    problem = ValueError("give a day the calendar holds, from the year 2000 to 2099, as YYYY-MM-DD with no time. " + NOTHING)
    if not isinstance(value, str) or not re.fullmatch(r"20[0-9]{2}-[0-9]{2}-[0-9]{2}", value):
        raise problem
    try:
        return date.fromisoformat(value).isoformat()
    except ValueError:
        raise problem from None


def _version(value: Any) -> Any:
    if isinstance(value, bool):
        raise ValueError(f"give the version number of a saved draft. {NOTHING}")
    return value


StaffId = Annotated[str, BeforeValidator(_staff_id), Field(max_length=40)]  # who decides: never blank, in capitals
WrittenText = Annotated[str, BeforeValidator(_written), Field(max_length=2000)]  # words that must be there
OptionalText = Annotated[str, BeforeValidator(_readable), Field(max_length=2000)]  # words that may be left out: a blank is ""
Day = Annotated[str, BeforeValidator(_day)]  # YYYY-MM-DD, a day the calendar holds
DraftVersion = Annotated[int, Field(ge=1, le=1_000_000), BeforeValidator(_version)]


# ---------------------------------------------------------------- refusals

def refuse(reason: str, rule: str = "", end: str = NOTHING) -> HTTPException:
    """The refusal of a change, 409: the reason, the rule it rests on in brackets, and that nothing was done."""
    reason = reason.strip().rstrip(".")
    return conflict(f"{reason}{f' ({rule})' if rule else ''}. {end}")


def record_of(records: dict, any_id: str, kind: str, holder: str, end: str = NOTHING) -> dict:
    """The record with this id, or 404 with the id written out."""
    ident = clean(any_id).upper()
    if ident not in records:
        raise not_found(kind, ident, f"The {holder} holds no {kind} with that id. {end}")
    return records[ident]


# ---------------------------------------------------------------- who decides

def plant_at(d: dict, place_id: str | None, end: str = NOTHING) -> str:
    """The plant id of a work centre, a line or a plant. Refused when the ERP cannot tell the plant, so that a
    decision is never let through with the plant unchecked."""
    centre = work_centre_of(d, place_id)
    line = line_of(d, centre["line_id"] if centre else place_id)
    plant = plant_of(d, line["plant_id"] if line else place_id)
    if plant is None:
        raise refuse(f"The plant of {place_id or 'a place not recorded'} cannot be told, so who decides cannot be told",
                     "DR-1", end)
    return plant["id"]


def person_for(d: dict, emp_id: str, roles: str | tuple, plant: str | None = None, rule: str = "DR-1",
               end: str = NOTHING) -> dict:
    """The person who makes a decision, looked up in the ERP. Refused when the ERP does not hold the id, when the
    person has none of the roles, or when a plant is given and the person works at another."""
    roles = (roles,) if isinstance(roles, str) else tuple(roles)
    ident = clean(emp_id)
    person = person_of(d, ident) if isinstance(ident, str) else None
    if person is None:
        raise refuse(f"The ERP holds no person with id {ident.upper()}" if isinstance(ident, str) and ident
                     else "No person is named", rule, end)
    belongs = "the " + " or the ".join(roles)
    if flat(person["role"]) not in [flat(r) for r in roles]:
        raise refuse(f"{who(d, person['id'])} is {person['role']}, and this belongs to {belongs}"
                     f"{f' at {who(d, plant)}' if plant else ''}", rule, end)
    if plant and person["plant_id"] != plant:
        raise refuse(f"{who(d, person['id'])} works at {who(d, person['plant_id'])}, and this belongs to {belongs} at "
                     f"{who(d, plant)}", rule, end)
    return person


# ---------------------------------------------------------------- what it rests on

def saved_draft(record: dict, field: str, version: int, what: str, rule: str = "DR-3", end: str = NOTHING) -> dict:
    """The saved draft with this version. field is where the record keeps its drafts; what is the draft in words."""
    drafts = record.get(field) or []
    for draft in drafts:
        if draft["version"] == version:
            return draft
    has = f"{plural(len(drafts), 'version')} saved" if drafts else "none saved"
    raise refuse(f"{record['id']} has no {what} with version {version}, {has}. Save the {what} first", rule, end)


def still_true(record_id: str, draft: dict, proposal: str, what: str, rule: str = "DR-3", end: str = NOTHING) -> None:
    """Refused when the draft holds another proposal than the rules give on the facts read at the change."""
    if draft["proposal"] != proposal:
        raise refuse(f"Version {draft['version']} of the {what} of {record_id} says \"{draft['proposal']}\", and the "
                     f"rules give \"{proposal}\". Save the {what} again first", rule, end)


def once(d: dict, record: dict, field: str, what: str, rule: str = "DR-2", end: str = NOTHING) -> None:
    """Refused when the record already holds this decision. field is where it is kept; what is the decision in words,
    with its article: "a disposition"."""
    held = record.get(field)
    if held:
        by, on = (held.get("by"), held.get("on")) if isinstance(held, dict) else (None, None)
        raise refuse(f"{what[:1].upper()}{what[1:]} is already recorded on {record['id']}{f', by {who(d, by)}' if by else ''}"
                     f"{f' on {long_date(on)}' if on else ''}", rule, end)


# ---------------------------------------------------------------- the change itself

@contextmanager
def changing(ctx: Ctx):
    """The data, held for one change: the store is locked from the first check to the last write, then saved. Make
    every check before the first write: what was written before a refusal is not taken back."""
    with ctx.store.lock:
        yield ctx.store.data
        ctx.store.save()


def signed(ctx: Ctx, person: dict, **facts) -> dict:
    """The record of a decision: the facts, by whom (the employee id) and on which day (the company date)."""
    return {**copy.deepcopy(facts), "by": person["id"], "on": ctx.settings.plant_today.isoformat()}


def applied(param: str, record_id: str, label: str, record: Any, message: str, **more) -> dict:
    """The answer to a change that was made: the record's id under its parameter's name, what was written under label."""
    return {"applied": True, "kind": "change", param: record_id, label: copy.deepcopy(record), "message": message,
            **copy.deepcopy(more)}


# ---------------------------------------------------------------- the rules, one read for each system

def register_rules(app, ctx: Ctx, system: str, holder: str) -> None:
    def rules() -> list[dict]:
        return [r for r in ctx.store.data.get("decision_rules", {}).values() if system in r["systems"]]

    @reg(app, "get", "/decision-rules", f"get_{system}_decision_rules", f"Get the rules for changes in the {holder}",
         f"Read the rules a change in the {holder} is held to when a member of staff makes it, each with its id (DR and a "
         "number), title, words and the systems it belongs to: who may decide, that a decision is recorded once, and the "
         "conditions of each decision. It judges no record and changes nothing.")
    def get_decision_rules():
        items = rules()
        return listing(items, sentence=f"{plural(len(items), 'decision rule')} for the {holder}: "
                                       f"{', '.join(r['id'] for r in items)}.")
