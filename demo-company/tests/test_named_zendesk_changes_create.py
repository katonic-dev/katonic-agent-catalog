"""CreateTicket of the Zendesk door: every field it takes, who may be named in it, and what it needs.

Each new ticket is compared whole with a record written out by hand, and the rest of the store with what it was.
"""

import pytest
from fastapi.testclient import TestClient

from conftest import create_app, make_env
from named_zendesk_changes import FIRST, LEAST, MADE, NEEDS, made, picture, post, refused, details, seen_everywhere
from named_zendesk_second import ADMIN, AGENT, get, group, last, organization, staff, ticket, uid, user

OPENED = {"what": "opened"}
OPENS = {"what": "state changed", "from": "new", "to": "open"}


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


def given_to(owner, team):
    return {"what": "assigned", "owner_from": None, "owner_to": owner, "team_from": None, "team_to": team}


# ------------------------------------------------------------------ the whole of it
def test_the_least_that_a_ticket_needs(client, store):
    answer = made(client, store, LEAST)
    assert (answer["ticket"]["id"], answer["ticket"]["status"], answer["ticket"]["created_at"]) == (
        4170, "new", "2026-11-30T11:07:00Z")
    assert set(answer) == {"ticket", "audit"} and answer["audit"]["id"] == 4170300001
    assert [event["id"] for event in answer["audit"]["events"]] == [4170100000]
    assert list(store.data["su_tickets"]["TKT-4170"]) == list(MADE)  # the keys of every ticket, and no key of the door
    seen_everywhere(client, store, "TKT-4170")


def test_every_field_that_is_kept(client, store):
    sent = {
        "comment": {"html_body": "<p>One <b>box</b></p><p>lacks &amp; one is wet</p>", "public": True, "uploads": [],
                    "author_id": 2003385},
        "raw_subject": "  Two\n boxes ", "subject": "not this", "requester_id": 1002650, "requester": "not@read.example",
        "organization_id": 3000644, "priority": "urgent", "status": "pending", "assignee_id": 2003386, "group_id": 4000003,
        "tags": ["vip", "två_1", "vip"], "submitter_id": 2003385, "via_id": 34, "support_type": "agent",
        "assignee_email": None,
        "custom_fields": [
            {"id": 5000102, "value": "a_safety_risk"}, {"id": 5000101, "value": "damaged_or_faulty_goods"},
            {"id": 5000103, "value": "ORD-9"}, {"id": 5000104, "value": "INV 1"}, {"id": 5000105, "value": "1 High\nStreet"},
            {"id": 5000106, "value": "J-1"}, {"id": 5000107, "value": "A-1"}, {"id": 5000108, "value": "TP-3"},
            {"id": 5000110, "value": None}, {"id": 5000109, "value": ""}]}
    made(client, store, sent, {
        "customer_id": "CUS-644", "contact_id": "CNT-2650", "channel": "phone", "opened_by": "EMP-3385",
        "subject": "Two boxes", "description": "One box\n\nlacks & one is wet", "category": "damaged or faulty goods",
        "impact": "a safety risk", "priority": "urgent", "team": "Installation and maintenance", "owner_id": "EMP-3386",
        "state": "pending customer", "order_id": "ORD-9", "invoice_number": "INV 1", "site_address": "1 High Street",
        "job_number": "J-1", "asset_tag": "A-1", "topic_id": "TP-3", "zendesk_tags": ["vip", "två_1"]}, [
        {"what": "opened", "by": "EMP-3385", "entered_by": ADMIN}, given_to("EMP-3386", "Installation and maintenance"),
        {"what": "state changed", "from": "new", "to": "pending customer"}])
    seen_everywhere(client, store, "TKT-4170")


def test_two_tickets_have_two_numbers_and_two_minutes(client, store):
    made(client, store, LEAST)
    made(client, store, LEAST, number=4171, at="2026-11-30T11:08")


def test_the_number_is_that_of_the_company_s_own_counter(client, store):
    store.counters["ticket-opened"] = 4181
    made(client, store, LEAST, number=4181)


def test_the_time_goes_past_midnight_with_the_latest_ticket(client, store):
    store.data["su_tickets"]["TKT-4118"]["history"].append({"at": "2026-11-30T23:59", "by": ADMIN, "what": "acknowledged"})
    made(client, store, LEAST, at="2026-12-01T00:00")


# ------------------------------------------------------------------ the first comment and the subject
@pytest.mark.parametrize("sent, text", [
    ({"comment": {"body": "a  b\n\n\nc<br>d"}}, "a b\n\nc<br>d"),
    ({"comment": {"html_body": "<ul><li>a<li>b</ul>"}}, "a\n\nb"),
    ({"description": "Only this"}, "Only this"),
    ({"description": "Same", "comment": {"html_body": "<p>Same</p>"}}, "Same"),
    ({"comment": {"body": "x" * 65536}}, "x" * 65536), ({"comment": {"body": "less < 5 and more > 3"}}, "less < 5 and more > 3"),
    ({"comment": {"body": "x", "author_id": uid(ADMIN)}}, "x")])
