"""The HubSpot door writes: the two tools that make and change records, tried through the door's MCP address.

Every change is made on the real seed. What came of it is read from the company's own records, straight from the store,
beside the answer of the door. A refusal must leave everything as it was: refused() compares the whole of the records and
the counters before and after, each time, and reads every text for words that have no place in it. The texts of the API
are written out here, character for character: none is built with a helper of the door.

test_named_hubspot_changes_links.py holds the associations, the two-step way and the engagements;
test_named_hubspot_changes_doors.py what the doors of sales have in common, the rules, the keys and the sweeps.
"""

import copy
import json
import re

import pytest
from fastapi.testclient import TestClient

from company_demo.named.hubspot.portal import _SCHEMA
from conftest import H, TODAY, create_app, make_env

BASE = "/sales/hubspot"
MCP = f"{BASE}/mcp"
CREATE, UPDATE, LINK = "batch-create-objects", "batch-update-objects", "batch-create-associations"
CREATING = "Error batch creating HubSpot objects. : HubSpot API Error: "
UPDATING = "Error batch updating HubSpot objects: HubSpot API Error: "
NOW, WEEK_ON = f"{TODAY}T00:00:00.000Z", "2026-12-07"
USER, OTHER = "113351", "113353"  # the owner ids of EMP-3351, who the door acts as, and of EMP-3353
Q, STAGE = "900101", {"qualify": "900101", "propose": "900102", "negotiate": "900103", "on hold": "900104",
                      "closed won": "900105", "closed lost": "900106"}
SETS = {"companies": "sl_accounts", "deals": "sl_opportunities", "tickets": "sl_support_cases", "notes": "sl_meeting_notes",
        "calls": "sl_activities", "emails": "sl_activities", "meetings": "sl_activities"}
LETTERS = {"20": "ACC", "21": "CON", "22": "LD", "23": "OPP", "25": "CASE", "30": "MTN", "31": "ACT", "32": "CAL"}
REASONS = {"api": "Nothing was written: the API would not take the call. ", "scope": "Nothing was written. ",
           "held": "Nothing was written: the company's records cannot hold it. ",
           "read": "Nothing was written: the company's own checks could not read the record afterwards. "}
# Names of the Salesforce door that are no plain word: a field with a capital inside, and every field with __c.
FIELDS = {name for obj in _SCHEMA.names() for name in _SCHEMA.sobject(obj).fields if re.search("[a-z_][A-Z]|__c", name)}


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


