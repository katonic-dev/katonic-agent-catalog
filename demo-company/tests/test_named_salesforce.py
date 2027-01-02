"""The six tools of the Salesforce door that read, tried through the door's MCP address on the real seed.

Every expected value comes from the company's own records (the plain API of the sales system, or the store), never
from what the door answered. The query and search languages have their own tests on a small made-up org.
"""

import asyncio
import copy
import json
import re
import threading
import time

import httpx
import pytest
import uvicorn
from fastapi.testclient import TestClient
from mcp import ClientSession
from mcp.client.sse import sse_client
from mcp.client.streamable_http import streamable_http_client

import company_demo.named as named
from company_demo.named import load_spec
from company_demo.named.salesforce.ids import PREFIXES, to_sf
from company_demo.named.salesforce.objects import DEFAULT_USER
from conftest import H, KEY, create_app, free_port, make_env

SPEC = load_spec("salesforce")
BASE = "/sales/salesforce"
MCP = f"{BASE}/mcp"
SERVERS = {s["id"]: f"{BASE}/{s['path']}" for s in SPEC["servers"]}
READS = ["getObjectSchema", "soqlQuery", "find", "getUserInfo", "listRecentSobjectRecords", "getRelatedRecords"]
API = "/services/data/v67.0/sobjects"
MADE_UP_ID = "001000000009999"  # the form of an account's id, and no such account

# object -> (key prefix, how many the company has, counted in its own record sets)
TABLE = {
    "User": ("005", lambda d: len(d["rg_employees"])),
    "Account": ("001", lambda d: len(d["sl_accounts"])),
    "Contact": ("003", lambda d: len(d["sl_contacts"])),
    "Lead": ("00Q", lambda d: len(d["sl_leads"])),
    "Opportunity": ("006", lambda d: len(d["sl_opportunities"])),
    "OpportunityLineItem": ("00k", lambda d: sum(len(o["lines"]) for o in d["sl_opportunities"].values())),
    "OpportunityContactRole": ("00K", lambda d: sum(1 for o in d["sl_opportunities"].values() if o["primary_contact_id"])),
    "OpportunityHistory": ("008", lambda d: sum(len(o["stage_history"]) for o in d["sl_opportunities"].values())),
    "Product2": ("01t", lambda d: len(d["sl_products"])),
    "Pricebook2": ("01s", lambda d: 1),
    "PricebookEntry": ("01u", lambda d: len(d["sl_price_book"])),
    "Quote": ("0Q0", lambda d: len(d["sl_quotes"])),
    "QuoteLineItem": ("0QL", lambda d: sum(len(q["lines"]) for q in d["sl_quotes"].values())),
    "Task": ("00T", lambda d: sum(1 for a in d["sl_activities"].values() if a["kind"] in ("call", "email"))),
    "Event": ("00U", lambda d: len(d["sl_calendar_meetings"]) + sum(
        1 for a in d["sl_activities"].values() if a["kind"] == "meeting" or "visit" in a["kind"])),
    "Note": ("002", lambda d: len(d["sl_meeting_notes"])),
    "Case": ("500", lambda d: len(d["sl_support_cases"])),
    "Order": ("801", lambda d: len(d["sl_booked_orders"])),
}


@pytest.fixture(scope="module")
def app():
    return create_app(make_env())


@pytest.fixture(scope="module")
def client(app):
    return TestClient(app)


@pytest.fixture(scope="module")
def data(app):
    return app.state.ctx.store.data


def rpc(client, url, method, params=None, headers=H):
    return client.post(url, headers=headers, json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}})


def raw(client, tool, args=None, url=MCP):
    reply = rpc(client, url, "tools/call", {"name": tool, "arguments": {} if args is None else args})
    assert reply.status_code == 200, reply.text
    return reply.json()


def ask(client, tool, args=None, url=MCP):
    """The value a tool answered with."""
    reply = raw(client, tool, args, url)
    assert "result" in reply, reply
    assert not reply["result"].get("isError"), reply["result"]["content"][0]["text"]
    assert reply["result"]["_meta"] == {"demo_data": True}
    return json.loads(reply["result"]["content"][0]["text"])


def refused(client, tool, args=None, url=MCP):
    """(error code, message) of a call the tool refused in the product's own shape."""
    reply = raw(client, tool, args, url)
    assert "result" in reply, reply
    assert reply["result"].get("isError") is True, reply["result"]["content"][0]["text"][:300]
    payload = json.loads(reply["result"]["content"][0]["text"])
    assert isinstance(payload, list) and len(payload) == 1
    assert payload[0]["message"].strip()
    return payload[0]["errorCode"], payload[0]["message"]


def soql(client, query, url=MCP):
    return ask(client, "soqlQuery", {"query": query}, url)


def related(client, name, record_id, path, url=MCP):
    return ask(client, "getRelatedRecords", {"sobject-name": name, "id": record_id, "relationship-path": path}, url)


def not_related(client, name, record_id, path):
    return refused(client, "getRelatedRecords", {"sobject-name": name, "id": record_id, "relationship-path": path})


def recent(client, name, user=None):
    return ask(client, "listRecentSobjectRecords", {"sobject-name": name}, MCP + (f"?user={user}" if user else ""))


def keys(answer):
    return [r["External_Id__c"] for r in answer["records"]]


def is_layout(answer, name):
    """The layout of a query result, for records of one object."""
    assert list(answer) == ["totalSize", "done", "records"]
    assert answer["done"] is True and answer["totalSize"] == len(answer["records"])
    for record in answer["records"]:
        assert next(iter(record)) == "attributes"
        assert record["attributes"] == {"type": name, "url": f"{API}/{name}/{record['Id']}"}


def plain(client, what):
    return {r["id"]: r for r in client.get(f"/sales/{what}", headers=H).json()["items"]}


def mark(client):
    assert client.post("/admin/mark", headers=H).status_code == 200


def noted(client):
    items = client.get("/admin/calls", params={"since": "mark"}, headers=H).json()["items"]
    return [c for c in items if c.get("door") == "salesforce"]


READ_ARGS = {
    "getObjectSchema": {"object-name": "Account"},
    "soqlQuery": {"query": "SELECT Id, Name FROM Account LIMIT 3"},
    "find": {"search": "FIND {Pellworth} IN NAME FIELDS RETURNING Account(Id, Name)"},
    "getUserInfo": {},
    "listRecentSobjectRecords": {"sobject-name": "Account"},
    "getRelatedRecords": {"sobject-name": "Account", "id": to_sf("Account", "ACC-1204"), "relationship-path": "Contacts"},
}


# ------------------------------------------------------------ the servers and their tools

