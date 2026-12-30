"""UpdateTicket of the Zendesk door: what each field writes, the steps of the status, and the safe update.

Each update is compared whole with what the test wrote out by hand: the fields, the entries of the history, the messages.
"""

import pytest
from fastapi.testclient import TestClient

from conftest import create_app, make_env
from named_zendesk_changes import audit_of, changed, details, next_time, picture, put, refused, seen_everywhere
from named_zendesk_second import ADMIN, AGENT, get, last, num, staff, t, ticket, uid

NEW, OPEN, WAITING, PENDING, RESOLVED = "TKT-4101", "TKT-4118", "TKT-4121", "TKT-4155", "TKT-4116"
ORDERS, RETURNS, ACCOUNTS = "Orders and deliveries", "Returns and refunds", "Accounts and invoices"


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


# ------------------------------------------------------------------ the status
def moved(before, after):
    return {"what": "state changed", "from": before, "to": after}


SOLVED = "2026-11-28T10:00"  # when the resolved ticket was resolved
REOPENED = {"what": "reopened", "from": "resolved", "to": "open", "was_resolved_at": SOLVED}
CLOSES = {"state": "closed", "closed_at": "AT", "resolved_at": "AT"}
STEPS = [  # the ticket, the status sent, the fields, the entries
    (NEW, "new", {}, []), (NEW, "open", {"state": "open"}, [moved("new", "open")]),
    (NEW, "pending", {"state": "pending customer"}, [moved("new", "pending customer")]),
    (NEW, "solved", {"state": "resolved", "resolved_at": "AT"}, [{"what": "resolved", "from": "new", "to": "resolved"}]),
    (NEW, "closed", CLOSES, [moved("new", "closed")]),
    (OPEN, "open", {}, []), (OPEN, "pending", {"state": "pending customer"}, [moved("open", "pending customer")]),
    (OPEN, "solved", {"state": "resolved", "resolved_at": "AT"}, [{"what": "resolved", "from": "open", "to": "resolved"}]),
    (OPEN, "closed", CLOSES, [moved("open", "closed")]),
    (WAITING, "open", {}, []), (WAITING, "pending", {"state": "pending customer"}, [moved("waiting on us", "pending customer")]),
    (WAITING, "solved", {"state": "resolved", "resolved_at": "AT"},
     [{"what": "resolved", "from": "waiting on us", "to": "resolved"}]),
    (WAITING, "closed", CLOSES, [moved("waiting on us", "closed")]),
    (PENDING, "open", {"state": "open"}, [moved("pending customer", "open")]), (PENDING, "pending", {}, []),
    (PENDING, "solved", {"state": "resolved", "resolved_at": "AT"},
     [{"what": "resolved", "from": "pending customer", "to": "resolved"}]),
    (PENDING, "closed", CLOSES, [moved("pending customer", "closed")]),
    (RESOLVED, "open", {"state": "open", "resolved_at": None}, [REOPENED]),
    (RESOLVED, "pending", {"state": "pending customer", "resolved_at": None}, [REOPENED, moved("open", "pending customer")]),
    (RESOLVED, "solved", {}, []), (RESOLVED, "closed", {"state": "closed", "closed_at": "AT"}, [moved("resolved", "closed")])]


@pytest.mark.parametrize("key, status, fields, entries", STEPS, ids=[f"{row[0]}-{row[1]}" for row in STEPS])
@pytest.mark.parametrize("snoozed", [False, True])
def test_every_step_of_the_status(client, store, key, status, fields, entries, snoozed):
    if snoozed:  # a value of the Intercom door: closing clears it, every other step leaves it
        store.data["su_tickets"][key]["snoozed_until"] = "2026-12-04T09:30"
        if status == "closed":
            fields = {**fields, "snoozed_until": None}
    changed(client, store, key, {"status": status}, fields, entries)
    if not snoozed:
        seen_everywhere(client, store, key)


@pytest.mark.parametrize("key", [OPEN, WAITING, PENDING, RESOLVED])
def test_no_way_back_to_new_and_no_hold(client, store, key):
    refused(client, store, key, {"status": "new"},
            details(status=("invalid", "A ticket that is no longer new cannot be made new again.")))
    refused(client, store, key, {"status": "hold"},
            details(status=("invalid", "The company has no state for a ticket on hold. Use pending.")))


