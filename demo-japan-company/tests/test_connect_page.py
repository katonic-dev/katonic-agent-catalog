"""The Connect page: every address and line it prints is tried here, so the page cannot drift from the service."""

import html
import json
import re

import pytest
from fastapi.testclient import TestClient

from conftest import ALL_SYSTEMS, H, KEY, make_env
from japan_company.app import create_app

SLUG = "japan-company"
LIST = {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}


def block(page, block_id):
    """The text of one block of commands, as a person would copy it."""
    m = re.search(rf'<pre id="{block_id}">(.*?)</pre>', page, re.S)
    assert m, block_id
    return html.unescape(m.group(1))


def servers_of(page):
    return json.loads(block(page, "mcp-json"))["mcpServers"]


def effect_of_tool(tool):
    hints = tool.get("annotations") or {}
    if hints.get("readOnlyHint"):
        return "read"
    return "change" if hints.get("destructiveHint") else "draft"


def test_the_page_needs_no_key_and_never_shows_one(client):
    r = client.get("/connect")
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/html")
    assert KEY not in r.text and "YOUR_KEY" in r.text


def test_the_landing_page_links_to_it(client):
    assert 'href="/connect"' in client.get("/").text


def test_every_system_is_offered_and_written_by_default(client):
    page = client.get("/connect").text
    servers = servers_of(page)
    for system in ALL_SYSTEMS:
        assert f'name="system" value="{system}" checked' in page
        assert servers[f"{SLUG}-{system}"] == {
            "type": "http", "url": f"http://testserver/{system}/mcp?effects=read,draft",
            "headers": {"X-API-Key": "YOUR_KEY"}}


def test_only_the_systems_picked_are_written(client):
    if len(ALL_SYSTEMS) < 2:
        pytest.skip("the company has one system: there is no second one to leave out")
    first, second = ALL_SYSTEMS[0], ALL_SYSTEMS[1]
    page = client.get("/connect", params=[("system", first), ("system", second), ("system", "no-such-system")]).text
    assert sorted(servers_of(page)) == sorted([f"{SLUG}-{first}", f"{SLUG}-{second}"])
    assert "no-such-system" not in page


def test_each_address_lists_only_what_the_choice_allows(client):
    allowed = {"read,draft": {"read", "draft"}, "read": {"read"}, "all": {"read", "draft", "change"}}
    seen = set()
    for choice, effects in allowed.items():
        page = client.get("/connect", params={"effects": choice}).text
        assert f'name="effects" value="{choice}" checked' in page
        for server in servers_of(page).values():
            address = server["url"].removeprefix("http://testserver")
            assert address.endswith("/mcp" if choice == "all" else f"/mcp?effects={choice}")
            r = client.post(address, json=LIST, headers=H)
            assert r.status_code == 200, (address, r.text[:200])
            found = {effect_of_tool(tool) for tool in r.json()["result"]["tools"]}
            assert found <= effects, (address, found)
            seen |= found
    assert "read" in seen


def test_a_choice_the_page_does_not_offer_falls_back_to_read_and_draft(client):
    page = client.get("/connect", params={"effects": "change"}).text
    assert all(server["url"].endswith("/mcp?effects=read,draft") for server in servers_of(page).values())


def test_the_lines_that_check_the_key_and_mark_a_run_work(client):
    page = client.get("/connect").text
    lines = block(page, "check").splitlines() + block(page, "see").splitlines()
    assert len(lines) == 4
    for line in lines:
        m = re.fullmatch(r'curl -s (-X POST )?"http://testserver(/[^"]+)" -H "X-API-Key: YOUR_KEY"', line)
        assert m, line
        send = client.post if m.group(1) else client.get
        assert send(m.group(2), headers=H).status_code == 200, line
        assert send(m.group(2), headers={"X-API-Key": "not-the-key"}).status_code == 401, line


def test_with_sign_in_off_nothing_carries_a_key():
    client = TestClient(create_app(make_env(JAPAN_AUTH="off")))
    page = client.get("/connect").text
    assert "YOUR_KEY" not in page
    assert "X-API-Key" not in block(page, "check") + block(page, "see")
    assert all("headers" not in server for server in servers_of(page).values())
    assert client.get("/admin/state").status_code == 200


def test_the_page_uses_the_address_it_was_reached_at(client):
    page = client.get("/connect", headers={"host": "twin.example.test:9000", "x-forwarded-proto": "https"}).text
    assert all(server["url"].startswith("https://twin.example.test:9000/") for server in servers_of(page).values())
    assert 'curl -s "https://twin.example.test:9000/admin/state"' in block(page, "check")
