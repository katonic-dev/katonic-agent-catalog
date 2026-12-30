"""What every named door shares, tried on a made-up door that sits on sales.

The made-up door is not a product. It exists so that the shared part (company_demo/named/door.py) is tried
without leaning on any one product's door: the protocol, the two transports, the key, narrower addresses,
checking arguments, recording calls, real changes, the notice, and that the plain door stays as it is.
"""

import asyncio
import copy
import json
import socket
import threading
import time

import httpx
import pytest
import uvicorn
from fastapi.testclient import TestClient
from mcp import ClientSession
from mcp.client.sse import sse_client
from mcp.client.streamable_http import streamable_http_client

from company_demo.named import DoorError, NamedDoor, arguments_problem, doors, install_door, load_spec
from company_demo.named.api_http import MOST
from company_demo.named.api_spec import derived_schema
from company_demo.named.door import Blocks
from conftest import H, KEY, create_app, make_env

SPEC = {
    "door": "examplecrm",
    "product": "Example CRM",
    "vendor": "Example Vendor Ltd",
    "system": "sales",
    "follows": "A made-up product, for the tests of the shared part.",
    "checked_on": "2026-12-27",
    "sources": ["https://vendor.example/mcp"],
    "default_server": "all",
    "servers": [
        {"id": "all", "name": "Everything", "real_address": "https://vendor.example/api/mcp/v1/all",
         "path": "api/mcp/v1/all", "server_info": {"name": "example-crm-all", "version": "3.2.1"},
         "server_info_published": True, "tools": ["list_things", "get_thing", "rename_thing", "refuse_me", "boom"]},
        {"id": "reads", "name": "Reads", "real_address": "https://vendor.example/api/mcp/v1/reads",
         "path": "api/mcp/v1/reads", "server_info": {"name": "example-crm-reads", "version": "3.2.1"},
         "server_info_published": True, "tools": ["list_things", "get_thing"]},
    ],
    "tools": {
        "list_things": {
            "effect": "read", "title": "List things", "description": "Lists the accounts of the company.",
            "inputSchema": {"type": "object", "properties": {
                "limit": {"type": "integer", "minimum": 1, "maximum": 50},
                "kind": {"type": "string", "enum": ["active", "all"]},
                "filter": {"type": "object", "properties": {"town": {"type": "string"}},
                           "additionalProperties": False},
                "ids": {"type": "array", "items": {"type": "string"}, "maxItems": 3},
            }, "additionalProperties": False},
            "published": {"arguments": "full", "result": "none"}, "result_follows": "Ours.", "sources": []},
        "get_thing": {
            "effect": "read", "title": None, "description": "Returns one account.",
            "inputSchema": {"type": "object", "properties": {"thing-id": {"type": "string"}},
                            "required": ["thing-id"], "additionalProperties": False},
            "published": {"arguments": "full", "result": "none"}, "result_follows": "Ours.", "sources": []},
        "rename_thing": {
            "effect": "change", "title": None, "description": "Renames one account.",
            "inputSchema": {"type": "object", "properties": {"thing-id": {"type": "string"},
                                                              "body": {"type": "object"}},
                            "required": ["thing-id", "body"], "additionalProperties": False},
            "published": {"arguments": "full", "result": "none"}, "result_follows": "Ours.", "sources": []},
        "refuse_me": {
            "effect": "change", "title": None, "description": "Always refused, in the product's error shape.",
            "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
            "published": {"arguments": "full", "result": "none"}, "result_follows": "Ours.", "sources": []},
        "boom": {
            "effect": "read", "title": None, "description": "A tool whose code fails.",
            "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
            "published": {"arguments": "full", "result": "none"}, "result_follows": "Ours.", "sources": []},
    },
    "not_published": ["Nothing: the product is made up."],
}


def _list_things(call):
    rows = list(call.store.data["sl_accounts"].values())
    town = (call.args.get("filter") or {}).get("town")
    if town:
        rows = [r for r in rows if r["town"] == town]
    if call.args.get("ids"):
        rows = [r for r in rows if r["id"] in call.args["ids"]]
    return {"Things": [{"ThingId": r["id"], "ThingName": r["name"]} for r in rows[:call.args.get("limit", 50)]],
            "Server": call.server.id, "Today": call.today.isoformat(), "Origin": call.origin,
            "User": call.option("user", "nobody"), "Options": call.options}


def _get_thing(call):
    row = call.store.data["sl_accounts"].get(call.args["thing-id"])
    if row is None:
        raise DoorError([{"errorCode": "NOT_FOUND", "message": "No such thing."}], "There is no such account.")
    return {"ThingId": row["id"], "ThingName": row["name"]}


def _rename_thing(call):
    row = call.store.data["sl_accounts"].get(call.args["thing-id"])
    if row is None:
        raise DoorError([{"errorCode": "NOT_FOUND", "message": "No such thing."}], "There is no such account.")
    row["name"] = call.args["body"]["ThingName"]
    return {"success": True, "ThingId": row["id"]}


def _refuse_me(call):
    raise DoorError([{"errorCode": "RULE_BROKEN", "message": "Rule SR-0 does not allow this."}],
                    "Rule SR-0 does not allow this.")


def _boom(call):
    raise ValueError("a fault in the door's own code")


HANDLERS = {"list_things": _list_things, "get_thing": _get_thing, "rename_thing": _rename_thing,
            "refuse_me": _refuse_me, "boom": _boom}