def test_the_first_comment(client, store, sent, text):
    rest = {name: value for name, value in LEAST.items() if name != "comment"}
    made(client, store, {**rest, **sent}, {"description": text})


@pytest.mark.parametrize("sent, subject", [
    ({}, ""), ({"subject": ""}, ""), ({"subject": " a \t b\nc "}, "a b c"), ({"raw_subject": "raw", "subject": "plain"}, "raw"),
    ({"raw_subject": ""}, ""), ({"subject": "{{ticket.id}}"}, "{{ticket.id}}"),
    ({"subject": "<b>Late</b>"}, "<b>Late</b>")])
def test_the_subject(client, store, sent, subject):
    made(client, store, {**LEAST, **sent}, {"subject": subject})


# ------------------------------------------------------------------ who asks
@pytest.mark.parametrize("sent", [
    {"requester_id": 1002605}, {"requester": 1002605}, {"requester": "1002605"}, {"requester": " 1002605 "},
    {"requester": "MAUD.Seaton@dellow-construction.example"}, {"requester": {"email": "maud.seaton@dellow-construction.example"}},
    {"requester": {"email": " maud.seaton@dellow-construction.example", "name": "Another Name"}},
    {"requester_id": 1002605, "requester": {"colour": "red"}}, {"requester_id": 1002605, "organization_id": 3000603}])
def test_the_requester_in_every_form(client, store, sent):
    rest = {name: value for name, value in LEAST.items() if name != "requester_id"}
    made(client, store, {**rest, **sent}, {"contact_id": "CNT-2605", "customer_id": "CUS-603"})


@pytest.mark.parametrize("customer", [619, 644])
def test_a_contact_of_two_customers_names_one(client, store, customer):
    made(client, store, {**LEAST, "requester_id": 1002650, "organization_id": 3000000 + customer},
         {"contact_id": "CNT-2650", "customer_id": f"CUS-{customer}"})


def test_every_contact_can_ask(client, store):
    number, at, held = 4170, FIRST, set(store.data["su_tickets"])  # the numbers 4191 to 4196 are taken and are passed over
    for key, contact in list(store.data["su_contacts"].items()):
        for customer in contact["customer_ids"]:
            made(client, store, {**LEAST, "requester_id": uid(key), "organization_id": 3000000 + int(customer[4:])},
                 {"contact_id": key, "customer_id": customer}, number=number, at=at)
            at = f"2026-11-30T11:{int(at[-2:]) + 1:02d}"
            number = next(after for after in range(number + 1, 4300) if f"TKT-{after}" not in held)
    assert number == 4170 + 32 + 6 and "TKT-4200" in store.data["su_tickets"]


# ------------------------------------------------------------------ who writes it down, and how it came
def test_every_employee_opens_a_ticket(client, store):
    number, minute = 4170, 7
    for key in staff(store.data):
        made(client, store, LEAST, user=key, number=number, at=f"2026-11-30T11:{minute:02d}")
        number, minute = number + 1, minute + 1
    assert number == 4170 + 19


def test_every_employee_can_be_named_as_the_submitter(client, store):
    number, minute = 4170, 7
    for key in staff(store.data):
        entry = {"what": "opened", "by": key} | ({} if key == AGENT else {"entered_by": AGENT})
        made(client, store, {**LEAST, "submitter_id": uid(key), "comment": {"body": "x", "author_id": uid(key)}},
             {"opened_by": key, "description": "x"}, [entry], user=AGENT, number=number, at=f"2026-11-30T11:{minute:02d}")
        number, minute = number + 1, minute + 1


@pytest.mark.parametrize("more", [{}, {"via_id": 0}, {"comment": {"body": "Where is it?", "author_id": 1002603}}])
def test_the_requester_is_the_submitter_on_the_web_form(client, store, more):
    answer = made(client, store, {**LEAST, "submitter_id": 1002603, **more}, {"opened_by": "web form"},
                  [{"what": "opened", "by": "web form", "entered_by": ADMIN}])
    assert answer["ticket"]["submitter_id"] == 1002603 and answer["audit"]["author_id"] == uid(ADMIN)
    assert answer["audit"]["events"][0]["author_id"] == 1002603


@pytest.mark.parametrize("number, channel, word", [(0, "web form", "web"), (4, "email", "mail"), (29, "chat", "chat"),
                                                   (34, "phone", "phone_call_inbound")])
def test_how_a_ticket_came_in(client, store, number, channel, word):
    assert made(client, store, {**LEAST, "via_id": number}, {"channel": channel})["ticket"]["via"]["channel"] == word


# ------------------------------------------------------------------ the state, the person, the group
@pytest.mark.parametrize("status, state, fields, entry", [
    ("new", "new", {}, None), ("open", "open", {}, OPENS),
    ("pending", "pending customer", {}, {"what": "state changed", "from": "new", "to": "pending customer"}),
    ("solved", "resolved", {"resolved_at": FIRST}, {"what": "resolved", "from": "new", "to": "resolved"}),
    ("closed", "closed", {"resolved_at": FIRST, "closed_at": FIRST}, {"what": "state changed", "from": "new", "to": "closed"})])
