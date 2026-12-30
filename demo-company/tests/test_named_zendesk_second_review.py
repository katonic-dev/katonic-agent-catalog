"""What the second review of the Zendesk door found on tickets, by ruling: O1, O2, O6, O13, O14, O15, O16 and O17.

The rulings on texts are held by test_named_texts.py, those on the company's key by test_named_doors_key_written.py and
test_named_doors_log.py.
"""

import threading
import time

import pytest

from company_demo.named import load_spec
from company_demo.named.zendesk import article_changes, ticket_changes
from company_demo.named.zendesk.ticket_bodies import MOST_FAULTS
from conftest import H
from named_zendesk_changes import LEAST, changed, details, made, post, put, refused, seen_everywhere
from named_zendesk_changes_articles import CREATE, TRANSLATE, UPDATE, UPDATE_BY_LOCALE, errors, path_of, send
from named_zendesk_changes_articles import LEAST as ARTICLE
from named_zendesk_changes_articles import refused as article_refused
from named_zendesk_second import ADMIN, API, get, tool

OPEN = "TKT-4118"


# ------------------------------------------------------------------ O1: a person and no group
def assigned(before, after):
    return {"what": "assigned", "owner_from": before[0], "owner_to": after[0],
            "team_from": before[1], "team_to": after[1]}


def test_a_new_ticket_for_a_person_and_no_group(client, store):
    answer = made(client, store, {**LEAST, "assignee_id": 2003384, "group_id": None},
                  {"owner_id": "EMP-3384", "state": "open"},
                  [{"what": "opened"}, assigned((None, None), ("EMP-3384", None)),
                   {"what": "state changed", "from": "new", "to": "open"}])
    assert [answer["ticket"][name] for name in ("assignee_id", "group_id", "status")] == [2003384, None, "open"]
    # another person in place of the one who holds it without a group
    changed(client, store, "TKT-4170", {"assignee_id": 2003385, "group_id": None}, {"owner_id": "EMP-3385"},
            [assigned(("EMP-3384", None), ("EMP-3385", None))])
    changed(client, store, "TKT-4170", {"group_id": None})  # no person named: the holder stays
    changed(client, store, "TKT-4170", {"assignee_id": 2003385, "group_id": None})
    changed(client, store, "TKT-4170", {"assignee_id": None, "group_id": None}, {"owner_id": None},
            [assigned(("EMP-3385", None), (None, None))])


def test_a_ticket_without_a_group_is_given_to_a_person(client, store):
    made(client, store, LEAST)
    changed(client, store, "TKT-4170", {"assignee_id": 2003384, "group_id": None},
            {"owner_id": "EMP-3384", "state": "open"},
            [assigned((None, None), ("EMP-3384", None)), {"what": "state changed", "from": "new", "to": "open"}])
    seen_everywhere(client, store, "TKT-4170")


def test_a_group_is_taken_away_from_a_person_who_is_named(client, store):
    held = store.data["su_tickets"][OPEN]
    owner, team = held["owner_id"], held["team"]
    assert owner and team
    changed(client, store, OPEN, {"assignee_id": 2000000 + int(owner[4:]), "group_id": None}, {"team": None},
            [assigned((owner, team), (owner, None))])


def test_a_group_that_is_taken_away_alone_takes_its_holder_along(client, store):
    held = store.data["su_tickets"][OPEN]
    changed(client, store, OPEN, {"group_id": None}, {"owner_id": None, "team": None},
            [assigned((held["owner_id"], held["team"]), (None, None))])


def test_somebody_without_a_seat_is_refused_beside_no_group(client, store):
    says = ("invalid", "2003105 has no seat in a group and can be given no ticket.")
    ticket = {"assignee_id": 2003105, "group_id": None}
    refused(client, store, None, {**LEAST, **ticket}, details(assignee_id=says))
    refused(client, store, OPEN, ticket, details(assignee_id=says))


# ------------------------------------------------------------------ O2: another requester, and the same past
def past(client, number):
    """(the submitter, the author of each comment, the author of each audit)."""
    comments = get(client, f"/tickets/{number}/comments").json()["comments"]
    audits = get(client, f"/tickets/{number}/audits").json()["audits"]
    return (get(client, f"/tickets/{number}").json()["ticket"]["submitter_id"],
            [(one["id"], one["author_id"]) for one in comments], [(one["id"], one["author_id"]) for one in audits])