BASE = "/sales/examplecrm"
ALL = f"{BASE}/api/mcp/v1/all"
READS = f"{BASE}/api/mcp/v1/reads"


def make_door(**changes):
    spec = copy.deepcopy(SPEC)
    spec.update(changes)
    return NamedDoor(spec, HANDLERS)


def with_door(app):
    sub = next(r.app for r in app.routes if getattr(r, "name", None) == "sales")
    install_door(sub, app.state.ctx, make_door())
    return app


@pytest.fixture()
def app():
    return with_door(create_app(make_env()))


@pytest.fixture()
def client(app):
    return TestClient(app)


def rpc(client, url, method, params=None, headers=H, mid=1):
    return client.post(url, headers=headers, json={"jsonrpc": "2.0", "id": mid, "method": method,
                                                    "params": params or {}})


def call(client, url, name, args=None):
    reply = rpc(client, url, "tools/call", {"name": name, "arguments": args if args is not None else {}})
    assert reply.status_code == 200, reply.text
    return reply.json()


def calls(client, **query):
    return client.get("/admin/calls", params=query, headers=H).json()["items"]


def door_calls(client, since=0):
    """The calls made through the made-up door (the test's own reads through the API are left out)."""
    return [c for c in calls(client) if c.get("door") == "examplecrm"][since:]


def first_account(client):
    return client.get("/sales/accounts", headers=H).json()["items"][0]


# ------------------------------------------------------------ the protocol and the list

