"""The search of the Zendesk door: tickets, users, organizations and groups, by the product's search language.

A term is either served or the whole search is refused, with the term named: nothing is skipped. terms.py cuts the query.
Here each keyword says which types have it, which signs it takes and what its value asks of a record. A record is found
by its type and the company's key, and looked at through the same functions that make the answers, so the search never
finds what an answer does not show.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable

from . import ids, people
from .fields import CHANNELS, OF_THE_COMPANY, PRIORITIES, STATUSES, field_of, shown, status_of, value_of, words as options
from .paging import ordered, page_of, sorted_as_asked
from .shared import TICKETS, acting, bad_search, bad_value, masked, unix, when
from .terms import Term, a_day, date_test, follow, terms, words
from .tickets import columns, comments, group_key, side_data, submitter, ticket, tickets, updated_at

TYPES = ("ticket", "user", "organization", "group")
_COMPARE = {":": lambda held, asked: held == asked, "<": lambda held, asked: held < asked,
            "<=": lambda held, asked: held <= asked, ">": lambda held, asked: held > asked,
            ">=": lambda held, asked: held >= asked}
_SHOW = {"ticket": ticket, "user": people.user, "organization": people.organization, "group": people.group}
_IDENT = {"ticket": ids.ticket_id, "user": ids.user_id, "organization": ids.organization_id, "group": ids.group_id}


@dataclass(frozen=True)
class Keyword:
    """read(call, term) gives the test of a record, or refuses the value. A test takes the type and the key of a record
    of one of these types."""

    types: tuple
    read: Callable
    compares: bool = False   # it takes < <= > >= as well as :


# ------------------------------------------------------------------ what a value may be
def _one_of(call, term: Term, served) -> str:
    value = term.value.lower()
    if term.open or value not in served:
        raise bad_search(call, f"{term.shown}: {term.keyword} takes {', '.join(served)}.")
    return value


def _whole(call, term: Term) -> str:
    if term.open:
        raise bad_search(call, f"{term.shown}: {term.keyword} takes a whole value, without *.")
    return term.value.casefold()


def _text_test(call, term: Term):
    """Whether a text holds the words of the value, one after the other."""
    looked = words(term.value)
    if not looked:
        raise bad_search(call, f"{term.shown} holds no letter and no digit to look for.")
    return lambda text: follow(text, looked, term.open)


def _no_company_key(call, term: Term) -> None:
    """The company's key stands in external_id. The product takes ids here, so the sentence gives the id."""
    if not re.fullmatch(r"(emp|cnt|cus|team)-[0-9]+", term.value, re.I):
        return
    store, key = call.store, term.value.upper()
    ident = (ids.user_id(key) if people.is_user(store, key)
             else ids.organization_id(key) if key in store.data["rg_customers"]
             else ids.group_id(key) if key in store.data["su_teams"] else None)
    told = f"Its id is {ident}." if ident else "No user, organization or group has it."
    raise bad_search(call, f"{term.shown}: {key} is a key of the company, and {term.keyword} takes an id or a name. {told}")


def _meant(call, term: Term, keys: list[str], ident, name) -> set:
    """The keys that a value names: by the word none, by an id, or by the words of a name. None stands for nobody."""
    if term.value.lower() == "none" and not term.open:
        return {None}
    _no_company_key(call, term)
    if re.fullmatch(r"[0-9]+", term.value) and not term.open:
        return {key for key in keys if str(ident(key)) == term.value}
    test = _text_test(call, term)
    return {key for key in keys if test(name(key))}


def _persons_meant(call, term: Term) -> set:
    store = call.store
    if term.value.lower() == "me" and not term.open:
        return {acting(call)}
    if "@" in term.value:
        address = _whole(call, term)
        return {key for key, held in store.data["su_contacts"].items() if (held["email"] or "").casefold() == address}
    return _meant(call, term, people.users(store), ids.user_id, lambda key: people.person(store, key)["name"])


# ------------------------------------------------------------------ the keywords
def _ticket(call, key: str) -> dict:
    return call.store.data[TICKETS][key]


def _type(call, term):
    asked = _one_of(call, term, TYPES)
    return lambda kind, key: kind == asked


