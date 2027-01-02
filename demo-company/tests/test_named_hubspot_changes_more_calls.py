"""The HubSpot door writes: the trace id, what a refusal leaves, the refusals not tried elsewhere, and the other doors.

The calls that are refused share one app that nothing else writes to.
"""

import json

import pytest
from fastapi.testclient import TestClient

from company_demo.named.salesforce.ids import to_sf as sf
from conftest import H, TODAY, create_app, make_env
from test_named_hubspot_changes import (CREATE, CREATING, DEAL, LINK, OTHER, Q, UPDATE, UPDATING, USER, app, ask,  # noqa: F401
                                        body_of, client, create, key_of, last_call, one_input, raw, rec, refused,
                                        show, store, update)
from test_named_hubspot_changes_doors import make_there
from test_named_hubspot_changes_links import LINKING, arguments, linked


@pytest.fixture(scope="module")
def still():
    """An app that nothing writes to: for the calls that are refused."""
    app = create_app(make_env())
    return TestClient(app), app.state.ctx.store


# ------------------------------------------------------------------ the trace id of the input at fault
A_DEAL = {**DEAL, "dealname": "a"}
TRACED = {  # what is wrong with the second input: the type, the input, the reason, the status, the category
    "values that are not valid": ("deals", one_input({**A_DEAL, "nope": "1"}), "api", "400 Bad Request", "VALIDATION_ERROR"),
    "a missing property": ("deals", one_input({"dealname": "a"}), "api", "400 Bad Request", "VALIDATION_ERROR"),
    "an association to no record": ("deals", one_input(A_DEAL, (5, "209999")), "api", "400 Bad Request", "VALIDATION_ERROR"),
    "an address that is taken": ("contacts", None, "api", "409 Conflict", "CONFLICT"),
    "a missing scope": ("deals", one_input(A_DEAL, (63, "281801")), "scope", "403 Forbidden", "MISSING_SCOPES"),
    "what the records cannot hold": ("deals", one_input({**A_DEAL, "description": "x"}), "held", "400 Bad Request",
                                     "VALIDATION_ERROR")}


@pytest.mark.parametrize("what", TRACED)
def test_the_trace_id_of_the_input_at_fault_is_in_the_body(still, what):
    client, store = still
    kind, bad, why, status, category = TRACED[what]
    bad = bad or one_input({"email": rec(store, "221401")["contact"]["email"]})
    good = one_input(A_DEAL if kind == "deals" else {"firstname": "Ana"}, objectWriteTraceId="first")
    text = refused(client, store, why, CREATE, objectType=kind, inputs=[good, {**bad, "objectWriteTraceId": "second"}])
    body = body_of(text, CREATING, status, category)
    assert body["context"]["objectWriteTraceId"] == ["second"]
    assert list(body).index("context") == 2  # behind the message
    more = {"a missing property": {"properties": ["dealstage"]},
            "an association to no record": {"INVALID_OBJECT_IDS": ["COMPANY=209999 is not valid"], "objectId": ["209999"],
                                            "objectType": ["COMPANY"]}}.get(what, {})
    assert body["context"] == {**more, "objectWriteTraceId": ["second"]}
    text = refused(client, store, why, CREATE, objectType=kind, inputs=[good, bad])  # no id given, none in the body
    assert body_of(text, CREATING, status, category).get("context", {}) == more


def test_the_trace_id_when_the_checks_could_not_read_the_record(still, monkeypatch):
    from company_demo.named.salesforce import rules

    client, store = still
    monkeypatch.setitem(rules.READS, "sl_accounts", (lambda data, one, today: 1 / (len(one["name"]) - 7),))
    message = "The company's own checks could not read the records after this change, so the company's records cannot take it."
    made = [one_input({"name": name}, objectWriteTraceId=mark) for name, mark in (("Four", "a"), ("Sevenxx", "b"))]
    text = refused(client, store, "read", CREATE, objectType="companies", inputs=made)
    assert body_of(text, CREATING) == {"status": "error", "message": f"Input 2 of 2: {message}",
                                       "context": {"objectWriteTraceId": ["b"]}, "category": "VALIDATION_ERROR"}
    text = refused(client, store, "read", CREATE, objectType="companies", inputs=made[1:])
    assert body_of(text, CREATING) == {"status": "error", "message": message, "context": {"objectWriteTraceId": ["b"]},
                                       "category": "VALIDATION_ERROR"}
    changed = [{"id": one, "properties": {"name": name}, "objectWriteTraceId": mark}
               for one, name, mark in (("201201", "Sevenxx", "c"), ("201202", "Four", "d"))]
    text = refused(client, store, "read", UPDATE, objectType="companies", inputs=changed)
    assert body_of(text, UPDATING)["context"] == {"objectWriteTraceId": ["c"]}
    assert "Input 1 of 2: The company's own checks" in last_call(client)["reason"]


