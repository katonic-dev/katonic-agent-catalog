"""What every change made in the name of a member of staff shares: the body it is sent in, the look-up of the person against
the rule that says who decides (AU-1 to AU-17), a decision made once, the saved draft a change rests on, a refusal in the
company's words, and the record of who did what on the organisation's day.

A change takes the store's lock, checks everything, and only then writes. Every refusal ends by saying that nothing was
done: CHANGED for a change of a record, SENT for something that goes out.
"""

from __future__ import annotations

from typing import Annotated, ClassVar

from fastapi import HTTPException
from pydantic import AfterValidator, BeforeValidator, Field, ValidationError, WithJsonSchema, field_validator, model_validator

from ..common import ForgivingModel, conflict, not_found
from ..seed_authority import holders_of, person_of
from ..seed_common import long_date, usd
from .check_shared import as_date
from .flow_shared import as_sent, can_be_read, is_a_name, only_what_can_be_written

CHANGED = "Nothing was changed."
SENT = "Nothing was sent."


def _staff_id(value: str) -> str:
    if not is_a_name(value):
        raise ValueError("the id of a member of staff is needed, for example STF-9901 or PRC-201.")
    return as_sent(value)


def _text(value: str) -> str:
    if not can_be_read(value):
        raise ValueError("the text is blank.")
    return value


def _real_date(value: str) -> str:
    day = as_date(value)
    if day is None:
        raise ValueError("this is not a date of the calendar. Write it as 2026-11-30.")
    return day


def _not_a_yes(value):
    if isinstance(value, bool):
        raise ValueError("a whole number is needed, for example 1.")
    return value


# The kinds of field a change takes. Each is refused with 422 when it is not one.
StaffId = Annotated[str, AfterValidator(_staff_id), WithJsonSchema({"type": "string", "minLength": 1})]
Text = Annotated[str, AfterValidator(_text), WithJsonSchema({"type": "string", "minLength": 1})]  # must be written
OptionalText = Annotated[str, AfterValidator(lambda v: v if can_be_read(v) else "")]  # one that shows nothing is left out
RealDate = Annotated[str, AfterValidator(_real_date)]  # kept as 2026-11-30, however it was written
WholeNumber = Annotated[int, Field(ge=1), BeforeValidator(_not_a_yes)]  # a version or a count, from 1


class ChangeModel(ForgivingModel):
    """The body of a change. A body that is not valid is refused in one sentence that ends with NOTHING. A text with a
    character that cannot be written is not valid in any field."""

    NOTHING: ClassVar[str] = CHANGED  # a change that sends something writes: NOTHING: ClassVar[str] = SENT

    note: OptionalText = Field("", description="A note kept with the change. May be left empty.")

    @field_validator("*", mode="before")
    @classmethod
    def _characters_that_can_be_written(cls, value):
        return only_what_can_be_written(value)

    @model_validator(mode="wrap")
    @classmethod
    def _refused_whole(cls, data, handler):
        try:
            return handler(data)
        except ValidationError as problem:
            said = [": ".join(x for x in (".".join(str(p) for p in e["loc"]), e["msg"].removeprefix("Value error, ")) if x)
                    for e in problem.errors()]
            raise ValueError(f"{'; '.join(s.rstrip('.') for s in said)}. {cls.NOTHING}") from None


def refused(reason: str, nothing: str = CHANGED) -> HTTPException:
    """A 409: the reason as one or more whole sentences, then that nothing was done. Raise what it returns."""
    return conflict(f"{reason.strip()} {nothing}")


def holder(d: dict, person_id: str, rule_id: str, amount: float | None = None, nothing: str = CHANGED) -> dict:
    """The member of staff who makes a decision, checked against the roles its rule names (AU-1).

    404 for an id nobody holds, 409 for another role. With an amount, 409 when it is over what the person accepts. The amount
    is the whole amount of the record, never the part one call names, so a limit cannot be passed in steps.
    """
    person = person_of(d, person_id)
    if person is None:
        raise not_found("member of staff", person_id.upper(), "The register holds nobody with that id, and a decision names the "
                                                              f"person who makes it by id (AU-1). {nothing}")
    who = f"{person['id']} {person['name']}"
    roles = d["rg_decision_rules"][rule_id]["decided_by"]
    if person["role"] not in roles:
        raise refused(f"{who} is recorded as {person['role']}. Under {rule_id} this decision belongs to the "
                      f"{' or the '.join(roles)} (AU-1).", nothing)
    limit = person.get("accepts_up_to")
    if amount is not None and limit is not None and round(amount, 2) > limit:
        others = [x for role in roles for x in holders_of(d, role) if x["role"] != person["role"]
                  and (x.get("accepts_up_to") is None or round(amount, 2) <= x["accepts_up_to"])]
        able = f" The {others[0]['role']}, {others[0]['id']} {others[0]['name']}, may accept it." if others else ""
        raise refused(f"{who} {person['limit_in_words']}, and the amount here is {usd(amount)} ({rule_id}).{able}", nothing)
    return person


def once(record: dict, field: str, what: str = "A decision", nothing: str = CHANGED) -> None:
    """409 when the field of the record already holds a decision (AU-2). It may hold what signed() gives, or a date."""
    held = record.get(field)
    if not held:
        return
    by, on = (held.get("by"), held.get("on")) if isinstance(held, dict) else (None, held)
    by = " ".join(x for x in (by, held.get("name") if isinstance(held, dict) else None) if x)
    day = as_date(str(on or "")[:10])
    said = (f", by {by}" if by else "") + (f" on {long_date(day)}" if day else "")
    raise refused(f"{what} is already recorded on {record['id']}{said}. It is made once (AU-2).", nothing)


def saved_draft(record: dict, field: str, version: int | None = None, kind: str = "draft", nothing: str = CHANGED) -> dict:
    """The saved version of a draft or a check a change rests on, the latest when no version is given. 409 when it is not saved."""
    drafts = record.get(field) or []
    if not drafts:
        raise refused(f"No {kind} is saved on {record['id']}.", nothing)
    if version is None:
        return drafts[-1]
    found = next((x for x in drafts if x["version"] == version), None)
    if found is None:
        raise refused(f"{record['id']} has no saved {kind} with version {version}. The latest is version "
                      f"{drafts[-1]['version']}.", nothing)
    return found


def signed(st, person: dict, note: str = "", **facts) -> dict:
    """The record of a decision: who made it, by id, name and role, the organisation's day, and what was decided."""
    return {"by": person["id"], "name": person["name"], "role": person["role"],
            "on": st.settings.health_today.isoformat(), **facts, "note": note}
