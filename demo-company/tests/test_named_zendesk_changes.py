"""The two routes of the Zendesk door that change a ticket, seen from outside: through the tools, from the Intercom door,
in the company's own reads and rules, and in the lists of the service. What each field does stands in the files
test_named_zendesk_changes_create.py, _update.py and _refusals.py.
"""

import copy

import pytest
from fastapi.testclient import TestClient

from company_demo.named.zendesk import pending, ticket_changes
from company_demo.named.zendesk.routes import ROUTES
from conftest import H, create_app, make_env
from named_zendesk_changes import (ADMIN, API, CARD, FIRST, LEAST, MCP, changed, in_intercom, intercom, made,
                                   next_minute, picture, post, put, seen_everywhere, send)
from named_zendesk_second import AGENT, READ, get, last, num, ticket, tool, uid

CREATE, UPDATE = "C_tickets_createTicket", "C_tickets_updateTicket"
OPEN, ORDERS = "TKT-4118", "Orders and deliveries"


@pytest.fixture(scope="module")
def app():
    return create_app(make_env())


@pytest.fixture()
def store(app):
    app.state.ctx.store.reset()
    return app.state.ctx.store


@pytest.fixture()
def client(app, store):
    return TestClient(app)


def test_the_two_routes_are_built_and_wait_no_more():
    assert set(ticket_changes.ROUTES) == {"CreateTicket", "UpdateTicket"} and not set(ticket_changes.ROUTES) & set(
        pending.PART_TWO)
    assert all(ROUTES[name] is made_by for name, made_by in ticket_changes.ROUTES.items())


# ------------------------------------------------------------------ the tool is the route
BOTH = [  # the tool, its arguments, the method and path of the route
    (CREATE, {"ticket": LEAST}, "POST", "/tickets"),
    (CREATE, {"ticket": {**LEAST, "assignee_id": 2003384, "tags": ["a"], "status": "solved"}}, "POST", "/tickets"),
    (CREATE, {"ticket": {"tags": ["a b"]}}, "POST", "/tickets"), (CREATE, {}, "POST", "/tickets"),
    (UPDATE, {"ticket_id": 4118, "ticket": {"status": "solved", "comment": {"body": "Done"}, "tags": ["a"]}}, "PUT", "/tickets/4118"),
    (UPDATE, {"ticket_id": 4118, "ticket": {}}, "PUT", "/tickets/4118"),
    (UPDATE, {"ticket_id": 4118, "ticket": {"status": "new", "subject": CARD}}, "PUT", "/tickets/4118"),
    (UPDATE, {"ticket_id": 4118, "ticket": {"safe_update": True, "updated_stamp": "2020-01-01T00:00:00Z"}}, "PUT", "/tickets/4118"),
    (UPDATE, {"ticket_id": 4131, "ticket": {}}, "PUT", "/tickets/4131"),
    (UPDATE, {"ticket_id": 9999, "ticket": {}}, "PUT", "/tickets/9999")]


@pytest.mark.parametrize("name, args, method, path", BOTH)
def test_a_tool_answers_and_writes_as_its_route(client, store, name, args, method, path):
    body = {"ticket": args["ticket"]} if "ticket" in args else {}
    reply = client.request(method, f"{API}{path}", headers=H, json=body)
    by_route, listed = picture(store), last(store)
    store.reset()
    refused, says = tool(client, name, args)
    assert (refused, says) == (reply.status_code >= 400, reply.json())
    assert picture(store) == by_route
    assert last(store)["operation"] == name and last(store)["outcome"] == listed["outcome"]
    assert last(store).get("reason") == listed.get("reason") and last(store)["system"] == "support"


def test_a_tool_acts_as_the_user_of_the_address(client, store):
    refused, says = tool(client, UPDATE, {"ticket_id": 4118, "ticket": {"comment": {"body": "x"}}}, f"{MCP}?user={AGENT}")
    assert refused is False and says["audit"]["author_id"] == uid(AGENT)
    assert store.data["su_tickets"][OPEN]["messages"][-1]["from"] == AGENT


def test_where_only_reading_is_open(client, store):
    before = picture(store)
    for method, path in (("POST", "/tickets"), ("PUT", "/tickets/4118")):
        reply = client.request(method, f"{READ}{path}", headers=H, json={"ticket": LEAST})
        assert reply.status_code >= 400 and "read" in reply.text and picture(store) == before, reply.text
        assert last(store)["outcome"] == "refused"
    for name, args in ((CREATE, {"ticket": LEAST}), (UPDATE, {"ticket_id": 4118, "ticket": {"priority": "high"}})):
        refused, says = tool(client, name, args, f"{MCP}?effects=read")
        assert refused and "lists only the tools that read" in says and picture(store) == before
    assert client.get("/admin/changes", headers=H).json()["changed"] is False