@pytest.mark.parametrize("server", SPEC["servers"], ids=lambda s: s["id"])
def test_each_server_lists_exactly_the_tools_of_the_spec(client, server):
    urls = [SERVERS[server["id"]]] + ([MCP, BASE] if server["id"] == SPEC["default_server"] else [])
    for url in urls:
        tools = rpc(client, url, "tools/list").json()["result"]["tools"]
        assert [t["name"] for t in tools] == server["tools"]
        for tool in tools:
            spec = SPEC["tools"][tool["name"]]
            assert tool["inputSchema"] == spec["inputSchema"] and tool["description"] == spec["description"]
            assert tool.get("title") == spec["title"]
            if spec["effect"] == "read":
                assert tool["annotations"] == {"readOnlyHint": True, "openWorldHint": False}
            else:
                assert tool["annotations"] == {"readOnlyHint": False, "destructiveHint": True, "openWorldHint": False}
        started = rpc(client, url, "initialize", {"protocolVersion": "2025-06-18"}).json()["result"]
        assert started["serverInfo"] == server["server_info"]
        words = started["instructions"]
        assert "simulated" in words.lower() and server["name"] in words
        assert "It is not Salesforce" in words
        assert "not affiliated with or endorsed by Salesforce, Inc." in words


def test_the_servers_that_only_read_list_no_tool_that_changes(client):
    changes = {n for n, t in SPEC["tools"].items() if t["effect"] == "change"}
    assert len(changes) == 5
    for url in (SERVERS["sobject-reads"], f"{MCP}?effects=read"):
        assert [t["name"] for t in rpc(client, url, "tools/list").json()["result"]["tools"]] == READS
    for tool in changes:
        reply = raw(client, tool, {}, SERVERS["sobject-reads"])
        assert reply["error"] == {"code": -32602, "message": f"Unknown tool {tool}"}


@pytest.mark.parametrize("server", SPEC["servers"], ids=lambda s: s["id"])
def test_every_read_tool_answers_where_it_is_listed_and_nowhere_else(client, server):
    for tool in READS:
        if tool in server["tools"]:
            assert ask(client, tool, READ_ARGS[tool], SERVERS[server["id"]]) == ask(client, tool, READ_ARGS[tool])
        else:
            assert raw(client, tool, READ_ARGS[tool], SERVERS[server["id"]])["error"]["code"] == -32602


# ------------------------------------------------------------ getObjectSchema

INDEX_KEYS = {"name", "label", "labelPlural", "keyPrefix", "custom", "description", "createable", "updateable",
              "deletable", "parents", "children"}
DESCRIBE_KEYS = {"name", "label", "labelPlural", "keyPrefix", "custom", "createable", "updateable", "deletable",
                 "queryable", "searchable", "fields", "childRelationships", "guidance"}
FIELD_KEYS = {"name", "label", "type", "nillable", "createable", "updateable", "filterable", "sortable", "nameField",
              "picklistValues", "referenceTo", "relationshipName", "inlineHelpText"}


def test_the_list_of_objects_holds_the_whole_table(client):
    answer = ask(client, "getObjectSchema")
    assert list(answer) == ["objects"]
    objects = {o["name"]: o for o in answer["objects"]}
    assert len(objects) == len(answer["objects"])
    assert len({o["keyPrefix"] for o in objects.values()}) == len(objects)
    for name, (prefix, _) in TABLE.items():
        assert objects[name]["keyPrefix"] == prefix and objects[name]["custom"] is False, name
    for name, o in objects.items():
        assert INDEX_KEYS <= set(o), name
        assert o["description"].strip() and o["label"] and o["labelPlural"]
        assert o["custom"] == name.endswith("__c")
        for flag in ("createable", "updateable", "deletable"):
            assert isinstance(o[flag], bool)
        assert isinstance(o["parents"], list) and isinstance(o["children"], list)
    assert "Contacts" in json.dumps(objects["Account"]["children"])
    assert "Account" in json.dumps(objects["Contact"]["parents"])
    for name in ("Product2", "Pricebook2", "PricebookEntry", "User", "OpportunityHistory"):
        assert not (objects[name]["createable"] or objects[name]["updateable"] or objects[name]["deletable"]), name


EXPECTED_FIELDS = {
    "Account": {"Name": "string", "Website": "url", "BillingCity": "string", "BillingCountry": "string",
                "OwnerId": "reference", "ParentId": "reference", "CreatedDate": "datetime"},
    "Opportunity": {"AccountId": "reference", "Name": "string", "OwnerId": "reference", "StageName": "picklist",
                    "Amount": "currency", "CloseDate": "date", "ForecastCategoryName": "picklist",
                    "LeadSource": "picklist", "NextStep": None, "IsClosed": "boolean", "IsWon": "boolean"},
    "Lead": {"Company": "string", "Title": "string", "Email": "email", "Website": "url", "City": "string",
             "Country": "string", "Industry": None, "NumberOfEmployees": "int", "LeadSource": "picklist",
             "Status": "picklist", "OwnerId": "reference", "Description": None, "CreatedDate": "datetime"},
    "Quote": {"OpportunityId": "reference", "AccountId": "reference", "Status": "picklist", "ExpirationDate": "date"},
}
CHILDREN = {
    "Account": {"Contacts": ("Contact", "AccountId"), "Opportunities": ("Opportunity", "AccountId"),
                "Cases": ("Case", "AccountId"), "Orders": ("Order", "AccountId"),
                "ChildAccounts": ("Account", "ParentId"), "Tasks": ("Task", "WhatId"), "Events": ("Event", "WhatId"),
                "Notes": ("Note", "Account__c")},  # ParentId of a note points at its opportunity
    "Opportunity": {"OpportunityLineItems": ("OpportunityLineItem", "OpportunityId"),
                    "OpportunityContactRoles": ("OpportunityContactRole", "OpportunityId"),
                    "OpportunityHistories": ("OpportunityHistory", "OpportunityId"), "Quotes": ("Quote", "OpportunityId"),
                    "Tasks": ("Task", "WhatId"), "Events": ("Event", "WhatId"), "Notes": ("Note", "ParentId")},
    "Lead": {},
    "Quote": {"QuoteLineItems": ("QuoteLineItem", "QuoteId")},
}


def test_every_object_is_described_in_the_whole_layout(client):
    listed = {o["name"]: o for o in ask(client, "getObjectSchema")["objects"]}
    for name, short in listed.items():
        about = ask(client, "getObjectSchema", {"object-name": name})
        assert DESCRIBE_KEYS <= set(about), name
        for key in ("name", "label", "labelPlural", "keyPrefix", "custom", "createable", "updateable", "deletable"):
            assert about[key] == short[key], (name, key)
        assert about["queryable"] is True and isinstance(about["searchable"], bool)
        fields = {f["name"]: f for f in about["fields"]}
        assert len(fields) == len(about["fields"])
        assert about["fields"][0]["name"] == "Id" and fields["Id"]["type"] == "id"
        assert "External_Id__c" in fields and fields["External_Id__c"]["filterable"] is True
        assert sum(f["nameField"] for f in about["fields"]) <= 1
        for f in about["fields"]:
            where = (name, f["name"])
            assert FIELD_KEYS <= set(f), where
            for key in ("nillable", "createable", "updateable", "filterable", "sortable", "nameField"):
                assert isinstance(f[key], bool), where
            for value in f["picklistValues"]:
                assert set(value) == {"value", "label", "active"} and value["active"] is True, where
            assert bool(f["picklistValues"]) == (f["type"] == "picklist"), where
            assert bool(f["referenceTo"]) == (f["type"] == "reference"), where
            assert bool(f["relationshipName"]) == (f["type"] == "reference"), where
            assert set(f["referenceTo"]) <= set(listed), where
        for child in about["childRelationships"]:
            assert {"childSObject", "field", "relationshipName"} <= set(child)
            theirs = {f["name"]: f for f in ask(client, "getObjectSchema", {"object-name": child["childSObject"]})["fields"]}
            assert name in theirs[child["field"]]["referenceTo"]
        assert isinstance(about["guidance"], list) and all(isinstance(g, str) for g in about["guidance"])