@pytest.mark.parametrize("person", [False, True])
def test_every_status(client, store, status, state, fields, entry, person):
    sent, history = {**LEAST, "status": status}, [OPENED]
    if person:  # the status that is sent holds: an assignee opens nothing then
        sent, fields = {**sent, "assignee_id": 2003384}, {**fields, "owner_id": "EMP-3384"}
        history.append(given_to("EMP-3384", None))
    made(client, store, sent, {"state": state, **fields}, history + ([entry] if entry else []))
    seen_everywhere(client, store, "TKT-4170")


@pytest.mark.parametrize("sent, owner, team", [
    ({"assignee_id": 2003384}, "EMP-3384", None), ({"group_id": 4000001}, None, "Orders and deliveries"),
    ({"assignee_id": 2003384, "group_id": 4000001}, "EMP-3384", "Orders and deliveries"),
    ({"assignee_id": 2003384, "group_id": 4000002}, None, "Returns and refunds"),   # a seat, but not there: not kept
    ({"assignee_id": 2003382, "group_id": 4000005}, "EMP-3382", "Complaints"),      # a leader has a seat too
    ({"assignee_id": 2003384, "group_id": None}, AGENT, None), ({"assignee_id": None, "group_id": None}, None, None),
    ({"assignee_id": None}, None, None), ({"assignee_id": None, "group_id": 4000004}, None, "Accounts and invoices")])
def test_the_person_and_the_group(client, store, sent, owner, team):
    history = [OPENED, *([given_to(owner, team)] if owner or team else []), *([OPENS] if owner else [])]
    answer = made(client, store, {**LEAST, **sent}, {"owner_id": owner, "team": team, "state": "open" if owner else "new"},
                  history)
    assert answer["ticket"]["status"] == ("open" if owner else "new")


@pytest.mark.parametrize("tags, kept", [
    (None, None), ([], None), (["a"], ["a"]), ([" a ", "a", "A"], ["a", "A"]),
    (["x-1_y:z/w", "żółty", "緊急", "डिलीवरी", "١٢"], ["x-1_y:z/w", "żółty", "緊急", "डिलीवरी", "١٢"])])
def test_tags(client, store, tags, kept):
    answer = made(client, store, {**LEAST, "tags": tags}, {"zendesk_tags": kept} if kept else {})
    assert answer["ticket"]["tags"] == (kept or [])


# ------------------------------------------------------------------ side data, the same call twice
def test_side_data_beside_the_ticket_and_the_audit(client, store):
    reply = post(client, {**LEAST, "assignee_id": 2003384, "group_id": 4000001}, include="users,groups,organizations")
    d = store.data
    assert reply.json() == {
        "ticket": ticket(d, "TKT-4170"), "audit": get(client, "/tickets/4170/audits/4170300001").json()["audit"],
        "users": [user(d, "CNT-2603"), user(d, ADMIN), user(d, AGENT)], "groups": [group(d, "TEAM-1")],
        "organizations": [organization(d, "CUS-602")]}
    assert set(post(client, LEAST, include="groups").json()) == {"ticket", "audit", "groups"}


def test_the_same_key_writes_once(client, store):
    key = {"Idempotency-Key": "one"}
    first = post(client, LEAST, **key)
    held = picture(store)
    again = post(client, LEAST, **key)
    assert (first.status_code, first.headers["x-idempotency-lookup"]) == (201, "miss")
    assert (again.status_code, again.headers["x-idempotency-lookup"], again.json()) == (201, "hit", first.json())
    assert picture(store) == held and last(store)["outcome"] == "answered" and last(store)["repeated"] is True
    other = post(client, {**LEAST, "priority": "high"}, **key)
    assert (other.status_code, other.json()) == (400, {
        "error": "IdempotentRequestError", "description": "Request parameters don't match the given idempotency key"})
    assert picture(store) == held and last(store)["outcome"] == "refused"
    assert post(client, LEAST, **{"Idempotency-Key": "two"}).json()["ticket"]["id"] == 4171
    assert post(client, LEAST, user=AGENT, **key).json()["ticket"]["id"] == 4172  # the key belongs to who sends it


def test_a_refused_call_keeps_no_key_and_uses_no_number(client, store):
    held, bad = picture(store), {**LEAST, "status": "hold"}
    assert post(client, bad, **{"Idempotency-Key": "a refused call"}).status_code == 422
    assert picture(store) == held
    made(client, store, LEAST, **{"Idempotency-Key": "a refused call"})


# ------------------------------------------------------------------ whole or nothing
def test_a_body_that_is_good_but_for_its_last_field(client, store):
    good = {**LEAST, "subject": "Late", "status": "solved", "assignee_id": 2003384, "group_id": 4000001, "tags": ["a"]}
    refused(client, store, None, {**good, "due_at": "2026-12-01T00:00:00Z"},
            details(due_at=("invalid", "The company's records have no place for due_at.")))
    refused(client, store, None, {**good, "custom_fields": [*NEEDS["custom_fields"], {"id": 5000999, "value": "x"}]},
            details(custom_fields=("invalid", "There is no ticket field with the id 5000999.")))
    made(client, store, LEAST)  # the number a refused ticket would have had