def test_initialize_gives_the_recorded_server_facts_and_says_what_the_door_is(client):
    reply = rpc(client, ALL, "initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                            "clientInfo": {"name": "t", "version": "0"}})
    assert reply.status_code == 200
    assert reply.headers["x-demo-data"] == "simulated"
    result = reply.json()["result"]
    assert result["protocolVersion"] == "2025-06-18"
    assert result["serverInfo"] == {"name": "example-crm-all", "version": "3.2.1"}
    assert result["capabilities"] == {"tools": {"listChanged": False}}
    text = result["instructions"]
    assert "simulated" in text.lower()
    assert "Everything of Example CRM" in text
    assert "It is not Example CRM" in text and "not affiliated with or endorsed by Example Vendor Ltd" in text
    other = rpc(client, READS, "initialize", {"protocolVersion": "1999-01-01"}).json()["result"]
    assert other["serverInfo"]["name"] == "example-crm-reads"
    assert other["protocolVersion"] == "2025-11-25"
    assert rpc(client, ALL, "ping").json()["result"] == {}
    assert rpc(client, ALL, "resources/list").json()["error"]["code"] == -32601


def test_the_list_served_is_the_list_of_the_spec(client):
    for url, server in ((ALL, SPEC["servers"][0]), (READS, SPEC["servers"][1]), (f"{BASE}/mcp", SPEC["servers"][0]),
                        (BASE, SPEC["servers"][0]), (f"{BASE}/sse", SPEC["servers"][0])):
        tools = rpc(client, url, "tools/list").json()["result"]["tools"]
        assert [t["name"] for t in tools] == server["tools"], url
        for t in tools:
            recorded = SPEC["tools"][t["name"]]
            assert t["inputSchema"] == recorded["inputSchema"]
            assert t["description"] == recorded["description"]
            assert ("title" in t) == bool(recorded["title"])
            if recorded["effect"] == "read":
                assert t["annotations"] == {"readOnlyHint": True, "openWorldHint": False}
            else:
                assert t["annotations"] == {"readOnlyHint": False, "destructiveHint": True, "openWorldHint": False}


def test_a_narrower_address_lists_and_runs_only_what_it_names(client):
    reads = ["list_things", "get_thing", "boom"]
    for asked in ("read", "read,draft"):
        tools = rpc(client, f"{ALL}?effects={asked}", "tools/list").json()["result"]["tools"]
        assert [t["name"] for t in tools] == reads
    changes = rpc(client, f"{ALL}?effects=change", "tools/list").json()["result"]["tools"]
    assert [t["name"] for t in changes] == ["rename_thing", "refuse_me"]
    assert rpc(client, f"{ALL}?effects=draft", "tools/list").json()["result"]["tools"] == []
    assert rpc(client, f"{ALL}?effects=write", "tools/list").status_code == 400

    account = first_account(client)
    before = len(door_calls(client))
    answer = call(client, f"{ALL}?effects=read", "rename_thing", {"thing-id": account["id"], "body": {"ThingName": "X"}})
    assert answer["result"]["isError"] is True
    assert "lists only the tools that read" in answer["result"]["content"][0]["text"]
    assert first_account(client)["name"] == account["name"]
    noted = door_calls(client, before)
    assert [(c["operation"], c["outcome"], c["door"]) for c in noted] == [("rename_thing", "refused", "examplecrm")]
    assert client.get("/admin/changes", headers=H).json()["changed"] is False


def test_a_tool_of_another_server_is_not_on_this_one(client):
    reply = rpc(client, READS, "tools/call", {"name": "rename_thing", "arguments": {}}).json()
    assert reply["error"] == {"code": -32602, "message": "Unknown tool rename_thing"}
    assert rpc(client, ALL, "tools/call", {"name": "made_up"}).json()["error"]["code"] == -32602


# ------------------------------------------------------------ arguments are refused, never dropped

@pytest.mark.parametrize("args, says", [
    ({"made_up": 1}, "Unknown argument made_up. This tool takes limit, kind, filter, ids."),
    ({"limit": "5"}, "Argument limit must be a whole number."),
    ({"limit": True}, "Argument limit must be a whole number."),
    ({"limit": 0}, "Argument limit is below 1."),
    ({"limit": 51}, "Argument limit is above 50."),
    ({"kind": "some"}, "Argument kind must be one of: active, all."),
    ({"filter": {"city": "x"}}, "Argument filter has no field city. It takes town."),
    ({"filter": {"town": 4}}, "Argument filter.town must be a string."),
    ({"ids": ["a", 2]}, "Argument ids[1] must be a string."),
    ({"ids": ["a", "b", "c", "d"]}, "Argument ids holds more than 3 items."),
])
def test_an_argument_that_does_not_fit_is_refused_and_recorded(client, args, says):
    before = len(door_calls(client))
    answer = call(client, ALL, "list_things", args)["result"]
    assert answer["isError"] is True
    assert answer["content"][0]["text"] == says
    noted = door_calls(client, before)
    assert len(noted) == 1
    assert noted[0]["outcome"] == "refused" and noted[0]["reason"] == says and noted[0]["effect"] == "read"


def test_a_missing_argument_and_arguments_that_are_no_object_are_refused(client):
    assert call(client, ALL, "get_thing", {})["result"]["content"][0]["text"] == "Missing argument thing-id."
    reply = rpc(client, ALL, "tools/call", {"name": "get_thing", "arguments": ["ACC-1201"]}).json()["result"]
    assert reply["isError"] is True and "must be an object" in reply["content"][0]["text"]
    assert rpc(client, ALL, "tools/call", ["get_thing"]).json()["error"]["code"] == -32602


def test_arguments_problem_reads_the_small_part_of_json_schema_it_knows():
    schema = {"type": "object", "properties": {
        "a": {"type": ["string", "null"]}, "b": {"anyOf": [{"type": "integer"}, {"type": "string", "minLength": 2}]},
        "c": {"type": "number"}, "d": {"type": "boolean"}, "e": {"const": "x"},
        "f": {"type": "object", "required": ["g"], "properties": {"g": {"type": "string", "maxLength": 3}}},
        "h": {"type": "array", "minItems": 1}}, "required": ["a"]}
    assert arguments_problem(schema, {"a": None, "b": 3, "c": 1.5, "d": False, "e": "x", "f": {"g": "abc"}, "h": [1]}) is None
    assert arguments_problem(schema, {"a": "s", "b": "xy", "c": 2}) is None
    assert arguments_problem(schema, {}) == "Missing argument a."
    assert arguments_problem(schema, {"a": 1}) == "Argument a must be a string or null."
    assert arguments_problem(schema, {"a": "s", "b": "x"}) == "Argument b must be a whole number."
    assert arguments_problem(schema, {"a": "s", "c": True}) == "Argument c must be a number."
    assert arguments_problem(schema, {"a": "s", "d": 0}) == "Argument d must be true or false."
    assert arguments_problem(schema, {"a": "s", "e": "y"}) == "Argument e must be x."
    assert arguments_problem(schema, {"a": "s", "f": {}}) == "Argument f.g is missing."
    assert arguments_problem(schema, {"a": "s", "f": {"g": "abcd"}}) == "Argument f.g is longer than 3 characters."
    assert arguments_problem(schema, {"a": "s", "h": []}) == "Argument h holds fewer than 1 items."
    assert arguments_problem(schema, {"a": "s", "zz": 1}) == "Unknown argument zz. This tool takes a, b, c, d, e, f, h."
    assert arguments_problem({"type": "object", "properties": {}}, {"x": 1}) == "Unknown argument x. This tool takes no arguments."
    assert arguments_problem({"type": "object", "properties": {}, "additionalProperties": True}, {"x": 1}) is None
    assert arguments_problem({"type": "object"}, "text") == "The arguments must be an object of argument name and value."


# ------------------------------------------------------------ answers, changes and the list of calls

def test_a_read_is_answered_from_the_records_and_recorded_with_the_door(client):
    account = first_account(client)
    before = len(door_calls(client))
    answer = call(client, READS, "get_thing", {"thing-id": account["id"]})["result"]
    assert "isError" not in answer
    assert answer["_meta"] == {"demo_data": True}
    assert json.loads(answer["content"][0]["text"]) == {"ThingId": account["id"], "ThingName": account["name"]}
    listed = json.loads(call(client, ALL, "list_things", {"limit": 2})["result"]["content"][0]["text"])
    assert len(listed["Things"]) == 2 and listed["Server"] == "all" and listed["Today"] == "2026-11-30"
    assert listed["Origin"] == "http://testserver/sales"
    assert listed["User"] == "nobody" and listed["Options"] == {}
    asked = call(client, f"{ALL}?effects=read&user=EMP-3352", "list_things", {"limit": 1})["result"]
    assert json.loads(asked["content"][0]["text"])["Options"] == {"user": "EMP-3352"}
    noted = door_calls(client, before)
    assert [(c["system"], c["door"], c["server"], c["operation"], c["effect"], c["outcome"], c["method"], c["path"])
            for c in noted] == [
        ("sales", "examplecrm", "reads", "get_thing", "read", "answered", "MCP", "/examplecrm/api/mcp/v1/reads"),
        ("sales", "examplecrm", "all", "list_things", "read", "answered", "MCP", "/examplecrm/api/mcp/v1/all"),
        ("sales", "examplecrm", "all", "list_things", "read", "answered", "MCP", "/examplecrm/api/mcp/v1/all")]
    assert client.get("/admin/changes", headers=H).json()["changed"] is False
    assert [c["operation"] for c in calls(client, system="sales")[-3:]] == ["get_thing", "list_things", "list_things"]


def test_a_change_is_real_is_recorded_and_is_put_back_by_a_reset_of_the_system(client):
    account = first_account(client)
    client.post("/admin/mark", headers=H)
    answer = call(client, ALL, "rename_thing", {"thing-id": account["id"], "body": {"ThingName": "Renamed Ltd"}})
    assert json.loads(answer["result"]["content"][0]["text"]) == {"success": True, "ThingId": account["id"]}
    assert first_account(client)["name"] == "Renamed Ltd"

    changes = client.get("/admin/changes", params={"since": "mark", "values": "true"}, headers=H).json()
    assert changes["changed"] is True
    assert list(changes["record_sets"]) == ["sl_accounts"]
    assert changes["changed_by"] == {"sales": ["sl_accounts"]}
    assert "Renamed Ltd" in json.dumps(changes["record_sets"])
    noted = client.get("/admin/calls", params={"since": "mark"}, headers=H).json()
    assert noted["by_effect"]["change"] == 1 and noted["by_effect"]["draft"] == 0
    assert noted["by_outcome"]["applied"] == 1
    mine = [c for c in noted["items"] if c["door"] == "examplecrm"]
    assert [(c["operation"], c["effect"], c["outcome"], c["server"]) for c in mine] == [
        ("rename_thing", "change", "applied", "all")]

    put_back = client.post("/admin/reset/sales", headers=H).json()
    assert put_back["put_back"] == ["sl_accounts"]
    assert first_account(client)["name"] == account["name"]


def test_a_refusal_by_a_tool_keeps_the_product_error_shape_and_changes_nothing(client):
    before = len(door_calls(client))
    answer = call(client, ALL, "refuse_me")["result"]
    assert answer["isError"] is True
    assert json.loads(answer["content"][0]["text"]) == [{"errorCode": "RULE_BROKEN",
                                                         "message": "Rule SR-0 does not allow this."}]
    missing = call(client, ALL, "get_thing", {"thing-id": "ACC-0"})["result"]
    assert missing["isError"] is True and json.loads(missing["content"][0]["text"])[0]["errorCode"] == "NOT_FOUND"
    noted = door_calls(client, before)
    assert [(c["operation"], c["outcome"], c["reason"]) for c in noted] == [
        ("refuse_me", "refused", "Rule SR-0 does not allow this."),
        ("get_thing", "refused", "There is no such account.")]
    assert client.get("/admin/changes", headers=H).json()["changed"] is False


def test_a_fault_in_a_door_is_said_as_a_fault_and_recorded(client):
    before = len(door_calls(client))
    reply = rpc(client, ALL, "tools/call", {"name": "boom", "arguments": {}}).json()
    assert reply["error"]["code"] == -32603
    assert "ValueError" in reply["error"]["message"] and "fault in the door" not in reply["error"]["message"]
    noted = door_calls(client, before)
    assert [(c["operation"], c["outcome"]) for c in noted] == [("boom", "refused")]


def answered_by(app, client, handler):
    """The answer of a tool of the made-up door whose handler is this one."""
    door = make_door(door="otherdoor")
    door.handlers["get_thing"] = handler
    install_door(next(r.app for r in app.routes if getattr(r, "name", None) == "sales"), app.state.ctx, door)
    return call(client, "/sales/otherdoor/mcp", "get_thing", {"thing-id": "x"})["result"]


@pytest.mark.parametrize("value, texts", [
    (Blocks(["- First: {}", "second, caf\u00e9"]), ["- First: {}", "second, caf\u00e9"]),
    (Blocks(["only"]), ["only"]),
    (["a", "b"], ['["a", "b"]']),       # a plain list is one block of JSON, as ever
    ("plain text", ["plain text"]),
    ({"a": 1}, ['{"a": 1}']),
])
def test_an_answer_of_several_blocks_is_one_text_per_block(app, client, value, texts):
    answer = answered_by(app, client, lambda call: value)
    assert answer == {"content": [{"type": "text", "text": text} for text in texts], "_meta": {"demo_data": True}}


@pytest.mark.parametrize("payload, text", [
    ('Error reading a thing: 404 Not Found - {"status":"error"}', 'Error reading a thing: 404 Not Found - {"status":"error"}'),
    ("", ""),
    ([{"errorCode": "X"}], '[{"errorCode": "X"}]'),
    ({"error": "no"}, '{"error": "no"}'),
    (None, "One plain sentence."),
])
def test_a_refusal_whose_payload_is_a_text_is_shown_as_it_is(app, client, payload, text):
    def refuses(call):
        raise DoorError(payload, "One plain sentence.")

    answer = answered_by(app, client, refuses)
    assert answer == {"isError": True, "content": [{"type": "text", "text": text}], "_meta": {"demo_data": True}}
    noted = [c for c in calls(client) if c.get("door") == "otherdoor"]
    assert [(c["outcome"], c["reason"]) for c in noted] == [("refused", "One plain sentence.")]


def post_raw(client, url, text):
    """Send a JSON-RPC message as written, so that half of a character pair reaches the door as a client sends it."""
    return client.post(url, headers={**H, "Content-Type": "application/json"}, content=text.encode("ascii"))


@pytest.mark.parametrize("arguments, named", [
    ('{"thing-id": "ACC-1201", "body": {"ThingName": "Emoji Ltd \\ud83d"}}', "Argument body.ThingName"),
    ('{"thing-id": "ACC-1201", "body": {"ThingName": "ok", "Tag\\udc00": 1}}', "A name inside Argument body"),
    ('{"thing-id": "ACC-1201", "body": {"ThingName": ["a", {"b": "x\\ud800y"}]}}', "Argument body.ThingName[1].b"),
    ('{"thing-id": "ACC-\\ud83d", "body": {"ThingName": "ok"}}', "Argument thing-id"),
    ('{"thing-id": "ACC-1201", "body": {"ThingName": "ok"}, "x\\udfff": 1}', "An argument name"),
])
def test_half_of_a_character_pair_is_refused_and_nothing_breaks(client, store, arguments, named):
    """An emoji cut in two is not text. Stored, it would make the company's own reads of the record fail."""
    before, start = copy.deepcopy(store.data["sl_accounts"]), len(door_calls(client))
    reply = post_raw(client, ALL, '{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": '
                                  '{"name": "rename_thing", "arguments": ' + arguments + "}}")
    assert reply.status_code == 200, reply.text
    answer = reply.json()["result"]
    assert answer["isError"] is True
    text = answer["content"][0]["text"]
    assert text.startswith(named + " holds half of a character pair (U+D") and "send the whole character" in text
    text.encode("utf-8")  # the sentence itself can be written out
    assert store.data["sl_accounts"] == before
    noted = door_calls(client, start)  # the list of calls still answers, and holds the refusal
    assert [(c["operation"], c["outcome"]) for c in noted] == [("rename_thing", "refused")]
    assert noted[0]["reason"].startswith(named)
    assert client.get("/sales/accounts", headers=H).status_code == 200
    assert client.get("/admin/changes", params={"values": "true"}, headers=H).json()["changed"] is False


@pytest.mark.parametrize("arguments, named", [
    ('{"thing-id": "ACC-1201", "body": {"ThingName": NaN}}', "Argument body.ThingName"),
    ('{"thing-id": "ACC-1201", "body": {"ThingName": "ok", "Sizes": [1, {"b": -Infinity}]}}', "Argument body.Sizes[1].b"),
    ('{"thing-id": 1e999, "body": {}}', "Argument thing-id"),
])
def test_a_number_that_is_not_finite_is_refused_by_name_and_nothing_is_written(client, store, arguments, named):
    before, start = copy.deepcopy(store.data["sl_accounts"]), len(door_calls(client))
    reply = post_raw(client, ALL, '{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": '
                                  '{"name": "rename_thing", "arguments": ' + arguments + "}}")
    answer = reply.json()["result"]
    says = (f"{named} is not a finite number (NaN, infinity, or a number too large to hold). Send an ordinary number or "
            "leave it out.")
    assert answer["isError"] is True and answer["content"][0]["text"] == says
    assert store.data["sl_accounts"] == before
    assert [(c["operation"], c["outcome"], c["reason"]) for c in door_calls(client, start)] == [("rename_thing", "refused", says)]


def test_a_whole_character_pair_is_text(client, store):
    reply = post_raw(client, ALL, '{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": '
                                  '"rename_thing", "arguments": {"thing-id": "ACC-1201", "body": '
                                  '{"ThingName": "Smile \\ud83d\\ude00 Ltd"}}}}')
    assert reply.json()["result"].get("isError") is not True
    assert store.data["sl_accounts"]["ACC-1201"]["name"] == "Smile \U0001F600 Ltd"
    assert client.get("/sales/accounts", headers=H).status_code == 200
    assert client.get("/admin/changes", params={"values": "true"}, headers=H).status_code == 200


def test_a_reason_is_always_kept_in_a_form_that_can_be_listed(app, client):
    """Whatever text a door's own code puts into a reason, the list of calls can still be written out."""
    door = make_door(door="halfdoor")
    door.handlers["refuse_me"] = lambda call: (_ for _ in ()).throw(
        DoorError([{"errorCode": "X", "message": "no"}], "The record holds \ud83d, which is not text."))
    install_door(next(r.app for r in app.routes if getattr(r, "name", None) == "sales"), app.state.ctx, door)
    assert call(client, "/sales/halfdoor/api/mcp/v1/all", "refuse_me")["result"]["isError"] is True
    listed = client.get("/admin/calls", headers=H)
    assert listed.status_code == 200
    assert [c["reason"] for c in listed.json()["items"] if c.get("door") == "halfdoor"] == [
        "The record holds U+D83D, which is not text."]


def test_a_tool_of_the_door_that_the_server_does_not_have_is_unknown_there_and_noted(client):
    start = len(door_calls(client))
    reply = rpc(client, READS, "tools/call", {"name": "rename_thing",
                                              "arguments": {"thing-id": "ACC-1201", "body": {"ThingName": "x"}}})
    assert reply.json()["error"] == {"code": -32602, "message": "Unknown tool rename_thing"}
    assert rpc(client, READS, "tools/call", {"name": "made_up"}).json()["error"]["code"] == -32602
    assert rpc(client, READS, "tools/call", {"name": ["rename_thing"]}).json()["error"]["code"] == -32602
    noted = door_calls(client, start)  # a name that is no tool of the door has no effect to note
    assert [(c["operation"], c["server"], c["effect"], c["outcome"], c["reason"]) for c in noted] == [
        ("rename_thing", "reads", "change", "refused", "rename_thing is not a tool of Reads.")]
    assert client.get("/admin/changes", headers=H).json()["changed"] is False


def test_brackets_nested_too_deep_to_read_are_not_json(client):
    deep = "[" * 100000
    assert post_raw(client, ALL, deep).status_code == 400
    assert post_raw(client, f"{BASE}/messages?session_id=none", deep).status_code in (400, 404)


def test_the_notice_ends_with_one_full_stop_whatever_the_name_of_the_vendor():
    for vendor in ("Example Vendor Ltd", "Example Vendor, Inc."):
        door = make_door(vendor=vendor)
        notice = door.notice(door.servers["all"])
        assert notice.endswith(f"endorsed by {vendor.rstrip('.')}.") and not notice.endswith("..")
        assert door.describe()["vendor"] == vendor  # the recorded name is not changed


# ------------------------------------------------------------ the key, the transports, the door's own page

def test_the_addresses_need_the_key_and_take_it_either_way(client):
    for url in (ALL, READS, f"{BASE}/mcp", BASE, f"{BASE}/sse", f"{BASE}/messages?session_id=x"):
        assert rpc(client, url, "tools/list", headers={}).status_code == 401, url
        assert rpc(client, url, "tools/list", headers={"X-API-Key": "wrong"}).status_code == 401, url
    assert client.get(f"{BASE}/sse").status_code == 401
    assert rpc(client, ALL, "tools/list", headers={"Authorization": f"Bearer {KEY}"}).status_code == 200


def test_the_plain_http_parts_of_the_transport(client):
    assert client.get(ALL, headers=H).status_code == 405
    assert client.get(ALL, headers=H).headers["allow"] == "POST, DELETE"
    assert client.delete(ALL, headers=H).status_code == 200
    assert client.post(ALL, headers=H, content=b"not json").status_code == 400
    note = client.post(ALL, headers=H, json={"jsonrpc": "2.0", "method": "notifications/initialized"})
    assert note.status_code == 202
    batch = client.post(ALL, headers=H, json=[
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 7, "method": "ping"},
        {"jsonrpc": "2.0", "id": 8, "method": "tools/list"}]).json()
    assert [r["id"] for r in batch] == [7, 8]
    assert client.post(f"{BASE}/messages?session_id=none", headers=H, json={}).status_code == 404
    assert client.post(ALL, headers=H, json="text").json()["error"]["code"] == -32600


