"""What every change needs: the body, the member of staff and the role, the saved draft, one decision a record, a date, a refusal.

A system calls these inside `with st.lock:`, before it writes anything. Each one returns, or refuses and leaves the data as
it was. What only one system checks stands in that system.
"""

from __future__ import annotations

import re
import unicodedata
from datetime import date

from fastapi import HTTPException
from pydantic import Field, model_validator

from ..common import Ctx, ForgivingModel, listing, reg
from ..seed_common import long_date

NOTHING = "Nothing was changed."
NOTE = Field(None, description="A short note kept with the record. May be left out.")
UNSEEN_LETTERS = "\u115f\u1160\u3164\uffa0"  # blanks of the Korean script, which Unicode counts as letters
NO_PERSON = {"a", "an", "the", "ai", "agent", "agents", "assistant", "bot", "i"}  # a name made of these words alone names nobody


class ChangeRequest(ForgivingModel):
    """The body of a change. JSON can carry half of a two-part character. It can be neither stored nor sent back: refused here."""

    @model_validator(mode="before")
    @classmethod
    def _text_that_can_be_written(cls, data):
        if isinstance(data, dict) and any("\ud800" <= c <= "\udfff" for part in (*data, *data.values()) if isinstance(part, str)
                                          for c in part):
            raise ValueError("a text holds half of a character, which cannot be stored")
        return data


def draft_version(what: str):
    """The field for the saved draft a change rests on. `what` for example: check of the application."""
    return Field(None, ge=1, description=f"The version of the saved {what} this rests on, as the save returned it. Leave empty "
                                         "when it rests on none.")


def refused(status: int, reason: str, nothing: str = NOTHING) -> HTTPException:
    """The refusal to raise: the reason as one or more whole sentences, then that nothing was done."""
    return HTTPException(status, f"{reason.strip()} {nothing}")


def written(text: str | None) -> str:
    """The text without the blanks and unseen characters at its ends; empty when it holds no letter or digit."""
    text = text or ""
    unseen = "".join(c for c in set(text) if c.isspace() or unicodedata.category(c)[0] in "CZ" or c in UNSEEN_LETTERS)
    text = text.strip(unseen)
    return text if any(c.isalnum() and c not in UNSEEN_LETTERS for c in text) else ""


def person_named(text: str | None) -> str:
    """The name of a person as written() gives it; empty when there is none, or when it says no more than agent or assistant."""
    name = written(text)
    words = set(re.findall(r"[^\W\d_]+", unicodedata.normalize("NFKC", name).casefold()))
    return name if words - NO_PERSON else ""


def needed(text: str | None, reason: str, nothing: str = NOTHING) -> str:
    """The text as written() gives it, or a refusal with 422 when it is blank. The reason says what is needed, and when."""
    found = written(text)
    if not found:
        raise refused(422, reason, nothing)
    return found


def read_day(text: str, what: str, nothing: str = NOTHING) -> str:
    """A date a caller gave, as YYYY-MM-DD, or a refusal with 422. `what` names it, for example: The planned day."""
    found = text.strip()
    try:
        if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", found):
            raise ValueError
        return date.fromisoformat(found).isoformat()
    except ValueError:
        raise refused(422, f"{what} is a date of the calendar in the form YYYY-MM-DD, with no time and no zone.", nothing) from None


# ------------------------------------------------------------------ staff and rules
def rule(st, rule_id: str) -> dict:
    """One of the rules AU-1 to AU-13, with its text, its roles and, for AU-4, its figure."""
    return st.data["ut_decision_rules"][rule_id]


def staff_field(who: str, system: str):
    """The request field that names a member of staff by staff id. `who` for example: the credit manager who decides."""
    return Field(..., description=f"The staff id of {who}, for example STF-299. Required. get_{system}_decision_rules lists the "
                                  "staff and the role each holds. Never an agent.")


def holder(st, staff_id: str, roles: tuple[str, ...], nothing: str = NOTHING) -> dict:
    """The member of staff, when they hold one of the roles: {"staff_id", "name", "role", "on"}, ready to keep on the record.

    role is the first of `roles` the person holds, so put the role with more authority first. on is the utility date.
    Refused with 422 for a blank id, 404 for an id not held and 409 when the person holds none of the roles.
    """
    ident = needed(staff_id, "A change is made in the name of a member of staff, and no staff id is given.", nothing).upper()
    person = st.data["ut_staff"].get(ident)
    if person is None:
        raise refused(404, f"No member of staff with id {ident}. A change names its member of staff by staff id.", nothing)
    role = next((r for r in roles if r in person["roles"]), None)
    if role is None:
        raise refused(409, f"{person['name']} ({ident}) holds the role{'s' if len(person['roles']) > 1 else ''} of "
                           f"{' and '.join(person['roles'])}. This is for the {' or the '.join(roles)}.", nothing)
    return {"staff_id": ident, "name": person["name"], "role": role, "on": st.settings.utility_today.isoformat()}


# ------------------------------------------------------------------ the record decided on
def saved_draft(item: dict, field: str, version: int | None, what: str, nothing: str = NOTHING) -> dict | None:
    """The saved draft a decision rests on, or None when no version is given. `what` for example: review.
    Refused with 409 when the record holds no draft with that version."""
    if version is None:
        return None
    found = next((v for v in item.get(field, []) if v["version"] == version), None)
    if found is None:
        raise refused(409, f"{item['id']} has no saved {what} with version {version}.", nothing)
    return found


def decided_once(item: dict, field: str = "decision", nothing: str = NOTHING) -> None:
    """Refuse with 409 when the record already holds a decision: {"decision": <word>, **holder(...)} under `field`."""
    made = item.get(field)
    if made:
        raise refused(409, f"{item['id']} is already decided: {made['decision']}, by {made['name']} on {long_date(made['on'])}. "
                           "A decision is made once (AU-10).", nothing)


# ------------------------------------------------------------------ the read of the rules, one for each system
def rules_read(app, ctx: Ctx, system: str, beside: str = "") -> None:
    """Add the read get_<system>_decision_rules to a system: the rules for its changes, and who holds each role.
    `beside` says which change of the system is made otherwise than by staff id."""
    st = ctx.store

    @reg(app, "get", "/decision-rules", f"get_{system}_decision_rules",
         "Get the rules for deciding in this system, and who holds each role",
         f"Read who may make each change of the {system} system that is made by staff id. {beside}items: the rules for deciding that cover this system, each with "
         "its id, a title, the rule in a few sentences, the roles that may act under it (empty where it holds for every "
         "role), the systems it covers and, where it has one, its figure with its unit and which way a value exactly on the "
         "limit falls. staff: the members of staff who hold one of those roles, each with the staff id a change asks for, the "
         "name and the roles. The operation judges no record and changes nothing.")
    def decision_rules():
        rules = [r for r in st.data["ut_decision_rules"].values() if system in r["systems"]]
        roles = {role for r in rules for role in r["roles"]}
        staff = [p for p in st.data["ut_staff"].values() if roles & set(p["roles"])]
        return listing(rules, staff=staff,
                       sentence=f"{len(rules)} rules for deciding cover the {system} system, and "
                                f"{'1 member of staff holds' if len(staff) == 1 else f'{len(staff)} members of staff hold'} "
                                "a role in them. A change names its member of staff by staff id.")