def test_the_worked_case_of_the_design(client, store):
    says = "The delivery is booked for 1 December."
    answer = changed(client, store, NEW, {"status": "solved", "comment": {"body": says}},
                     {"state": "resolved", "resolved_at": "2026-11-30T08:31", "first_response_at": "2026-11-30T08:31"},
                     [{"at": "2026-11-30T08:31", "by": "EMP-3043", "what": "resolved", "from": "new", "to": "resolved"}],
                     [{"at": "2026-11-30T08:31", "from": "EMP-3043", "direction": "out", "text": says}])
    audit = answer["audit"]
    assert (audit["id"], audit["author_id"], audit["created_at"]) == (4101300002, 2003043, "2026-11-30T08:31:00Z")
    assert [(one["id"], one["type"], one.get("field_name"), one.get("previous_value"), one.get("value"))
            for one in audit["events"]] == [
        (410130000201, "Change", "status", "new", "solved"), (410130000202, "Change", "5000110", "new", "resolved"),
        (4101100001, "Comment", None, None, None)]
    seen_everywhere(client, store, NEW)


# ------------------------------------------------------------------ the steps the product takes by itself
def out(text, by=None):
    return {"direction": "out", "text": text, **({"from": by} if by else {})}


def said_by(key):
    return {"from": key, "direction": "in", "text": "x", "entered_by": ADMIN}


def test_an_assignee_opens_a_new_ticket_unless_a_status_is_sent(client, store):
    given = {"what": "assigned", "owner_from": None, "owner_to": AGENT, "team_from": None, "team_to": None}
    changed(client, store, NEW, {"assignee_id": uid(AGENT)}, {"owner_id": AGENT, "state": "open"}, [given, moved("new", "open")])
    changed(client, store, "TKT-4102", {"assignee_id": uid(AGENT), "status": "new"}, {"owner_id": AGENT}, [given])
    changed(client, store, "TKT-4102", {"assignee_id": uid(AGENT)})  # the ticket has this assignee: nobody is set
    changed(client, store, "TKT-4103", {"assignee_id": uid(AGENT), "status": "pending"},
            {"owner_id": AGENT, "state": "pending customer"}, [given, moved("new", "pending customer")])
    changed(client, store, "TKT-4104", {"group_id": 4000001}, {"team": ORDERS}, [
        {**given, "owner_to": None, "team_to": ORDERS}])
    changed(client, store, "TKT-4105", {"assignee_id": uid(AGENT), "group_id": 4000002}, {"team": RETURNS}, [
        {**given, "owner_to": None, "team_to": RETURNS}])  # not kept, so the ticket stays new


@pytest.mark.parametrize("key, contact, fields, entries", [
    (PENDING, "CNT-2628", {"state": "open"}, [moved("pending customer", "open")]),
    (RESOLVED, "CNT-2603", {"state": "open", "resolved_at": None}, [REOPENED]),
    (NEW, "CNT-2603", {}, []), (OPEN, "CNT-2601", {}, []), (WAITING, "CNT-2613", {}, [])])
def test_the_requester_s_comment_opens_a_pending_or_solved_ticket(client, store, key, contact, fields, entries):
    changed(client, store, key, {"comment": {"body": "x", "author_id": uid(contact)}}, fields, entries, [said_by(contact)])
    seen_everywhere(client, store, key)


@pytest.mark.parametrize("key, contact, status", [(PENDING, "CNT-2628", "pending"), (RESOLVED, "CNT-2603", "solved")])
def test_the_requester_s_comment_opens_nothing_when_a_status_is_sent(client, store, key, contact, status):
    changed(client, store, key, {"comment": {"body": "x", "author_id": uid(contact)}, "status": status}, {}, [],
            [said_by(contact)])


def test_nobody_else_s_comment_changes_the_status(client, store):
    store.data["su_tickets"][OPEN] |= {"state": "pending customer"}
    changed(client, store, OPEN, {"comment": {"body": "x", "author_id": 1002602}}, {}, [], [said_by("CNT-2602")])
    changed(client, store, OPEN, {"comment": {"body": "x"}}, {}, [], [out("x")])
    changed(client, store, RESOLVED, {"comment": {"body": "x"}}, {}, [], [out("x")])
    changed(client, store, RESOLVED, {"comment": {"body": "x", "public": False}}, {}, [{"what": "note", "text": "x"}])
    changed(client, store, NEW, {"comment": {"body": "x"}}, {"first_response_at": "AT"}, [], [out("x")])