def test_the_door_says_what_it_is_without_a_key_and_shows_no_key(client):
    reply = client.get(BASE)
    assert reply.status_code == 200
    about = reply.json()
    assert KEY not in reply.text
    assert about["door"] == "examplecrm" and about["product"] == "Example CRM" and about["system"] == "sales"
    assert about["address"] == "http://testserver/sales/examplecrm/mcp"
    assert about["sse_address"] == "http://testserver/sales/examplecrm/sse"
    assert [s["address"] for s in about["servers"]] == [f"http://testserver{ALL}", f"http://testserver{READS}"]
    assert about["servers"][0]["real_address"] == "https://vendor.example/api/mcp/v1/all"
    assert about["servers"][0]["default"] is True and about["servers"][1]["default"] is False
    assert about["servers"][0]["reads"] == ["list_things", "get_thing", "boom"]
    assert about["servers"][0]["changes"] == ["rename_thing", "refuse_me"]
    assert "not affiliated with or endorsed by Example Vendor Ltd" in about["notice"]
    assert about["checked_on"] == "2026-12-27" and about["sources"] == ["https://vendor.example/mcp"]


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="module")
def live():
    """A real server with the made-up door, for a real MCP client."""
    app = with_door(create_app(make_env()))
    port = free_port()
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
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


