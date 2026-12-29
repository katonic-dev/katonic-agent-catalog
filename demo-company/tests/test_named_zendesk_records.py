"""Every record of the Zendesk door, whole, against a second mapping of the company's records (named_zendesk_second.py).

This part holds tickets, comments, users, organizations, groups and ticket fields. The starting data is compared record
by record, then the records that only another door, an arrival or a test makes.
"""

import json
import re

import pytest
from fastapi.testclient import TestClient

import named_zendesk_second as second
from company_demo.named import support_records
from company_demo.named.zendesk import fields, shared, tickets
from conftest import H, create_app, make_env
from named_zendesk_second import ADMIN, AGENT, ask, get, num, oid, people, staff, uid

INTERCOM = "/support/intercom/mcp"
CARD = "4111 1111 1111 1111"
MASKED = "[card number ending 1111]"
DECEMBER = second.secs("2026-12-04T09:30")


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
    return reply.json()


def intercom(client, name, **args):
    assert second.tool(client, name, args, INTERCOM)[0] is False


def same_ticket(client, store, key):
    """The ticket and its comments as the second mapping has them, by the show route and by the list."""
    expected = second.ticket(store.data, key)
    assert body(get(client, f"/tickets/{num(key)}")) == {"ticket": expected}
    assert body(get(client, "/tickets", external_id=key))["tickets"] == [expected]
    said = second.comments(store.data, key)
    assert body(get(client, f"/tickets/{num(key)}/comments"))["comments"] == said
    return expected, said


# ------------------------------------------------------------------ the starting data
def test_the_44_tickets(client, store):
    expected = [second.ticket(store.data, key) for key in sorted(store.data["su_tickets"], key=num)]
    held = body(get(client, "/tickets"))
    assert held["tickets"] == expected and len(expected) == held["count"] == 44
    assert all(set(ticket) == second.TICKET_KEYS for ticket in held["tickets"])
    for ticket in expected:
        assert body(get(client, f"/tickets/{ticket['id']}")) == {"ticket": ticket}


def test_what_the_44_tickets_add_up_to(client):
    held = body(get(client, "/tickets"))["tickets"]

    def count(name):
        values = [ticket[name] if name != "via" else ticket[name]["channel"] for ticket in held]
        return {value: values.count(value) for value in values}

    assert count("status") == {"new": 6, "open": 32, "pending": 1, "solved": 4, "closed": 1}
    assert count("priority") == {"urgent": 2, "high": 3, "normal": 30, "low": 9}
    assert count("via") == {"phone_call_inbound": 19, "mail": 13, "web": 8, "chat": 4}
    assert [ticket["external_id"] for ticket in held if ticket["requester_id"] is None] == ["TKT-4105"]
    assert sum(1 for ticket in held if ticket["assignee_id"] is None and ticket["group_id"] is None) == 6
    filled = {row["id"]: sum(1 for ticket in held for value in ticket["custom_fields"]
                             if value["id"] == row["id"] and value["value"] is not None) for row in held[0]["custom_fields"]}
    assert list(filled.values()) == [44, 44, 25, 1, 5, 1, 4, 11, 1, 44, 37, 5, 1, 6, 3]


def test_one_ticket_written_out(client):
    ticket = body(get(client, "/tickets/4105"))["ticket"]
    assert ticket["url"] == "http://testserver/support/zendesk/rest/api/v2/tickets/4105.json"
    assert ticket["via"] == {"channel": "phone_call_inbound", "source": {"from": {}, "to": {}, "rel": "inbound"}}
    assert (ticket["requester_id"], ticket["submitter_id"], ticket["organization_id"]) == (None, 2003386, 3000604)
    assert ticket["created_at"] == ticket["updated_at"] == "2026-11-30T08:50:00Z" and ticket["generated_timestamp"] == 1796028600
    held = {value["id"]: value["value"] for value in ticket["custom_fields"]}
    assert held[5000101] == "damaged_or_faulty_goods" and held[5000102] == "a_safety_risk" and held[5000110] == "new"
    assert held[5000103] is None and held[5000109].startswith("a tenant of a flat")


