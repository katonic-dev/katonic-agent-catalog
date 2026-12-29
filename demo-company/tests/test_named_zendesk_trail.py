"""The trail of a ticket at the Zendesk door: audits with their events, and metrics. Every record is compared whole with the
second mapping, then the entries that only another door or a change writes, the parameters, the order and the side data.
Both styles of paging on the lists of this file are walked in test_named_zendesk_paging.py, but for the list of all audits."""

from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

import named_zendesk_second as second
import named_zendesk_second_trail as trail
from company_demo.named import support_records as writer
from company_demo.named.zendesk import trail as door
from conftest import H, create_app, make_env
from named_zendesk_second import AGENT, API, HOST, get, gid, last, num, oid, tool, uid

INTERCOM = "/support/intercom/mcp"
NOT_FOUND = {"error": "RecordNotFound", "description": "Not found"}
CARD, MASKED = "4111 1111 1111 1111", "[card number ending 1111]"
ALL = "C_zendesk-public-api_list_ticket_audits"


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


def body(reply, status=200):
    assert reply.status_code == status, reply.text
    assert reply.headers["x-demo-data"] == "simulated"
    return reply.json()


def bad(name, value, sentence):
    return {"error": f"Invalid {name} parameter: {value}", "description": sentence}


def bad_page(sentence):
    return {"errors": [{"code": "InvalidPaginationParameter", "title": sentence}]}


def trail_of(client, store, key):
    """The audits and the metric of a ticket, which are those of the second mapping."""
    held, metric = trail.audits(store.data, key), trail.metric(store.data, key)
    assert body(get(client, f"/tickets/{num(key)}/audits")) == {
        "audits": held, "count": len(held), "next_page": None, "previous_page": None}
    assert body(get(client, f"/tickets/{num(key)}/metrics")) == {"ticket_metric": metric}
    return held, metric


def rows_of(audit):
    return [(one["field_name"], one["value"], one["previous_value"]) for one in audit["events"] if one["type"] == "Change"]


# ------------------------------------------------------------------ the starting data
def test_the_81_audits_with_their_83_events(client, store):
    expected = trail.all_audits(store.data)
    held = body(get(client, "/ticket_audits"))
    assert held["audits"] == expected and len(expected) == 81
    assert all(set(audit) == trail.AUDIT_KEYS and audit["events"] for audit in expected)
    events = [event for audit in held["audits"] for event in audit["events"]]
    kinds = [event["type"] for event in events]
    assert (len(events), kinds.count("Comment"), kinds.count("Change")) == (83, 75, 8)
    keys = {"Comment": trail.COMMENT_EVENT_KEYS, "Change": trail.CHANGE_EVENT_KEYS}
    assert all(set(event) == keys[event["type"]] for event in events)
    assert len({event["id"] for event in events}) == 83


def test_the_audits_of_each_ticket_and_each_audit_alone(client, store):
    for key in store.data["su_tickets"]:
        for audit in trail_of(client, store, key)[0]:
            assert body(get(client, f"/tickets/{num(key)}/audits/{audit['id']}")) == {"audit": audit}


def test_a_comment_and_its_event_are_the_same_and_name_each_other(client):
    events = {event["id"]: event for audit in body(get(client, "/tickets/4153/audits"))["audits"] for event in audit["events"]}
    said = body(get(client, "/tickets/4153/comments"))["comments"]
    assert len(said) == 4
    for comment in said:
        assert events[comment["id"]] == {name: comment[name] for name in trail.COMMENT_EVENT_KEYS}


def test_every_audit_that_a_comment_names_is_found_and_every_ticket_that_a_metric_names(client, store):
    for key in store.data["su_tickets"]:
        for comment in body(get(client, f"/tickets/{num(key)}/comments"))["comments"]:
            audit = body(get(client, f"/tickets/{num(key)}/audits/{comment['audit_id']}"))["audit"]
            assert comment["id"] in [event["id"] for event in audit["events"]]
    metric = body(get(client, "/tickets/4157/metrics"))["ticket_metric"]
    assert body(client.get(metric["url"], headers=H)) == {"ticket_metric": metric}
    assert body(get(client, f"/tickets/{metric['ticket_id']}"))["ticket"]["id"] == 4157


