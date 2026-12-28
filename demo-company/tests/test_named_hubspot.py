"""The HubSpot door through its MCP address: the 14 tools that read, the two property tools and every refusal.

Expected values come from the company's own records, by the mapping test_named_hubspot_portal.py writes down (it uses
nothing of the door), and from plain Python here. Records, ids, properties and the search engine have tests of their
own; this file tests what the tools make of them. The tests share one app and only read.
"""

import asyncio
import copy
import json
import re
import threading
import time
import uuid
from datetime import datetime

import httpx
import pytest
import uvicorn
from fastapi.testclient import TestClient
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

import company_demo.named as named
from company_demo.named import load_spec
from conftest import H, KEY, create_app, free_port, make_env
from test_named_hubspot_portal import BACK, COUNTS, MAPPING, NEVER, PORTAL, expected_links, own, rid, types

SPEC = load_spec("hubspot")
SERVER = SPEC["servers"][0]
BASE = "/sales/hubspot"
MCP = f"{BASE}/mcp"
TODAY = "2026-11-30T00:00:00.000Z"
TOOLS = [  # the order in which the vendor's code registers them
    "get-user-details", "list-objects", "search-objects", "batch-create-associations", "get-association-definitions",
    "list-associations", "batch-create-objects", "batch-update-objects", "batch-read-objects", "list-properties",
    "get-property", "create-property", "update-property", "create-engagement", "get-engagement", "update-engagement",
    "generate-feedback-link", "get-schemas", "get-link", "list-workflows", "get-workflow"]
READS = [name for name in TOOLS if not re.search("create|update", name)]
CUSTOM = ["territory", "partner", "dealregistration", "maintenancesubscription", "orderform", "dealapproval",
          "customerreference", "referencerequest", "requestdocument", "pricebookentry"]
SINGULAR = {"companies": "company", "postal_mail": "postal_mail", "communications": "communication",
            **{name: name.removesuffix("s") for name in (
                "contacts", "deals", "tickets", "products", "line_items", "quotes", "notes", "calls", "emails",
                "meetings", "tasks", "orders")}}
ANYTHING = {"types": [{"associationCategory": "HUBSPOT_DEFINED", "associationTypeId": 3}],
            "inputs": [{"from": {"id": "231551"}, "to": {"id": "211301"}}]}
GOOD = {  # one good call of every tool, or for a tool that always refuses one that reaches it
    "get-user-details": {}, "list-objects": {"objectType": "deals", "limit": 2}, "search-objects": {"objectType": "deals"},
    "batch-create-associations": {"fromObjectType": "deals", "toObjectType": "contacts", **ANYTHING},
    "get-association-definitions": {"fromObjectType": "deals", "toObjectType": "companies"},
    "list-associations": {"objectType": "deals", "objectId": "231531", "toObjectType": "companies"},
    "batch-create-objects": {"objectType": "companies", "inputs": [{"properties": {"name": "New"}}]},
    "batch-update-objects": {"objectType": "companies", "inputs": [{"id": "201201", "properties": {"name": "New"}}]},
    "batch-read-objects": {"objectType": "deals", "inputs": [{"id": "231531"}]},
    "list-properties": {"objectType": "deals"}, "get-property": {"objectType": "deals", "propertyName": "amount"},
    "create-property": {"objectType": "deals", "name": "x", "label": "X", "groupName": "tarnwell"},
    "update-property": {"objectType": "deals", "propertyName": "amount", "label": "X"},
    "create-engagement": {"type": "NOTE", "ownerId": 113351, "associations": {}, "metadata": {"body": "x"}},
    "get-engagement": {"engagementId": 302801},
    "update-engagement": {"engagementId": 302801, "metadata": {}, "associations": {}},
    "generate-feedback-link": {}, "get-schemas": {}, "list-workflows": {}, "get-workflow": {"flowId": "1"},
    "get-link": {"portalId": "1", "uiDomain": "x.example", "pageRequests": []}}
ALWAYS_REFUSED = {"get-workflow", "create-property", "update-property"}
WRITES = {"batch-create-associations", "batch-create-objects", "batch-update-objects", "create-engagement",
          "update-engagement"}  # what they write is tried in test_named_hubspot_changes*.py


# ------------------------------------------------------------------ the door, and how a test asks it
@pytest.fixture(scope="module")
def app():
    return create_app(make_env())


@pytest.fixture(scope="module")
def client(app):
    return TestClient(app)


@pytest.fixture(scope="module")
def data(app):
    return app.state.ctx.store.data


@pytest.fixture(scope="module", autouse=True)
def nothing_was_changed(client, data):
    """No test of this file changes a record of the app they share."""
    before = copy.deepcopy(data)
    yield
    assert data == before
    assert client.get("/admin/changes", headers=H).json()["changed"] is False


def rpc(client, method, params=None, url=MCP, headers=H):
    return client.post(url, headers=headers, json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}})


def raw(client, tool, args, url=MCP):
    reply = rpc(client, "tools/call", {"name": f"hubspot-{tool}", "arguments": args}, url)
    assert reply.status_code == 200, reply.text
    return reply.json()["result"]


def blocks(client, tool, url=MCP, **args):
    """The texts a tool answered with."""
    result = raw(client, tool, args, url)
    assert not result.get("isError"), result["content"][0]["text"]
    assert result["_meta"] == {"demo_data": True} and {one["type"] for one in result["content"]} == {"text"}
    return [one["text"] for one in result["content"]]


def ask(client, tool, url=MCP, **args):
    """The one JSON text a tool answered with. It is written with two spaces of indent and every letter as it is."""
    (text,) = blocks(client, tool, url, **args)
    value = json.loads(text)
    assert text == json.dumps(value, ensure_ascii=False, indent=2)
    return value


def refused(client, tool, url=MCP, **args):
    """The one text a tool refused with."""
    result = raw(client, tool, args, url)
    assert result.get("isError") is True, result["content"][0]["text"][:300]
    (block,) = result["content"]
    return block["text"]


def by_api(client, prefix, status, tool, **args):
    """The error body of a call the API refused. Everything around it is held to the letter."""
    text = refused(client, tool, **args)
    noted = client.get("/admin/calls", headers=H).json()["items"][-1]
    start = f"{prefix}HubSpot API Error: {status} - "
    assert text.startswith(start), text
    body = json.loads(text[len(start):])
    assert text == start + json.dumps(body, ensure_ascii=False, separators=(",", ":"))
    assert "\n" not in text and body["status"] == "error"
    assert body["correlationId"] == str(uuid.uuid5(uuid.NAMESPACE_URL, f"demo-company/hubspot/{noted['n']}"))
    assert noted["operation"] == f"hubspot-{tool}" and noted["outcome"] == "refused" and noted["reason"]
    return body


def not_taken(client, prefix, tool, **args):
    """The message of a call the API would not take."""
    body = by_api(client, prefix, "400 Bad Request", tool, **args)
    assert list(body) == ["status", "message", "correlationId", "category"] and body["category"] == "VALIDATION_ERROR"
    return body["message"]


def not_there(client, prefix, tool, **args):
    body = by_api(client, prefix, "404 Not Found", tool, **args)
    assert list(body) == ["status", "message", "correlationId", "category"] and body["category"] == "OBJECT_NOT_FOUND"
    return body["message"]