def test_the_trace_id_of_a_change(still):
    client, store = still
    for props, why in (({"nope": "1"}, "api"), ({"dealname": ""}, "held")):
        text = refused(client, store, why, UPDATE, objectType="deals", inputs=[
            {"id": "231503", "properties": {}, "objectWriteTraceId": "a"},
            {"id": "231504", "properties": props, "objectWriteTraceId": "b"}])
        assert body_of(text, UPDATING)["context"] == {"objectWriteTraceId": ["b"]}


# ------------------------------------------------------------------ what a refusal leaves
def test_a_refused_call_shows_no_change(client, store):
    calls = [(CREATE, {"objectType": "companies", "inputs": [one_input({"name": "a"}), one_input({})]}),
             (UPDATE, {"objectType": "deals", "inputs": [{"id": "231503", "properties": {"dealname": "b"}},
                                                         {"id": "231504", "properties": {"closedate": ""}}]}),
             (LINK, arguments("deals", "companies", [5], ("231503", "201238"), ("231503", "201201"))),
             ("create-engagement", {"type": "NOTE", "ownerId": int(USER), "metadata": {"body": "x"},
                                    "associations": {"dealIds": [231503], "companyIds": [201201]}}),
             ("update-engagement", {"engagementId": 302801, "metadata": {"body": "x"}, "associations": {}, "ownerId": 5})]
    for change in (None, "Renamed"):  # on records as they were, and on records that changed before
        if change:
            update(client, "companies", "201201", name=change)
        before = [client.get(url, headers=H).json() for url in ("/admin/changes", "/admin/changes?values=true")]
        assert before[0]["changed"] is bool(change)
        for tool, args in calls:
            assert raw(client, tool, **args)["isError"] is True, tool
            after = [client.get(url, headers=H).json() for url in ("/admin/changes", "/admin/changes?values=true")]
            assert (after == before) is True, tool


# ------------------------------------------------------------------ refusals not tried elsewhere
def test_two_ends_that_are_no_records(still):
    """The association tool names the first: it stops there, as for every input."""
    client, store = still
    text = refused(client, store, "api", LINK, **arguments("deals", "companies", [5], ("239999", "209999")))
    assert body_of(text, LINKING)["context"] == {"INVALID_OBJECT_IDS": ["DEAL=239999 is not valid"], "objectId": ["239999"],
                                                 "objectType": ["DEAL"]}


def test_a_hundred_and_one_inputs(still):
    """The two tools for records take 100. The package sets no limit for associations, and neither does the door."""
    client, store = still
    many = [one_input({"name": "x"})] * 101
    given = {CREATE: {"objectType": "companies", "inputs": many},
             UPDATE: {"objectType": "companies", "inputs": [{"id": "201201", "properties": {}}] * 101}}
    before = json.dumps([store.data, store.counters], sort_keys=True, default=str)
    for tool, args in given.items():
        result = raw(client, tool, **args)
        assert result["isError"] is True and "100" in result["content"][0]["text"], result
    pairs = [("231503", "201238")] * 101  # a link that is there: it stays as it is
    assert len(ask(client, LINK, **arguments("deals", "companies", [5], *pairs))["results"]) == 101
    assert (json.dumps([store.data, store.counters], sort_keys=True, default=str) == before) is True


def test_two_contacts_do_not_swap_their_addresses_in_one_call(still):
    client, store = still
    one, two = (rec(store, record_id)["contact"]["email"] for record_id in ("221401", "221402"))
    text = refused(client, store, "api", UPDATE, objectType="contacts", inputs=[
        {"id": "221401", "properties": {"email": two}}, {"id": "221402", "properties": {"email": one}}])
    assert body_of(text, UPDATING, "409 Conflict", "CONFLICT")["message"] == "Contact already exists. Existing ID: 221402"


def test_a_line_is_linked_from_its_own_end(still):
    client, store = still
    text = refused(client, store, "api", CREATE, objectType="line_items", inputs=[
        one_input({"hs_product_id": "261703"}, (19, "231503"))])
    assert body_of(text, CREATING)["message"] == (
        "invalid from object type 0-3 for associations to be created. expected: 0-8")