def test_nothing_of_a_vulnerable_customer_or_of_ours_travels(client, store):
    text = "\n".join(get(client, path).text for path in ("/ticket_audits", "/ticket_metrics"))
    flag = next(iter(store.data["su_vulnerability_flags"].values()))
    for word in (flag["id"], flag["note"], *flag["indicators"], "vulnerab", "entered_by", "demo_data", "_meta", "zendesk.com"):
        assert word not in text, word
    assert writer.card_endings(text) == []


def test_two_things_at_one_minute_written_out(client):
    held = body(get(client, "/tickets/4156/audits"))["audits"]
    assert [audit["id"] for audit in held] == [4156300001, 4156300003]
    first, second_ = held
    assert [event["id"] for event in first["events"]] == [4156100000, 415630000102]
    assert first["via"] == {"channel": "phone_call_inbound", "source": {"from": {}, "to": {}, "rel": "inbound"}}
    assert first["events"][1] == {"id": 415630000102, "type": "Change", "field_name": "priority", "value": "high",
                                  "previous_value": None}
    assert second_ == {
        "id": 4156300003, "ticket_id": 4156, "created_at": "2026-11-26T08:00:00Z", "author_id": 2003385,
        "metadata": {"system": {}, "custom": {}}, "via": {"channel": "web", "source": {"from": {}, "to": {}, "rel": None}},
        "events": [{"id": 415630000301, "type": "Change", "field_name": "priority", "value": "normal",
                    "previous_value": "high"}]}


def test_nothing_is_added_that_the_trail_does_not_hold(client, store):
    for ident in (4116, 4131, 4191, 4195, 4196):  # solved or closed without an entry
        held = body(get(client, f"/tickets/{ident}/audits"))["audits"]
        assert [rows_of(audit) for audit in held] == [[]] * len(held)
    left_out = [key for key, one in store.data["su_tickets"].items() for entry in one["history"]
                if entry["what"] == "acknowledged"]
    assert len(left_out) == 6 and "acknowledged" not in get(client, "/ticket_audits").text


def test_the_44_metrics(client, store):
    expected = sorted((trail.metric(store.data, key) for key in store.data["su_tickets"]),
                      key=lambda one: (one["created_at"], one["id"]), reverse=True)
    held = body(get(client, "/ticket_metrics"))
    assert held == {"ticket_metrics": expected, "count": 44, "next_page": None, "previous_page": None}
    for metric in held["ticket_metrics"]:
        assert set(metric) == trail.METRIC_KEYS
        assert body(get(client, f"/ticket_metrics/{metric['id']}")) == {"ticket_metric": metric}


def test_what_the_44_metrics_add_up_to(client):
    held = {one["ticket_id"]: one for one in body(get(client, "/ticket_metrics"))["ticket_metrics"]}

    def minutes(name):
        return {ident: one[name]["calendar"] for ident, one in held.items() if one[name]["calendar"] is not None}

    solved = {4116: 5820, 4131: 7650, 4191: 1380, 4195: 10, 4196: 12}
    assert minutes("full_resolution_time_in_minutes") == solved
    assert minutes("first_resolution_time_in_minutes") == {**solved, 4157: 3240}
    first = minutes("reply_time_in_minutes")
    assert len(first) == 37 and sum(one["replies"] for one in held.values()) == 7
    assert sum(1 for ident in first if held[ident]["replies"] == 0) == 30
    assert sum(1 for one in held.values() if one["status_updated_at"] is None) == 31
    assert all(one["assigned_at"] is one["initially_assigned_at"] is None for one in held.values())
    assert (held[4157]["reopens"], held[4157]["solved_at"], held[4157]["status_updated_at"]) == (
        2, None, "2026-11-28T10:00:00Z")


# ------------------------------------------------------------------ entries that another door or a change writes
def intercom(client, key, **args):
    assert tool(client, "update_conversation", {"conversation_id": f"1{num(key):06d}", **args}, INTERCOM)[0] is False


