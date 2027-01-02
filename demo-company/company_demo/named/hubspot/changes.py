"""The seven tools of the HubSpot door that change something.

The two that write the definition of a property: the private app has no scope for it, so after the checks the product's
own tool makes, they are refused as the API refuses an app without the scope.

The five that write a record, an association or an engagement: writing.py makes the change, values.py holds the values
and the texts of the API, and here stands what is of each tool, its arguments and its answer. A call is applied whole or
not at all.
"""

from __future__ import annotations

import re

from ..door import Call, DoorError
from .portal import _BY_NAME, ENGAGEMENTS, ObjectType, Portal, portal_for, schema_scopes_for
from .shared import (Refused, acting, answer, as_sent, as_time, asking, missing_scope, not_found, plain, prefixed,
                     shown)
from .values import (LONGEST, NOT_HELD, NOT_TAKEN, a, add_context, input_of, moment_of, no_such_records, owner_of, sentence,
                     writing)
from .writing import NO_TASKS, End, Work

_UPDATING = "Error updating HubSpot property {propertyName} for {objectType}: "


def _no_scope(call: Call) -> Refused:
    """What the API answers to a write of a property of this type. Raises when it is no object type at all."""
    return missing_scope(schema_scopes_for(portal_for(call).type_name(call.args["objectType"])))


def create_property(call: Call) -> str:
    """The tool puts the name in lower case, with _ for white space, and asks the API, which refuses."""
    acting(call)
    name = re.sub(r"\s+", "_", call.args["name"].lower())
    with asking(call, "Error creating HubSpot property for {objectType}: "):
        refused = _no_scope(call)
        refused.reason = f"The property {name[:80]} was not made. {refused.reason}"
        raise refused


def update_property(call: Call) -> str:
    """The tool refuses a call that gives nothing to change; the API refuses any other."""
    acting(call)
    if not set(call.args) - {"objectType", "propertyName"}:
        raise plain(call, prefixed(call, _UPDATING), "At least one property field must be provided for update")
    with asking(call, _UPDATING):
        raise _no_scope(call)


# ------------------------------------------------------------------ records
def _batch(call: Call, results: list) -> str:
    now = as_time(call.today)  # the company has a date and no clock
    return answer({"status": "COMPLETE", "results": results, "startedAt": now, "completedAt": now})


def create_objects(call: Call) -> str:
    inputs = call.args["inputs"]
    with writing(call, "Error batch creating HubSpot objects. : "):
        work = Work(call)
        kind = work.portal.object_type(call.args["objectType"], write=True)
        made = []
        for number, one in enumerate(inputs, 1):
            with input_of(number, inputs):
                made.append(work.create(kind, one))
        portal = work.keep(inputs)
        results = []
        for end in made:
            record = portal.record(kind, end.id)
            shape = portal.shown(record, [name for name, value in record.values.items() if value is not None])
            del shape["archived"]  # the vendor's tool gives it for a change only
            shape["properties"] = {name: value for name, value in shape["properties"].items() if value is not None}
            results.append(shape)
        return _batch(call, results)


def _found(work: Work, kind: ObjectType, inputs: list) -> list[End]:
    """The record of each input. Refused: a way to find it that this account has not, an id of no record, one twice."""
    found, lost = [], []
    for number, one in enumerate(inputs, 1):
        by = one.get("idProperty") or "hs_object_id"
        if by != "hs_object_id" and (kind.name, by) != ("contacts", "email"):
            with input_of(number, inputs):
                raise sentence(f"idProperty takes hs_object_id{' or email' if kind.name == 'contacts' else ''} here, not "
                               f"{shown(by)}: no property of this account has unique values. The record is found by its "
                               "id, and hubspot-search-objects finds the id.", NOT_TAKEN)
        end = work.enquiry(one["id"]) if by == "email" else work.find(kind.name, one["id"])
        found.append(end)
        if end is None:
            lost.append(one)
    if lost:
        refused = no_such_records(kind.singular, [one["id"] for one in lost])
        marks = [shown(one["objectWriteTraceId"]) for one in lost if one.get("objectWriteTraceId")]
        if marks:
            add_context(refused, objectWriteTraceId=marks)
        raise refused
    for number, end in enumerate(found, 1):
        if end in found[:number - 1]:
            with input_of(number, inputs):
                raise sentence(f"{str(end).capitalize()} stands twice in this call, first as input "
                               f"{found.index(end) + 1}. Give its properties in one input.", NOT_TAKEN)
    return found