def test_the_promises_and_the_files_in_words(client):
    def value(ticket, field):
        held = body(get(client, f"/tickets/{ticket}"))["ticket"]["custom_fields"]
        return next(one["value"] for one in held if one["id"] == field)

    assert value(4118, 5000114) == "Due 2026-12-02T12:00:00Z: send the two missing boxes and update the ticket"
    assert value(4191, 5000114) == "Due 2026-11-25T12:00:00Z: email the delivery slot (given 2026-11-25T09:00:00Z)"
    assert value(4104, 5000115) == "valve-joint.jpg" and value(4101, 5000115) is None


def test_the_75_comments(client, store):
    total = 0
    for key in store.data["su_tickets"]:
        held = body(get(client, f"/tickets/{num(key)}/comments"))
        assert held["comments"] == second.comments(store.data, key), key
        assert all(set(comment) == second.COMMENT_KEYS for comment in held["comments"])
        ticket = body(get(client, f"/tickets/{num(key)}"))["ticket"]
        assert held["comments"][0]["author_id"] == ticket["submitter_id"]
        assert held["comments"][0]["id"] == num(key) * 10 ** 6 + 100000
        assert held["comments"][0]["body"] == ticket["description"]
        total += held["count"]
    assert total == 75


def test_the_81_audits_a_comment_can_name(store):
    made = {key: tickets.audits(ticket) for key, ticket in store.data["su_tickets"].items()}
    assert sum(len(audits) for audits in made.values()) == 81
    for key, audits in made.items():
        expected = second.audit_ids(store.data["su_tickets"][key])
        assert {(where, place): audit.id for audit in audits for where in ("history", "messages")
                for place, _ in getattr(audit, where)} == expected


def test_the_50_users(client, store):
    expected = [second.user(store.data, key) for key in people(store.data)]
    held = body(get(client, "/users"))
    assert held["users"] == expected and held["count"] == 50
    assert all(set(user) == second.USER_KEYS for user in held["users"])
    roles = [user["role"] for user in expected]
    assert [roles.count(role) for role in ("end-user", "agent", "admin")] == [31, 18, 1]
    for user in expected:
        assert body(get(client, f"/users/{user['id']}")) == {"user": user}


def test_a_contact_of_two_customers_and_the_administrator(client):
    both = body(get(client, "/users/1002650"))["user"]
    assert both["organization_id"] == 3000619 and both["user_fields"]["organization_ids"] == "3000619,3000644"
    admin = body(get(client, "/users/2003043"))["user"]
    assert (admin["role"], admin["role_type"], admin["default_group_id"], admin["email"]) == ("admin", 4, 4000004, None)
    assert admin["details"] == "customer service lead" and admin["user_fields"] == {"team_leader": True}


@pytest.mark.parametrize("key", [ADMIN, AGENT, "EMP-3105"])
def test_the_current_user_is_who_acts(client, store, key):
    held = body(get(client, "/users/me", headers={**H, "X-Demo-User": key}))
    assert held == {"user": {**second.user(store.data, key), "authenticity_token": None}}


def test_the_25_organizations(client, store):
    expected = [second.organization(store.data, key) for key in sorted(store.data["rg_customers"], key=num)]
    held = body(get(client, "/organizations"))
    assert held["organizations"] == expected and held["count"] == 25
    assert all(set(one) == second.ORGANIZATION_KEYS for one in held["organizations"])
    for one in expected:
        assert body(get(client, f"/organizations/{one['id']}")) == {"organization": one}


def test_the_5_groups(client, store):
    expected = [second.group(store.data, key) for key in sorted(store.data["su_teams"], key=num)]
    held = body(get(client, "/groups"))
    assert held["groups"] == expected and held["count"] == 5
    assert all(set(one) == second.GROUP_KEYS for one in held["groups"])
    assert expected[0]["description"] == "TEAM-1. Led by EMP-3380. Mailbox: orders."
    assert expected[1]["description"] == "TEAM-2. Led by EMP-3383."
    for one in expected:
        assert body(get(client, f"/groups/{one['id']}")) == {"group": one}