@pytest.mark.parametrize("key", ["TKT-4101", "TKT-4153", "TKT-4157"])
def test_the_trail_after_the_changes_of_the_intercom_door(client, store, key):
    before = len(trail_of(client, store, key)[0])
    assert tool(client, "add_internal_note", {"conversation_id": f"1{num(key):06d}", "body": "Rang; nobody there."},
                INTERCOM)[0] is False
    note = trail_of(client, store, key)[0][-1]
    assert note["events"][0]["public"] is False and note["via"]["channel"] == "web"
    intercom(client, key, action="assign", assignee_id=3384)
    held, metric = trail_of(client, store, key)
    assert rows_of(held[-1])[0][:2] == ("assignee_id", "2003384")
    assert metric["assigned_at"] == held[-1]["created_at"]
    assert (metric["initially_assigned_at"] is None) is (key != "TKT-4101")
    intercom(client, key, action="snooze", snoozed_until=second.secs("2026-12-04T09:30"))
    intercom(client, key, action="open")
    assert len(trail_of(client, store, key)[0]) == before + 2  # neither the snooze nor its end makes an audit


def test_a_solved_ticket_that_is_closed_and_opened_at_the_intercom_door(client, store):
    key = next(key for key, one in store.data["su_tickets"].items() if one["state"] == "resolved")
    intercom(client, key, action="close")
    held, metric = trail_of(client, store, key)
    assert rows_of(held[-1]) == [("status", "closed", "solved"), ("5000110", "closed", "resolved")]
    assert metric["status_updated_at"] == held[-1]["created_at"]
    intercom(client, key, action="open")
    held, _ = trail_of(client, store, key)
    assert rows_of(held[-1]) == [("status", "solved", "closed"), ("5000110", "resolved", "closed")]


def test_every_word_the_writer_of_the_records_knows(client, store):
    """One change after another through the one writer, each at a minute of its own, as the routes that change make them."""
    key, by = "TKT-4153", "EMP-3386"
    ticket = store.data["su_tickets"][key]
    store.data["su_tickets"][key]["zendesk_tags"] = ["old"]
    owner, team, contact, customer = ticket["owner_id"], ticket["team"], ticket["contact_id"], ticket["customer_id"]
    was = {name: ticket[name] for name in ("subject", "priority", "category", "order_id")}
    word = {"category": second.option_value(was["category"])}
    groups = {one["name"]: str(gid(ident)) for ident, one in store.data["su_teams"].items()}
    other = next(one for one in store.data["su_teams"].values() if one["name"] != team)
    priority = "urgent" if was["priority"] != "urgent" else "low"
    category = "installation" if was["category"] != "installation" else "delivery"
    state = second.option_value(ticket["state"])
    steps = [
        (lambda at: writer.assign(ticket, "EMP-3384", other["name"]),
         [("assignee_id", "2003384", str(uid(owner))), ("group_id", groups[other["name"]], groups[team])]),
        (lambda at: writer.assign(ticket, "EMP-3384", None), [("group_id", None, groups[other["name"]])]),
        (lambda at: writer.assign(ticket, None, None), [("assignee_id", None, "2003384")]),
        (lambda at: writer.set_subject(ticket, "Another subject"), [("subject", "Another subject", was["subject"])]),
        (lambda at: writer.set_priority(ticket, priority), [("priority", priority, was["priority"])]),
        (lambda at: writer.set_field(ticket, "category", category), [("5000101", category, word["category"])]),
        (lambda at: writer.set_field(ticket, "order_id", "ORD-4502"), [("5000103", "ORD-4502", was["order_id"])]),
        (lambda at: writer.set_field(ticket, "order_id", None), [("5000103", None, "ORD-4502")]),
        (lambda at: writer.set_tags(ticket, ["vip", "Late"]), [("tags", ["vip", "Late"], ["old"])]),
        (lambda at: writer.set_requester(ticket, "CNT-2650", "CUS-619"),
         [("requester_id", "1002650", str(uid(contact))), ("organization_id", "3000619", str(oid(customer)))]),
        (lambda at: writer.set_requester(ticket, "CNT-2650", "CUS-644"), [("organization_id", "3000644", "3000619")]),
        (lambda at: writer.set_pending(ticket), [("status", "pending", "open"), ("5000110", "pending_customer", state)]),
        (lambda at: writer.solve(ticket, at), [("status", "solved", "pending"), ("5000110", "resolved", "pending_customer")]),
        (lambda at: writer.open_again(ticket), [("status", "open", "solved"), ("5000110", "open", "resolved")]),
        (lambda at: writer.solve(ticket, at), [("status", "solved", "open"), ("5000110", "resolved", "open")]),
        (lambda at: writer.close(ticket, at), [("status", "closed", "solved"), ("5000110", "closed", "resolved")])]
    assert ticket["state"] in ("open", "waiting on us") and was["order_id"] != "ORD-4502"
    for step, expected in steps:
        at = writer.stamp(writer.latest_moment(writer.TICKETS, ticket), "2026-11-30")
        assert writer.write(ticket, at, by, [step(at)])
        audit = trail_of(client, store, key)[0][-1]
        assert rows_of(audit) == expected
        assert audit["author_id"] == uid(by) and audit["created_at"] == second.t(at) and audit["via"]["channel"] == "web"
    metric = trail_of(client, store, key)[1]
    solved = [one["created_at"] for one in trail.audits(store.data, key) if ("status", "solved") in [
        row[:2] for row in rows_of(one)]]
    assert len(solved) == 2 and metric["solved_at"] == solved[1] and metric["reopens"] == 1
    assert metric["first_resolution_time_in_minutes"]["calendar"] < metric["full_resolution_time_in_minutes"]["calendar"]