async def _over_http(url, tool, args):
    async with httpx.AsyncClient(headers={"X-API-Key": KEY}) as http:
        async with streamable_http_client(url, http_client=http) as streams:
            async with ClientSession(streams[0], streams[1]) as session:
                started = await session.initialize()
                tools = (await session.list_tools()).tools
                return started, tools, await session.call_tool(tool, args)


async def _over_sse(url, tool, args):
    async with sse_client(url, headers={"X-API-Key": KEY}) as streams:
        async with ClientSession(streams[0], streams[1]) as session:
            started = await session.initialize()
            tools = (await session.list_tools()).tools
            return started, tools, await session.call_tool(tool, args)


def test_a_real_client_over_streamable_http(live):
    started, tools, answer = asyncio.run(asyncio.wait_for(_over_http(f"{live}{READS}", "list_things", {"limit": 3}), 60))
    assert started.server_info.name == "example-crm-reads"
    assert [t.name for t in tools] == ["list_things", "get_thing"]
    assert answer.is_error is False
    assert len(json.loads(answer.content[0].text)["Things"]) == 3


def test_a_real_client_over_sse_keeps_the_server_and_the_effects_of_its_address(live):
    started, tools, answer = asyncio.run(asyncio.wait_for(_over_sse(
        f"{live}{ALL}/sse?effects=read", "rename_thing", {"thing-id": "ACC-1201", "body": {"ThingName": "X"}}), 60))
    assert started.server_info.name == "example-crm-all"
    assert [t.name for t in tools] == ["list_things", "get_thing", "boom"]
    assert answer.is_error is True
    assert "lists only the tools that read" in answer.content[0].text
    started, tools, answer = asyncio.run(asyncio.wait_for(
        _over_sse(f"{live}{BASE}/sse?user=EMP-3352", "list_things", {"limit": 1}), 60))
    assert [t.name for t in tools] == SPEC["servers"][0]["tools"]
    assert len(json.loads(answer.content[0].text)["Things"]) == 1
    assert json.loads(answer.content[0].text)["User"] == "EMP-3352"


