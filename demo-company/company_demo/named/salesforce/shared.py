"""What the tools of the Salesforce door share: a refusal, the org of a call, one record, a relationship path."""

from __future__ import annotations

import difflib
import re

from ..door import Call, DoorError
from . import ids

API = "v67.0"   # the version of the product's API whose layouts the answers follow
MAX_STEPS = 5   # a relationship path has at most this many steps
_STEP = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")


def shown(value, most: int = 80) -> str:
    """What the caller sent, for a message: cut when it is long, so that a refusal stays a sentence."""
    text = str(value)
    return text if len(text) <= most else f"{text[:most]}... ({len(text):,} characters in all)"


def refuse(code: str, message: str, fields=None, reason: str | None = None) -> DoorError:
    """A refusal in the product's error layout: raise what this gives.

    code is one of the product's error codes. message is ours. fields, when given, names the fields at fault.
    """
    error: dict = {"message": message, "errorCode": code}
    if fields is not None:
        error["fields"] = list(fields)
    return DoorError([error], reason or message)


def org_for(call: Call):
    """The org of one call, as the user the address names. A user who is not an employee is refused."""
    from .objects import DEFAULT_USER, Org, is_employee  # here, so that this module can be read without the org

    user = call.option("user") or DEFAULT_USER
    if not is_employee(call.store, user):
        raise refuse("INVALID_SESSION_ID",
                     f"{user} is not a user of this org. The address names the user as ?user=EMP-..., one of the "
                     "company's employees. Without it the door runs as " + DEFAULT_USER + ".")
    return Org(call.store, call.today, user)


def the_object(org, name):
    """An object of the org by its name, or a refusal that says which names are close."""
    asked = name.strip() if isinstance(name, str) else ""
    if not asked:
        raise refuse("NOT_FOUND", "No object is named. getObjectSchema without an argument lists the objects.")
    found = org.sobject(asked)
    if found is None:
        by_low = {known.lower(): known for known in org.names()}  # likeness without regard to case, as names are read
        close = [by_low[low] for low in difflib.get_close_matches(asked.lower()[:80], list(by_low), 3, 0.5)]
        hint = f" Close in spelling: {', '.join(close)}." if close else ""
        raise refuse("NOT_FOUND", f"{shown(asked)} is not an object of this org.{hint} "
                                  "getObjectSchema without an argument lists the objects.")
    return found


def the_record(org, sobject, record_id) -> dict:
    """One record of an object by its id of 15 or 18 characters, or a refusal."""
    if not isinstance(record_id, str) or not record_id.strip():
        raise refuse("MALFORMED_ID", "Argument id is empty. An id has 15 or 18 letters and digits.")
    if not ids.is_id(record_id):
        raise refuse("MALFORMED_ID", f"{shown(record_id)} is not an id. An id has 15 or 18 letters and digits, "
                                     "and the last three of 18 must fit the first fifteen.")
    other = ids.object_of(record_id)
    if other is not None and other != sobject.name:
        raise refuse("NOT_FOUND", f"{record_id} is the id of a record of {other}, not of {sobject.name}.")
    row = org.row(sobject.name, record_id)
    if row is None:
        raise refuse("NOT_FOUND", f"There is no record of {sobject.name} with the id {record_id}.")
    return row


def steps_of(path) -> list:
    """The steps of a relationship path: one to five names, with / or . between them."""
    steps = [part.strip() for part in re.split(r"[/.]", path)] if isinstance(path, str) else []
    if len(steps) > 1 and not all(steps) and any(steps):
        # a step left empty is not dropped: the path would silently reach other records than the caller meant
        raise refuse("INVALID_FIELD", f"{shown(path)!r} is not a relationship path: it has an empty step. Write the "
                                      "relationship names with one / between them and none at the start or the "
                                      "end, for example Contacts or Account/Opportunities.")
    if not all(steps) or not steps or len(steps) > MAX_STEPS or not all(_STEP.match(part) for part in steps):
        raise refuse("INVALID_FIELD", f"{shown(path)!r} is not a relationship path. A path is one to {MAX_STEPS} "
                                      "relationship names with / between them, for example Contacts or "
                                      "Account/Opportunities.")
    return steps


def relationships(sobject) -> list:
    """The names of the relationships of an object: to its parents, then to its children."""
    parents = [field.relationship_name for field in sobject.fields.values() if field.relationship_name]
    return parents + list(sobject.children)


def follow(org, name, record_id, path):
    """Walk a relationship path from one record. Gives (the object reached, its records, the steps taken).

    A step is the name of a relationship to a parent (Account on a Contact: at most one record) or to children
    (Contacts on an Account: any number). Every step but the last must reach exactly one record.
    """
    sobject = the_object(org, name)
    rows = [the_record(org, sobject, record_id)]
    steps = steps_of(path)
    for number, step in enumerate(steps):
        if len(rows) != 1:
            walked = "/".join(steps[:number])
            raise refuse("NOT_FOUND" if not rows else "INVALID_OPERATION",
                         f"{walked} reaches {len(rows)} records of {sobject.name}. The path can go on only from "
                         "exactly one record.")
        here = rows[0]
        parent, child = sobject.parent(step), sobject.child(step)
        if parent is not None:
            value = here.get(parent.name)
            target = ids.object_of(value) if value else None
            if target is None or target not in parent.reference_to:
                target = parent.reference_to[0]
            found = org.row(target, value) if value else None
            sobject, rows = org.sobject(target), ([found] if found is not None else [])
        elif child is not None:
            sobject, rows = org.sobject(child.child), [row for row in org.rows(child.child)
                                                       if ids.same(row.get(child.field), here["Id"])]
        else:
            has = ", ".join(relationships(sobject)) or "none"
            raise refuse("NOT_FOUND",
                         f"{sobject.name} has no relationship named {shown(step)}. Its relationships: {has}.")
    return sobject, rows, steps