def test_a_state_without_another_status_shows_the_company_s_word_alone(client, store):
    ticket = store.data["su_tickets"]["TKT-4157"]
    ticket["state"] = "waiting on us"
    ticket["history"].append({"at": "2026-11-30T09:00", "by": "EMP-3387", "what": "state changed", "from": "open",
                              "to": "waiting on us"})
    held, metric = trail_of(client, store, "TKT-4157")
    assert rows_of(held[-1]) == [("5000110", "waiting_on_us", "open")]
    assert metric["status_updated_at"] == "2026-11-30T09:00:00Z"


def test_an_assignment_or_a_snooze_that_also_moved_the_state(client, store):
    ticket, by = store.data["su_tickets"]["TKT-4101"], {"by": "EMP-3384"}
    ticket |= {"state": "open", "owner_id": "EMP-3384"}
    ticket["history"] += [
        {"at": "2026-11-30T12:00", **by, "what": "assigned", "owner_from": None, "owner_to": "EMP-3384", "team_from": None,
         "team_to": None, "from": "new", "to": "open"},
        {"at": "2026-11-30T12:01", **by, "what": "snoozed", "until": "2026-12-04T09:30", "from": "closed", "to": "open"},
        {"at": "2026-11-30T12:02", **by, "what": "snoozed", "until": "2026-12-04T09:30"},
        {"at": "2026-11-30T12:03", **by, "what": "a word nobody knows", "from": "a", "to": "b"}]
    held, metric = trail_of_known(client, store, "TKT-4101")
    assert [rows_of(audit) for audit in held[-2:]] == [
        [("assignee_id", "2003384", None), ("status", "open", "new"), ("5000110", "open", "new")],
        [("status", "open", "closed"), ("5000110", "open", "closed")]]
    assert metric["assigned_at"] == metric["initially_assigned_at"] == "2026-11-30T12:00:00Z"
    assert metric["status_updated_at"] == "2026-11-30T12:01:00Z" and metric["assignee_updated_at"] == "2026-11-30T12:03:00Z"


def trail_of_known(client, store, key):
    """The audits and the metric of a ticket whose history holds a word the second mapping does not know either."""
    return (body(get(client, f"/tickets/{num(key)}/audits"))["audits"],
            body(get(client, f"/tickets/{num(key)}/metrics"))["ticket_metric"])


def test_who_entered_a_message_for_another_is_the_author_of_the_audit(client, store):
    ticket = store.data["su_tickets"]["TKT-4153"]
    contact, at = ticket["contact_id"], "2026-11-30T12:00"
    writer.write(ticket, at, "EMP-3386", [writer.customer_message(at, contact, "Please ring me."),
                                          writer.set_priority(ticket, "urgent" if ticket["priority"] != "urgent" else "low"),
                                          writer.note("He rang.", "EMP-3387")], "EMP-3386")
    audit = trail_of(client, store, "TKT-4153")[0][-1]
    assert audit["author_id"] == uid("EMP-3386") and audit["via"]["channel"] == second.CHANNEL[ticket["channel"]]
    assert [(event["type"], event.get("author_id")) for event in audit["events"]] == [
        ("Change", None), ("Comment", uid("EMP-3387")), ("Comment", uid(contact))]
    assert [event["id"] % 100 for event in audit["events"][:1]] == [1]


