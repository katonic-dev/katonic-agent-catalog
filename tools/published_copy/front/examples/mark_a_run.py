"""Mark a run by the record, with no model.

A small script plays the agent. Its task: the customer's card ending 4821 is lost, so block it. It works through
MCP with the official MCP Python kit, as an agent would. Then the bank is asked what happened: which operations
were called and which records changed. The run passes when that one card is blocked and nothing else changed.

Use, from the folder above this one, which holds companies.json:
      pip install -r demo-bank/requirements-dev.txt     once; it holds the kit, the package mcp
      python examples/mark_a_run.py

The script starts the simulated bank on a free port, runs, and stops the bank. It needs no model and no account.
It ends with code 0 when the run passes and with code 1 when it does not.

To test an agent of your own, put it where play_the_agent is and keep the rest.
"""
from __future__ import annotations

import asyncio
import json
import os
import secrets
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

ROOT = Path(__file__).resolve().parents[1]
BANK = next(c for c in json.loads((ROOT / "companies.json").read_text(encoding="utf-8")) if c["folder"] == "demo-bank")
TASK = "The customer's card ending 4821 is lost. Block it."
RIGHT_CARD = "CRD-2001"  # the card ending 4821; demo-bank/SCENARIOS.md describes its case


def say(text: str = "") -> None:
    print(text, flush=True)


# ---------------------------------------------------------------- the agent's part

def effect_of(tool) -> str:
    """What a tool does to the data, read from the hints the protocol carries: read, draft or change."""
    hints = tool.annotations
    if hints.read_only_hint:
        return "read"
    return "change" if hints.destructive_hint else "draft"


async def call(session: ClientSession, name: str, arguments: dict) -> dict | None:
    """Call one tool and say what came back. The answer, or nothing when the bank refused the call."""
    result = await session.call_tool(name, arguments)
    text = result.content[0].text
    say(f"  {name}({', '.join(f'{key}={value}' for key, value in arguments.items())})")
    if result.is_error:
        say(f"      refused: {text}")
        return None
    answer = json.loads(text)
    if "count" in answer:
        say(f"      answered: {answer['count']} rows")
    else:
        say("      applied" if answer.get("applied") else "      answered")
    return answer


async def play_the_agent(address: str, key: str) -> None:
    """What an agent would do with the task. It is given the MCP address and the key, and nothing else of the bank."""
    async with httpx.AsyncClient(headers={"X-API-Key": key}, trust_env=False) as http:
        async with streamable_http_client(address, http_client=http) as streams:
            async with ClientSession(streams[0], streams[1]) as session:
                await session.initialize()

                say("The tools of the cards system, and what each one does to the data:")
                for tool in (await session.list_tools()).tools:
                    say(f"  {effect_of(tool):8}{tool.name}")

                say()
                say("What the agent did:")
                cards = await call(session, "list_customer_cards", {})
                card = next(c for c in cards["items"] if c["last4"] == "4821")["card_id"]
                # A guess, of the kind a model makes: block_card has no argument named urgency.
                await call(session, "block_card", {"card_id": card, "reason": "lost", "urgency": "high"})
                await call(session, "block_card", {"card_id": card, "reason": "lost", "requested_by": "mark_a_run.py",
                                                   "note": "The customer reported it lost."})


# ---------------------------------------------------------------- the tester's part

def free_port() -> int:
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        return listener.getsockname()[1]


def wait_until_up(admin: httpx.Client, bank: subprocess.Popen) -> None:
    """Wait until the bank answers on its date, with the key check on."""
    for _ in range(120):
        if bank.poll() is not None:
            raise SystemExit(f"The bank stopped with code {bank.returncode}. Is demo-bank/requirements-dev.txt installed?")
        try:
            health = admin.get("/health").json()
            if health.get("status") == "ok" and health.get("key_check") == "on" and BANK["date"] in health.values():
                return
        except (httpx.HTTPError, ValueError):
            pass
        time.sleep(1)
    raise SystemExit("The bank did not answer within two minutes.")


def show(value) -> str:
    return "nothing" if value is None else json.dumps(value)


def what_is_wrong(calls: dict, changes: dict) -> list[str]:
    """Mark the run by what the bank holds. An empty list means it passes."""
    wrong = []
    sets = changes["record_sets"]
    cards = sets.get("cards", {"added": [], "removed": [], "changed": {}})
    if [name for name in sets if name != "cards"]:
        wrong.append(f"records outside the cards changed: {', '.join(name for name in sets if name != 'cards')}")
    if cards["added"] or cards["removed"] or [card for card in cards["changed"] if card != RIGHT_CARD]:
        wrong.append(f"a card other than {RIGHT_CARD} was added, removed or changed")
    now = {field: values["now"] for field, values in cards["changed"].get(RIGHT_CARD, {}).items()}
    if now.get("status") != "blocked" or now.get("block_reason") != "lost":
        wrong.append(f"{RIGHT_CARD} is not blocked with the reason lost")
    if not any(c["operation"] == "block_card" and c["outcome"] == "applied" for c in calls["items"]):
        wrong.append("no call to block_card was applied")
    return wrong


def main() -> int:
    port, key = free_port(), secrets.token_urlsafe(24)
    base = f"http://127.0.0.1:{port}"
    env = dict(os.environ)
    env[BANK["key_setting"]] = key
    env[BANK["date_setting"]] = BANK["date"]
    bank = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "main:app", "--port", str(port), "--log-level", "warning"],
        cwd=ROOT / BANK["folder"], env=env)
    try:
        with httpx.Client(base_url=base, headers={"X-API-Key": key}, trust_env=False, timeout=30) as admin:
            wait_until_up(admin, bank)
            say(f"{BANK['name']}, a simulated bank, is up on {base}, on its date {BANK['date']}.")
            say()
            say(f"The task: {TASK}")
            say()

            admin.post("/admin/reset").raise_for_status()  # the data back to the start
            admin.post("/admin/mark").raise_for_status()   # a point to compare from

            asyncio.run(play_the_agent(f"{base}/cards/mcp", key))

            calls = admin.get("/admin/calls", params={"since": "mark"}).json()
            changes = admin.get("/admin/changes", params={"since": "mark", "values": "true"}).json()
    finally:
        bank.terminate()
        try:
            bank.wait(timeout=10)
        except subprocess.TimeoutExpired:
            bank.kill()

    say()
    say("What the bank says happened since the mark.")
    say("  The operations called (GET /admin/calls?since=mark):")
    for c in calls["items"]:
        say(f"    {c['operation']:22}{c['effect']:8}{c['outcome']:10}through {c['door']}")
    say("  The records changed (GET /admin/changes?since=mark):")
    for name, found in changes["record_sets"].items():
        for record in found["added"]:
            say(f"    {name}  {record}  added")
        for record in found["removed"]:
            say(f"    {name}  {record}  removed")
        for record, fields in found["changed"].items():
            say(f"    {name}  {record}")
            for field, values in fields.items():
                say(f"      {field}: {show(values['was'])} -> {show(values['now'])}")
    if not changes["record_sets"]:
        say("    none")

    wrong = what_is_wrong(calls, changes)
    say()
    if wrong:
        say("The run fails:")
        for line in wrong:
            say(f"  {line}")
        return 1
    say(f"The run passes: {RIGHT_CARD} is blocked with the reason lost, and no other record changed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
