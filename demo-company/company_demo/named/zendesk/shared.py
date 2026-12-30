"""What the parts of the Zendesk door share: who acts, every refusal in the product's layout, times and texts.

refusal() is the only place that builds the body of a refusal. The shared code of the named doors calls it, and so do
the helpers below: raise what they give. Each takes the call first, a call of a route or of a tool with its own handler.
"""

from __future__ import annotations

import logging
import re

from ..door import Call, load_spec
from ..routes import Fault, RouteCall, RouteError, call_of_tool, fault_of
from ..support_records import (DEPARTMENT, TICKETS, as_html, as_text, card_endings, clean, has_inbox_seat,  # noqa: F401
                               latest_moment, masked, plain_text, spaced, stamp, team_named, teammates, unix)
from ..support_records import moment as from_unix  # noqa: F401  (moment is the name of an argument here)

log = logging.getLogger("demo-company.named.zendesk")

DEFAULT_USER = "EMP-3043"  # the customer service lead: the one administrator, and who acts when nobody is named
LOCALE = "en-gb"           # the one language of the help centre
_ROUTES = load_spec("zendesk")["api"]["routes"]
_HELP_CENTRE = {ident for ident, record in _ROUTES.items() if record["path"].startswith(("api/v2/help_center/", "api/v2/guide/"))}
_CHANGES = {ident for ident, record in _ROUTES.items() if record["effect"] == "change"}
_TICKET_BODIES = ("CreateTicket", "UpdateTicket")
_MOVES_ONLY = ("UpdateArticle", "UpdateArticleByLocale")
_NUMBERED = {ident for ident, record in _ROUTES.items() if (record.get("paging") or {}).get("styles") == ["offset"]}
_OF_THE_TRANSLATION = ("article.title", "article.body", "article.draft", "article.locale")
_CHATS = ("ListChats", "ShowChat")

_SEND_FALSE = "send it as false or leave it out"
_WHY_NOT_SERVED = {
    "include": "no side data here", "permission_set": "no custom roles are kept",
    "phone_number_ids": "the company records no phone numbers", "limit": "use per_page",
    "page": "the answer is one record", "sort_order": "the answer is one record",
    "locale": f"send it as {LOCALE} or leave it out",
    **dict.fromkeys(("include_boundary_indicators", "include_item_cursors", "include_inline_images", "active_forms_count",
                     "creator", "include_anonymous_availability", "async"), _SEND_FALSE)}


# ------------------------------------------------------------------ who acts
def accepts(ctx, user: str) -> bool:
    """Whom the door acts as: the employees of customer service, and nobody else."""
    return user in teammates(ctx.store)


def acting(call: Call | RouteCall) -> str:
    """The key of the employee a call acts as. The first thing a handler of a tool asks."""
    call = _of_a_route(call)
    user = call.option("user") or DEFAULT_USER
    if not accepts(call.ctx, user):
        raise fault_of(call, "unknown_user", _no_such_employee(user), user, value=user)
    return user


def administrator(call: Call | RouteCall) -> str:
    """The acting employee, who has to be the administrator. Call it before anything else is looked at."""
    user = acting(call)
    if user != DEFAULT_USER:
        raise not_permitted(call, f"Only an administrator may do this. {user} is an agent; {DEFAULT_USER} is the "
                                  "administrator.")
    return user


def _no_such_employee(user: str) -> str:
    return (f"{user} is not an employee of customer service. Name one of its 19 employees, such as EMP-3384, or nobody: "
            f"then the door acts as {DEFAULT_USER}.")


def _of_a_route(call: Call | RouteCall) -> RouteCall:
    return call if isinstance(call, RouteCall) else call_of_tool(call)


# ------------------------------------------------------------------ times
def when(moment) -> str | None:
    """A time of the company, read as UTC, as the product writes one: 2026-11-30T08:30 is 2026-11-30T08:30:00Z."""
    if not moment:
        return None
    text = str(moment)
    text = text if len(text) > 10 else f"{text}T00:00"
    return f"{text}Z" if len(text) > 16 else f"{text}:00Z"


def now(call: Call | RouteCall) -> str:
    """The door's "now", as the company writes a time: the minute after the latest moment held on any ticket, or the
    start of the company's date where that is later. It is also the time of a new ticket. Never the real clock."""
    held = [latest_moment(TICKETS, ticket) for ticket in call.store.data[TICKETS].values()]
    return stamp(max((moment for moment in held if moment), key=unix, default=None), call.today)


# ------------------------------------------------------------------ the refusals of the door's own code
def not_found(call, sentence: str) -> RouteError:
    """No such record. The sentence goes into the list of calls: the body keeps the product's short text."""
    return fault_of(_of_a_route(call), "not_found", sentence)


def not_there(call, sentence: str) -> RouteError:
    """The same for a tool with a handler of its own: nothing of the product answers there, so the body says why."""
    return fault_of(_of_a_route(call), "not_found", sentence, told=True)