@pytest.mark.parametrize("name", list(EXPECTED_FIELDS))
def test_the_fields_and_children_the_brief_names_are_described(client, name):
    about = ask(client, "getObjectSchema", {"object-name": name})
    fields = {f["name"]: f for f in about["fields"]}
    for field, kind in EXPECTED_FIELDS[name].items():
        assert field in fields, field
        assert kind in (None, fields[field]["type"]), (field, fields[field]["type"])
    children = {c["relationshipName"]: (c["childSObject"], c["field"]) for c in about["childRelationships"]}
    for relationship, target in CHILDREN[name].items():
        assert children[relationship] == target


def test_the_picklists_hold_the_company_words(client, data):
    def values(name, field):
        about = ask(client, "getObjectSchema", {"object-name": name})
        return {v["value"] for f in about["fields"] if f["name"] == field for v in f["picklistValues"]}
    deals = data["sl_opportunities"].values()
    assert {d["stage"] for d in deals} <= values("Opportunity", "StageName")
    assert {d["lead_source"] for d in deals} <= values("Opportunity", "LeadSource")
    assert {d["state"] for d in data["sl_leads"].values()} <= values("Lead", "Status")
    assert {d["state"] for d in data["sl_quotes"].values()} <= values("Quote", "Status")


def test_a_custom_object_is_described_and_queried(client, data):
    custom = [o["name"] for o in ask(client, "getObjectSchema")["objects"] if o["custom"]]
    assert custom, "the org has no custom object"
    held = {key for rows in data.values() if isinstance(rows, dict) for key in rows}
    for name in custom:
        about = ask(client, "getObjectSchema", {"object-name": name.lower()})
        assert about["name"] == name and about["custom"] is True and re.fullmatch(r"a\d\d", about["keyPrefix"])
        answer = soql(client, f"SELECT Id, External_Id__c FROM {name}")
        is_layout(answer, name)
        assert answer["totalSize"] > 0
        for record in answer["records"]:
            assert record["Id"].startswith(about["keyPrefix"])
            assert record["External_Id__c"] in held


def test_object_names_are_read_without_regard_to_case(client):
    for given in ("opportunity", "OPPORTUNITY", "oPPortunity"):
        assert ask(client, "getObjectSchema", {"object-name": given}) == ask(
            client, "getObjectSchema", {"object-name": "Opportunity"})


def test_an_unknown_object_is_refused_with_a_message_that_helps(client):
    code, message = refused(client, "getObjectSchema", {"object-name": "Oportunity"})
    assert code == "NOT_FOUND" and "Oportunity" in message and "Opportunity" in message
    code, message = refused(client, "getObjectSchema", {"object-name": "Campaign"})
    assert code == "NOT_FOUND" and "Campaign" in message and "getObjectSchema" in message


def test_a_misspelt_object_name_in_capitals_is_told_the_close_one(client):
    code, message = refused(client, "getObjectSchema", {"object-name": "ACOUNT"})
    assert code == "NOT_FOUND" and "Close in spelling: Account" in message


def test_spaces_around_an_object_name_are_not_part_of_it(client):
    account = to_sf("Account", "ACC-1204")
    assert related(client, "  Account ", account, "Contacts") == related(client, "Account", account, "Contacts")
    code, message = not_related(client, " Acount ", account, "Contacts")
    assert code == "NOT_FOUND" and message.startswith("Acount is not an object of this org. Close in spelling: Account")
    code, message = not_related(client, "   ", account, "Contacts")
    assert code == "NOT_FOUND" and message.startswith("No object is named.")


def test_an_empty_object_name_is_read_as_left_out(client):
    for given in ("", "   "):
        assert ask(client, "getObjectSchema", {"object-name": given}) == ask(client, "getObjectSchema")


# ------------------------------------------------------------ soqlQuery

@pytest.mark.parametrize("name", list(TABLE))
def test_the_door_counts_as_many_records_as_the_company_has(client, data, name):
    count = TABLE[name][1](data)
    assert soql(client, f"SELECT COUNT() FROM {name}") == {"totalSize": count, "done": True, "records": []}
    answer = soql(client, f"SELECT Id FROM {name}")
    is_layout(answer, name)
    assert answer["totalSize"] == count
    ids = [r["Id"] for r in answer["records"]]
    assert len(set(ids)) == count and all(len(i) == 18 and i.startswith(TABLE[name][0]) for i in ids)


def test_an_opportunity_is_the_one_the_plain_api_gives(client):
    for key, deal in plain(client, "opportunities").items():
        answer = soql(client, "SELECT Id, Name, Amount, StageName, CloseDate, AccountId, OwnerId, IsClosed, IsWon, LeadSource"
                              f" FROM Opportunity WHERE External_Id__c = '{key}'")
        is_layout(answer, "Opportunity")
        (record,) = answer["records"]
        assert {k: v for k, v in record.items() if k != "attributes"} == {
            "Id": to_sf("Opportunity", key), "Name": deal["name"], "Amount": deal["amount"], "StageName": deal["stage"],
            "CloseDate": deal["close_date"], "AccountId": to_sf("Account", deal["account_id"]),
            "OwnerId": to_sf("User", deal["owner_id"]), "IsClosed": deal["state"] != "open",
            "IsWon": deal["state"] == "closed won", "LeadSource": deal["lead_source"]}


def test_accounts_and_quotes_are_the_ones_the_plain_api_gives(client):
    accounts = plain(client, "accounts")
    answer = soql(client, "SELECT External_Id__c, Name, Website, BillingCity, BillingCountry, OwnerId, CreatedDate FROM Account")
    assert set(keys(answer)) == set(accounts)
    for r in answer["records"]:
        a = accounts[r["External_Id__c"]]
        assert (r["Name"], r["BillingCity"], r["BillingCountry"]) == (a["name"], a["town"], a["country"])
        assert a["web_domain"] in r["Website"] and r["CreatedDate"].startswith(a["created_on"] + "T")
        assert r["OwnerId"] == (to_sf("User", a["owner_id"]) if a["owner_id"] else None)
    quotes = plain(client, "quotes")
    answer = soql(client, "SELECT External_Id__c, Status, ExpirationDate, AccountId FROM Quote")
    assert {r["External_Id__c"]: (r["Status"], r["ExpirationDate"], r["AccountId"]) for r in answer["records"]} == {
        k: (q["state"], q["valid_until"], to_sf("Account", q["account_id"])) for k, q in quotes.items()}