def test_a_message_over_the_limit_is_refused_over_sse(live):
    """The same refusal as on the other transport, sent down the stream that belongs to the session."""
    start, end = b'{"jsonrpc": "2.0", "id": 7, "method": "ping", "x": "', b'"}'
    whole = start + b"x" * (MOST - len(start) - len(end)) + end
    with httpx.Client(headers={"X-API-Key": KEY}, timeout=60) as http, http.stream("GET", f"{live}{ALL}/sse") as stream:
        told = (line.removeprefix("data: ") for line in stream.iter_lines() if line.startswith("data: "))
        messages = f"{live}{next(told)}"
        for content, answer in ((whole + b" ", {"id": None, "error": {
                                    "code": -32600, "message": "The body is over 5 MB. Send a smaller one."}}),
                                (whole, {"id": 7, "result": {}})):
            assert httpx.post(messages, headers={"X-API-Key": KEY}, content=content, timeout=60).status_code == 202
            assert json.loads(next(told)) == {"jsonrpc": "2.0", **answer}


def test_the_hints_a_vendor_publishes_for_a_tool_are_given_as_recorded():
    """Without recorded hints a tool carries the hints of its effect. Recorded ones are the vendor's and win."""
    spec = copy.deepcopy(SPEC)
    spec["tools"]["rename_thing"]["annotations"] = {"readOnlyHint": False, "destructiveHint": False,
                                                    "idempotentHint": True, "openWorldHint": True}
    spec["tools"]["get_thing"]["annotations"] = {"idempotentHint": True}
    door = NamedDoor(spec, dict(HANDLERS))
    assert door.tool("rename_thing")["annotations"] == {"readOnlyHint": False, "destructiveHint": False,
                                                        "openWorldHint": True, "idempotentHint": True}
    assert door.tool("get_thing")["annotations"] == {"readOnlyHint": True, "openWorldHint": False, "idempotentHint": True}
    assert door.tool("list_things")["annotations"] == {"readOnlyHint": True, "openWorldHint": False}
    assert door.tool("refuse_me")["annotations"] == {"readOnlyHint": False, "destructiveHint": True, "openWorldHint": False}
    assert SPEC["tools"]["rename_thing"].get("annotations") is None  # the shared spec of these tests is untouched