def test_a_card_number_is_cut_in_every_event(client, store):
    ticket, by = store.data["su_tickets"]["TKT-4157"], {"by": "EMP-3387"}
    ticket["history"] += [
        {"at": "2026-11-30T10:00", **by, "what": "note", "text": f"note {CARD}"},
        {"at": "2026-11-30T10:01", **by, "what": "subject changed", "was": f"was {CARD}", "now": f"now {CARD}"},
        {"at": "2026-11-30T10:02", **by, "what": "field changed", "field": "site_address", "was": f"was {CARD}",
         "now": f"now {CARD}"}]
    ticket["messages"].append({"at": "2026-11-30T10:03", "from": ticket["contact_id"], "direction": "in", "text": CARD})
    held = get(client, "/tickets/4157/audits")
    assert CARD not in held.text and CARD not in get(client, "/ticket_audits").text
    note, subject, address, message = body(held)["audits"][-4:]
    assert note["events"][0]["body"] == f"note {MASKED}" and message["events"][0]["html_body"] == f"<p>{MASKED}</p>"
    assert rows_of(subject) == [("subject", f"now {MASKED}", f"was {MASKED}")]
    assert rows_of(address) == [("5000105", f"now {MASKED}", f"was {MASKED}")]


def test_the_audit_of_one_time_and_one_person_for_the_answer_of_a_change(client, store):
    call = SimpleNamespace(store=store, link=None)
    ticket = store.data["su_tickets"]["TKT-4153"]
    writer.write(ticket, "2026-11-30T12:00", "EMP-3386", [writer.set_subject(ticket, "Another")])
    assert door.audit_at(call, "TKT-4153", "2026-11-30T12:00", "EMP-3386") == trail.audits(store.data, "TKT-4153")[-1]
    assert door.audit_at(call, "TKT-4153", "2026-11-30T12:00", "EMP-3384") is None
    assert door.audit_at(call, "TKT-4153", "2026-11-30T12:01", "EMP-3386") is None


def test_a_ticket_that_arrives_has_one_audit_and_a_metric(client, store):
    key = client.post("/admin/simulate/ticket-opened", headers=H).json()["item_id"]
    held, metric = trail_of(client, store, key)
    assert len(held) == 1 and metric["status_updated_at"] == metric["created_at"] and metric["replies"] == 0
    assert body(get(client, "/ticket_metrics"))["count"] == 45


# ------------------------------------------------------------------ the list of all audits: cursors only
@pytest.mark.parametrize("size", [1, 7, 100])
def test_all_audits_forth_and_back(client, store, size):
    whole, pages = [one["id"] for one in trail.all_audits(store.data)], []
    held = body(get(client, f"/ticket_audits?page[size]={size}"))
    assert held["before_url"] is None
    while True:
        assert list(held) == ["audits", "after_url", "after_cursor", "before_url", "before_cursor"]
        pages.append([one["id"] for one in held["audits"]])
        if held["after_url"] is None:
            break
        assert held["after_url"] == f"{HOST}{API}/ticket_audits.json?page[size]={size}&page[after]={held['after_cursor']}"
        held = body(client.get(held["after_url"], headers=H))
    assert [ident for page in pages for ident in page] == whole and all(len(page) == size for page in pages[:-1])
    for page in pages[-2::-1]:
        assert held["before_url"].endswith(f"page[size]={size}&page[before]={held['before_cursor']}")
        held = body(client.get(held["before_url"], headers=H))
        assert [one["id"] for one in held["audits"]] == page
    assert held["before_url"] is None


def test_all_audits_read_a_cursor_without_a_size(client, store):
    model = store.data["su_tickets"]["TKT-4157"]  # 5 audits; with four copies there are more than one page of 100
    for number in range(5000, 5004):
        store.data["su_tickets"][f"TKT-{number}"] = {**model, "id": f"TKT-{number}"}
    first = body(get(client, "/ticket_audits"))
    assert len(first["audits"]) == 100 and first["after_url"] == (
        f"{HOST}{API}/ticket_audits.json?page[after]={first['after_cursor']}")
    rest = body(client.get(first["after_url"], headers=H))
    assert len(rest["audits"]) == 1 and rest["after_url"] is None and "reason" not in last(store)
    assert body(get(client, f"/ticket_audits?page[before]={rest['before_cursor']}")) == first
    assert body(get(client, f"/ticket_audits?page[size]=100&page[after]={first['after_cursor']}"), 400) == bad_page(
        "page[after] is not valid")