def not_permitted(call, sentence: str) -> RouteError:
    return fault_of(_of_a_route(call), "not_permitted", sentence)


def bad_value(call, name: str, value, sentence: str, place: str = "query") -> RouteError:
    """A value of a parameter, or of a field with place="body", that the route does not take."""
    return fault_of(_of_a_route(call), "bad_value", sentence, name, place=place, value=value)


def bad_page(call, sentence: str) -> RouteError:
    """What cannot be paged or sorted so."""
    return fault_of(_of_a_route(call), "bad_page", sentence, place="query")


def bad_search(call, sentence: str) -> RouteError:
    return fault_of(_of_a_route(call), "bad_search", sentence, "query", place="query")


def past_the_search(call, sentence: str) -> RouteError:
    return fault_of(_of_a_route(call), "past_the_search", sentence, "page", place="query")


def help_centre(call, details: dict[str, list[str]]) -> RouteError:
    """Several fields of a help centre route at once: the name of each and its sentences."""
    return fault_of(_of_a_route(call), "help_centre", _sentences(details), next(iter(details)), place="body",
                    details=details)


def invalid(call, details: dict[str, list[dict]]) -> RouteError:
    """A ticket that is not valid: for each field its entries, as entry() and field_entry() make them."""
    told = {name: [entry["description"] for entry in entries] for name, entries in details.items()}
    return fault_of(_of_a_route(call), "invalid", _sentences(told), next(iter(details)), place="body", details=details)


def entry(kind: str, sentence: str) -> dict:
    """An entry of invalid() for a field of the ticket. kind is blank or invalid."""
    return {"type": kind, "description": sentence}


def field_entry(kind: str, title: str, sentence: str, ident: int, field_type: str) -> dict:
    """An entry of invalid() for a ticket field: it stands under the name base. field_type is FieldTagger or FieldText."""
    return {"type": kind, "description": f"{title}: {sentence}", "error": None, "ticket_field_id": ident,
            "ticket_field_type": field_type}


def closed_ticket(call, sentence: str) -> RouteError:
    return fault_of(_of_a_route(call), "closed_ticket", sentence, "status", place="body")


def conflict(call, sentence: str) -> RouteError:
    """The ticket was changed after the caller read it."""
    return fault_of(_of_a_route(call), "conflict", sentence)


def _sentences(details: dict[str, list[str]]) -> str:
    return " ".join(sentence for sentences in details.values() for sentence in sentences)


# ------------------------------------------------------------------ the layouts
def refusal(fault: Fault) -> RouteError:
    """What refuses a call, in the product's layout. The reason goes into the list of calls."""
    status, body, reason = _LAYOUTS[fault.kind](fault, _reason(fault))
    return RouteError(status, body, reason, {"Allow": ", ".join(fault.allow)} if fault.allow else None)


def _plain(name: str) -> str:
    """The name of a parameter or a field without its place in a list: include, and not include[0]."""
    return re.sub(r"\[[0-9]*\]", "", name) or "body"


def _reason(fault: Fault) -> str:
    """Our sentence for a refusal of the shared code, where the door says more or says it shorter."""
    name = _plain(fault.name)
    if fault.kind == "unknown_user":
        return _no_such_employee(fault.name)
    if fault.kind == "no_route":
        return "This door has no such path."
    if fault.kind == "read_only" and fault.route in _CHANGES and "serves only the routes that read." in fault.reason:
        return "This address only reads. Use the address under rest to change records."
    if fault.kind == "bad_cursor":
        return "This is not a cursor of this list with the same parameters and page size."
    if fault.kind == "not_served":
        return f"This door does not serve the parameter {name}: {_WHY_NOT_SERVED.get(name, 'leave it out')}."
    if fault.kind == "unknown_field" and fault.route in _MOVES_ONLY and name in _OF_THE_TRANSLATION:
        return ("This route moves an article only. Send title, body and draft to UpdateTranslation "
                "(C_helpcenter_updateTranslation).")
    if fault.kind == "missing" and fault.place in ("query", "body"):
        return f"{'Parameter' if fault.place == 'query' else 'Field'} {name} is missing."
    if fault.route in _NUMBERED and _asks_for_a_cursor(fault):
        return "This list has numbered pages only. Send page and per_page."
    if fault.kind == "bad_value" and name == "include":
        return re.sub(r"\[[0-9]+\] must be one of: ", " takes ", fault.reason)
    return fault.reason


def _asks_for_a_cursor(fault: Fault) -> bool:
    """Whether a refused parameter is a page by cursor: page[size] in an address, {"size": 5} as the page of a tool."""
    return fault.kind == "bad_value" and fault.place == "query" and (
        fault.name.startswith("page[") or (fault.name == "page" and fault.detail.get("value", "").startswith("{")))


