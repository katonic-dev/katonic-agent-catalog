"""The 14 tools of the HubSpot door that read.

The product's local server turns each tool into one call of the public API, keeps some keys of the answer and writes
them as one text. Each function here does the same: portal.py and search.py say what the API would answer, and the
function keeps the keys the tool keeps, in the tool's order. A refusal of the API leaves the tool behind the tool's
own prefix, which stands in the call of asking(). README.md says where the vendor's pages leave a choice.
"""

from __future__ import annotations

import re
from typing import Callable

from ..door import Blocks, Call, DoorError
from . import ids, search
from .portal import ObjectType, Portal, portal_for
from .shared import Refused, acting, answer, as_time, asking, not_found, shown, validation

CUT_LIST = ("name", "label", "type", "description", "groupName")  # what hubspot-list-properties keeps of a property
LINKS_ON_A_PAGE = 500  # the limit hubspot-list-associations asks the API for
OWN_TYPE = "2-"        # how the type id of a custom object begins


# ------------------------------------------------------------------ pages
def _paged(results: list, after: str | None) -> dict:
    """Results with the cursor of the next page, where there is one. No link: it would name the vendor's API host."""
    return {"results": results, **({"paging": {"next": {"after": after}}} if after else {})}


def _page(rows: list, id_of: Callable, after: str | None, limit: int) -> tuple[list, str | None]:
    """One page of rows that stand in the order of their ids, and the cursor of the next page.

    Ours: the cursor is the id of the first row of the next page. Any digits are taken, also those of no record.
    """
    if after is not None:
        if not re.fullmatch(r"[0-9]+", after):
            raise validation("after must be the paging.next.after of the page before, a text of digits. It is "
                             f"{shown(after) or 'empty'}.")
        digits = after.lstrip("0")
        first = (len(digits), digits)  # compared as numbers, however many digits were sent
        rows = [row for row in rows if (len(id_of(row)), id_of(row)) >= first]
    return rows[:limit], id_of(rows[limit]) if len(rows) > limit else None


# ------------------------------------------------------------------ who, and in which account
def get_user_details(call: Call) -> Blocks:
    portal = portal_for(call)
    return Blocks([f"- Token Info: {answer(portal.token())}", f"- OwnerInfo: {answer(portal.owner())}",
                   f"- AccountInfo: {answer(portal.account())}"])


# ------------------------------------------------------------------ records
def _linked_types(portal: Portal, names: list) -> list[ObjectType]:
    """The types to give the associations of, each once. The API ignores a name that is no object type."""
    found: dict[str, ObjectType] = {}
    for name in names:
        try:
            portal.type_name(name)
        except Refused:
            continue
        linked = portal.object_type(name)  # refused where the app has no scope to read the type
        found[linked.name] = linked
    return list(found.values())


def list_objects(call: Call) -> str:
    args, portal = call.args, portal_for(call)
    with asking(call, "Error listing HubSpot {objectType}: "):
        kind = portal.object_type(args["objectType"])
        linked = _linked_types(portal, args.get("associations") or [])
        records = [] if args.get("archived") else portal.records(kind)
        page, after = _page(records, lambda record: record.id, args.get("after"), args.get("limit", 100))
        results = []
        for record in page:
            shape = portal.shown(record, args.get("properties"))
            if linked:
                shape["associations"] = {
                    other.name: {"results": [{"id": far, "type": f"{kind.singular}_to_{other.singular}"}
                                             for far, _ in portal.associated(record, other)]} for other in linked}
            results.append(shape)
        return answer(_paged(results, after))


def _check_linked_filters(portal: Portal, body: dict) -> None:
    """Refuse a filter on associations.<type> whose type is none. An empty type is left to the search itself."""
    for name in filter(None, search.association_types(body)):
        try:
            portal.type_name(name)
        except Refused as refused:
            raise validation(f"The filter names {shown(search.ASSOCIATIONS + name)}. {refused.reason}") from None
        portal.object_type(name)  # refused where the app has no scope to read the type


def search_objects(call: Call) -> str:
    portal = portal_for(call)
    body = {name: value for name, value in call.args.items() if name != "objectType"}
    with asking(call, "Error searching HubSpot {objectType}: "):
        kind = portal.object_type(call.args["objectType"])
        _check_linked_filters(portal, body)
        records = {record.id: record for record in portal.records(kind)}

        def associated(record_id: str, type_name: str) -> set | None:
            if not portal.labels(kind, type_name):
                return None
            return {far for far, _ in portal.associated(records[record_id], type_name)}

        try:
            found = search.run([{"id": record.id, "properties": record.values, "createdAt": record.created_at,
                                 "updatedAt": record.updated_at} for record in records.values()],
                               {name: prop.kind for name, prop in kind.props.items()}, kind.searchable, associated,
                               body)
        except search.Problem as problem:
            raise validation(problem.message) from None
        return answer(_paged([portal.shown(records[one["id"]], body.get("properties")) for one in found["results"]],
                             found["after"]))