def test_a_parent_path_is_a_nested_record_or_null(client, data):
    deal = data["sl_opportunities"]["OPP-1531"]
    account, owner = data["sl_accounts"][deal["account_id"]], data["rg_employees"][deal["owner_id"]]
    (r,) = soql(client, "SELECT Name, Account.Name, Owner.Manager.Name FROM Opportunity"
                        " WHERE External_Id__c = 'OPP-1531'")["records"]
    assert r["Account"]["attributes"] == {"type": "Account", "url": f"{API}/Account/{to_sf('Account', account['id'])}"}
    assert r["Account"]["Name"] == account["name"]
    assert r["Owner"]["Manager"]["Name"] == data["rg_employees"][owner["manager_id"]]["name"]
    ownerless = {k for k, a in data["sl_accounts"].items() if a["owner_id"] is None}
    answer = soql(client, "SELECT External_Id__c, Owner.Name FROM Account WHERE OwnerId = null")
    assert set(keys(answer)) == ownerless and all(r["Owner"] is None for r in answer["records"])


def test_a_child_subquery_is_a_result_inside_the_record_or_null(client, data):
    answer = soql(client, "SELECT External_Id__c, (SELECT Id, Name FROM Contacts) FROM Account")
    assert answer["totalSize"] == len(data["sl_accounts"])
    for r in answer["records"]:
        mine = {c["name"] for c in data["sl_contacts"].values() if c["account_id"] == r["External_Id__c"]}
        if mine:
            is_layout(r["Contacts"], "Contact")
            assert {c["Name"] for c in r["Contacts"]["records"]} == mine
        else:
            assert r["Contacts"] is None


def test_an_aggregate_adds_up_the_company_records(client, data):
    by_stage = {}
    for deal in data["sl_opportunities"].values():
        count, total = by_stage.get(deal["stage"], (0, 0.0))
        by_stage[deal["stage"]] = (count + 1, total + deal["amount"])
    answer = soql(client, "SELECT StageName, COUNT(Id) deals, SUM(Amount) FROM Opportunity GROUP BY StageName")
    assert answer["totalSize"] == len(by_stage) and answer["done"] is True
    assert all(r["attributes"] == {"type": "AggregateResult"} for r in answer["records"])
    got = {r["StageName"]: (r["deals"], r["expr0"]) for r in answer["records"]}
    assert set(got) == set(by_stage)
    for stage, (count, total) in by_stage.items():
        assert got[stage] == (count, pytest.approx(total))


def test_ids_of_15_and_of_18_characters_are_both_accepted(client, data):
    long = to_sf("Account", "ACC-1204")
    for given in (long, long[:15]):
        (r,) = soql(client, f"SELECT Id, External_Id__c FROM Account WHERE Id = '{given}'")["records"]
        assert (r["Id"], r["External_Id__c"]) == (long, "ACC-1204")
        mine = {k for k, o in data["sl_opportunities"].items() if o["account_id"] == "ACC-1204"}
        assert set(keys(soql(client, f"SELECT External_Id__c FROM Opportunity WHERE AccountId IN ('{given}')"))) == mine
        assert related(client, "Account", given, "Contacts")["totalSize"] == sum(
            1 for c in data["sl_contacts"].values() if c["account_id"] == "ACC-1204")


@pytest.mark.parametrize("query, code", [
    ("SELECT TYPEOF What WHEN Account THEN Name END FROM Task", "MALFORMED_QUERY"),
    ("SELECT Id FROM Account WITH SECURITY_ENFORCED", "MALFORMED_QUERY"),
    ("SELECT Id FROM Account USING SCOPE mine", "MALFORMED_QUERY"),
    ("SELECT Id FROM Account FOR VIEW", "MALFORMED_QUERY"),
    ("SELECT Id FROM Account FOR UPDATE", "MALFORMED_QUERY"),
    ("SELECT COUNT(Id) FROM Opportunity GROUP BY ROLLUP(StageName)", "MALFORMED_QUERY"),
    ("SELECT COUNT(Id) FROM Opportunity GROUP BY CUBE(StageName)", "MALFORMED_QUERY"),
    ("SELECT toLabel(StageName) FROM Opportunity", "MALFORMED_QUERY"),
    ("SELECT FORMAT(Amount) FROM Opportunity", "MALFORMED_QUERY"),
    ("SELECT convertCurrency(Amount) FROM Opportunity", "MALFORMED_QUERY"),
    ("SELECT Id FROM Account WHERE DISTANCE(BillingAddress, GEOLOCATION(1,2), 'km') < 5", "MALFORMED_QUERY"),
    ("SELECT Id FROM Campaign", "INVALID_TYPE"),
    ("SELECT Id, Amont FROM Opportunity", "INVALID_FIELD"),
    ("SELECT Id FROM Opportunity WHERE Amont > 1", "INVALID_FIELD"),
    ("SELECT * FROM Account", "MALFORMED_QUERY"),
    ("SELECT Id Account", "MALFORMED_QUERY"),
    ("", "MALFORMED_QUERY"),
    ("   ", "MALFORMED_QUERY"),
])
def test_what_the_query_language_here_does_not_know_is_refused(client, query, code):
    assert refused(client, "soqlQuery", {"query": query})[0] == code


def test_a_refused_field_names_the_closest_ones(client):
    message = refused(client, "soqlQuery", {"query": "SELECT Amont FROM Opportunity"})[1]
    assert "Amont" in message and "Amount" in message


# ------------------------------------------------------------ find

def test_a_company_is_found_by_a_word_of_its_name(client, data):
    mine = {k for k, a in data["sl_accounts"].items() if "hexworthy" in a["name"].lower()}
    assert mine
    answer = ask(client, "find", {"search": "FIND {hexworthy} IN NAME FIELDS RETURNING Account(Id, Name, External_Id__c)"})
    assert list(answer) == ["searchRecords"]
    assert {r["External_Id__c"] for r in answer["searchRecords"]} == mine
    for r in answer["searchRecords"]:
        assert list(r) == ["attributes", "Id", "Name", "External_Id__c"]
        assert r["attributes"] == {"type": "Account", "url": f"{API}/Account/{r['Id']}"}
        assert r["Name"] == data["sl_accounts"][r["External_Id__c"]]["name"]


def test_a_search_without_returning_goes_over_every_object_and_gives_ids(client):
    answer = ask(client, "find", {"search": "FIND {Hexworthy}"})
    kinds = {r["attributes"]["type"] for r in answer["searchRecords"]}
    assert {"Account", "Opportunity"} <= kinds
    assert all(list(r) == ["attributes", "Id"] for r in answer["searchRecords"])
    assert ask(client, "find", {"search": "FIND {zzqqxx}"}) == {"searchRecords": []}