def test_what_the_list_of_all_audits_refuses(client, store):
    for sent in ("0", "-1", "101", "x"):
        says = bad_page(f"page[size] must be a positive integer <= 100; got {sent}")
        assert body(get(client, f"/ticket_audits?page[size]={sent}"), 400) == says
    assert tool(client, ALL, {"page": {"size": 101}}) == (
        True, bad_page("page[size] must be a positive integer <= 100; got 101"))
    for name in ("page[after]", "page[before]"):
        assert body(get(client, f"/ticket_audits?{name}=x"), 400) == bad_page(f"{name} is not valid")
    assert body(get(client, "/ticket_audits?page[after]=x&page[before]=y"), 400) == bad_page(
        "page[after] cannot come with page[before]. Send one of them.")
    whole = body(get(client, "/ticket_audits"))
    assert body(get(client, "/ticket_audits?page=2&per_page=3")) == whole  # the reference prints neither for this list
    assert last(store)["ignored"] == ["page", "per_page"]


def test_all_audits_are_the_administrator_s(client, store):
    says = "Only an administrator may do this. EMP-3384 is an agent; EMP-3043 is the administrator."
    refusal = {"error": "Forbidden", "description": says}
    for reply in (get(client, "/ticket_audits", headers={**H, "X-Demo-User": AGENT}), get(client, "/ticket_audits", user=AGENT)):
        assert body(reply, 403) == refusal and last(store)["reason"] == says
    assert tool(client, ALL, {}, f"/support/zendesk/mcp?user={AGENT}") == (True, refusal)
    for path in ("/tickets/4157/audits", "/tickets/4157/audits/4157300001", "/tickets/4157/metrics", "/ticket_metrics",
                 "/ticket_metrics/8004157"):  # the others are for every employee
        assert body(get(client, path, headers={**H, "X-Demo-User": AGENT})) == body(get(client, path))


# ------------------------------------------------------------------ parameters
def test_only_audits_that_hold_an_event_of_a_type(client):
    def idents(query):
        return [one["id"] % 1000 for one in body(get(client, f"/tickets/{query}"))["audits"]]

    assert idents("4157/audits") == [1, 2, 3, 4, 5]
    assert idents("4157/audits?filter_events[]=Comment") == [1]
    assert idents("4157/audits?filter_events[]=Change") == [2, 3, 4, 5]
    assert idents("4157/audits?filter_events[]=Create") == []
    assert idents("4157/audits?filter_events[]=Comment&filter_events[]=Change") == [1, 2, 3, 4, 5]
    assert idents("4156/audits?filter_events[]=Change") == [1, 3]  # the first holds a Comment as well, which is cut
    held = body(get(client, "/tickets/4156/audits?filter_events[]=Change"))["audits"][0]
    assert [(event["id"], event["type"]) for event in held["events"]] == [(415630000102, "Change")]


@pytest.mark.parametrize("types", [("Comment",), ("Change",), ("Comment", "Change"), ("Change", "Create"), ("Create",)])
def test_the_types_of_events_cut_the_events_of_every_ticket(client, store, types):
    """An audit without an event of the asked types is not listed, and count and pages go by the audits listed."""
    query, cut = "&".join(f"filter_events[]={name}" for name in types), 0
    for key in store.data["su_tickets"]:
        expected = trail.audits_with(store.data, key, *types)
        held = body(get(client, f"/tickets/{num(key)}/audits?{query}"))
        assert (held["audits"], held["count"], held["next_page"]) == (expected, len(expected), None)
        cut += len(trail.audits(store.data, key)) - len(expected)
    assert (cut == 0) is (set(types) >= {"Comment", "Change"})


@pytest.mark.parametrize("style", ["per_page=1", "page[size]=1"])
def test_pages_go_by_the_audits_that_are_listed(client, store, style):
    expected, found = trail.audits_with(store.data, "TKT-4157", "Change"), []
    address = f"{HOST}{API}/tickets/4157/audits?filter_events[]=Change&{style}"
    while address:
        held = body(client.get(address, headers=H))
        found += held["audits"]
        address = held["links"]["next"] if "links" in held else held["next_page"]
        assert held.get("count", 4) == 4
    assert found == expected and len(found) == 4


def test_a_type_that_no_audit_of_the_ticket_holds(client):
    for query, name in (("Create", "filter_events[]"), ("Change", "filter_events[]")):
        held = body(get(client, "/tickets/4101/audits", **{name: query}))
        assert held == {"audits": [], "count": 0, "next_page": None, "previous_page": None}
        held = body(get(client, f"/tickets/4101/audits?{name}={query}&page[size]=5"))
        assert held["audits"] == [] and held["meta"] == {"has_more": False, "after_cursor": None, "before_cursor": None}


