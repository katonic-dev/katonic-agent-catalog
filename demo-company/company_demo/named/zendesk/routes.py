"""The routes of the Zendesk door that are built, by the id the spec records. Each is short: the records come from the
file of their subject, the order and the page from paging.py, every refusal from shared.py. The routes of the help centre,
of the chats, of the voice channel and of the search stand in helpcentre.py, channels.py and search.py, those that change
something in ticket_changes.py and article_changes.py."""

from __future__ import annotations

from . import article_changes, channels, desk, helpcentre, ids, people, search, ticket_changes, trail
from .fields import FIELDS, field_of, ticket_field
from .paging import page_of, sorted_as_asked, text_key, whole_list
from .shared import acting, administrator, not_found, when
from .tickets import audits, columns, comment, comments, side_data, side_data_of_comments, ticket, tickets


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


# ------------------------------------------------------------------ the trail of a ticket: audits and metrics
def list_audits_for_ticket(call):
    """filter_events cuts the events: an audit shows those of the asked types, and one that holds none is not listed."""
    record, wanted = _of_a_ticket(call), set(call.query.get("filter_events") or trail.EVENT_TYPES)
    rows = [held for held in audits(record) if wanted & trail.event_types(held)]
    rows = sorted_as_asked(call, rows, {"created_at": lambda held: when(held.at)}, lambda held: held.id, alone="created_at")
    return page_of(call, rows, "audits", lambda held: trail.audit(call, record, held, wanted),
                   lambda shown: trail.side_data_of_audits(call, [(record, held) for held in shown], _asked(call)))


def show_ticket_audit(call):
    record, ident = _of_a_ticket(call), call.path["ticket_audit_id"]
    held = next((held for held in audits(record) if held.id == ident), None)
    if held is None:
        raise not_found(call, f"There is no audit with the id {ident} on the ticket {call.path['ticket_id']}.")
    return {"audit": trail.audit(call, record, held)}


def list_ticket_audits(call):
    """The audits of all tickets, the oldest first. It has paging by cursor only, and a layout of its own."""
    administrator(call)
    rows = sorted(((record, held) for record in tickets(call.store) for held in audits(record)),
                  key=lambda row: (when(row[1].at), row[1].id))
    return page_of(call, rows, "audits", lambda row: trail.audit(call, *row))


def show_ticket_metrics_by_ticket(call):
    return {"ticket_metric": trail.metric(call, _of_a_ticket(call)["id"])}


def list_ticket_metrics(call):
    """The newest ticket comes first."""
    by = {name: column for name, column in columns(call.store).items() if name in ("id", "created_at", "updated_at")}
    newest = sorted(tickets(call.store), key=lambda record: (by["created_at"](record), by["id"](record)), reverse=True)
    return page_of(call, sorted_as_asked(call, newest, by, by["id"]), "ticket_metrics",
                   lambda record: trail.metric(call, record["id"]))


def show_ticket_metrics(call):
    key = ids.metric_key(call.store, call.path["ticket_metric_id"])
    if key is None:
        raise not_found(call, f"There is no ticket metric with the id {call.path['ticket_metric_id']}.")
    return {"ticket_metric": trail.metric(call, key)}


# ------------------------------------------------------------------ the lists of the desk
def _view(call):
    held = desk.view_of(call.store, call.path["view_id"])
    if held is None:
        raise not_found(call, f"There is no view with the id {call.path['view_id']}.")
    return held


def list_views(call):
    """Every view is active and open to everyone, so none is personal, inactive or of one group."""
    query, rows = call.query, desk.views(call.store)
    if query.get("access") == "personal" or query.get("active") is False or "group_id" in query:
        rows = []
    by = {"position": lambda held: held.number, "title": lambda held: text_key(held.title), "created_at": lambda held: None,
          "updated_at": lambda held: None}
    rows = sorted_as_asked(call, rows, {**by, "alphabetical": by["title"]}, by["position"], falls=("created_at", "updated_at"))
    return page_of(call, rows, "views", lambda held: desk.view(call, held))


def show_view(call):
    return {"view": desk.view(call, _view(call))}