def test_an_update_plays_no_idempotency_key(client, store):
    """The product has the header on a new ticket only. An update that is sent twice is two updates: safe_update guards it."""
    for count in (1, 2):
        reply = put(client, OPEN, {"comment": {"body": "x"}}, **{"Idempotency-Key": "one"})
        assert reply.status_code == 200 and "x-idempotency-lookup" not in reply.headers
        assert len(store.data["su_tickets"][OPEN]["messages"]) == count


# ------------------------------------------------------------------ the other door
def in_two_companies(client, store, by_intercom, by_zendesk, key, prepare=lambda record: None, user=ADMIN):
    """The record after a change through each door, each on a company of its own."""
    store.reset()
    prepare(store.data["su_tickets"][key])
    stopped, says = intercom(client, by_intercom[0], {"conversation_id": f"1{num(key):06d}", **by_intercom[1]}, user)
    assert stopped is False, says
    first = copy.deepcopy(store.data)
    store.reset()
    prepare(store.data["su_tickets"][key])
    assert put(client, key, by_zendesk, user).status_code == 200
    assert store.data["su_tickets"][key] == first["su_tickets"][key] and store.data == first
    return first["su_tickets"][key]


@pytest.mark.parametrize("name, args, sent, key", [
    ("add_internal_note", {"body": "<p>Seen</p>"}, {"comment": {"body": "<p>Seen</p>", "public": False}}, OPEN),
    ("update_conversation", {"action": "assign", "assignee_id": 3386}, {"assignee_id": 2003386}, OPEN),
    ("update_conversation", {"action": "assign", "assignee_id": 5000004}, {"group_id": 4000004}, OPEN),
    ("update_conversation", {"action": "assign", "assignee_id": 0}, {"assignee_id": None, "group_id": None}, OPEN),
    ("update_conversation", {"action": "close"}, {"status": "closed"}, "TKT-4116")])  # that door closes only a resolved one
def test_equal_records_from_both_doors(client, store, name, args, sent, key):
    record = in_two_companies(client, store, (name, args), sent, key)
    assert record["history"][-1]["by"] == ADMIN


def test_a_change_there_is_seen_here(client, store):
    for name, args in (("add_internal_note", {"body": "Seen"}), ("update_conversation", {"action": "assign", "assignee_id": 3386}),
                       ("update_conversation", {"action": "assign", "assignee_id": 5000004}),
                       ("update_conversation", {"action": "snooze", "snoozed_until": 1796376600})):
        stopped, says = intercom(client, name, {"conversation_id": "1004118", **args})
        assert stopped is False, says
        seen_everywhere(client, store, OPEN)
    assert intercom(client, "update_conversation", {"conversation_id": "1004116", "action": "close"})[0] is False
    seen_everywhere(client, store, "TKT-4116")
    assert put(client, "TKT-4116", {}).status_code == 422  # closed there is closed here


def test_a_change_here_is_seen_there(client, store):
    put(client, OPEN, {"comment": {"body": "A public word"}})
    put(client, OPEN, {"comment": {"body": "A quiet word", "public": False}})
    put(client, OPEN, {"comment": {"body": "The customer's word", "author_id": 1002601}})
    parts = in_intercom(client, OPEN)["conversation_parts"]["conversation_parts"]
    said = [next(one for one in parts if text in (one["body"] or "")) for text in (
        "A public word", "A quiet word", "The customer's word")]
    assert [one["part_type"] for one in said] == ["comment", "note", "comment"]
    assert [one["author"]["type"] for one in said] == ["admin", "admin", "user"]
    seen_everywhere(client, store, OPEN)


def test_a_new_ticket_is_a_conversation_there(client, store):
    made(client, store, {**LEAST, "subject": "From here"}, {"subject": "From here"})
    shown = seen_everywhere(client, store, "TKT-4170")
    assert shown["title"] == "From here" and shown["id"] == "1004170"
    assert intercom(client, "add_internal_note", {"conversation_id": "1004170", "body": "x"})[0] is False
    assert get(client, "/tickets/4170/comments").json()["comments"][-1]["public"] is False


def test_the_word_closed_in_a_subject_is_no_closing_there(client, store):
    before = in_intercom(client, OPEN)["statistics"]
    put(client, OPEN, {"subject": "closed"})
    put(client, OPEN, {"subject": "open"})
    after = in_intercom(client, OPEN)["statistics"]
    for name in ("count_reopens", "first_close_at", "last_close_at", "last_closed_by_id"):
        assert after[name] == before[name], name