def test_a_new_requester_is_not_the_submitter_of_a_web_form_ticket(client, store):
    key = "TKT-4102"
    submitter, comments, audits = past(client, 4102)
    assert submitter == comments[0][1] == audits[0][1] == 1002627
    changed(client, store, key, {"requester_id": 1002650, "organization_id": 3000619},
            {"contact_id": "CNT-2650", "customer_id": "CUS-619"}, [
                {"what": "requester changed", "contact_was": "CNT-2627", "contact_now": "CNT-2650",
                 "customer_was": "CUS-620", "customer_now": "CUS-619"}])
    now = past(client, 4102)
    assert now[:2] == (submitter, comments) and now[2][:-1] == audits and now[2][-1][1] == 2003043
    seen_everywhere(client, store, key)
    # a message of the second requester, and then a third
    changed(client, store, key, {"comment": {"body": "Mine", "author_id": 1002650}},
            messages=[{"from": "CNT-2650", "direction": "in", "text": "Mine", "entered_by": ADMIN}])
    before = past(client, 4102)
    assert put(client, key, {"requester_id": 1002603}).status_code == 200
    after = past(client, 4102)
    assert after[:2] == before[:2] and after[2][:-1] == before[2] and after[0] == 1002627
    # the one who opened it is the only one that may be sent, and the one the search finds
    assert put(client, key, {"submitter_id": 1002627}).status_code == 200
    assert put(client, key, {"submitter_id": 1002603}).status_code == 422
    beside = get(client, "/tickets/4102?include=users").json()["users"]
    assert {1002627, 1002603} <= {one["id"] for one in beside}
    for query, holds in (("submitter:1002627", True), ("submitter:1002603", False), ("requester:1002603", True),
                         ("commenter:1002627", True), ("commenter:1002603", False)):
        results = get(client, f"/search?query=type:ticket {query}&per_page=100").json()["results"]
        assert (4102 in [one["id"] for one in results]) is holds, query


def test_the_way_back_to_the_first_requester(client, store):
    start = past(client, 4102)
    for contact, organization in ((1002650, 3000619), (1002627, 3000620)):
        assert put(client, "TKT-4102", {"requester_id": contact, "organization_id": organization}).status_code == 200
        now = past(client, 4102)
        assert now[:2] == start[:2] and now[2][:len(start[2])] == start[2]


# ------------------------------------------------------------------ O6: at most a hundred faults of one name
def test_a_refusal_holds_the_first_hundred_faults_of_a_name(client, store):
    assert MOST_FAULTS == 100
    for key in (None, OPEN):
        more = LEAST if key is None else {}
        refused(client, store, key, {**more, "tags": [f"t {n}" for n in range(250)] + ["t 0"]}, details(
            tags=[("invalid", f'The tag "t {n}" has a space in it.') for n in range(100)]))
        fields = [{"id": n, "value": "x"} for n in range(1, 251)] + (LEAST["custom_fields"] if key is None else [])
        refused(client, store, key, {**more, "custom_fields": fields, "tags": ["a b"]}, details(
            custom_fields=[("invalid", f"There is no ticket field with the id {n}.") for n in range(1, 101)],
            tags=("invalid", 'The tag "a b" has a space in it.')))


@pytest.mark.parametrize("sent", [
    lambda count: {"tags": [f"t {n}" for n in range(count)]},
    lambda count: {"custom_fields": [{"id": 10 ** 9 + n, "value": "x"} for n in range(count)]}])
def test_many_faulty_items_cost_no_more_than_their_number(client, store, sent):
    """60,000 items took minutes when each fault was compared with all before it. They take a second or two now, so the
    bound is wide enough for a slow machine."""
    began = time.perf_counter()
    reply = put(client, OPEN, sent(60_000))
    assert reply.status_code == 422 and time.perf_counter() - began < 60
    assert [len(rows) for rows in reply.json()["details"].values()] == [100]