def list_tickets_from_view(call):
    """Without sort_by the order is the view's own, by id, whatever sort_order says. A column sorts downwards."""
    by = desk.view_columns(call.store)
    rows = sorted_as_asked(call, desk.tickets_of(call.store, _view(call)), by, by["nice_id"], falls=by, turns=False)
    return page_of(call, rows, "tickets", lambda record: ticket(call, record["id"]))


def list_macros(call):
    if call.query.get("access") == "agents":
        administrator(call)
    return desk.nothing(call, "macros")


def list_sla_policies(call):
    administrator(call)
    return whole_list("sla_policies", [desk.sla_policy(call)])


def show_sla_policy(call):
    administrator(call)
    if call.path["sla_policy_id"] != ids.SLA_POLICY:
        raise not_found(call, f"There is no SLA policy with the id {call.path['sla_policy_id']}.")
    return {"sla_policy": desk.sla_policy(call)}


def list_queues(call):
    """No paging field stands here: the reference prints none."""
    administrator(call)
    return {"queues": []}


def list_requests(call):
    """The product shows a caller the requests he made himself. The door acts as an employee, who made none."""
    return desk.nothing(call, "requests", _asked(call))


def show_request(call):
    raise not_found(call, "The door acts as an employee, who made no request.")


def list_satisfaction_ratings(call):
    administrator(call)
    return desk.nothing(call, "satisfaction_ratings")


ROUTES = {
    **ticket_changes.ROUTES, **article_changes.ROUTES,
    "ListTickets": list_tickets, "ShowTicket": show_ticket, "ListTicketComments": list_ticket_comments,
    "ListTicketFields": list_ticket_fields, "ShowTicketField": show_ticket_field,
    "ListUsers": list_users, "ShowUser": show_user, "ShowCurrentUser": show_current_user,
    "ListOrganizations": list_organizations, "ShowOrganization": show_organization,
    "ListGroups": list_groups, "ShowGroupById": show_group,
    "ListAuditsForTicket": list_audits_for_ticket, "ShowTicketAudit": show_ticket_audit,
    "ListTicketAudits": list_ticket_audits, "ShowTicketMetricsByTicket": show_ticket_metrics_by_ticket,
    "ListTicketMetrics": list_ticket_metrics, "ShowTicketMetrics": show_ticket_metrics,
    "ListViews": list_views, "ShowView": show_view, "ListTicketsFromView": list_tickets_from_view,
    "ListMacros": list_macros, "ListSLAPolicies": list_sla_policies, "ShowSLAPolicy": show_sla_policy,
    "ListQueues": list_queues, "ListRequests": list_requests, "ShowRequest": show_request,
    "ListSatisfactionRatings": list_satisfaction_ratings, "ListSearchResults": search.list_search_results,
    # one function for both spellings of an address, with the language and without
    **dict.fromkeys(("ListArticles", "ListArticlesByLocale"), helpcentre.list_articles),
    **dict.fromkeys(("ShowArticle", "ShowArticleByLocale"), helpcentre.show_article),
    **dict.fromkeys(("ListArticlesInSection", "ListArticlesInSectionByLocale"), helpcentre.list_articles_in_section),
    **dict.fromkeys(("ListSections", "ListSectionsByLocale"), helpcentre.list_sections),
    **dict.fromkeys(("ShowSection", "ShowSectionByLocale"), helpcentre.show_section),
    **dict.fromkeys(("ListCategories", "ListCategoriesByLocale"), helpcentre.list_categories),
    **dict.fromkeys(("ShowCategory", "ShowCategoryByLocale"), helpcentre.show_category),
    "ListTranslations": helpcentre.list_translations, "ShowTranslation": helpcentre.show_translation,
    "ListHelpCenterLocales": helpcentre.list_locales, "ListPermissionGroups": helpcentre.list_permission_groups,
    "ListUserSegments": helpcentre.list_user_segments,
    "ListChats": channels.list_chats, "ShowChat": channels.show_chat, "ShowAccountOverview": channels.account_overview,
    "ShowCurrentQueueActivity": channels.current_queue_activity}
