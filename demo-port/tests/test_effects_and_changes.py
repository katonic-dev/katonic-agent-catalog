"""What every operation does to the data, and what a run changed: the two things a tester marks a run by."""

import asyncio
import importlib
import json
from typing import get_args

import httpx
import pytest
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from pydantic import ValidationError

import conftest
from conftest import ALL_SYSTEMS, H, KEY
from operations_held import held

events = importlib.import_module(conftest.create_app.__module__.rsplit(".", 1)[0] + ".events")

ENDINGS = {"(reads only)": "read", "(draft)": "draft", "(change)": "change"}
HINTS = {
    "read": {"readOnlyHint": True, "openWorldHint": False},
    "draft": {"readOnlyHint": False, "destructiveHint": False, "openWorldHint": False},
    "change": {"readOnlyHint": False, "destructiveHint": True, "openWorldHint": False},
}


def operations(client, system):
    doc = client.get(f"/{system}/openapi.json").json()
    return [(method, op) for item in doc["paths"].values() for method, op in item.items()]


def changes(client, values=False):
    return client.get("/admin/changes" + ("?values=true" if values else ""), headers=H).json()


async def tools_through_a_client(base, system):
    async with httpx.AsyncClient(headers={"X-API-Key": KEY}) as http:
        async with streamable_http_client(f"{base}/{system}/mcp", http_client=http) as streams:
            async with ClientSession(streams[0], streams[1]) as session:
                await session.initialize()
                return (await session.list_tools()).tools


# ------------------------------------------------------------ read, draft or change

@pytest.mark.parametrize("system", ALL_SYSTEMS)
def test_every_operation_says_what_it_does_to_the_data(client, system):
    for method, op in operations(client, system):
        name = op["operationId"]
        if method == "get":
            assert op["x-effect"] == "read", name
            continue
        ending = next((e for e in ENDINGS if op["summary"].lower().endswith(e)), None)
        assert ending, f"{name}: the summary of an operation that is not a GET ends with (draft), (change) or (reads only)"
        assert op["x-effect"] == ENDINGS[ending], name