def test_the_requester_is_the_one_after_the_change(client, store):
    """TKT-4155 goes to another contact, whose comment in the same call is then the requester's."""
    record = store.data["su_tickets"][PENDING]
    changed(client, store, PENDING, {"requester_id": 1002601, "comment": {"body": "x", "author_id": 1002601}},
            {"contact_id": "CNT-2601", "customer_id": "CUS-601", "state": "open"},
            [{"what": "requester changed", "contact_was": record["contact_id"], "contact_now": "CNT-2601",
              "customer_was": record["customer_id"], "customer_now": "CUS-601"}, moved("pending customer", "open")],
            [said_by("CNT-2601")])


# ------------------------------------------------------------------ comments
def test_every_employee_replies_and_notes_in_person_and_for_another(client, store):
    for key in staff(store.data):
        changed(client, store, OPEN, {"comment": {"html_body": "<p>One</p><p>two</p>", "public": True}}, {}, [],
                [out("One\n\ntwo")], user=key)
        changed(client, store, OPEN, {"comment": {"html_body": "seen", "public": False, "uploads": []}}, {},
                [{"what": "note", "text": "seen"}], user=key)
        other = {} if key == AGENT else {"entered_by": AGENT}
        changed(client, store, OPEN, {"comment": {"body": "x", "author_id": uid(key)}}, {}, [], [{**out("x", key), **other}],
                user=AGENT)
        changed(client, store, OPEN, {"comment": {"body": "x", "author_id": uid(key), "public": False}}, {},
                [{"by": key, "what": "note", "text": "x", **other}], user=AGENT)
    seen_everywhere(client, store, OPEN)


def test_a_contact_of_the_customer_writes_also_where_nobody_asked(client, store):
    changed(client, store, "TKT-4105", {"comment": {"body": "x", "author_id": 1002607}}, {}, [], [said_by("CNT-2607")])
    seen_everywhere(client, store, "TKT-4105")


def test_the_last_comment_a_ticket_takes(client, store):
    entries = [{"at": "2026-11-30T09:00", "by": ADMIN, "what": "note", "text": "n"}] * 4998
    store.data["su_tickets"][NEW]["history"] += entries
    changed(client, store, NEW, {"comment": {"body": "x", "public": False}}, {}, [{"what": "note", "text": "x"}])
    full = details(comment=("invalid", "The ticket has 5,000 comments and takes no more."))
    refused(client, store, NEW, {"comment": {"body": "x"}}, full)
    changed(client, store, NEW, {"priority": "high"}, {"priority": "high"}, [
        {"what": "priority changed", "from": "normal", "to": "high"}])


# ------------------------------------------------------------------ the person and the group
def given_to(owner, team, before):
    return [{"what": "assigned", "owner_from": before[0], "owner_to": owner, "team_from": before[1], "team_to": team}]


@pytest.mark.parametrize("sent, owner, team", [
    ({"assignee_id": 2003391}, "EMP-3391", ORDERS), ({"assignee_id": None}, None, ORDERS),
    ({"group_id": 4000001}, "EMP-3384", ORDERS), ({"group_id": 4000002}, None, RETURNS), ({"group_id": None}, None, None),
    ({"assignee_id": 2003385, "group_id": 4000001}, "EMP-3385", ORDERS),
    ({"assignee_id": 2003385, "group_id": 4000002}, None, RETURNS),
    ({"assignee_id": 2003380, "group_id": None}, "EMP-3380", None),
    ({"assignee_id": 2003380, "group_id": 4000001}, "EMP-3380", ORDERS), ({"assignee_id": None, "group_id": None}, None, None),
    ({"assignee_id": None, "group_id": 4000004}, None, ACCOUNTS), ({"assignee_id": 2003384, "group_id": 4000001}, AGENT, ORDERS),
    ({"assignee_id": 2003384}, AGENT, ORDERS), ({"assignee_email": None}, AGENT, ORDERS)])
