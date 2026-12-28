"""The routes of the Zendesk door that are built, by the id the spec records. Each is short: the records come from the
file of their subject, the order and the page from paging.py, every refusal from shared.py. pending.py holds the rest."""

from __future__ import annotations

from . import ids, pending, people
from .fields import FIELDS, field_of, ticket_field
from .paging import page_of, sorted_as_asked, text_key
from .shared import acting, not_found
from .tickets import columns, comment, comments, side_data, side_data_of_comments, ticket, tickets


def _asked(call) -> list:
    """The names of side data that the call asks for."""
    return call.query.get("include") or []


def _same_key(asked: str | None, key: str) -> bool:
    """Whether an outside id is this key, upper and lower case alike. Without one every record fits."""
    return asked is None or asked.casefold() == key.casefold()


def _of_a_ticket(call) -> dict:
    """The company's record of the ticket that the path names."""
    key = ids.ticket_key(call.store, call.path["ticket_id"])
    if key is None:
        raise not_found(call, f"There is no ticket with the id {call.path['ticket_id']}.")
    return call.store.data["su_tickets"][key]


# ------------------------------------------------------------------ tickets
def list_tickets(call):
    rows = [record for record in tickets(call.store) if _same_key(call.query.get("external_id"), record["id"])]
    if call.query.get("support_type_scope") == "ai_agent":  # no ticket of the company is one of a machine
        rows = []
    by = columns(call.store)
    return page_of(call, sorted_as_asked(call, rows, by, by["id"]), "tickets", lambda record: ticket(call, record["id"]),
                   lambda shown: side_data(call, shown, _asked(call)))


def show_ticket(call):
    record = _of_a_ticket(call)
    return {"ticket": ticket(call, record["id"]), **side_data(call, [record], _asked(call))}


def list_ticket_comments(call):
    record = _of_a_ticket(call)
    rows = sorted_as_asked(call, comments(record), {"created_at": lambda said: said.at}, lambda said: said.id,
                           alone="created_at")
    return page_of(call, rows, "comments", lambda said: comment(call, record, said),
                   lambda shown: side_data_of_comments(call, shown, _asked(call)))


# ------------------------------------------------------------------ ticket fields
def list_ticket_fields(call):
    rows = [field for field in FIELDS if not (call.query.get("only_system_fields") and field.source)]
    by = {"id": lambda field: field.number, "position": FIELDS.index, "title": lambda field: text_key(field.title)}
    return page_of(call, sorted_as_asked(call, rows, by, by["id"]), "ticket_fields", lambda field: ticket_field(call, field))


def show_ticket_field(call):
    field = field_of(call.path["ticket_field_id"])
    if field is None:
        raise not_found(call, f"There is no ticket field with the id {call.path['ticket_field_id']}.")
    return {"ticket_field": ticket_field(call, field)}


# ------------------------------------------------------------------ users, organizations, groups
def _by_name(ident, name) -> dict:
    """The columns of a list of people, organizations or groups. The company holds no date of theirs."""
    return {"id": ident, "name": lambda key: text_key(name(key)), "created_at": lambda key: None, "updated_at": lambda key: None}


def list_users(call):
    store, roles = call.store, call.query.get("role")
    rows = [key for key in people.users(store) if _same_key(call.query.get("external_id"), key)
            and (roles is None or people.role_of(store, key) in roles)]
    by = _by_name(ids.user_id, lambda key: people.person(store, key)["name"])
    return page_of(call, sorted_as_asked(call, rows, by, ids.user_id), "users", lambda key: people.user(call, key),
                   lambda shown: people.side_data_of_users(call, shown, _asked(call)))


def show_user(call):
    key = ids.user_key(call.store, call.path["user_id"])
    if key is None:
        raise not_found(call, f"There is no user with the id {call.path['user_id']}.")
    return {"user": people.user(call, key), **people.side_data_of_users(call, [key], _asked(call))}


def show_current_user(call):
    key = acting(call)
    return {"user": {**people.user(call, key), "authenticity_token": None},
            **people.side_data_of_users(call, [key], _asked(call))}


def list_organizations(call):
    by = _by_name(ids.organization_id, lambda key: call.store.data["rg_customers"][key]["name"])
    rows = sorted_as_asked(call, people.organizations(call.store), by, ids.organization_id)
    return page_of(call, rows, "organizations", lambda key: people.organization(call, key))


def show_organization(call):
    key = ids.organization_key(call.store, call.path["organization_id"])
    if key is None:
        raise not_found(call, f"There is no organization with the id {call.path['organization_id']}.")
    return {"organization": people.organization(call, key)}


def list_groups(call):
    """exclude_deleted changes nothing: no group of the company is deleted."""
    by = _by_name(ids.group_id, lambda key: call.store.data["su_teams"][key]["name"])
    rows = sorted_as_asked(call, people.groups(call.store), by, ids.group_id)
    return page_of(call, rows, "groups", lambda key: people.group(call, key),
                   lambda shown: people.side_data_of_groups(call, shown, _asked(call)))


def show_group(call):
    key = ids.group_key(call.store, call.path["group_id"])
    if key is None:
        raise not_found(call, f"There is no group with the id {call.path['group_id']}.")
    return {"group": people.group(call, key), **people.side_data_of_groups(call, [key], _asked(call))}


ROUTES = {
    **pending.ROUTES,
    "ListTickets": list_tickets, "ShowTicket": show_ticket, "ListTicketComments": list_ticket_comments,
    "ListTicketFields": list_ticket_fields, "ShowTicketField": show_ticket_field,
    "ListUsers": list_users, "ShowUser": show_user, "ShowCurrentUser": show_current_user,
    "ListOrganizations": list_organizations, "ShowOrganization": show_organization,
    "ListGroups": list_groups, "ShowGroupById": show_group}
