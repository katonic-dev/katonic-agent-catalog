"""The five tools of the Salesforce door that create, change and delete, tried through the door's MCP address.

Every change is made on the real seed. What came of it is read from the company's own records, from its plain API and
from its own checks, and through the reading tools of the door. A refusal must leave everything as it was: refused()
compares the whole of the records and the counters before and after, each time.
"""

import copy
import json
import re

import pytest
from fastapi.testclient import TestClient

from company_demo.named import load_spec
from company_demo.named.salesforce import rules
from company_demo.named.salesforce.changes import ALWAYS_HELD
from company_demo.named.salesforce.ids import from_sf
from company_demo.named.salesforce.ids import to_sf as sf
from company_demo.named.salesforce.objects import DEFAULT_USER
from company_demo.seed_sales_deals import APPROVERS
from company_demo.systems.sales_accounts import account_plan, discount_approval
from company_demo.systems.sales_deals import figures, order_form_check, quote_check, record_check
from company_demo.systems.sales_leads import duplicate_check, lead_check, open_leads
from conftest import H, TODAY, create_app, make_env

BASE = "/sales/salesforce"
MCP = f"{BASE}/mcp"
SERVERS = {s["id"]: f"{BASE}/{s['path']}" for s in load_spec("salesforce")["servers"]}
CREATE, UPDATE, DELETE = "createSobjectRecord", "updateSobjectRecord", "deleteSobjectRecord"
UPDATE_RELATED, DELETE_RELATED = "updateRelatedRecord", "deleteRelatedRecord"
RULE, HELD = "FIELD_CUSTOM_VALIDATION_EXCEPTION", "FIELD_INTEGRITY_EXCEPTION"
READ_ONLY = ("User", "Product2", "Pricebook2", "PricebookEntry", "OpportunityHistory", "OpportunityContactRole",
             "Territory__c", "Order_Form__c", "Deal_Approval__c")