# ------------------------------------------------------------ a door that cannot be served stops the service

@pytest.mark.parametrize("change, says", [
    (lambda s, h: h.pop("boom"), "The tool boom has no handler."),
    (lambda s, h: h.update(extra=lambda c: None), "There is a handler for extra, which is not a tool of the spec."),
    (lambda s, h: s["servers"][0]["tools"].append("ghost"), "Server all lists the tool ghost, which the spec does not describe."),
    (lambda s, h: s["servers"][0]["tools"].remove("boom"), "The tool boom is on no server."),
    (lambda s, h: s["tools"]["boom"].update(effect="draft"), "The tool boom has the effect 'draft'. Use read or change."),
    (lambda s, h: s["tools"]["boom"].update(inputSchema={"type": "string"}), "The inputSchema of the tool boom is not an object schema."),
    (lambda s, h: s["tools"]["boom"].update(description=""), "The tool boom has no description."),
    (lambda s, h: s.update(door="Example CRM"), "Its key must be lower-case letters, digits and hyphens."),
    (lambda s, h: s.update(default_server="none"), "The default server none is not one of its servers."),
    (lambda s, h: s["servers"][1].update(path="api/mcp/v1/all"), "Servers all and reads share the path api/mcp/v1/all."),
    (lambda s, h: s["servers"][1].update(path="messages"), "The path of server reads is not usable: 'messages'."),
    (lambda s, h: s["servers"][1].update(path="rest"), "The path of server reads is not usable: 'rest'."),
    (lambda s, h: s["servers"][1].update(path="rest-read/v1"), "The path of server reads is not usable: 'rest-read/v1'."),
    (lambda s, h: s["servers"][1].update(id="api"),
     "A server has the id api, which the list of calls keeps for the API face."),
    (lambda s, h: s["servers"][1].update(path="a b"), "The path of server reads is not usable: 'a b'."),
    (lambda s, h: s["servers"][1].update(server_info={}), "Server reads has no server_info name and version."),
    (lambda s, h: s.update(vendor=""), "The spec gives no vendor."),
    (lambda s, h: s["tools"]["boom"].update(annotations={"readOnlyHint": False}),
     "The tool boom is recorded with readOnlyHint false and has the effect 'read'. The two must agree."),
    (lambda s, h: s["tools"]["rename_thing"].update(annotations={"readOnlyHint": True, "idempotentHint": True}),
     "The tool rename_thing is recorded with readOnlyHint true and has the effect 'change'. The two must agree."),
    (lambda s, h: s["tools"]["boom"].update(annotations={"friendlyHint": True}),
     "The annotations of the tool boom must be true or false for some of: readOnlyHint, destructiveHint, "
     "idempotentHint, openWorldHint."),
    (lambda s, h: s["tools"]["boom"].update(annotations={"openWorldHint": "yes"}),
     "The annotations of the tool boom must be true or false for some of: readOnlyHint, destructiveHint, "
     "idempotentHint, openWorldHint."),
    (lambda s, h: s["tools"]["boom"].update(annotations=["readOnlyHint"]),
     "The annotations of the tool boom must be true or false for some of: readOnlyHint, destructiveHint, "
     "idempotentHint, openWorldHint."),
])
def test_a_spec_and_its_code_that_do_not_agree_stop_the_service(change, says):
    spec, handlers = copy.deepcopy(SPEC), dict(HANDLERS)
    change(spec, handlers)
    with pytest.raises(RuntimeError) as stopped:
        NamedDoor(spec, handlers)
    assert says in str(stopped.value)