def no_scope(client, prefix, tool, **args):
    """The scopes a refusal for want of a scope lists, or None when it lists none."""
    body = by_api(client, prefix, "403 Forbidden", tool, **args)
    body.pop("correlationId")
    scopes = body["errors"][0]["context"]["requiredGranularScopes"] if "errors" in body else None
    wanted = {"status": "error", "message": "This app hasn't been granted all required scopes to make this call. Read "
                                            "more about required scopes here: https://developers.hubspot.com/scopes."}
    if scopes is not None:
        wanted["errors"] = [{"message": "One or more of the following scopes are required.",
                             "context": {"requiredGranularScopes": scopes}}]
    wanted |= {"links": {"scopes": "https://developers.hubspot.com/scopes"}, "category": "MISSING_SCOPES"}
    assert json.dumps(body) == json.dumps(wanted)
    return scopes


def expected(data, name):
    """Every record of a type by its id, in the order of ids, from the company's own records."""
    rows = {rid(key): {**values, "hs_object_id": rid(key)} for key, values in MAPPING[name](data)}
    return dict(sorted(rows.items(), key=lambda row: int(row[0])))


def names_of(client, name):
    return [one["name"] for one in ask(client, "list-properties", objectType=name)["results"]]


def walk(client, tool, **args):
    """Every record a tool gives, page by page, and the number of pages."""
    results, pages, after = [], 0, {}
    while True:
        answer = ask(client, tool, **args, **after)
        results += answer["results"]
        pages += 1
        if "paging" not in answer:
            assert list(answer) == ["results"]
            return results, pages
        assert list(answer) == ["results", "paging"] and len(answer["results"]) == args["limit"]
        assert list(answer["paging"]) == ["next"] and list(answer["paging"]["next"]) == ["after"]
        after = answer["paging"]["next"]


# ------------------------------------------------------------------ the server and its list
def test_the_tools_are_exactly_those_of_the_spec_in_the_vendor_s_order(client):
    for url in (MCP, BASE, f"{BASE}/sse"):
        tools = rpc(client, "tools/list", url=url).json()["result"]["tools"]
        assert [tool["name"] for tool in tools] == [f"hubspot-{name}" for name in TOOLS] == SERVER["tools"]
        for tool in tools:
            spec = SPEC["tools"][tool["name"]]
            assert {name: tool[name] for name in ("title", "description", "inputSchema", "annotations")} == {
                name: spec[name] for name in ("title", "description", "inputSchema", "annotations")}
            assert len(tool["annotations"]) == 4


def test_initialize_gives_the_server_and_the_notice(client):
    started = rpc(client, "initialize", {"protocolVersion": "2025-06-18"}).json()["result"]
    assert started["serverInfo"] == {"name": "hubspot-mcp-server", "version": "0.4.0"}
    assert "simulated" in started["instructions"].lower() and "It is not HubSpot" in started["instructions"]


def test_the_door_needs_the_key_and_says_what_it_is_without_one(client):
    assert rpc(client, "tools/list", headers={}).status_code == 401
    about = client.get(BASE).json()
    assert (about["door"], about["product"], about["system"]) == ("hubspot", "HubSpot", "sales")
    (server,) = about["servers"]
    assert (len(server["reads"]), len(server["changes"])) == (14, 7) and KEY not in json.dumps(about)
    assert "mcp.hubspot.com" in about["follows"] and any("mcp.hubspot.com" in one for one in about["not_served"])


def test_the_address_that_only_reads_lists_14_tools(client):
    url = f"{MCP}?effects=read"
    listed = [tool["name"] for tool in rpc(client, "tools/list", url=url).json()["result"]["tools"]]
    assert listed == [f"hubspot-{name}" for name in READS] and len(listed) == 14
    for tool in TOOLS:
        if tool not in READS:
            assert "is not on this address" in refused(client, tool, url, **GOOD[tool])
    assert ask(client, "list-workflows", url) == {"results": []}


def test_every_call_is_noted_with_the_door_and_reading_changes_nothing():
    app = create_app(make_env())
    client, store = TestClient(app), app.state.ctx.store
    for tool in TOOLS:
        before = copy.deepcopy(store.data)
        result = raw(client, tool, GOOD[tool])
        assert bool(result.get("isError")) == (tool in ALWAYS_REFUSED), tool
        # the update of an engagement in GOOD gives nothing to change
        assert (store.data != before) == (tool in WRITES - {"update-engagement"}), tool
    noted = client.get("/admin/calls", headers=H).json()["items"]
    assert [(one["system"], one["door"], one["server"], one["operation"], one["effect"], one["outcome"])
            for one in noted] == [("sales", "hubspot", "local", f"hubspot-{tool}", "read" if tool in READS else "change",
                                   "refused" if tool in ALWAYS_REFUSED else "applied" if tool in WRITES else "answered")
                                  for tool in TOOLS]
    assert all(("reason" in one) == (one["outcome"] == "refused") for one in noted)


def test_the_other_doors_of_sales_are_the_same_with_and_without_this_one(client, monkeypatch):
    monkeypatch.setattr(named, "PACKAGES", tuple(one for one in named.PACKAGES if one != "hubspot"))
    without = TestClient(create_app(make_env()))
    assert without.get(BASE).status_code == 404
    query = {"name": "soqlQuery", "arguments": {"query": "SELECT Id, Name FROM Account ORDER BY Name"}}
    for url in ("/sales/mcp", "/sales/salesforce/mcp"):
        for method, params in (("tools/list", {}), ("initialize", {}), ("tools/call", query)):
            assert rpc(client, method, params, url).json() == rpc(without, method, params, url).json()
    assert client.get("/sales/openapi.json").json() == without.get("/sales/openapi.json").json()


@pytest.mark.parametrize("tool, args, says", [
    ("list-objects", {}, "Missing argument objectType"), ("list-objects", {"objectType": "deals", "limit": 0}, "below 1"),
    ("list-objects", {"objectType": "deals", "limit": 501}, "above 500"),
    ("list-objects", {"objectType": "deals", "property": []}, "Unknown argument property"),
    ("search-objects", {"objectType": "deals", "limit": 101}, "above 100"),
    ("search-objects", {"objectType": "deals", "filterGroups": [{"filters": [
        {"propertyName": "amount", "operator": "LIKE"}]}]}, "must be one of: EQ, NEQ"),
    ("search-objects", {"objectType": "deals", "sorts": [{"propertyName": "amount"}]}, "direction is missing"),
    ("batch-read-objects", {"objectType": "deals", "inputs": []}, "fewer than 1"),
    ("batch-read-objects", {"objectType": "deals", "inputs": [{"id": "1"}] * 101}, "more than 100"),
    ("batch-read-objects", {"objectType": "deals", "inputs": [{"id": 231531}]}, "must be a string"),
    ("get-engagement", {"engagementId": "302801"}, "must be a whole number"),
    ("get-engagement", {"engagementId": 0}, "below 1"), ("list-workflows", {"limit": 101}, "above 100"),
    ("get-schemas", {"objectType": "deals"}, "takes no arguments"),
    ("get-link", {"portalId": 1, "uiDomain": "x", "pageRequests": []}, "portalId must be a string"),
])
def test_an_argument_outside_the_spec_is_refused_in_the_door_s_own_words(client, tool, args, says):
    text = refused(client, tool, **args)
    assert says in text and "HubSpot API Error" not in text


