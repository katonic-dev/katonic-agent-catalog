"""Narrower addresses, the list of calls, a mark to compare from, and refusing names an operation does not have."""

import asyncio
import importlib
import json

import httpx
import pytest
from mcp import ClientSession
from mcp.client.sse import sse_client
from mcp.client.streamable_http import streamable_http_client

import conftest
from conftest import ALL_SYSTEMS, H, KEY

events = importlib.import_module(conftest.create_app.__module__.rsplit(".", 1)[0] + ".events")
MADE_UP = "made_up_argument_for_the_test"


def document(client, system, effects=None):
    url = f"/{system}/openapi.json" + (f"?effects={effects}" if effects is not None else "")
    return client.get(url)


def effects_in(doc):
    return {op["operationId"]: op["x-effect"] for item in doc["paths"].values() for op in item.values()
            if isinstance(op, dict) and "operationId" in op}


def rpc(client, system, method, params=None, effects=None):
    url = f"/{system}/mcp" + (f"?effects={effects}" if effects else "")
    reply = client.post(url, headers=H, json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}})
    return reply


def calls(client, **query):
    return client.get("/admin/calls", params=query, headers=H)


def first_operation(client, effect, without_path_params=False):
    """The first operation of the company with this effect: (system, operation id, method, path, operation)."""
    for system in ALL_SYSTEMS:
        doc = document(client, system).json()
        for path, item in doc["paths"].items():
            for method, op in item.items():
                if not isinstance(op, dict) or op.get("x-effect") != effect:
                    continue
                if without_path_params and "{" in path:
                    continue
                return system, op["operationId"], method, path, op
    return None


# ------------------------------------------------------------ an address that lists fewer tools

@pytest.mark.parametrize("system", ALL_SYSTEMS)
def test_the_document_lists_only_the_effects_asked_for(client, system):
    whole = effects_in(document(client, system).json())
    for asked in ("read", "read,draft", "draft,change", "change"):
        r = document(client, system, asked)
        assert r.status_code == 200, r.text
        doc = r.json()
        wanted = set(asked.split(","))
        assert effects_in(doc) == {k: v for k, v in whole.items() if v in wanted}, asked
        assert doc["x-effects-listed"] == [e for e in ("read", "draft", "change") if e in wanted]
        assert "The key still opens every operation." in doc["info"]["description"]
    assert "x-effects-listed" not in document(client, system).json()


def test_a_wrong_effect_is_refused_on_the_document_and_the_mcp_address(client):
    system = ALL_SYSTEMS[0]
    r = document(client, system, "read,write")
    assert r.status_code == 400 and "write" in r.json()["detail"] and r.json()["applied"] is False
    r = rpc(client, system, "tools/list", effects="reads")
    assert r.status_code == 400 and "reads" in r.json()["detail"]


@pytest.mark.parametrize("system", ALL_SYSTEMS)
def test_the_mcp_address_lists_only_the_effects_asked_for(client, system):
    whole = effects_in(document(client, system).json())
    for asked in ("read", "read,draft"):
        tools = rpc(client, system, "tools/list", effects=asked).json()["result"]["tools"]
        assert {t["name"] for t in tools} == {k for k, v in whole.items() if v in asked.split(",")}, asked


def test_through_a_narrow_mcp_address_a_tool_it_does_not_list_is_refused_and_nothing_changes(client):
    found = first_operation(client, "change") or first_operation(client, "draft")
    if found is None:
        pytest.skip("the company has no operation that writes: the registry only reads")
    system, name, *_ = found
    reply = rpc(client, system, "tools/call", {"name": name, "arguments": {}}, effects="read").json()["result"]
    assert reply["isError"] is True and "is not on this address" in reply["content"][0]["text"]
    assert client.get("/admin/changes", headers=H).json()["changed"] is False
    listed = calls(client).json()["items"]
    assert [(c["operation"], c["door"], c["outcome"]) for c in listed] == [(name, "mcp", "refused")]
    assert "is not on this address" in listed[0]["reason"]