def test_a_door_is_served_only_on_its_own_system():
    app = create_app(make_env())
    support = next(r.app for r in app.routes if getattr(r, "name", None) == "support")
    with pytest.raises(RuntimeError) as stopped:
        install_door(support, app.state.ctx, make_door())
    assert "sits on sales, not on support" in str(stopped.value)


# ------------------------------------------------------------ the plain door stays as it is

def test_the_plain_door_and_the_documents_are_the_same_with_and_without_a_named_door():
    plain_app, named_app = create_app(make_env()), with_door(create_app(make_env()))
    plain, named = TestClient(plain_app), TestClient(named_app)
    for system in ("sales", "support"):
        assert named.get(f"/{system}/openapi.json").json() == plain.get(f"/{system}/openapi.json").json()
        for method in ("initialize", "tools/list"):
            assert rpc(named, f"/{system}/mcp", method).json() == rpc(plain, f"/{system}/mcp", method).json()
    assert "examplecrm" not in named.get("/sales/openapi.json").text
    assert rpc(plain, ALL, "tools/list").status_code in (404, 405)


def test_every_door_of_this_company_is_recorded_served_and_on_the_first_page():
    """The doors the company really has (company_demo/named): each is served as its spec file records it."""
    app = create_app(make_env())
    client = TestClient(app)
    page = client.get("/").text
    served = doors()
    assert ("Named doors" in page) == bool(served)
    for door in served:
        spec = load_spec(door.key)
        assert spec["door"] == door.key
        about = client.get(f"/{door.system}/{door.key}").json()
        assert about["product"] == spec["product"] and about["checked_on"] == spec["checked_on"]
        assert f"/{door.system}/{door.key}" in page and spec["product"] in page
        for server in spec["servers"]:
            url = f"/{door.system}/{door.key}/{server['path']}"
            tools = rpc(client, url, "tools/list").json()["result"]["tools"]
            assert [t["name"] for t in tools] == server["tools"], url
            for t in tools:
                recorded = spec["tools"][t["name"]]  # a tool that is a route takes what its route records
                schema = derived_schema(recorded, spec["api"]["routes"]) if "route" in recorded else recorded["inputSchema"]
                assert t["inputSchema"] == schema, t["name"]
            started = rpc(client, url, "initialize").json()["result"]
            assert started["serverInfo"] == server["server_info"]
            assert f"It is not {spec['product']}" in started["instructions"]
        for source in spec["sources"]:
            assert source.startswith("https://")


def test_the_page_of_the_company_lists_every_door_and_each_door_has_a_page_of_its_own():
    """README.md is written by tools/make_readme.py. Its table of named doors must be the doors served today."""
    from pathlib import Path

    root = Path(__file__).resolve().parent.parent
    page = (root / "README.md").read_text(encoding="utf-8")
    served = doors()
    assert ("## Named doors" in page) == bool(served)
    rows = [line for line in page.splitlines() if "/README.md) |" in line and line.startswith("| ")]
    assert len(rows) == len(served), "python tools/make_readme.py writes the page again"
    for door, row in zip(served, rows):
        cells = [cell.strip() for cell in row.strip().strip("|").split("|")]
        reads = sum(1 for name in door.tools if door.effect(name) == "read")
        assert cells[0] == door.product and cells[1] == f"`/{door.system}`", row
        assert cells[2] == f"`/{door.system}/{door.key}/mcp`", row
        for server in door.servers.values():
            assert f"`/{door.system}/{door.key}/{server.path}`" in cells[3], row
        assert cells[4:7] == [str(len(door.tools)), str(reads), str(len(door.tools) - reads)], row
        assert cells[7] == f"[what it holds](company_demo/named/{door.key}/README.md)", row
        assert cells[8:] == [str(len(load_spec(door.key).get("api", {}).get("routes", {})))], row
        own = root / "company_demo" / "named" / door.key / "README.md"
        assert own.is_file(), f"{door.key} has no page of its own"
        text = own.read_text(encoding="utf-8")
        assert door.product in text and "not affiliated with or endorsed by" in text
