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
    "registry": ("get_premises", {"premises_id": "PRM-1104"}, "id", "PRM-1104"),
    "licensing": ("get_licence_application", {"application_id": "LAP-5101"}, "id", "LAP-5101"),
    "cases": ("get_service_request", {"request_id": "REQ-6101"}, "id", "REQ-6101"),
    "benefits": ("get_assistance_application", {"application_id": "HAA-7101"}, "id", "HAA-7101"),
    "grants": ("get_grant_application", {"application_id": "GAP-8101"}, "id", "GAP-8101"),
    "procurement": ("get_tender", {"tender_id": "TND-9101"}, "id", "TND-9101"),
    "council": ("get_agenda_item", {"item_id": "AGI-4101"}, "id", "AGI-4101"),
    "parking": ("get_parking_appeal", {"appeal_id": "PAP-4201"}, "id", "PAP-4201"),
    "housing": ("get_housing_application", {"application_id": "HRA-4301"}, "id", "HRA-4301"),
    "finance": ("get_budget_bid", {"bid_id": "BBD-4501"}, "id", "BBD-4501"),
    "records": ("get_file_series", {"series_id": "FSR-4601"}, "id", "FSR-4601"),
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