# ------------------------------------------------------------------ the company's own reads
READS = ["/support/tickets/{}", "/support/tickets/{}/triage", "/support/tickets/{}/reply-context", "/support/escalations?ticket={}"]


def own_reads(client, key):
    out = {}
    for path in READS:
        reply = client.get(path.format(key), headers=H)
        assert reply.status_code == 200, (path, key, reply.text)
        out[path.rsplit("/", 1)[1].split("?")[0]] = reply.json()
    return out


def measures(client, key, read):
    rows = own_reads(client, key)[read]["added_by_the_company"]["rule_measures"]
    return {row["rule"]: row["standing"] for row in rows}


KINDS_OF_CHANGE = [
    {"comment": {"body": "x"}}, {"comment": {"body": "x", "public": False}}, {"status": "open"}, {"status": "pending"},
    {"status": "solved"}, {"status": "closed"}, {"assignee_id": 2003386}, {"group_id": 4000002}, {"group_id": None},
    {"subject": ""}, {"priority": "urgent"}, {"tags": ["a"]}, {"requester_id": 1002603}, {"custom_fields": [
        {"id": 5000101, "value": "installation"}, {"id": 5000102, "value": "a_safety_risk"}, {"id": 5000103, "value": None},
        {"id": 5000104, "value": None}, {"id": 5000108, "value": "TP-3"}]}]


@pytest.mark.parametrize("sent", KINDS_OF_CHANGE, ids=lambda sent: "-".join(f"{k}" for k in sent) + str(list(sent.values())[0])[:16])
def test_the_company_reads_every_ticket_after_every_kind_of_change(client, store, sent):
    assert len(store.data["su_tickets"]) == 44
    for key, held in list(store.data["su_tickets"].items()):
        was_closed = held["state"] == "closed"
        assert put(client, key, sent).status_code == (422 if was_closed else 200), key
        own_reads(client, key)
        assert in_intercom(client, key)["id"] == f"1{num(key):06d}"
        assert get(client, f"/tickets/{num(key)}").json()["ticket"] == ticket(store.data, key)
    contexts = [f"/support/customers/{key}/context" for key in sorted({one["customer_id"] for one in store.data["su_tickets"].values()})]
    for path in ("/support/service-levels/breach-review?day=2026-11-25", "/support/tickets", *contexts):
        reply = client.get(path, headers=H)
        assert reply.status_code == 200, (path, reply.text)


# ------------------------------------------------------------------ no rule of the company stops a change (F7)
def test_what_a_rule_would_ask_for_is_applied_and_shown(client, store):
    fields = [{"id": 5000101, "value": "delivery"}, {"id": 5000102, "value": "a_safety_risk"}]
    # TR-2 (a safety risk is urgent), TR-3 (a delivery is for Orders and deliveries), TR-4 (it needs an order)
    made(client, store, {**LEAST, "priority": "low", "group_id": 4000004, "status": "solved", "custom_fields": fields}, {
        "priority": "low", "impact": "a safety risk", "team": "Accounts and invoices", "state": "resolved", "resolved_at": FIRST},
        [{"what": "opened"}, {"what": "assigned", "owner_from": None, "owner_to": None, "team_from": None,
                              "team_to": "Accounts and invoices"}, {"what": "resolved", "from": "new", "to": "resolved"}])
    assert measures(client, "TKT-4170", "triage")["TR-4"] != "met"
    # TR-5: an order of another customer
    other = next(key for key, order in store.data["su_orders"].items() if order["customer_id"] != "CUS-601")
    assert measures(client, OPEN, "triage")["TR-5"] == "met"
    was = store.data["su_tickets"][OPEN]["order_id"]
    changed(client, store, OPEN, {"custom_fields": [{"id": 5000103, "value": other}]}, {"order_id": other}, [
        {"what": "field changed", "field": "order_id", "was": was, "now": other}])
    assert measures(client, OPEN, "triage")["TR-5"] != "met"
    # HN-6: an adviser, not the leader, gives the ticket to another
    changed(client, store, OPEN, {"assignee_id": 2003385}, {"owner_id": "EMP-3385"}, [
        {"what": "assigned", "owner_from": AGENT, "owner_to": "EMP-3385", "team_from": ORDERS, "team_to": ORDERS}], user=AGENT)


def test_two_reopenings_escalate(client, store):
    for count in range(1, 3):
        put(client, OPEN, {"status": "solved"})
        put(client, OPEN, {"status": "open"} if count == 1 else {"comment": {"body": "Not solved", "author_id": 1002601}})
        assert measures(client, OPEN, "escalations")["ES-7"] == ("escalate" if count == 2 else "nothing found")
        assert get(client, "/tickets/4118/metrics").json()["ticket_metric"]["reopens"] == count