def test_the_18_ticket_fields(client):
    expected = [second.ticket_field(row[0]) for row in second.FIELD_ROWS]
    held = body(get(client, "/ticket_fields"))
    assert held == {"ticket_fields": expected, "count": 18, "next_page": None, "previous_page": None}
    more = {"tagger": {"custom_field_options"}, "priority": {"sub_type_id", "system_field_options"},
            "status": {"sub_type_id", "system_field_options"}}
    assert len(second.FIELD_KEYS) == 22
    for field in held["ticket_fields"]:
        assert set(field) == second.FIELD_KEYS | more.get(field["type"], set()), field["key"]
        assert body(get(client, f"/ticket_fields/{field['id']}")) == {"ticket_field": field}


def test_the_options_are_the_words_the_company_uses(client, store):
    held = {field["id"]: [option["value"] for option in field.get("custom_field_options", [])]
            for field in body(get(client, "/ticket_fields"))["ticket_fields"]}
    assert [one["category"] for one in store.data["su_categories"].values()] == second.OPTION_WORDS[5000101]
    for ticket in store.data["su_tickets"].values():
        for ident, name in ((5000101, "category"), (5000102, "impact"), (5000110, "state")):
            assert ticket[name].replace(" ", "_") in held[ident], ticket["id"]


# ------------------------------------------------------------------ what must not travel
def everything(client):
    """The text of every list and every ticket's comments, with all side data."""
    out = [ask(client, "/tickets", {"include": "users,groups,organizations"}).text,
           ask(client, "/users", {"include": "organizations,groups"}).text, get(client, "/organizations").text,
           ask(client, "/groups", {"include": "users"}).text, get(client, "/ticket_fields").text]
    idents = [ticket["id"] for ticket in json.loads(out[0])["tickets"]]
    return "\n".join(out + [ask(client, f"/tickets/{ident}/comments", {"include": "users"}).text for ident in idents])


def test_nothing_of_a_vulnerable_customer_a_card_or_a_price_travels(client, store):
    text = everything(client)
    flag = next(iter(store.data["su_vulnerability_flags"].values()))
    for word in (flag["id"], flag["note"], *flag["indicators"], "vulnerab", "discount", "net_days", "demo_data", "_meta"):
        assert word not in text, word
    assert support_records.card_endings(text) == []
    rest = re.sub(r'https?://[^"]+|\d{4}-\d\d-\d\d(T[\d:]+Z)?|"([a-z_]*id|generated_timestamp)": \d+', "", text)
    assert not re.search(r"\+?\d[\d ()-]{8,}\d", rest)


def test_a_card_number_is_cut_in_every_text_of_a_ticket(client, store):
    ticket = store.data["su_tickets"]["TKT-4157"]
    for name in ("subject", "description", "reporter", "site_address"):
        ticket[name] = f"{name} {CARD}"
    ticket["promised_updates"] = [{"due_at": "2026-12-02T12:00", "recorded_at": "2026-11-30T09:00", "given_at": None,
                                   "what": f"charge {CARD}"}]
    ticket["messages"].append({"at": "2026-11-29T10:00", "from": ticket["contact_id"], "direction": "in",
                               "text": f"My card is {CARD}.\n\nThanks & bye"})
    ticket["history"].append({"at": "2026-11-29T11:00", "by": "EMP-3387", "what": "note", "text": f"Card {CARD}"})
    shown, said = get(client, "/tickets/4157"), get(client, "/tickets/4157/comments")
    assert CARD not in shown.text + said.text
    held = shown.json()["ticket"]
    assert (held["subject"], held["raw_subject"], held["description"]) == (
        f"subject {MASKED}", f"subject {MASKED}", f"description {MASKED}")
    values = {one["id"]: one["value"] for one in held["custom_fields"]}
    assert values[5000109] == f"reporter {MASKED}" and values[5000105] == f"site_address {MASKED}"
    assert values[5000114] == f"Due 2026-12-02T12:00:00Z: charge {MASKED}"
    first, message, note = said.json()["comments"][0], *said.json()["comments"][-2:]
    assert first["body"] == first["plain_body"] == f"description {MASKED}"
    assert message["html_body"] == f"<p>My card is {MASKED}.</p><p>Thanks &amp; bye</p>"
    assert note["body"] == f"Card {MASKED}" and note["public"] is False