def test_the_person_and_the_group(client, store, sent, owner, team):
    same = (owner, team) == (AGENT, ORDERS)
    changed(client, store, OPEN, sent, {} if same else {"owner_id": owner, "team": team},
            [] if same else given_to(owner, team, (AGENT, ORDERS)))
    seen_everywhere(client, store, OPEN)


# held by a person who has a seat, and not in the group the ticket stands in
OUTSIDE = ["TKT-4143", "TKT-4144", "TKT-4145", "TKT-4146", "TKT-4147", "TKT-4192"]


def test_the_group_the_ticket_already_has_changes_nothing(client, store):
    teams = {one["name"]: [one["team_leader_id"], *one["advisers"]] for one in store.data["su_teams"].values()}
    assert OUTSIDE == [key for key, one in store.data["su_tickets"].items()
                       if one["owner_id"] and one["owner_id"] not in teams[one["team"]]]
    for key, held in store.data["su_tickets"].items():
        if held["state"] == "closed":
            continue
        read = get(client, f"/tickets/{num(key)}").json()["ticket"]
        both = {name: read[name] for name in ("assignee_id", "group_id")}
        assert (both["assignee_id"], both["group_id"] is None) == (uid(held["owner_id"]), held["team"] is None)
        audits = get(client, f"/tickets/{num(key)}/audits").json()
        for sent in (both, {"group_id": both["group_id"]}):
            assert changed(client, store, key, sent)["audit"] is None  # the whole store is as it was
        assert get(client, f"/tickets/{num(key)}/audits").json() == audits


def test_the_same_group_with_another_person(client, store):
    """The rule of the group goes on for a person who is not the one the ticket has."""
    key, team, was = "TKT-4143", ORDERS, "EMP-3387"
    changed(client, store, key, {"assignee_id": 2003385, "group_id": 4000001}, {"owner_id": "EMP-3385"},
            given_to("EMP-3385", team, (was, team)))
    store.reset()
    for person in (2003388, None):  # one who has no seat in this group, and nobody
        changed(client, store, key, {"assignee_id": person, "group_id": 4000001}, {"owner_id": None},
                given_to(None, team, (was, team)))
        store.reset()
    refused(client, store, key, {"assignee_id": 2003105, "group_id": 4000001}, details(assignee_id=(
        "invalid", "2003105 has no seat in a group and can be given no ticket.")))


def test_no_group_sent_back_to_a_ticket_without_one(client, store):
    changed(client, store, "TKT-4101", {"assignee_id": uid(AGENT)}, {"owner_id": AGENT, "state": "open"}, [
        *given_to(AGENT, None, (None, None)), moved("new", "open")])
    changed(client, store, "TKT-4101", {"assignee_id": uid(AGENT), "group_id": None})
    changed(client, store, "TKT-4101", {"group_id": None})
    changed(client, store, "TKT-4101", {"assignee_id": 2003385, "group_id": None}, {"owner_id": "EMP-3385"},
            given_to("EMP-3385", None, (AGENT, None)))


def test_each_of_the_19_as_an_assignee(client, store):
    seats = {key for team in store.data["su_teams"].values() for key in [team["team_leader_id"], *team["advisers"]]}
    assert len(seats) == 12
    for key in staff(store.data):
        if key in seats:
            before = store.data["su_tickets"][OPEN]["owner_id"]
            same = before == key
            changed(client, store, OPEN, {"assignee_id": uid(key)}, {} if same else {"owner_id": key},
                    [] if same else given_to(key, ORDERS, (before, ORDERS)))
            continue
        for more in ({}, {"group_id": 4000001}):
            refused(client, store, OPEN, {"assignee_id": uid(key), **more}, details(assignee_id=(
                "invalid", f"{uid(key)} has no seat in a group and can be given no ticket.")))


# ------------------------------------------------------------------ the other fields
@pytest.mark.parametrize("sent, now", [
    ({"subject": " A \n b "}, "A b"), ({"subject": ""}, ""), ({"raw_subject": "raw", "subject": "plain"}, "raw"),
    ({"raw_subject": "closed"}, "closed"), ({"subject": "Fallback {{x}}"}, "Fallback {{x}}")])