def test_a_search_over_several_objects_with_a_condition(client, data):
    answer = ask(client, "find", {"search": "FIND {Hexworthy} IN ALL FIELDS RETURNING Account(Name),"
                                            " Opportunity(External_Id__c, Amount WHERE Amount > 20000 ORDER BY Amount DESC LIMIT 5)"})
    deals = [r for r in answer["searchRecords"] if r["attributes"]["type"] == "Opportunity"]
    assert "OPP-1531" in {r["External_Id__c"] for r in deals}
    for r in deals:
        assert r["Amount"] == data["sl_opportunities"][r["External_Id__c"]]["amount"] > 20000
    assert [r["Amount"] for r in deals] == sorted((r["Amount"] for r in deals), reverse=True)


@pytest.mark.parametrize("search", ["", "Hexworthy", "FIND Hexworthy", "FIND {Hexworthy", "FIND {}",
                                    "FIND {Hexworthy} IN SIDEBAR FIELDS", "FIND {Hexworthy} RETURNING",
                                    "FIND {Hexworthy} RETURNING Account(Id", "FIND {Hexworthy} WITH SNIPPET"])
def test_a_malformed_search_is_refused(client, search):
    assert refused(client, "find", {"search": search})[0] == "MALFORMED_SEARCH"


# ------------------------------------------------------------ getUserInfo and the user of the address

def test_the_default_user_is_a_representative_with_open_deals(client, data):
    assert any(o["owner_id"] == DEFAULT_USER and o["state"] == "open" for o in data["sl_opportunities"].values())
    assert ask(client, "getUserInfo") == ask(client, "getUserInfo", url=f"{MCP}?user={DEFAULT_USER}")


@pytest.mark.parametrize("key", [None, "EMP-3352", "EMP-3060"])
def test_the_user_is_the_employee_of_the_address(client, data, key):
    who = data["rg_employees"][key or DEFAULT_USER]
    info = ask(client, "getUserInfo", url=MCP + (f"?user={key}" if key else ""))
    assert info["user_id"] == to_sf("User", who["id"])
    assert info["name"] == who["name"] and info["title"] == who["title"]
    assert info["department"] == data["rg_departments"][who["department_id"]]["name"]
    boss = who["manager_id"] and data["rg_employees"][who["manager_id"]]
    assert info["manager"] == ({"id": to_sf("User", boss["id"]), "name": boss["name"]} if boss else None)
    assert info["role"] == data["rg_positions"][who["position_id"]]["title"]
    assert info["username"] == info["external_id"] == who["id"]
    assert (info["profile"], info["timezone"], info["locale"]) == ("Standard User", "UTC", "en_US")
    assert info["record"]["Id"] == info["user_id"]
    assert "email" not in info  # the company's record of an employee holds none
    assert info["local_time"] == "2026-11-30T00:00:00.000+0000"  # the company has a date and no clock
    assert "Tarnwell" in info["organization_name"]
    assert re.fullmatch(r"00D[0-9A-Za-z]{15}", info["organization_id"])


def test_there_is_an_employee_without_a_manager(data):
    assert data["rg_employees"]["EMP-3060"]["manager_id"] is None


@pytest.mark.parametrize("user", ["EMP-9999", "ACC-1201", "nobody"])
def test_a_user_who_is_no_employee_is_refused_on_every_tool(client, user):
    mark(client)
    for tool in READS:
        code, message = refused(client, tool, READ_ARGS[tool], f"{MCP}?user={user}")
        assert code == "INVALID_SESSION_ID" and user in message
    assert [(c["operation"], c["outcome"]) for c in noted(client)] == [(t, "refused") for t in READS]


# ------------------------------------------------------------ listRecentSobjectRecords

# object -> (record set, how a record names the user who owns it or wrote on it)
OWNER = {"Account": ("sl_accounts", lambda r: {r["owner_id"]}),
         "Opportunity": ("sl_opportunities", lambda r: {r["owner_id"], (r.get("close_reason") or {}).get("recorded_by")}),
         "Lead": ("sl_leads", lambda r: {r["owner_id"], r["qualified_by"]}),
         "Quote": ("sl_quotes", lambda r: {r["prepared_by"]}),
         "Note": ("sl_meeting_notes", lambda r: {r["written_by"]}),
         "Order": ("sl_booked_orders", lambda r: {r["booked_by"]})}


@pytest.mark.parametrize("name", list(OWNER))
def test_recent_records_are_those_the_user_owns_or_wrote(client, data, name):
    record_set, people = OWNER[name]
    seen = {}
    for user in ("EMP-3244", "EMP-3352", "EMP-3354", "EMP-3039", "EMP-3260", "EMP-3356", None):
        mine = {k for k, r in data[record_set].items() if (user or DEFAULT_USER) in people(r)}
        answer = recent(client, name, user)
        is_layout(answer, name)
        assert set(keys(answer)) == mine and len(mine) == answer["totalSize"] <= 200
        seen[user] = mine
    assert len({frozenset(mine) for mine in seen.values()}) > 1


def test_a_user_only_named_on_a_record_did_not_write_it(client, data):
    asked = {k for k, q in data["sl_quotes"].items() if q["approver_id"] == "EMP-3039" != q["prepared_by"]}
    shared = {k for k, o in data["sl_opportunities"].items() if (o.get("split") or {}).get("with") == "EMP-3244" != o["owner_id"]}
    assert asked and shared
    assert not asked & set(keys(recent(client, "Quote", "EMP-3039")))
    assert not shared & set(keys(recent(client, "Opportunity", "EMP-3244")))


def test_recent_records_without_an_owner_follow_the_record_they_hang_on(client, data):
    for user in ("EMP-3244", "EMP-3352", "EMP-3043"):
        accounts = {k for k, a in data["sl_accounts"].items() if a["owner_id"] == user}
        assert set(keys(recent(client, "Contact", user))) == {
            k for k, c in data["sl_contacts"].items() if c["account_id"] in accounts}
        assert set(keys(recent(client, "Case", user))) == {
            k for k, c in data["sl_support_cases"].items() if c["account_id"] in accounts or c.get("closed_by") == user}
        assert set(keys(recent(client, "OpportunityLineItem", user))) == {
            f"{k}-{n}" for k, o in data["sl_opportunities"].items() if o["owner_id"] == user
            for n in range(1, len(o["lines"]) + 1)}
    assert recent(client, "Case", "EMP-3244")["totalSize"] and recent(client, "Case", "EMP-3043")["totalSize"]


def test_what_nobody_owns_is_nobody_s_recent_record(client):
    for name in ("Product2", "Pricebook2", "PricebookEntry"):
        assert recent(client, name) == {"totalSize": 0, "done": True, "records": []}


def test_recent_accounts_come_newest_first(client, data):
    dates = [max([a["created_on"]] + [h["changed_on"] for h in a.get("owner_history") or []])
             for a in (data["sl_accounts"][k] for k in keys(recent(client, "Account", "EMP-3351")))]
    assert dates == sorted(dates, reverse=True) and len(set(dates)) > 1