# ------------------------------------------------------------------ every id leads somewhere
def test_every_id_in_an_answer_is_found_on_its_show_route(client):
    seen = {"tickets": set(), "users": set(), "organizations": set(), "groups": set(), "ticket_fields": set()}
    of = {"requester_id": "users", "submitter_id": "users", "assignee_id": "users", "author_id": "users",
          "organization_id": "organizations", "group_id": "groups", "default_group_id": "groups"}

    def walk(value):
        if isinstance(value, list):
            for item in value:
                walk(item)
        elif isinstance(value, dict):
            for name, item in value.items():
                if name in of and item is not None:
                    seen[of[name]].add(item)
                walk(item)

    held = body(ask(client, "/tickets", {"include": "users,groups,organizations"}))
    walk(held)
    for ticket in held["tickets"]:
        seen["ticket_fields"] |= {one["id"] for one in ticket["custom_fields"]}
        seen["tickets"].add(ticket["id"])
        walk(body(get(client, f"/tickets/{ticket['id']}/comments")))
    walk(body(get(client, "/users")))
    for organization in body(get(client, "/organizations"))["organizations"]:
        named = organization["organization_fields"]
        contacts = [named["preferred_contact"], *(named["authorised_contacts"] or "").split(",")]
        seen["users"] |= {int(one) for one in contacts if one}
    assert all(seen.values())
    for kind, idents in seen.items():
        for ident in idents:
            reply = get(client, f"/{kind}/{ident}")
            assert reply.status_code == 200 and reply.json()[kind[:-1]]["id"] == ident, (kind, ident)


# ------------------------------------------------------------------ records that another door, an arrival or a change makes
@pytest.mark.parametrize("key", ["TKT-4101", "TKT-4153", "TKT-4157"])
def test_a_ticket_after_the_changes_of_the_intercom_door(client, store, key):
    ident = f"1{num(key):06d}"
    before = {comment["id"] for comment in second.comments(store.data, key)}
    intercom(client, "add_internal_note", conversation_id=ident, body="Rang the site; nobody there.")
    _, said = same_ticket(client, store, key)
    note = next(one for one in said if one["id"] not in before)
    assert note["public"] is False and note["via"]["channel"] == "web" and note["author_id"] == uid(AGENT)
    intercom(client, "update_conversation", conversation_id=ident, action="assign", assignee_id=3384)
    ticket, _ = same_ticket(client, store, key)
    assert ticket["assignee_id"] == uid(AGENT)
    intercom(client, "update_conversation", conversation_id=ident, action="snooze", snoozed_until=DECEMBER)
    ticket, _ = same_ticket(client, store, key)
    assert not ticket["updated_at"].startswith("2026-12")  # a time still to come is not when it was changed
    intercom(client, "update_conversation", conversation_id=ident, action="open")
    same_ticket(client, store, key)


def test_a_solved_ticket_that_the_intercom_door_closes(client, store):
    key = next(key for key, ticket in store.data["su_tickets"].items() if ticket["state"] == "resolved")
    intercom(client, "update_conversation", conversation_id=f"1{num(key):06d}", action="close")
    ticket, _ = same_ticket(client, store, key)
    assert ticket["status"] == ticket["custom_fields"][9]["value"] == "closed"


@pytest.mark.parametrize("times", [1, 2])
def test_a_ticket_that_arrives_shows_up(client, store, times):
    for _ in range(times):
        key = client.post("/admin/simulate/ticket-opened", headers=H).json()["item_id"]
    assert body(get(client, "/tickets"))["count"] == 44 + times and num(key) == 4169 + times
    ticket, said = same_ticket(client, store, key)
    assert ticket["status"] == "new" and ticket["submitter_id"] == ticket["requester_id"] and len(said) == 1