def test_the_subject(client, store, sent, now):
    was = store.data["su_tickets"][OPEN]["subject"]
    changed(client, store, OPEN, sent, {"subject": now}, [{"what": "subject changed", "was": was, "now": now}])
    changed(client, store, OPEN, sent)  # the same again changes nothing
    seen_everywhere(client, store, OPEN)


def test_the_priority(client, store):
    was = "normal"
    for now in ("urgent", "low", "high", "normal"):
        changed(client, store, OPEN, {"priority": now}, {"priority": now}, [{"what": "priority changed", "from": was, "to": now}])
        changed(client, store, OPEN, {"priority": now})
        was = now
    seen_everywhere(client, store, OPEN)


FIELDS = [(5000101, "category", "installation", "installation"), (5000101, "category", "returns_and_refunds", "returns and refunds"),
          (5000102, "impact", "a_site_stopped", "a site stopped"), (5000103, "order_id", " ORD-1\n x", "ORD-1 x"),
          (5000104, "invoice_number", "INV-1", "INV-1"),
          (5000105, "site_address", "1 High St <rear>\nTown", "1 High St <rear> Town"),
          (5000106, "job_number", "J 7", "J 7"), (5000107, "asset_tag", "A-7", "A-7"), (5000108, "topic_id", " TP-20 ", "TP-20")]


@pytest.mark.parametrize("ident, name, sent, now", FIELDS)
def test_a_ticket_field_set_the_same_again_and_cleared(client, store, ident, name, sent, now):
    was = store.data["su_tickets"][OPEN][name]
    body = {"custom_fields": [{"id": ident, "value": sent}]}
    changed(client, store, OPEN, body, {name: now}, [{"what": "field changed", "field": name, "was": was, "now": now}])
    changed(client, store, OPEN, body)
    seen_everywhere(client, store, OPEN)
    if name not in ("category", "impact"):
        for nothing in (None, "", " \n "):
            changed(client, store, OPEN, body) if store.data["su_tickets"][OPEN][name] else put(client, OPEN, body)
            cleared = {"custom_fields": [{"id": ident, "value": nothing}]}
            changed(client, store, OPEN, cleared, {name: None}, [{"what": "field changed", "field": name, "was": now, "now": None}])
            changed(client, store, OPEN, cleared)
        seen_everywhere(client, store, OPEN)


def test_what_a_ticket_shows_can_be_sent_back(client, store):
    """The values of every ticket as they are read, in the fields that take the present value: nothing is written."""
    for key, held in store.data["su_tickets"].items():
        if held["state"] == "closed":
            continue
        shown = ticket(store.data, key)
        body = {name: shown[name] for name in (
            "subject", "raw_subject", "priority", "status", "custom_fields", "tags", "external_id", "submitter_id",
            "support_type", "organization_id", "type", "problem_id", "due_at", "brand_id", "collaborator_ids")}
        body["via_id"] = {"web form": 0, "email": 4, "chat": 29, "phone": 34}[held["channel"]]
        body |= {"requester_id": shown["requester_id"]} if shown["requester_id"] else {}
        changed(client, store, key, body)


@pytest.mark.parametrize("sent, contact, customer", [
    ({"requester_id": 1002602}, "CNT-2602", "CUS-601"), ({"requester": "FABIAN.coyle@corrin-building.example"}, "CNT-2603", "CUS-602"),
    ({"requester": {"email": "lionel.carrow@tilbrook-hotels.example"}, "organization_id": 3000644}, "CNT-2650", "CUS-644"),
    ({"requester": "1002635"}, "CNT-2635", "CUS-644")])
def test_the_requester_and_the_customer(client, store, sent, contact, customer):
    changed(client, store, OPEN, sent, {"contact_id": contact, "customer_id": customer}, [
        {"what": "requester changed", "contact_was": "CNT-2601", "contact_now": contact, "customer_was": "CUS-601",
         "customer_now": customer}])
    changed(client, store, OPEN, sent)
    seen_everywhere(client, store, OPEN)