def test_a_priority_lowered_late_by_the_owner_is_a_control_point(client, store):
    record = store.data["su_tickets"][OPEN]
    record |= {"opened_at": "2026-11-20T09:00", "priority": "urgent", "first_response_at": None}
    assert "ES-8" not in measures(client, OPEN, "escalations")
    put(client, OPEN, {"priority": "low"}, user=AGENT)
    assert "ES-8" in measures(client, OPEN, "escalations")


def test_a_customer_who_names_a_solicitor_is_seen(client, store):
    assert measures(client, OPEN, "escalations")["ES-6"] == "nothing found"
    put(client, OPEN, {"comment": {"body": "I call my solicitor", "author_id": 1002601}})
    assert measures(client, OPEN, "escalations")["ES-6"] == "escalate"


# ------------------------------------------------------------------ what is worked out
def test_the_figures_of_a_ticket_through_its_life(client, store):
    def metric():
        return get(client, "/tickets/4170/metrics").json()["ticket_metric"]

    post(client, LEAST)  # 11:07
    assert (metric()["replies"], metric()["reply_time_in_minutes"]["calendar"], metric()["solved_at"]) == (0, None, None)
    put(client, "TKT-4170", {"comment": {"body": "One"}})  # 11:08
    assert (metric()["replies"], metric()["reply_time_in_minutes"]["calendar"]) == (1, 1)
    put(client, "TKT-4170", {"status": "solved"})  # 11:09
    solved = metric()
    assert (solved["solved_at"], solved["full_resolution_time_in_minutes"]["calendar"], solved["reopens"]) == (
        "2026-11-30T11:09:00Z", 2, 0)
    put(client, "TKT-4170", {"comment": {"body": "No", "author_id": 1002603}})  # 11:10
    again = metric()
    assert (again["solved_at"], again["full_resolution_time_in_minutes"]["calendar"], again["reopens"]) == (None, None, 1)
    assert again["first_resolution_time_in_minutes"] == solved["first_resolution_time_in_minutes"]
    assert get(client, "/tickets/4170").json()["ticket"]["satisfaction_rating"] == ticket(
        store.data, "TKT-4170")["satisfaction_rating"]
    assert get(client, "/satisfaction_ratings").json()["satisfaction_ratings"] == []
    seen_everywhere(client, store, "TKT-4170")


# ------------------------------------------------------------------ the lists of the service, and a reset
def test_changes_calls_and_a_reset(client, store):
    start = copy.deepcopy(store.data)
    post(client, LEAST, **{"Idempotency-Key": "one"})
    put(client, "TKT-4170", {"comment": {"body": "x"}, "status": "solved"})
    put(client, "TKT-4101", {"comment": {"body": "x"}})
    put(client, "TKT-4101", {"status": "solved"})
    put(client, "TKT-4103", {})
    tool(client, UPDATE, {"ticket_id": 4102, "ticket": {"tags": ["a"]}})
    put(client, OPEN, {"status": "hold"})
    changes = client.get("/admin/changes", headers=H).json()
    assert changes["record_sets"] == {"su_tickets": {"added": ["TKT-4170"], "removed": [], "changed": {
        "TKT-4101": ["first_response_at", "history", "messages", "resolved_at", "state"],
        "TKT-4102": ["history", "zendesk_tags"]}}}
    assert changes["changed_by"] == {"support": ["su_tickets"]}
    calls = [one for one in client.get("/admin/calls", headers=H).json()["items"] if one.get("door") == "zendesk"]
    assert [(one["operation"], one["outcome"], one["status"]) for one in calls] == [
        ("CreateTicket", "applied", 201), *[("UpdateTicket", "applied", 200)] * 4, (UPDATE, "applied", None),
        ("UpdateTicket", "refused", 422)]
    assert {(one["system"], one["effect"]) for one in calls} == {("support", "change")}
    assert client.post("/admin/reset/support", headers=H).json()["put_back"] == ["su_tickets"]
    assert store.data == start and not store.counters
    assert post(client, LEAST, **{"Idempotency-Key": "one"}).headers["x-idempotency-lookup"] == "miss"
    assert list(store.data["su_tickets"])[-1] == "TKT-4170"


def test_the_minute_is_worked_out_and_never_read(client, store):
    """Two companies that take the same calls hold the same records, whenever they take them."""
    def work():
        store.reset()
        for key, sent in ((None, LEAST), ("TKT-4170", {"status": "solved"}), (OPEN, {"tags": ["a"]})):
            assert send(client, key, sent).status_code in (200, 201)
        return picture(store)

    first = work()
    assert work() == first and store.data["su_tickets"]["TKT-4170"]["resolved_at"] == next_minute(FIRST)