def test_a_comment_names_the_one_audit_of_one_person_at_one_minute(client, store):
    """Entries of one minute and one person are one audit, whoever entered them, and a word without an event is no part."""
    ticket, at = store.data["su_tickets"]["TKT-4153"], "2026-11-30T12:00"
    first = len(ticket["history"]) + 1
    ticket["history"] += [
        {"at": at, "by": "EMP-3386", "what": "unsnoozed"},
        {"at": at, "by": "EMP-3386", "what": "field changed", "field": "impact", "was": "a", "now": "b"},
        {"at": at, "by": "EMP-3386", "what": "note", "text": "One."},
        {"at": at, "by": "EMP-3387", "what": "note", "text": "Two.", "entered_by": "EMP-3386"},
        {"at": at, "by": "EMP-3387", "what": "note", "text": "Three."}]
    ticket["messages"].append({"at": at, "from": ticket["contact_id"], "direction": "in", "text": "Four.",
                               "entered_by": "EMP-3386"})
    _, said = same_ticket(client, store, "TKT-4153")
    within = {comment["body"]: comment["audit_id"] for comment in said}
    assert within["One."] == within["Two."] == within["Four."] == 4153300000 + first + 1
    assert within["Three."] == 4153300000 + first + 4


def test_tags_are_read_from_the_key_the_door_keeps(client, store):
    assert body(get(client, "/tickets/4101"))["ticket"]["tags"] == []
    store.data["su_tickets"]["TKT-4101"]["zendesk_tags"] = ["vip", "Late"]
    assert same_ticket(client, store, "TKT-4101")[0]["tags"] == ["vip", "Late"]


def test_a_state_or_a_channel_the_door_does_not_know_is_a_fault_and_no_missing_ticket(client, store):
    store.data["su_tickets"]["TKT-4101"]["state"] = "parked"
    reply = get(client, "/tickets")
    assert reply.status_code == 500 and reply.headers["x-demo-data"] == "simulated"
    assert reply.json() == {"error": {"title": "Internal error", "message": "The door failed on this call."}}
    assert store.calls[-1]["reason"] == "The door failed on this call: ValueError."
    store.data["su_tickets"]["TKT-4101"] |= {"state": "new", "channel": "fax"}
    assert get(client, "/tickets/4101").status_code == 500


# ------------------------------------------------------------------ what the routes that change and the trail call
def test_the_minute_after_the_latest_moment_is_now(app, store):
    class Call:
        ctx, store, today = app.state.ctx, app.state.ctx.store, app.state.ctx.settings.company_today

    assert shared.now(Call) == "2026-11-30T11:07"
    for ticket in list(store.data["su_tickets"]):
        if ticket != "TKT-4157":
            del store.data["su_tickets"][ticket]
    assert shared.now(Call) == "2026-11-30T00:00"  # its latest moment is two days before the company's date


def test_the_fields_an_agent_may_edit_and_the_words_behind_an_option(store):
    may = {field.source for field in fields.OF_THE_COMPANY if field.editable}
    assert may == set(support_records.FIELDS)
    category = fields.field_of(5000101)
    assert fields.word_of(store, category, "damaged_or_faulty_goods") == "damaged or faulty goods"
    assert fields.word_of(store, category, "damaged or faulty goods") is None and fields.word_of(store, category, "late") is None
    assert fields.word_of_option(store, 14001002) == (category, "damaged or faulty goods")
    assert fields.word_of_option(store, 14001007) is None and fields.word_of_option(store, 14003001) is None
    assert fields.field_of(5000099) is None and fields.words(store, fields.field_of(5000103)) == []


def test_the_vulnerable_customer_is_an_organization_like_any_other(client, store):
    key = next(iter(store.data["su_vulnerability_flags"].values()))["customer_id"]
    assert body(get(client, f"/organizations/{oid(key)}")) == {"organization": second.organization(store.data, key)}
    assert staff(store.data)[0] == ADMIN