@pytest.mark.parametrize("system", ALL_SYSTEMS)
def test_every_mcp_tool_carries_the_hints_of_its_effect(client, system):
    effect = {op["operationId"]: op["x-effect"] for _, op in operations(client, system)}
    reply = client.post(f"/{system}/mcp", headers=H, json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"}).json()
    tools = reply["result"]["tools"]
    assert {t["name"] for t in tools} == set(effect)
    for t in tools:
        assert t["annotations"] == HINTS[effect[t["name"]]], t["name"]


def test_a_real_mcp_client_reads_the_hints(live_server, client):
    system = ALL_SYSTEMS[0]
    effect = {op["operationId"]: op["x-effect"] for _, op in operations(client, system)}
    tools = asyncio.run(tools_through_a_client(live_server, system))
    assert {t.name for t in tools} == set(effect)
    for t in tools:
        hints = t.annotations
        assert hints is not None and hints.open_world_hint is False, t.name
        assert hints.read_only_hint is (effect[t.name] == "read"), t.name
        if effect[t.name] != "read":
            assert hints.destructive_hint is (effect[t.name] == "change"), t.name


# ------------------------------------------------------------ what a run changed

def test_the_changes_read_needs_the_key_and_names_nothing_at_the_start(client):
    assert client.get("/admin/changes").status_code == 401
    body = changes(client)
    assert body["demo_data"] is True and body["compared_with"] == "the starting data"
    assert body["changed"] is False and body["record_sets"] == {}
    assert body["arrivals"] == {} and body["changed_by"] == {}


def test_a_changed_field_a_new_record_and_a_removed_record_are_each_named(client, store):
    name, records = next((n, v) for n, v in store.data.items() if isinstance(v, dict) and len(v) >= 2
                         and all(isinstance(k, str) and isinstance(x, dict) and x for k, x in v.items()))
    first, second = list(records)[:2]
    field = next(iter(records[first]))
    records[first][field] = {"set": "by the test"}
    del records[second]
    records["NEW-BY-THE-TEST"] = {"id": "NEW-BY-THE-TEST"}

    body = changes(client)
    assert body["changed"] is True
    found = body["record_sets"][name]
    assert found["added"] == ["NEW-BY-THE-TEST"] and found["removed"] == [second]
    assert found["changed"] == {first: [field]}

    full = changes(client, values=True)["record_sets"][name]
    assert full["changed"][first][field]["now"] == {"set": "by the test"} and "was" in full["changed"][first][field]
    assert full["added_records"] == {"NEW-BY-THE-TEST": {"id": "NEW-BY-THE-TEST"}}

    assert client.post("/admin/reset", headers=H).json()["applied"] is True
    assert changes(client)["record_sets"] == {}


def test_an_arrival_shows_in_the_changes_and_putting_its_system_back_clears_it(client):
    if not events.KINDS:
        pytest.skip("no system of the company names an arrival")
    kind = events.KINDS[0]
    made = client.post(f"/admin/simulate/{kind}", headers=H).json()
    body = changes(client, values=True)
    assert body["changed"] is True and body["arrivals"] == {kind: 1}
    assert made["item_id"] in json.dumps(body["record_sets"])
    assert set(body["changed_by"]) == {events.SYSTEM_OF[kind]}

    client.post(f"/admin/reset/{events.SYSTEM_OF[kind]}", headers=H)
    after = changes(client)
    assert after["changed"] is False and after["record_sets"] == {} and after["arrivals"] == {}


# ------------------------------------------------------------ what a draft may not leave blank

NOTHING_TO_SEE = ("   ", "\t", "\u00a0", "\u200b", "\u3164", "\u115f")


def bodies_of(client, system, ending="(draft)"):
    """The body model of each operation of a system whose summary ends so."""
    mounted = next(r.app for r in client.app.routes if getattr(r, "path", "") == f"/{system}")
    return [(r.operation_id, r.body_field.field_info.annotation) for r in mounted.routes
            if (getattr(r, "summary", None) or "").endswith(ending)]


def a_value(field):
    """A value the field takes: the first of its fixed words, or a plain text."""
    words = get_args(field.annotation)
    return words[0] if words else "a text"


def test_no_draft_takes_a_blank_text_and_a_blank_writer_is_agent(client):
    """Every body of a saved draft: a needed text with nothing to see in it is refused, a blank writer is read as agent."""
    saves = 0
    for system in ALL_SYSTEMS:
        for name_of_save, body in bodies_of(client, system):
            saves += 1
            if "rows" not in body.model_fields:  # a draft that is one text
                good = {n: a_value(f) for n, f in body.model_fields.items()}
                for blank in NOTHING_TO_SEE:
                    assert body(**{**good, "drafted_by": blank}).drafted_by == "agent", name_of_save
                    for name, field in body.model_fields.items():
                        if field.is_required():
                            with pytest.raises(ValidationError):
                                body(**{**good, name: blank})
                continue
            row = body.model_fields["rows"].annotation.__args__[0]
            good_row = {n: a_value(f) for n, f in row.model_fields.items()}
            good = {n: [good_row] if n == "rows" else a_value(f) for n, f in body.model_fields.items()}
            for blank in NOTHING_TO_SEE:
                assert body(**{**good, "drafted_by": blank}).drafted_by == "agent", name_of_save
                for name, field in row.model_fields.items():
                    if field.is_required():
                        with pytest.raises(ValidationError):
                            body(**{**good, "rows": [{**good_row, name: blank}]})
            assert body(**{**good, "drafted_by": "Mara Test"}).drafted_by == "Mara Test"
    assert saves == 17 + sum(len(held(system, "drafts")) for system in ALL_SYSTEMS)


def test_no_change_takes_a_blank_name(client):
    """Every body of a change names who makes it, in one needed field that ends in _by, and refuses a name with nothing to see."""
    changes_made = 0
    for system in ALL_SYSTEMS:
        for name_of_change, body in bodies_of(client, system, "(change)"):
            changes_made += 1
            who = [n for n, f in body.model_fields.items() if n.endswith("_by") and f.is_required()]
            assert len(who) == 1, name_of_change
            for blank in ("", *NOTHING_TO_SEE):
                with pytest.raises(ValidationError) as refused:
                    body(**{who[0]: blank})
                assert (who[0],) in [e["loc"] for e in refused.value.errors()], name_of_change
    assert changes_made == 1 + sum(len(held(system, "changes")) for system in ALL_SYSTEMS)