def test_the_customer_stays_when_the_new_contact_belongs_to_it_too(client, store):
    entry = {"what": "requester changed", "contact_was": "CNT-2635", "contact_now": "CNT-2650", "customer_was": "CUS-644",
             "customer_now": "CUS-644"}
    store.data["su_tickets"][OPEN] |= {"contact_id": "CNT-2635", "customer_id": "CUS-644"}
    changed(client, store, OPEN, {"requester_id": 1002650}, {"contact_id": "CNT-2650"}, [entry])
    changed(client, store, OPEN, {"organization_id": 3000619}, {"customer_id": "CUS-619"}, [
        {**entry, "contact_was": "CNT-2650", "customer_now": "CUS-619"}])


def test_a_ticket_without_a_requester_gets_one(client, store):
    changed(client, store, "TKT-4105", {"organization_id": 3000604})
    says = "The ticket has no requester, so it stays with 3000604. Send requester_id too."
    refused(client, store, "TKT-4105", {"organization_id": 3000601}, details(organization_id=("invalid", says)))
    changed(client, store, "TKT-4105", {"requester_id": 1002607}, {"contact_id": "CNT-2607"}, [
        {"what": "requester changed", "contact_was": None, "contact_now": "CNT-2607", "customer_was": "CUS-604",
         "customer_now": "CUS-604"}])


def test_tags_are_replaced_as_a_whole(client, store):
    def entry(was, now):
        return [{"what": "tags changed", "was": was, "now": now}]

    changed(client, store, OPEN, {"tags": []})
    changed(client, store, OPEN, {"tags": None})
    assert "zendesk_tags" not in store.data["su_tickets"][OPEN]
    changed(client, store, OPEN, {"tags": [" vip ", "late", "vip"]}, {"zendesk_tags": ["vip", "late"]}, entry([], ["vip", "late"]))
    seen_everywhere(client, store, OPEN)
    changed(client, store, OPEN, {"tags": ["vip", "late"]})
    changed(client, store, OPEN, {"tags": None})
    changed(client, store, OPEN, {"tags": ["late", "VIP"]}, {"zendesk_tags": ["late", "VIP"]}, entry(["vip", "late"], ["late", "VIP"]))
    changed(client, store, OPEN, {"tags": []}, {"zendesk_tags": []}, entry(["late", "VIP"], []))
    seen_everywhere(client, store, OPEN)


# ------------------------------------------------------------------ all at once, and nothing at all
def test_every_field_in_one_update_in_the_order_of_the_design(client, store):
    was = store.data["su_tickets"][OPEN]
    sent = {
        "comment": {"body": "Done", "author_id": 2003385}, "status": "pending", "group_id": 4000003, "assignee_id": 2003386,
        "tags": ["a"], "priority": "high", "requester_id": 1002603, "subject": "New", "custom_fields": [
            {"id": 5000108, "value": "TP-1"}, {"id": 5000103, "value": None}, {"id": 5000102, "value": "a_question"},
            {"id": 5000101, "value": "installation"}]}
    fields = {"subject": "New", "contact_id": "CNT-2603", "customer_id": "CUS-602", "category": "installation",
              "impact": "a question", "order_id": None, "topic_id": "TP-1", "priority": "high", "zendesk_tags": ["a"],
              "owner_id": "EMP-3386", "team": "Installation and maintenance", "state": "pending customer"}
    entries = [
        {"what": "subject changed", "was": was["subject"], "now": "New"},
        {"what": "requester changed", "contact_was": "CNT-2601", "contact_now": "CNT-2603", "customer_was": "CUS-601",
         "customer_now": "CUS-602"},
        {"what": "field changed", "field": "category", "was": "delivery", "now": "installation"},
        {"what": "field changed", "field": "impact", "was": "one order", "now": "a question"},
        {"what": "field changed", "field": "order_id", "was": "ORD-4512", "now": None},
        {"what": "field changed", "field": "topic_id", "was": None, "now": "TP-1"},
        {"what": "priority changed", "from": "normal", "to": "high"}, {"what": "tags changed", "was": [], "now": ["a"]},
        *given_to("EMP-3386", "Installation and maintenance", (AGENT, ORDERS)), moved("open", "pending customer")]
    answer = changed(client, store, OPEN, sent, fields, entries, [{**out("Done", "EMP-3385"), "entered_by": ADMIN}])
    assert [event.get("field_name", event["type"]) for event in answer["audit"]["events"]] == [
        "subject", "requester_id", "organization_id", "5000101", "5000102", "5000103", "5000108", "priority", "tags",
        "assignee_id", "group_id", "status", "5000110", "Comment"]
    seen_everywhere(client, store, OPEN)