# ------------------------------------------------------------------ calling the door
def raw(client, tool, url=MCP, **args):
    reply = client.post(url, headers=H, json={"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                                              "params": {"name": f"hubspot-{tool}", "arguments": args}})
    assert reply.status_code == 200, reply.text
    assert "result" in reply.json(), reply.text
    return reply.json()["result"]


def last_call(client):
    return client.get("/admin/calls?system=sales", headers=H).json()["items"][-1]


def ask(client, tool, url=MCP, **args):
    """The answer of a tool that did what was asked."""
    result = raw(client, tool, url, **args)
    text = result["content"][0]["text"]
    assert not result.get("isError"), text
    noted = last_call(client)
    assert (noted["door"], noted["operation"]) == ("hubspot", f"hubspot-{tool}") and "reason" not in noted
    assert noted["outcome"] == ("applied" if re.search("create|update", tool) else "answered")
    return json.loads(text)


def whole(store):
    """Everything the company holds, with the counters, as one text."""
    return json.dumps([store.data, store.counters], sort_keys=True, default=str)


def clean(text):
    """No word of another door, no record set and no rule id in a text a caller reads."""
    assert not re.search(r"__c\b|\bsl_|\bmk_|\b[A-Z]{2,3}-\d+|_check\b|Traceback", text), text
    words = set(re.findall(r"\w+", text))
    assert not words & FIELDS, words & FIELDS


def refused(client, store, why, tool, url=MCP, **args):
    """The text of a refusal, after checking that nothing at all changed and that the call is noted with its reason."""
    before = whole(store)
    result = raw(client, tool, url, **args)
    (block,) = result["content"]
    assert result.get("isError") is True, block["text"]
    assert (whole(store) == before) is True  # a bare comparison would have pytest write out the difference of it all
    noted = last_call(client)
    assert (noted["door"], noted["operation"], noted["outcome"]) == ("hubspot", f"hubspot-{tool}", "refused")
    assert noted["reason"].startswith(REASONS[why]), noted["reason"]
    clean(block["text"])
    clean(noted["reason"])
    return block["text"]


def body_of(text, start, status="400 Bad Request", category="VALIDATION_ERROR"):
    """The error body behind a tool's prefix and the status, without its correlation id."""
    assert text.startswith(f"{start}{status} - "), text
    body = json.loads(text[len(f"{start}{status} - "):])
    assert list(body)[:3] == ["status", "message", "correlationId"] and list(body)[-1] == "category"
    assert re.fullmatch(r"[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}", body.pop("correlationId"))
    assert (body["status"], body["category"]) == ("error", category)
    return body


def links(*pairs):
    return [{"types": [{"associationCategory": "HUBSPOT_DEFINED", "associationTypeId": number}], "to": {"id": to}}
            for number, to in pairs]


def one_input(props, *pairs, **more):
    return {"properties": props, **({"associations": links(*pairs)} if pairs else {}), **more}


def create(client, kind, props, *pairs, url=MCP):
    """The id of a new record. The answer has the layout and shows every value the record has."""
    answer = ask(client, CREATE, url, objectType=kind, inputs=[one_input(props, *pairs)])
    assert list(answer) == ["status", "results", "startedAt", "completedAt"]
    assert (answer["status"], answer["startedAt"], answer["completedAt"]) == ("COMPLETE", NOW, NOW)
    (made,) = answer["results"]
    assert list(made) == ["id", "properties", "createdAt", "updatedAt"]
    assert made["properties"] == {k: v for k, v in show(client, kind, made["id"]).items() if v is not None}
    return made["id"]


def update(client, kind, record_id, url=MCP, **props):
    """The properties a change answers with: the three system ones and those written."""
    answer = ask(client, UPDATE, url, objectType=kind, inputs=[{"id": record_id, "properties": props}])
    assert list(answer) == ["status", "results", "startedAt", "completedAt"]
    (made,) = answer["results"]
    assert list(made) == ["id", "properties", "createdAt", "updatedAt", "archived"] and made["archived"] is False
    system = {"hs_object_id", "createdate" if "createdate" in made["properties"] else "hs_createdate",
              "lastmodifieddate" if kind == "contacts" else "hs_lastmodifieddate"}
    assert set(made["properties"]) == system | set(props) and made["id"] == record_id
    held = show(client, kind, record_id)
    assert made["properties"] == {name: held[name] for name in made["properties"]}
    return made["properties"]


def show(client, kind, record_id, *names):
    """Every property of a record, or those named, as the reading tools give them."""
    names = list(names) or [p["name"] for p in ask(client, "list-properties", objectType=kind)["results"]]
    found = ask(client, "batch-read-objects", objectType=kind, properties=names, inputs=[{"id": record_id}])["results"]
    return found[0]["properties"] if found else None


def key_of(record_id):
    letters, number = LETTERS.get(record_id[:2]), record_id[2:]
    return f"{letters}-{number}" if letters else f"OPP-{number[:-3]}-{int(number[-3:])}"


def rec(store, record_id):
    """The company's own record behind an id."""
    key = key_of(record_id)
    if record_id[:2] == "24":
        deal, _, number = key.rpartition("-")
        parent = store.data["sl_opportunities"][deal]
        return parent["lines"][(parent.get("line_numbers") or list(range(1, len(parent["lines"]) + 1))).index(int(number))]
    record_set = {"21": "sl_contacts", "22": "sl_leads", "32": "sl_calendar_meetings", "20": "sl_accounts",
                  "23": "sl_opportunities", "25": "sl_support_cases", "30": "sl_meeting_notes",
                  "31": "sl_activities"}[record_id[:2]]
    return store.data[record_set][key]


def not_made(client, store, why, kind, props, *pairs, status="400 Bad Request", category="VALIDATION_ERROR"):
    text = refused(client, store, why, CREATE, objectType=kind, inputs=[one_input(props, *pairs)])
    return body_of(text, CREATING, status, category)


def not_changed(client, store, why, kind, record_id, status="400 Bad Request", category="VALIDATION_ERROR", **props):
    text = refused(client, store, why, UPDATE, objectType=kind, inputs=[{"id": record_id, "properties": props}])
    return body_of(text, UPDATING, status, category)


def says(body):
    """The message of a refusal in words of this door."""
    assert set(body) <= {"status", "message", "category", "context"}, body
    return body["message"]


def inner(body):
    """The inner errors of a "Property values were not valid" body, checked against the list beside them."""
    start = "Property values were not valid: "
    assert list(body) == ["status", "message", "errors", "category"] and body["message"].startswith(start)
    listed = json.loads(body["message"][len(start):])
    assert json.dumps(listed, ensure_ascii=False, separators=(",", ":")) == body["message"][len(start):]
    assert body["errors"] == [{"message": one["message"], "code": one["error"], "context": {"propertyName": [one["name"]]}}
                              for one in listed]
    for one in listed:
        assert (one["isValid"], one["portalId"], one["localizedErrorMessage"]) == (False, 990300417, one["message"])
    return [(one["name"], one["error"], one["message"]) for one in listed]


DEAL = {"dealname": "Pumps", "dealstage": Q, "closedate": "2027-02-15"}


# ------------------------------------------------------------------ the texts of the API, character for character
def test_the_whole_text_of_values_that_are_not_valid(client, store):
    text = refused(client, store, "api", CREATE, objectType="deals",
                   inputs=[one_input({**DEAL, "nope": "1", "hs_object_id": "5", "dealstage": "Engagement"})])
    said = re.search('"correlationId":"([^"]+)"', text).group(1)
    assert text == (
        'Error batch creating HubSpot objects. : HubSpot API Error: 400 Bad Request - {"status":"error","message":'
        '"Property values were not valid: ['
        '{\\"isValid\\":false,\\"message\\":\\"Engagement is not a valid pipeline stage ID. Valid options are: '
        'pipelineId=900100 : [900101, 900102, 900103, 900104, 900105, 900106]\\",\\"error\\":\\"INVALID_OPTION\\",'
        '\\"name\\":\\"dealstage\\",\\"localizedErrorMessage\\":\\"Engagement is not a valid pipeline stage ID. Valid '
        'options are: pipelineId=900100 : [900101, 900102, 900103, 900104, 900105, 900106]\\",\\"portalId\\":990300417},'
        '{\\"isValid\\":false,\\"message\\":\\"Property \\\\\\"nope\\\\\\" does not exist\\",\\"error\\":'
        '\\"PROPERTY_DOESNT_EXIST\\",\\"name\\":\\"nope\\",\\"localizedErrorMessage\\":\\"Property \\\\\\"nope\\\\\\" does '
        'not exist\\",\\"portalId\\":990300417},'
        '{\\"isValid\\":false,\\"message\\":\\"\\\\\\"hs_object_id\\\\\\" is a read only property; its value cannot be '
        'set.\\",\\"error\\":\\"READ_ONLY_VALUE\\",\\"name\\":\\"hs_object_id\\",\\"localizedErrorMessage\\":\\"\\\\\\"'
        'hs_object_id\\\\\\" is a read only property; its value cannot be set.\\",\\"propertyValue\\":\\"5\\",'
        '\\"portalId\\":990300417}]",'
        f'"correlationId":"{said}",'
        '"errors":[{"message":"Engagement is not a valid pipeline stage ID. Valid options are: pipelineId=900100 : '
        '[900101, 900102, 900103, 900104, 900105, 900106]","code":"INVALID_OPTION","context":{"propertyName":'
        '["dealstage"]}},{"message":"Property \\"nope\\" does not exist","code":"PROPERTY_DOESNT_EXIST","context":'
        '{"propertyName":["nope"]}},{"message":"\\"hs_object_id\\" is a read only property; its value cannot be set.",'
        '"code":"READ_ONLY_VALUE","context":{"propertyName":["hs_object_id"]}}],"category":"VALIDATION_ERROR"}')


@pytest.mark.parametrize("kind, record_id, name, value, code, message", [
    ("deals", "231503", "lead_source", "radio", "INVALID_OPTION",
     'radio was not one of the allowed options: [label: "web form"\nvalue: "web form"\ndisplay_order: 0\nhidden: false\n'
     'read_only: false\n, label: "call"\nvalue: "call"\ndisplay_order: 1\nhidden: false\nread_only: false\n, '
     'label: "trade show"\nvalue: "trade show"\ndisplay_order: 2\nhidden: false\nread_only: false\n, label: "referral"\n'
     'value: "referral"\ndisplay_order: 3\nhidden: false\nread_only: false\n]'),
    ("deals", "231503", "pipeline", "default", "INVALID_OPTION",
     'default was not one of the allowed options: [label: "Tarnwell sales pipeline"\nvalue: "900100"\ndisplay_order: 0\n'
     'hidden: false\nread_only: false\n]'),
    ("tickets", "254510", "hs_pipeline_stage", "open", "INVALID_OPTION",
     "open is not a valid pipeline stage ID. Valid options are: pipelineId=900200 : [900201, 900202]"),
    ("deals", "231503", "amount", "1,500", "INVALID_INTEGER", "amount was not a valid number"),
    ("deals", "231503", "amount", "1e3", "INVALID_INTEGER", "amount was not a valid number"),
    ("deals", "231503", "term_years", "two", "INVALID_INTEGER", "term_years was not a valid number"),
    ("deals", "231503", "next_step_date", "1635535865000", "INVALID_DATE",
     "1635535865000 is at 19:31:05.000 UTC, not midnight!"),
    ("contacts", "221401", "timing_date", "2027-01-01T00:00:00.001+00:00", "INVALID_DATE",
     "2027-01-01T00:00:00.001+00:00 is at 00:00:00.001 UTC, not midnight!"),
    ("contacts", "221401", "consent_date", "2027-01-01T00:00:00+02:00", "INVALID_DATE",
     "2027-01-01T00:00:00+02:00 is at 22:00:00.000 UTC, not midnight!"),
    ("deals", "231503", "closedate", "next week", "INVALID_DATE",
     "next week is not a date this property takes: write YYYY-MM-DD, an ISO 8601 time such as 2027-02-15T00:00:00Z, or "
     "milliseconds since 1970 in digits."),
    ("companies", "201201", "lifecyclestage", "customer", "READ_ONLY_VALUE",
     '"lifecyclestage" is a read only property; its value cannot be set.'),
    ("contacts", "211301", "lifecyclestage", "customer", "READ_ONLY_VALUE",
     '"lifecyclestage" is a read only property; its value cannot be set.'),
    ("deals", "231503", "deal_state", "open", "READ_ONLY_VALUE",
     '"deal_state" is a read only property; its value cannot be set.'),
    ("calls", "313001", "activity_kind", "call", "READ_ONLY_VALUE",
     '"activity_kind" is a read only property; its value cannot be set.'),
    ("meetings", "313002", "hs_meeting_title", "x", "READ_ONLY_VALUE",
     '"hs_meeting_title" is a read only property; its value cannot be set.'),
    ("line_items", "241503001", "amount", "4", "READ_ONLY_VALUE",
     '"amount" is a read only property; its value cannot be set.'),
    ("companies", "201201", "Name", "x", "PROPERTY_DOESNT_EXIST", 'Property "Name" does not exist')])
def test_a_value_the_api_would_not_take(client, store, kind, record_id, name, value, code, message):
    body = not_changed(client, store, "api", kind, record_id, **{name: value})
    assert inner(body) == [(name, code, message)]
    sent = json.loads(body["message"].partition(": ")[2])[0]
    assert list(sent) == ["isValid", "message", "error", "name", "localizedErrorMessage",
                          *(["propertyValue"] if code == "READ_ONLY_VALUE" else []), "portalId"]
    assert sent.get("propertyValue", value) == value


def test_a_long_name_and_a_long_value_are_cut(client, store):
    cut = "z" * 80 + "... (300 characters in all)"
    body = not_changed(client, store, "api", "deals", "231503", **{"z" * 300: "1", "dealstage": "z" * 300})
    assert inner(body) == [(cut, "PROPERTY_DOESNT_EXIST", f'Property "{cut}" does not exist'),
                           ("dealstage", "INVALID_OPTION", f"{cut} is not a valid pipeline stage ID. Valid options are: "
                            "pipelineId=900100 : [900101, 900102, 900103, 900104, 900105, 900106]")]


@pytest.mark.parametrize("kind, singular, needed", [
    ("deals", "DEAL", ["dealname", "dealstage"]), ("tickets", "TICKET", ["subject", "hs_pipeline_stage"]),
    ("notes", "NOTE", ["hs_timestamp"]), ("calls", "CALL", ["hs_timestamp"]), ("emails", "EMAIL", ["hs_timestamp"]),
    ("meetings", "MEETING", ["hs_timestamp"])])
def test_a_needed_property_left_out(client, store, kind, singular, needed):
    good = {"dealname": "a", "dealstage": Q, "closedate": TODAY, "subject": "a", "hs_pipeline_stage": "900201",
            "hs_timestamp": TODAY}
    mine = {name: good[name] for name in needed}
    for left_out in ([], *([name] for name in needed), needed):
        for blank in (None, " \n"):  # an empty text is the same as leaving it out
            props = {k: v for k, v in mine.items() if k not in left_out}
            if not left_out or blank:
                props |= dict.fromkeys(left_out, blank)
            if left_out:
                assert not_made(client, store, "api", kind, props) == {
                    "status": "error", "message": f"Error creating {singular}. Some required properties were not set.",
                    "context": {"properties": left_out}, "category": "VALIDATION_ERROR"}


def test_an_address_another_contact_has(client, store):
    held = rec(store, "221401")["contact"]["email"]
    wanted = {"status": "error", "message": "Contact already exists. Existing ID: 221401", "category": "CONFLICT"}
    for address in (held, held.upper(), f" {held.title()} "):
        assert not_made(client, store, "api", "contacts", {"email": address}, status="409 Conflict",
                        category="CONFLICT") == wanted
        assert not_changed(client, store, "api", "contacts", "221402", "409 Conflict", "CONFLICT", email=address) == wanted
    update(client, "contacts", "221401", email=held.upper())  # its own address in other letters
    assert rec(store, "221401")["contact"]["email"] == held.upper().partition("@")[0] + "@" + held.partition("@")[2]


def test_two_new_enquiries_with_one_address_in_one_call(client, store):
    text = refused(client, store, "api", CREATE, objectType="contacts",
                   inputs=[one_input({"email": "ana@new.example"}), one_input({"email": "ANA@new.example"},
                                                                             objectWriteTraceId="second")])
    assert body_of(text, CREATING, "409 Conflict", "CONFLICT") == {
        "status": "error", "message": "Contact already exists. Existing ID: 229001",
        "context": {"objectWriteTraceId": ["second"]}, "category": "CONFLICT"}
    ask(client, CREATE, objectType="contacts",
        inputs=[one_input({"email": f"{name}@new.example"}) for name in ("ana", "bea")])


def test_an_id_of_an_update_that_is_no_record(client, store):
    inputs = [{"id": one, "properties": {"name": "x"}} for one in ("209999", "201201", "x", "211301", "")]
    text = refused(client, store, "api", UPDATE, objectType="companies", inputs=inputs)
    assert body_of(text, UPDATING, "404 Not Found", "OBJECT_NOT_FOUND") == {
        "status": "error", "message": "Could not get some COMPANY objects, they may be deleted or not exist. Check that "
        "ids are valid.", "context": {"ids": ["209999", "x", "211301", ""]}, "category": "OBJECT_NOT_FOUND"}
    inputs[0]["objectWriteTraceId"] = "mark"
    text = refused(client, store, "api", UPDATE, objectType="companies", inputs=[inputs[0], inputs[1], inputs[3]])
    assert body_of(text, UPDATING, "404 Not Found", "OBJECT_NOT_FOUND") == {
        "status": "error", "message": "Could not get some COMPANY objects, they may be deleted or not exist. Check that "
        "ids are valid.", "context": {"ids": ["209999", "211301"], "objectWriteTraceId": ["mark"]},
        "category": "OBJECT_NOT_FOUND"}


@pytest.mark.parametrize("kind, spelled", [("contacts", "CONTACT"), ("deals", "DEAL"), ("tickets", "TICKET"),
                                           ("line_items", "LINE_ITEM"), ("notes", "NOTE"), ("tasks", "TASK"),
                                           ("postal_mail", "POSTAL_MAIL"), ("communications", "COMMUNICATION")])
def test_no_record_of_any_type(client, store, kind, spelled):
    for wrong in ("999", "201201", "231503999"):
        assert not_changed(client, store, "api", kind, wrong, "404 Not Found", "OBJECT_NOT_FOUND", x="1") == {
            "status": "error", "message": f"Could not get some {spelled} objects, they may be deleted or not exist. Check "
            "that ids are valid.", "context": {"ids": [wrong]}, "category": "OBJECT_NOT_FOUND"}


def test_an_association_of_a_new_record_to_no_record_and_of_another_kind(client, store):
    assert not_made(client, store, "api", "deals", DEAL, (5, "209999")) == {
        "status": "error", "message": "One or more associations are invalid",
        "context": {"INVALID_OBJECT_IDS": ["COMPANY=209999 is not valid"], "objectId": ["209999"],
                    "objectType": ["COMPANY"]}, "category": "VALIDATION_ERROR"}
    for kind, props, number, message in (
            ("deals", DEAL, 1, "invalid from object type 0-1 for associations to be created. expected: 0-3"),
            ("notes", {"hs_timestamp": TODAY}, 5, "invalid from object type 0-3 for associations to be created. expected: "
                                                  "0-46"),
            ("companies", {"name": "x"}, 20, "invalid from object type 0-8 for associations to be created. expected: 0-2")):
        assert not_made(client, store, "api", kind, props, (number, "201201")) == {
            "status": "error", "message": message, "category": "VALIDATION_ERROR"}


def test_a_type_without_a_scope_is_not_written(client, store):
    for kind, scopes in (("products", ["crm.objects.products.write", "e-commerce"]), ("quotes", ["crm.objects.quotes.write"]),
                         ("orders", ["crm.objects.orders.write"]), ("partner", ["crm.objects.custom.write"]),
                         ("leads", ["crm.objects.leads.write"])):
        for tool, start, given in ((CREATE, CREATING, [one_input({"x": "1"})]),
                                   (UPDATE, UPDATING, [{"id": "1", "properties": {"x": "1"}}])):
            body = body_of(refused(client, store, "scope", tool, objectType=kind, inputs=given), start, "403 Forbidden",
                           "MISSING_SCOPES")
            assert body["errors"] == [{"message": "One or more of the following scopes are required.",
                                       "context": {"requiredGranularScopes": scopes}}]


def test_a_line_of_a_quote_needs_the_scope_of_quotes(client, store):
    lacks = [{"message": "One or more of the following scopes are required.",
              "context": {"requiredGranularScopes": ["crm.objects.quotes.write"]}}]
    assert not_changed(client, store, "scope", "line_items", "291801001", "403 Forbidden", "MISSING_SCOPES",
                       quantity="2")["errors"] == lacks
    assert not_made(client, store, "scope", "line_items", {"hs_product_id": "261703"}, (68, "281801"),
                    status="403 Forbidden", category="MISSING_SCOPES")["errors"] == lacks
    assert not_made(client, store, "scope", "deals", DEAL, (63, "281801"), status="403 Forbidden",
                    category="MISSING_SCOPES")["errors"] == lacks


# ------------------------------------------------------------------ a call is applied whole or not at all
def test_a_batch_whose_last_input_is_bad(client, store):
    good = [one_input({"name": f"New {n}"}) for n in range(3)]
    text = refused(client, store, "api", CREATE, objectType="companies",
                   inputs=[*good, one_input({"city": "Vessa"}, objectWriteTraceId="d")])
    assert body_of(text, CREATING) == {"status": "error", "message": "Input 4 of 4: A new company needs a name or a domain.",
                                       "context": {"objectWriteTraceId": ["d"]}, "category": "VALIDATION_ERROR"}
    text = refused(client, store, "api", CREATE, objectType="companies", inputs=[*good, one_input({"nope": "1"})])
    assert inner(body_of(text, CREATING)) == [("nope", "PROPERTY_DOESNT_EXIST", 'Property "nope" does not exist')]
    assert "Input 4 of 4: nope" in last_call(client)["reason"]
    text = refused(client, store, "held", UPDATE, objectType="deals", inputs=[
        {"id": "231503", "properties": {"dealname": "x"}}, {"id": "231504", "properties": {"closedate": ""}}])
    assert says(body_of(text, UPDATING)) == ("Input 2 of 2: The company's records cannot hold a deal without closedate, so "
                                             "it cannot be cleared.")
    answer = ask(client, CREATE, objectType="companies", inputs=good)
    assert [one["id"] for one in answer["results"]] == ["209001", "209002", "209003"]
    assert [one["properties"]["name"] for one in answer["results"]] == ["New 0", "New 1", "New 2"]


def test_one_record_twice_in_a_call(client, store):
    text = refused(client, store, "api", UPDATE, objectType="deals", inputs=[
        {"id": "231503", "properties": {"dealname": "a"}}, {"id": "231504", "properties": {}},
        {"id": "231503", "properties": {"amount": "1"}, "objectWriteTraceId": "again"}])
    assert body_of(text, UPDATING) == {
        "status": "error", "message": "Input 3 of 3: The deal 231503 stands twice in this call, first as input 1. Give its "
        "properties in one input.", "context": {"objectWriteTraceId": ["again"]}, "category": "VALIDATION_ERROR"}


def test_a_change_of_nothing(client, store):
    before = whole(store)
    assert set(update(client, "deals", "231503")) == {"createdate", "hs_lastmodifieddate", "hs_object_id"}
    assert (whole(store) == before) is True
    assert client.get("/admin/changes", headers=H).json()["changed"] is False


def test_records_are_found_by_an_address(client, store):
    held = rec(store, "221401")["contact"]["email"]
    answer = ask(client, UPDATE, objectType="contacts", inputs=[
        {"id": held.upper(), "idProperty": "email", "properties": {"jobtitle": "buyer"}},
        {"id": "221402", "idProperty": "hs_object_id", "properties": {"jobtitle": "owner"}}])
    assert [one["id"] for one in answer["results"]] == ["221401", "221402"]
    assert rec(store, "221401")["contact"]["role"] == "buyer"
    text = refused(client, store, "api", UPDATE, objectType="contacts",
                   inputs=[{"id": "no@one.example", "idProperty": "email", "properties": {}}])
    assert body_of(text, UPDATING, "404 Not Found", "OBJECT_NOT_FOUND")["context"] == {"ids": ["no@one.example"]}
    text = refused(client, store, "api", UPDATE, objectType="contacts", inputs=[
        {"id": held, "idProperty": "email", "properties": {}}, {"id": "221401", "properties": {}}])
    assert "The enquiry 221401 stands twice" in says(body_of(text, UPDATING))
    for kind, name in (("companies", "registration_number"), ("companies", "email"), ("contacts", "firstname")):
        text = refused(client, store, "api", UPDATE, objectType=kind,
                       inputs=[{"id": "x", "idProperty": name, "properties": {}}])
        both = " or email" if kind == "contacts" else ""
        assert says(body_of(text, UPDATING)) == (
            f"idProperty takes hs_object_id{both} here, not {name}: no property of this account has unique values. The "
            "record is found by its id, and hubspot-search-objects finds the id.")


# ------------------------------------------------------------------ the kinds of value
@pytest.mark.parametrize("sent, day", [
    ("2027-02-15", "2027-02-15"), ("2027-02-15T23:59:59.999Z", "2027-02-15"), ("2027-02-15T23:30:00", "2027-02-15"),
    ("2027-02-15T01:00:00+02:00", "2027-02-14"), ("2027-02-15T23:00:00-0200", "2027-02-16"), ("2027-02-15 08:15", "2027-02-15"),
    ("1802649600000", "2027-02-15"), ("1802735999999", "2027-02-15"), ("0", "1970-01-01"), ("-1", "1969-12-31")])
def test_every_form_of_a_time_is_kept_as_its_day_in_utc(client, store, sent, day):
    assert update(client, "deals", "231503", closedate=sent)["closedate"] == f"{day}T00:00:00.000Z"
    assert rec(store, "231503")["close_date"] == day
    note = create(client, "notes", {"hs_timestamp": sent})
    assert rec(store, note)["written_on"] == day and show(client, "notes", note)["hs_timestamp"] == f"{day}T00:00:00.000Z"
    call = create(client, "calls", {"hs_timestamp": sent})
    assert rec(store, call)["dated"] == day
    update(client, "notes", note, hs_timestamp="2026-11-01")
    update(client, "calls", call, hs_timestamp="2026-11-01")
    assert (rec(store, note)["written_on"], rec(store, call)["dated"]) == ("2026-11-01", "2026-11-01")


@pytest.mark.parametrize("sent", ["2027-02-15", "2027-02-15T00:00:00Z", "2027-02-15T00:00:00.000Z", "2027-02-15T02:00+02:00",
                                  "1802649600000"])
def test_every_form_of_a_day(client, store, sent):
    assert update(client, "deals", "231503", next_step="call", next_step_date=sent)["next_step_date"] == "2027-02-15"
    assert update(client, "contacts", "221401", timing_date=sent, consent_date=sent)["timing_date"] == "2027-02-15"
    assert rec(store, "231503")["next_step"] == {"text": "call", "on": "2027-02-15"}
    assert (rec(store, "221401")["timing_date"], rec(store, "221401")["consent"]["on"]) == ("2027-02-15", "2027-02-15")


@pytest.mark.parametrize("sent", ["2027-02-30", "15/02/2027", "2027-2-5", "2027-02-15T25:00:00Z", "2027-02-15T10:99Z",
                                  "2027-02-15T10:00Q", "9" * 18, "9" * 400, "12.5", "today", "0000-01-01",
                                  "0001-01-01T00:00:00+02:00", "\u0662\u0660\u0662\u0667-01-01"])
def test_what_is_no_date(client, store, sent):
    for kind, record_id, name in (("deals", "231503", "closedate"), ("deals", "231503", "next_step_date"),
                                  ("meetings", "313002", "hs_timestamp")):
        ((_, code, message),) = inner(not_changed(client, store, "api", kind, record_id, **{name: sent}))
        shown = sent if len(sent) <= 80 else sent[:80] + "... (400 characters in all)"
        assert code == "INVALID_DATE" and message.startswith(f"{shown} is not a date this property takes")


def test_numbers(client, store):
    for sent, held, answer in (("1500", 1500.0, "1500"), ("1500.50", 1500.5, "1500.5"), ("0.01", 0.01, "0.01"),
                               ("1000000000", 1e9, "1000000000"), ("007", 7.0, "7"), ("12.3400", 12.34, "12.34")):
        assert update(client, "deals", "231502", amount=sent)["amount"] == answer
        assert rec(store, "231502")["amount"] == held and isinstance(rec(store, "231502")["amount"], float)
    assert says(not_changed(client, store, "held", "deals", "231502", amount="0")) == (  # 0 stands for not known there
        "The company's records read 0 as not known, so amount cannot be 0. An empty amount says the same.")
    assert update(client, "deals", "231503", amount="-0")["amount"] == "0"
    update(client, "deals", "231503", term_years="3.0", delivery_days="14")
    assert (rec(store, "231503")["term_years"], rec(store, "231503")["delivery_days"]) == (3, 14)
    update(client, "line_items", "241503001", quantity="2.375")
    assert rec(store, "241503001")["quantity"] == 2.375
    held = "The company's records hold"
    for kind, record_id, name, sent, message in (
            ("deals", "231502", "amount", "1.005", f"{held} money in whole cents: amount 1.005 is not."),
            ("deals", "231502", "amount", "1." + "0" * 40 + "1", f"{held} money in whole cents: amount 1.{'0' * 40}1 is not."),
            ("deals", "231502", "amount", "-1", f"{held} amount from 0 to 1,000,000,000; -1 is not."),
            ("line_items", "241503001", "price", "0.001", f"{held} money in whole cents: price 0.001 is not."),
            ("line_items", "241503001", "quantity", "1000000001",
             f"{held} quantity from 0 to 1,000,000,000; 1000000001 is not."),
            ("line_items", "241503001", "quantity", "0.12345678901234567890",
             "The company's records cannot hold quantity with so many digits exactly: 0.12345678901234567890."),
            ("deals", "231502", "term_years", "2.5", f"{held} a whole number for term_years; 2.5 is not."),
            ("contacts", "221401", "enquiry_employees", "9" * 5000, None)):
        body = not_changed(client, store, "held", kind, record_id, **{name: sent})
        assert message in (None, says(body)), says(body)


def test_yes_and_no(client, store):
    for sent, held in (("true", True), ("FALSE", False), ("True", True)):
        assert update(client, "contacts", "211301", signatory=sent)["signatory"] == str(held).lower()
        assert rec(store, "211301")["signatory"] is held
    for sent in ("yes", "1", " true"):
        assert says(not_changed(client, store, "api", "contacts", "211301", signatory=sent)) == (
            f"signatory takes true or false, not {sent}.")


def test_an_owner_is_one_of_the_account(client, store):
    for kind, record_id, name in (("deals", "231503", "hubspot_owner_id"), ("contacts", "221401", "qualified_by"),
                                  ("notes", "302801", "hubspot_owner_id")):
        assert update(client, kind, record_id, **{name: OTHER})[name] == OTHER
        for wrong in ("123353", "119999", "EMP3353", "0"):
            assert says(not_changed(client, store, "api", kind, record_id, **{name: wrong})) == (
                f"{name} takes the id of an owner of this account, not {wrong}: the user id of an employee is no owner id.")


def test_a_reference_names_a_record_of_its_type(client, store):
    territory, partner = next(iter(store.data["sl_territories"])), next(iter(store.data["sl_partners"]))
    ids = {"territory_id": "40" + territory[4:], "partner_id": "41" + partner[4:]}
    assert {k: v for k, v in update(client, "companies", "201201", **ids).items() if k in ids} == ids
    assert (rec(store, "201201")["territory_id"], rec(store, "201201")["partner_id"]) == (territory, partner)
    assert says(not_changed(client, store, "api", "companies", "201201", territory_id=ids["partner_id"])) == (
        f"territory_id takes the id of a territory of this account; {ids['partner_id']} is none.")
    assert says(not_made(client, store, "api", "line_items", {"hs_product_id": "261"}, (20, "231503"))) == (
        "hs_product_id takes the id of a product of this account; 261 is none.")
    update(client, "companies", "201201", territory_id="", partner_id="  ")
    assert (rec(store, "201201")["territory_id"], rec(store, "201201")["partner_id"]) == (None, None)


def test_a_text_has_a_length(client, store):
    for kind, record_id, name in (("notes", "302801", "hs_note_body"), ("deals", "231503", "dealname")):
        assert update(client, kind, record_id, **{name: "a" * 65_536})[name] == "a" * 65_536
        assert says(not_changed(client, store, "api", kind, record_id, **{name: "a" * 65_537})) == (
            f"{name} takes at most 65,536 characters; 65,537 are given.")


# ------------------------------------------------------------------ companies
def test_a_new_company(client, store):
    made = create(client, "companies", {
        "name": " Vane Works ", "domain": "https://WWW.Vane.example/about?x", "city": "Vessa", "country": "Meridia",
        "hubspot_owner_id": OTHER, "registration_number": "MR-900001"})
    assert made == "209001" and rec(store, made) == {
        "id": "ACC-9001", "name": "Vane Works", "web_domain": "vane.example", "registration_number": "MR-900001",
        "town": "Vessa", "country": "Meridia", "owner_id": "EMP-3353", "created_on": TODAY, "customer_id": None,
        "parent_id": None, "state": "active", "territory_id": None, "partner_id": None, "owner_history": []}
    assert show(client, "companies", made, "domain", "name") == {
        "createdate": NOW, "domain": "vane.example", "hs_lastmodifieddate": NOW, "hs_object_id": "209001", "name": "Vane Works"}
    alone = create(client, "companies", {"domain": "alone.example", "name": ""})
    assert (rec(store, alone)["name"], rec(store, alone)["owner_id"]) == ("", None)  # no one owns it unless named


def test_what_a_company_needs(client, store):
    assert says(not_made(client, store, "api", "companies", {"city": "Vessa"})) == "A new company needs a name or a domain."
    both = "The company's records tell a company by its name or its domain: they cannot all be empty."
    assert says(not_changed(client, store, "held", "companies", "201201", name="", domain="")) == both
    assert update(client, "companies", "201201", name="")["name"] is None
    assert says(not_changed(client, store, "held", "companies", "201201", domain=" ")) == both
    for sent in ("no domain", "https://", "x", "a@b.example"):
        assert says(not_changed(client, store, "api", "companies", "201201", domain=sent)) == (
            f"domain takes a web domain or a web address, such as company.example, not {sent}.")
    before = "The company's records hold of a company its name, web domain, town, country, owner, registration number, "
    assert says(not_changed(client, store, "held", "companies", "201201", phone="1", name="x", industry="")) == (
        before + "territory, partner and parent company. They have no place for phone, industry.")


def test_a_company_changes(client, store):
    update(client, "companies", "201201", name="Pellworth", domain="PELL.example:8080", city="", country="Ostrenia",
           registration_number="", hubspot_owner_id=OTHER)
    held = rec(store, "201201")
    assert [held[k] for k in ("name", "web_domain", "town", "country", "registration_number", "owner_id")] == [
        "Pellworth", "pell.example", "", "Ostrenia", None, "EMP-3353"]
    assert update(client, "companies", "201201", hubspot_owner_id="")["hubspot_owner_id"] is None
    assert rec(store, "201201")["owner_history"] == [
        {"from": "EMP-3351", "to": "EMP-3353", "changed_on": TODAY, "changed_by": "EMP-3351"},
        {"from": "EMP-3353", "to": None, "changed_on": TODAY, "changed_by": "EMP-3351"}]


# ------------------------------------------------------------------ contacts of both kinds
def test_a_person_at_an_account(client, store):
    for number in (1, 279):
        made = create(client, "contacts", {"firstname": "Ana", "lastname": "de la Vey", "jobtitle": "buyer",
                                           "signatory": "true"}, (number, "201201"))
        assert rec(store, made) == {"id": key_of(made), "account_id": "ACC-1201", "name": "Ana de la Vey", "role": "buyer",
                                    "signatory": True, "last_name": "de la Vey"}
        values = show(client, "contacts", made)
        assert (values["firstname"], values["lastname"], values["contact_kind"], values["company"]) == (
            "Ana", "de la Vey", "account contact", "Pellworth Estates")
    assert made == "219002"
    only = create(client, "contacts", {"firstname": "Ana"}, (1, "201201"))  # the company holds one name: its first word
    values = show(client, "contacts", only)
    assert (rec(store, only)["name"], values["firstname"], values["lastname"]) == ("Ana", "Ana", None)
    update(client, "contacts", made, firstname="Vey", lastname="", jobtitle="", signatory="")
    assert rec(store, made) == {"id": "CON-9002", "account_id": "ACC-1201", "name": "Vey", "role": "", "signatory": False}
    assert says(not_changed(client, store, "held", "contacts", made, firstname="")) == (
        "The company's records tell a person by firstname: it cannot be empty.")
    assert says(not_made(client, store, "api", "contacts", {"jobtitle": "x"}, (1, "201201"))) == (
        "A new contact at an account needs a firstname.")


def test_what_a_person_at_an_account_has_no_place_for(client, store):
    holds = ("The company's records hold of a person at an account a name, a role and whether the person signs for the "
             "account. They have no place for ")
    assert says(not_made(client, store, "held", "contacts", {"lastname": "Vey", "email": "a@b.example", "phone": "1"},
                         (1, "201201"))) == f"{holds}email, phone."
    for name in ("email", "company", "website", "city", "country", "hubspot_owner_id", "enquiry_state", "enquiry_text",
                 "enquiry_kind", "enquiry_channel", "enquiry_industry", "enquiry_employees", "enquiry_source_reference",
                 "budget_stated", "timing_date", "consent_given", "consent_date", "consent_where", "qualified_by", "phone",
                 "mobilephone", "hs_lead_status"):
        assert says(not_changed(client, store, "held", "contacts", "211301", **{name: "x"})) == f"{holds}{name}."


ENQUIRY = {"firstname": "Orla", "lastname": "Vane", "email": "Orla@Vane.Example", "jobtitle": "buyer",
           "company": "Vane Works", "website": "http://vane.example/", "city": "Vessa", "country": "Meridia",
           "enquiry_text": " Valves,\nplease ", "enquiry_kind": "end customer", "enquiry_channel": "web form",
           "enquiry_industry": "housing", "enquiry_employees": "40", "enquiry_source_reference": "WF-1",
           "budget_stated": "USD 20,000", "timing_date": "2027-03-01", "consent_given": "true",
           "consent_date": "2026-11-29", "consent_where": "the web form"}


def test_an_enquiry(client, store):
    made = create(client, "contacts", ENQUIRY)
    assert made == "229001" and rec(store, made) == {
        "id": "LD-9001", "received_at": f"{TODAY}T00:00", "channel": "web form", "source_reference": "WF-1",
        "company": "Vane Works", "web_domain": "vane.example", "country": "Meridia", "town": "Vessa", "employees": 40,
        "industry": "housing", "enquiry": " Valves,\nplease ", "kind": "end customer",
        "contact": {"name": "Orla Vane", "role": "buyer", "email": "Orla@vane.example"},
        "consent": {"given": True, "on": "2026-11-29", "where": "the web form"}, "budget_stated": "USD 20,000",
        "timing_date": "2027-03-01", "register_extract": None, "state": "new", "qualified_by": None, "qualified_at": None,
        "owner_id": None}
    values = show(client, "contacts", made)
    assert {k: values[k] for k in ENQUIRY} == {**ENQUIRY, "email": "Orla@vane.example", "website": "vane.example"}
    cleared = [name for name in ENQUIRY if name not in ("email", "consent_date", "consent_where")]
    answer = update(client, "contacts", made, **dict.fromkeys(cleared, ""))
    assert {name for name in cleared if answer[name] is not None} == {"consent_given"}
    held = rec(store, made)
    assert (held["contact"], held["consent"], held["employees"], held["company"], held["town"]) == (
        {"name": "", "role": "", "email": "Orla@vane.example"}, None, 0, "", "not given")
    assert says(not_changed(client, store, "held", "contacts", made, email="")) == (
        "The company's records tell the person of an enquiry by email or firstname: they cannot both be empty.")
    for alone in ("email", "firstname"):
        create(client, "contacts", {alone: f"x{alone}@y.example"})
    assert says(not_made(client, store, "api", "contacts", {"company": "x"})) == (
        "A new contact needs an email or a firstname.")


def test_what_an_enquiry_does_not_take(client, store):
    assert says(not_changed(client, store, "held", "contacts", "221401", signatory="true")).endswith(
        "They have no place for signatory.")
    for sent in ("nobody", "a@b", "a b@c.example", "@c.example"):
        assert says(not_changed(client, store, "api", "contacts", "221401", email=sent)) == (
            f"email takes an email address, such as name@company.example, not {sent}.")
    assert says(not_changed(client, store, "api", "contacts", "221401", website="not a site")) == (
        "website takes a web domain or a web address, such as company.example, not not a site.")
    only = "The company's records hold consent_date and consent_where only with consent_given true."
    whole = ("The company's records hold a consent with its day and where it was given: give consent_date and consent_where "
             "with consent_given true.")
    assert says(not_changed(client, store, "held", "contacts", "221401", consent_given="false", consent_date=TODAY)) == only
    assert says(not_made(client, store, "held", "contacts", {"email": "a@n.example", "consent_where": "x"})) == only
    assert says(not_made(client, store, "held", "contacts", {"email": "a@n.example", "consent_given": "true"})) == whole
    assert says(not_changed(client, store, "held", "contacts", "221401", consent_where="")) == whole
    update(client, "contacts", "221401", consent_given="false")
    assert rec(store, "221401")["consent"] is None


def test_the_stage_of_life_of_an_enquiry_moves_forward(client, store):
    new = create(client, "contacts", {"email": "a@n.example", "lifecyclestage": "salesqualifiedlead"})
    held = rec(store, new)
    assert (held["state"], held["qualified_by"], held["qualified_at"]) == ("sales-ready", "EMP-3351", f"{TODAY}T00:00")
    plain = create(client, "contacts", {"email": "b@n.example", "lifecyclestage": "lead"})
    assert rec(store, plain)["state"] == "new"
    update(client, "contacts", plain, lifecyclestage="lead")
    assert rec(store, plain)["state"] == "new"
    assert update(client, "contacts", plain, lifecyclestage="salesqualifiedlead")["lifecyclestage"] == "salesqualifiedlead"
    assert rec(store, "221001")["state"] == "with owner"
    before = copy.deepcopy(rec(store, "221001"))
    update(client, "contacts", "221001", lifecyclestage="salesqualifiedlead")  # it has it already
    assert rec(store, "221001") == before
    for record_id, stage in ((plain, "lead"), ("221001", "lead"), ("221401", "customer"), ("221401", "subscriber")):
        assert says(not_changed(client, store, "held", "contacts", record_id, lifecyclestage=stage)) == (
            "The company's records hold an enquiry as lead (new) or salesqualifiedlead (sales-ready or with an owner), and "
            f"lifecyclestage moves it forward only: it cannot become {stage} here. enquiry_state can be written in any "
            "direction.")
    assert "enquiry_state" in says(not_changed(client, store, "held", "contacts", "221401", lifecyclestage=""))
    ((_, code, _),) = inner(not_changed(client, store, "api", "contacts", "221401", lifecyclestage="Lead"))
    assert code == "INVALID_OPTION"
    update(client, "contacts", plain, enquiry_state="new", lifecyclestage="lead")  # the two say the same
    assert (rec(store, plain)["state"], rec(store, plain)["qualified_by"]) == ("new", None)
    not_changed(client, store, "held", "contacts", plain, enquiry_state="new", lifecyclestage="salesqualifiedlead")


def test_owner_and_state_of_an_enquiry_go_together(client, store):
    assert rec(store, "221411")["state"] == "sales-ready"
    update(client, "contacts", "221411", hubspot_owner_id=USER)
    assert rec(store, "221411")["state"] == "with owner"
    update(client, "contacts", "221411", hubspot_owner_id="")
    assert (rec(store, "221411")["state"], rec(store, "221411")["owner_id"]) == ("sales-ready", None)
    update(client, "contacts", "221401", qualified_by=OTHER)
    assert (rec(store, "221401")["qualified_by"], rec(store, "221401")["qualified_at"]) == ("EMP-3353", f"{TODAY}T00:00")
    update(client, "contacts", "221411", enquiry_state="")  # cleared, it is again what a new enquiry has
    assert rec(store, "221411")["state"] == "new"


# ------------------------------------------------------------------ deals
def test_a_new_deal(client, store):
    made = create(client, "deals", {**DEAL, "pipeline": "900100", "amount": "1200", "hubspot_owner_id": USER,
                                    "forecast_category": "best case", "lead_source": "call", "next_step": "a call",
                                    "next_step_date": WEEK_ON, "term_years": "2", "delivery_days": "30"},
                  (5, "201201"), (3, "211301"))
    assert made == "239001" and rec(store, made) == {
        "id": "OPP-9001", "account_id": "ACC-1201", "name": "Pumps", "owner_id": "EMP-3351", "stage": "qualify",
        "amount": 1200.0, "close_date": "2027-02-15", "forecast_category": "best case", "lead_source": "call",
        "primary_contact_id": "CON-1301", "lines": [], "stage_history": [{"stage": "qualify", "on": TODAY}],
        "close_date_history": [], "next_step": {"text": "a call", "on": WEEK_ON}, "state": "open", "term_years": 2,
        "close_reason": None, "reopened_on": None, "split": None, "delivery_days": 30}
    bare = create(client, "deals", DEAL)
    assert (rec(store, bare)["account_id"], rec(store, bare)["owner_id"], rec(store, bare)["primary_contact_id"]) == (
        None, None, None)
    assert says(not_made(client, store, "held", "deals", {"dealname": "x", "dealstage": Q})) == (
        "The company's records cannot hold a deal without a close date: give closedate as well.")
    won = create(client, "deals", {**DEAL, "dealstage": STAGE["closed won"], "close_reason": "price", "competitor": "Brackley"})
    held = rec(store, won)
    assert (held["state"], held["forecast_category"], held["stage_history"]) == (
        "closed won", "closed", [{"stage": "closed won", "on": TODAY}])
    assert held["close_reason"] == {"reason": "price", "recorded_on": TODAY, "recorded_by": "EMP-3351",
                                    "competitor": "Brackley"}


def test_a_deal_moves_and_its_histories_follow(client, store):
    update(client, "deals", "231503", dealstage=STAGE["negotiate"], closedate="2027-03-01")
    held = rec(store, "231503")
    assert held["stage_history"][-2:] == [{"stage": "propose", "on": held["stage_history"][-2]["on"]},
                                          {"stage": "negotiate", "on": TODAY}]
    assert len(held["close_date_history"]) == 4 and held["close_date_history"][-1] == {
        "changed_on": TODAY, "from": "2027-01-20", "to": "2027-03-01", "changed_by": "EMP-3351"}
    update(client, "deals", "231503", f"{MCP}?user=EMP-3353", dealstage=STAGE["closed lost"], close_reason="timing")
    held = rec(store, "231503")
    assert (held["state"], held["forecast_category"], held["close_reason"]["recorded_by"]) == (
        "closed lost", "closed", "EMP-3353")
    update(client, "deals", "231503", dealstage=STAGE["qualify"])  # any stage from any other
    held = rec(store, "231503")
    assert (held["state"], held["forecast_category"]) == ("open", "pipeline")
    count = len(held["stage_history"])
    update(client, "deals", "231503", dealstage=STAGE["qualify"], closedate="2027-03-01")
    assert (len(rec(store, "231503")["stage_history"]), len(rec(store, "231503")["close_date_history"])) == (count, 4)


def test_what_a_deal_cannot_hold(client, store):
    step = ("The company's records hold a next step with its date: give next_step and next_step_date together.")
    assert says(not_made(client, store, "held", "deals", {**DEAL, "next_step": "x"})) == step
    assert says(not_made(client, store, "held", "deals", {**DEAL, "next_step_date": WEEK_ON})) == step
    update(client, "deals", "231503", next_step="x", next_step_date=WEEK_ON)
    assert says(not_changed(client, store, "held", "deals", "231503", next_step_date="")) == step
    assert says(not_changed(client, store, "held", "deals", "231503", next_step="", next_step_date=WEEK_ON)) == step
    update(client, "deals", "231503", next_step="")  # the two go together
    assert rec(store, "231503")["next_step"] is None
    rival = ("The company's records hold a competitor only with the reason a deal closed: give close_reason as well.")
    assert says(not_changed(client, store, "held", "deals", "231503", competitor="Brackley")) == rival
    update(client, "deals", "231503", close_reason="price", competitor="Brackley")
    assert says(not_changed(client, store, "held", "deals", "231503", close_reason="", competitor="Other")) == rival
    update(client, "deals", "231503", close_reason="")
    assert rec(store, "231503")["close_reason"] is None
    closed = ("The company's records hold a closed deal with the forecast_category closed. Leave forecast_category out.")
    assert says(not_changed(client, store, "held", "deals", "231561", forecast_category="commit")) == closed
    assert says(not_changed(client, store, "held", "deals", "231503", dealstage=STAGE["closed won"],
                            forecast_category="commit")) == closed
    for name in ("dealname", "dealstage", "pipeline", "closedate"):
        assert says(not_changed(client, store, "held", "deals", "231503", **{name: " "})) == (
            f"The company's records cannot hold a deal without {name}, so it cannot be cleared.")
    assert "They have no place for dealtype, description." in says(
        not_changed(client, store, "held", "deals", "231503", dealtype="newbusiness", description="x"))


def test_the_rest_of_a_deal_can_be_cleared(client, store):
    update(client, "deals", "231503", term_years="2", delivery_days="9", lead_source="call", forecast_category="commit",
           amount="5", hubspot_owner_id=OTHER)
    names = ("term_years", "delivery_days", "lead_source", "amount", "hubspot_owner_id", "forecast_category")
    answer = update(client, "deals", "231502", **dict.fromkeys(names, ""))
    assert [answer[name] for name in names] == [None] * 5 + ["pipeline"]  # an open deal always counts somehow
    held = rec(store, "231502")
    assert [held[k] for k in ("term_years", "delivery_days", "lead_source", "amount", "owner_id")] == [None, None, "", 0, None]


# ------------------------------------------------------------------ tickets
def test_a_ticket(client, store):
    made = create(client, "tickets", {"subject": "a leak", "hs_pipeline_stage": "900201", "hs_pipeline": "900200"},
                  (26, "201201"))
    assert made == "259001" and rec(store, made) == {
        "id": "CASE-9001", "account_id": "ACC-1201", "opened_on": TODAY, "about": "a leak", "state": "open",
        "closed_on": None, "closed_by": None}
    for stage, on, by in (("900202", TODAY, "EMP-3351"), ("900201", None, None)):
        update(client, "tickets", made, hs_pipeline_stage=stage, subject="a leak again", hs_pipeline="900200")
        assert (rec(store, made)["closed_on"], rec(store, made)["closed_by"]) == (on, by)
    assert rec(store, create(client, "tickets", {"subject": "x", "hs_pipeline_stage": "900202"}))["closed_by"] == "EMP-3351"
    for name in ("subject", "hs_pipeline", "hs_pipeline_stage"):
        assert says(not_changed(client, store, "held", "tickets", made, **{name: ""})) == (
            f"The company's records cannot hold a ticket without {name}, so it cannot be cleared.")
    assert says(not_changed(client, store, "held", "tickets", made, content="x", hs_ticket_priority="HIGH",
                            hs_ticket_category="y")) == (
        "The company's records hold of a ticket one line (subject), whether it is open and its company. They have no place "
        "for content, hs_ticket_priority, hs_ticket_category.")


# ------------------------------------------------------------------ notes and activities
def test_a_note(client, store):
    made = create(client, "notes", {"hs_timestamp": "2026-11-05", "hs_note_body": "<p>They  want 40.</p>\n"}, (214, "231503"))
    assert made == "309001" and rec(store, made) == {
        "id": "MTN-9001", "account_id": "ACC-1238", "opportunity_id": "OPP-1503", "written_on": "2026-11-05",
        "written_by": "EMP-3351", "text": "<p>They  want 40.</p>\n"}
    update(client, "notes", made, hs_note_body="", hubspot_owner_id=OTHER)
    assert (rec(store, made)["text"], rec(store, made)["written_by"], rec(store, made)["written_on"]) == (
        "", "EMP-3353", "2026-11-05")
    alone = create(client, "notes", {"hs_timestamp": TODAY, "hubspot_owner_id": OTHER})
    assert rec(store, alone) == {"id": "MTN-9002", "account_id": None, "opportunity_id": None, "written_on": TODAY,
                                 "written_by": "EMP-3353", "text": ""}
    for name in ("hs_timestamp", "hubspot_owner_id"):
        assert says(not_changed(client, store, "held", "notes", made, **{name: ""})) == (
            f"The company's records cannot hold a note without {name}, so it cannot be cleared.")
    assert "They have no place for hs_attachment_ids." in says(
        not_changed(client, store, "held", "notes", made, hs_attachment_ids="1"))


def test_calls_emails_and_meetings(client, store):
    for n, (kind, word) in enumerate((("calls", "call"), ("emails", "email"), ("meetings", "meeting")), 1):
        made = create(client, kind, {"hs_timestamp": WEEK_ON}, (dict(calls=182, emails=186, meetings=188)[kind], "201201"))
        assert made == f"31900{n}" and rec(store, made) == {  # one counter for all three
            "id": f"ACT-900{n}", "account_id": "ACC-1201", "opportunity_id": None, "kind": f"{word}, planned",
            "dated": WEEK_ON, "recorded_at": f"{TODAY}T00:00", "recorded_by": "EMP-3351"}
        update(client, kind, made, hs_timestamp=TODAY, hubspot_owner_id=OTHER)
        assert (rec(store, made)["kind"], rec(store, made)["dated"], rec(store, made)["recorded_by"]) == (word, TODAY, "EMP-3353")
        for name in ("hs_timestamp", "hubspot_owner_id"):
            assert says(not_changed(client, store, "held", kind, made, **{name: ""})) == (
                f"The company's records cannot hold {'an' if kind == 'emails' else 'a'} {word} without {name}, so it cannot be "
                "cleared.")
    update(client, "meetings", made, hs_activity_type="site visit", hs_timestamp=WEEK_ON)
    assert rec(store, made)["kind"] == "site visit, planned"
    assert show(client, "meetings", made, "hs_activity_type", "activity_kind")["activity_kind"] == "site visit, planned"
    visit = create(client, "meetings", {"hs_timestamp": TODAY, "hs_activity_type": "site visit"})
    assert rec(store, visit)["kind"] == "site visit"
    assert "without hs_activity_type" in says(not_changed(client, store, "held", "meetings", visit, hs_activity_type=""))


@pytest.mark.parametrize("kind, names", [
    ("calls", "hs_call_title hs_call_body hs_call_direction hs_call_from_number hs_call_status"),
    ("emails", "hs_email_subject hs_email_text hs_email_html hs_email_direction hs_email_status"),
    ("meetings", "hs_meeting_body hs_meeting_location hs_meeting_outcome hs_internal_meeting_notes")])
def test_a_text_of_an_activity_has_no_place(client, store, kind, names):
    what = "a meeting" if kind == "meetings" else "a call or an email"
    for name in names.split():
        assert says(not_made(client, store, "held", kind, {"hs_timestamp": TODAY, name: "x"})) == (
            f"The company's records hold of {what} the kind, the day, who recorded it and what it is about, and no text. They "
            f"have no place for {name}. A text can be written as a note.")


def test_a_meeting_of_the_calendar_takes_its_day_only(client, store):
    update(client, "meetings", "324412", hs_timestamp=WEEK_ON)
    assert rec(store, "324412")["dated"] == WEEK_ON
    for name, value in (("hubspot_owner_id", USER), ("hs_activity_type", "meeting"), ("hs_meeting_body", "x")):
        assert says(not_changed(client, store, "held", "meetings", "324412", **{name: value})) == (
            "The company's calendar holds of the meeting 324412 only its day for this door to change (hs_timestamp), not "
            f"{name}.")


def test_what_the_company_keeps_none_of(client, store):
    assert says(not_made(client, store, "held", "tasks", {"hs_task_subject": "x"})) == (
        "The company's records hold no tasks. They keep calls, emails, meetings and site visits, and on a deal the next step "
        "with its date (next_step and next_step_date).")
    for kind, word in (("postal_mail", "postal mail"), ("communications", "communications")):
        assert says(not_made(client, store, "held", kind, {})) == (
            f"The company's records hold no {word}. They keep calls, emails, meetings and notes.")


# ------------------------------------------------------------------ line items
def test_a_line_of_a_deal(client, store):
    deal = create(client, "deals", DEAL)
    made = create(client, "line_items", {"hs_product_id": "261702", "quantity": "4", "price": "70.50"}, (20, deal))
    assert made == "249001001" and rec(store, made) == {"product_id": "PRD-1702", "quantity": 4, "unit_price": 70.5}
    assert rec(store, deal)["amount"] == 282.0
    listed = create(client, "line_items", {"hs_product_id": "261703"}, (20, deal))  # one, at the list price in force
    assert listed == "249001002" and rec(store, listed) == {"product_id": "PRD-1703", "quantity": 1, "unit_price": 21.5}
    assert rec(store, deal)["amount"] == 303.5 and show(client, "deals", deal, "amount")["amount"] == "303.5"
    assert (rec(store, deal)["line_numbers"], rec(store, deal)["line_numbers_next"]) == ([1, 2], 3)
    update(client, "line_items", listed, quantity="2", price="20")
    assert rec(store, deal)["amount"] == 322.0
    update(client, "deals", deal, amount="5")  # an amount written is applied as written
    assert rec(store, deal)["amount"] == 5.0
    for name in ("quantity", "price"):
        assert says(not_changed(client, store, "held", "line_items", made, **{name: ""})) == (
            f"The company's records cannot hold a line item without {name}, so it cannot be cleared.")
    assert says(not_changed(client, store, "held", "line_items", made, hs_product_id="261703")) == (
        "The company's records keep the product a line was made with: hs_product_id is given when the line is made. Make "
        "another line for another product.")
    assert says(not_changed(client, store, "held", "line_items", made, list_price="1", line_note="x", description="y")) == (
        "The company's records hold of a line of a deal the product, the quantity and the price. They have no place for "
        "list_price, line_note, description.")


def test_what_a_new_line_needs(client, store):
    alone = ("The company's records keep a line inside its deal: give an association to the deal (type 20) in the same call. "
             "A line cannot be linked to a deal afterwards.")
    assert says(not_made(client, store, "held", "line_items", {"hs_product_id": "261703"})) == alone
    assert says(not_made(client, store, "api", "line_items", {"quantity": "1"}, (20, "231503"))) == (
        "A new line item needs hs_product_id, the id of a product of this account.")
    assert "keep a line inside the deal it was made in" in says(
        not_made(client, store, "held", "line_items", {"hs_product_id": "261703"}, (20, "231503"), (20, "231504")))
    create(client, "line_items", {"hs_product_id": "261703"}, (20, "231503"), (20, "231503"))
    large = says(not_made(client, store, "held", "line_items",
                          {"hs_product_id": "261703", "quantity": "1000000", "price": "1000000"}, (20, "231503")))
    assert large == ("The company's records hold an amount up to 1,000,000,000, and the lines of the deal 231503 would add up "
                     "to more: see quantity and price.")
    for key in [k for k, one in store.data["sl_price_book"].items() if one["product_id"] == "PRD-1703"]:
        del store.data["sl_price_book"][key]
    assert says(not_made(client, store, "held", "line_items", {"hs_product_id": "261703"}, (20, "231503"))) == (
        "The company's price list has no price for the product 261703 on 2026-11-30, the company's date: give price as well.")
    create(client, "line_items", {"hs_product_id": "261703", "price": "1"}, (20, "231503"))
    deal = store.data["sl_opportunities"]["OPP-1503"]
    deal["line_numbers_next"] = 999
    assert create(client, "line_items", {"hs_product_id": "261703", "price": "1"}, (20, "231503")) == "241503999"
    assert says(not_made(client, store, "held", "line_items", {"hs_product_id": "261703"}, (20, "231503"))) == (
        "The company's records number the lines of a deal, and the deal 231503 has given 999 numbers, the most a line id here "
        "can carry.")


# ------------------------------------------------------------------ what is kept behind the known cases
def test_a_record_the_checks_could_not_read(client, store, monkeypatch):
    from company_demo.named.salesforce import rules

    def fussy_check(data, rec, today):
        return 1 / (len(rec["name"]) - 7)

    monkeypatch.setitem(rules.READS, "sl_accounts", (fussy_check,))
    text = refused(client, store, "read", CREATE, objectType="companies",
                   inputs=[one_input({"name": name}) for name in ("Four", "Sevenxx", "x")])
    assert says(body_of(text, CREATING)) == ("Input 2 of 3: The company's own checks could not read the records after this "
                                             "change, so the company's records cannot take it.")


def test_what_the_records_cannot_hold_is_never_told_in_another_door_s_words(client, store, monkeypatch):
    from company_demo.named.salesforce.objects import CannotHold, Org

    def put(self, name, record, values):
        raise CannotHold("CloseDate and StageName do not go together.", "CloseDate", "StageName")

    monkeypatch.setattr(Org, "put", put)
    assert says(not_changed(client, store, "held", "deals", "231503", closedate=TODAY)) == (
        "The company's records cannot hold these values together: closedate, dealstage.")