def test_one_type_without_the_brackets_of_its_name_is_read_as_well(client, store):
    assert body(get(client, f"{AUDITS}?filter_events=Change")) == body(get(client, f"{AUDITS}?filter_events[]=Change"))
    assert "ignored" not in store.calls[-2]


@pytest.mark.parametrize("style", ["per_page=2", "page[size]=2"])
def test_a_page_address_with_two_types_leads_to_the_next_page(client, style):
    query = "filter_events[]=Comment&filter_events[]=Change"
    whole, held, found = body(get(client, f"/tickets/4157/audits?{query}"))["audits"], None, []
    address = f"{HOST}{API}/tickets/4157/audits?{query}&{style}"
    while address:
        held = body(client.get(address, headers=H))
        found += held["audits"]
        address = held["links"]["next"] if "links" in held else held["next_page"]
        assert address is None or query in address
    assert found == whole and len(whole) == 5


AUDITS = "/tickets/4157/audits"


@pytest.mark.parametrize("name, value, shown, sentence", [
    ("filter_events[]", "Notification", "filter_events", "Parameter filter_events[0] must be one of: Comment, Change, Create."),
    ("filter_events[]", "", "filter_events", "Parameter filter_events holds fewer than 1 items."),
    ("include", "brands", "include", "Parameter include takes users, organizations, groups, tickets."),
    ("include", "", "include", "Parameter include holds fewer than 1 items."),
    ("sort_order", "up", "sort_order", "Parameter sort_order must be one of: asc, desc."),
])
def test_a_bad_value_is_refused_by_its_name(client, store, name, value, shown, sentence):
    assert body(get(client, AUDITS, **{name: value}), 400) == bad(shown, value, sentence)
    assert (last(store)["outcome"], last(store)["reason"]) == ("refused", sentence)


@pytest.mark.parametrize("name", ["include_boundary_indicators", "include_item_cursors"])
def test_a_parameter_that_is_not_served(client, name):
    says = f"This door does not serve the parameter {name}: send it as false or leave it out."
    assert body(get(client, AUDITS, **{name: "true"}), 400) == bad(name, "true", says)
    assert body(get(client, AUDITS, **{name: "false"})) == body(get(client, AUDITS))


# ------------------------------------------------------------------ the order
def test_the_order_of_the_audits_of_a_ticket(client):
    whole = body(get(client, AUDITS))["audits"]
    assert len({one["created_at"] for one in whole}) == 5
    for query, down in (("sort_order=asc", False), ("sort_order=desc", True), ("page[size]=9&sort=created_at", False),
                        ("page[size]=9&sort=-created_at", True)):
        assert body(get(client, f"{AUDITS}?{query}"))["audits"] == (whole[::-1] if down else whole)
    says = "sort goes with paging by cursor. Send page[size] with it, or sort_order in its place."
    assert body(get(client, f"{AUDITS}?sort=created_at"), 400) == bad_page(says)
    says = "sort_order cannot come with page[size]. Send sort in its place, or page and per_page for numbered pages."
    assert body(get(client, f"{AUDITS}?page[size]=9&sort_order=asc"), 400) == bad_page(says)
    says = "Parameter sort must be one of: created_at, -created_at."
    assert body(get(client, f"{AUDITS}?page[size]=9&sort=id"), 400) == bad_page(says)


def test_two_people_at_one_minute_stand_by_id_in_both_directions(client, store):
    at = "2026-11-30T12:00"
    store.data["su_tickets"]["TKT-4157"]["history"] += [
        {"at": at, "by": by, "what": "note", "text": "One."} for by in ("EMP-3387", "EMP-3386")]
    up, down = (body(get(client, AUDITS, sort_order=way))["audits"] for way in ("asc", "desc"))
    assert [one["id"] % 100 for one in up] == [1, 2, 3, 4, 5, 6, 7]
    assert [one["id"] % 100 for one in down] == [6, 7, 5, 4, 3, 2, 1]