def test_an_update_of_nothing(client, store):
    for key in (NEW, OPEN, RESOLVED):
        answer = changed(client, store, key, {})
        assert answer["audit"] is None and answer["ticket"]["updated_at"] == ticket(store.data, key)["updated_at"]


def test_two_updates_have_two_audits_a_minute_apart(client, store):
    first, second = (changed(client, store, NEW, {"comment": {"body": text}}, more, [], [out(text)])["audit"]
                     for text, more in (("one", {"first_response_at": "AT"}), ("two", {})))
    assert (first["created_at"], second["created_at"]) == ("2026-11-30T08:31:00Z", "2026-11-30T08:32:00Z")
    assert (first["id"], second["id"]) == (4101400001, 4101400002)


# ------------------------------------------------------------------ the safe update
def test_the_safe_update_with_a_current_stamp(client, store):
    was = "normal"
    for flag, stamp, now in ((True, "2026-11-30T09:09:00Z", "high"), (False, "2026-11-30T09:10:00Z", "low"),
                             (True, "2026-11-30T13:11:00+02:00", "high"), (True, "2027-01-01T00:00:00.500Z", "low"),
                             (True, "2026-11-30T09:13", "high")):
        changed(client, store, OPEN, {"priority": now, "safe_update": flag, "updated_stamp": stamp}, {"priority": now},
                [{"what": "priority changed", "from": was, "to": now}])
        was = now


@pytest.mark.parametrize("flag", [True, False])
@pytest.mark.parametrize("stamp", ["2026-11-30T09:08:00Z", "2026-11-30T09:08:59.999Z", "2026-11-30T09:09:00+00:30",
                                   "0001-01-01T00:00:00+14:00"])
def test_the_safe_update_with_an_old_stamp(client, store, flag, stamp):
    says = (f"The ticket changed at 2026-11-30T09:09:00Z, after your stamp {stamp}. Read it again and send the change once "
            "more.")
    refused(client, store, OPEN, {"priority": "high", "safe_update": flag, "updated_stamp": stamp, "due_at": "x"},
            {"error": "UpdateConflict", "description": says}, status=409)
    assert last(store)["reason"] == says


@pytest.mark.parametrize("stamp", ["", "now", "2026-11-30", "2026-13-30T08:30:00Z", "2026-11-30T25:00:00Z", "20261130T083000Z",
                                   "2026-11-30T08:30:00Z ", "2026-11-30T08:30:00+99:00", "1796027460",
                                   "٢٠٢٦-11-30T08:30:00Z"])
def test_the_safe_update_with_a_stamp_that_is_no_time(client, store, stamp):
    refused(client, store, OPEN, {"priority": "high", "safe_update": True, "updated_stamp": stamp},
            details(updated_stamp=("invalid", "updated_stamp is a time such as 2026-11-30T08:30:00Z.")))


def test_the_safe_update_without_a_stamp_and_a_stamp_alone(client, store):
    for flag in (True, False):
        refused(client, store, OPEN, {"priority": "high", "safe_update": flag},
                details(updated_stamp=("blank", "safe_update needs updated_stamp: the updated_at you last read.")))
    for stamp in ("2001-01-01T00:00:00Z", "never"):  # it is looked at only beside safe_update
        changed(client, store, OPEN, {"updated_stamp": stamp})


def test_read_change_and_send_again(client, store):
    """What the sentence tells the caller to do works."""
    stamp = t(next_time(store.data, OPEN))
    changed(client, store, OPEN, {"comment": {"body": "x"}}, {}, [], [out("x")])
    body = {"priority": "high", "safe_update": True, "updated_stamp": "2026-11-30T09:09:00Z"}
    assert put(client, OPEN, body).status_code == 409
    held = picture(store)
    reply = put(client, OPEN, {**body, "updated_stamp": stamp})
    assert reply.status_code == 200 and picture(store) != held
    assert reply.json()["audit"] == audit_of(store.data, OPEN, "2026-11-30T09:11", ADMIN) and num(OPEN) == 4118