# ------------------------------------------------------------------ who the door acts as
def test_the_user_the_app_and_the_account(client, data):
    texts = blocks(client, "get-user-details")
    heads = ["- Token Info: ", "- OwnerInfo: ", "- AccountInfo: "]
    token, owner, account = (json.loads(text.removeprefix(head)) for text, head in zip(texts, heads, strict=True))
    for text, head, value in zip(texts, heads, (token, owner, account)):
        assert text == head + json.dumps(value, ensure_ascii=False, indent=2)
    assert list(token.items())[:3] == [("userId", 123351), ("hubId", PORTAL), ("appId", 990300852)]
    assert list(token)[3:] == ["scopes"] and len(token["scopes"]) == 19 and token["scopes"][0] == "oauth"
    person = data["rg_employees"]["EMP-3351"]
    first, _, last = person["name"].rpartition(" ")
    since = f"{person['start_date']}T00:00:00.000Z"
    assert json.dumps(owner) == json.dumps({
        "id": "113351", "type": "PERSON", "firstName": first, "lastName": last, "userId": 123351,
        "userIdIncludingInactive": 123351, "createdAt": since, "updatedAt": since, "archived": False,
        "teams": [{"id": f"13{person['department_id'].removeprefix('DEP-')}",
                   "name": data["rg_departments"][person["department_id"]]["name"], "primary": True}]})
    assert json.dumps(account) == json.dumps({
        "portalId": PORTAL, "accountType": "STANDARD", "timeZone": "UTC", "companyCurrency": "USD",
        "additionalCurrencies": [], "utcOffset": "+00:00", "utcOffsetMilliseconds": 0,
        "uiDomain": "crm.tarnwell.example", "dataHostingLocation": "na1"})


def test_the_address_names_the_user_and_every_user_reads_the_same_records(client, data):
    for key in ("EMP-3352", list(data["rg_employees"])[0]):
        url = f"{MCP}?user={key}"
        token, owner, _ = (json.loads(text.partition(": ")[2]) for text in blocks(client, "get-user-details", url))
        assert owner["id"] == own(key) and token["userId"] == owner["userId"] == int(f"12{key.removeprefix('EMP-')}")
        for tool in ("list-objects", "search-objects"):
            assert ask(client, tool, url, **GOOD[tool]) == ask(client, tool, **GOOD[tool])


@pytest.mark.parametrize("person", ["EMP-999999", "ACC-1201", "dorian"])
def test_every_tool_is_refused_to_someone_who_is_no_employee(client, person):
    for tool in TOOLS:
        assert refused(client, tool, f"{MCP}?user={person}", **GOOD[tool]) == (
            f"{person} is not a user of this account: the address names the user as ?user=EMP-..., one of the company's "
            "employees, and without it the door acts as EMP-3351."), tool


# ------------------------------------------------------------------ hubspot-list-objects
def test_a_listed_record_has_the_layout_and_the_key_order_of_the_product(client, data):
    answer = ask(client, "list-objects", objectType="deals", limit=1)
    deal = data["sl_opportunities"]["OPP-1501"]
    wanted = expected(data, "deals")["231501"]
    shown = ["amount", "closedate", "createdate", "dealname", "dealstage", "hs_lastmodifieddate", "hs_object_id",
             "pipeline"]
    assert json.dumps(answer) == json.dumps({
        "results": [{"id": "231501", "properties": {name: wanted[name] for name in shown},
                     "createdAt": wanted["createdate"], "updatedAt": wanted["hs_lastmodifieddate"], "archived": False}],
        "paging": {"next": {"after": "231502"}}})
    assert answer["results"][0]["properties"]["dealname"] == deal["name"]