def test_recent_notes_and_orders_come_newest_first(client, data):
    for name, field, user in (("Note", "written_on", "EMP-3260"), ("Order", "booked_on", "EMP-3356"),
                              ("Quote", "dated", "EMP-3352")):
        dates = [data[OWNER[name][0]][k][field] for k in keys(recent(client, name, user))]
        assert len(dates) > 1 and dates == sorted(dates, reverse=True)


def test_recent_activities_are_those_the_user_recorded(client, data):
    for user in {a["recorded_by"] for a in data["sl_activities"].values()}:
        mine = {k for k, a in data["sl_activities"].items() if a["recorded_by"] == user}
        got = set(keys(recent(client, "Task", user))) | {k for k in keys(recent(client, "Event", user)) if k[:3] == "ACT"}
        assert got == mine


def test_recent_answers_hold_at_most_200_records():
    app = create_app(make_env())
    leads = app.state.ctx.store.data["sl_leads"]
    for i in range(250):
        lead = copy.deepcopy(leads["LD-1001"])
        lead.update(id=f"LD-{7000 + i}", owner_id="EMP-3351", received_at=f"2026-11-{1 + i % 28:02d}T10:00",
                    qualified_by=None, qualified_at=None, consent=None)
        leads[lead["id"]] = lead
    answer = recent(TestClient(app), "Lead", "EMP-3351")
    assert answer["totalSize"] == 200
    dates = [leads[k]["received_at"] for k in keys(answer)]
    assert dates == sorted(dates, reverse=True)


def test_a_date_ahead_does_not_make_a_record_recent(client, data):
    answer = recent(client, "Opportunity", "EMP-3351")
    dates = [r["LastModifiedDate"] for r in answer["records"] if r["CloseDate"] > "2026-11-30"]
    assert len(dates) > 1 and dates == sorted(dates, reverse=True)


def test_recent_records_of_an_unknown_object_are_refused(client):
    code, message = refused(client, "listRecentSobjectRecords", {"sobject-name": "Accounts"})
    assert code in ("NOT_FOUND", "INVALID_TYPE") and "Accounts" in message and "Account" in message
    assert recent(client, "aCCount") == recent(client, "Account")


# ------------------------------------------------------------ getRelatedRecords

def of_account(data, record_set, key):
    return {k for k, r in data[record_set].items() if r["account_id"] == key}


def test_a_child_relationship_gives_the_records_under_the_record(client, data):
    for key in ("ACC-1204", "ACC-1211"):
        for path, name, record_set in (("Contacts", "Contact", "sl_contacts"), ("opportunities", "Opportunity", "sl_opportunities"),
                                       ("Cases", "Case", "sl_support_cases"), ("Orders", "Order", "sl_booked_orders")):
            answer = related(client, "Account", to_sf("Account", key), path)
            is_layout(answer, name)
            assert set(keys(answer)) == of_account(data, record_set, key)


def test_a_parent_relationship_gives_the_record_above(client, data):
    contact = data["sl_contacts"]["CON-1301"]
    answer = related(client, "contact", to_sf("Contact", "CON-1301"), "Account")
    is_layout(answer, "Account")
    assert keys(answer) == [contact["account_id"]]
    assert answer["records"][0]["Name"] == data["sl_accounts"][contact["account_id"]]["name"]


def test_an_empty_reference_reaches_nothing(client):
    empty = {"totalSize": 0, "done": True, "records": []}
    assert related(client, "Account", to_sf("Account", "ACC-1201"), "Parent") == empty
    code, message = not_related(client, "Account", to_sf("Account", "ACC-1201"), "Parent/Contacts")
    assert "Parent" in message and code


@pytest.mark.parametrize("join", ["/", "."])
def test_paths_of_two_and_of_three_steps(client, data, join):
    contact = data["sl_contacts"]["CON-1304"]
    two = related(client, "Contact", to_sf("Contact", "CON-1304"), join.join(["Account", "Opportunities"]))
    assert set(keys(two)) == of_account(data, "sl_opportunities", contact["account_id"])
    three = related(client, "OpportunityLineItem", to_sf("OpportunityLineItem", "OPP-1531-1"),
                    join.join(["Opportunity", "Account", "Contacts"]))
    is_layout(three, "Contact")
    assert set(keys(three)) == of_account(data, "sl_contacts", data["sl_opportunities"]["OPP-1531"]["account_id"])


def test_a_path_takes_five_steps_and_not_six(client, data):
    start = to_sf("OpportunityLineItem", "OPP-1531-1")
    boss = data["rg_employees"][data["sl_opportunities"]["OPP-1531"]["owner_id"]]["manager_id"]
    third = data["rg_employees"][data["rg_employees"][boss]["manager_id"]]["manager_id"]
    assert third
    assert keys(related(client, "OpportunityLineItem", start, "Opportunity/Owner/Manager/Manager/Manager")) == [third]
    _, message = not_related(client, "OpportunityLineItem", start, "Opportunity/Owner/Manager/Manager/Manager/Manager")
    assert "one to 5" in message


def test_a_step_that_does_not_exist_is_refused_and_the_relationships_are_listed(client):
    account = to_sf("Account", "ACC-1204")
    _, message = not_related(client, "Account", account, "People")
    for name in ("People", "Contacts", "Opportunities", "Cases", "Owner", "Parent"):
        assert name in message
    _, message = not_related(client, "Contact", to_sf("Contact", "CON-1304"), "Account/People")
    assert "Opportunities" in message and "Contacts" in message


def test_a_middle_step_that_reaches_several_records_is_refused(client, data):
    account = next(k for k in data["sl_accounts"] if len(of_account(data, "sl_opportunities", k)) > 1)
    many = len(of_account(data, "sl_opportunities", account))
    _, message = not_related(client, "Account", to_sf("Account", account), "Opportunities/OpportunityLineItems")
    assert "Opportunities" in message and str(many) in message


def test_a_wrong_id_is_refused(client):
    for given in ("ACC-1204", "", "nonsense", to_sf("Account", "ACC-1204")[:17], to_sf("Account", "ACC-1204")[:15] + "ZZZ"):
        assert not_related(client, "Account", given, "Contacts")[0] in ("MALFORMED_ID", "NOT_FOUND"), given
    code, message = not_related(client, "Account", MADE_UP_ID, "Contacts")
    assert code == "NOT_FOUND" and MADE_UP_ID in message
    _, message = not_related(client, "Account", to_sf("Contact", "CON-1304"), "Contacts")
    assert "Contact" in message and "Account" in message
    assert not_related(client, "Accnt", to_sf("Account", "ACC-1204"), "Contacts")[0] in ("NOT_FOUND", "INVALID_TYPE")


# ------------------------------------------------------------ arguments, the list of calls, nothing changes