async def _sse_tools(base, system, effects):
    async with sse_client(f"{base}/{system}/sse?effects={effects}", headers={"X-API-Key": KEY}) as streams:
        async with ClientSession(streams[0], streams[1]) as session:
            await session.initialize()
            return (await session.list_tools()).tools


def test_the_sse_door_keeps_the_effects_of_its_address(live_server, client):
    system = ALL_SYSTEMS[0]
    reads = {k for k, v in effects_in(document(client, system).json()).items() if v == "read"}
    tools = asyncio.run(_sse_tools(live_server, system, "read"))
    assert {t.name for t in tools} == reads


# ------------------------------------------------------------ the list of calls

def test_the_list_of_calls_needs_the_key_and_is_empty_at_the_start(client):
    assert client.get("/admin/calls").status_code == 401
    body = calls(client).json()
    assert body["count"] == 0 and body["items"] == [] and body["older_calls_dropped"] == 0
    assert body["by_effect"] == {"read": 0, "draft": 0, "change": 0}


def test_a_call_through_the_api_and_one_through_mcp_are_both_listed(client):
    system, name, method, path, _ = first_operation(client, "read", without_path_params=True)
    assert method == "get"
    assert client.get(f"/{system}{path}", headers=H).status_code == 200
    reply = rpc(client, system, "tools/call", {"name": name, "arguments": {}}).json()["result"]
    assert not reply.get("isError"), reply
    listed = calls(client).json()
    assert listed["count"] == 2 and listed["by_effect"]["read"] == 2 and listed["by_outcome"] == {"answered": 2}
    first, second = listed["items"]
    assert (first["system"], first["operation"], first["method"], first["path"], first["door"]) == (
        system, name, "GET", path, "api")
    assert (second["operation"], second["door"], second["status"], second["effect"]) == (name, "mcp", 200, "read")
    assert second["n"] == first["n"] + 1 and first["at"]
    assert calls(client, system=system).json()["count"] == 2
    other = next((s for s in ALL_SYSTEMS if s != system), None)
    if other:
        assert calls(client, system=other).json()["count"] == 0


def test_a_refused_write_is_listed_as_refused_with_its_effect(client):
    found = first_operation(client, "change", without_path_params=True) or \
        first_operation(client, "draft", without_path_params=True)
    if found is None:
        found = first_operation(client, "change") or first_operation(client, "draft")
    if found is None:
        pytest.skip("the company has no operation that writes: the registry only reads")
    system, name, method, path, op = found
    url = "/" + system + path.replace("{", "NO-SUCH-").replace("}", "")
    r = getattr(client, method)(url, headers=H, json={MADE_UP: 1})
    assert r.status_code >= 400
    item = calls(client).json()["items"][-1]
    assert (item["operation"], item["outcome"], item["effect"], item["status"]) == (
        name, "refused", op["x-effect"], r.status_code)


def test_a_full_reset_empties_the_list_and_putting_a_system_back_drops_its_calls(client):
    system, name, method, path, _ = first_operation(client, "read", without_path_params=True)
    client.get(f"/{system}{path}", headers=H)
    assert calls(client).json()["count"] == 1
    client.post(f"/admin/reset/{system}", headers=H)
    assert calls(client).json()["count"] == 0
    client.get(f"/{system}{path}", headers=H)
    client.post("/admin/reset", headers=H)
    assert calls(client).json()["count"] == 0


# ------------------------------------------------------------ a mark to compare from

def test_without_a_mark_a_read_from_the_mark_is_refused(client):
    for url in ("/admin/changes?since=mark", "/admin/calls?since=mark"):
        r = client.get(url, headers=H)
        assert r.status_code == 409 and "POST /admin/mark" in r.json()["detail"], url
    r = client.get("/admin/changes?since=yesterday", headers=H)
    assert r.status_code == 422