def _ranked(served: tuple, held):
    """A word that has a place in an order."""
    def read(call, term):
        asked, compare = served.index(_one_of(call, term, served)), _COMPARE[term.sign]
        return lambda kind, key: compare(served.index(held(_ticket(call, key))), asked)
    return read


def _dated(held):
    """A time of a ticket. One that has none never fits."""
    def read(call, term):
        test = date_test(call, term)

        def fits(kind, key):
            at = unix(held(_ticket(call, key)))
            return at is not None and test(at)
        return fits
    return read


def _person(held):
    """A person of a ticket. Someone who is no user of the account is nobody, as in the ticket's answer."""
    def read(call, term):
        asked = _persons_meant(call, term)

        def fits(kind, key):
            found = held(_ticket(call, key))
            return (found if people.is_user(call.store, found) else None) in asked
        return fits
    return read


def _commenter(call, term):
    asked = _persons_meant(call, term)
    if None in asked:
        raise bad_search(call, f"{term.shown}: commenter takes no none. Every ticket has a comment.")
    return lambda kind, key: any(said.by in asked for said in comments(_ticket(call, key)))


def _group(call, term):
    store = call.store
    asked = _meant(call, term, people.groups(store), ids.group_id, lambda key: store.data["su_teams"][key]["name"])

    def fits(kind, key):
        held = group_key(store, _ticket(call, key)) if kind == "ticket" else next(iter(people.teams_of(store, key)), None)
        return held in asked
    return fits


def _organization(call, term):
    store = call.store
    asked = _meant(call, term, people.organizations(store), ids.organization_id,
                   lambda key: store.data["rg_customers"][key]["name"])

    def fits(kind, key):
        held = people.customers_of(store, key) if kind == "user" else [_ticket(call, key)["customer_id"]]
        held = [customer for customer in held if customer in store.data["rg_customers"]]
        return not asked.isdisjoint(held or [None])
    return fits


def _text(of):
    """The words of a value in any of the texts that of(call, type, key) gives."""
    def read(call, term):
        test = _text_test(call, term)
        return lambda kind, key: any(test(text) for text in of(call, kind, key))
    return read


def _tags(call, term):
    """One whole tag. In quotes there may be several, and the record needs them all. Only tickets carry tags."""
    asked = set(_whole(call, term).split())

    def fits(kind, key):
        held = {tag.casefold() for tag in _ticket(call, key).get("zendesk_tags") or []} if kind == "ticket" else set()
        return not held if asked == {"none"} else asked <= held
    return fits


def _via(call, term):
    asked = _one_of(call, term, tuple(CHANNELS.values()))
    return lambda kind, key: CHANNELS[_ticket(call, key)["channel"]] == asked


def _email(call, term):
    address = _whole(call, term)
    if address != "none" and "@" not in address:
        raise bad_search(call, f"{term.shown}: email takes a whole address, or none.")

    def fits(kind, key):
        held = (call.store.data["su_contacts"].get(key) or {}).get("email")
        return not held if address == "none" else (held or "").casefold() == address
    return fits


def _role(call, term):
    asked = _one_of(call, term, ("end-user", "agent", "admin"))
    return lambda kind, key: people.role_of(call.store, key) == asked


def _external_id(call, term):
    """The company's key. Every record has one, so none finds nothing."""
    asked = _whole(call, term)
    return lambda kind, key: key.casefold() == asked


def _option_test(term: Term):
    """The value of an option, or its name in quotes: both read alike."""
    asked = value_of(" ".join(term.value.split()))
    return lambda value: value is not None and (value.startswith(asked) if term.open else value == asked)


def _on_the_day(term: Term):
    """Whether the time a ticket field shows, 2026-11-25T09:14:00Z, lies on the day of the value."""
    return lambda text: (text or "").startswith(f"{term.value}T")


def _custom_field(field):
    def read(call, term):
        if field.of_a_time and a_day(term):
            date_test(call, term)  # refuses a day that is not in the calendar, as solved: does
            test = _on_the_day(term)
        elif field.type == "tagger":
            test, served = _option_test(term), [value_of(word) for word in options(call.store, field)]
            if not any(test(value) for value in served):
                raise bad_search(call, f"{term.shown}: {term.keyword} takes {', '.join(served)}.")
        else:
            test = _text_test(call, term)
        return lambda kind, key: test(shown(field, _ticket(call, key).get(field.source)))
    return read


