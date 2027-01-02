"""The values of a write: from the text of a call to what the company's record holds, or the refusal the API gives.

Every value of a call is a text. value_of turns one into the value of a field of the Salesforce door, which is the one
writer of these records. What the API would not take leaves here as a Bad, one for each property, and the call is
answered with all of an input's together (not_valid). Its texts are the API's own, word for word, with one
exception (_no_date). Every other refusal here is a sentence of this door (sentence).

A refusal of a write says for the list of calls which of four things it was, and that nothing was written: WHY.
"""

from __future__ import annotations

import json
import re
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from ..door import Call
from ..salesforce.changes import AN_EMAIL, MOST
from ..salesforce.objects import is_employee
from . import ids
from .portal import DEAL_PIPELINE, PORTAL_ID, TICKET_PIPELINE, Prop
from .shared import Refused, api_refusal, prefixed, refuse, shown, validation

NOT_TAKEN = "the API would not take the call"
NOT_HELD = "the company's records cannot hold it"
NOT_READ = "the company's own checks could not read the record afterwards"
LONGEST = 65_536          # characters of a text, the product's own limit
PIPELINE_OF = {"dealstage": DEAL_PIPELINE, "hs_pipeline_stage": TICKET_PIPELINE}
_START = datetime(1970, 1, 1, tzinfo=timezone.utc)
_NUMBER = re.compile(r"-?[0-9]+(\.[0-9]+)?")
_DAY = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
_MOMENT = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}[T ]([01][0-9]|2[0-3]):[0-9]{2}(:[0-9]{2}(\.[0-9]{1,6})?)?"
                     r"(Z|[+-][0-9]{2}:?[0-9]{2})?")
_FORMS = "YYYY-MM-DD, an ISO 8601 time such as 2027-02-15T00:00:00Z, or milliseconds since 1970 in digits"


# ------------------------------------------------------------------ refusals
def sentence(message: str, why: str = NOT_HELD) -> Refused:
    """A refusal in words of this door: a call the API would not take, or one the company's records cannot hold."""
    refused = validation(message)
    refused.ours, refused.why = True, why
    return refused


def a(word: str) -> str:
    """A word of ours with its article: a call, an email."""
    return f"{'an' if word[0] in 'aeio' else 'a'} {word}"


@contextmanager
def writing(call: Call, prefix: str):
    """A whole call of a writing tool. A refusal inside says for the list of calls what it was and that nothing was
    written, and leaves as the refusal of the tool."""
    try:
        yield
    except Refused as refused:
        what = "." if refused.status == 403 else f": {refused.why or NOT_TAKEN}."
        refused.reason = f"Nothing was written{what} {refused.reason}"
        raise refuse(call, prefixed(call, prefix), refused) from None


@contextmanager
def input_of(number: int, inputs: list):
    """What is done for one input of a call. A refusal inside says which input it is about: a sentence of ours in its
    first words, and any with the mark the caller gave the input."""
    try:
        yield
    except Refused as refused:
        if len(inputs) > 1:
            says = f"Input {number} of {len(inputs)}: "
            refused.reason = says + refused.reason
            if refused.ours:
                refused.body["message"] = says + refused.body["message"]
        mark = inputs[number - 1].get("objectWriteTraceId")
        if mark:
            add_context(refused, objectWriteTraceId=[shown(mark)])
        raise


def add_context(refused: Refused, **more) -> None:
    """More of the error body's context, which stands after the message."""
    body = refused.body
    context = {**body.pop("context", {}), **more}
    refused.body = {}
    for name, value in body.items():
        refused.body[name] = value
        if name == "message":
            refused.body["context"] = context


# ------------------------------------------------------------------ the API's own texts
class Bad(Exception):
    """A value the API would not take: its code and its text for this one property."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code, self.message = code, message


def no_such_property(name: str) -> Bad:
    return Bad("PROPERTY_DOESNT_EXIST", f'Property "{shown(name)}" does not exist')


def set_by_the_product(name: str) -> Bad:
    return Bad("READ_ONLY_VALUE", f'"{name}" is a read only property; its value cannot be set.')


def _no_option(prop: Prop, value: str) -> Bad:
    if prop.name in PIPELINE_OF:
        return Bad("INVALID_OPTION", f"{shown(value)} is not a valid pipeline stage ID. Valid options are: "
                                     f"pipelineId={PIPELINE_OF[prop.name]} : [{', '.join(prop.options)}]")
    listed = ", ".join(f'label: "{one["label"]}"\nvalue: "{one["value"]}"\ndisplay_order: {one["displayOrder"]}\n'
                       "hidden: false\nread_only: false\n" for one in prop.definition["options"])
    return Bad("INVALID_OPTION", f"{shown(value)} was not one of the allowed options: [{listed}]")


def _no_date(value: str) -> Bad:
    return Bad("INVALID_DATE", f"{shown(value)} is not a date this property takes: write {_FORMS}.")


def not_valid(found: list[tuple[str, str, Bad]]) -> Refused:
    """The one error of an input with values the API would not take: (property, value sent, what is wrong) for each."""
    inner, errors = [], []
    for name, value, bad in found:
        sent = {"propertyValue": shown(value)} if bad.code == "READ_ONLY_VALUE" else {}
        inner.append({"isValid": False, "message": bad.message, "error": bad.code, "name": shown(name),
                      "localizedErrorMessage": bad.message, **sent, "portalId": PORTAL_ID})
        errors.append({"message": bad.message, "code": bad.code, "context": {"propertyName": [shown(name)]}})
    listed = json.dumps(inner, ensure_ascii=False, separators=(",", ":"))
    plain = "; ".join(f"{shown(name)}: {bad.message}" for name, _, bad in found)
    return validation(f"Property values were not valid: {listed}", errors, " ".join(plain.split()))


def spelled(singular: str) -> str:
    """The name of an object type in the API's error texts: COMPANY, LINE_ITEM."""
    return singular.upper()