def test_after_the_mark_only_what_came_later_is_listed(client, store):
    if events.KINDS:
        kind = events.KINDS[0]
        client.post(f"/admin/simulate/{kind}", headers=H)  # the tester's own set-up
    system, name, method, path, _ = first_operation(client, "read", without_path_params=True)
    client.get(f"/{system}{path}", headers=H)
    made_before = calls(client).json()["count"]

    r = client.post("/admin/mark", headers=H)
    assert r.status_code == 200 and r.json()["applied"] is True and "data" not in r.json()["mark"]
    after = client.get("/admin/changes?since=mark", headers=H).json()
    assert after["changed"] is False and after["record_sets"] == {} and after["arrivals"] == {}
    assert after["compared_with"].startswith("the mark set at")
    assert calls(client, since="mark").json()["count"] == 0

    name_of_set, records = next((n, v) for n, v in store.data.items() if isinstance(v, dict) and v
                                and all(isinstance(x, dict) and x for x in v.values()))
    first = next(iter(records))
    field = "set_by_the_test"
    records[first][field] = "after the mark"
    client.get(f"/{system}{path}", headers=H)

    after = client.get("/admin/changes?since=mark&values=true", headers=H).json()
    assert list(after["record_sets"]) == [name_of_set]
    assert after["record_sets"][name_of_set]["changed"][first][field]["now"] == "after the mark"
    assert calls(client, since="mark").json()["count"] == 1
    assert calls(client).json()["count"] == made_before + 1
    whole = client.get("/admin/changes", headers=H).json()
    if events.KINDS:
        assert whole["arrivals"] == {events.KINDS[0]: 1}

    client.post("/admin/reset", headers=H)
    assert client.get("/admin/changes?since=mark", headers=H).status_code == 409


# ------------------------------------------------------------ a name the operation does not have

def test_through_the_api_an_unknown_query_argument_is_refused_and_named(client):
    system, name, method, path, _ = first_operation(client, "read", without_path_params=True)
    r = client.get(f"/{system}{path}?{MADE_UP}=1", headers=H)
    assert r.status_code == 422, r.text
    assert MADE_UP in r.json()["detail"] and f"لا يوجد في العملية {name} معامل" in r.json()["detail"]
    assert "المعاملات المتاحة" in r.json()["detail"]
    assert r.json()["applied"] is False
    assert client.get(f"/{system}{path}?arguments=", headers=H).status_code == 200


def test_through_the_api_an_unknown_body_field_is_refused_before_anything_is_saved(client):
    found = None
    for effect in ("draft", "change", "read"):
        for system in ALL_SYSTEMS:
            doc = document(client, system).json()
            for path, item in doc["paths"].items():
                for method, op in item.items():
                    if isinstance(op, dict) and op.get("requestBody") and op.get("x-effect") == effect and method != "get":
                        found = found or (system, method, path, op)
    if found is None:
        pytest.skip("no operation of the company takes a body")
    system, method, path, op = found
    url = "/" + system + path.replace("{", "").replace("}", "")
    r = getattr(client, method)(url, headers=H, json={MADE_UP: 1})
    assert r.status_code in (404, 422), r.text
    if r.status_code == 422:
        assert MADE_UP in r.json()["detail"], r.text
    assert client.get("/admin/changes", headers=H).json()["changed"] is False


def test_through_mcp_an_unknown_argument_is_refused_and_listed(client):
    system, name, *_ = first_operation(client, "read", without_path_params=True)
    reply = rpc(client, system, "tools/call", {"name": name, "arguments": {MADE_UP: 1}}).json()["result"]
    assert reply["isError"] is True
    text = reply["content"][0]["text"]
    assert MADE_UP in text and "لم يُرسل الطلب" in text and "معامل باسم" in text
    item = calls(client).json()["items"][-1]
    assert (item["operation"], item["door"], item["outcome"]) == (name, "mcp", "refused")
    reply = rpc(client, system, "tools/call", {"name": name, "arguments": {"arguments": {}}}).json()["result"]
    if "Unknown argument" not in json.dumps(reply):  # the group company's own check takes no wrapper
        assert not reply.get("isError"), reply