def batch_read(call: Call) -> str:
    """The records in the order they were asked for, each once. An id of no record is missing without a word."""
    args, portal = call.args, portal_for(call)
    with asking(call, "Error batch reading HubSpot objects: "):
        kind = portal.object_type(args["objectType"])
        asked = (portal.record(kind, one["id"]) for one in args["inputs"])
        found = {record.id: record for record in asked if record is not None}
        now = as_time(call.today)
        return answer({"status": "COMPLETE",
                       "results": [portal.shown(record, args.get("properties"), args.get("propertiesWithHistory"))
                                   for record in found.values()],
                       "startedAt": now, "completedAt": now})


# ------------------------------------------------------------------ properties and custom objects
def list_properties(call: Call) -> str:
    """No property is archived and none is hidden, so archived gives nothing and includeHidden adds nothing."""
    portal = portal_for(call)
    with asking(call, "Error listing HubSpot properties for {objectType}: "):
        kind = portal.object_type(call.args["objectType"])
        props = [] if call.args.get("archived") else kind.props.values()
        return answer({"results": [{name: prop.definition[name] for name in CUT_LIST} for prop in props]})


def get_property(call: Call) -> str:
    portal = portal_for(call)
    with asking(call, "Error retrieving HubSpot property {propertyName} for {objectType}: "):
        return answer(portal.prop(portal.object_type(call.args["objectType"]), call.args["propertyName"]).definition)


def get_schemas(call: Call) -> Blocks:
    return Blocks(["The custom objects of this account. Where a call asks for an object type, use one of these "
                   "names and not the word custom:", answer({"results": portal_for(call).schemas()})])


# ------------------------------------------------------------------ associations
def get_association_definitions(call: Call) -> str:
    portal = portal_for(call)
    with asking(call, "Error retrieving HubSpot association schema definitions: "):
        return answer({"results": portal.labels(call.args["fromObjectType"], call.args["toObjectType"])})


def list_associations(call: Call) -> str:
    """The links of one record. Ours: an id that is no record of the type has none, which gives an empty list."""
    args, portal = call.args, portal_for(call)
    with asking(call, "Error retrieving HubSpot associations: "):
        kind, other = portal.object_type(args["objectType"]), portal.object_type(args["toObjectType"])
        record = portal.record(kind, args["objectId"])
        links = portal.associated(record, other) if record else []
        page, after = _page(links, lambda link: link[0], args.get("after"), LINKS_ON_A_PAGE)
        return answer(_paged([{"toObjectId": int(far), "associationTypes": types} for far, types in page], after))


# ------------------------------------------------------------------ engagements and workflows
def get_engagement(call: Call) -> str:
    portal, number = portal_for(call), call.args["engagementId"]
    with asking(call, "Error retrieving HubSpot engagement: "):
        found = portal.engagement(number)
        if found is None:
            raise not_found(f"There is no note, call, email or meeting with the id {shown(number)}.")
        return answer(found)


def list_workflows(call: Call) -> str:
    acting(call)
    return answer({"results": []})  # the account has none


def get_workflow(call: Call) -> str:
    acting(call)
    with asking(call, "Error retrieving HubSpot workflow (ID: {flowId}): "):
        raise not_found(f"There is no workflow with the id {shown(call.args['flowId']) or '(empty)'}: this account has "
                        "no workflow.")


# ------------------------------------------------------------------ links: no record is read
def get_link(call: Call) -> str:
    """The addresses of pages, put together from the arguments. One wrong request and no address is given."""
    acting(call)
    links, errors, wrong_type = [], [], False
    home = f"https://{call.args['uiDomain']}/contacts/{call.args['portalId']}"
    for page in call.args["pageRequests"]:
        type_id, record_id = page["objectTypeId"], page.get("objectId")
        if type_id not in ids.LINK_TYPES.values() and not type_id.startswith(OWN_TYPE):
            wrong_type = True
            errors.append(f"Invalid objectTypeId: {shown(type_id)}")
        elif page["pagetype"] == "record" and not record_id:
            errors.append(f"objectId is required for record page with objectTypeId: {shown(type_id)}")
        else:
            tail = f"record/{type_id}/{record_id}" if page["pagetype"] == "record" else f"objects/{type_id}"
            links.append({"pagetype": page["pagetype"], "objectTypeId": type_id,
                          **({} if record_id is None else {"objectId": record_id}), "url": f"{home}/{tail}"})
    if errors:
        body: dict = {"errors": errors}
        if wrong_type:
            body["validObjectTypeIds"] = [*ids.LINK_TYPES.values(), "2-x (where x is your custom object ID)"]
        raise DoorError(answer(body), f"No address was made: {errors[0]}.")
    return answer(links)


def feedback_link(call: Call) -> str:
    """The product's answer sends the user to a page of the vendor. This door sends nobody there."""
    acting(call)
    return "This is a simulated account. There is no feedback link here."


READS = {"hubspot-get-user-details": get_user_details, "hubspot-list-objects": list_objects,
         "hubspot-search-objects": search_objects, "hubspot-get-association-definitions": get_association_definitions,
         "hubspot-list-associations": list_associations, "hubspot-batch-read-objects": batch_read,
         "hubspot-list-properties": list_properties, "hubspot-get-property": get_property,
         "hubspot-get-engagement": get_engagement, "hubspot-generate-feedback-link": feedback_link,
         "hubspot-get-schemas": get_schemas, "hubspot-get-link": get_link, "hubspot-list-workflows": list_workflows,
         "hubspot-get-workflow": get_workflow}