@pytest.mark.parametrize("one, two, scope", [
    ("leads", "contacts", "crm.objects.leads.write"), ("contacts", "leads", "crm.objects.leads.write"),
    ("users", "deals", "crm.objects.users.write"), ("companies", "users", "crm.objects.users.write")])
def test_a_link_with_a_type_the_app_cannot_read(still, one, two, scope):
    client, store = still
    text = refused(client, store, "scope", LINK, **arguments(one, two, [1], ("1", "2")))
    assert body_of(text, LINKING, "403 Forbidden", "MISSING_SCOPES")["errors"][0]["context"] == {
        "requiredGranularScopes": [scope]}


def test_metadata_that_is_null(still):
    client, store = still
    for tool, name in (("create-engagement", "type"), ("update-engagement", "engagementId")):
        for metadata in ({"body": None}, None):
            args = {"type": "NOTE", "ownerId": int(USER)} if name == "type" else {"engagementId": 302801}
            result = raw(client, tool, **args, metadata=metadata, associations={})
            text = result["content"][0]["text"]
            assert result["isError"] is True and "metadata" in text and "None" not in text, text
    assert store.data["sl_meeting_notes"]["MTN-2801"]["text"]


def test_a_number_that_is_held_is_skipped_within_a_call(client, store):
    held = {**store.data["sl_accounts"]["ACC-1201"], "id": "ACC-9002"}
    store.data["sl_accounts"]["ACC-9002"] = held
    answer = ask(client, CREATE, objectType="companies", inputs=[one_input({"name": f"New {n}"}) for n in range(3)])
    assert [one["id"] for one in answer["results"]] == ["209001", "209003", "209004"]
    assert [store.data["sl_accounts"][f"ACC-{n}"]["name"] for n in (9001, 9003, 9004)] == ["New 0", "New 1", "New 2"]
    assert store.data["sl_accounts"]["ACC-9002"] is held
    assert create(client, "companies", {"name": "next"}) == "209005"


