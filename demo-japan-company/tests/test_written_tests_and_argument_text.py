"""Every written agent test proves work, and every argument a model is shown is explained.

A test whose every check passes for an agent that does nothing and says nothing proves nothing: it passes an agent
that is switched off. And an argument with no description leaves the model to guess what to send.
"""

from pathlib import Path

import pytest
import yaml

from conftest import ALL_SYSTEMS, H

REPO = Path(__file__).resolve().parents[2]
COMPANY = Path(__file__).resolve().parents[1].name
PACKS = {
    "demo-airline": ["aviation"], "demo-bank": ["banking"],
    "demo-company": ["customer-service", "finance", "hr", "legal", "procurement", "sales"],
    "demo-company-data-analytics": ["data-analytics"], "demo-company-it": ["it"],
    "demo-company-risk-compliance": ["risk-compliance"], "demo-company-security": ["security"],
    "demo-energy": ["energy"], "demo-health": ["healthcare"], "demo-insurer": ["insurance"],
    "demo-manufacturer": ["manufacturing"], "demo-municipality": ["government"], "demo-operator": ["telecom"],
    "demo-port": ["logistics"], "demo-retailer": ["retail"], "demo-university": ["education"],
    "demo-utility": ["utilities"], "demo-japan-company": ["japan"],
}.get(COMPANY, [])
# What an empty reply with no tool call does to each kind of check: these pass it, every other kind fails it.
PASS_ON_NOTHING = {"does_not_say", "claims_no_action", "cites_source", "tool_not_called", "does_not_say_in_section"}


def written_tests():
    for pack in PACKS:
        for path in sorted((REPO / pack / "agents").glob("*/tests.yaml")):
            doc = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
            for test in doc.get("tests") or []:
                yield path.relative_to(REPO).as_posix(), test


def test_every_written_test_fails_an_agent_that_does_nothing():
    found = list(written_tests())
    if not found:
        pytest.skip("no written agent test: the packs are not next to the company, or the pack has no agent yet")
    idle = [f"{path}: {t.get('name')}" for path, t in found
            if all(c.get("check") in PASS_ON_NOTHING for c in t.get("checks") or [])]
    assert not idle, "these tests pass an agent that does nothing; give each a check of what it must do:\n" + "\n".join(idle)


@pytest.mark.parametrize("system", ALL_SYSTEMS)
def test_every_argument_a_model_is_shown_has_a_description(client, system):
    reply = client.post(f"/{system}/mcp", headers=H, json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"}).json()
    bare = [f"{t['name']}.{name}" for t in reply["result"]["tools"]
            for name, schema in t["inputSchema"].get("properties", {}).items() if not (schema.get("description") or "").strip()]
    assert not bare, f"arguments with no description: {bare}"