EMP, PRD = (lambda n: sf("User", f"EMP-{n}")), (lambda n: sf("Product2", f"PRD-{n}"))
WEEK_ON, MONTH_ON = "2026-12-07", "2026-12-30"  # MONTH_ON is 30 days after the company's date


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
def raw(client, tool, args, url=MCP):
    reply = client.post(url, headers=H, json={"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                                              "params": {"name": tool, "arguments": args}})
    assert reply.status_code == 200, reply.text
    return reply.json()


def last_call(client):
    return client.get("/admin/calls?system=sales", headers=H).json()["items"][-1]


def arguments(name, key, body, path):
    args = {"sobject-name": name}
    if key is not None:
        args["id"] = sf(name, key) if "-" in key else key
    if path is not None:
        args["relationship-path"] = path
    if body is not None:
        args["body"] = body
    return args


def applied(client, tool, name, key=None, body=None, path=None, url=MCP):
    """The company's key of the record a change was made to. The answer has the product's layout and is noted."""
    reply = raw(client, tool, arguments(name, key, body, path), url)["result"]
    text = reply["content"][0]["text"]
    assert not reply.get("isError"), text
    answer = json.loads(text)
    assert list(answer) == ["id", "success", "errors"] and answer["success"] is True and answer["errors"] == []
    assert len(answer["id"]) == 18
    noted = last_call(client)
    assert (noted["door"], noted["operation"], noted["effect"], noted["outcome"]) == ("salesforce", tool, "change", "applied")
    return from_sf(answer["id"])[1]


def refused(client, store, tool, name, key=None, body=None, path=None, url=MCP):
    """The one error of a refusal, after checking that nothing at all changed and that the call is noted with its reason."""
    data, counters = copy.deepcopy(store.data), dict(store.counters)
    reply = raw(client, tool, arguments(name, key, body, path), url)
    assert "result" in reply, reply
    text = reply["result"]["content"][0]["text"]
    assert reply["result"].get("isError") is True, text
    assert store.data == data and store.counters == counters
    payload = json.loads(text)
    assert isinstance(payload, list) and len(payload) == 1
    error = payload[0]
    assert {"message", "errorCode"} <= set(error) <= {"message", "errorCode", "fields"} and error["message"].strip()
    noted = last_call(client)
    assert (noted["door"], noted["operation"], noted["outcome"]) == ("salesforce", tool, "refused")
    assert noted["reason"] == error["message"][:300]
    return error


def create(client, name, **body):
    return applied(client, CREATE, name, body=body)


def update(client, name, key, **body):
    return applied(client, UPDATE, name, key, body)


def delete(client, name, key):
    return applied(client, DELETE, name, key)


def breaks(client, store, rule, tool, name, key=None, **body):
    """A change refused by a rule: the code, and the message that starts with the rule's id."""
    error = refused(client, store, tool, name, key, None if tool == DELETE else body)
    code = "DELETE_FAILED" if tool == DELETE else "DUPLICATES_DETECTED" if rule == "DU-2" else RULE
    assert error["errorCode"] == code, error
    cited = error["message"].partition(":")[0].split(", ")
    assert set(rule.split(", ")) <= set(cited) and all(re.fullmatch(r"[A-Z]{2,3}-\d+", each) for each in cited), error
    assert rules.ASKS[cited[0]][1:] in error["message"]
    return error


def read(client, name, key, *fields):
    """Fields of one record as soqlQuery gives them, or None when the record is not there."""
    found = json.loads(raw(client, "soqlQuery", {"query": f"SELECT {', '.join(fields or ('Id',))} FROM {name} WHERE "
                                                          f"External_Id__c = '{key}'"})["result"]["content"][0]["text"])
    records = found["records"]
    return {k: v for k, v in records[0].items() if k != "attributes"} if records else None


def related(client, name, key, path):
    text = raw(client, "getRelatedRecords", {"sobject-name": name, "id": sf(name, key), "relationship-path": path})
    return json.loads(text["result"]["content"][0]["text"])["records"]


def plain(client, path):
    answer = client.get(f"/sales{path}", headers=H)
    assert answer.status_code == 200, answer.text
    return answer.json()


def listed(client, what, key):
    """The record as the plain list of the sales system gives it."""
    return next((r for r in plain(client, f"/{what}")["items"] if r["id"] == key), None)


def standing(check, store, record_set, key, rule):
    """What the company's own check says of one rule on one record: the standings of its rows."""
    return [r["standing"] for r in check(store.data, store.data[record_set][key], TODAY)["rows"] if rule in r["rule"].split(", ")]


SETS = {"lead_id": "sl_leads", "account_id": "sl_accounts", "opportunity_id": "sl_opportunities", "quote_id": "sl_quotes",
        "order_form_id": "sl_order_forms", "statement_id": "sl_commission_statements"}


def every_read_answers(client, store, **keys):
    """Every read of the plain sales API answers: the lists, and what reads the records named (all of a set without
    names). A read that fails raises here; 404 and 409 are answers the company gives (no routing for a new lead)."""
    paths = [p for p, ops in client.get("/sales/openapi.json", headers=H).json()["paths"].items() if "get" in ops]
    tried = 0
    for path in paths:
        param = re.findall(r"{(\w+)}", path)
        if not param:
            assert client.get(f"/sales{path}", headers=H).status_code == 200, path
            continue
        wanted = [keys[param[0]]] if param[0] in keys else list(store.data[SETS[param[0]]]) if not keys and param[0] in SETS \
            else []
        for key in wanted:
            answer = client.get("/sales" + path.replace(f"{{{param[0]}}}", key), headers=H)
            allowed = (200, 409) if "/routing" in path else (200, 404, 409) if "proposal-deals" in path else (200,)
            assert answer.status_code in allowed, (path, key, answer.text[:200])
            tried += 1
    assert tried or not keys
    for owner in ("EMP-3351", "EMP-3352"):
        assert client.get(f"/sales/owners/{owner}/stalled-deals", headers=H).status_code == 200
        assert client.get(f"/sales/forecasts/FCS-{owner}-2026-Q4/preparation", headers=H).status_code == 200
    for territory in store.data["sl_territories"]:
        assert client.get(f"/sales/territories/{territory}/coverage", headers=H).status_code == 200
    for path, ops in client.get("/marketing/openapi.json", headers=H).json()["paths"].items():
        if "get" in ops and "{" not in path and not any(q.get("required") for q in ops["get"].get("parameters", [])):
            assert client.get(f"/marketing{path}", headers=H).status_code == 200, path


# ------------------------------------------------------------------ records to work on
READY_LEAD = {"LastName": "Vane", "FirstName": "Orla", "Company": "Vane Works", "Email": "orla@vane-works.example",
              "Website": "https://www.Vane-Works.example/contact", "City": "Northgate", "Country": "Meridia",
              "Industry": "rail", "NumberOfEmployees": 60, "LeadSource": "web form", "Source_Reference__c": "WF-1",
              "Kind__c": "end customer", "Budget_Stated__c": "USD 9,000", "Consent_Given__c": True,
              "Consent_Date__c": TODAY, "Consent_Where__c": "the web form"}


def new_account(client, name="Wexcombe Pools", **more):
    return create(client, "Account", Name=name, **more)


def new_deal(client, **more):
    """An account with a contact who decides, and a deal at qualify."""
    account = new_account(client, Website="wexcombe.example")
    contact = create(client, "Contact", FirstName="Isolde", LastName="Orrin", AccountId=sf("Account", account),
                     Title="decision maker")
    return create(client, "Opportunity", **{
        "Name": "Wexcombe Pools, valves", "AccountId": sf("Account", account), "StageName": "qualify",
        "CloseDate": "2027-01-15", "ContactId": sf("Contact", contact), "LeadSource": "referral", **more})


def new_line(client, deal, product=1703, quantity=10, price=21):
    return create(client, "OpportunityLineItem", OpportunityId=sf("Opportunity", deal), Product2Id=PRD(product),
                  Quantity=quantity, UnitPrice=price)


def negotiated(client):
    """A new deal at negotiate with what the stage needs. Gives (deal, quote)."""
    deal = new_deal(client)
    new_line(client, deal)
    update(client, "Opportunity", deal, StageName="propose")
    quote = create(client, "Quote", OpportunityId=sf("Opportunity", deal), ExpirationDate=MONTH_ON, Status="sent")
    update(client, "Opportunity", deal, StageName="negotiate", NextStep="call the buyer", Next_Step_Date__c=WEEK_ON)
    return deal, quote


# ------------------------------------------------------------------ create
def made(client):
    """Of each object that can be created, a body with little more than it needs."""
    at = sf("Account", "ACC-1251")  # it holds an order form that is in order
    return {
        "Account": {"Name": "Wexcombe Pools"},
        "Contact": {"LastName": "Orrin", "AccountId": at},
        "Lead": {"LastName": "Vane", "Company": "Vane Works", "LeadSource": "call", "Source_Reference__c": "a call"},
        "Opportunity": {"Name": "Valves", "AccountId": at, "StageName": "qualify", "CloseDate": "2027-01-15",
                        "ContactId": sf("Contact", "CON-1351"), "LeadSource": "call"},
        "OpportunityLineItem": {"OpportunityId": sf("Opportunity", "OPP-1503"), "Product2Id": PRD(1703), "Quantity": 3,
                                "UnitPrice": 20.5},
        "Quote": {"OpportunityId": sf("Opportunity", "OPP-1503"), "ExpirationDate": MONTH_ON},
        "QuoteLineItem": {"QuoteId": sf("Quote", "QUO-1801"), "Product2Id": PRD(1703), "Quantity": 3, "UnitPrice": 21},
        "Task": {"TaskSubtype": "Call", "WhatId": at},
        "Event": {"WhatId": sf("Opportunity", "OPP-1503")},
        "Note": {"ParentId": at, "Body": "A first call."},
        "Case": {"AccountId": at, "Subject": "a late delivery"},
        "Order": {"AccountId": at, "Description": "valves"},
    }


NEW = {"Account": ("sl_accounts", "ACC"), "Contact": ("sl_contacts", "CON"), "Lead": ("sl_leads", "LD"),
       "Opportunity": ("sl_opportunities", "OPP"), "Quote": ("sl_quotes", "QUO"), "Task": ("sl_activities", "ACT"),
       "Event": ("sl_activities", "ACT"), "Note": ("sl_meeting_notes", "MTN"), "Case": ("sl_support_cases", "CASE"),
       "Order": ("sl_booked_orders", "BKO")}
IN_THE_PLAIN_API = {  # where the plain sales API shows a new record, and what of it
    "Account": ("/accounts", "Wexcombe Pools"), "Lead": ("/leads", "Vane Works"), "Opportunity": ("/opportunities", "Valves"),
    "Quote": ("/quotes", MONTH_ON), "Contact": ("/accounts/ACC-1251/plan", "Orrin (CON-9001)"),
    "Case": ("/accounts/ACC-1251/plan", "a late delivery"), "Order": ("/accounts/ACC-1251/plan", "BKO-9001"),
    "Note": ("/accounts/ACC-1251/proposal-history", "A first call.")}


@pytest.mark.parametrize("name", NEW)
def test_create_shows_everywhere_and_a_reset_takes_it_away(client, store, name):
    body, (record_set, letters) = made(client)[name], NEW[name]
    before = copy.deepcopy(store.data[record_set])
    key = create(client, name, **body)
    assert key == f"{letters}-9001"
    rec = store.data[record_set][key]
    assert rec["id"] == key and set().union(*before.values()) <= set(rec)
    assert {k: v for k, v in store.data[record_set].items() if k != key} == before
    shown = read(client, name, key, *body)
    assert shown == body
    changes = client.get("/admin/changes?values=true", headers=H).json()
    assert changes["changed_by"] == {"sales": [record_set]}
    assert changes["record_sets"][record_set]["added"] == [key]
    assert changes["record_sets"][record_set]["added_records"][key]["id"] == key
    if name in IN_THE_PLAIN_API:
        path, words = IN_THE_PLAIN_API[name]
        text = client.get(f"/sales{path}", headers=H).text
        assert key in text and words in text
    every_read_answers(client, store, account_id="ACC-1251", **{
        {"Lead": "lead_id", "Opportunity": "opportunity_id", "Quote": "quote_id"}.get(name, "opportunity_id"):
        key if name in ("Lead", "Opportunity", "Quote") else "OPP-1503"})
    assert client.post("/admin/reset/sales", headers=H).json()["applied"]
    assert store.data[record_set] == before and not store.counters
    assert create(client, name, **body) == key


@pytest.mark.parametrize("name, parent, record_set", [("OpportunityLineItem", "OPP-1503", "sl_opportunities"),
                                                      ("QuoteLineItem", "QUO-1801", "sl_quotes")])
def test_create_a_line(client, store, name, parent, record_set):
    body, before = made(client)[name], copy.deepcopy(store.data[record_set])
    count = len(before[parent]["lines"])
    key = create(client, name, **body)
    assert key == f"{parent}-{count + 1}" and read(client, name, key, *body) == body
    rec = store.data[record_set][parent]
    assert rec["line_numbers"] == list(range(1, count + 2)) and rec["line_numbers_next"] == count + 2
    assert listed(client, "opportunities" if parent.startswith("OPP") else "quotes", parent)["lines"] == rec["lines"]
    assert not store.counters
    assert client.get("/admin/changes", headers=H).json()["record_sets"][record_set]["changed"][parent]
    every_read_answers(client, store, opportunity_id="OPP-1503", quote_id="QUO-1801")
    client.post("/admin/reset/sales", headers=H)
    assert store.data[record_set] == before
    assert create(client, name, **body) == key


def test_new_records_are_numbered_one_after_the_other_and_activities_share_a_counter(client, store):
    at = sf("Account", "ACC-1251")
    assert [create(client, "Task", TaskSubtype="Email", WhatId=at), create(client, "Event", WhatId=at),
            create(client, "Task", TaskSubtype="Call", WhatId=at)] == ["ACT-9001", "ACT-9002", "ACT-9003"]
    refused(client, store, CREATE, "Account", body={"Name": "X", "Website": "kettleby homes"})
    assert new_account(client, "One") == "ACC-9001"
    delete(client, "Account", "ACC-9001")
    assert new_account(client, "Two") == "ACC-9002"  # a number is not given twice
    store.data["sl_accounts"]["ACC-9003"] = {**store.data["sl_accounts"]["ACC-9002"], "id": "ACC-9003"}
    assert new_account(client, "Three") == "ACC-9004"  # a number that is taken is passed over


def test_a_new_record_belongs_to_the_user(client, store):
    def as_user(who, name, **body):
        return applied(client, CREATE, name, body=body, url=f"{MCP}?user={who}")

    at, me = sf("Account", "ACC-1251"), "EMP-3352"
    d = store.data
    assert d["sl_accounts"][as_user(me, "Account", Name="A")]["owner_id"] == me
    assert d["sl_accounts"][new_account(client, "B")]["owner_id"] == DEFAULT_USER
    assert d["sl_accounts"][as_user(me, "Account", Name="C", OwnerId=EMP(3353))]["owner_id"] == "EMP-3353"
    deal = as_user(me, "Opportunity", **made(client)["Opportunity"])
    assert d["sl_opportunities"][deal]["owner_id"] == me
    assert d["sl_quotes"][as_user(me, "Quote", **made(client)["Quote"])]["prepared_by"] == me
    assert d["sl_activities"][as_user(me, "Task", TaskSubtype="Call", WhatId=at)]["recorded_by"] == me
    assert d["sl_meeting_notes"][as_user(me, "Note", ParentId=at, Body="x")]["written_by"] == me
    assert d["sl_booked_orders"][as_user(me, "Order", AccountId=at, Description="x")]["booked_by"] == me
    assert d["sl_support_cases"][as_user(me, "Case", AccountId=at, Subject="x", Status="closed")]["closed_by"] == me
    assert d["sl_leads"][as_user(me, "Lead", **READY_LEAD, Status="sales-ready")]["qualified_by"] == me
    applied(client, UPDATE, "Opportunity", deal, {"CloseDate": "2027-02-01"}, url=f"{MCP}?user={me}")
    assert d["sl_opportunities"][deal]["close_date_history"][-1]["changed_by"] == me


def test_a_user_who_is_not_an_employee_is_refused(client, store):
    for tool, key, body in ((CREATE, None, {"Name": "X"}), (UPDATE, "ACC-1201", {"Name": "X"}), (DELETE, "ACC-1201", None)):
        error = refused(client, store, tool, "Account", key, body, url=f"{MCP}?user=EMP-9999")
        assert error["errorCode"] == "INVALID_SESSION_ID" and "EMP-9999" in error["message"]


# ------------------------------------------------------------------ the error codes of the product
CODES = [
    # tool, object, key, body, code, fields, words of the message
    (CREATE, "Campaign", None, {"Name": "X"}, "NOT_FOUND", None, "Campaign"),
    (CREATE, " ", None, {"Name": "X"}, "NOT_FOUND", None, "No object is named"),
    (UPDATE, "Account", "001000000009999", {"Name": "X"}, "NOT_FOUND", None, "no record"),
    (DELETE, "Account", "001000000009999", None, "NOT_FOUND", None, "no record"),
    (UPDATE, "Account", sf("Contact", "CON-1301"), {"Name": "X"}, "NOT_FOUND", None, "Contact"),
    (UPDATE, "Account", "nonsense", {"Name": "X"}, "MALFORMED_ID", None, "nonsense"),
    (UPDATE, "Contact", "CON-1301", {"AccountId": "abc"}, "MALFORMED_ID", ["AccountId"], "AccountId"),
    (UPDATE, "Contact", "CON-1301", {"AccountId": "001000000001201AAB"}, "MALFORMED_ID", ["AccountId"], "AccountId"),
    (CREATE, "Account", None, {"Name": "X", "BilingCity": "Y"}, "INVALID_FIELD", ["BilingCity"], "BillingCity"),
    (UPDATE, "Account", "ACC-1201", {"Name": "X", "name": "Y"}, "INVALID_FIELD", ["Name"], "twice"),
    (CREATE, "Task", None, {"Subject": "Call"}, "INVALID_FIELD_FOR_INSERT_UPDATE", ["Subject"], "TaskSubtype"),
    (UPDATE, "Quote", "QUO-1801", {"TotalPrice": 5}, "INVALID_FIELD_FOR_INSERT_UPDATE", ["TotalPrice"], "QuoteLineItem"),
    (UPDATE, "Quote", "QUO-1801", {"OpportunityId": sf("Opportunity", "OPP-1503")}, "INVALID_FIELD_FOR_INSERT_UPDATE",
     ["OpportunityId"], "only when the record is made"),
    (UPDATE, "Quote", "QUO-1801", {"Quote_Date__c": TODAY}, "INVALID_FIELD_FOR_INSERT_UPDATE", ["Quote_Date__c"], "date"),
    (UPDATE, "OpportunityLineItem", "OPP-1501-1", {"Product2Id": PRD(1703)}, "INVALID_FIELD_FOR_INSERT_UPDATE",
     ["Product2Id"], "only when the record is made"),
    (UPDATE, "Account", "ACC-1201", {"Id": sf("Account", "ACC-1202")}, "INVALID_FIELD_FOR_INSERT_UPDATE", ["Id"], "Id"),
    (UPDATE, "Account", "ACC-1201", {"External_Id__c": "ACC-1"}, "INVALID_FIELD_FOR_INSERT_UPDATE", ["External_Id__c"], ""),
    (UPDATE, "Account", "ACC-1201", {"IsDeleted": True}, "INVALID_FIELD_FOR_INSERT_UPDATE", ["IsDeleted"], ""),
    (CREATE, "Account", None, {}, "REQUIRED_FIELD_MISSING", [], "no field"),
    (UPDATE, "Account", "ACC-1201", {}, "REQUIRED_FIELD_MISSING", [], "no field"),
    (CREATE, "Account", None, {"Website": "x.example"}, "REQUIRED_FIELD_MISSING", ["Name"], "Name"),
    (CREATE, "Account", None, {"Name": "  "}, "REQUIRED_FIELD_MISSING", ["Name"], "Name"),
    (CREATE, "Account", None, {"Name": "X", "Website": ""}, "REQUIRED_FIELD_MISSING", ["Website"], "Website"),
    (CREATE, "Task", None, {"TaskSubtype": "Call"}, "REQUIRED_FIELD_MISSING", ["WhatId"], "WhatId"),
    (CREATE, "Event", None, {"ActivityDate": TODAY}, "REQUIRED_FIELD_MISSING", ["WhatId"], "WhatId"),
    (CREATE, "Quote", None, {"Status": "draft"}, "REQUIRED_FIELD_MISSING", ["OpportunityId", "ExpirationDate"], "ExpirationDate"),
    (UPDATE, "Lead", "LD-1406", {"NumberOfEmployees": "many"}, "INVALID_TYPE_ON_FIELD_IN_RECORD", ["NumberOfEmployees"], "number"),
    (UPDATE, "Lead", "LD-1406", {"NumberOfEmployees": 20.5}, "INVALID_TYPE_ON_FIELD_IN_RECORD", ["NumberOfEmployees"], "whole"),
    (UPDATE, "Lead", "LD-1406", {"NumberOfEmployees": True}, "INVALID_TYPE_ON_FIELD_IN_RECORD", ["NumberOfEmployees"], "number"),
    (UPDATE, "Lead", "LD-1406", {"Email": "no address"}, "INVALID_TYPE_ON_FIELD_IN_RECORD", ["Email"], "email"),
    (UPDATE, "Lead", "LD-1406", {"Website": "not given"}, "INVALID_TYPE_ON_FIELD_IN_RECORD", ["Website"], "domain"),
    (UPDATE, "Contact", "CON-1301", {"Signatory__c": "true"}, "INVALID_TYPE_ON_FIELD_IN_RECORD", ["Signatory__c"], "true or false"),
    (UPDATE, "Contact", "CON-1301", {"Title": ["buyer"]}, "INVALID_TYPE_ON_FIELD_IN_RECORD", ["Title"], "text"),
    (UPDATE, "Contact", "CON-1301", {"AccountId": 7}, "INVALID_TYPE_ON_FIELD_IN_RECORD", ["AccountId"], "an id"),
    (UPDATE, "Opportunity", "OPP-1503", {"CloseDate": "2027-02-30"}, "INVALID_TYPE_ON_FIELD_IN_RECORD", ["CloseDate"], "date"),
    (UPDATE, "Opportunity", "OPP-1503", {"CloseDate": "2027-02-20T10:00:00Z"}, "INVALID_TYPE_ON_FIELD_IN_RECORD",
     ["CloseDate"], "YYYY-MM-DD"),
    (UPDATE, "Opportunity", "OPP-1503", {"StageName": "Closed Won"}, "INVALID_OR_NULL_FOR_RESTRICTED_PICKLIST",
     ["StageName"], "closed won"),
    (UPDATE, "Contact", "CON-1301", {"AccountId": "001000000009999"}, "INVALID_CROSS_REFERENCE_KEY", ["AccountId"], "no record"),
    (UPDATE, "Contact", "CON-1301", {"AccountId": sf("Opportunity", "OPP-1503")}, HELD, ["AccountId"], "Account"),
    (UPDATE, "Account", "ACC-1201", {"Name": None}, HELD, ["Name"], "Name"),
    (UPDATE, "Account", "ACC-1201", {"Website": ""}, HELD, ["Website"], "Website"),
    (UPDATE, "Opportunity", "OPP-1503", {"NextStep": "call"}, HELD, ["NextStep", "Next_Step_Date__c"], "date"),
    (UPDATE, "Opportunity", "OPP-1561", {"ForecastCategoryName": "commit"}, HELD, ["ForecastCategoryName"], "closed"),
    (UPDATE, "Event", "CAL-4412", {"OwnerId": EMP(3351)}, HELD, ["OwnerId"], "CAL-4412"),
    (UPDATE, "Account", "ACC-1206", {"ParentId": sf("Account", "ACC-1206")}, HELD, ["ParentId"], "circle"),
    (UPDATE, "Account", "ACC-1201", {"Name": "x" * 256}, "STRING_TOO_LONG", ["Name"], "255"),
    (UPDATE, "Note", "MTN-2801", {"Body": "x" * 32001}, "STRING_TOO_LONG", ["Body"], "32000"),
    (UPDATE, "OpportunityLineItem", "OPP-1501-1", {"Quantity": -1}, "NUMBER_OUTSIDE_VALID_RANGE", ["Quantity"], "-1"),
    (UPDATE, "Opportunity", "OPP-1502", {"Amount": 1_000_000_001}, "NUMBER_OUTSIDE_VALID_RANGE", ["Amount"], "1,000,000,000"),
    (UPDATE, "Opportunity", "OPP-1502", {"Amount": 10 ** 400}, "NUMBER_OUTSIDE_VALID_RANGE", ["Amount"], "1,000,000,000"),
    (CREATE, "Account", None, {"Name": "X", "Website": "https://kettleby-homes.example"}, "DUPLICATES_DETECTED", ["Website"], "ACC-1231"),
    (UPDATE, "Opportunity", "OPP-1503", {"StageName": "qualify"}, RULE, ["StageName"], "RC-4"),
    (DELETE, "Account", "ACC-1231", None, "DELETE_FAILED", [], "OPP-1501"),
    (DELETE, "Event", "CAL-4412", None, "INSUFFICIENT_ACCESS_OR_READONLY", [], "calendar"),
]


@pytest.mark.parametrize("tool, name, key, body, code, fields, words", CODES)
def test_each_error_code(client, store, tool, name, key, body, code, fields, words):
    error = refused(client, store, tool, name, key, body)
    assert (error["errorCode"], error.get("fields")) == (code, fields), error
    assert words in error["message"]


@pytest.mark.parametrize("name", READ_ONLY)
def test_objects_that_cannot_be_written(client, store, name):
    text = raw(client, "soqlQuery", {"query": f"SELECT Id FROM {name} LIMIT 1"})["result"]["content"][0]["text"]
    rid = json.loads(text)["records"][0]["Id"]
    for tool, key, body in ((CREATE, None, {"Name": "X"}), (UPDATE, rid, {"Name": "X"}), (DELETE, rid, None)):
        error = refused(client, store, tool, name, key, body)
        assert (error["errorCode"], error["fields"]) == ("INSUFFICIENT_ACCESS_OR_READONLY", [])


def test_every_field_that_cannot_be_written_is_refused(client, store):
    for name in [*NEW, "OpportunityLineItem", "QuoteLineItem"]:
        shape = json.loads(raw(client, "getObjectSchema", {"object-name": name})["result"]["content"][0]["text"])
        rid = json.loads(raw(client, "soqlQuery", {"query": f"SELECT Id FROM {name} LIMIT 1"})["result"]["content"][0][
            "text"])["records"][0]["Id"]
        for field in shape["fields"]:
            if not field["updateable"]:
                error = refused(client, store, UPDATE, name, rid, {field["name"].upper(): "x"})
                assert (error["errorCode"], error["fields"]) == ("INVALID_FIELD_FOR_INSERT_UPDATE", [field["name"]])


def test_arguments_the_tool_does_not_have_or_lacks_are_refused(client, store):
    held = copy.deepcopy(store.data)
    for tool, args in ((CREATE, {"sobject-name": "Account"}), (UPDATE, {"sobject-name": "Account", "body": {"Name": "X"}}),
                       (CREATE, {"sobject-name": "Account", "body": {"Name": "X"}, "extra": 1}),
                       (CREATE, {"sobject-name": "Account", "body": ["Name"]}), (DELETE, {"id": sf("Account", "ACC-1201")})):
        assert raw(client, tool, args)["result"]["isError"] is True
    assert store.data == held


# ------------------------------------------------------------------ update
WRITES = [  # an object, a record of the starting data, and a value for each of its fields that nothing stands against
    ("Account", "ACC-1202", {"Name": "Pellworth Group", "Website": "pellworth-group.example", "BillingCity": "Tallowby",
                             "BillingCountry": "Ostrenia", "ParentId": sf("Account", "ACC-1204"),
                             "Registration_Number__c": "MR-900001", "Territory__c": None, "Partner__c": None}),
    ("Contact", "CON-1301", {"FirstName": "Anna Maria", "LastName": "Kestle", "Title": "buyer", "Signatory__c": True}),
    ("Lead", "LD-1406", {"Company": "Tarrant", "Title": "boss", "City": "Vessa", "Country": "Calvaro", "Industry": "retail",
                         "NumberOfEmployees": 12, "LeadSource": "call", "Source_Reference__c": "a call",
                         "Description": "wants rails", "Kind__c": "services only", "Timing_Date__c": "2027-03-01"}),
    ("Opportunity", "OPP-1503", {"Name": "Renamed", "ForecastCategoryName": "best case", "LeadSource": "referral",
                                 "NextStep": "a call", "Next_Step_Date__c": "2026-12-01", "Term_Years__c": 3,
                                 "Delivery_Days__c": 14}),
    ("Quote", "QUO-1801", {"Rebate__c": "2% at the year's end", "Payment_Terms__c": "net 14", "ExpirationDate": "2026-12-10"}),
    ("QuoteLineItem", "QUO-1801-1", {"Quantity": 7, "UnitPrice": 61.5, "Note__c": "agreed by telephone"}),
    ("OpportunityLineItem", "OPP-1503-1", {"Quantity": 2.5, "UnitPrice": 10}),
    ("Task", None, {"TaskSubtype": "Email", "ActivityDate": "2026-11-20", "OwnerId": EMP(3352)}),
    ("Event", "CAL-4412", {"ActivityDate": "2026-12-01", "WhatId": sf("Opportunity", "OPP-1503")}),
    ("Note", "MTN-2801", {"Body": "Rewritten.", "OwnerId": EMP(3352)}),
    ("Case", "CASE-4601", {"Subject": "renamed"}),
    ("Order", "BKO-2401", {"EffectiveDate": "2026-10-01", "TotalAmount": 12.5, "Description": "renamed", "OwnerId": EMP(3351)}),
]


@pytest.mark.parametrize("name, key, body", WRITES)
def test_update_reads_back_as_written_and_touches_nothing_else(client, store, name, key, body):
    if key is None:
        key = create(client, "Task", TaskSubtype="Call", WhatId=sf("Account", "ACC-1251"))
    held = copy.deepcopy(store.data)
    assert update(client, name, key, **body) == key
    assert read(client, name, key, *body) == body
    parent = key.rpartition("-")[0] if key.count("-") == 2 else key
    changed = {(s, k) for s in held for k in held[s] if isinstance(held[s], dict) and store.data[s].get(k) != held[s][k]}
    assert {k for _, k in changed} == {parent}
    (record_set, _), = changed
    assert set(held[record_set][parent]) <= set(store.data[record_set][parent])
    assert parent in client.get("/admin/changes", headers=H).json()["record_sets"][record_set]["changed" if name != "Task" else "added"]
    every_read_answers(client, store, account_id=store.data[record_set][parent].get("account_id") or "ACC-1202",
                       opportunity_id="OPP-1503", quote_id="QUO-1801", lead_id="LD-1406")
    client.post("/admin/reset/sales", headers=H)
    assert store.data[record_set] == {k: v for k, v in held[record_set].items() if name != "Task" or k != key}


def keys_of(client, query):
    records = json.loads(raw(client, "soqlQuery", {"query": query})["result"]["content"][0]["text"])["records"]
    return [r["External_Id__c"] for r in records]


@pytest.mark.parametrize("name", ["Contact", "Lead"])
def test_a_last_name_of_several_words(client, store, name):
    """R2: it is read, filtered, sorted and searched whole, and the company's own reads show the whole name."""
    def check(whole, first, last):
        person = store.data[NEW[name][0]][key]
        person = person["contact"] if name == "Lead" else person
        assert person["name"] == whole and person.get("last_name") == (last if " " in last else None)
        assert read(client, name, key, "Name", "FirstName", "LastName") == {
            "Name": whole, "FirstName": first, "LastName": last}
        start = f"SELECT External_Id__c FROM {name} WHERE "
        assert key in keys_of(client, f"{start}LastName = '{last}'")
        assert key in keys_of(client, start + (f"FirstName = '{first}'" if first else "FirstName = null"))
        if " " in last:
            assert key not in keys_of(client, f"{start}LastName = '{last.split()[-1]}'")
        for field, value in (("LastName", last), ("FirstName", first)):
            query = f"SELECT {field} FROM {name} WHERE {field} != null ORDER BY {field}"
            answer = json.loads(raw(client, "soqlQuery", {"query": query})["result"]["content"][0]["text"])
            order = [r[field] for r in answer["records"]]
            assert order == sorted(order, key=str.lower) and (value is None or value in order)
        search = f"FIND {{{last}}} IN NAME FIELDS RETURNING {name}(External_Id__c WHERE LastName = '{last}')"
        hits = json.loads(raw(client, "find", {"search": search})["result"]["content"][0]["text"])
        assert key in [r["External_Id__c"] for r in hits["searchRecords"]]
        if name == "Contact":
            assert f"{whole} ({key})" in client.get("/sales/accounts/ACC-1251/plan", headers=H).text
            assert whole in client.get(f"/sales/proposal-deals/{deal}", headers=H).text
            assert whole in client.get(f"/sales/opportunities/{deal}/proposal-records", headers=H).text
            every_read_answers(client, store, account_id="ACC-1251", opportunity_id=deal)
        else:
            assert listed(client, "leads", key)["contact"]["name"] == whole
            every_read_answers(client, store, lead_id=key)

    body = {**made(client)[name], "FirstName": "Anna", "LastName": "van Dyke"}
    key = create(client, name, **body)
    if name == "Contact":
        deal = create(client, "Opportunity", **{**made(client)["Opportunity"], "ContactId": sf("Contact", key)})
    check("Anna van Dyke", "Anna", "van Dyke")
    for written, whole, first, last in (
            ({"FirstName": "Bea Maria"}, "Bea Maria van Dyke", "Bea Maria", "van Dyke"),
            ({"LastName": "de la Cruz"}, "Bea Maria de la Cruz", "Bea Maria", "de la Cruz"),
            ({"FirstName": None}, "de la Cruz", None, "de la Cruz"),
            ({"LastName": "Orrin"}, "Orrin", None, "Orrin"),
            ({"FirstName": "Anna Maria"}, "Anna Maria Orrin", "Anna Maria", "Orrin"),
            ({"FirstName": "Jan", "LastName": "von der Berg"}, "Jan von der Berg", "Jan", "von der Berg")):
        update(client, name, key, **written)
        check(whole, first, last)
    refused(client, store, UPDATE, name, key, {"LastName": None})
    refused(client, store, UPDATE, name, key, {"FirstName": "Kim", "LastName": "of Two", "Title": 7})
    rec = store.data[NEW[name][0]][key]
    person = rec["contact"] if name == "Lead" else rec
    person["name"] = "Jan Kestle"  # the company's own system renames the person
    assert read(client, name, key, "FirstName", "LastName") == {"FirstName": "Jan", "LastName": "Kestle"}
    assert keys_of(client, f"SELECT External_Id__c FROM {name} WHERE LastName = 'von der Berg'") == []
    update(client, name, key, Title="buyer")
    check("Jan Kestle", "Jan", "Kestle")


def test_the_two_dates_of_an_order(client, store):
    """R3: the day an order was booked never moves; the start date of the product is kept beside it."""
    def dates(key):
        row = read(client, "Order", key, "EffectiveDate", "CreatedDate")
        return row["EffectiveDate"], row["CreatedDate"][:10]

    def found(where):
        return keys_of(client, f"SELECT External_Id__c FROM Order WHERE {where}")

    body = made(client)["Order"]
    plain_one, early, ahead = (create(client, "Order", **body, **more) for more in (
        {}, {"EffectiveDate": "2026-10-01"}, {"EffectiveDate": "2027-03-01"}))
    d = store.data["sl_booked_orders"]
    assert [dates(k) for k in (plain_one, early, ahead)] == [(TODAY, TODAY), ("2026-10-01", TODAY), ("2027-03-01", TODAY)]
    assert "starts_on" not in d[plain_one] and {d[k]["booked_on"] for k in (plain_one, early, ahead)} == {TODAY}
    assert "starts_on" not in d[create(client, "Order", **body, EffectiveDate=None)]
    booked = d["BKO-2401"]["booked_on"]
    for day in ("2026-07-01", "2027-06-30"):
        update(client, "Order", "BKO-2401", EffectiveDate=day)
        assert dates("BKO-2401") == (day, booked) and d["BKO-2401"]["booked_on"] == booked
        assert found(f"EffectiveDate = {day}") == ["BKO-2401"]
        assert "BKO-2401" in found(f"CreatedDate = {booked}T00:00:00Z")
        assert "BKO-2401 on 2 Aug 2026" in client.get("/sales/accounts/ACC-1601/plan", headers=H).text
        assert "booked on 2 Aug 2026" in client.get("/sales/accounts/ACC-1601/proposal-history", headers=H).text
        every_read_answers(client, store, account_id="ACC-1601")
    assert found("CreatedDate > TODAY") == [] and found("EffectiveDate > TODAY") == ["BKO-2401", ahead]
    for body_ in ({"EffectiveDate": "2027-02-30"}, {"CreatedDate": TODAY}, {"EffectiveDate": TODAY, "TotalAmount": -1}):
        refused(client, store, UPDATE, "Order", "BKO-2401", body_)
    update(client, "Order", "BKO-2401", EffectiveDate=None)
    assert dates("BKO-2401") == (booked, booked) and "starts_on" not in d["BKO-2401"]
    every_read_answers(client, store, account_id="ACC-1251")


def test_a_stage_move_completes_the_history_and_dates_the_change(client, store):
    assert read(client, "Opportunity", "OPP-1601", "LastStageChangeDate") == {"LastStageChangeDate": None}
    contact = create(client, "Contact", LastName="Vey", AccountId=sf("Account", store.data["sl_opportunities"]["OPP-1601"][
        "account_id"]))
    update(client, "Opportunity", "OPP-1601", StageName="closed lost", Close_Reason__c="timing",
           ContactId=sf("Contact", contact))
    assert read(client, "Opportunity", "OPP-1601", "LastStageChangeDate")["LastStageChangeDate"].startswith(TODAY)
    every_read_answers(client, store, opportunity_id="OPP-1601")


def test_a_field_that_cannot_be_emptied_says_so(client, store):
    """R6: the flag says nillable, since a new record may do without the field; the help says the rest."""
    records = {"Account": "ACC-1201", "Task": "ACT-9001", "Event": "ACT-9002", "Note": "MTN-2801", "Order": "BKO-2401"}
    create(client, "Task", **made(client)["Task"])
    create(client, "Event", **made(client)["Event"])
    for name, fields in ALWAYS_HELD.items():
        shape = json.loads(raw(client, "getObjectSchema", {"object-name": name})["result"]["content"][0]["text"])
        said = {f["name"]: f for f in shape["fields"]}
        for field in fields:
            assert said[field]["nillable"] is True
            assert "left out of a new record, but it cannot be given as null" in said[field]["inlineHelpText"]
            assert refused(client, store, UPDATE, name, records[name], {field: None})["fields"] == [field]
            assert refused(client, store, CREATE, name, body={**made(client)[name], field: None})["fields"] == [field]


def test_a_planned_kind_needs_a_date_ahead(client, store):
    """R7: the word is refused where the date does not carry it; without the word the date decides, as before."""
    at, both = {"WhatId": sf("Account", "ACC-1251")}, ["Kind__c", "ActivityDate"]
    visit = create(client, "Event", **at, Kind__c="site visit, planned", ActivityDate=WEEK_ON)
    assert store.data["sl_activities"][visit]["kind"] == "site visit, planned"
    held = create(client, "Event", **at, Kind__c="meeting", ActivityDate="2026-11-20")
    for tool, key, body in ((CREATE, None, {**at, "Kind__c": "site visit, planned", "ActivityDate": TODAY}),
                            (CREATE, None, {**at, "Kind__c": "meeting, planned"}),
                            (UPDATE, held, {"Kind__c": "meeting, planned"}),
                            (UPDATE, visit, {"Kind__c": "site visit, planned", "ActivityDate": "2026-11-20"}),
                            (UPDATE, visit, {"Kind__c": "site visit, planned", "ActivityDate": None})):
        error = refused(client, store, tool, "Event", key, body)
        assert (error["errorCode"], error["fields"]) == (HELD, both) and "after 2026-11-30" in error["message"]
    update(client, "Event", held, Kind__c="meeting, planned", ActivityDate=WEEK_ON)
    assert store.data["sl_activities"][held]["kind"] == "meeting, planned"
    update(client, "Event", visit, Kind__c="site visit, planned")  # the date it holds is ahead
    update(client, "Event", visit, Kind__c="meeting")  # no word, dated ahead: the word is added
    assert store.data["sl_activities"][visit]["kind"] == "meeting, planned"
    update(client, "Event", visit, ActivityDate=TODAY)
    assert store.data["sl_activities"][visit]["kind"] == "meeting"
    every_read_answers(client, store, account_id="ACC-1251")


def test_a_long_text_of_the_caller_is_cut_in_a_refusal(client, store):
    """S5: a refusal stays a sentence, whatever was sent."""
    long = "Zq" * 20_000
    for name, key, body in (
            ("Account", "ACC-1201", {long: 1}), ("Lead", "LD-1406", {"NumberOfEmployees": long}),
            ("Lead", "LD-1406", {"Email": f"{long[:200]}"}), ("Account", "ACC-1201", {"Website": long[:250]}),
            ("Contact", "CON-1301", {"AccountId": long}), ("Opportunity", "OPP-1503", {"StageName": long}),
            ("Opportunity", "OPP-1503", {"CloseDate": long}), ("Quote", "QUO-1801", {"Payment_Terms__c": long[:250]}),
            ("Lead", "LD-1406", {"Status": "sales-ready", "Country": long[:250]})):  # in the company's own sentence
        error = refused(client, store, UPDATE, name, key, body)
        assert "characters in all" in error["message"] and long[:81] not in error["message"], error["message"][:300]
        assert len(json.dumps(error)) < 1000
    error = refused(client, store, UPDATE, "Account", "ACC-1201", {long: 1})
    assert error["errorCode"] == "INVALID_FIELD" and error["fields"] == [f"{long[:80]}... (40,000 characters in all)"]
    # The company's own sentence changes what was sent: a capital first letter, the domain of an address alone.
    domain = "a" + "b" * 210 + ".example"
    for body, cut in (({"Industry": "z" * 250}, "... (250 characters in all) is not"),
                      ({"Email": f"a@{domain}"}, "... (219 characters in all), not"),
                      ({"Website": f"https://{domain}"}, "... (219 characters in all).")):
        error = refused(client, store, UPDATE, "Lead", "LD-1411", body)
        assert cut in error["message"] and not re.search(r"\S{100}", error["message"]), error["message"]
        assert not re.search(r"\S{100}", last_call(client)["reason"])
    error = refused(client, store, UPDATE_RELATED, "Opportunity", "OPP-1503", {"Status": "sent"}, " " * 5000 + "Quotes")
    assert error["errorCode"] == "NOT_FOUND" and len(error["message"]) < 300


def test_names_and_objects_are_read_without_regard_to_case(client, store):
    applied(client, UPDATE, "account", sf("Account", "ACC-1201")[:15], {"NAME": "Pellworth Homes"})
    assert listed(client, "accounts", "ACC-1201")["name"] == "Pellworth Homes"
    assert store.data["sl_contacts"]["CON-1301"]["account_id"] == "ACC-1201"
    assert related(client, "Contact", "CON-1301", "Account")[0]["Name"] == "Pellworth Homes"


def test_null_empties_a_field(client, store):
    update(client, "Account", "ACC-1201", BillingCity=None, Registration_Number__c=None, OwnerId=None)
    rec = store.data["sl_accounts"]["ACC-1201"]
    assert (rec["town"], rec["registration_number"], rec["owner_id"]) == ("", None, None)
    assert read(client, "Account", "ACC-1201", "BillingCity", "OwnerId") == {"BillingCity": None, "OwnerId": None}
    update(client, "Lead", "LD-1406", Industry=None, NumberOfEmployees=None, Email=None, Website=None, Country="")
    rec = store.data["sl_leads"]["LD-1406"]
    assert (rec["industry"], rec["employees"], rec["contact"]["email"], rec["web_domain"], rec["country"]) == (
        "not given", 0, "", "not given", "not given")
    assert lead_check(store.data, rec, TODAY)["rows"]
    assert not any(a.get("web_domain") == "not given" for a in store.data["sl_accounts"].values())
    every_read_answers(client, store, lead_id="LD-1406", account_id="ACC-1201")


def test_a_case_is_closed_and_opened_again_with_both_keys(client, store):
    short = next(k for k, c in store.data["sl_support_cases"].items() if "closed_by" not in c)  # a trap of the seed
    for status, on, by in (("closed", TODAY, DEFAULT_USER), ("open", None, None)):
        update(client, "Case", short, Status=status)
        rec = store.data["sl_support_cases"][short]
        assert (rec["state"], rec["closed_on"], rec["closed_by"]) == (status, on, by)
        every_read_answers(client, store, account_id=rec["account_id"])


def test_the_closing_of_a_case_by_the_owner_of_the_account_stays_visible(client, store):
    case = create(client, "Case", AccountId=sf("Account", new_account(client)), Subject="a leak")
    update(client, "Case", case, Status="closed")  # AN-6 is a control point: applied, and the company's check shows it
    assert standing(account_plan, store, "sl_accounts", "ACC-9001", "AN-6") == ["control point"]


def test_the_owner_of_an_account_leaves_a_trace(client, store):
    assert "owner_history" not in store.data["sl_accounts"]["ACC-1201"]
    update(client, "Account", "ACC-1201", OwnerId=None)
    update(client, "Account", "ACC-1201", OwnerId=EMP(3351))
    update(client, "Account", "ACC-1201", OwnerId=EMP(3351))
    assert store.data["sl_accounts"]["ACC-1201"]["owner_history"] == [
        {"from": "EMP-3351", "to": None, "changed_on": TODAY, "changed_by": DEFAULT_USER},
        {"from": None, "to": "EMP-3351", "changed_on": TODAY, "changed_by": DEFAULT_USER}]


def test_a_third_later_close_date_is_applied_and_seen(client, store):
    for day in ("2027-02-01", "2027-03-01", "2027-04-01"):
        assert standing(record_check, store, "sl_opportunities", "OPP-1504", "RC-7") == ["nothing found"]
        update(client, "Opportunity", "OPP-1504", CloseDate=day)
    assert standing(record_check, store, "sl_opportunities", "OPP-1504", "RC-7") == ["control point"]
    history = store.data["sl_opportunities"]["OPP-1504"]["close_date_history"]
    assert history[0] == {"changed_on": TODAY, "from": "2026-12-20", "to": "2027-02-01", "changed_by": DEFAULT_USER}
    assert history[2]["from"] == history[1]["to"]
    update(client, "Opportunity", "OPP-1504", CloseDate="2027-04-01")
    assert len(store.data["sl_opportunities"]["OPP-1504"]["close_date_history"]) == 3


def test_an_activity_is_recorded_today_whatever_its_own_date(client, store):
    late = create(client, "Task", TaskSubtype="Call", WhatId=sf("Opportunity", "OPP-1503"), ActivityDate="2026-11-02")
    rec = store.data["sl_activities"][late]
    assert (rec["dated"], rec["recorded_at"], rec["kind"]) == ("2026-11-02", f"{TODAY}T00:00", "call")
    assert (rec["opportunity_id"], rec["account_id"]) == ("OPP-1503", "ACC-1238")
    visit = create(client, "Event", Kind__c="site visit", WhatId=sf("Account", "ACC-1251"), ActivityDate=WEEK_ON)
    assert store.data["sl_activities"][visit]["kind"] == "site visit, planned"
    update(client, "Event", visit, ActivityDate=TODAY)
    assert store.data["sl_activities"][visit]["kind"] == "site visit"


# ------------------------------------------------------------------ the rules on leads
def test_slp_3_a_lead_says_where_it_came_from(client, store):
    error = breaks(client, store, "SLP-3", CREATE, "Lead", LastName="Vane", Company="Vane Works")
    assert error["fields"] == ["LeadSource", "Source_Reference__c"]
    assert breaks(client, store, "SLP-3", CREATE, "Lead", LastName="V", Company="V", LeadSource="call",
                  Source_Reference__c="Not given")["fields"] == ["Source_Reference__c"]
    assert breaks(client, store, "SLP-3", UPDATE, "Lead", "LD-1406", LeadSource=None)["fields"] == ["LeadSource"]
    update(client, "Lead", "LD-1406", LeadSource="call")


@pytest.mark.parametrize("rule, field, value", [
    ("QL-2", "Country", "Farland"), ("QL-3", "NumberOfEmployees", 19), ("QL-4", "Industry", "retail"),
    ("QL-5", "Consent_Given__c", False), ("QL-6", "Email", "orla@mailbox.example"), ("QL-6", "Website", "other.example"),
    ("QL-9", None, None)])
def test_a_lead_becomes_sales_ready_only_when_the_rules_are_met(client, store, rule, field, value):
    body = {**READY_LEAD, "Status": "sales-ready"}
    if rule == "QL-9":  # country, size and industry alone are 60 points
        del body["Budget_Stated__c"]
        fault = ["Country", "NumberOfEmployees", "Industry", "Budget_Stated__c", "Timing_Date__c"]
    else:
        body[field] = value
        fault = [field]
    if field == "Consent_Given__c":
        del body["Consent_Date__c"], body["Consent_Where__c"]
    if rule in ("QL-2", "QL-3", "QL-4"):
        body["Timing_Date__c"] = "2027-01-15"  # so that the score stays at 80 and the one rule stands alone
    error = breaks(client, store, rule, CREATE, "Lead", **body)
    assert error["message"].startswith(f"{rule}: ") and set(fault) <= set(error["fields"])
    new = create(client, "Lead", **{**body, "Status": "new"})  # as a new lead it is held
    breaks(client, store, rule, UPDATE, "Lead", new, Status="sales-ready")
    ready = create(client, "Lead", **{**READY_LEAD, "Website": "vane.example", "Email": "o@vane.example",
                                      "Timing_Date__c": "2027-01-15", "Status": "sales-ready"})
    change = {"Budget_Stated__c": None, "Timing_Date__c": None} if rule == "QL-9" else {field: value}
    breaks(client, store, rule, UPDATE, "Lead", ready, **change)  # and a sales-ready lead stays so
    assert store.data["sl_leads"][ready]["state"] == "sales-ready"


def test_a_lead_made_sales_ready_says_who_qualified_it(client, store):
    update(client, "Lead", "LD-1401", Status="sales-ready")
    rec = store.data["sl_leads"]["LD-1401"]
    assert (rec["state"], rec["qualified_by"], rec["qualified_at"]) == ("sales-ready", DEFAULT_USER, f"{TODAY}T00:00")
    other = create(client, "Lead", **READY_LEAD, Status="sales-ready", Qualified_By__c=EMP(3354))
    assert store.data["sl_leads"][other]["qualified_by"] == "EMP-3354"
    update(client, "Lead", "LD-1404", Status="sales-ready")  # its two records disagree on the size: not refused
    assert {"disagree"} == set(standing(lead_check, store, "sl_leads", "LD-1404", "QL-3"))
    update(client, "Lead", "LD-1401", Status="new")
    rec = store.data["sl_leads"]["LD-1401"]
    assert (rec["state"], rec["qualified_by"], rec["qualified_at"]) == ("new", None, None)
    every_read_answers(client, store, lead_id=other)


def test_ql_5_the_consent_of_a_lead_with_an_owner_stays(client, store):
    assert breaks(client, store, "QL-5", UPDATE, "Lead", "LD-1002", Consent_Given__c=False)["fields"] == ["Consent_Given__c"]
    breaks(client, store, "QL-5", UPDATE, "Lead", "LD-1002", Consent_Given__c=False, OwnerId=None)
    update(client, "Lead", "LD-1401", Consent_Given__c=False)  # a new lead may lose it
    assert store.data["sl_leads"]["LD-1401"]["consent"] is None


def test_rt_8_and_slp_6_owner_and_state_go_together(client, store):
    breaks(client, store, "RT-8, SLP-6", UPDATE, "Lead", "LD-1406", OwnerId=EMP(3351))
    breaks(client, store, "RT-8, SLP-6", UPDATE, "Lead", "LD-1406", Status="with owner")
    breaks(client, store, "RT-8, SLP-6", CREATE, "Lead", **READY_LEAD, OwnerId=EMP(3351))
    assert breaks(client, store, "SLP-6", UPDATE, "Lead", "LD-1411", Status="with owner")["fields"] == ["OwnerId"]
    breaks(client, store, "SLP-6", UPDATE, "Lead", "LD-1003", Status="new")
    breaks(client, store, "SLP-6", UPDATE, "Lead", "LD-1003", Status="sales-ready")
    update(client, "Lead", "LD-1411", OwnerId=EMP(3351))
    assert (store.data["sl_leads"]["LD-1411"]["state"], listed(client, "leads", "LD-1411")["owner_id"]) == ("with owner", "EMP-3351")
    update(client, "Lead", "LD-1411", OwnerId=None)
    rec = store.data["sl_leads"]["LD-1411"]
    assert (rec["state"], rec["owner_id"]) == ("sales-ready", None) and rec["qualified_by"]
    update(client, "Lead", "LD-1411", OwnerId=EMP(3351), Status="with owner")
    both = create(client, "Lead", **{**READY_LEAD, "City": "Ferry Row"}, Status="sales-ready", OwnerId=EMP(3353))
    assert store.data["sl_leads"][both]["state"] == "with owner"
    every_read_answers(client, store, lead_id="LD-1411")


def test_rt_1_rt_2_the_owner_is_one_the_routing_names(client, store):
    error = breaks(client, store, "RT-1, RT-2", UPDATE, "Lead", "LD-1411", OwnerId=EMP(3353))
    assert "EMP-3351" in error["message"] and error["fields"] == ["OwnerId"]
    breaks(client, store, "RT-1, RT-2", UPDATE, "Lead", "LD-1412", OwnerId=EMP(3353))  # 500 employees: key accounts
    update(client, "Lead", "LD-1414", OwnerId=EMP(3353))  # one of its two records names this owner's region
    update(client, "Lead", "LD-1415", OwnerId=EMP(3353))  # services only: the rules are silent
    update(client, "Lead", "LD-1411", City="Nowhere")
    update(client, "Lead", "LD-1411", OwnerId=EMP(3353))  # a town of no territory: the rules name no one


def test_rt_3_the_owner_of_the_account_takes_the_lead(client, store):
    new_account(client, "Fernleigh", Website="fernleigh-joinery.example", OwnerId=EMP(3353))
    error = breaks(client, store, "RT-3, QL-8", UPDATE, "Lead", "LD-1411", OwnerId=EMP(3351))
    assert "EMP-3353" in error["message"]
    update(client, "Lead", "LD-1411", OwnerId=EMP(3353))


def test_rt_4_an_owner_holds_at_most_25_open_leads(client, store):
    assert (open_leads(store.data, "EMP-3040"), open_leads(store.data, "EMP-3351")) == (25, 24)
    breaks(client, store, "RT-4", UPDATE, "Lead", "LD-1412", OwnerId=EMP(3040))
    update(client, "Lead", "LD-1411", OwnerId=EMP(3351))  # the 25th
    assert breaks(client, store, "RT-4", UPDATE, "Lead", "LD-1414", OwnerId=EMP(3351))["fields"] == ["OwnerId"]


# ------------------------------------------------------------------ the rules on accounts
def test_du_2_a_company_is_held_once(client, store):
    kept = store.data["sl_accounts"]["ACC-1231"]
    site, number = {"Website": f"https://WWW.{kept['web_domain']}/x"}, {"Registration_Number__c": kept["registration_number"]}
    for tool, key, body, fields in ((CREATE, None, {"Name": "Other", **site}, ["Website"]),
                                    (CREATE, None, {"Name": "Other", **number}, ["Registration_Number__c"]),
                                    (UPDATE, "ACC-1202", number, ["Registration_Number__c"]),
                                    (UPDATE, "ACC-1202", {**site, **number}, ["Website", "Registration_Number__c"])):
        error = breaks(client, store, "DU-2", tool, "Account", key, **body)
        assert "ACC-1231" in error["message"] and error["fields"] == fields
    same = new_account(client, kept["name"])  # the same name alone is a possible duplicate (DU-3): applied
    assert "DU-3" in client.get(f"/sales/accounts/{same}/check", headers=H).text
    store.data["sl_accounts"]["ACC-1231"]["state"] = "merged"
    new_account(client, "Other", Website=kept["web_domain"])


def test_du_2_stands_only_against_what_the_company_calls_a_duplicate(client, store):
    kept = store.data["sl_accounts"]["ACC-1231"]
    parent = store.data["sl_accounts"]["ACC-1206"]["parent_id"]
    shared = store.data["sl_accounts"][parent]["web_domain"]

    def said(key):
        return {r["rule"] for r in duplicate_check(store.data, store.data["sl_accounts"][key], TODAY)["rows"]}

    # The registration numbers differ (DU-7): on create, and on update.
    other = new_account(client, "Other", Website=kept["web_domain"], Registration_Number__c="MR-900002")
    update(client, "Account", "ACC-1202", Website=kept["web_domain"])
    # A parent and its subsidiary (DU-9): a new one, with and without a number, and one that writes what it holds.
    child = new_account(client, "Linthorpe North", Website=shared, ParentId=sf("Account", parent),
                        Registration_Number__c="MR-900003")
    assert store.data["sl_accounts"]["ACC-1206"]["web_domain"] == shared
    update(client, "Account", "ACC-1206", Website=shared)
    assert "DU-7" in said(other) and "DU-9" in said(child) and "DU-9" in said("ACC-1206")
    assert not any("DU-2" in said(key) for key in (other, child, "ACC-1206", "ACC-1202"))
    for account in (other, child, "ACC-1206", "ACC-1202"):
        every_read_answers(client, store, account_id=account)
    # A true duplicate stays refused: the same domain and no number of its own, or the same number as well.
    assert "ACC-1231" in breaks(client, store, "DU-2", CREATE, "Account", Name="Third", Website=kept["web_domain"])["message"]
    breaks(client, store, "DU-2", UPDATE, "Account", other, Registration_Number__c=kept["registration_number"])
    # An old duplicate of the starting data takes a plain change, and no writing of the fault.
    assert "DU-2" in said("ACC-1204")
    update(client, "Account", "ACC-1204", BillingCity="Vessa")
    breaks(client, store, "DU-2", UPDATE, "Account", "ACC-1204", Website=store.data["sl_accounts"]["ACC-1204"]["web_domain"])


def test_du_2_what_keeps_two_accounts_apart_is_not_taken_away(client, store):
    """A duplicate cannot be made in two calls: first an account that DU-7 or DU-9 keeps apart, then that taken away."""
    kept = store.data["sl_accounts"]["ACC-1231"]

    def duplicate(key):
        rows = duplicate_check(store.data, store.data["sl_accounts"][key], TODAY)["rows"]
        return any(r["rule"] == "DU-2" and r["standing"] == "duplicate" for r in rows)

    other = new_account(client, "Other", Website=kept["web_domain"], Registration_Number__c="MR-900002")  # DU-7
    error = breaks(client, store, "DU-2", UPDATE, "Account", other, Registration_Number__c=None)
    assert "ACC-1231" in error["message"] and "web domain" in error["message"]
    assert error["fields"] == ["Registration_Number__c"]
    update(client, "Account", other, Registration_Number__c="MR-900004")  # another number keeps them apart as well
    update(client, "Account", other, BillingCity="Vessa")
    assert not duplicate(other) and store.data["sl_accounts"][other]["registration_number"] == "MR-900004"
    store.reset()
    child = new_account(client, "Kettleby North", Website=kept["web_domain"], ParentId=sf("Account", "ACC-1231"))  # DU-9
    assert not duplicate(child)
    for parent in (None, sf("Account", "ACC-1202")):  # no parent, and a parent that is not the one with the same domain
        error = breaks(client, store, "DU-2", UPDATE, "Account", child, ParentId=parent)
        assert "ACC-1231" in error["message"] and error["fields"] == ["ParentId"]
    assert store.data["sl_accounts"][child]["parent_id"] == "ACC-1231"
    update(client, "Account", child, ParentId=None, Registration_Number__c="MR-900005")  # one call that keeps them apart
    assert not duplicate(child)
    # A parent can go where nothing else is shared, and an old duplicate of the starting data takes a parent.
    assert store.data["sl_accounts"]["ACC-1206"]["parent_id"]
    update(client, "Account", "ACC-1206", ParentId=None)
    assert not duplicate("ACC-1206") and duplicate("ACC-1204")
    update(client, "Account", "ACC-1204", ParentId=sf("Account", "ACC-1202"))


def test_accounts_without_a_website_do_not_match_each_other_or_a_lead(client, store):
    first, second = new_account(client, "One"), new_account(client, "Two")
    assert store.data["sl_accounts"][first]["web_domain"] is store.data["sl_accounts"][second]["web_domain"] is None
    lead = create(client, "Lead", LastName="V", Company="V", LeadSource="call", Source_Reference__c="a call")
    assert standing(lead_check, store, "sl_leads", lead, "QL-8") == ["nothing found"]


# ------------------------------------------------------------------ the rules on opportunities
def test_rc_1_a_new_deal_holds_what_qualify_needs(client, store):
    body = made(client)["Opportunity"]
    for field in ("ContactId", "LeadSource"):
        error = breaks(client, store, "RC-1", CREATE, "Opportunity", **{k: v for k, v in body.items() if k != field})
        assert error["fields"] == [field]
    assert breaks(client, store, "RC-1", UPDATE, "Opportunity", "OPP-1503", ContactId=None)["fields"] == ["ContactId"]
    assert breaks(client, store, "RC-1", UPDATE, "Opportunity", "OPP-1541", NextStep=None)["fields"][0] == "NextStep"
    assert breaks(client, store, "RC-1", UPDATE, "Opportunity", "OPP-1541", AccountId=sf("Account", "ACC-1201"))["errorCode"] == RULE


def test_rc_1_each_stage_needs_more(client, store):
    deal = new_deal(client)
    assert "product lines" in breaks(client, store, "RC-1", UPDATE, "Opportunity", deal, StageName="propose")["message"]
    new_line(client, deal)
    update(client, "Opportunity", deal, StageName="propose")
    error = breaks(client, store, "RC-1, RC-5", UPDATE, "Opportunity", deal, StageName="negotiate")
    assert "missing: quote sent and next step" in error["message"]
    create(client, "Quote", OpportunityId=sf("Opportunity", deal), ExpirationDate=MONTH_ON)  # a draft is not sent
    assert "quote sent" in breaks(client, store, "RC-1", UPDATE, "Opportunity", deal, StageName="negotiate",
                                  NextStep="call", Next_Step_Date__c=WEEK_ON)["message"]
    update(client, "Quote", "QUO-9001", Status="sent")
    update(client, "Opportunity", deal, StageName="negotiate", NextStep="call", Next_Step_Date__c=TODAY)
    assert "not met" not in [r["standing"] for r in record_check(store.data, store.data["sl_opportunities"][deal], TODAY)["rows"]]


def test_rc_1_what_a_deal_at_negotiate_rests_on_stays(client, store):
    deal, quote = negotiated(client)
    rec = store.data["sl_opportunities"][deal]
    contact = rec["primary_contact_id"]
    assert breaks(client, store, "RC-1", UPDATE, "Contact", contact, Title="buyer")["fields"] == ["Title"]
    assert breaks(client, store, "RC-1", UPDATE, "Contact", contact, AccountId=sf("Account", "ACC-1201"))["fields"] == ["AccountId"]
    assert breaks(client, store, "RC-1", UPDATE, "Quote", quote, Status="draft")["fields"] == ["Status"]
    breaks(client, store, "RC-1", DELETE, "Quote", quote)
    breaks(client, store, "RC-1", DELETE, "OpportunityLineItem", f"{deal}-1")
    second = create(client, "Contact", LastName="Vey", AccountId=sf("Account", rec["account_id"]), Title="decision maker")
    update(client, "Contact", contact, Title="buyer")
    breaks(client, store, "RC-1", DELETE, "Contact", second)  # nothing points at it, and it is now the only one
    another = create(client, "Quote", OpportunityId=sf("Opportunity", deal), ExpirationDate=MONTH_ON, Status="sent")
    delete(client, "Quote", quote)
    update(client, "Opportunity", deal, StageName="closed won", Close_Reason__c="price")
    breaks(client, store, "RC-1", DELETE, "Quote", another)  # the won deal keeps the quote it was won on


def test_rc_2_the_close_date_of_an_open_deal(client, store):
    yesterday = "2026-11-29"
    breaks(client, store, "RC-2", CREATE, "Opportunity", **{**made(client)["Opportunity"], "CloseDate": yesterday})
    assert breaks(client, store, "RC-2", UPDATE, "Opportunity", "OPP-1503", CloseDate=yesterday)["fields"] == ["CloseDate"]
    update(client, "Opportunity", "OPP-1503", CloseDate=TODAY)
    update(client, "Opportunity", "OPP-1561", CloseDate="2026-10-20")  # a closed deal always has a past one


def test_rc_3_the_amount_equals_the_lines(client, store):
    assert breaks(client, store, "RC-3", UPDATE, "Opportunity", "OPP-1561", Amount=61176)["fields"] == ["Amount"]
    update(client, "Opportunity", "OPP-1561", Amount=61152)
    assert standing(record_check, store, "sl_opportunities", "OPP-1561", "RC-3") == ["met"]
    breaks(client, store, "RC-3", UPDATE, "Opportunity", "OPP-1503", Amount=None)
    update(client, "Opportunity", "OPP-1502", Amount=1234.5)  # it has no line
    assert listed(client, "opportunities", "OPP-1502")["amount"] == 1234.5


def test_rc_5_the_next_step_at_negotiate(client, store):
    late = {"NextStep": "a call", "Next_Step_Date__c": "2026-11-29"}
    assert breaks(client, store, "RC-5", UPDATE, "Opportunity", "OPP-1541", **late)["fields"] == ["NextStep", "Next_Step_Date__c"]
    update(client, "Opportunity", "OPP-1503", **late)  # no date is asked at propose
    breaks(client, store, "RC-5", UPDATE, "Opportunity", "OPP-1541", Next_Step_Date__c="2026-11-29")
    update(client, "Opportunity", "OPP-1541", Next_Step_Date__c=TODAY)


def test_rc_6_who_owns_a_deal(client, store):
    breaks(client, store, "RC-6", CREATE, "Opportunity", **made(client)["Opportunity"], OwnerId=EMP(3002))
    for owner in (EMP(3002), None):
        assert breaks(client, store, "RC-6", UPDATE, "Opportunity", "OPP-1503", OwnerId=owner)["fields"] == ["OwnerId"]
    planner = next(k for k, e in store.data["rg_employees"].items() if e["department_id"] == "DEP-24")
    update(client, "Opportunity", "OPP-1503", OwnerId=sf("User", planner))


def test_fo_3_and_slp_25_the_forecast_category(client, store):
    assert breaks(client, store, "FO-3", UPDATE, "Opportunity", "OPP-1503", ForecastCategoryName="commit")["fields"] == [
        "ForecastCategoryName"]
    breaks(client, store, "SLP-25", UPDATE, "Opportunity", "OPP-1503", ForecastCategoryName="closed")
    update(client, "Opportunity", "OPP-1503", ForecastCategoryName="best case")
    update(client, "Opportunity", "OPP-1512", ForecastCategoryName="commit")
    breaks(client, store, "FO-3", UPDATE, "Opportunity", "OPP-1541", StageName="on hold")
    update(client, "Opportunity", "OPP-1541", StageName="on hold", ForecastCategoryName="pipeline")


def test_wl_2_and_wl_4_a_closed_deal_holds_its_reason(client, store):
    assert breaks(client, store, "WL-2, WL-4", UPDATE, "Opportunity", "OPP-1503", StageName="closed lost")["fields"] == [
        "Close_Reason__c"]
    error = refused(client, store, UPDATE, "Opportunity", "OPP-1503", {"StageName": "closed lost", "Close_Reason__c": "bad luck"})
    assert error["errorCode"] == "INVALID_OR_NULL_FOR_RESTRICTED_PICKLIST" and "no decision" in error["message"]
    update(client, "Opportunity", "OPP-1503", StageName="closed lost", Close_Reason__c="a competitor", Competitor__c="Brackley Valves")
    rec = store.data["sl_opportunities"]["OPP-1503"]
    assert (rec["state"], rec["forecast_category"], rec["close_date"]) == ("closed lost", "closed", "2027-01-20")
    assert rec["close_reason"] == {"reason": "a competitor", "recorded_on": TODAY, "recorded_by": DEFAULT_USER,
                                   "competitor": "Brackley Valves"}
    breaks(client, store, "WL-2, WL-4", UPDATE, "Opportunity", "OPP-1503", Close_Reason__c=None)
    update(client, "Opportunity", "OPP-1504", Close_Reason__c="timing")
    update(client, "Opportunity", "OPP-1504", StageName="closed lost")  # the reason is held already
    every_read_answers(client, store, opportunity_id="OPP-1503", account_id="ACC-1238")


# ------------------------------------------------------------------ the stages (RC-4)
def test_a_new_deal_starts_at_qualify(client, store):
    for stage in ("propose", "negotiate", "on hold", "closed won", "closed lost"):
        breaks(client, store, "RC-4", CREATE, "Opportunity", **{**made(client)["Opportunity"], "StageName": stage})
    deal = create(client, "Opportunity", **made(client)["Opportunity"])
    assert store.data["sl_opportunities"][deal]["stage_history"] == [{"stage": "qualify", "on": TODAY}]


# Each stage a deal can stand at, by a deal of the starting data, and where it cannot go from there.
@pytest.mark.parametrize("deal, stands, cannot", [
    ("OPP-1602", "qualify", ("negotiate",)), ("OPP-1503", "propose", ("qualify",)),
    ("OPP-1541", "negotiate", ("qualify", "propose")), ("OPP-1505", "on hold", ("qualify",)),
    ("OPP-1561", "closed won", ("qualify", "propose", "negotiate", "on hold", "closed lost")),
    ("OPP-1633", "closed lost", ("qualify", "propose", "negotiate", "on hold", "closed won"))])
def test_moves_that_are_refused(client, store, deal, stands, cannot):
    assert store.data["sl_opportunities"][deal]["stage"] == stands
    for stage in cannot:
        error = breaks(client, store, "RC-4", UPDATE, "Opportunity", deal, StageName=stage)
        assert error["message"].startswith("RC-4: ") and error["fields"] == ["StageName"] and stands in error["message"]
    history = copy.deepcopy(store.data["sl_opportunities"][deal]["stage_history"])
    update(client, "Opportunity", deal, StageName=stands)
    assert store.data["sl_opportunities"][deal]["stage_history"] == history


def test_the_whole_way_of_a_deal(client, store):
    deal, _ = negotiated(client)
    update(client, "Opportunity", deal, StageName="on hold")
    breaks(client, store, "RC-4", UPDATE, "Opportunity", deal, StageName="propose")
    update(client, "Opportunity", deal, StageName="negotiate")  # back to where it was
    assert "Close_Reason__c" in breaks(client, store, "WL-4", UPDATE, "Opportunity", deal, StageName="closed won")["fields"]
    update(client, "Opportunity", deal, StageName="closed won", Close_Reason__c="price")
    rec = store.data["sl_opportunities"][deal]
    assert [h["stage"] for h in rec["stage_history"]] == ["qualify", "propose", "negotiate", "on hold", "negotiate", "closed won"]
    assert {h["on"] for h in rec["stage_history"]} == {TODAY}
    assert (rec["stage"], rec["state"], rec["forecast_category"]) == ("closed won", "closed won", "closed")
    assert read(client, "Opportunity", deal, "IsClosed", "IsWon") == {"IsClosed": True, "IsWon": True}
    assert len(related(client, "Opportunity", deal, "OpportunityHistories")) == 6
    assert standing(record_check, store, "sl_opportunities", deal, "RC-4") == ["met"]
    assert standing(record_check, store, "sl_opportunities", deal, "RC-1") == ["met"]
    every_read_answers(client, store, opportunity_id=deal, account_id=rec["account_id"])


def test_on_hold_goes_back_or_one_stage_on(client, store):
    assert [h["stage"] for h in store.data["sl_opportunities"]["OPP-1505"]["stage_history"]] == ["qualify", "propose", "on hold"]
    update(client, "Opportunity", "OPP-1505", StageName="propose")
    assert standing(record_check, store, "sl_opportunities", "OPP-1505", "RC-4") == ["met"]
    client.post("/admin/reset/sales", headers=H)
    lacks = refused(client, store, UPDATE, "Opportunity", "OPP-1505", {"StageName": "negotiate"})["message"]
    assert "RC-4" not in lacks and lacks.startswith("RC-1")  # the move is in order, the fields are not there
    update(client, "Opportunity", "OPP-1505", StageName="closed lost", Close_Reason__c="timing")
    assert standing(record_check, store, "sl_opportunities", "OPP-1505", "RC-4") == ["met"]


def test_a_deal_with_a_short_history_moves_on_in_order(client, store):
    rec = store.data["sl_opportunities"]["OPP-1601"]
    assert (rec["stage"], [h["stage"] for h in rec["stage_history"]]) == ("propose", ["qualify"])
    at = sf("Account", rec["account_id"])
    contact = create(client, "Contact", LastName="Vey", AccountId=at, Title="decision maker")
    create(client, "Quote", OpportunityId=sf("Opportunity", "OPP-1601"), ExpirationDate=MONTH_ON, Status="sent")
    update(client, "Opportunity", "OPP-1601", StageName="negotiate", ContactId=sf("Contact", contact), NextStep="call",
           Next_Step_Date__c=WEEK_ON)
    history = store.data["sl_opportunities"]["OPP-1601"]["stage_history"]
    assert [h["stage"] for h in history] == ["qualify", "propose", "negotiate"]
    assert history[1:] == [{"stage": "propose", "on": TODAY}, {"stage": "negotiate", "on": TODAY}]
    assert standing(record_check, store, "sl_opportunities", "OPP-1601", "RC-4") == ["met"]


def test_what_is_about_a_deal_takes_the_first_account_of_the_deal(client, store):
    """No deal of the seed is without an account. The HubSpot door lets one be made first and linked afterwards, so the
    records are put in by hand here: a deal without an account, and a note, a call and a quote about it."""
    data = store.data
    quoted = next(q for q in data["sl_quotes"].values() if data["sl_opportunities"][q["opportunity_id"]]["state"] == "open")
    deal = {**copy.deepcopy(data["sl_opportunities"][quoted["opportunity_id"]]), "id": "OPP-9990", "account_id": None,
            "primary_contact_id": None}
    note = {**copy.deepcopy(next(iter(data["sl_meeting_notes"].values()))), "id": "MTN-9990", "account_id": None,
            "opportunity_id": "OPP-9990"}
    call = {**copy.deepcopy(next(r for r in data["sl_activities"].values() if r["kind"] == "call")), "id": "ACT-9990",
            "account_id": None, "opportunity_id": "OPP-9990"}
    quote = {**copy.deepcopy(quoted), "id": "QUO-9990", "account_id": None, "opportunity_id": "OPP-9990"}
    elsewhere = {**copy.deepcopy(note), "id": "MTN-9991", "opportunity_id": None}  # about nothing: it stays so
    for record_set, rec in (("sl_opportunities", deal), ("sl_meeting_notes", note), ("sl_activities", call),
                            ("sl_quotes", quote), ("sl_meeting_notes", elsewhere)):
        data[record_set][rec["id"]] = rec
    others = copy.deepcopy({name: {k: v for k, v in data[name].items() if k[-4:] not in ("9990",)}
                            for name in ("sl_meeting_notes", "sl_activities", "sl_quotes")})
    update(client, "Opportunity", "OPP-9990", AccountId=sf("Account", "ACC-1202"))
    assert data["sl_opportunities"]["OPP-9990"]["account_id"] == "ACC-1202"
    assert [data[name][key]["account_id"] for name, key in (("sl_meeting_notes", "MTN-9990"), ("sl_activities", "ACT-9990"),
                                                            ("sl_quotes", "QUO-9990"))] == ["ACC-1202"] * 3
    assert {name: {k: v for k, v in data[name].items() if k[-4:] not in ("9990",)} for name in others} == others
    # a second account does not follow: what was written under the first account stays under it, as before
    update(client, "Opportunity", "OPP-9990", AccountId=sf("Account", "ACC-1203"))
    assert data["sl_opportunities"]["OPP-9990"]["account_id"] == "ACC-1203"
    assert data["sl_meeting_notes"]["MTN-9990"]["account_id"] == data["sl_quotes"]["QUO-9990"]["account_id"] == "ACC-1202"


def test_a_won_deal_needs_what_negotiate_needs_and_a_lost_one_does_not(client, store):
    error = breaks(client, store, "RC-1", UPDATE, "Opportunity", "OPP-1503", StageName="closed won", Close_Reason__c="price")
    assert "quote sent" in error["message"]
    update(client, "Opportunity", "OPP-1503", StageName="closed lost", Close_Reason__c="price")
    update(client, "Opportunity", "OPP-1541", StageName="closed won", Close_Reason__c="price", CloseDate=TODAY)
    rec = store.data["sl_opportunities"]["OPP-1541"]
    assert rec["close_date"] == TODAY and rec["close_date_history"][-1]["to"] == TODAY


# ------------------------------------------------------------------ breaks that were there before
def test_old_breaks_do_not_stand_against_another_field(client, store):
    assert standing(record_check, store, "sl_opportunities", "OPP-1502", "RC-2") == ["not met"]
    update(client, "Opportunity", "OPP-1502", NextStep="call the buyer", Next_Step_Date__c=WEEK_ON)  # commit at propose too
    breaks(client, store, "FO-3", UPDATE, "Opportunity", "OPP-1502", ForecastCategoryName="commit")  # it writes the break
    breaks(client, store, "RC-2", UPDATE, "Opportunity", "OPP-1502", CloseDate="2026-11-25")
    assert "nurture" in standing(lead_check, store, "sl_leads", "LD-1001", "QL-9")
    update(client, "Lead", "LD-1001", Title="site manager")
    update(client, "Lead", "LD-1001", OwnerId=None)
    update(client, "Account", "ACC-1201", Name="Pellworth")  # it shares its domain with ACC-1211
    breaks(client, store, "DU-2", UPDATE, "Account", "ACC-1201", Website=store.data["sl_accounts"]["ACC-1211"]["web_domain"])
    assert "not met" in standing(quote_check, store, "sl_quotes", "QUO-1802", "QC-1")
    update(client, "QuoteLineItem", "QUO-1802-1", Quantity=3)
    update(client, "Quote", "QUO-1821", Payment_Terms__c="net 14")  # its approver is not the one the matrix names
    update(client, "Opportunity", "OPP-1551", Name="Renamed")
    update(client, "Order", "BKO-2401", Description="renamed")


# ------------------------------------------------------------------ lines
def test_lines_keep_their_ids(client, store):
    deal = new_deal(client)
    first, second, third = (new_line(client, deal, quantity=n) for n in (1, 2, 3))
    assert (first, second, third) == (f"{deal}-1", f"{deal}-2", f"{deal}-3")
    assert store.data["sl_opportunities"][deal]["amount"] == 126.0
    delete(client, "OpportunityLineItem", first)
    rec = store.data["sl_opportunities"][deal]
    assert (rec["line_numbers"], rec["line_numbers_next"], rec["amount"]) == ([2, 3], 4, 105.0)
    assert read(client, "OpportunityLineItem", first) is None
    assert read(client, "OpportunityLineItem", second, "Quantity") == {"Quantity": 2}
    assert refused(client, store, UPDATE, "OpportunityLineItem", first, {"Quantity": 9})["errorCode"] == "NOT_FOUND"
    update(client, "OpportunityLineItem", second, Quantity=9)
    assert [x["quantity"] for x in store.data["sl_opportunities"][deal]["lines"]] == [9, 3]
    delete(client, "OpportunityLineItem", third)
    assert new_line(client, deal) == f"{deal}-4"  # 3 is not given again
    assert {r["External_Id__c"] for r in related(client, "Opportunity", deal, "OpportunityLineItems")} == {second, f"{deal}-4"}
    for line in (second, f"{deal}-4"):
        delete(client, "OpportunityLineItem", line)
    rec = store.data["sl_opportunities"][deal]
    assert (rec["lines"], rec["line_numbers"], rec["amount"]) == ([], [], 210.0)  # the amount stays with no line left
    assert new_line(client, deal) == f"{deal}-5"


def test_the_lines_of_the_starting_data_keep_their_ids(client, store):
    kept = copy.deepcopy(store.data["sl_quotes"]["QUO-1861"]["lines"][1])
    second = sf("QuoteLineItem", "QUO-1861-2")
    delete(client, "QuoteLineItem", "QUO-1861-1")
    assert store.data["sl_quotes"]["QUO-1861"]["lines"] == [kept]
    applied(client, UPDATE, "QuoteLineItem", second, {"Note__c": "still this one"})
    assert store.data["sl_quotes"]["QUO-1861"]["lines"] == [{**kept, "note": "still this one"}]
    assert read(client, "QuoteLineItem", "QUO-1861-2", "LineNumber") == {"LineNumber": "2"}
    delete(client, "OpportunityLineItem", "OPP-1501-1")
    rec = store.data["sl_opportunities"]["OPP-1501"]
    assert (rec["line_numbers"], rec["line_numbers_next"], rec["amount"]) == ([2], 3, 2223.0)
    assert standing(record_check, store, "sl_opportunities", "OPP-1501", "RC-3") != ["not met"]


def test_a_line_beyond_what_an_id_can_carry_is_refused(client, store):
    rec = store.data["sl_opportunities"]["OPP-1503"]
    rec["line_numbers"], rec["line_numbers_next"] = [1], 999
    assert new_line(client, "OPP-1503") == "OPP-1503-999"
    error = refused(client, store, CREATE, "OpportunityLineItem", body=made(client)["OpportunityLineItem"])
    assert error["errorCode"] == HELD and "999" in error["message"]


def test_a_line_cannot_make_the_amount_too_large(client, store):
    error = refused(client, store, UPDATE, "OpportunityLineItem", "OPP-1503-1", {"Quantity": 1e6, "UnitPrice": 1e6})
    assert error["errorCode"] == "NUMBER_OUTSIDE_VALID_RANGE"


def test_a_line_cannot_make_the_total_of_a_quote_too_large(client, store):
    large = {"Quantity": 1_000_000, "UnitPrice": 1_000}  # exactly the most, beside the lines the quote has
    new = {"QuoteId": sf("Quote", "QUO-1801"), "Product2Id": PRD(1703)}
    for tool, key, more in ((UPDATE, "QUO-1801-1", {}), (CREATE, None, new)):
        error = refused(client, store, tool, "QuoteLineItem", key, {**large, **more})
        assert (error["errorCode"], error["fields"]) == ("NUMBER_OUTSIDE_VALID_RANGE", ["Quantity", "UnitPrice"])
        assert "1,000,000,000" in error["message"]
    update(client, "QuoteLineItem", "QUO-1811-1", **large)  # its only line
    assert read(client, "Quote", "QUO-1811", "TotalPrice") == {"TotalPrice": 1e9}
    every_read_answers(client, store, quote_id="QUO-1811")


# ------------------------------------------------------------------ money
MONEY = [  # every field of money that can be written, on a record that takes it
    ("Opportunity", "OPP-1502", "Amount"), ("OpportunityLineItem", "OPP-1503-1", "UnitPrice"),
    ("QuoteLineItem", "QUO-1801-1", "UnitPrice"), ("QuoteLineItem", "QUO-1801-1", "ListPrice"),
    ("Order", "BKO-2401", "TotalAmount")]


@pytest.mark.parametrize("name, key, field", MONEY)
def test_money_is_held_in_whole_cents(client, store, name, key, field):
    new = made(client)[name]
    for value, send in ((10.005, "10.01"), (19.999, "20.00"), (0.001, "0.00"), (999_999_999.999, "1000000000.00"),
                        (123456.7891, "123456.79"), (0.300001, "0.30")):
        for tool, at, body in ((UPDATE, key, {field: value}), (CREATE, None, {**new, field: value})):
            error = refused(client, store, tool, name, at, body)
            assert (error["errorCode"], error["fields"]) == ("INVALID_TYPE_ON_FIELD_IN_RECORD", [field])
            assert error["message"].startswith(f"{field}: ") and "whole cents" in error["message"]
            assert f"Send {send}." in error["message"]
    for value in (-1, -0.005):
        assert refused(client, store, UPDATE, name, key, {field: value})["errorCode"] == "NUMBER_OUTSIDE_VALID_RANGE"
    if field == "ListPrice":  # the rule QC-1 takes one price only
        update(client, name, key, ListPrice=64.0)
        update(client, name, key, ListPrice=64)
        return
    for value in (19.99, 0.1 + 0.2, 1.1 * 3, 4.35, 1234567.89, 12, 12.5, 0.01):
        update(client, name, key, **{field: value})
        assert read(client, name, key, field) == {field: value}  # nothing is rounded for the caller
        every_read_answers(client, store, opportunity_id="OPP-1503", quote_id="QUO-1801", account_id="ACC-1601")
    update(client, name, key, **{field: 999_999.99 if name == "QuoteLineItem" else 0.29 * 100})
    made_key = create(client, name, **{**new, field: 19.99})
    assert read(client, name, made_key, field) == {field: 19.99}


def test_a_quantity_is_no_money(client, store):
    update(client, "OpportunityLineItem", "OPP-1503-1", Quantity=2.375)
    assert read(client, "OpportunityLineItem", "OPP-1503-1", "Quantity") == {"Quantity": 2.375}


def test_an_amount_of_0_is_known_when_the_deal_has_lines(client, store):
    def zero():
        return keys_of(client, "SELECT External_Id__c FROM Opportunity WHERE Amount = 0")

    def none():
        return keys_of(client, "SELECT External_Id__c FROM Opportunity WHERE Amount = null")

    deal = new_deal(client)
    update(client, "Opportunity", "OPP-1502", Amount=0)  # no line: 0 stands for not known
    assert read(client, "Opportunity", deal, "Amount") == {"Amount": None}
    assert read(client, "Opportunity", "OPP-1502", "Amount") == {"Amount": None}
    assert (zero(), none()) == ([], ["OPP-1502", deal])
    free = new_line(client, deal, price=0)
    assert read(client, "Opportunity", deal, "Amount") == {"Amount": 0.0}
    update(client, "OpportunityLineItem", free, Quantity=0, UnitPrice=21)
    assert read(client, "Opportunity", deal, "Amount") == {"Amount": 0.0}
    assert (zero(), none()) == ([deal], ["OPP-1502"])
    update(client, "Opportunity", deal, Amount=0)
    breaks(client, store, "RC-3", UPDATE, "Opportunity", "OPP-1503", Amount=0)
    every_read_answers(client, store, opportunity_id=deal, account_id="ACC-9001")
    delete(client, "OpportunityLineItem", free)
    assert read(client, "Opportunity", deal, "Amount") == {"Amount": None}
    update(client, "Lead", "LD-1406", NumberOfEmployees=0)
    assert read(client, "Lead", "LD-1406", "NumberOfEmployees") == {"NumberOfEmployees": None}


# ------------------------------------------------------------------ quotes
def test_a_new_quote_copies_the_lines_of_its_deal(client, store):
    deal = new_deal(client)
    error = refused(client, store, CREATE, "Quote", body={"OpportunityId": sf("Opportunity", deal), "ExpirationDate": MONTH_ON})
    assert error["errorCode"] == HELD and "line" in error["message"]
    new_line(client, deal, 1702, 4, 77)
    new_line(client, deal, 1703, 2, 20)
    quote = create(client, "Quote", OpportunityId=sf("Opportunity", deal), ExpirationDate=MONTH_ON)
    rec = store.data["sl_quotes"][quote]
    assert rec["lines"] == [{"product_id": "PRD-1702", "quantity": 4, "unit_price": 77.0, "list_price_written": 78.0},
                            {"product_id": "PRD-1703", "quantity": 2, "unit_price": 20.0, "list_price_written": 21.5}]
    assert (rec["account_id"], rec["dated"], rec["state"], rec["payment_terms"]) == ("ACC-9001", TODAY, "draft", "net 30")
    update(client, "QuoteLineItem", f"{quote}-1", UnitPrice=70)  # the two are not one list
    assert store.data["sl_opportunities"][deal]["lines"][0]["unit_price"] == 77.0
    del store.data["sl_price_book"]["PBL-1703-1"]
    error = refused(client, store, CREATE, "Quote", body={"OpportunityId": sf("Opportunity", deal), "ExpirationDate": MONTH_ON})
    assert error["errorCode"] == HELD and "PRD-1703" in error["message"]


def test_a_quote_keeps_a_line_with_a_price(client, store):
    assert refused(client, store, DELETE, "QuoteLineItem", "QUO-1811-1")["errorCode"] == "DELETE_FAILED"
    for body in ({"UnitPrice": 0}, {"Quantity": 0}):
        assert refused(client, store, UPDATE, "QuoteLineItem", "QUO-1811-1", body)["errorCode"] == HELD
    free = create(client, "QuoteLineItem", QuoteId=sf("Quote", "QUO-1811"), Product2Id=PRD(1703), Quantity=1, UnitPrice=0)
    assert refused(client, store, DELETE, "QuoteLineItem", "QUO-1811-1")["errorCode"] == "DELETE_FAILED"
    delete(client, "QuoteLineItem", free)


def test_a_change_the_company_could_not_read_is_refused(client, store, monkeypatch):
    """A price of a tenth of a cent, which the company's check reads as no price, is refused before any check is
    asked. What a check could still not read is refused by the last look at the records: here one fails on 7 units."""
    error = refused(client, store, UPDATE, "QuoteLineItem", "QUO-1811-1", {"Quantity": 100000, "UnitPrice": 0.001})
    assert (error["errorCode"], error["fields"]) == ("INVALID_TYPE_ON_FIELD_IN_RECORD", ["UnitPrice"])

    def fussy_check(data, rec, today):
        return {"rows": [1 / (line["quantity"] - 7) for line in rec["lines"]]}

    monkeypatch.setitem(rules.READS, "sl_quotes", (fussy_check,))
    error = refused(client, store, UPDATE, "QuoteLineItem", "QUO-1811-1", {"Quantity": 7})
    assert error["errorCode"] == HELD and "fussy check could not read QUO-1811" in error["message"]


def test_qc_1_and_qc_2_the_lines_of_a_quote(client, store):
    assert breaks(client, store, "QC-1", UPDATE, "QuoteLineItem", "QUO-1801-1", ListPrice=3)["fields"] == ["ListPrice"]
    body = {"QuoteId": sf("Quote", "QUO-1801"), "Quantity": 1, "UnitPrice": 20}
    breaks(client, store, "QC-1", CREATE, "QuoteLineItem", **body, Product2Id=PRD(1703), ListPrice=20)
    assert breaks(client, store, "QC-2", CREATE, "QuoteLineItem", **body, Product2Id=PRD(1709))["fields"] == ["Product2Id"]
    line = create(client, "QuoteLineItem", **body, Product2Id=PRD(1703))
    assert read(client, "QuoteLineItem", line, "ListPrice") == {"ListPrice": 21.5}
    update(client, "QuoteLineItem", line, ListPrice=None)
    assert store.data["sl_quotes"]["QUO-1801"]["lines"][-1]["list_price_written"] == 21.5
    update(client, "QuoteLineItem", "QUO-1802-1", ListPrice=None)  # cures an old break
    deal = new_deal(client)
    new_line(client, deal, 1709)
    error = breaks(client, store, "QC-2", CREATE, "Quote", OpportunityId=sf("Opportunity", deal), ExpirationDate=MONTH_ON)
    assert error["fields"] == ["OpportunityId"]


def test_a_quote_line_is_judged_by_itself_not_by_its_place(client, store):
    assert standing(quote_check, store, "sl_quotes", "QUO-1802", "QC-1") == ["not met"]
    delete(client, "QuoteLineItem", "QUO-1802-1")  # the second line, broken before, now stands first
    update(client, "QuoteLineItem", "QUO-1802-2", Quantity=3)


def test_qc_6_a_quote_stands_for_30_days(client, store):
    body = made(client)["Quote"]
    assert breaks(client, store, "QC-6", CREATE, "Quote", **{**body, "ExpirationDate": "2026-12-31"})["fields"] == ["ExpirationDate"]
    breaks(client, store, "QC-6", UPDATE, "Quote", "QUO-1801", ExpirationDate="2026-12-29")
    update(client, "Quote", "QUO-1801", ExpirationDate="2026-12-28")
    assert listed(client, "quotes", create(client, "Quote", **body))["valid_until"] == MONTH_ON


def test_qc_7_the_payment_terms(client, store):
    for terms in ("net 45", "soon", "Net 30", "net 30 days"):
        assert breaks(client, store, "QC-7", UPDATE, "Quote", "QUO-1801", Payment_Terms__c=terms)["fields"] == ["Payment_Terms__c"]
    breaks(client, store, "QC-7", CREATE, "Quote", **made(client)["Quote"], Payment_Terms__c="net 60")
    update(client, "Quote", "QUO-1801", Payment_Terms__c="net 7")
    update(client, "Quote", "QUO-1801", Payment_Terms__c=None)
    assert store.data["sl_quotes"]["QUO-1801"]["payment_terms"] == "net 30"
    longer = {k for k, c in store.data["rg_customers"].items() if c.get("terms") == "net 45"}
    theirs = [k for k, q in store.data["sl_quotes"].items()
              if store.data["sl_accounts"][q["account_id"]]["customer_id"] in longer]
    if theirs:
        update(client, "Quote", theirs[0], Payment_Terms__c="net 45")
    else:
        store.data["sl_accounts"]["ACC-1231"]["customer_id"] = sorted(longer)[0]
        update(client, "Quote", "QUO-1801", Payment_Terms__c="net 45")


def test_dq_3_the_approver_named(client, store):
    quote = store.data["sl_quotes"]["QUO-1867"]
    right = figures(store.data, quote["lines"], quote["dated"])["approver_id"]
    wrong = next(e for e in APPROVERS.values() if e and e != right)
    error = breaks(client, store, "QC-4, QC-8, DQ-3", UPDATE, "Quote", "QUO-1867", Approver__c=sf("User", wrong))
    assert error["fields"] == ["Approver__c"] and right in error["message"]
    update(client, "Quote", "QUO-1867", Approver__c=sf("User", right))
    update(client, "Quote", "QUO-1867", Approver__c=None)
    assert store.data["sl_quotes"]["QUO-1867"]["approver_id"] is None
    update(client, "Quote", "QUO-1813", Approver__c=EMP(3356))  # who prepared it as well: a control point, not refused
    update(client, "Quote", "QUO-1801", Approver__c=EMP(3039))  # no approval is needed


def test_dq_3_the_preparer_is_no_approver_when_the_matrix_names_someone_else(client, store):
    def preparer(key):
        return sf("User", store.data["sl_quotes"][key]["prepared_by"])

    tried = 0
    for key, quote in list(store.data["sl_quotes"].items()):
        needed = figures(store.data, quote["lines"], quote["dated"])["approver_id"]
        if needed and needed != quote["prepared_by"]:
            error = breaks(client, store, "QC-4, QC-8, DQ-3", UPDATE, "Quote", key, Approver__c=preparer(key))
            assert error["fields"] == ["Approver__c"] and error["message"].count("After this change") == 1
            assert needed in error["message"]
            tried += 1
    assert tried == 14 and store.data["sl_quotes"]["QUO-1803"]["approver_id"] == "EMP-3039"
    # Said once, also when both checks of the company say not met.
    assert breaks(client, store, "DQ-3", UPDATE, "Quote", "QUO-1803", Approver__c=EMP(3356))["message"].count("matrix") == 3
    for key in ("QUO-1804", "QUO-1813", "QUO-1843"):  # the matrix names the preparer: a control point, applied
        update(client, "Quote", key, Approver__c=preparer(key))
        assert standing(quote_check, store, "sl_quotes", key, "QC-8") == ["control point"]
        assert standing(discount_approval, store, "sl_quotes", key, "DQ-3") == ["met"]
        every_read_answers(client, store, quote_id=key)
    update(client, "Quote", "QUO-1803", Approver__c=EMP(3039))
    # A quote that breaks the rule already takes a plain change of another field, and can be emptied of the approver.
    store.data["sl_quotes"]["QUO-1803"]["approver_id"] = store.data["sl_quotes"]["QUO-1803"]["prepared_by"]
    for key in ("QUO-1803", "QUO-1821", "QUO-1842"):
        assert standing(discount_approval, store, "sl_quotes", key, "DQ-3") == ["not met"]
        update(client, "Quote", key, Rebate__c="2% at the year's end")
    update(client, "Quote", "QUO-1803", Approver__c=None)


def test_dq_3_a_new_quote_does_not_name_its_preparer_either(client, store):
    deal = new_deal(client)
    new_line(client, deal, 1702, 100, 70)  # more than 10% under the list
    body = {"OpportunityId": sf("Opportunity", deal), "ExpirationDate": MONTH_ON}
    error = breaks(client, store, "QC-4, QC-8, DQ-3", CREATE, "Quote", **body, Approver__c=sf("User", DEFAULT_USER))
    assert error["fields"] == ["Approver__c"]
    create(client, "Quote", **body, Approver__c=EMP(3039))


def every_read_of_a_quote(client, store, key):
    """Every read of one quote answers. Its discount approval answers 409 in the company's own words where the ways its
    discount is counted need different approvers: that quote is settled at the quote check first, which does answer."""
    ways = next(r for r in quote_check(store.data, store.data["sl_quotes"][key], TODAY)["rows"] if r["item"] == "Discount")
    differ = len({way["approver_id"] for way in ways["facts"]["by_way"].values()}) > 1
    said = {}
    for path, ops in client.get("/sales/openapi.json", headers=H).json()["paths"].items():
        if "get" in ops and "{quote_id}" in path:
            answer = client.get("/sales" + path.replace("{quote_id}", key), headers=H)
            said[path] = answer.status_code
            if answer.status_code == 409:
                assert f"{key} has two discounts that differ on the approval: " in answer.text, (path, answer.text[:200])
    settled_first = {"/quotes/{quote_id}/discount-approval", "/quotes/{quote_id}/discount-approval-checks"}
    assert settled_first < set(said)
    assert said == {path: 409 if differ and path in settled_first else 200 for path in said}, key


def test_qc_8_the_approver_of_any_way_of_counting_a_quote_is_taken(client, store):
    """A quote whose record and document differ, or with a line at no charge, counts in two ways and each stands."""
    counted = {}
    for key, quote in store.data["sl_quotes"].items():
        row = next(r for r in quote_check(store.data, quote, TODAY)["rows"] if r["item"] == "Discount")
        ways = {way["approver_id"] for way in row["facts"]["by_way"].values()}
        if len(row["facts"]["by_way"]) > 1:
            counted[key] = ways
    assert counted == {"QUO-1805": {"EMP-3356", "EMP-3039"}, "QUO-1806": {"EMP-3039", None},
                       "QUO-1814": {"EMP-3039", "EMP-3032"}}
    for key, ways in counted.items():
        for person in sorted(ways - {None}):
            update(client, "Quote", key, Approver__c=sf("User", person))
            assert store.data["sl_quotes"][key]["approver_id"] == person
            every_read_of_a_quote(client, store, key)
            deal = store.data["sl_quotes"][key]["opportunity_id"]  # two of the three quotes stand without a deal
            if deal:
                every_read_answers(client, store, opportunity_id=deal)
        others = set(APPROVERS.values()) - ways  # those of the matrix that no way of counting names
        assert others
        for other in sorted(others):
            error = breaks(client, store, "QC-4, QC-8, DQ-3", UPDATE, "Quote", key, Approver__c=sf("User", other))
            assert error["fields"] == ["Approver__c"]
        breaks(client, store, "QC-4, QC-8, DQ-3", UPDATE, "Quote", key, Approver__c=sf("User", DEFAULT_USER))
    # The company's second check counts the record only, and goes on saying so: the difference stays in sight.
    assert store.data["sl_quotes"]["QUO-1805"]["approver_id"] == "EMP-3356"
    assert standing(discount_approval, store, "sl_quotes", "QUO-1805", "DQ-3") == ["met"]
    update(client, "Quote", "QUO-1805", Approver__c=sf("User", "EMP-3039"))
    assert standing(discount_approval, store, "sl_quotes", "QUO-1805", "DQ-3") == ["not met"]
    assert standing(quote_check, store, "sl_quotes", "QUO-1805", "QC-8")  # and the first check still shows both ways


def test_da_6_approved_lines_stay(client, store):
    assert "DAP-1864" in breaks(client, store, "DA-6", UPDATE, "QuoteLineItem", "QUO-1864-1", Quantity=1)["message"]
    breaks(client, store, "DA-6", CREATE, "QuoteLineItem", QuoteId=sf("Quote", "QUO-1864"), Product2Id=PRD(1703), Quantity=1,
           UnitPrice=21)
    store.data["sl_quotes"]["QUO-1864"]["lines"].append(  # no approved quote of the starting data has two lines
        {"product_id": "PRD-1703", "quantity": 1, "unit_price": 21.0, "list_price_written": 21.5})
    breaks(client, store, "DA-6", DELETE, "QuoteLineItem", "QUO-1864-2")
    update(client, "Quote", "QUO-1864", Payment_Terms__c="net 14")
    update(client, "QuoteLineItem", "QUO-1861-1", Quantity=1)


def test_slp_16_a_quote_is_accepted_by_an_order_form(client, store):
    assert breaks(client, store, "SLP-16", UPDATE, "Quote", "QUO-1801", Status="accepted")["fields"] == ["Status"]
    breaks(client, store, "SLP-16", CREATE, "Quote", **made(client)["Quote"], Status="accepted")
    update(client, "Quote", "QUO-1831", Status="sent")
    update(client, "Quote", "QUO-1831", Status="accepted")


def test_the_order_form_of_a_quote_stays_in_order(client, store):
    held = store.data["sl_order_forms"]["ORF-1901"]
    assert (held["quote_id"], held["signed_by_contact_id"]) == ("QUO-1831", "CON-1351")
    cases = [("OFC-1", "QuoteLineItem", "QUO-1831-1", {"Quantity": 601}, ["Quantity"]),
             ("OFC-1, OFC-6", "QuoteLineItem", "QUO-1831-1", {"UnitPrice": 3}, ["UnitPrice"]),
             ("OFC-3", "Contact", "CON-1351", {"Signatory__c": False}, ["Signatory__c"]),
             ("OFC-4", "Quote", "QUO-1831", {"ExpirationDate": "2026-10-01"}, ["ExpirationDate"]),
             ("OFC-5", "Quote", "QUO-1831", {"Payment_Terms__c": "net 14"}, ["Payment_Terms__c"])]
    for rule, name, key, body, fields in cases:
        error = breaks(client, store, rule, UPDATE, name, key, **body)
        assert "ORF-1901" in error["message"] and error["fields"] == fields
    breaks(client, store, "OFC-1", CREATE, "QuoteLineItem", QuoteId=sf("Quote", "QUO-1831"), Product2Id=PRD(1703), Quantity=1,
           UnitPrice=21)
    update(client, "Quote", "QUO-1831", ExpirationDate=held["signed_on"])
    update(client, "Contact", "CON-1351", FirstName="Morwen")
    update(client, "Contact", "CON-1352", Title="buyer")  # its form broke OFC-3 before
    assert "not met" not in [r["standing"] for r in order_form_check(store.data, held, TODAY)["rows"]]


def test_slp_14_an_order_needs_an_order_form_in_order(client, store):
    error = breaks(client, store, "SLP-14", CREATE, "Order", AccountId=sf("Account", "ACC-1201"), Description="valves")
    assert "no order form" in error["message"] and error["fields"] == ["AccountId"]
    error = breaks(client, store, "SLP-14, OFC-2, OFC-3", CREATE, "Order", AccountId=sf("Account", "ACC-1252"), Description="v")
    assert "ORF-1902" in error["message"]
    for account in ("ACC-1251", "ACC-1253", "ACC-1254", "ACC-1255"):  # in order, a control point, disagree, silent
        create(client, "Order", AccountId=sf("Account", account), Description="valves")
    breaks(client, store, "SLP-14", UPDATE, "Order", "BKO-9001", AccountId=sf("Account", "ACC-1201"))
    every_read_answers(client, store, account_id="ACC-1251")


# ------------------------------------------------------------------ delete
@pytest.mark.parametrize("name, key, points", [
    ("Account", "ACC-1215", "subsidiary account: 1 (ACC-1206)"), ("Account", "ACC-1601", "booked order"),
    ("Account", "ACC-1261", "subscription"), ("Account", "ACC-1261", "case"), ("Account", "ACC-1661", "customer reference"),
    ("Account", "ACC-1204", "deal registration"), ("Account", "ACC-1623", "content brief"),
    ("Account", "ACC-1661", "case study request"), ("Account", "ACC-1231", "company signal of marketing: 8 (SGW-6325"),
    ("Account", "ACC-1251", "order form: 1 (ORF-1901)"), ("Account", "ACC-1671", "meeting note"),
    ("Opportunity", "OPP-1511", "campaign"), ("Opportunity", "OPP-1512", "calendar meeting: 1 (CAL-4412)"),
    ("Opportunity", "OPP-1621", "commission statement"), ("Opportunity", "OPP-1633", "battlecard"),
    ("Opportunity", "OPP-1661", "request document"), ("Opportunity", "OPP-1543", "deal approval: 1 (DAP-1833)"),
    ("Opportunity", "OPP-1601", "activity"), ("Quote", "QUO-1831", "order form: 1 (ORF-1901)"),
    ("Quote", "QUO-1862", "deal approval: 1 (DAP-1862)"), ("Contact", "CON-1352", "order form: 1 (ORF-1902)"),
    ("Contact", "CON-1331", "opportunity: 1 (OPP-1501)")])
def test_a_record_others_point_at_is_not_deleted(client, store, name, key, points):
    if (key, points) == ("OPP-1601", "activity") and not any(
            a["opportunity_id"] == key for a in store.data["sl_activities"].values()):
        create(client, "Task", TaskSubtype="Call", WhatId=sf("Opportunity", key))
    error = refused(client, store, DELETE, name, key)
    assert error["errorCode"] == "DELETE_FAILED" and points in error["message"] and key in error["message"]


def test_every_reference_of_the_company_is_on_the_list(store):
    """No record set of the company points at one of the four kinds in a field that a delete would not look at."""
    known = {(s, path) for places in rules.POINTS_AT.values() for s, path, _ in places}
    own = {k for s in ("sl_accounts", "sl_opportunities", "sl_quotes", "sl_contacts") for k in store.data[s]}

    def leaves(value, path):
        if isinstance(value, dict):
            for k, v in value.items():
                yield from leaves(v, f"{path}.{k}" if path else k)
        elif isinstance(value, list):
            for v in value:
                yield from leaves(v, path)
        elif isinstance(value, str) and value in own:
            yield path

    found = {(s, path) for s, records in store.data.items() if isinstance(records, dict)
             for rec in records.values() for path in leaves(rec, "") if path != "id"}
    assert found and found <= known


def test_what_nothing_points_at_is_deleted(client, store):
    task = next(k for k, a in store.data["sl_activities"].items() if a["kind"] == "call")
    event = next(k for k, a in store.data["sl_activities"].items() if a["kind"] == "meeting")
    for name, key, record_set in (("Lead", "LD-1001", "sl_leads"), ("Task", task, "sl_activities"),
                                  ("Event", event, "sl_activities"), ("Note", "MTN-2801", "sl_meeting_notes"),
                                  ("Case", "CASE-4601", "sl_support_cases"), ("Order", "BKO-2401", "sl_booked_orders"),
                                  ("Quote", "QUO-1801", "sl_quotes")):
        if name == "Quote":  # the deal at negotiate needs a sent one: first another
            breaks(client, store, "RC-1", DELETE, name, key)
            create(client, "Quote", OpportunityId=sf("Opportunity", "OPP-1501"), ExpirationDate=MONTH_ON, Status="sent")
        held = copy.deepcopy(store.data[record_set])
        assert delete(client, name, key) == key
        assert store.data[record_set] == {k: v for k, v in held.items() if k != key}
        assert read(client, name, key) is None
        assert refused(client, store, DELETE, name, key)["errorCode"] == "NOT_FOUND"
        assert key in client.get("/admin/changes", headers=H).json()["record_sets"][record_set]["removed"]
    assert listed(client, "leads", "LD-1001") is None and listed(client, "quotes", "QUO-1801") is None
    assert raw(client, "soqlQuery", {"query": "SELECT Id FROM QuoteLineItem WHERE QuoteId = '" + sf("Quote", "QUO-1801") + "'"})[
        "result"]["content"][0]["text"].count("QuoteLineItem") == 0
    every_read_answers(client, store, account_id="ACC-1231", opportunity_id="OPP-1501")


def test_an_account_a_contact_and_a_deal_are_deleted_from_the_end_up(client, store):
    deal = new_deal(client)
    account, contact = (store.data["sl_opportunities"][deal][f] for f in ("account_id", "primary_contact_id"))
    for name, key in (("Account", account), ("Contact", contact)):
        assert refused(client, store, DELETE, name, key)["errorCode"] == "DELETE_FAILED"
    new_line(client, deal)
    for name, key in (("Opportunity", deal), ("Contact", contact), ("Account", account)):
        delete(client, name, key)
    assert listed(client, "accounts", account) is None and listed(client, "opportunities", deal) is None
    assert read(client, "OpportunityLineItem", f"{deal}-1") is None


# ------------------------------------------------------------------ the related tools
def test_a_related_record_is_changed_up_and_down(client, store):
    account = store.data["sl_contacts"]["CON-1331"]["account_id"]
    assert applied(client, UPDATE_RELATED, "Contact", "CON-1331", {"BillingCity": "Tallowby"}, "Account") == account
    assert listed(client, "accounts", account)["town"] == "Tallowby"
    assert applied(client, UPDATE_RELATED, "Opportunity", "OPP-1501", {"Rebate__c": "2%"}, "Quotes") == "QUO-1801"
    assert applied(client, UPDATE_RELATED, "Quote", "QUO-1801", {"BillingCity": "Vessa"}, "Opportunity/Account") == account
    assert applied(client, UPDATE_RELATED, "Opportunity", "OPP-1503", {"Quantity": 2}, "OpportunityLineItems") == "OPP-1503-1"
    rec = store.data["sl_opportunities"]["OPP-1503"]
    assert rec["lines"][0]["quantity"] == 2 and rec["amount"] == 2 * rec["lines"][0]["unit_price"]


def test_a_related_record_is_deleted(client, store):
    deal = new_deal(client)
    note = create(client, "Note", ParentId=sf("Opportunity", deal), Body="x")
    assert applied(client, DELETE_RELATED, "Opportunity", deal, path="Notes") == note
    assert note not in store.data["sl_meeting_notes"]
    assert applied(client, DELETE_RELATED, "Account", "ACC-9001", path="Opportunities") == deal
    error = refused(client, store, DELETE_RELATED, "Contact", "CON-1331", path="Account")
    assert error["errorCode"] == "DELETE_FAILED"


@pytest.mark.parametrize("name, key, path, code, words", [
    ("Opportunity", "OPP-1503", "Quotes", "NOT_FOUND", "0 records"),
    ("Opportunity", "OPP-1501", "OpportunityLineItems", "INVALID_OPERATION", "2 records"),
    ("Opportunity", "OPP-1501", "OpportunityLineItems/Product2", "INVALID_OPERATION", "2 records"),
    ("Opportunity", "OPP-1501", "Nothing", "NOT_FOUND", "OpportunityLineItems"),
    ("Opportunity", "OPP-1501", "Quotes/", "INVALID_FIELD", "empty step"),
    ("Opportunity", "OPP-1501", "Owner", "INSUFFICIENT_ACCESS_OR_READONLY", "User"),
    ("Opportunity", "006000000009999", "Quotes", "NOT_FOUND", "no record")])
def test_a_path_that_does_not_reach_one_record(client, store, name, key, path, code, words):
    for tool, body in ((UPDATE_RELATED, {"Name": "X"}), (DELETE_RELATED, None)):
        error = refused(client, store, tool, name, key, body, path)
        assert error["errorCode"] == code and words in error["message"]


def test_a_path_that_reaches_several_names_at_most_ten(client, store):
    account = new_account(client)
    for n in range(12):
        create(client, "Note", ParentId=sf("Account", account), Body=f"note {n}")
    error = refused(client, store, DELETE_RELATED, "Account", account, path="Notes")
    assert "12 records" in error["message"] and len(re.findall(r"002\w{15}", error["message"])) == 10


def test_the_related_tools_keep_the_same_rules(client, store):
    error = refused(client, store, UPDATE_RELATED, "Quote", "QUO-1801", {"StageName": "qualify"}, "Opportunity")
    assert (error["errorCode"], error["fields"]) == (RULE, ["StageName"]) and error["message"].startswith("RC-4")


# ------------------------------------------------------------------ the servers, the notes, the reset
def test_a_server_runs_only_its_own_tools(client, store):
    held = copy.deepcopy(store.data)
    body = {"sobject-name": "Account", "body": {"Name": "X"}}
    one = {"sobject-name": "Lead", "id": sf("Lead", "LD-1001")}
    path = {"sobject-name": "Contact", "id": sf("Contact", "CON-1331"), "relationship-path": "Account"}
    calls = {CREATE: body, UPDATE: {**one, "body": {"Title": "X"}}, UPDATE_RELATED: {**path, "body": {"Name": "X"}},
             DELETE: one, DELETE_RELATED: path}
    may = {"sobject-reads": set(), "sobject-mutations": {CREATE, UPDATE, UPDATE_RELATED}, "sobject-deletes": {DELETE, DELETE_RELATED}}
    for server, tools in may.items():
        for tool, args in calls.items():
            if tool not in tools:
                assert "Unknown tool" in raw(client, tool, args, SERVERS[server])["error"]["message"]
    for tool, args in calls.items():
        assert raw(client, tool, args, f"{MCP}?effects=read")["result"]["isError"] is True
    assert store.data == held
    applied(client, CREATE, "Account", body={"Name": "X"}, url=SERVERS["sobject-mutations"])
    applied(client, DELETE, "Account", "ACC-9001", url=SERVERS["sobject-deletes"])
    assert last_call(client)["server"] == "sobject-deletes"


def test_a_reset_takes_every_change_away(client, store):
    held = copy.deepcopy(store.data)
    negotiated(client)
    update(client, "Account", "ACC-1201", Name="Other")
    update(client, "Lead", "LD-1411", OwnerId=EMP(3351))
    delete(client, "QuoteLineItem", "QUO-1861-1")
    delete(client, "Note", "MTN-2801")
    changed = client.get("/admin/changes", headers=H).json()
    assert changed["changed"] and set(changed["changed_by"]) == {"sales"}
    assert client.post("/admin/reset/sales", headers=H).status_code == 200
    assert store.data == held and not store.counters
    assert client.get("/admin/changes", headers=H).json()["changed"] is False
    assert new_account(client) == "ACC-9001"


def test_the_whole_sales_system_reads_after_a_day_of_changes(client, store, monkeypatch):
    deal, quote = negotiated(client)
    update(client, "Opportunity", deal, StageName="closed won", Close_Reason__c="price", CloseDate=TODAY)
    for name, body in made(client).items():
        if name != "Account":
            create(client, name, **body)
    update(client, "Opportunity", "OPP-1541", StageName="closed won", Close_Reason__c="relationship")
    update(client, "Opportunity", "OPP-1621", OwnerId=EMP(3352), CloseDate="2026-10-05")
    update(client, "Account", "ACC-1204", OwnerId=None, BillingCity=None)
    delete(client, "Lead", "LD-1001")
    for key in store.data["sl_quotes"]:
        every_read_of_a_quote(client, store, key)
    monkeypatch.delitem(SETS, "quote_id")
    every_read_answers(client, store)  # every lead, account, deal, order form and statement, and every list
    for (record_set, checks) in rules.READS.items():
        for key in store.data[record_set]:
            for check in checks:
                assert check(store.data, store.data[record_set][key], TODAY)["rows"]
