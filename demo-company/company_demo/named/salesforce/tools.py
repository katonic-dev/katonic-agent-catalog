"""The six tools of the Salesforce door that read.

Each answer has the layout of the product's public API (version v67.0). The vendor publishes the names and the
arguments of these tools and not what they answer with, so the layouts are the API's, and README.md says where
this door had to choose.
"""

from __future__ import annotations

from ...config import COMPANY_NAME
from ..door import Call
from . import ids
from .shared import follow, org_for, refuse, the_object
from .soql import QueryError, layout, run_query
from .sosl import run_search

RECENT_LIMIT = 200           # the most records listRecentSobjectRecords gives
ORG_ID = "00D000000000001"   # the id of the org itself: fixed, it is not a record of the company
# What the company does not hold and getUserInfo has to say. The same for every user.
PROFILE, TIMEZONE, LOCALE = "Standard User", "UTC", "en_US"
OWNERS = ("OwnerId", "CreatedById")               # the fields that say whose record it is
ONLY_NAMED = ("Approver__c", "Split_With__c")     # these name a user who neither owns the record nor wrote on it


def _field(field) -> dict:
    return {"name": field.name, "label": field.label, "type": field.type, "custom": field.custom,
            "nillable": field.nillable, "createable": field.createable, "updateable": field.updateable,
            "filterable": field.filterable, "sortable": field.sortable, "nameField": field.name_field,
            "picklistValues": [{"value": value, "label": value, "active": True} for value in field.picklist],
            "referenceTo": list(field.reference_to), "relationshipName": field.relationship_name or None,
            "inlineHelpText": field.help or None}


def _summary(sobject) -> dict:
    return {"name": sobject.name, "label": sobject.label, "labelPlural": sobject.label_plural,
            "keyPrefix": sobject.key_prefix, "custom": sobject.custom, "description": sobject.description,
            "createable": sobject.createable, "updateable": sobject.updateable, "deletable": sobject.deletable,
            "parents": [field.relationship_name for field in sobject.fields.values() if field.relationship_name],
            "children": list(sobject.children)}


def _describe(sobject) -> dict:
    return {"name": sobject.name, "label": sobject.label, "labelPlural": sobject.label_plural,
            "keyPrefix": sobject.key_prefix, "custom": sobject.custom, "description": sobject.description,
            "createable": sobject.createable, "updateable": sobject.updateable, "deletable": sobject.deletable,
            "queryable": True, "searchable": sobject.searchable,
            "fields": [_field(field) for field in sobject.fields.values()],
            "childRelationships": [{"childSObject": child.child, "field": child.field, "relationshipName": child.name}
                                   for child in sobject.children.values()],
            "guidance": list(sobject.guidance)}


def get_object_schema(call: Call) -> dict:
    """Without an argument the objects of the org; with an object's name, its fields and relationships."""
    org = org_for(call)
    name = call.args.get("object-name")
    if name is None or not name.strip():
        return {"objects": [_summary(org.sobject(each)) for each in org.names()]}
    return _describe(the_object(org, name))


def soql_query(call: Call) -> dict:
    org = org_for(call)
    try:
        return run_query(org, call.args["query"])
    except QueryError as problem:
        raise refuse(problem.code, problem.message) from None


def find(call: Call) -> dict:
    org = org_for(call)
    try:
        return run_search(org, call.args["search"])
    except QueryError as problem:
        raise refuse(problem.code, problem.message) from None


def get_user_info(call: Call) -> dict:
    """Who the door runs as: what the company holds on the employee, and the fixed facts README.md names."""
    org = org_for(call)
    row = org.row("User", ids.to_sf("User", org.user_key))
    boss = org.row("User", row["ManagerId"]) if row["ManagerId"] else None
    position = call.store.data["rg_positions"].get(row["Position__c"]) or {}
    answer = {"user_id": row["Id"], "name": row["Name"], "username": org.user_key}
    if row.get("Email"):
        answer["email"] = row["Email"]
    answer.update({
        "title": row["Title"], "department": row["Department"], "profile": PROFILE, "role": position.get("title"),
        "manager": {"id": boss["Id"], "name": boss["Name"]} if boss else None,
        "organization_id": ids.full(ORG_ID), "organization_name": COMPANY_NAME,
        "local_time": f"{org.today.isoformat()}T00:00:00.000+0000", "timezone": TIMEZONE, "locale": LOCALE,
        "is_active": row["IsActive"], "external_id": org.user_key,
        "record": layout(org, "User", [row])["records"][0]})
    return answer


def _owners(sobject) -> list:
    """The fields that say whose record it is."""
    return [name for name in OWNERS if name in sobject.fields]


def _user_fields(sobject) -> list:
    """The fields that name a user who owns the record or wrote something on it."""
    return [field.name for field in sobject.fields.values()
            if "User" in field.reference_to and field.name not in ONLY_NAMED]


def _of_user(org, sobject, me: str) -> list:
    """The records of an object that are the user's: the user owns them or wrote something on them.

    A record without an owner of its own (a line, a contact, a case) also belongs to whoever owns the record it
    hangs on. An object that has neither (a product, a price) gives nothing: those records are nobody's.
    """
    rows = org.rows(sobject.name)
    if sobject.name == "User":
        return [row for row in rows if ids.same(row["Id"], me) or ids.same(row.get("ManagerId"), me)]

    def names_me(row, names) -> bool:
        return any(ids.same(row.get(name), me) for name in names)

    above = set()   # the ids of the user's own records that this object can hang on
    links = []
    if not _owners(sobject):
        links = [field for field in sobject.fields.values() if field.reference_to and "User" not in field.reference_to]
        for target in {target for field in links for target in field.reference_to}:
            owners = _owners(org.sobject(target))
            if owners:
                above.update(row["Id"] for row in org.rows(target) if names_me(row, owners))
    by_user = _user_fields(sobject)
    return [row for row in rows if names_me(row, by_user) or any(row.get(field.name) in above for field in links)]


def _latest(sobject, row: dict, today: str) -> str:
    """The latest date a record carries that is not after today, as text; empty when it carries none."""
    best = ""
    for field in sobject.fields.values():
        value = row.get(field.name) if field.type in ("date", "datetime") else None
        if isinstance(value, str) and value[:10] <= today and value > best:
            best = value
    return best


def list_recent(call: Call) -> dict:
    """The user's records of one object, newest first. The company keeps no log of what a user looked at."""
    org = org_for(call)
    sobject = the_object(org, call.args["sobject-name"])
    today = org.today.isoformat()
    mine = _of_user(org, sobject, ids.to_sf("User", org.user_key))
    mine.sort(key=lambda row: (_latest(sobject, row, today), row["Id"]), reverse=True)
    return layout(org, sobject.name, mine[:RECENT_LIMIT])


def get_related(call: Call) -> dict:
    org = org_for(call)
    sobject, rows, _ = follow(org, call.args["sobject-name"], call.args["id"], call.args["relationship-path"])
    return layout(org, sobject.name, rows)


READS = {"getObjectSchema": get_object_schema, "soqlQuery": soql_query, "find": find, "getUserInfo": get_user_info,
         "listRecentSobjectRecords": list_recent, "getRelatedRecords": get_related}
