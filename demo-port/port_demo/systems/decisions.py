"""What every change made in the name of a member of staff needs, and the read of the decision rules each system serves.

A change checks in this order and stops at the first refusal, inside `with st.lock:`, so that nothing is written before every
check has passed: the record is held (404); the person is held and has the role (holder); nothing was decided before (once); a
saved draft stands with the proposal the rules give at that moment (standing_draft); the rules of the check allow it; where the
person needs grounds or reasons, they are given (needed). Then it writes what signed gives and ends with st.save().

`nothing` is the sentence that ends a refusal and says what was not done: "Nothing was released."
"""

from __future__ import annotations

import re
from datetime import date
from decimal import Decimal
from typing import Annotated

from fastapi import HTTPException
from pydantic import AfterValidator, Field, field_validator

from ..common import Ctx, ForgivingModel, conflict, listing, not_found, reg
from ..seed_common import long_date, usd
from ..seed_registry import staff_of
from ..store import now_iso
from .terminal_shared import visible, writable


# ------------------------------------------------------------------ the body of a change
class DecisionModel(ForgivingModel):
    """The body of a change. A needed text with nothing to see in it is refused as an empty one is; one that may be left
    empty is then read as empty. Spaces around a text are taken off. A text that cannot be written is refused."""

    @field_validator("*")
    @classmethod
    def _something_to_see(cls, value, info):
        if not isinstance(writable(value), str):
            return value
        if visible(value):
            return value.strip()
        if cls.model_fields[info.field_name].is_required():
            raise ValueError("a text is needed: this one is blank")
        return ""


def staff_field(roles: str):
    """The staff id of who makes the change. Roles in words: 'release desk officer, or terminal duty manager'."""
    return Field(..., min_length=1, description=f"The staff id of who does it, for example STF-901, not a name. The role it "
                                                f"needs: {roles}. list_staff in the registry gives the ids.")


def version_field():
    return Field(None, ge=1, description="The version of the saved draft it rests on. Leave empty for the latest saved version.")


def note_field():
    return Field("", description="A note to keep with it. May be left empty.")


def _a_day(value: str) -> str:
    text = value.strip()
    try:
        if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", text):
            raise ValueError
        return date.fromisoformat(text).isoformat()
    except ValueError:
        raise ValueError("a day that exists is needed, written as 2026-11-30") from None


Day = Annotated[str, AfterValidator(_a_day)]  # a date field of a body: a day the calendar has, as YYYY-MM-DD


# ------------------------------------------------------------------ refusals
def refused(reason: str, nothing: str) -> HTTPException:
    """A 409: the reason, with its figures and its rule, then what was not done."""
    return conflict(f"{reason} {nothing}")


def needed(text: str | None, reason: str, nothing: str) -> str:
    """A text the case makes necessary, such as the reasons of a refusal or the grounds where the rules are silent. 422
    without one."""
    if not visible(text):
        raise HTTPException(422, f"{reason} {nothing}")
    return str(text).strip()


# ------------------------------------------------------------------ the person
def person_text(person: dict) -> str:
    return f"{person['name']} ({person['id']})"


def holder(d: dict, staff_id: str, roles, nothing: str) -> dict:
    """The member of staff with this id, who holds one of the roles (DA-1). 404 when not held, 409 with another role."""
    person = staff_of(d, staff_id)
    if person is None:
        raise not_found("member of staff", staff_id.strip().upper(),
                        f"The register holds no member of staff with that id; a change takes a staff id, not a name. {nothing}")
    roles = [roles] if isinstance(roles, str) else list(roles)
    if person["role"] not in roles:
        raise refused(f"{person_text(person)} is the {person['role']}. This belongs to the {' or the '.join(roles)} (DA-1).",
                      nothing)
    return person


def within_authority(person: dict, amount, limits: dict, rule: str, nothing: str) -> None:
    """An amount against what the person's role may approve or credit on one record: limits gives the most for each role, None
    for any amount. Exactly the limit is within it."""
    limit = limits[person["role"]]
    if limit is None or Decimal(str(amount)) <= Decimal(str(limit)):
        return
    more = [role for role, most in limits.items() if most is None]
    raise refused(f"{usd(amount)} is above the {usd(limit)} the {person['role']} may decide on. Above it, this belongs to the "
                  f"{' or the '.join(more)} ({rule}).", nothing)


# ------------------------------------------------------------------ the record
def signed(person: dict, verb: str, today: str, **what) -> dict:
    """The entry a change keeps on the record: what was done, then who did it, in which role and when. With the verb decided
    the keys are decided_by (the staff id), decided_by_name, role, decided_on (the operator date) and decided_at (the time of
    the call). A value that is None or empty text is left out."""
    return {**{k: v for k, v in what.items() if v is not None and v != ""},
            f"{verb}_by": person["id"], f"{verb}_by_name": person["name"], "role": person["role"],
            f"{verb}_on": today, f"{verb}_at": now_iso()}


def once(ident: str, entry: dict | None, verb: str, nothing: str) -> None:
    """DA-2: refused with 409 when the record already holds an entry written by signed with this verb. A record of the
    starting data that is closed in another shape needs its own check in the system that holds it."""
    if entry:
        what = f" ({entry['decision']})" if entry.get("decision") else ""
        raise refused(f"{ident} is already {verb}{what}, by {entry[f'{verb}_by_name']} on {long_date(entry[f'{verb}_on'])} "
                      "(DA-2).", nothing)


def standing_draft(ident: str, drafts: list, version: int | None, proposal_now: str, what: str, nothing: str) -> dict:
    """The saved draft a decision rests on (DA-3): the version named, or the latest. 409 when none is saved, when there is no
    such version, or when its proposal is not the one the rules give at this moment. what is the draft in words: container
    release check."""
    if not drafts:
        raise refused(f"No {what} is saved on {ident}, and the decision rests on one (DA-3).", nothing)
    if version is not None and version > len(drafts):
        raise refused(f"{ident} has no saved {what} with version {version}: the latest is version {len(drafts)}.", nothing)
    draft = drafts[(version or len(drafts)) - 1]
    if draft["proposal"] != proposal_now:
        raise refused(f"Version {draft['version']} of the {what} on {ident} proposes: {draft['proposal']}. The rules give: "
                      f"{proposal_now}. Save a new {what} first (DA-3).", nothing)
    return draft


# ------------------------------------------------------------------ the read each system serves
def register(app, ctx: Ctx, system: str) -> None:
    st = ctx.store

    @reg(app, "get", "/decision-rules", f"get_{system}_decision_rules", f"Get the rules on who may decide in the {system} system",
         f"Read the decision rules that hold in the {system} system, each with its id and text: who may decide, on what a decision "
         "rests, that it is made once, and the limits of each role. Then, under staff, the members of staff who decide here, each "
         "with id, name, role and what the role decides. The rules of each check, on what the records must show, are read "
         "elsewhere. It reads only.")
    def get_decision_rules():
        rules = [r for r in st.data.get("rg_decision_rules", {}).values() if system in r["systems"]]
        staff = [p for p in st.data.get("rg_staff", {}).values() if p["system"] == system]
        return listing([{"id": r["id"], "text": r["text"]} for r in rules], staff=staff)