def _fieldvalue(call, term):
    text, option = _text_test(call, term), _option_test(term)
    time = _on_the_day(term) if a_day(term) else text

    def fits(kind, key):
        held = _ticket(call, key)
        return any((option if field.type == "tagger" else time if field.of_a_time else text)(shown(field, held.get(field.source)))
                   for field in OF_THE_COMPANY)
    return fits


def _name(call, kind: str, key: str) -> str:
    if kind == "user":
        return people.person(call.store, key)["name"]
    return call.store.data["rg_customers" if kind == "organization" else "su_teams"][key]["name"]


def _details(call, kind: str, key: str) -> str:
    return people.person(call.store, key)["role" if key in call.store.data["su_contacts"] else "title"]


def _said(call, key: str) -> list[str]:
    return [masked(said.text) for said in comments(_ticket(call, key))]


KEYWORDS = {
    "type": Keyword(TYPES, _type),
    "status": Keyword(("ticket",), _ranked(STATUSES, lambda record: status_of(record["state"])), True),
    "priority": Keyword(("ticket",), _ranked(PRIORITIES, lambda record: record["priority"]), True),
    "created": Keyword(("ticket",), _dated(lambda record: record["opened_at"]), True),
    "updated": Keyword(("ticket",), _dated(updated_at), True),
    "solved": Keyword(("ticket",), _dated(lambda record: record.get("resolved_at")), True),
    "assignee": Keyword(("ticket",), _person(lambda record: record["owner_id"])),
    "requester": Keyword(("ticket",), _person(lambda record: record["contact_id"])),
    "submitter": Keyword(("ticket",), _person(submitter)),
    "commenter": Keyword(("ticket",), _commenter),
    "group": Keyword(("ticket", "user"), _group),
    "organization": Keyword(("ticket", "user"), _organization),
    "subject": Keyword(("ticket",), _text(lambda call, kind, key: [masked(_ticket(call, key)["subject"])])),
    "description": Keyword(("ticket",), _text(lambda call, kind, key: [masked(_ticket(call, key)["description"])])),
    "comment": Keyword(("ticket",), _text(lambda call, kind, key: _said(call, key))),
    "tags": Keyword(("ticket", "user", "organization"), _tags),
    "via": Keyword(("ticket",), _via),
    "fieldvalue": Keyword(("ticket",), _fieldvalue),
    "name": Keyword(("user", "organization", "group"), _text(lambda *record: [_name(*record)])),
    "email": Keyword(("user",), _email),
    "role": Keyword(("user",), _role),
    "details": Keyword(("user",), _text(lambda *record: [_details(*record)])),
    "external_id": Keyword(("user", "organization"), _external_id)}
_ORDERS = {"created": "created_at", "commented": "commented", "priority": "priority", "status": "status"}

# ------------------------------------------------------------------ keywords of the product that are not served
_OF_A_CUSTOMER = "the search does not look at the fields of users and organizations. Their lists show them"
NOT_SERVED = {
    "cc": "the company records no copies of a ticket", "due_date": "the company's tickets have no due date",
    "custom_status_id": "the company's tickets have no custom status", "ticket_type": "the company's tickets have no type",
    "support_type": "the company does not record it", "brand": "the company keeps no brands",
    "form": "the company keeps no ticket forms", "recipient": "the company does not record the address a ticket was sent to",
    "satisfaction": "the company's survey scores name no ticket", "has_attachment": "the company holds no files",
    "phone": "the company holds the last digits of a phone only", "notes": "the company keeps no notes on them",
    "is_verified": "the company does not record it", "is_suspended": "the company does not record it",
    "whatsapp": "the company has no such channel",
    **dict.fromkeys(("phone_ending", "authorised_contact", "preferred_contact", "organization_ids", "team_leader", "tier",
                     "country", "terms", "buys_from", "authorised_contacts"), _OF_A_CUSTOMER)}
_NOT_OF_THESE = {
    "created": " The company holds no such date for them.", "updated": " The company holds no such date for them.",
    "external_id": " The list of tickets takes external_id."}