@pytest.mark.parametrize("name", list(COUNTS))
def test_every_type_is_walked_to_its_end_and_every_record_is_the_company_s(client, data, name):
    rows, names = expected(data, name), names_of(client, name)
    results, pages = walk(client, "list-objects", objectType=name, limit=7, properties=names)
    assert [one["id"] for one in results] == list(rows) and len(rows) == COUNTS[name]
    assert pages == max(1, -(-len(rows) // 7))
    created = "createdate" if "createdate" in names else "hs_createdate"
    changed = "lastmodifieddate" if name == "contacts" else "hs_lastmodifieddate"
    for one in results:
        row = rows[one["id"]]
        assert one["properties"] == {each: row.get(each) for each in names}, one["id"]
        assert list(one["properties"]) == sorted(names)
        assert (one["createdAt"], one["updatedAt"]) == (row.get(created) or NEVER, row.get(changed) or NEVER)
        assert list(one) == ["id", "properties", "createdAt", "updatedAt", "archived"] and one["archived"] is False


def test_a_type_is_named_in_every_form(client):
    for name, forms in {"companies": ("company", "0-2", "COMPANIES"), "line_items": ("Line_Item", "0-8"),
                        "partner": ("2-41000000", f"p{PORTAL}_partner", "Partner")}.items():
        for form in forms:
            assert ask(client, "list-objects", objectType=form) == ask(client, "list-objects", objectType=name)


def test_a_page_has_100_records_unless_a_limit_is_given_and_500_at_most(client, data):
    first = ask(client, "list-objects", objectType="contacts")
    assert len(first["results"]) == 100 and first["paging"]["next"]["after"] == list(expected(data, "contacts"))[100]
    whole = ask(client, "list-objects", objectType="contacts", limit=500)
    assert len(whole["results"]) == 158 and "paging" not in whole
    assert "paging" not in ask(client, "list-objects", objectType="contacts", limit=158)


@pytest.mark.parametrize("after, first", [("231502", "231502"), ("0", "231501"), ("000231502", "231502"), ("2", "231501"),
                                          ("231503000", None), ("9" * 5000, None)])
def test_any_digits_are_a_cursor(client, after, first):
    answer = ask(client, "list-objects", objectType="deals", limit=1, after=after)
    assert [one["id"] for one in answer["results"]] == ([first] if first else [])


def test_a_cursor_that_is_not_digits_is_refused(client):
    for after, said in (("abc", "abc"), ("", "empty"), ("-1", "-1"), ("231502 ", "231502 "), ("\u0663", "\u0663"),
                        ("x" * 200, "x" * 80 + "... (200 characters in all)")):
        assert not_taken(client, "Error listing HubSpot deals: ", "list-objects", objectType="deals", after=after) == (
            f"after must be the paging.next.after of the page before, a text of digits. It is {said}.")


def test_which_properties_come_back(client):
    def given(**more):
        return list(ask(client, "list-objects", objectType="companies", limit=1, **more)["results"][0]["properties"])

    system = ["createdate", "hs_lastmodifieddate", "hs_object_id"]
    assert given() == given(properties=[]) == ["createdate", "domain", "hs_lastmodifieddate", "hs_object_id", "name"]
    assert given(properties=["city", "nothing_of_the_kind", "city"]) == ["city", *system]
    assert given(properties=["nothing_of_the_kind"]) == system
    answer = ask(client, "list-objects", objectType="companies", limit=1, properties=["phone"])
    assert answer["results"][0]["properties"]["phone"] is None


def test_no_record_is_archived(client):
    assert ask(client, "list-objects", objectType="deals", archived=True) == {"results": []}
    assert ask(client, "list-objects", objectType="deals", archived=False, limit=2) == ask(
        client, "list-objects", objectType="deals", limit=2)


def test_the_associations_of_listed_records(client, data):
    links = expected_links(data)
    results, _ = walk(client, "list-objects", objectType="deal", limit=50,
                      associations=["company", "contacts", "0-8", "companies", "nothing_of_the_kind", "orders"])
    assert len(results) == 56
    for one in results:
        assert list(one) == ["id", "properties", "createdAt", "updatedAt", "archived", "associations"]
        wanted = {}
        for name, word in (("companies", "company"), ("contacts", "contact"), ("line_items", "line_item")):
            far = sorted((b for a, b in links["deals", name] if a == one["id"]), key=int)
            wanted[name] = {"results": [{"id": each, "type": f"deal_to_{word}"} for each in far]}
        assert one["associations"] == {**wanted, "orders": {"results": []}}
        assert list(one["associations"]) == ["companies", "contacts", "line_items", "orders"]
    unknown = ask(client, "list-objects", objectType="deals", limit=1, associations=["nothing_of_the_kind"])
    assert "associations" not in unknown["results"][0]
    assert no_scope(client, "Error listing HubSpot deals: ", "list-objects", objectType="deals",
                    associations=["leads"]) == ["crm.objects.leads.read"]


# ------------------------------------------------------------------ hubspot-search-objects
def search(client, kind="deals", *filters, **more):
    """The ids a search finds, all pages of it."""
    groups = {"filterGroups": [{"filters": list(filters)}]} if filters else {}
    return [one["id"] for one in walk(client, "search-objects", objectType=kind, limit=100, **groups, **more)[0]]


def where(name, operator, value=None, **more):
    return {"propertyName": name, "operator": operator, **({} if value is None else {"value": value}), **more}


def not_searched(client, kind="deals", **body):
    return not_taken(client, f"Error searching HubSpot {kind}: ", "search-objects", objectType=kind, **body)


def oldest_first(rows, created="createdate"):
    return sorted(rows, key=lambda one: (rows[one].get(created) or NEVER, int(one)))


def test_a_search_with_nothing_in_it_gives_every_record_oldest_first(client, data):
    for name in COUNTS:
        rows = expected(data, name)
        created = "createdate" if "createdate" in names_of(client, name) else "hs_createdate"
        assert search(client, name) == oldest_first(rows, created), name


def test_a_found_record_has_the_layout_of_the_product_and_no_total(client, data):
    answer = ask(client, "search-objects", objectType="deals")
    assert list(answer) == ["results", "paging"] and answer["paging"] == {"next": {"after": "10"}}
    assert len(answer["results"]) == 10
    listed = {one["id"]: one for one in ask(client, "list-objects", objectType="deals")["results"]}
    assert all(json.dumps(one) == json.dumps(listed[one["id"]]) for one in answer["results"])
    (one,) = ask(client, "search-objects", objectType="deals", limit=1, properties=["amount", "nothing_of_the_kind"],
                 filterGroups=[{"filters": [where("hs_object_id", "EQ", "231531")]}])["results"]
    assert list(one["properties"]) == ["amount", "createdate", "hs_lastmodifieddate", "hs_object_id"]


@pytest.mark.parametrize("limit", [1, 9, 56])
def test_the_pages_of_a_search_give_every_record_once(client, data, limit):
    results, pages = walk(client, "search-objects", objectType="deals", limit=limit)
    assert [one["id"] for one in results] == oldest_first(expected(data, "deals"))
    assert pages == -(-56 // limit)
    assert ask(client, "search-objects", objectType="deals", after="56") == {"results": []}


def test_every_operator_on_the_company_s_deals(client, data):
    rows = expected(data, "deals")

    def found(fits):
        return [one for one in oldest_first(rows) if fits(rows[one])]

    def amount(row):
        return float(row["amount"]) if row["amount"] else None

    middle = sorted(filter(None, map(amount, rows.values())))[20]
    text = f"{middle:g}" if middle == int(middle) else str(middle)
    known = [(operator, lambda row, fits=fits: amount(row) is not None and fits(amount(row))) for operator, fits in (
        ("EQ", lambda x: x == middle), ("LT", lambda x: x < middle), ("LTE", lambda x: x <= middle),
        ("GT", lambda x: x > middle), ("GTE", lambda x: x >= middle))]
    for operator, fits in known:
        assert search(client, "deals", where("amount", operator, text)) == found(fits) != [], operator
    assert search(client, "deals", where("amount", "NEQ", text)) == found(lambda row: amount(row) != middle)
    assert search(client, "deals", where("amount", "BETWEEN", text, highValue="100000")) == found(
        lambda row: amount(row) is not None and middle <= amount(row) <= 100000)
    assert search(client, "deals", where("competitor", "HAS_PROPERTY")) == found(lambda row: row["competitor"]) != []
    none = found(lambda row: not row["competitor"])
    assert search(client, "deals", where("competitor", "NOT_HAS_PROPERTY")) == none != []
    named_one = rows[found(lambda row: row["competitor"])[0]]["competitor"]
    others = search(client, "deals", where("competitor", "NEQ", named_one))  # a record without a value is among them
    assert others == found(lambda row: row["competitor"] != named_one) and set(none) <= set(others)
    stages = ["900102", "900105"]
    assert search(client, "deals", where("dealstage", "IN", values=stages)) == found(
        lambda row: row["dealstage"] in stages) != []
    assert search(client, "deals", where("dealstage", "NOT_IN", values=stages)) == found(
        lambda row: row["dealstage"] not in stages) != []
    word = rows["231501"]["dealname"].split()[0].lower()
    has = found(lambda row: word in row["dealname"].lower().split())
    assert "231501" in has
    assert search(client, "deals", where("dealname", "CONTAINS_TOKEN", word.upper())) == has
    assert search(client, "deals", where("dealname", "CONTAINS_TOKEN", f"{word[:-1]}*")) == found(
        lambda row: any(one.startswith(word[:-1]) for one in row["dealname"].lower().split()))
    assert search(client, "deals", where("dealname", "NOT_CONTAINS_TOKEN", word)) == found(
        lambda row: word not in row["dealname"].lower().split())


def test_a_time_a_day_an_owner_and_a_yes_or_no_in_a_filter(client, data):
    deals, contacts = expected(data, "deals"), expected(data, "contacts")
    day = "2026-11-30"
    millis = str(int(datetime.fromisoformat(f"{day}T00:00:00+00:00").timestamp() * 1000))
    wanted = [one for one in oldest_first(deals) if deals[one]["closedate"][:10] <= day]
    for value in (day, millis, f"{day}T00:00:00Z"):
        assert search(client, "deals", where("closedate", "LTE", value)) == wanted != []
    mine = [one for one in oldest_first(deals) if deals[one]["hubspot_owner_id"] == "113351"]
    assert search(client, "deals", where("hubspot_owner_id", "EQ", "113351")) == mine != []
    signs = [one for one in oldest_first(contacts) if contacts[one].get("signatory") == "true"]
    assert search(client, "contacts", where("signatory", "EQ", "true")) == signs != []


def test_filters_of_a_group_are_joined_by_and_and_groups_by_or(client, data):
    rows = expected(data, "deals")
    groups = [{"filters": [where("dealstage", "EQ", "900105"), where("amount", "GT", "5000")]},
              {"filters": [where("hubspot_owner_id", "EQ", "113351")]}]
    found, _ = walk(client, "search-objects", objectType="deals", limit=100, filterGroups=groups)
    assert [one["id"] for one in found] == [one for one in oldest_first(rows) if (
        rows[one]["dealstage"] == "900105" and float(rows[one]["amount"] or 0) > 5000)
        or rows[one]["hubspot_owner_id"] == "113351"]


@pytest.mark.parametrize("direction", ["ASCENDING", "DESCENDING"])
def test_a_sort_puts_a_record_without_a_value_last_in_either_direction(client, data, direction):
    rows = expected(data, "deals")
    order = oldest_first(rows)
    sign = 1 if direction == "ASCENDING" else -1
    for name in ("amount", "delivery_days"):  # every deal has an amount, and few have delivery days
        wanted = sorted((one for one in order if rows[one][name]), key=lambda one: sign * float(rows[one][name]))
        assert len(wanted) > 1 and (len(wanted) == 56) == (name == "amount")
        wanted += [one for one in order if not rows[one][name]]
        assert search(client, sorts=[{"propertyName": name, "direction": direction}]) == wanted


def test_the_free_text_looks_into_the_properties_of_the_type(client, data):
    looked_into = {"companies": ("name", "domain"), "contacts": ("firstname", "lastname", "email", "company"),
                   "deals": ("dealname", "pipeline", "dealstage"), "tickets": ("subject", "hs_pipeline_stage", "hs_ticket_id"),
                   "products": ("name", "price", "hs_sku"), "quotes": ("hs_title", "hs_quote_number"),
                   "line_items": ("name", "hs_sku"), "notes": ("hs_note_body",), "meetings": ("hs_meeting_title",),
                   "orders": ("order_number", "order_description"), "partner": ("name", "external_id")}
    for name, properties in looked_into.items():
        rows = expected(data, name)
        created = "createdate" if "createdate" in names_of(client, name) else "hs_createdate"
        text = next(row[properties[0]] for row in rows.values() if row.get(properties[0]))[:5].strip()
        wanted = [one for one in oldest_first(rows, created)
                  if any(text.lower() in (rows[one].get(each) or "").lower() for each in properties)]
        assert search(client, name, query=text.upper()) == wanted != [], name
    assert search(client, "deals", query="no deal has this text") == []
    assert search(client, "deals", query="") == search(client)
    account = data["sl_accounts"][data["sl_opportunities"]["OPP-1501"]["account_id"]]["name"].split()[0]
    both = search(client, "deals", where("amount", "GT", "1000"), query=account)
    assert both == [one for one in search(client, query=account) if one in search(client, "deals", where(
        "amount", "GT", "1000"))] != []


def test_the_records_associated_with_a_record(client, data):
    links = expected_links(data)
    company = rid(data["sl_opportunities"]["OPP-1501"]["account_id"])
    order = search(client)
    linked = {a for a, b in links["deals", "companies"] if b == company}
    for name in ("associations.company", "associations.companies", "associations.0-2"):
        assert search(client, "deals", where(name, "EQ", company)) == [one for one in order if one in linked] != []
    assert search(client, "deals", where("associations.company", "NEQ", company)) == [
        one for one in order if one not in linked]
    with_lines = {a for a, _ in links["deals", "line_items"]}
    assert search(client, "deals", where("associations.line_item", "HAS_PROPERTY")) == [
        one for one in order if one in with_lines] != []
    assert search(client, "deals", where("associations.line_item", "NOT_HAS_PROPERTY")) == [
        one for one in order if one not in with_lines] != []
    for operator in ("HAS_PROPERTY", "NOT_HAS_PROPERTY"):  # a pair of types that holds no association
        assert search(client, "deals", where("associations.partner", operator)) == []


@pytest.mark.parametrize("body, says", [
    ({"filterGroups": [{"filters": []}] * 6}, "at most 5 filter groups, and this one has 6"),
    ({"filterGroups": [{"filters": [where("amount", "GT", "1")] * 7}]}, "at most 6 filters, and group 1 has 7"),
    ({"filterGroups": [{"filters": [where("amount", "GT", "1")] * 5}] * 4}, "at most 18 filters in all its groups"),
    ({"sorts": [{"propertyName": "amount", "direction": "ASCENDING"}] * 2}, "one sort, and this one has 2"),
    ({"sorts": [{"propertyName": "amuont", "direction": "ASCENDING"}]}, "The sort names amuont"),
    ({"filterGroups": [{"filters": [where("amuont", "EQ", "1")]}]}, "Close to it: amount"),
    ({"filterGroups": [{"filters": [where("amount", "EQ")]}]}, "uses EQ, which needs value"),
    ({"filterGroups": [{"filters": [where("amount", "BETWEEN", "1")]}]}, "needs highValue"),
    ({"filterGroups": [{"filters": [where("amount", "IN", "1")]}]}, "needs values"),
    ({"filterGroups": [{"filters": [where("amount", "GT", "much")]}]}, "amount is compared with a number"),
    ({"filterGroups": [{"filters": [where("closedate", "GT", "soon")]}]}, "closedate is compared with a time"),
    ({"filterGroups": [{"filters": [where("associations.", "EQ", "1")]}]}, "lacks an object type"),
    ({"filterGroups": [{"filters": [where("associations.compani", "EQ", "1")]}]},
     "The filter names associations.compani. compani is not an object type of this account. Close in spelling: compan"),
    ({"after": "x"}, "after must be the paging.next.after"), ({"after": "-1"}, "after must be"),
    ({"after": ""}, "It is empty"), ({"after": "10000"}, "first 10,000 records"),
    ({"query": "x" * 3001}, "at most 3,000 characters"),
])
def test_a_search_the_api_would_not_take_is_refused(client, body, says):
    assert says in not_searched(client, **body)


def test_a_filter_on_a_type_the_app_may_not_read_is_refused_for_its_scope(client):
    assert no_scope(client, "Error searching HubSpot deals: ", "search-objects", objectType="deals", filterGroups=[
        {"filters": [where("associations.lead", "EQ", "1")]}]) == ["crm.objects.leads.read"]


# ------------------------------------------------------------------ hubspot-batch-read-objects
def test_records_read_by_their_ids(client, data):
    rows = expected(data, "companies")
    asked = ["201204", "201201", "999", "abc", "", "231501", "201204", "0201201"]
    answer = ask(client, "batch-read-objects", objectType="company", inputs=[{"id": one} for one in asked],
                 properties=["name", "hubspot_owner_id"])
    assert list(answer) == ["status", "results", "startedAt", "completedAt"]
    assert (answer["status"], answer["startedAt"], answer["completedAt"]) == ("COMPLETE", TODAY, TODAY)
    assert [one["id"] for one in answer["results"]] == ["201204", "201201"]  # the rest is missing, without a word
    for one in answer["results"]:
        assert list(one) == ["id", "properties", "createdAt", "updatedAt", "archived"]
        assert one["properties"] == {each: rows[one["id"]][each] for each in (
            "createdate", "hs_lastmodifieddate", "hs_object_id", "hubspot_owner_id", "name")}
    for name in COUNTS:
        ids = [{"id": one} for one in list(expected(data, name))[:100]] or [{"id": "1"}]
        listed = ask(client, "list-objects", objectType=name, limit=100)["results"]
        assert ask(client, "batch-read-objects", objectType=name, inputs=ids)["results"] == listed


def test_the_history_of_a_property(client, data):
    key, deal = next((key, one) for key, one in data["sl_opportunities"].items() if len(one["stage_history"]) > 1)
    stages = {option["label"]: option["value"]
              for option in ask(client, "get-property", objectType="deals", propertyName="dealstage")["options"]}
    (one,) = ask(client, "batch-read-objects", objectType="deals", inputs=[{"id": rid(key)}],
                 propertiesWithHistory=["dealstage", "dealname", "competitor", "nothing_of_the_kind"])["results"]
    assert list(one) == ["id", "properties", "createdAt", "updatedAt", "propertiesWithHistory", "archived"]
    history = one["propertiesWithHistory"]
    assert set(history) == {"dealstage", "dealname", "competitor"}
    assert history["dealstage"] == [{"value": stages[move["stage"]], "timestamp": f"{move['on'][:10]}T00:00:00.000Z",
                                     "sourceType": "CRM_UI"} for move in reversed(deal["stage_history"])]
    assert history["dealname"] == [{"value": deal["name"], "timestamp": one["updatedAt"], "sourceType": "CRM_UI"}]
    plain = ask(client, "batch-read-objects", objectType="deals", inputs=[{"id": rid(key)}], propertiesWithHistory=[])
    assert "propertiesWithHistory" not in plain["results"][0]


# ------------------------------------------------------------------ properties and custom objects
@pytest.mark.parametrize("name", list(COUNTS))
def test_the_properties_of_a_type_cut_and_whole(client, name):
    answer = ask(client, "list-properties", objectType=name)
    assert list(answer) == ["results"] and len(answer["results"]) >= 3
    for cut in answer["results"]:
        assert list(cut) == ["name", "label", "type", "description", "groupName"]
    for cut in answer["results"][:12]:
        whole = ask(client, "get-property", objectType=name, propertyName=cut["name"])
        assert {each: whole[each] for each in cut} == cut
        assert [each for each in whole if each != "referencedObjectType"] == [
            "name", "label", "type", "fieldType", "description", "groupName", "options", "displayOrder", "calculated",
            "externalOptions", "hasUniqueValue", "hidden", "hubspotDefined", "modificationMetadata", "formField"]
    assert ask(client, "list-properties", objectType=name, includeHidden=True, archived=False) == answer
    assert ask(client, "list-properties", objectType=name, archived=True) == {"results": []}


def test_the_stages_are_learnt_from_the_properties(client):
    def options(kind, name):
        found = ask(client, "get-property", objectType=kind, propertyName=name)
        assert (found["type"], found["fieldType"]) == ("enumeration", "select")
        return [(one["value"], one["label"]) for one in found["options"]]

    assert options("deals", "dealstage") == [("900101", "qualify"), ("900102", "propose"), ("900103", "negotiate"),
                                             ("900104", "on hold"), ("900105", "closed won"), ("900106", "closed lost")]
    assert options("deals", "pipeline") == [("900100", "Tarnwell sales pipeline")]
    assert options("tickets", "hs_pipeline_stage") == [("900201", "open"), ("900202", "closed")]
    assert options("tickets", "hs_pipeline") == [("900200", "Tarnwell support cases")]


def test_the_custom_objects_in_two_blocks_and_each_name_works_in_a_call(client):
    sentence, text = blocks(client, "get-schemas")
    assert sentence.endswith(":") and "custom object" in sentence
    answer = json.loads(text)
    assert text == json.dumps(answer, ensure_ascii=False, indent=2) and list(answer) == ["results"]
    assert [one["name"] for one in answer["results"]] == CUSTOM
    for one in answer["results"]:
        assert list(one) == ["objectTypeId", "objectType", "name", "labels"]
        assert one["objectType"] == one["name"] and list(one["labels"]) == ["singular", "plural"]
        records = [ask(client, "list-objects", objectType=form) for form in (one["objectTypeId"], one["objectType"])]
        assert records[0] == records[1] and len(records[0]["results"]) == COUNTS[one["name"]]


# ------------------------------------------------------------------ associations
def test_the_association_types_of_every_pair(client, data):
    wanted = {}
    for (one, two), pairs in expected_links(data).items():
        numbers = next(iter(pairs.values()))
        wanted[one, two] = types(*numbers)
        wanted[two, one] = types(*(BACK.get(n) for n in numbers))
    wanted["companies", "companies"] = types(13, 14)
    kinds = [name for name in COUNTS if name not in CUSTOM[1:]]
    for one in kinds:
        for two in kinds:
            found = ask(client, "get-association-definitions", fromObjectType=one, toObjectType=two)
            assert found == {"results": wanted.get((one, two), [])}, (one, two)
            for each in found["results"]:
                assert list(each) == ["category", "typeId", "label"]
    assert ask(client, "get-association-definitions", fromObjectType="0-1", toObjectType="Company") == {"results": [
        {"category": "HUBSPOT_DEFINED", "typeId": 1, "label": "Primary"},
        {"category": "HUBSPOT_DEFINED", "typeId": 279, "label": None}]}


def test_the_associations_of_a_record_both_ways(client, data):
    def linked(one, record_id, two, **more):
        return ask(client, "list-associations", objectType=one, objectId=record_id, toObjectType=two, **more)

    for (one, two), pairs in expected_links(data).items():
        (near, far), numbers = next(iter(pairs.items()))
        if one == two:
            continue
        ways = ((one, near, two, 0, 1, numbers), (two, far, one, 1, 0, [BACK[n] for n in numbers]))
        for start, record_id, end, here, there, kinds in ways:
            others = sorted((int(pair[there]) for pair in pairs if pair[here] == record_id))
            answer = linked(start, record_id, end)
            assert answer == {"results": [{"toObjectId": other, "associationTypes": types(*kinds)} for other in others]}
            assert list(answer["results"][0]) == ["toObjectId", "associationTypes"]
    company = rid(data["sl_opportunities"]["OPP-1501"]["account_id"])
    every = linked("companies", company, "deals")["results"]
    last = str(every[-1]["toObjectId"])
    assert linked("companies", company, "deals", after=last)["results"] == every[-1:]
    for name, record_id, other in (("deals", "239999", "companies"), ("deals", "201201", "companies"), ("deals", "x", "0-2"),
                                   ("contacts", "221001", "companies"), ("orders", "331", "companies")):
        assert linked(name, record_id, other) == {"results": []}
    message = not_taken(client, "Error retrieving HubSpot associations: ", "list-associations", objectType="deals",
                        objectId="231531", toObjectType="companies", after="next")
    assert message.endswith("It is next.")


def test_more_than_500_associations_come_in_pages(monkeypatch, client, data):
    from company_demo.named.hubspot import tools

    monkeypatch.setattr(tools, "LINKS_ON_A_PAGE", 1)
    one = next(key for key, deal in data["sl_opportunities"].items() if len(deal["lines"]) == 2)
    args = {"objectType": "deals", "objectId": rid(one), "toObjectType": "line_items"}
    first = ask(client, "list-associations", **args)
    assert [each["toObjectId"] for each in first["results"]] == [int(rid(f"{one}-1"))]
    assert first["paging"] == {"next": {"after": rid(f"{one}-2")}}
    second = ask(client, "list-associations", **args, **first["paging"]["next"])
    assert [each["toObjectId"] for each in second["results"]] == [int(rid(f"{one}-2"))] and "paging" not in second


# ------------------------------------------------------------------ engagements, workflows, links, feedback
def test_a_note_a_call_an_email_and_a_meeting_in_the_older_layout(client, data):
    seen = {}
    for name, word in (("notes", "NOTE"), ("calls", "CALL"), ("emails", "EMAIL"), ("meetings", "MEETING")):
        for key, values in MAPPING[name](data):
            made = ask(client, "get-engagement", engagementId=int(rid(key)))
            assert list(made) == ["engagement", "associations", "metadata"]
            assert list(made["engagement"]) == ["id", "portalId", "active", "createdAt", "lastUpdated", "ownerId", "type",
                                                "timestamp"]
            assert list(made["associations"]) == ["contactIds", "companyIds", "dealIds", "ownerIds"]
            at = datetime.fromisoformat(values["hs_timestamp"]).timestamp() * 1000
            owner = values.get("hubspot_owner_id")
            assert made["engagement"] | {"createdAt": 0, "lastUpdated": 0} == {
                "id": int(rid(key)), "portalId": PORTAL, "active": True, "createdAt": 0, "lastUpdated": 0,
                "ownerId": int(owner) if owner else None, "type": word, "timestamp": at}
            assert made["metadata"] == ({"body": data["sl_meeting_notes"][key]["text"]} if word == "NOTE" else {})
            seen[word] = seen.get(word, 0) + 1
    assert seen == {"NOTE": 7, "CALL": 16, "EMAIL": 1, "MEETING": 17}
    for number in (1, 231531, 319999):
        assert not_there(client, "Error retrieving HubSpot engagement: ", "get-engagement", engagementId=number) == (
            f"There is no note, call, email or meeting with the id {number}.")


def test_the_account_has_no_workflow(client):
    for args in ({}, {"limit": 5}, {"limit": 2.5, "after": "x"}):
        assert blocks(client, "list-workflows", **args) == ['{\n  "results": []\n}']
    assert not_there(client, "Error retrieving HubSpot workflow (ID: 77): ", "get-workflow", flowId="77") == (
        "There is no workflow with the id 77: this account has no workflow.")
    cut = "y" * 80 + "... (300 characters in all)"
    assert cut in not_there(client, f"Error retrieving HubSpot workflow (ID: {cut}): ", "get-workflow", flowId="y" * 300)


def test_the_addresses_of_pages_are_put_together_and_no_record_is_read(client):
    where_ = {"portalId": "42", "uiDomain": "crm.tarnwell.example"}
    pages = [{"pagetype": "record", "objectTypeId": "0-3", "objectId": "no record"},
             {"pagetype": "index", "objectTypeId": "2-anything"},
             {"pagetype": "index", "objectTypeId": "0-115", "objectId": "5"}]
    home = "https://crm.tarnwell.example/contacts/42"
    assert json.dumps(ask(client, "get-link", **where_, pageRequests=pages)) == json.dumps([
        {**pages[0], "url": f"{home}/record/0-3/no record"}, {**pages[1], "url": f"{home}/objects/2-anything"},
        {**pages[2], "url": f"{home}/objects/0-115"}])
    assert ask(client, "get-link", **where_, pageRequests=[]) == []


def test_one_wrong_page_and_no_address_is_given(client):
    good = {"pagetype": "record", "objectTypeId": "0-1", "objectId": "1"}
    valid = ["0-421", "0-48", "0-18", "0-2", "0-1", "0-410", "0-3", "0-49", "0-136", "0-8", "0-420", "0-54", "0-47", "0-46",
             "0-123", "0-116", "0-7", "0-14", "0-162", "0-69", "0-27", "0-5", "0-115",
             "2-x (where x is your custom object ID)"]

    def wrong(*pages):
        text = refused(client, "get-link", portalId="42", uiDomain="x.example", pageRequests=[good, *pages])
        assert text == json.dumps(json.loads(text), indent=2)
        return json.loads(text)

    assert wrong({"pagetype": "record", "objectTypeId": "0-2"}, {"pagetype": "record", "objectTypeId": "0-3",
                                                                 "objectId": ""}) == {
        "errors": ["objectId is required for record page with objectTypeId: 0-2",
                   "objectId is required for record page with objectTypeId: 0-3"]}
    both = wrong({"pagetype": "record", "objectTypeId": "contacts"}, {"pagetype": "record", "objectTypeId": "2-1"},
                 {"pagetype": "index", "objectTypeId": "0-142"})
    assert both == {"errors": ["Invalid objectTypeId: contacts",
                               "objectId is required for record page with objectTypeId: 2-1", "Invalid objectTypeId: 0-142"],
                    "validObjectTypeIds": valid}
    assert list(both) == ["errors", "validObjectTypeIds"]


def test_the_feedback_tool_sends_nobody_to_the_vendor(client):
    (text,) = blocks(client, "generate-feedback-link")
    assert text == "This is a simulated account. There is no feedback link here."


def test_no_answer_names_the_vendor_s_api_host(client):
    for tool in READS:
        texts = [one["text"] for one in raw(client, tool, GOOD[tool])["content"]]
        assert not any(re.search(r"api\.hub(spot|api)\.com|\"link\"", text) for text in texts), tool


# ------------------------------------------------------------------ the refusals of every tool, prefix by prefix
NAMING = [  # the tools that name an object type: the tool, its prefix, the other arguments of the call
    ("list-objects", "Error listing HubSpot {}: ", {}),
    ("search-objects", "Error searching HubSpot {}: ", {}),
    ("batch-read-objects", "Error batch reading HubSpot objects: ", {"inputs": [{"id": "1"}]}),
    ("list-properties", "Error listing HubSpot properties for {}: ", {}),
    ("get-property", "Error retrieving HubSpot property amount for {}: ", {"propertyName": "amount"}),
    ("list-associations", "Error retrieving HubSpot associations: ", {"objectId": "1", "toObjectType": "deals"})]


@pytest.mark.parametrize("tool, prefix, more", NAMING)
def test_a_type_that_cannot_be_read_is_refused_behind_the_prefix_of_the_tool(client, tool, prefix, more):
    for name, scopes in (("leads", ["crm.objects.leads.read"]), ("0-54", ["crm.objects.marketing_events.read"]),
                         ("User", ["crm.objects.users.read"]), ("0-142", ["crm.objects.carts.read"]),
                         ("fees", None), ("0-970", None)):
        assert no_scope(client, prefix.format(name), tool, objectType=name, **more) == scopes
    for name, says in (("dealz", "dealz is not an object type of this account. Close in spelling: deals."),
                       ("2-99", "2-99 is not an object type of this account."),
                       ("", "An empty text is not an object type of this account."),
                       ("{objectType}", "{objectType} is not an object type of this account.")):
        assert not_there(client, prefix.format(name), tool, objectType=name, **more).startswith(says)
    long = "q" * 80 + "... (5,000 characters in all)"
    assert not_there(client, prefix.format(long), tool, objectType="q" * 5000, **more).startswith(f"{long} is not an ")


def test_both_types_of_an_association_are_checked(client):
    labels = "Error retrieving HubSpot association schema definitions: "
    for one, two in (("leads", "deals"), ("deals", "leads")):
        assert no_scope(client, labels, "get-association-definitions", fromObjectType=one, toObjectType=two) == [
            "crm.objects.leads.read"]
    for one, two in (("dealz", "deals"), ("deals", "dealz")):
        assert "dealz is not" in not_there(client, labels, "get-association-definitions", fromObjectType=one,
                                           toObjectType=two)
    assert no_scope(client, "Error retrieving HubSpot associations: ", "list-associations", objectType="deals",
                    objectId="231531", toObjectType="0-136") == ["crm.objects.leads.read"]


def test_a_property_the_type_does_not_have_is_not_there(client):
    assert not_there(client, "Error retrieving HubSpot property amuont for deals: ", "get-property", objectType="deals",
                     propertyName="amuont") == "deals has no property named amuont. Close in spelling: amount."
    assert not_there(client, "Error retrieving HubSpot property  for 0-3: ", "get-property", objectType="0-3",
                     propertyName="").startswith("deals has no property named (empty).")


def test_the_text_of_a_refusal_to_the_letter(client):
    client.post("/admin/mark", headers=H)
    text = refused(client, "list-objects", objectType="leads")
    (noted,) = client.get("/admin/calls", params={"since": "mark"}, headers=H).json()["items"]
    made = uuid.uuid5(uuid.NAMESPACE_URL, f"demo-company/hubspot/{noted['n']}")
    assert text == (
        'Error listing HubSpot leads: HubSpot API Error: 403 Forbidden - {"status":"error","message":"This app hasn\'t been '
        'granted all required scopes to make this call. Read more about required scopes here: '
        f'https://developers.hubspot.com/scopes.","correlationId":"{made}","errors":[{{"message":"One or more of the '
        'following scopes are required.","context":{"requiredGranularScopes":["crm.objects.leads.read"]}}],"links":'
        '{"scopes":"https://developers.hubspot.com/scopes"},"category":"MISSING_SCOPES"}')
    assert noted["reason"] == "The app has no scope for this call: it needs crm.objects.leads.read."


# ------------------------------------------------------------------ the two tools that write a property, and the five to come
PRINTED = ["contacts", "companies", "deals", "tickets", "quotes", "orders", "notes", "calls", "emails", "meetings", "tasks",
           "appointments", "courses", "listings", "services", "subscriptions", "invoices", "carts"]
NOT_PRINTED = ["line_items", "leads", "users", "marketing_events", "postal_mail", "communications", "discounts", "fees",
               "taxes", "goals", "feedback_submissions", "payments", "projects"]
SCOPE_OF = {**{name: [f"crm.schemas.{name}.write"] for name in PRINTED}, **dict.fromkeys(NOT_PRINTED),
            **{name: ["crm.schemas.custom.write"] for name in CUSTOM}, "products": ["e-commerce"]}


@pytest.mark.parametrize("name", list(SCOPE_OF))
def test_no_property_is_made_or_changed_for_want_of_a_scope(client, name):
    assert no_scope(client, f"Error creating HubSpot property for {name}: ", "create-property", objectType=name,
                    name="My  New\tOne", label="", groupName="tarnwell") == SCOPE_OF[name]
    noted = client.get("/admin/calls", headers=H).json()["items"][-1]
    assert "The property my_new_one was not made." in noted["reason"]
    assert no_scope(client, f"Error updating HubSpot property x for {name}: ", "update-property", objectType=name,
                    propertyName="x", hidden=False) == SCOPE_OF[name]


def test_the_types_of_the_scope_table_are_all_there_are(client):
    assert set(COUNTS) <= set(SCOPE_OF) and len(SCOPE_OF) == 32 + 10
    for name, form in (("deals", "0-3"), ("partner", "2-41000000"), ("invoices", "Invoice"), ("contacts", "CONTACT")):
        assert no_scope(client, f"Error creating HubSpot property for {form}: ", "create-property", objectType=form,
                        name="x", label="x", groupName="x") == SCOPE_OF[name]


def test_a_change_of_a_property_that_gives_nothing_is_refused_by_the_tool_itself(client):
    for name in ("deals", "nothing_of_the_kind"):  # before the API is asked, so the type is not looked at
        assert refused(client, "update-property", objectType=name, propertyName="amount") == (
            f"Error updating HubSpot property amount for {name}: At least one property field must be provided for update")


def test_a_property_of_what_is_no_object_type_is_not_there(client):
    assert not_there(client, "Error creating HubSpot property for dealz: ", "create-property", objectType="dealz", name="x",
                     label="x", groupName="x") == ("dealz is not an object type of this account. Close in spelling: "
                                                   "deals.")
    assert "dealz is not" in not_there(client, "Error updating HubSpot property x for dealz: ", "update-property",
                                       objectType="dealz", propertyName="x", label="x")


# ------------------------------------------------------------------ a real MCP client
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


async def _session(url):
    async with httpx.AsyncClient(headers={"X-API-Key": KEY}) as http:
        async with streamable_http_client(url, http_client=http) as streams:
            async with ClientSession(streams[0], streams[1]) as session:
                started = await session.initialize()
                tools = (await session.list_tools()).tools
                return started, tools, [
                    await session.call_tool("hubspot-get-user-details", {}),
                    await session.call_tool("hubspot-search-objects", {"objectType": "deals", "query": "a", "limit": 3}),
                    await session.call_tool("hubspot-list-objects", {"objectType": "leads"})]


def test_a_real_client_lists_the_tools_and_calls_three_of_them(live, client):
    started, tools, answers = asyncio.run(asyncio.wait_for(_session(f"{live}{MCP}?user=EMP-3352"), 60))
    assert started.server_info.name == "hubspot-mcp-server" and [tool.name for tool in tools] == SERVER["tools"]
    details, found, no = answers
    assert details.is_error is False and len(details.content) == 3
    assert json.loads(details.content[1].text.removeprefix("- OwnerInfo: "))["id"] == "113352"
    assert json.loads(found.content[0].text) == ask(client, "search-objects", objectType="deals", query="a", limit=3)
    assert no.is_error is True and no.content[0].text.startswith("Error listing HubSpot leads: HubSpot API Error: 403 ")