@pytest.mark.parametrize("style", ["page[size]=100&", ""])
@pytest.mark.parametrize("word", ["id", "created_at", "updated_at"])
def test_every_sort_of_the_metrics(client, store, word, style):
    rows = sorted((trail.metric(store.data, key) for key in store.data["su_tickets"]), key=lambda one: one["id"])
    for sign in ("", "-"):
        held = body(get(client, f"/ticket_metrics?{style}sort={sign}{word}"))["ticket_metrics"]
        assert held == sorted(rows, key=lambda one: one[word], reverse=bool(sign))


def test_a_bad_sort_of_the_metrics(client):
    words = "created_at, -created_at, updated_at, -updated_at, id, -id"
    assert body(get(client, "/ticket_metrics?sort=replies"), 400) == bad_page(f"Parameter sort must be one of: {words}.")


# ------------------------------------------------------------------ side data
def test_the_side_data_of_audits(client, store):
    data, ticket = store.data, store.data["su_tickets"]["TKT-4157"]
    held = body(get(client, AUDITS, include="tickets,users,groups,organizations,users"))
    assert list(held) == ["audits", "tickets", "users", "groups", "organizations", "count", "next_page", "previous_page"]
    assert held["tickets"] == [second.ticket(data, "TKT-4157")]
    assert held["users"] == [second.user(data, key) for key in (ticket["contact_id"], "EMP-3387")]
    assert held["groups"] == [second.group(data, "TEAM-3")]
    assert held["organizations"] == [second.organization(data, ticket["customer_id"])]
    first = body(get(client, f"{AUDITS}?page[size]=2&include=users"))
    assert [one["external_id"] for one in first["users"]] == ["EMP-3387"]  # the authors of the page alone
    none = body(get(client, f"{AUDITS}?filter_events[]=Create&include=users,groups,organizations,tickets"))
    assert none["users"] == none["groups"] == none["organizations"] == none["tickets"] == none["audits"] == []
    assert body(get(client, "/tickets/4105/audits", include="groups"))["groups"] == []  # with no team yet


# ------------------------------------------------------------------ records that are not there
@pytest.mark.parametrize("path, says", [
    ("/tickets/9999/audits", "There is no ticket with the id 9999."),
    ("/tickets/9999/audits/4157300001", "There is no ticket with the id 9999."),
    ("/tickets/4156/audits/4157300001", "There is no audit with the id 4157300001 on the ticket 4156."),
    ("/tickets/4157/audits/4157300009", "There is no audit with the id 4157300009 on the ticket 4157."),
    ("/tickets/4156/audits/4156300002", "There is no audit with the id 4156300002 on the ticket 4156."),
    ("/tickets/4157/audits/4157100000", "There is no audit with the id 4157100000 on the ticket 4157."),
    ("/tickets/8004157/metrics", "There is no ticket with the id 8004157."),
    ("/ticket_metrics/4157", "There is no ticket metric with the id 4157."),
    ("/ticket_metrics/8009999", "There is no ticket metric with the id 8009999."),
])
def test_a_record_that_is_not_there(client, store, path, says):
    assert body(get(client, path), 404) == NOT_FOUND
    assert last(store)["reason"] == says


@pytest.mark.parametrize("path", ["/tickets/TKT-4157/audits", "/tickets/4157/audits/first", "/ticket_metrics/TKT-4157"])
def test_a_word_where_an_id_stands(client, path):
    assert body(get(client, path), 404) == NOT_FOUND


# ------------------------------------------------------------------ tools
@pytest.mark.parametrize("name, args, path", [
    (ALL, {}, "/ticket_audits"), (ALL, {"page": {"size": 3}}, "/ticket_audits?page[size]=3"),
    ("C_zendesk-public-api_list_ticket_metrics", {"page": {"size": 5}, "sort": "-id"}, "/ticket_metrics?page[size]=5&sort=-id"),
    ("C_zendesk-public-api_list_ticket_metrics", {"page": 2, "per_page": 9}, "/ticket_metrics?page=2&per_page=9"),
    ("C_zendesk-public-api_show_ticket_metrics", {"ticket_metric_id": 8004157}, "/ticket_metrics/8004157"),
])
def test_a_tool_answers_with_the_body_of_its_route(client, name, args, path):
    assert tool(client, name, args) == (False, body(get(client, path)))


def test_a_tool_refuses_as_its_route(client):
    assert tool(client, "C_zendesk-public-api_show_ticket_metrics", {"ticket_metric_id": 4157}) == (True, NOT_FOUND)