# ------------------------------------------------------------------ O13: what the object of an unknown field takes
def fields_of(route, wrapper, *inside):
    schema = load_spec("zendesk")["api"]["routes"][route]["body"]["properties"][wrapper]
    for name in inside:
        schema = schema["properties"][name]
    return ", ".join(schema["properties"])


def test_the_sentence_for_an_unknown_field_of_a_ticket(client, store):
    for key, route in ((OPEN, "UpdateTicket"), (None, "CreateTicket")):
        takes = fields_of(route, "ticket")
        assert "subject, " in takes
        refused(client, store, key, {"zz": 1, "yy": 2}, details(
            zz=("invalid", f"Unknown field ticket.zz, ticket.yy. ticket takes {takes}.")))
        refused(client, store, key, {"comment": {"text": "x"}, "yy": 2}, details(**{"comment.text": (
            "invalid", "Unknown field ticket.comment.text, ticket.yy. ticket.comment takes "
                       f"{fields_of(route, 'ticket', 'comment')}.")}))
        refused(client, store, key, {"custom_fields": [{"id": 1, "val": 2}]}, details(**{"custom_fields.val": (
            "invalid", "Unknown field ticket.custom_fields[0].val. ticket.custom_fields[0] takes id, value.")}))
    reply = client.put(f"{API}/tickets/4118", headers=H, json={"tikcet": {}, "ticket": {"zz": 1}})
    [says] = reply.json()["details"]["tikcet"]
    assert says["description"] == f"Unknown field tikcet, ticket.zz. This route takes {top_of('UpdateTicket')}."
    says = f"Unknown field ticket.zz. ticket takes {fields_of('UpdateTicket', 'ticket')}."
    told = tool(client, "C_tickets_updateTicket", {"ticket_id": 4118, "ticket": {"zz": 1}})
    assert told == (True, details(zz=("invalid", says)))


def top_of(route):
    return ", ".join(load_spec("zendesk")["api"]["routes"][route]["body"]["properties"])


def test_the_sentence_for_an_unknown_field_at_the_help_centre(client, store):
    for route, wrapper in ((CREATE, "article"), (UPDATE, "article"), (TRANSLATE, "translation")):
        article_refused(client, store, route, path_of(route), {"zz": 1, "yy": 2}, errors(
            zz=f"Unknown field {wrapper}.zz, {wrapper}.yy. {wrapper} takes {fields_of(route, wrapper)}."))


# ------------------------------------------------------------------ O14 and O17: what the page did not say
def test_an_idempotency_key_belongs_to_its_user(client, store):
    key = {"Idempotency-Key": "one"}
    first, again = post(client, LEAST, **key), post(client, LEAST, **key)
    other = post(client, LEAST, user="EMP-3384", **key)
    assert [one.json()["ticket"]["id"] for one in (first, again, other)] == [4170, 4170, 4171]
    assert [one.headers["x-idempotency-lookup"] for one in (first, again, other)] == ["miss", "hit", "miss"]


def test_another_include_is_another_body(client, store):
    key = {"Idempotency-Key": "one"}
    assert post(client, LEAST, **key).status_code == 201
    other = post(client, LEAST, include="users", **key)
    assert (other.status_code, other.json()["error"]) == (400, "IdempotentRequestError")
    assert "TKT-4171" not in store.data["su_tickets"]


def test_a_new_ticket_has_the_word_opened(client, store):
    post(client, LEAST)
    [entry] = store.data["su_tickets"]["TKT-4170"]["history"]
    assert entry["what"] == "opened" and set(entry) == {"at", "by", "what"}


def test_the_last_of_two_equal_names_counts(client, store):
    body = '{"ticket": {"priority": "low", "priority": "urgent"}}'
    reply = client.put(f"{API}/tickets/4118", headers={**H, "Content-Type": "application/json"}, content=body)
    assert reply.status_code == 200 and store.data["su_tickets"][OPEN]["priority"] == "urgent"