@pytest.mark.parametrize("tool, args, says", [
    ("soqlQuery", {"query": "SELECT Id FROM Account", "limit": 5}, "Unknown argument limit. This tool takes query."),
    ("soqlQuery", {"q": "SELECT Id FROM Account"}, "q"),
    ("soqlQuery", {}, "Missing argument query."),
    ("find", {"search": 7}, "Argument search must be a string."),
    ("getUserInfo", {"user": "EMP-3352"}, "Unknown argument user. This tool takes no arguments."),
    ("getObjectSchema", {"object-name": None}, "Argument object-name must be a string."),
    ("getObjectSchema", {"sobject-name": "Account"}, "Unknown argument sobject-name. This tool takes object-name."),
    ("listRecentSobjectRecords", {}, "Missing argument sobject-name."),
    ("getRelatedRecords", {"sobject-name": "Account", "relationship-path": "Contacts"}, "Missing argument id."),
])
def test_arguments_that_do_not_fit_are_refused_and_noted(client, tool, args, says):
    mark(client)
    result = raw(client, tool, args)["result"]
    assert result["isError"] is True and says in result["content"][0]["text"]
    (one,) = noted(client)
    assert (one["operation"], one["outcome"], one["reason"]) == (tool, "refused", result["content"][0]["text"])


def test_every_call_is_noted_with_the_door_the_tool_and_what_came_of_it(client):
    mark(client)
    for tool in READS:
        ask(client, tool, READ_ARGS[tool], SERVERS["sobject-reads"])
    refused(client, "soqlQuery", {"query": "SELECT Id FROM Campaign"})
    refused(client, "find", {"search": "FIND"})
    items = noted(client)
    assert [(c["system"], c["door"], c["server"], c["operation"], c["effect"], c["outcome"]) for c in items] == [
        ("sales", "salesforce", "sobject-reads", tool, "read", "answered") for tool in READS] + [
        ("sales", "salesforce", "sobject-all", "soqlQuery", "read", "refused"),
        ("sales", "salesforce", "sobject-all", "find", "read", "refused")]
    assert all(c["reason"] for c in items[-2:])


def test_reading_changes_nothing():
    app = create_app(make_env())
    client, store = TestClient(app), app.state.ctx.store
    before = copy.deepcopy(store.data)
    for tool in READS:
        ask(client, tool, READ_ARGS[tool])
    for o in ask(client, "getObjectSchema")["objects"]:
        ask(client, "getObjectSchema", {"object-name": o["name"]})
        assert soql(client, f"SELECT FIELDS(ALL) FROM {o['name']} LIMIT 200")["records"]
        recent(client, o["name"])
    ask(client, "find", {"search": "FIND {valve*}"})
    assert store.data == before
    assert client.get("/admin/changes", headers=H).json()["changed"] is False


# ------------------------------------------------------------ the plain door, the pages

def test_the_plain_door_of_sales_is_the_same_as_without_the_named_door(client, monkeypatch):
    monkeypatch.setattr(named, "PACKAGES", ())
    without = TestClient(create_app(make_env()))
    assert without.get(BASE).status_code == 404
    for method in ("tools/list", "initialize"):
        assert rpc(client, "/sales/mcp", method).json() == rpc(without, "/sales/mcp", method).json()
    assert client.get("/sales/openapi.json").json() == without.get("/sales/openapi.json").json()


def test_the_pages_say_what_the_door_is_and_show_no_key(client):
    first = client.get("/")
    assert first.status_code == 200 and BASE in first.text and "Salesforce" in first.text and KEY not in first.text
    for url in (BASE, f"{BASE}/"):
        page = client.get(url)
        assert page.status_code == 200 and KEY not in page.text
        about = page.json()
        assert (about["door"], about["product"], about["system"]) == ("salesforce", "Salesforce", "sales")
        assert "not affiliated with or endorsed by Salesforce, Inc." in about["notice"]
        assert [s["address"] for s in about["servers"]] == [f"http://testserver{u}" for u in SERVERS.values()]
        assert about["address"] == f"http://testserver{MCP}"


def test_the_door_needs_the_key(client):
    for url in (MCP, *SERVERS.values()):
        assert rpc(client, url, "tools/list", headers={}).status_code == 401


# ------------------------------------------------------------ a real MCP client