def update_objects(call: Call) -> str:
    inputs = call.args["inputs"]
    with writing(call, "Error batch updating HubSpot objects: "):
        work = Work(call)
        kind = work.portal.object_type(call.args["objectType"], write=True)
        found = _found(work, kind, inputs)
        for number, (one, end) in enumerate(zip(inputs, found), 1):
            with input_of(number, inputs):
                work.update(kind, one, end)
        portal = work.keep(inputs)
        results = []
        for one, end in zip(inputs, found):
            shape = portal.shown(portal.record(kind, end.id), (*one["properties"], "hs_object_id"))
            results.append(shape)
        return _batch(call, results)


# ------------------------------------------------------------------ associations
def create_associations(call: Call) -> str:
    inputs, types = call.args["inputs"], call.args["types"]
    with writing(call, "Error creating HubSpot associations: "):
        work = Work(call)
        one, two, links = work.pair(call.args["fromObjectType"], call.args["toObjectType"], types)
        ends = []
        for number, pair in enumerate(inputs, 1):
            with input_of(number, inputs):
                ends.append(work.associate(one, two, links, pair))
        portal = work.keep(inputs)
        start, end_type = _BY_NAME[one], _BY_NAME[two]
        sent = {each["associationTypeId"] for each in types}
        labels = [each["label"] for each in portal.labels(one, two)
                  if each["label"] and (one != two or each["typeId"] in sent)]
        return _batch(call, [{"fromObjectTypeId": start.type_id, "fromObjectId": int(near.id),
                              "toObjectTypeId": end_type.type_id, "toObjectId": int(far.id), "labels": list(labels)}
                             for near, far in ends])


# ------------------------------------------------------------------ engagements: the older layout
_TASK_WORDS = {"status": ("NOT_STARTED", "IN_PROGRESS", "COMPLETED", "WAITING"),
               "forObjectType": ("CONTACT", "COMPANY", "DEAL", "TICKET")}


def _tool_says(message: str) -> DoorError:
    """What the tool itself refuses, before any call of the API."""
    return DoorError(f"Error: {message}", f"Nothing was written: {NOT_TAKEN}. {message}")


def _check_metadata(kind: str, metadata: dict) -> None:
    """The check of the vendor's tool, with words of ours. A key the type does not use is refused as well."""
    texts = ("body",) if kind == "NOTE" else ("body", "subject")
    for name in texts:
        if not isinstance(metadata.get(name), str):
            raise _tool_says(f"metadata.{name} is needed for a {kind}, as text.")
    words = {} if kind == "NOTE" else _TASK_WORDS
    for name, value in metadata.items():
        if name in words and value not in words[name]:
            raise _tool_says(f"metadata.{name} takes {', '.join(words[name])}, not {as_sent(value)}.")
        if name not in texts and name not in words:
            raise _tool_says(f"metadata.{shown(name)} is nothing a {kind} takes: it takes {', '.join((*texts, *words))}.")


def _owner(call: Call, number: int) -> str:
    if owner_of(call.store, number) is None:
        raise sentence(f"ownerId takes the id of an owner of this account, not {shown(number)}: the user id of an "
                       "employee is no owner id.", NOT_TAKEN)
    return str(number)


def _at(number: int) -> str:
    if moment_of(number) is None:
        raise sentence(f"timestamp takes milliseconds since 1970 of a day from year 1 to 9999, not {shown(number)}.",
                       NOT_TAKEN)
    return str(moment_of(number).date())