def _keyword(call, term: Term) -> Keyword:
    """What a term with a keyword asks, or the refusal of a keyword that is not served."""
    name = term.keyword
    if name in NOT_SERVED:
        raise bad_search(call, f"{term.shown}: {name} is not served, because {NOT_SERVED[name]}.")
    if name.startswith("custom_field_"):
        number = name.removeprefix("custom_field_")
        field = field_of(int(number)) if re.fullmatch(r"[0-9]{1,12}", number) else None
        if field is None:
            raise bad_search(call, f"{term.shown}: there is no ticket field with this id.")
        if not field.source:
            raise bad_search(call, f"{term.shown}: this field is the product's own. Use the keyword {field.type}.")
        served = Keyword(("ticket",), _custom_field(field))
    elif name in KEYWORDS:
        served = KEYWORDS[name]
    else:
        own = next((field for field in OF_THE_COMPANY if name in (field.key, field.source)), None)
        hint = f"Use custom_field_{ids.field_id(own.number)}, or put" if own else "Put"
        raise bad_search(call, f"{term.shown}: this is no keyword of this search. {hint} the term in quotes to look for "
                               "the text.")
    if term.sign != ":" and not served.compares:
        raise bad_search(call, f"{term.shown}: {name} takes : only.")
    return served


# ------------------------------------------------------------------ free words
def _free(call, term: Term):
    """A word or a phrase in the texts of a record. A word of digits alone also finds the ticket with that id."""
    looked, store = words(term.value), call.store

    def texts(kind: str, key: str) -> list:
        if kind == "ticket":
            return [masked(_ticket(call, key)["subject"]), *_said(call, key)]
        if kind == "user":
            held = people.person(store, key)
            return [held["name"], store.data["su_contacts"].get(key, {}).get("email"), _details(call, kind, key)]
        if kind == "organization":
            profiles = store.data["su_service_profiles"].values()
            return [_name(call, kind, key), *(one["email_domain"] for one in profiles if one["customer_id"] == key)]
        return [_name(call, kind, key)]

    def fits(kind, key):
        if kind == "ticket" and not term.quoted and term.value == str(ids.ticket_id(key)):
            return True
        return any(follow(text, looked, not term.quoted) for text in texts(kind, key))
    return fits


# ------------------------------------------------------------------ joining
def _types(call, asked: list[str], used: dict[str, Keyword]) -> list[str]:
    """The types that are looked at: those of type:, or all, as far as they have every keyword of the query."""
    kept = [kind for kind in asked if all(kind in keyword.types for keyword in used.values())]
    if kept:
        return kept
    lacking = next((name for name, keyword in used.items() if not set(asked) & set(keyword.types)), None)
    if lacking:
        raise bad_search(call, f"{lacking} is no keyword of {' or '.join(f'{kind}s' for kind in asked)}."
                               f"{_NOT_OF_THESE.get(lacking, '')}")
    raise bad_search(call, f"No type of record has all of these keywords: {', '.join(used)}.")


def _found(call, asked: list[Term]) -> list[tuple[str, str]]:
    """(the type, the key) of every record that all terms fit, in the order without a sort: the newest ticket first,
    then users, organizations and groups by id."""
    store, used, every, either, wanted = call.store, {}, [], {}, []
    for term in asked:
        if term.keyword:
            used[term.keyword] = _keyword(call, term)
            test = used[term.keyword].read(call, term)
        else:
            test = _free(call, term)
        if term.minus:
            every.append(lambda kind, key, test=test: not test(kind, key))
        elif term.sign == ":":  # the same keyword again is one more choice
            either.setdefault(term.keyword, []).append(test)
            wanted += [term.value.lower()] if term.keyword == "type" else []
        else:
            every.append(test)
    kinds = _types(call, [kind for kind in TYPES if kind in wanted] or list(TYPES), used)
    every += [lambda kind, key, tests=tests: any(test(kind, key) for test in tests) for tests in either.values()]
    newest = sorted(tickets(store), reverse=True, key=lambda one: (unix(one["opened_at"]), ids.ticket_id(one["id"])))
    rows = [("ticket", record["id"]) for record in newest] + [("user", key) for key in people.users(store)]
    rows += [("organization", key) for key in people.organizations(store)] + [("group", key) for key in people.groups(store)]
    return [(kind, key) for kind, key in rows if kind in kinds and all(test(kind, key) for test in every)]