def _titled(title: str):
    return lambda fault, reason: (fault.status, {"error": {"title": title, "message": reason}}, reason)


def _described(error: str, text: str | None = None):
    """The layout with error and description. text is the product's own short text, where it keeps to one."""
    return lambda fault, reason: (fault.status, {"error": error, "description": text or reason}, reason)


def _no_key(fault: Fault, reason: str):
    return fault.status, {"error": {"title": "Unauthorized", "message": "Send the company's key as a Bearer token."}}, reason


def _wrong_key(fault: Fault, reason: str):
    """A Bearer token is told what is wrong. The product tells the other forms nothing, so the log says it."""
    says = "This key is not the company's key."
    if fault.form == "bearer":
        return fault.status, {"error": "invalid_token", "error_description": says}, says
    if fault.form == "basic" and fault.route in _CHATS:
        says = "The chat routes take a Bearer token only."
    elif "user_form" in fault.detail:
        says = (f"Basic needs the user part {DEFAULT_USER}/token, with an employee's id before the slash, and the key as "
                "password.")
    log.warning("The Zendesk door refused a key. %s", says)
    return fault.status, {"error": "Couldn't authenticate you"}, says


def _unknown_user(fault: Fault, reason: str):
    return fault.status, {"error": "Couldn't authenticate you"}, reason


def _not_found(fault: Fault, reason: str):
    """The product keeps to its short text. A tool with a handler of its own tells our sentence (not_there)."""
    text = reason if fault.detail.get("told") else "Not found"
    return fault.status, {"error": "RecordNotFound", "description": text}, reason


def _bad_page(fault: Fault, reason: str):
    return 400, {"errors": [{"code": "InvalidPaginationParameter", "title": reason}]}, reason


def _bad_cursor(fault: Fault, reason: str):
    return fault.status, {"errors": [{"code": "InvalidPaginationParameter", "title": f"{fault.name} is not valid"}]}, reason


def _parameter(fault: Fault, reason: str):
    """A parameter or a field that is bad, lacks, is unknown or is not served: by its name, its place and its route."""
    if fault.kind == "bad_value" and re.fullmatch(r"(?s)page|per_page|page\[.*|sort", fault.name):
        if fault.name == "page[size]" and fault.route not in _NUMBERED:
            reason = "page[size] must be a positive integer <= 100"
            reason += f"; got {fault.detail['value']}" if "value" in fault.detail else ""
        return _bad_page(fault, reason)
    name = _plain(fault.name)
    if fault.route in _HELP_CENTRE:
        return 400, {"errors": {name.removeprefix("article.").removeprefix("translation."): [reason]}}, reason
    if fault.route in _TICKET_BODIES and fault.place == "body":
        kind = "blank" if fault.kind == "missing" else "invalid"
        return 422, _record_invalid({name.removeprefix("ticket."): [entry(kind, reason)]}), reason
    value = f": {fault.detail['value']}" if "value" in fault.detail else ""
    return 400, {"error": f"Invalid {name} parameter{value}", "description": reason}, reason


def _record_invalid(details: dict) -> dict:
    return {"error": "RecordInvalid", "description": "Record validation errors", "details": details}


def _invalid(fault: Fault, reason: str):
    return fault.status, _record_invalid(fault.detail["details"]), reason


def _closed_ticket(fault: Fault, reason: str):
    text = "One of the updates to a closed ticket was rejected"
    return fault.status, _record_invalid({"status": [{"description": text}]}), reason


def _help_centre(fault: Fault, reason: str):
    return fault.status, {"errors": fault.detail["details"]}, reason


def _fault(fault: Fault, reason: str):
    """A fault of the door. The kind of the failure is in the list of calls and the log, not in the body."""
    shown = "The door failed on this call." if reason.startswith("The door failed on this call") else reason
    return fault.status, {"error": {"title": "Internal error", "message": shown}}, reason


_LAYOUTS = {
    "no_key": _no_key, "wrong_key": _wrong_key, "unknown_user": _unknown_user,
    "no_route": _described("InvalidEndpoint", "Not found"), "wrong_method": _described("InvalidEndpoint", "Not found"),
    "read_only": _titled("Forbidden"), "not_permitted": _described("Forbidden"),
    "not_found": _not_found,
    "bad_value": _parameter, "not_served": _parameter, "missing": _parameter, "unknown_field": _parameter,
    "bad_page": _bad_page, "bad_cursor": _bad_cursor,
    "not_json": _titled("Invalid JSON"), "too_large": _titled("Request too large"),
    "repeated_key": _described("IdempotentRequestError", "Request parameters don't match the given idempotency key"),
    "conflict": _described("UpdateConflict"), "bad_search": _described("invalid"),
    "past_the_search": _described("Insufficient Resource Error"), "help_centre": _help_centre,
    "invalid": _invalid, "closed_ticket": _closed_ticket, "fault": _fault}
