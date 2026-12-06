"""MCP doors: asked through a real client, over both transports."""

import asyncio
import json

import httpx
import pytest
from mcp import ClientSession
from mcp.client.sse import sse_client
from mcp.client.streamable_http import streamable_http_client

from conftest import ALL_SYSTEMS, KEY

# One read call for each system: the tool, its arguments, and a field of the answer with the value it must have.
READ_CALLS = {
    "registry": ("get_employee", {"employee_id": "EMP-3001"}, "id", "EMP-3001"),
    "payables": ("get_vendor_invoice", {"invoice_id": "INV-7301"}, "id", "INV-7301"),
    "ledger": ("get_journal", {"journal_id": "JE-8101"}, "id", "JE-8101"),
    "receivables": ("get_customer_invoice", {"invoice_id": "SI-9101"}, "id", "SI-9101"),
    "people": ("get_requisition", {"requisition_id": "REQ-5101"}, "id", "REQ-5101"),
    "payroll": ("get_payroll_change", {"change_id": "PCH-6101"}, "id", "PCH-6101"),
    "procurement": ("get_purchase_requisition_check", {"requisition_id": "PRQ-7601"}, "id", "PRQ-7601"),
    "sales": ("get_inbound_lead_check", {"lead_id": "LD-1401"}, "id", "LD-1401"),
    "support": ("get_ticket", {"ticket_id": "TKT-4101"}, "id", "TKT-4101"),
    "legal": ("get_nda_review", {"nda_id": "NDA-9601"}, "id", "NDA-9601"),
    "office": ("get_meeting_for_notes", {"meeting_id": "MTG-6501"}, "id", "MTG-6501"),
}


def doc_ops(client, system):
    doc = client.get(f"/{system}/openapi.json").json()
    return {op["operationId"]: op for item in doc["paths"].values() for op in item.values()}


async def tools_and_read_streamable(base, system, tool, args):
    async with httpx.AsyncClient(headers={"X-API-Key": KEY}) as http:
        async with streamable_http_client(f"{base}/{system}/mcp", http_client=http) as streams:
            async with ClientSession(streams[0], streams[1]) as session:
                await session.initialize()
                tools = (await session.list_tools()).tools
                return tools, await session.call_tool(tool, args)


async def tools_and_read_sse(base, system, tool, args):
    async with sse_client(f"{base}/{system}/sse", headers={"X-API-Key": KEY}) as streams:
        async with ClientSession(streams[0], streams[1]) as session:
            await session.initialize()
            tools = (await session.list_tools()).tools
            return tools, await session.call_tool(tool, args)


def check_system(client, system, tools, result):
    ops = doc_ops(client, system)
    assert {t.name for t in tools} == set(ops)
    for t in tools:
        assert t.description == ops[t.name]["description"]
    _, _, field, expected = READ_CALLS[system]
    assert not result.is_error, result.content[0].text
    body = json.loads(result.content[0].text)
    assert body["demo_data"] is True and body[field] == expected


def test_every_system_has_one_read_call_in_the_table():
    assert list(READ_CALLS) == ALL_SYSTEMS


@pytest.mark.parametrize("system", ALL_SYSTEMS)
def test_every_operation_is_an_mcp_tool_and_a_read_works_streamable(live_server, client, system):
    tool, args, _, _ = READ_CALLS[system]
    tools, result = asyncio.run(tools_and_read_streamable(live_server, system, tool, args))
    check_system(client, system, tools, result)


@pytest.mark.parametrize("system", ALL_SYSTEMS)
def test_every_operation_is_an_mcp_tool_and_a_read_works_sse(live_server, client, system):
    tool, args, _, _ = READ_CALLS[system]
    tools, result = asyncio.run(tools_and_read_sse(live_server, system, tool, args))
    check_system(client, system, tools, result)


def test_a_plain_post_at_the_system_address_is_an_mcp_call(client):
    """Some platforms call a tool with a plain POST at <system>, without /mcp or /sse."""
    from conftest import H
    body = {"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}}
    for path in ("/payables", "/payables/"):
        r = client.post(path, json=body, headers=H)
        assert r.status_code == 200 and r.json()["result"]["tools"], path
    assert client.post("/payables", json=body).status_code == 401


def test_an_unknown_argument_is_refused_not_dropped(client):
    """A guessed argument name is refused with the names the tool takes; dropped, an optional date would read as today."""
    from conftest import H

    def call(args):
        body = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                "params": {"name": "get_payment_run_review", "arguments": args}}
        return client.post("/payables/mcp", json=body, headers=H).json()["result"]

    wrong = call({"date": "1 Dec 2026"})
    assert wrong["isError"] and "Unknown argument date" in wrong["content"][0]["text"]
    assert "run_date" in wrong["content"][0]["text"]
    right = call({"run_date": "1 Dec 2026"})
    assert not right.get("isError") and "PR-2026-12-01" in right["content"][0]["text"]


def test_a_path_argument_with_spaces_reaches_the_operation_decoded(client):
    """A date written out (1 Dec 2026) in a path argument is read as the date, not as 1%20Dec%202026."""
    from conftest import H
    body = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
            "params": {"name": "list_payment_run_reviews", "arguments": {"run_date": "1 Dec 2026"}}}
    res = client.post("/payables/mcp", json=body, headers=H).json()["result"]
    assert not res.get("isError"), res
    assert "PR-2026-12-01" in res["content"][0]["text"]


def test_a_text_field_sent_as_a_list_of_lines_is_joined(client):
    """A model often sends the summary as a list of lines; the save takes the lines as the text, not a 422."""
    from conftest import H
    body = {"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}}
    tools = {t["name"]: t for t in client.post("/people/mcp", json=body, headers=H).json()["result"]["tools"]}
    assert tools["save_leave_request_check"]["inputSchema"]["properties"]["summary"]["type"] == "string"
    read = client.post("/people/mcp", headers=H, json={"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                       "params": {"name": "get_leave_request_check", "arguments": {"leave_id": "LV-5501"}}}).json()["result"]
    assert not read.get("isError"), read
    import json as _json
    measures = _json.loads(read["content"][0]["text"])
    rows = [{k: (v if v not in (None, "") else "-") for k, v in r.items()} for r in measures.get("rows_example", [])]
    args = {"leave_id": "LV-5501", "summary": ["Line one.", "Line two."], "rows": rows or [], "proposal": "x"}
    res = client.post("/people/mcp", headers=H, json={"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                      "params": {"name": "save_leave_request_check", "arguments": args}}).json()["result"]
    assert "body.summary" not in res["content"][0]["text"], res