def _text_of(body: str) -> str:
    if len(body) > LONGEST:
        raise sentence(f"metadata.body takes at most {LONGEST:,} characters; {len(body):,} are given.", NOT_TAKEN)
    return body


def _engagement(portal: Portal, number: str, message: str) -> str:
    """The answer of both tools: the older layout, with the attachments, of which the company keeps none."""
    held = portal.engagement(number)
    shape = {"engagement": held["engagement"], "associations": held["associations"], "attachments": [],
             "metadata": held["metadata"]}
    return answer({"status": "success", "engagement": shape, "message": message})


def create_engagement(call: Call) -> str:
    args, linked = call.args, call.args["associations"]
    acting(call)
    _check_metadata(args["type"], args["metadata"])
    with writing(call, "Error creating HubSpot engagement: "):
        if args["type"] == "TASK":
            raise sentence(NO_TASKS, NOT_HELD)
        props = {"hs_note_body": _text_of(args["metadata"]["body"]), "hubspot_owner_id": _owner(call, args["ownerId"]),
                 "hs_timestamp": _at(args["timestamp"]) if args.get("timestamp") else call.today.isoformat()}
        if linked.get("contactIds") or linked.get("ticketIds"):
            raise sentence("The company's records hold a note on a company or on a deal, and name no contact and no "
                           "ticket for it: leave contactIds and ticketIds empty.")
        if set(linked.get("ownerIds") or ()) - {args["ownerId"]}:
            raise sentence("The company's records hold one owner of a note, the one in ownerId: leave ownerIds empty.")
        entries = [{"types": [{"associationCategory": "HUBSPOT_DEFINED", "associationTypeId": type_id}],
                    "to": {"id": str(number)}}
                   for name, type_id in (("companyIds", 190), ("dealIds", 214)) for number in linked.get(name) or ()]
        work = Work(call)
        made = work.create(work.portal.object_type("notes", write=True), {"properties": props, "associations": entries})
        return _engagement(work.keep(), made.id, "Successfully created note engagement")


def update_engagement(call: Call) -> str:
    args = call.args
    number, metadata = args["engagementId"], args["metadata"]
    with writing(call, "Error updating HubSpot engagement: "):
        work = Work(call)
        end = next(filter(None, (work.find(name, number) for name in ENGAGEMENTS)), None)
        if end is None:
            raise not_found(f"There is no note, call, email or meeting with the id {shown(number)}.")
        if any(args["associations"].values()):
            raise sentence("This call changes no association: leave associations empty, and use "
                           "hubspot-batch-create-associations to add one.", NOT_TAKEN)
        props = {}
        extra = [name for name in metadata if name != "body" or end.type_name != "notes"]
        if extra:
            keeps, way = ("one text of a note (body)", "") if end.type_name == "notes" else (
                f"no text of {a(_BY_NAME[end.type_name].singular)}", " A text can be written as a note.")
            raise sentence(f"The company's records hold {keeps}, and have no place for metadata.{shown(extra[0])}.{way}")
        if "body" in metadata:
            if not isinstance(metadata["body"], str):
                raise sentence("metadata.body takes a text.", NOT_TAKEN)
            props["hs_note_body"] = _text_of(metadata["body"])
        if "ownerId" in args:
            if end.calendar:
                raise sentence(f"The company's calendar holds of {end} only its day for this door to change (timestamp), "
                               "not ownerId.")
            props["hubspot_owner_id"] = _owner(call, args["ownerId"])
        if "timestamp" in args:
            props["hs_timestamp"] = _at(args["timestamp"])
        work.update(_BY_NAME[end.type_name], {"properties": props}, end)
        return _engagement(work.keep(), end.id, f"Successfully updated engagement {number}")


CHANGES = {"hubspot-batch-create-associations": create_associations, "hubspot-batch-create-objects": create_objects,
           "hubspot-batch-update-objects": update_objects, "hubspot-create-property": create_property,
           "hubspot-update-property": update_property, "hubspot-create-engagement": create_engagement,
           "hubspot-update-engagement": update_engagement}