@pytest.fixture(scope="module")
def live():
    port = free_port()
    server = uvicorn.Server(uvicorn.Config(create_app(make_env()), host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    for _ in range(200):
        if server.started:
            break
        time.sleep(0.05)
    assert server.started, "the local server did not start within 10 seconds"
    yield f"http://127.0.0.1:{port}"
    server.should_exit = True
    thread.join(5)


async def _session(streams, args):
    async with ClientSession(streams[0], streams[1]) as session:
        started = await session.initialize()
        return started, (await session.list_tools()).tools, await session.call_tool("soqlQuery", args)


async def _over_http(url, args):
    async with httpx.AsyncClient(headers={"X-API-Key": KEY}) as http:
        async with streamable_http_client(url, http_client=http) as streams:
            return await _session(streams, args)


async def _over_sse(url, args):
    async with sse_client(url, headers={"X-API-Key": KEY}) as streams:
        return await _session(streams, args)


@pytest.mark.parametrize("over, tail", [(_over_http, ""), (_over_sse, "/sse")])
def test_a_real_client_lists_the_tools_and_runs_a_query(live, data, over, tail):
    server = SPEC["servers"][1]
    started, tools, answer = asyncio.run(asyncio.wait_for(over(
        f"{live}{SERVERS['sobject-reads']}{tail}",
        {"query": "SELECT Amount FROM Opportunity WHERE External_Id__c = 'OPP-1531'"}), 60))  # never hangs
    assert started.server_info.name == server["server_info"]["name"]
    assert [t.name for t in tools] == server["tools"]
    assert answer.is_error is False
    assert json.loads(answer.content[0].text)["records"][0]["Amount"] == data["sl_opportunities"]["OPP-1531"]["amount"]


# ------------------------------------------------------------ the first steps of an agent built for the product

def test_the_first_steps_of_an_agent_built_for_the_product(client, data):
    url = SERVERS["sobject-reads"]
    me = ask(client, "getUserInfo", url=url)
    names = {o["name"] for o in ask(client, "getObjectSchema", url=url)["objects"]}
    assert "Opportunity" in names
    about = ask(client, "getObjectSchema", {"object-name": "Opportunity"}, url)
    fields = [f["name"] for f in about["fields"]]
    # every field of the description can be asked for, and an open pipeline is read with the user's id
    pipeline = soql(client, f"SELECT {', '.join(fields)} FROM Opportunity WHERE OwnerId = '{me['user_id']}'"
                            " AND IsClosed = false ORDER BY CloseDate LIMIT 50", url)
    mine = [o for o in data["sl_opportunities"].values() if o["owner_id"] == DEFAULT_USER and o["state"] == "open"]
    assert set(keys(pipeline)) == {o["id"] for o in mine}
    assert [r["CloseDate"] for r in pipeline["records"]] == sorted(o["close_date"] for o in mine)
    assert set(pipeline["records"][0]) == {"attributes", *fields}
    stages = {v["value"] for f in about["fields"] if f["name"] == "StageName" for v in f["picklistValues"]}
    assert {r["StageName"] for r in pipeline["records"]} <= stages
    # the account of the first deal, by its name, and what hangs under it
    account = data["sl_accounts"][mine[0]["account_id"]]
    word = account["name"].split()[0]
    hits = ask(client, "find", {"search": f"FIND {{{word}}} IN NAME FIELDS RETURNING Account(Id, Name)"}, url)["searchRecords"]
    (hit,) = [h for h in hits if h["Name"] == account["name"]][:1]
    links = {c["relationshipName"] for c in ask(client, "getObjectSchema", {"object-name": "Account"}, url)["childRelationships"]}
    for link in sorted(links):
        answer = related(client, "Account", hit["Id"], link, url)
        assert answer["done"] is True
    # an id of an answer is good for the next call
    deal = related(client, "Account", hit["Id"], "Opportunities", url)["records"][0]
    assert related(client, "Opportunity", deal["Id"], "OpportunityLineItems", url)["totalSize"] == len(
        data["sl_opportunities"][deal["External_Id__c"]]["lines"])


def test_the_key_prefixes_are_the_ones_the_ids_are_made_with(client):
    for o in ask(client, "getObjectSchema")["objects"]:
        assert PREFIXES[o["name"]] == o["keyPrefix"]


# ------------------------------------------------------------ odd inputs

def test_a_path_with_spaces_is_read_and_one_that_is_no_path_is_refused(client):
    account = to_sf("Account", "ACC-1204")
    assert related(client, "Account", account, " contacts ") == related(client, "Account", account, "Contacts")
    contact = to_sf("Contact", "CON-1304")
    assert related(client, "Contact", contact, "Account / Contacts") == related(client, "Contact", contact, "Account/Contacts")
    for path in ("", "  ", "/", "...", "Contacts;", "Con tacts", "../Contacts?x=1", "1"):
        _, message = not_related(client, "Account", account, path)
        assert "relationship" in message, path


def test_an_empty_step_of_a_path_is_refused_and_never_dropped(client):
    """A step left empty would reach other records than the caller meant, so the path is not read without it."""
    contact = to_sf("Contact", "CON-1304")
    for path in ("/Account", "Account/", "Account//Contacts", "Account/ /Contacts", ".Account", "Account..Contacts"):
        code, message = not_related(client, "Contact", contact, path)
        assert code == "INVALID_FIELD" and "empty step" in message, path


def test_an_id_of_the_right_form_that_no_record_has_is_refused_and_not_a_fault(client):
    for given in ("001ABC000001201", "001900000001201", "zzz000000001201", MADE_UP_ID, to_sf("Account", "ACC-1204").lower()):
        code, message = not_related(client, "Account", given, "Contacts")
        assert code in ("NOT_FOUND", "MALFORMED_ID") and given in message


def test_no_object_has_one_relationship_name_for_two_things(client):
    """A step of a path is a parent or a child by its name alone, so a name may stand for one thing only."""
    for o in ask(client, "getObjectSchema")["objects"]:
        names = [n.lower() for n in o["parents"] + o["children"]]
        assert len(names) == len(set(names)), o["name"]


def test_every_relationship_of_every_object_can_be_followed(client):
    for o in ask(client, "getObjectSchema")["objects"]:
        first = soql(client, f"SELECT Id FROM {o['name']} LIMIT 1")["records"][0]["Id"]
        for step in o["parents"] + o["children"]:
            answer = related(client, o["name"], first, step)
            assert answer["done"] is True and answer["totalSize"] == len(answer["records"]), (o["name"], step)


def test_a_reference_to_two_kinds_of_record_reaches_the_right_one(client, data):
    for key, a in data["sl_activities"].items():
        name = "Task" if a["kind"] in ("call", "email") else "Event"
        up = related(client, name, to_sf(name, key), "What")
        assert keys(up) == [a["opportunity_id"] or a["account_id"]], key


def test_an_empty_user_in_the_address_is_the_default_user(client):
    assert ask(client, "getUserInfo", url=f"{MCP}?user=") == ask(client, "getUserInfo")


# ------------------------------------------------------------ what a caller sends that is not a usable value

def test_an_empty_id_is_named_and_a_long_value_is_cut_in_the_refusal(client):
    """A refusal names the argument at fault and stays a sentence, however long the text the caller sent."""
    for blank in ("", "   "):
        code, message = not_related(client, "Account", blank, "Contacts")
        assert code == "MALFORMED_ID" and message.startswith("Argument id is empty.")
    long = "x" * 200000
    code, message = not_related(client, "Account", long, "Contacts")
    assert code == "MALFORMED_ID" and len(message) < 300 and "200,000 characters in all" in message
    code, message = refused(client, "listRecentSobjectRecords", {"sobject-name": long})
    assert code == "NOT_FOUND" and len(message) < 300 and "200,000 characters in all" in message
    code, message = refused(client, "getObjectSchema", {"object-name": long})
    assert code == "NOT_FOUND" and len(message) < 300
    account = soql(client, "SELECT Id FROM Account LIMIT 1")["records"][0]["Id"]
    code, message = not_related(client, "Account", account, long)
    assert code in ("INVALID_FIELD", "NOT_FOUND") and len(message) < 400 and "200,000 characters in all" in message
    code, message = not_related(client, "Account", account, "Owner/" + "y" * 5000)  # a long step after a good one
    assert code == "NOT_FOUND" and len(message) < 400


def test_half_of_a_character_pair_never_reaches_a_record_or_the_list_of_calls(client, data):
    """An emoji cut in two is refused by the door itself, on a tool that changes and on one that reads."""
    before = copy.deepcopy(data["sl_accounts"])

    def send(tool, arguments):
        body = ('{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "%s", "arguments": %s}}'
                % (tool, arguments))
        reply = client.post(MCP, headers={**H, "Content-Type": "application/json"}, content=body.encode("ascii"))
        assert reply.status_code == 200, reply.text
        result = reply.json()["result"]
        assert result["isError"] is True
        return result["content"][0]["text"]

    said = send("createSobjectRecord",
                '{"sobject-name": "Account", "body": {"Name": "Emoji Ltd \\ud83d", "Website": "emoji-ltd.example"}}')
    assert said.startswith("Argument body.Name holds half of a character pair (U+D83D)")
    assert send("getObjectSchema", '{"object-name": "Acc\\ud800"}').startswith("Argument object-name holds half")
    assert send("soqlQuery", '{"query": "SELECT Id FROM Account", "\\ud800": 1}').startswith("An argument name holds")
    assert data["sl_accounts"] == before
    assert client.get("/sales/accounts", headers=H).status_code == 200
    listed = client.get("/admin/calls", params={"system": "sales"}, headers=H)
    assert listed.status_code == 200
    assert [c["outcome"] for c in listed.json()["items"] if c.get("door") == "salesforce"][-3:] == ["refused"] * 3