# ------------------------------------------------------------------ the other doors of sales
def plain(client, tool, **args):
    """A tool of the company's own sales door, at its MCP address."""
    reply = client.post("/sales/mcp", headers=H, json={"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                                                      "params": {"name": tool, "arguments": args}})
    result = reply.json()["result"]
    assert not result.get("isError"), result
    return json.loads(result["content"][0]["text"])


def test_what_is_made_here_is_read_through_the_plain_door(client, store):
    company = create(client, "companies", {"name": "Vane Works", "domain": "vane.example"})
    enquiry = create(client, "contacts", {"firstname": "Orla", "email": "orla@vane.example", "company": "Vane Works"})
    person = create(client, "contacts", {"firstname": "Ana", "lastname": "Vey", "jobtitle": "buyer"}, (1, company))
    deal = create(client, "deals", {**DEAL, "dealname": "Pumps and valves"}, (5, company), (3, person))
    line = create(client, "line_items", {"hs_product_id": "261703", "quantity": "2", "price": "20"}, (20, deal))
    ticket = create(client, "tickets", {"subject": "a late pump", "hs_pipeline_stage": "900201"}, (26, company))
    note = create(client, "notes", {"hs_timestamp": TODAY, "hs_note_body": "They want forty."}, (214, deal))
    call = create(client, "calls", {"hs_timestamp": TODAY}, (206, deal))
    keys = {name: key_of(one) for name, one in (("company", company), ("person", person), ("deal", deal), ("ticket", ticket),
                                                ("note", note), ("call", call), ("enquiry", enquiry))}

    (row,) = [one for one in plain(client, "list_sales_accounts")["items"] if one["id"] == keys["company"]]
    assert (row["name"], row["web_domain"]) == ("Vane Works", "vane.example")
    (row,) = [one for one in plain(client, "list_leads")["items"] if one["id"] == keys["enquiry"]]
    assert (row["company"], row["state"]) == ("Vane Works", "new")
    (row,) = [one for one in plain(client, "list_opportunities")["items"] if one["id"] == keys["deal"]]
    assert (row["account_id"], row["stage"], row["amount"]) == (keys["company"], "qualify", 40)
    said = json.dumps(plain(client, "read_proposal_deal", opportunity_id=keys["deal"]))
    assert keys["person"] in said and "Ana Vey" in said and keys["note"] in said and keys["ticket"] in said
    said = json.dumps(plain(client, "read_account_history", account_id=keys["company"]))
    assert "They want forty." in said and "a late pump" in said
    assert rec(store, line)["quantity"] == 2 and keys["call"] in store.data["sl_activities"]


def test_what_is_made_at_the_other_door_is_read_here(client, store):
    """Every type of record the Salesforce door makes and this door shows."""
    at = sf("Account", "ACC-1251")
    there = {}

    def made(name, letters, **body):
        key = make_there(client, name, **body)
        there[name if name != "Task" else body["TaskSubtype"]] = key
        return letters + key.partition("-")[2].replace("-", "").zfill(4)

    company = made("Account", "20", Name="Made there", Website="there.example", BillingCity="Vessa")
    person = made("Contact", "21", FirstName="Ana", LastName="de la Vey", AccountId=at, Title="buyer")
    enquiry = made("Lead", "22", LastName="Orrin", Company="Vane Works", LeadSource="call", Source_Reference__c="a call")
    deal = made("Opportunity", "23", Name="Valves", AccountId=at, StageName="qualify", CloseDate="2027-01-15",
                ContactId=sf("Contact", "CON-1351"), LeadSource="call")
    ticket = made("Case", "25", AccountId=at, Subject="a late delivery")
    note = made("Note", "30", ParentId=at, Body="A first call.")
    call = made("Task", "31", TaskSubtype="Call", WhatId=at)
    email = made("Task", "31", TaskSubtype="Email", WhatId=at)
    meeting = made("Event", "31", WhatId=sf("Opportunity", "OPP-1503"))
    order = made("Order", "33", AccountId=at, Description="valves")
    line = make_there(client, "OpportunityLineItem", OpportunityId=sf("Opportunity", there["Opportunity"]),
                      Product2Id=sf("Product2", "PRD-1703"), Quantity=3, UnitPrice=20.5)
    quote = make_there(client, "Quote", OpportunityId=sf("Opportunity", there["Opportunity"]), ExpirationDate="2026-12-20")
    quote_line = make_there(client, "QuoteLineItem", QuoteId=sf("Quote", quote), Product2Id=sf("Product2", "PRD-1703"),
                            Quantity=2, UnitPrice=21)

    def of(letters, key):  # a line's id carries the number of its parent and three digits of its own
        _, number, place = key.split("-")
        return f"{letters}{number}{int(place):03}"

    for kind, record_id, wanted in (
            ("companies", company, {"name": "Made there", "domain": "there.example", "city": "Vessa"}),
            ("contacts", person, {"firstname": "Ana", "lastname": "de la Vey", "jobtitle": "buyer",
                                  "contact_kind": "account contact"}),
            ("contacts", enquiry, {"firstname": "Orrin", "lastname": None, "company": "Vane Works", "contact_kind": "enquiry"}),
            ("deals", deal, {"dealname": "Valves", "dealstage": Q, "closedate": "2027-01-15T00:00:00.000Z", "amount": "61.5"}),
            ("tickets", ticket, {"subject": "a late delivery", "hs_pipeline_stage": "900201"}),
            ("notes", note, {"hs_note_body": "A first call.", "hubspot_owner_id": USER}),
            ("calls", call, {"activity_kind": "call"}), ("emails", email, {"activity_kind": "email"}),
            ("meetings", meeting, {"hs_activity_type": "meeting"}),
            ("orders", order, {"order_description": "valves"}),
            ("line_items", of("24", line), {"quantity": "3", "price": "20.5", "amount": "61.5", "hs_product_id": "261703"}),
            ("quotes", "28" + quote[4:], {"hs_title": quote, "hs_quote_amount": "103.5"}),
            ("line_items", of("29", quote_line), {"quantity": "2", "price": "21"})):
        found = show(client, kind, record_id, *wanted)
        assert found is not None and {name: found[name] for name in wanted} == wanted, (kind, record_id)
    for kind, record_id in (("contacts", person), ("deals", deal), ("tickets", ticket), ("notes", note), ("calls", call),
                            ("emails", email)):
        assert linked(client, kind, record_id, "companies") == [201251], kind
    assert linked(client, "meetings", meeting, "deals") == [231503]
    update(client, "deals", deal, hubspot_owner_id=OTHER)  # and changed here
    assert store.data["sl_opportunities"][there["Opportunity"]]["owner_id"] == "EMP-3353"