# ------------------------------------------------------------------ O15: a page[ that is never closed
def test_a_page_whose_bracket_is_not_closed(client):
    says = "This list has numbered pages only. Send page and per_page."
    for name in ("page[size", "page[", "page[size]", "page[a\nb", "page[size]x"):
        reply = client.get(f"{API}/search", headers=H, params={"query": "type:ticket", name: "5"})
        assert (reply.status_code, reply.json()) == (
            400, {"errors": [{"code": "InvalidPaginationParameter", "title": says}]}), name
    reply = client.get(f"{API}/tickets", headers=H, params={"page[size": "5"})
    assert reply.status_code == 400 and list(reply.json()) == ["errors"]
    assert reply.json()["errors"][0]["code"] == "InvalidPaginationParameter"


# ------------------------------------------------------------------ O16: the store is locked while a change writes
WAYS = {
    "CreateTicket": lambda client: post(client, LEAST),
    "UpdateTicket": lambda client: put(client, OPEN, {"priority": "low", "comment": {"body": "x"}}),
    CREATE: lambda client: send(client, CREATE, path_of(CREATE), ARTICLE),
    UPDATE: lambda client: send(client, UPDATE, path_of(UPDATE), {"section_id": 9000003}),
    UPDATE_BY_LOCALE: lambda client: send(client, UPDATE_BY_LOCALE, path_of(UPDATE_BY_LOCALE), {"section_id": 9000003}),
    TRANSLATE: lambda client: send(client, TRANSLATE, path_of(TRANSLATE), {"title": "New"})}
CHANGING_TOOLS = [name for name, record in load_spec("zendesk")["tools"].items() if record["effect"] == "change"]
ARGUMENTS = {
    "CreateTicket": {"ticket": LEAST}, "UpdateTicket": {"ticket_id": 4118, "ticket": {"priority": "low"}},
    CREATE: {"locale": "en-gb", "section_id": 9000003, "article": ARTICLE},
    UPDATE: {"article_id": 12000012, "article": {"section_id": 9000003}},
    UPDATE_BY_LOCALE: {"article_id": 12000012, "locale": "en-gb", "article": {"section_id": 9000003}},
    TRANSLATE: {"article_id": 12000012, "locale": "en-gb", "translation": {"title": "New"}}}


@pytest.fixture()
def looked(store, monkeypatch):
    """A look-out on every function that writes, and on the list of calls. Each time it tries, from another thread and
    without waiting, to take the lock of the store, and keeps (what was about to write, whether it got the lock)."""
    seen = []

    def watched(name, function):
        def run(*args, **more):
            got = []

            def attempt():
                if store.lock.acquire(blocking=False):
                    store.lock.release()
                    got.append(True)

            other = threading.Thread(target=attempt)
            other.start()
            other.join()
            seen.append((name, bool(got)))
            return function(*args, **more)
        return run

    for module, names in ((ticket_changes, ("write", "make_ticket")),
                          (article_changes, ("make_article", "change_article"))):
        for name in names:
            monkeypatch.setattr(module, name, watched(name, getattr(module, name)))
    monkeypatch.setattr(store, "note_call", watched("note_call", store.note_call))
    return seen


def locked_throughout(seen):
    assert len(seen) >= 2 and seen[-1][0] == "note_call"        # something was written, and then the call was listed
    assert not [name for name, got_the_lock in seen if got_the_lock]


@pytest.mark.parametrize("route", WAYS)
def test_the_store_is_locked_while_a_route_writes(client, looked, route):
    assert WAYS[route](client).status_code in (200, 201)
    locked_throughout(looked)


@pytest.mark.parametrize("name", CHANGING_TOOLS)
def test_the_store_is_locked_while_a_tool_writes(client, store, looked, name):
    record = load_spec("zendesk")["tools"][name]["route"]
    for route in [record] if isinstance(record, str) else [one["route"] for one in record]:
        store.reset()
        looked.clear()
        stopped, says = tool(client, name, ARGUMENTS[route])
        assert stopped is False, says
        locked_throughout(looked)


def test_every_route_and_tool_that_changes_is_looked_at():
    routes = load_spec("zendesk")["api"]["routes"]
    assert set(WAYS) == {name for name, record in routes.items() if record["effect"] == "change"}
    assert len(WAYS) == 6 and len(CHANGING_TOOLS) == 5