def needed_left_out(singular: str, names: list[str]) -> Refused:
    message = f"Error creating {spelled(singular)}. Some required properties were not set."
    return api_refusal(400, "Bad Request", "VALIDATION_ERROR", message, f"{message} Missing: {', '.join(names)}.",
                       context={"properties": names})


def address_taken(record_id: str) -> Refused:
    message = f"Contact already exists. Existing ID: {record_id}"
    return api_refusal(409, "Conflict", "CONFLICT", message, message)


def no_such_records(singular: str, record_ids: list[str]) -> Refused:
    message = (f"Could not get some {spelled(singular)} objects, they may be deleted or not exist. Check that ids are "
               "valid.")
    listed = [shown(one) for one in record_ids]
    return api_refusal(404, "Not Found", "OBJECT_NOT_FOUND", message, f"{message} Ids: {', '.join(listed)}",
                       context={"ids": listed})


def no_such_end(singular: str, record_id: str) -> Refused:
    """An association that names a record that is not there."""
    kind, given = spelled(singular), shown(record_id)
    message = "One or more associations are invalid"
    return api_refusal(400, "Bad Request", "VALIDATION_ERROR", message, f"{message}: {kind}={given} is not valid",
                       context={"INVALID_OBJECT_IDS": [f"{kind}={given} is not valid"], "objectId": [given],
                                "objectType": [kind]})


def other_start(type_id: str, made: str) -> Refused:
    """An association of a new record whose type starts at another kind of record."""
    return validation(f"invalid from object type {type_id} for associations to be created. expected: {made}")


# ------------------------------------------------------------------ one value
def empty(text: str) -> bool:
    return not text.strip()


def moment_of(value) -> datetime | None:
    """The moment a text, or a number of milliseconds, names, in UTC. None when it names none."""
    try:
        if isinstance(value, int):
            return _START + timedelta(milliseconds=value)
        if re.fullmatch(r"-?[0-9]{1,18}", value):
            return _START + timedelta(milliseconds=int(value))
        if _DAY.fullmatch(value):
            return datetime.combine(date.fromisoformat(value), datetime.min.time(), timezone.utc)
        if _MOMENT.fullmatch(value):
            at = datetime.fromisoformat(value)
            return at.replace(tzinfo=timezone.utc) if at.tzinfo is None else at.astimezone(timezone.utc)
    except (ValueError, OverflowError):
        pass
    return None


def _day(prop: Prop, value: str) -> str:
    at = moment_of(value)
    if at is None:
        raise _no_date(value)
    clock = at.time().isoformat(timespec="milliseconds")
    if prop.kind == "date" and (at.hour, at.minute, at.second, at.microsecond) != (0, 0, 0, 0):
        raise Bad("INVALID_DATE", f"{shown(value)} is at {clock} UTC, not midnight!")
    return at.date().isoformat()


def _number(prop: Prop, field_type: str, value: str):
    if not _NUMBER.fullmatch(value):
        raise Bad("INVALID_INTEGER", f"{prop.name} was not a valid number")
    exact, after = Decimal(value), value.partition(".")[2].rstrip("0")
    if not 0 <= exact <= MOST:
        raise sentence(f"The company's records hold {prop.name} from 0 to {MOST:,}; {shown(value)} is not.")
    if field_type == "currency" and len(after) > 2:
        raise sentence(f"The company's records hold money in whole cents: {prop.name} {shown(value)} is not.")
    if field_type == "int" and after:
        raise sentence(f"The company's records hold a whole number for {prop.name}; {shown(value)} is not.")
    if field_type == "int":
        return int(exact)
    if Decimal(repr(float(value))) != exact:
        raise sentence(f"The company's records cannot hold {prop.name} with so many digits exactly: {shown(value)}.")
    return float(value) + 0.0  # -0 is 0


def owner_of(store, value) -> str | None:
    """The employee an owner id of this account names, or None."""
    key = ids.owner_key(value)
    return key if is_employee(store, key) else None


def value_of(store, prop: Prop, field_type: str, value: str):
    """One value of a call, which is not empty, as the field of the Salesforce door takes it: an owner as the company's
    key. field_type is the type of that field. Raises Bad or Refused. A reference to a record is the caller's."""
    if prop.owner:
        key = owner_of(store, value)
        if key is None:
            raise sentence(f"{prop.name} takes the id of an owner of this account, not {shown(value)}: the user id of "
                           "an employee is no owner id.", NOT_TAKEN)
        return key
    if prop.kind == "number":
        return _number(prop, field_type, value)
    if prop.kind == "bool":
        if value.lower() not in ("true", "false"):
            raise sentence(f"{prop.name} takes true or false, not {shown(value)}.", NOT_TAKEN)
        return value.lower() == "true"
    if prop.kind == "enumeration":
        if value not in prop.options:
            raise _no_option(prop, value)
        return value
    if prop.kind in ("date", "datetime"):
        return _day(prop, value)
    if len(value) > LONGEST:
        raise sentence(f"{prop.name} takes at most {LONGEST:,} characters; {len(value):,} are given.", NOT_TAKEN)
    if field_type == "textarea":
        return value
    value = value.strip()
    if field_type == "email":  # as the Salesforce door keeps it: the domain in small letters
        if not AN_EMAIL.fullmatch(value):
            raise sentence(f"{prop.name} takes an email address, such as name@company.example, not {shown(value)}.",
                           NOT_TAKEN)
        name, _, domain = value.partition("@")
        return f"{name}@{domain.lower()}"
    return value