# ------------------------------------------------------------------ the order
def _order_in(call, asked: list[Term]) -> tuple[str | None, bool]:
    """(the column of order_by, whether it falls). They say how to order and do not narrow what is found."""
    given: dict[str, str] = {}
    for term in asked:
        if term.minus or term.sign != ":":
            raise bad_search(call, f"{term.shown}: {term.keyword} takes : only, and no minus.")
        if term.keyword in given:
            raise bad_search(call, f"{term.shown}: {term.keyword} stands twice. Send it once.")
        given[term.keyword] = _one_of(call, term, tuple(_ORDERS) if term.keyword == "order_by" else ("asc", "desc"))
    if "sort" in given and "order_by" not in given:
        raise bad_search(call, f"{asked[0].shown} says no order without order_by, such as order_by:created "
                               f"sort:{given['sort']}.")
    if given and ("sort_by" in call.query or "sort_order" in call.query):
        raise bad_search(call, f"{asked[0].shown} cannot come with the parameters sort_by and sort_order. Send one of the "
                               "two.")
    return _ORDERS.get(given.get("order_by")), given.get("sort") != "asc"


def _in_order(call, rows: list[tuple[str, str]], column: str | None, falls: bool) -> list[tuple[str, str]]:
    """What is no ticket holds none of the columns and comes last. Equal values stand by type and then by id."""
    of = {**columns(call.store), "commented": lambda record: when(comments(record)[-1].at)}

    def by(name: str):
        return lambda row: of[name](_ticket(call, row[1])) if row[0] == "ticket" else None

    def ident(row) -> tuple:
        return TYPES.index(row[0]), _IDENT[row[0]](row[1])

    if column:
        return ordered(rows, by(column), ident, falls)
    served = call.record["query"]["properties"]["sort_by"]["enum"]
    rows = sorted_as_asked(call, rows, {name: by(name) for name in served}, ident, falls=served, turns=False)
    # desc is what holds when nothing is sent, so without sort_by only asc turns the usual order round
    return rows[::-1] if call.query.get("sort_order") == "asc" and "sort_by" not in call.query else rows


# ------------------------------------------------------------------ side data
_BESIDE = {"tickets": ("users", "groups", "organizations"), "users": ("organizations", "groups")}
_OF_A_TYPE = r"\s*(tickets|users)\(([^()]*)\)\s*"


def _asked_beside(call) -> dict[str, list[str]]:
    """The names of side data for each type that include names: tickets(users,groups),users(organizations)."""
    sent, out = call.query.get("include"), {}
    if sent is None:
        return out
    bare = list(dict.fromkeys(name.strip() for name in sent.split(",")))
    if set(bare) <= set(_BESIDE["tickets"]):
        raise bad_value(call, "include", sent, f"Name the type: tickets({','.join(bare)}).")
    readable = re.fullmatch(f"{_OF_A_TYPE}(?:,{_OF_A_TYPE})*", sent)
    for kind, inside in re.findall(_OF_A_TYPE, sent) if readable else [("tickets", "")]:
        names = [name.strip() for name in inside.split(",")]
        if not set(names) <= set(_BESIDE[kind]):
            raise bad_value(call, "include", sent, "Parameter include takes tickets(users,groups,organizations) and "
                                                   "users(organizations,groups).")
        out[kind] = [*out.get(kind, []), *names]
    return out


def _side_data(call, rows: list[tuple[str, str]], asked: dict[str, list[str]]) -> dict:
    """The records beside the results of a page. A record that both types refer to stands once."""
    found = [side_data(call, [_ticket(call, key) for kind, key in rows if kind == "ticket"], asked.get("tickets", [])),
             people.side_data_of_users(call, [key for kind, key in rows if kind == "user"], asked.get("users", []))]
    return {name: sorted({record["id"]: record for held in found for record in held.get(name, [])}.values(),
                         key=lambda record: record["id"])
            for name in dict.fromkeys(name for held in found for name in held)}


# ------------------------------------------------------------------ the route
def list_search_results(call):
    beside = _asked_beside(call)
    asked = terms(call, call.query["query"])
    column, falls = _order_in(call, [term for term in asked if term.keyword in ("order_by", "sort")])
    rows = _found(call, [term for term in asked if term.keyword not in ("order_by", "sort")])
    return page_of(call, _in_order(call, rows, column, falls), "results",
                   lambda row: {**_SHOW[row[0]](call, row[1]), "result_type": row[0]},
                   lambda shown: _side_data(call, shown, beside), more={"facets": None})
