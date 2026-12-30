"""The four tools of the Intercom door that change the company's records, tried through the door's MCP address.

Every change is made on the real seed at the company date 2026-11-30. What is expected is worked out here from the
company's records before the call. What came of it is read from the records, from the company's plain API and from its
own checks. refused() compares the whole of the records and the counters before and after, each time.
"""

import asyncio
import copy
import html
import json
import threading
import time
from datetime import date, datetime, timedelta, timezone

import httpx
import pytest
import uvicorn
from fastapi.testclient import TestClient
from mcp import ClientSession
from mcp.client.sse import sse_client
from mcp.client.streamable_http import streamable_http_client

from company_demo.named import load_spec
from company_demo.named.door import Call, DoorError
from company_demo.named.intercom import rules
from company_demo.named.intercom import workspace as ws
from company_demo.named.intercom.changes import CHANGES
from conftest import H, KEY, TODAY, create_app, free_port, make_env

MCP = "/support/intercom/mcp"
DAY = date.fromisoformat(TODAY)
NOTE, UPDATE, CREATE, REWRITE = "add_internal_note", "update_conversation", "create_article", "update_article"
ME, OTHER, KNOWLEDGE = "EMP-3384", "EMP-3386", "EMP-3389"  # the default teammate, an adviser, one without an inbox seat
SETS = {"TKT": "su_tickets", "EML": "su_emails", "CALL": "su_calls", "CHT": "su_chats",
        "CNV": "su_service_conversations"}
DIGIT = {"TKT": "1", "EML": "2", "CALL": "3", "CHT": "4", "CNV": "5"}
KINDS = ["TKT-4101", "EML-4201", "CALL-4301", "CHT-4401", "CNV-4901"]
OTHERS = KINDS[1:]
WRITTEN = ("state", "snoozed_until", "owner_id", "team", "history")  # the five keys of a door on a conversation
ARTICLE_KEYS = "id title text topics reviewed_on published written_in_full restates figures owner_id".split()
CARD = "4111 1111 1111 1111"
DECEMBER = int(datetime(2026, 12, 4, 9, 30, tzinfo=timezone.utc).timestamp())
CODES = {"not_found", "parameter_not_found", "parameter_invalid", "data_invalid",
         "conversation_already_assigned_to_assignee", "unauthorized"}


@pytest.fixture(scope="module")
def app():
    return create_app(make_env())


@pytest.fixture()
def store(app):
    app.state.ctx.store.reset()
    return app.state.ctx.store


@pytest.fixture()
def client(app, store):
    return TestClient(app)


# ------------------------------------------------------------------ plain Python for the expected values
def num(key):
    return int(key.split("-")[1])


def conv(key):
    return f"{DIGIT[key.split('-')[0]]}{num(key):06d}"


def record_of(store, key):
    return store.data[SETS[key.split("-")[0]]][key]


def secs(text):
    return int(datetime.fromisoformat(text).replace(tzinfo=timezone.utc).timestamp())


def times(value, name=""):
    """Every time at which something happened that a record holds, however deep, and none that is still to come."""
    if isinstance(value, dict):
        for field, held in value.items():
            if field not in ("due_at", "snoozed_until", "until", "promised_callback_on"):
                yield from times(held, field)
    elif isinstance(value, list):
        for held in value:
            yield from times(held, name)
    elif value and name in ("at", "given_at") or value and name.endswith("_at"):
        yield datetime.fromisoformat(value)


def next_time(record):
    """The minute after the last thing that happened on the record, or the start of the company's date."""
    happened = list(times(record))
    if "length_seconds" in record:
        happened.append(datetime.fromisoformat(record["started_at"]) + timedelta(seconds=record["length_seconds"]))
    after = max(happened).replace(second=0) + timedelta(minutes=1)
    return max(after, datetime.fromisoformat(TODAY)).strftime("%Y-%m-%dT%H:%M")


def held_by(store, key):
    """(owner, team name) before a door has written, worked out from the company's record."""
    record, teams = record_of(store, key), list(store.data["su_teams"].values())
    if key.startswith("TKT"):
        return record["owner_id"], record["team"]
    if key.startswith(("CALL", "CHT")):
        mine = [t["name"] for t in teams if record["adviser_id"] in t["advisers"]]
        return record["adviser_id"], mine[0] if mine else None
    if key.startswith("EML"):
        return None, next((t["name"] for t in teams if t["mailbox_of_its_own"] == record["to"].split("@")[0]), None)
    return None, None


def team_number(store, name):
    return next((5000000 + num(t["id"]) for t in store.data["su_teams"].values() if t["name"] == name), 0)


def view(store, key):
    return ws.conversation(store, DAY, key)


def parts(store, key):
    return view(store, key)["conversation_parts"]["conversation_parts"]


# ------------------------------------------------------------------ calling the door
def raw(client, tool, args, query=""):
    reply = client.post(MCP + query, headers=H, json={"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                                                      "params": {"name": tool, "arguments": args}})
    assert reply.status_code == 200, reply.text
    return reply.json()


def noted(client):
    return client.get("/admin/calls?system=support", headers=H).json()["items"][-1]


def applied(client, tool, query="", **args):
    result = raw(client, tool, args, query)["result"]
    text = result["content"][0]["text"]
    assert not result.get("isError"), text
    call = noted(client)
    assert (call["door"], call["operation"], call["effect"], call["outcome"]) == ("intercom", tool, "change", "applied")
    return json.loads(text)


def refused(client, store, code, tool, query="", **args):
    """The message of a refusal, after checking its layout, its code and that nothing at all changed."""
    data, counters = copy.deepcopy(store.data), dict(store.counters)
    result = raw(client, tool, args, query)["result"]
    text = result["content"][0]["text"]
    assert result.get("isError") is True, text
    assert store.data == data and json.dumps(store.data) == json.dumps(data) and store.counters == counters
    payload = json.loads(text)
    assert list(payload) == ["type", "request_id", "errors"] and len(payload["errors"]) == 1
    assert payload["type"] == "error.list" and payload["request_id"] is None
    error = payload["errors"][0]
    assert list(error) == ["code", "message"] and error["code"] == code, error
    call = noted(client)
    assert (call["door"], call["operation"], call["outcome"]) == ("intercom", tool, "refused")
    assert call["reason"] == error["message"][:300]
    return error["message"]


def note(client, key, body="Called the site.", query=""):
    return applied(client, NOTE, query, conversation_id=conv(key), body=body)


def act(client, key, action, query="", **more):
    return applied(client, UPDATE, query, conversation_id=conv(key), action=action, **more)


def not_done(client, store, code, key, action, query="", **more):
    return refused(client, store, code, UPDATE, query, conversation_id=conv(key), action=action, **more)


def check_answer(store, key, action, answer, state, until=None, owner=None, team=None):
    """The answer of update_conversation, and the same facts as workspace.py now reads them from the record."""
    expected = {"conversation_id": conv(key), "action": action, "state": state, "snoozed_until": until,
                "admin_assignee_id": num(owner) if owner else 0, "team_assignee_id": team_number(store, team)}
    assert answer == expected and list(answer) == list(expected)
    now = view(store, key)
    assert {name: now[name] for name in list(expected)[2:]} == {name: expected[name] for name in list(expected)[2:]}


def check_record(before, record, fields, entry):
    """The record is what it was, with these fields written and this one entry added, and its keys in their order."""
    history = [*before.get("history", []), entry]
    assert record == before | fields | {"history": history}
    assert list(record["history"][-1])[:3] == ["at", "by", "what"]
    assert list(record)[:len(before)] == list(before)


# ------------------------------------------------------------------ the company's own operations
def get(client, path, status=200):
    reply = client.get(f"/support{path}", headers=H)
    assert reply.status_code == status, (path, reply.text[:300])
    return reply.json()


def own_reads(store, key):
    """The company's own reads that touch a record."""
    letters = key.split("-")[0]
    if letters.startswith("KB"):
        return [f"/help-articles/{key}"] * store.data["su_articles"][key]["published"] + [
            "/help-articles", "/help-articles?q=return", "/knowledge-gaps", "/knowledge-gaps?month=2026-11"]
    record = record_of(store, key)
    out = {"TKT": [f"/tickets/{key}", f"/tickets/{key}/triage", f"/tickets/{key}/reply-context",
                   f"/escalations?ticket={key}",
                   "/escalations", "/tickets"],
           "EML": [f"/emails/{key}/triage", "/emails"],
           "CALL": [f"/calls/{key}/summary", f"/conversations/{key}/review"],
           "CHT": [f"/conversations/{key}/review", "/review-samples"],
           "CNV": [f"/conversations/{key}/flag-review"]}[letters]
    if record.get("customer_id"):
        out.append(f"/customers/{record['customer_id']}/context")
    return out + [f"/complaints/{c['id']}/response" for c in store.data["su_complaints"].values()
                  if c["ticket_id"] == key]


def own_answers(client, store, key):
    return {path: get(client, path) for path in own_reads(store, key)}


# ------------------------------------------------------------------ add_internal_note
@pytest.mark.parametrize("key", KINDS)
def test_a_note_on_each_kind(client, store, key):
    before, seen, old = copy.deepcopy(record_of(store, key)), parts(store, key), view(store, key)
    at = next_time(before)
    answer = note(client, key, "<p>Rang <b>the site</b> &amp; left word.</p><p>Try again.</p>")
    text = "Rang the site & left word.\n\nTry again."
    check_record(before, record_of(store, key), {}, {"at": at, "by": ME, "what": "note", "text": text})
    now = parts(store, key)
    assert now[:-1] == seen and now[-1]["id"] == f"{conv(key)}{len(seen) + 1:03d}"
    assert now[-1]["body"] == "<p>Rang the site &amp; left word.</p><p>Try again.</p>"
    writer = {"type": "admin", "id": "3384", "name": store.data["rg_employees"][ME]["name"], "email": None}
    assert answer == {"conversation_id": conv(key), "conversation_part": {
        "id": now[-1]["id"], "part_type": "note", "created_at": secs(at), "author": writer}}
    assert list(answer["conversation_part"]) == ["id", "part_type", "created_at", "author"]
    new = view(store, key)
    assert new["updated_at"] == secs(at) > old["updated_at"]
    for name in ("state", "open", "snoozed_until", "admin_assignee_id", "team_assignee_id"):
        assert new[name] == old[name]
    assert record_of(store, key).get("messages") == before.get("messages")


@pytest.mark.parametrize("key", KINDS)
def test_two_notes_are_a_minute_apart(client, store, key):
    first, second = note(client, key), note(client, key)
    a, b = first["conversation_part"], second["conversation_part"]
    assert b["created_at"] == a["created_at"] + 60 and int(b["id"]) == int(a["id"]) + 1
    assert [e["text"] for e in record_of(store, key)["history"][-2:]] == ["Called the site."] * 2


def test_a_note_is_written_by_the_teammate_of_the_address(client, store):
    answer = note(client, "TKT-4101", query=f"?user={OTHER}")
    assert record_of(store, "TKT-4101")["history"][-1]["by"] == OTHER
    assert answer["conversation_part"]["author"]["id"] == "3386"


def test_every_form_of_a_conversation_id(client, store):
    for given in ("1004101", 1004101, "conversation_1004101", "https://app.example.com/a/inbox/conversation/1004101"):
        assert applied(client, NOTE, conversation_id=given, body="x")["conversation_id"] == "1004101"


@pytest.mark.parametrize("key", OTHERS)
def test_a_note_opens_a_snoozed_conversation_of_another_teammate(client, store, key):
    act(client, key, "assign", assignee_id=3386)
    act(client, key, "snooze", snoozed_until=DECEMBER)
    before = copy.deepcopy(record_of(store, key))
    answer = note(client, key)
    check_record(before, record_of(store, key), {"snoozed_until": None}, {
        "at": next_time(before), "by": ME, "what": "note", "text": "Called the site.", "unsnoozed": True})
    assert answer["conversation_part"]["part_type"] == "note_and_unsnooze"
    now = view(store, key)
    assert (now["state"], now["snoozed_until"], now["admin_assignee_id"]) == ("open", None, 3386)


@pytest.mark.parametrize("key, assignee", [("TKT-4101", 3386), ("CALL-4301", 3384), ("EML-4201", 5000003),
                                           ("CHT-4401", 0)])
def test_a_note_that_leaves_a_snooze_alone(client, store, key, assignee):
    """On a ticket, on what the acting teammate holds, on what only a team holds, on what nobody holds."""
    if held_by(store, key)[0] != f"EMP-{assignee}":
        act(client, key, "assign", assignee_id=assignee)
    act(client, key, "snooze", snoozed_until=DECEMBER)
    before = view(store, key)
    assert note(client, key)["conversation_part"]["part_type"] == "note"
    now = view(store, key)
    for name in ("state", "snoozed_until", "admin_assignee_id", "team_assignee_id"):
        assert now[name] == before[name]
    assert now["state"] == "snoozed" and "unsnoozed" not in record_of(store, key)["history"][-1]


@pytest.mark.parametrize("key", ["CALL-4301", "CHT-4401", "CNV-4901", "TKT-4131"])
def test_a_note_on_a_closed_conversation_leaves_it_closed(client, store, key):
    assert view(store, key)["state"] == "closed"
    note(client, key, query=f"?user={OTHER}")
    assert view(store, key)["state"] == "closed"


# ------------------------------------------------------------------ update_conversation: close and open
def test_only_a_resolved_ticket_can_be_closed(client, store):
    states = {key: t["state"] for key, t in store.data["su_tickets"].items()}
    assert sorted(k for k, s in states.items() if s == "resolved") == ["TKT-4116", "TKT-4191", "TKT-4195", "TKT-4196"]
    for key, state in states.items():
        owner, team = held_by(store, key)
        before = copy.deepcopy(record_of(store, key))
        if state == "resolved":
            at = next_time(before)
            check_answer(store, key, "close", act(client, key, "close"), "closed", owner=owner, team=team)
            check_record(before, record_of(store, key), {"state": "closed", "closed_at": at}, {
                "at": at, "by": ME, "what": "state changed", "from": "resolved", "to": "closed"})
            assert parts(store, key)[-1]["part_type"] == "close" and view(store, key)["ticket"]["state"] == "resolved"
        elif state == "closed":
            check_answer(store, key, "close", act(client, key, "close"), "closed", owner=owner, team=team)
            assert record_of(store, key) == before
        else:
            assert state in not_done(client, store, "parameter_invalid", key, "close")


def test_a_snoozed_ticket_that_is_not_resolved_cannot_be_closed(client, store):
    act(client, "TKT-4101", "snooze", snoozed_until=DECEMBER)
    not_done(client, store, "parameter_invalid", "TKT-4101", "close")


def test_closing_a_snoozed_resolved_ticket_ends_the_snooze(client, store):
    act(client, "TKT-4116", "snooze", snoozed_until=DECEMBER)
    before = copy.deepcopy(record_of(store, "TKT-4116"))
    at = next_time(before)
    act(client, "TKT-4116", "close")
    check_record(before, record_of(store, "TKT-4116"), {"state": "closed", "closed_at": at, "snoozed_until": None}, {
        "at": at, "by": ME, "what": "state changed", "from": "resolved", "to": "closed"})


def test_a_closed_ticket_opened_again_is_resolved(client, store):
    key, before = "TKT-4131", copy.deepcopy(record_of(store, "TKT-4131"))
    check_answer(store, key, "open", act(client, key, "open"), "open", owner=before["owner_id"], team=before["team"])
    check_record(before, record_of(store, key), {"state": "resolved", "closed_at": None}, {
        "at": next_time(before), "by": ME, "what": "state changed", "from": "closed", "to": "resolved",
        "was_closed_at": before["closed_at"]})
    assert record_of(store, key)["resolved_at"] == before["resolved_at"]
    assert not any(e["what"] == "reopened" for e in record_of(store, key)["history"])
    assert parts(store, key)[-1]["part_type"] == "open" and view(store, key)["ticket"]["state"] == "resolved"
    act(client, key, "close")
    assert record_of(store, key)["state"] == "closed"


def test_the_time_a_ticket_was_closed_is_not_lost_when_it_is_opened_again(client, store):
    """The record gives its closing time up when the ticket is opened; the statistics still know it."""
    key = "TKT-4131"
    first = secs(record_of(store, key)["closed_at"])
    start = view(store, key)["statistics"]
    assert (start["first_close_at"], start["last_close_at"], start["count_reopens"]) == (first, first, 0)
    act(client, key, "open")
    now = view(store, key)["statistics"]
    assert (now["first_close_at"], now["last_close_at"], now["count_reopens"]) == (first, first, 1)
    assert now["time_to_first_close"] == start["time_to_first_close"] and now["last_closed_by_id"] is None
    act(client, key, "close")
    again = secs(record_of(store, key)["closed_at"])
    end = view(store, key)["statistics"]
    assert again > first and (end["first_close_at"], end["last_close_at"]) == (first, again)
    assert (end["count_reopens"], end["last_closed_by_id"]) == (1, str(num(ME)))
    act(client, key, "assign", assignee_id=0)  # a closed ticket is opened by an assignment as well
    last = view(store, key)["statistics"]
    assert (last["first_close_at"], last["last_close_at"], last["count_reopens"]) == (first, again, 2)
    assert [e.get("was_closed_at") for e in record_of(store, key)["history"]] == [
        None, "2026-11-16T09:00", None, record_of(store, key)["history"][2]["at"]]


@pytest.mark.parametrize("action, more", [("open", {}), ("snooze", {"snoozed_until": DECEMBER}),
                                          ("assign", {"assignee_id": 0})])
def test_a_closed_ticket_without_the_time_it_was_resolved(client, store, action, more):
    record = record_of(store, "TKT-4131")
    record["resolved_at"], ended = None, record["closed_at"]
    act(client, "TKT-4131", action, **more)
    assert (record["state"], record["resolved_at"], record["closed_at"]) == ("resolved", ended, None)
    record.update(state="closed", resolved_at=None, closed_at=None, owner_id="EMP-3386")
    assert "time of its ending" in not_done(client, store, "data_invalid", "TKT-4131", action, **more)


@pytest.mark.parametrize("key", OTHERS)
def test_close_and_open_on_the_other_kinds(client, store, key):
    owner, team = held_by(store, key)
    if key.startswith("EML"):  # an email is open, the others have ended
        steps = [("open", None), ("close", "closed"), ("close", None), ("open", "open")]
    else:
        steps = [("close", None), ("open", "open"), ("open", None), ("close", "closed"), ("close", None)]
    for action, becomes in steps:
        before = copy.deepcopy(record_of(store, key))
        answer = act(client, key, action)
        state = {"close": "closed", "open": "open"}[action]
        check_answer(store, key, action, answer, state, owner=owner, team=team)
        if becomes is None:
            assert record_of(store, key) == before
        else:
            check_record(before, record_of(store, key), {"state": becomes}, {
                "at": next_time(before), "by": ME, "what": "state changed",
                "from": "open" if becomes == "closed" else "closed", "to": becomes})
            assert parts(store, key)[-1]["part_type"] == {"closed": "close", "open": "open"}[becomes]


def test_opening_an_open_ticket_writes_nothing(client, store):
    before = copy.deepcopy(store.data)
    check_answer(store, "TKT-4101", "open", act(client, "TKT-4101", "open"), "open", owner=before["su_tickets"][
        "TKT-4101"]["owner_id"], team=before["su_tickets"]["TKT-4101"]["team"])
    assert store.data == before


# ------------------------------------------------------------------ update_conversation: snooze
@pytest.mark.parametrize("key", [*KINDS, "TKT-4131", "TKT-4116"])
def test_snooze_and_open(client, store, key):
    owner, team = held_by(store, key)
    before, was = copy.deepcopy(record_of(store, key)), view(store, key)["state"]
    answer = act(client, key, "snooze", snoozed_until=DECEMBER)
    check_answer(store, key, "snooze", answer, "snoozed", DECEMBER, owner, team)
    fields = {"snoozed_until": "2026-12-04T09:30"}
    entry = {"at": next_time(before), "by": ME, "what": "snoozed", "until": "2026-12-04T09:30"}
    if was == "closed":  # the one entry says that it was opened as well
        to = "resolved" if key.startswith("TKT") else "open"
        fields |= {"state": to} | ({"closed_at": None} if key.startswith("TKT") else {})
        entry |= {"from": "closed", "to": to}
        entry |= {"was_closed_at": before["closed_at"]} if key.startswith("TKT") else {}
    check_record(before, record_of(store, key), fields, entry)
    assert parts(store, key)[-1]["part_type"] == "snoozed" and view(store, key)["open"] is True

    before = copy.deepcopy(record_of(store, key))  # a snoozed one takes a new time
    act(client, key, "snooze", snoozed_until=DECEMBER + 7)
    check_record(before, record_of(store, key), {"snoozed_until": "2026-12-04T09:30:07"}, {
        "at": next_time(before), "by": ME, "what": "snoozed", "until": "2026-12-04T09:30:07"})
    assert view(store, key)["snoozed_until"] == DECEMBER + 7

    before = copy.deepcopy(record_of(store, key))
    check_answer(store, key, "open", act(client, key, "open"), "open", None, owner, team)
    check_record(before, record_of(store, key), {"snoozed_until": None}, {
        "at": next_time(before), "by": ME, "what": "unsnoozed"})
    assert parts(store, key)[-1]["part_type"] == "open"


@pytest.mark.parametrize("key", OTHERS)
def test_closing_a_snoozed_conversation(client, store, key):
    act(client, key, "snooze", snoozed_until=DECEMBER)
    before = copy.deepcopy(record_of(store, key))
    assert act(client, key, "close")["state"] == "closed"
    check_record(before, record_of(store, key), {"state": "closed", "snoozed_until": None}, {
        "at": next_time(before), "by": ME, "what": "state changed", "from": "open", "to": "closed"})


@pytest.mark.parametrize("key", KINDS)
def test_a_snooze_is_later_than_the_time_of_the_call(client, store, key):
    at = secs(next_time(record_of(store, key)))
    for early in (at, at - 1, 0, -5):
        assert str(at + 1) in not_done(client, store, "parameter_invalid", key, "snooze", snoozed_until=early)
    not_done(client, store, "parameter_invalid", key, "snooze", snoozed_until=DECEMBER * 1000)
    assert act(client, key, "snooze", snoozed_until=at + 1)["snoozed_until"] == at + 1


def test_a_snoozed_ticket_stays_in_the_open_lists_of_the_company(client, store):
    for key in ("TKT-4101", "TKT-4155"):
        state = record_of(store, key)["state"]
        measured = get(client, f"/tickets/{key}/reply-context")["added_by_the_company"]["rule_measures"]
        act(client, key, "snooze", snoozed_until=DECEMBER)
        assert key in [t["id"] for t in get(client, f"/tickets?state={state}")["items"]]
        assert record_of(store, key)["state"] == state
        assert get(client, f"/tickets/{key}/reply-context")["added_by_the_company"]["rule_measures"] == measured


# ------------------------------------------------------------------ update_conversation: assign
@pytest.mark.parametrize("key", [*KINDS, "TKT-4131", "TKT-4155", "CALL-4354"])
@pytest.mark.parametrize("given, owner, team", [
    (3388, "EMP-3388", "stays"), ("3043", "EMP-3043", "stays"), (5000004, None, "Accounts and invoices"),
    ("5000005", None, "Complaints"), (0, None, None), ("0", None, None)])
def test_assign(client, store, key, given, owner, team):
    before, was, held = copy.deepcopy(record_of(store, key)), view(store, key)["state"], held_by(store, key)
    team = held[1] if team == "stays" else team
    if (owner, team) == held:  # two are with nobody at the start, and one is with EMP-3388
        assert key in (("TKT-4155",) if owner else ("TKT-4101", "CNV-4901"))
        not_done(client, store, "conversation_already_assigned_to_assignee", key, "assign", assignee_id=given)
        return
    answer = act(client, key, "assign", assignee_id=given)
    check_answer(store, key, "assign", answer, "open", owner=owner, team=team)
    fields = {"owner_id": owner, "team": team}
    entry = {"at": next_time(before), "by": ME, "what": "assigned", "owner_from": held[0], "owner_to": owner,
             "team_from": held[1], "team_to": team}
    if was == "closed":
        to = "resolved" if key.startswith("TKT") else "open"
        fields |= {"state": to} | ({"closed_at": None} if key.startswith("TKT") else {})
        entry |= {"from": "closed", "to": to}
        entry |= {"was_closed_at": before["closed_at"]} if key.startswith("TKT") else {}
    check_record(before, record_of(store, key), fields, entry)
    part = parts(store, key)[-1]
    assert part["part_type"] == ("assign_and_reopen" if was == "closed" else "assignment")
    to = {"type": "admin", "id": str(num(owner))} if owner else {"type": "team", "id": str(team_number(store, team))}
    assert part["assigned_to"] == (to if owner or team else None)
    not_done(client, store, "conversation_already_assigned_to_assignee", key, "assign", assignee_id=given)


def test_the_one_who_has_it_is_refused(client, store):
    already = "conversation_already_assigned_to_assignee"
    not_done(client, store, already, "TKT-4155", "assign", assignee_id=num(record_of(store, "TKT-4155")["owner_id"]))
    adviser, team = record_of(store, "CALL-4301")["adviser_id"], held_by(store, "EML-4201")[1]
    not_done(client, store, already, "CALL-4301", "assign", assignee_id=num(adviser))
    not_done(client, store, already, "EML-4201", "assign", assignee_id=team_number(store, team))
    not_done(client, store, already, "CNV-4901", "assign", assignee_id=0)
    new = next(k for k, t in store.data["su_tickets"].items() if t["state"] == "new")
    not_done(client, store, already, new, "assign", assignee_id="0")
    # the team of a ticket that a teammate holds is not "already": the teammate is cleared
    assert act(client, "TKT-4155", "assign", assignee_id=team_number(store, record_of(store, "TKT-4155")["team"]))[
        "admin_assignee_id"] == 0


@pytest.mark.parametrize("key", KINDS)
def test_a_snoozed_conversation_that_is_assigned_stays_snoozed(client, store, key):
    act(client, key, "snooze", snoozed_until=DECEMBER)
    answer = act(client, key, "assign", assignee_id=3388)
    assert (answer["state"], answer["snoozed_until"]) == ("snoozed", DECEMBER)
    assert parts(store, key)[-1]["part_type"] == "assignment"


# ------------------------------------------------------------------ articles
def test_an_article_with_a_title_alone(client, store):
    answer = applied(client, CREATE, title="  Bank holidays ")
    record = store.data["su_articles"]["KB-9001"]
    assert record == {
        "id": "KB-9001", "title": "Bank holidays", "text": "", "topics": [], "reviewed_on": TODAY, "published": False,
        "written_in_full": False, "restates": [], "figures": [], "owner_id": ME, "created_at": f"{TODAY}T00:00",
        "changed_at": f"{TODAY}T00:00", "created_by": ME, "changed_by": ME}
    assert list(record)[:10] == ARTICLE_KEYS == list(store.data["su_articles"]["KB-1"])
    assert answer == json.loads(json.dumps(ws.article(store, record)))
    assert (answer["id"], answer["state"], answer["author_id"], answer["body"]) == ("9001", "draft", 3384, "")
    assert answer["created_at"] == answer["updated_at"] == secs(f"{TODAY}T00:00")
    assert answer["created_by_id"] == answer["updated_by_id"] == 3384 and answer["parent_id"] is None


def test_an_article_with_every_argument(client, store):
    answer = applied(client, CREATE, f"?user={KNOWLEDGE}", title="Booking a visit", description="<p>How to book.</p>",
                     body="<h1>Book</h1><p>Call us &amp; say when.</p>", state="published", parent_id=800012,
                     parent_type="section", ai_chatbot_availability=False, ai_copilot_availability=True,
                     ai_sales_agent_availability=False, audience_ids=[])
    record, text = store.data["su_articles"]["KB-9001"], "Book\n\nCall us & say when."
    assert record == {
        "id": "KB-9001", "title": "Booking a visit", "text": text, "topics": ["TP-12"], "reviewed_on": TODAY,
        "published": True, "written_in_full": True, "restates": [], "figures": [], "owner_id": KNOWLEDGE,
        "created_at": f"{TODAY}T00:00", "changed_at": f"{TODAY}T00:00", "created_by": KNOWLEDGE,
        "changed_by": KNOWLEDGE,
        "description": "<p>How to book.</p>", "ai_chatbot_availability": False, "ai_copilot_availability": True,
        "ai_sales_agent_availability": False}
    assert (answer["parent_id"], answer["parent_type"], answer["state"]) == (800012, "collection", "published")
    assert answer["parent_collection"]["name"] == store.data["su_topics"]["TP-12"]["title"]
    assert answer["body"] == "<p>Book</p><p>Call us &amp; say when.</p>"
    assert answer["description"] == record["description"]
    assert [answer[f"ai_{n}_availability"] for n in ("chatbot", "copilot", "sales_agent")] == [False, True, False]
    shown = get(client, "/help-articles/KB-9001")
    assert all(shown[k] == record[k] for k in ("id", "title", "text", "written_in_full", "restates"))
    assert applied(client, CREATE, title="Two")["id"] == "9002"


def test_a_refused_call_takes_no_number(client, store):
    for code, args in ARTICLE_REFUSALS:
        refused(client, store, code, CREATE, **{"title": "New", **args})
    assert applied(client, CREATE, title="One")["id"] == "9001"


ARTICLE_REFUSALS = [
    ("parameter_not_found", {"title": "  "}), ("parameter_invalid", {"parent_id": 800021}),
    ("parameter_invalid", {"parent_id": 3}), ("not_found", {"audience_ids": [7]}),
    ("not_found", {"audience_ids": ["a", 2]}),
    ("parameter_invalid", {"title": f"Pay with {CARD}"}), ("parameter_invalid", {"body": f"<p>{CARD}</p>"}),
    ("parameter_invalid", {"description": "4111-1111-1111-1111"}),
    ("unauthorized", {"query": "?user=EMP-3032"})]


@pytest.mark.parametrize("given, fields", [
    ({"title": " New words "}, {"title": "New words"}),
    ({"description": "<b>Short</b>"}, {"description": "<b>Short</b>"}),
    ({"state": "draft"}, {"published": False}), ({"state": "published"}, {"published": True}),
    ({"parent_id": 800003, "parent_type": "collection"}, {"topics": ["TP-3"]}),
    ({"ai_chatbot_availability": False}, {"ai_chatbot_availability": False}),
    ({"ai_copilot_availability": False}, {"ai_copilot_availability": False}),
    ({"ai_sales_agent_availability": True}, {"ai_sales_agent_availability": True}),
    ({"audience_ids": []}, {}), ({"title": "Same", "locale": "en"}, {"title": "Same"}),
    ({"body": "<p>Ask us.</p>"}, {"text": "Ask us.", "written_in_full": True, "restates": [], "figures": []}),
    ({"body": ""}, {"text": "", "written_in_full": False, "restates": [], "figures": []})])
def test_an_article_is_changed_field_by_field(client, store, given, fields):
    everything = copy.deepcopy(store.data)
    before = everything["su_articles"]["KB-12"]
    for minute in ("00:00", "00:01"):
        answer = applied(client, REWRITE, id=12, **given)
        record = store.data["su_articles"]["KB-12"]
        assert record == before | fields | {"changed_at": f"{TODAY}T{minute}", "changed_by": ME}
        assert list(record)[:10] == ARTICLE_KEYS
        assert (record["reviewed_on"], record["owner_id"]) == (before["reviewed_on"], before["owner_id"])
        assert answer == json.loads(json.dumps(ws.article(store, record)))
        assert (answer["author_id"], answer["updated_by_id"]) == (3384, 3384)
        assert answer["updated_at"] == secs(record["changed_at"]) and answer["created_at"] is None
    everything["su_articles"]["KB-12"] = record
    assert store.data == everything


def test_the_text_of_every_article_can_be_sent_back_as_it_was_given(client, store):
    for key, record in store.data["su_articles"].items():
        before = copy.deepcopy(record)
        applied(client, REWRITE, id=str(num(key)), body=ws.article(store, record)["body"])
        assert record == before | {"changed_at": f"{TODAY}T00:00", "changed_by": ME}
    assert [key for key, record in store.data["su_articles"].items() if not record["written_in_full"]] == [
        "KB-36", "KB-37", "KB-39", "KB-40"]  # held by their title only: the same text again leaves that as it is
    applied(client, REWRITE, id="36", body="<p>Recalled goods go back to the branch.</p>")
    assert store.data["su_articles"]["KB-36"]["written_in_full"] is True


@pytest.mark.parametrize("key", ["KB-12", "KB-8", "KB-30"])
def test_a_new_text_keeps_only_what_it_still_says(client, store, key):
    laws = {rule: store.data["su_rules"][rule]["text"] for rule in store.data["su_articles"][key]["restates"]}
    figures = store.data["su_articles"][key]["figures"]
    text = store.data["su_articles"][key]["text"]
    assert laws and all(law in text for law in laws.values())
    for gone in laws:  # one rule leaves the text, the others stay
        store.reset()
        new = text.replace(laws[gone], "Ask us.")
        applied(client, REWRITE, id=num(key), body=f"<p>{html.escape(new)}</p>")
        record = store.data["su_articles"][key]
        assert record["text"] == new and record["restates"] == [rule for rule in laws if rule != gone]
        assert record["figures"] == [f for f in figures if f["figure"] in new]
    store.reset()  # one word of each rule is another: none is restated any more
    applied(client, REWRITE, id=num(key), body=text.replace("days", "nights").replace(" 3 ", " 13 "))
    assert store.data["su_articles"][key]["figures"] == []


def test_a_figure_is_looked_for_as_words_of_their_own(client, store):
    kept = store.data["su_articles"]["KB-30"]["figures"]
    assert [f["figure"] for f in kept] == ["3 calendar days"]
    for text, stays in (("Within 13 calendar days.", False), ("Within 3 calendar days.", True),
                        ("In (3 calendar days)", True),
                        ("Within 1.3 calendar days.", False), ("Within 3 calendar daysworth.", False)):
        found = rules.still_true(store.data, {"restates": [], "figures": kept}, text)["figures"]
        assert found == (kept if stays else [])


def test_a_draft_that_is_published_is_found_by_the_company(client, store):
    get(client, "/help-articles/KB-38", 404)
    applied(client, REWRITE, id=38, state="published")
    assert get(client, "/help-articles/KB-38")["title"] == store.data["su_articles"]["KB-38"]["title"]
    assert "KB-38" in [a["id"] for a in get(client, "/help-articles")["items"]]
    applied(client, REWRITE, id=38, state="draft")
    get(client, "/help-articles/KB-38", 404)


# ------------------------------------------------------------------ refusals
def test_a_card_number_is_never_written(client, store):
    for body in (CARD, "<p>It is <b>4111-1111</b>-1111-1111.</p>", "1234567890123",
                 "4111111111111111 and 5500000000000004"):
        message = refused(client, store, "parameter_invalid", NOTE, conversation_id="1004101", body=body)
        assert "EM-6" in message and "13 to 19 digits" in message
    assert "1111 and 0004" in message
    for given in ({"title": CARD}, {"body": CARD}, {"description": CARD}):
        assert "ending 1111" in refused(client, store, "parameter_invalid", REWRITE, id=12, **given)
    note(client, "TKT-4101", "The card ends in 1111, the order is ORD-4512, ring 07700 900123.")


@pytest.mark.parametrize("body", [
    f"Card {CARD}<div>Rang the site</div>", f"<table><tr><td>Card</td><td>{CARD}</td><td>Visa</td></tr></table>",
    f"<p>Paid by card<p>{CARD}<p>Expires", f"<b>Card</b>{CARD}<i>Visa</i>", f"Card<span>{CARD}</span>now",
    f"<ul><li>Card<li>{CARD}<li>Visa</ul>", "Card<b>4111</b><i>1111</i><u>1111</u><s>1111</s>x"])
def test_a_tag_does_not_hide_a_card_number(client, store, body):
    """The stored text has no tags, so a number between two tags would stand against a word and pass unseen. A
    description is plain text and keeps its tags, so a number that they cut stays cut there and is written so."""
    assert "ending 1111" in refused(client, store, "parameter_invalid", NOTE, conversation_id="1004101", body=body)
    if CARD not in body:
        assert applied(client, REWRITE, id=12, description=body)["description"] == body
    for given in ({"body": body}, {"title": body}, *([{"description": body}] if CARD in body else [])):
        assert "EM-6" in refused(client, store, "parameter_invalid", REWRITE, id=12, **given)
        assert "EM-6" in refused(client, store, "parameter_invalid", CREATE, **({"title": "Paying"} | given))


def test_blocks_of_a_body_keep_their_words_apart(client, store):
    bodies = {"Hello<p>World</p>": "Hello\n\nWorld", "<p>One<p>Two": "One\n\nTwo", "a<hr>b": "a\n\nb",
              "Steps:<ul><li>one</li><li>two</li></ul>": "Steps:\n\none\n\ntwo", "<ul><li>One<li>Two</ul>": "One\n\nTwo",
              "<table><tr><td>30</td><td>14 days</td></tr></table>": "30\n\n14 days",
              "<blockquote>q</blockquote>after": "q\n\nafter", "One<br>line<br/>more": "One\nline\nmore",
              "stock < 5 and <b>bold</b>": "stock < 5 and bold"}
    for body, text in bodies.items():
        note(client, "TKT-4101", body)
        assert record_of(store, "TKT-4101")["history"][-1]["text"] == text, body
    # An article rewritten as a table still states its figure, and keeps it.
    held = [one["figure"] for one in store.data["su_articles"]["KB-12"]["figures"]]
    assert "30 calendar days" in held
    applied(client, REWRITE, id=12, body="<p>Send goods back within:</p><table><tr><td>Change of mind</td>"
                                         "<td>30 calendar days</td></tr></table>")
    record = store.data["su_articles"]["KB-12"]
    assert record["text"] == "Send goods back within:\n\nChange of mind\n\n30 calendar days"
    assert [one["figure"] for one in record["figures"]] == ["30 calendar days"]


def test_a_snooze_until_the_last_second_the_door_takes(client, store):
    """The limit is the end of the year 9999, on every operating system: one of them cannot make a time after 3000."""
    for until, text in ((32536850400, "3001-01-19T22:00"), (253402300799, "9999-12-31T23:59:59")):
        store.reset()
        act(client, "TKT-4101", "snooze", snoozed_until=until)
        assert record_of(store, "TKT-4101")["snoozed_until"] == text
        assert view(store, "TKT-4101")["snoozed_until"] == until and view(store, "TKT-4101")["state"] == "snoozed"
        assert client.get("/support/tickets/TKT-4101", headers=H).status_code == 200
    not_done(client, store, "parameter_invalid", "TKT-4101", "snooze", snoozed_until=253402300800)


@pytest.mark.parametrize("code, tool, args", [
    ("not_found", NOTE, {"conversation_id": "1009999", "body": "x"}),
    ("not_found", NOTE, {"conversation_id": "nothing", "body": "x"}),
    ("not_found", NOTE, {"conversation_id": -4, "body": "x"}),
    ("parameter_invalid", NOTE, {"conversation_id": "1004101", "body": ""}),
    ("parameter_invalid", NOTE, {"conversation_id": "1004101", "body": "<p> &nbsp; </p><br>"}),
    ("not_found", UPDATE, {"conversation_id": "9004101", "action": "open"}),
    ("parameter_not_found", UPDATE, {"conversation_id": "1004101", "action": "snooze"}),
    ("parameter_not_found", UPDATE, {"conversation_id": "1004101", "action": "assign"}),
    ("parameter_invalid", UPDATE, {"conversation_id": "1004101", "action": "close", "snoozed_until": DECEMBER}),
    ("parameter_invalid", UPDATE, {"conversation_id": "1004101", "action": "assign", "assignee_id": 0,
                                   "snoozed_until": DECEMBER}),
    ("parameter_invalid", UPDATE, {"conversation_id": "1004101", "action": "open", "assignee_id": 3386}),
    ("parameter_invalid", UPDATE, {"conversation_id": "1004101", "action": "snooze", "assignee_id": 3386,
                                   "snoozed_until": DECEMBER}),
    ("parameter_invalid", UPDATE, {"conversation_id": "1004101", "action": "assign", "assignee_id": 3389}),
    ("not_found", UPDATE, {"conversation_id": "1004101", "action": "assign", "assignee_id": 3032}),
    ("not_found", UPDATE, {"conversation_id": "1004101", "action": "assign", "assignee_id": 5000009}),
    ("not_found", UPDATE, {"conversation_id": "1004101", "action": "assign", "assignee_id": "EMP-3386"}),
    ("not_found", UPDATE, {"conversation_id": "1004101", "action": "assign", "assignee_id": ""}),
    ("not_found", UPDATE, {"conversation_id": "1004101", "action": "assign", "assignee_id": -1}),
    ("not_found", REWRITE, {"id": 41, "title": "x"}), ("not_found", REWRITE, {"id": "KB-12", "title": "x"}),
    ("parameter_invalid", REWRITE, {"id": 12}), ("parameter_invalid", REWRITE, {"id": 12, "parent_type": "section"}),
    ("parameter_invalid", REWRITE, {"id": 12, "locale": "en"}),
    ("parameter_invalid", REWRITE, {"id": 12, "locale": "en", "parent_id": 800001}),  # a locale wants a field of the text
    ("parameter_invalid", REWRITE, {"id": 12, "title": " "}),
    ("parameter_invalid", REWRITE, {"id": 12, "parent_id": 0}),
    ("not_found", REWRITE, {"id": 12, "title": "x", "audience_ids": [1]}),
    ("data_invalid", REWRITE, {"id": 12, "title": "x", "locale": "fr"}),
])
def test_every_refusal_changes_nothing(client, store, code, tool, args):
    refused(client, store, code, tool, **args)


def test_a_locale_wants_a_field_of_the_article_and_moving_alone_needs_none(client, store):
    said = refused(client, store, "parameter_invalid", REWRITE, id=12, locale="en", parent_id=800001)
    assert "leave locale out" in said and "title" in said and "parent_id" not in said.split("at least one of")[1]
    applied(client, REWRITE, id=12, parent_id=800001)
    assert store.data["su_articles"]["KB-12"]["topics"] == ["TP-1"]
    applied(client, REWRITE, id=12, locale="en", parent_id=800002, state="published")  # with a field of the text
    assert store.data["su_articles"]["KB-12"]["topics"] == ["TP-2"]


def test_a_refusal_of_a_change_never_gives_a_very_long_number_back(client, store):
    nines = int("9" * 4000)
    for said in (refused(client, store, "parameter_invalid", REWRITE, id=12, parent_id=nines),
                 refused(client, store, "parameter_invalid", UPDATE, conversation_id="1004101", action="snooze",
                         snoozed_until=nines)):
        assert len(said) < 400 and "999..." in said


def test_a_refusal_names_the_id_of_a_key_of_the_company(client, store):
    for key in KINDS:
        for given in (key, key.lower(), str(num(key))):
            assert conv(key) in refused(client, store, "not_found", NOTE, conversation_id=given, body="x")
    assert "12" in refused(client, store, "not_found", REWRITE, id="KB-12", title="x").split("The id of KB-12 is ")[1]


@pytest.mark.parametrize("user", ["EMP-3032", "EMP-0000", "Bryony Lisle"])
def test_anyone_who_is_no_teammate_is_refused(client, store, user):
    for tool, args in ((NOTE, {"conversation_id": "1004101", "body": "x"}), (CREATE, {"title": "x"}),
                       (UPDATE, {"conversation_id": "1004101", "action": "open"}), (REWRITE, {"id": 12, "title": "x"})):
        assert user in refused(client, store, "unauthorized", tool, f"?user={user}", **args)


def test_arguments_the_door_refuses_before_a_tool(client, store):
    before = copy.deepcopy(store.data)
    for tool, args in ((UPDATE, {"conversation_id": "1004101", "action": "reopen"}), (CREATE, {}),
                       (NOTE, {"conversation_id": "1004101", "body": "x", "text": "y"}),
                       (UPDATE, {"conversation_id": "1004101", "action": "snooze", "snoozed_until": "tomorrow"})):
        assert raw(client, tool, args)["result"]["isError"] is True
    assert store.data == before and not store.counters


# ------------------------------------------------------------------ the company's own operations
STEPS = [("note", {}), ("snooze", {"snoozed_until": DECEMBER}), ("assign", {"assignee_id": 5000004}),
         ("note", {}), ("open", {}), ("assign", {"assignee_id": 3388}), ("close", {}), ("open", {}),
         ("assign", {"assignee_id": 0})]


@pytest.mark.parametrize("key", [*OTHERS, "EML-4202", "CALL-4354", "CHT-4404", "CNV-4902"])
def test_a_change_on_another_kind_changes_no_answer_of_the_company(client, store, key):
    """Four reads print the record whole, so the keys of a door show there. Nothing else in any answer is another.

    One of the four is the quality review, which the company reads without the adviser's name. It leaves out the
    three keys that say who holds the conversation, so a change through the door does not give the adviser away.
    """
    blind = f"/conversations/{key}/review"
    whole = {f"/emails/{key}/triage", f"/calls/{key}/summary", blind, f"/conversations/{key}/flag-review"}
    people = [person for person in store.data["rg_employees"] if person.startswith("EMP-")]

    def without(answers):
        return {path: {k: v for k, v in answer.items() if k not in WRITTEN} if path in whole else answer
                for path, answer in answers.items()}

    first = own_answers(client, store, key)
    for action, more in STEPS:
        note(client, key) if action == "note" else act(client, key, action, **more)
        now = own_answers(client, store, key)
        assert without(now) == without(first)
        assert all("history" in now[path] for path in (whole - {blind}) & set(now))
        if blind in now:
            assert not {"adviser_id", "owner_id", "team", "history"} & set(now[blind])
            assert {"state", "snoozed_until"} & set(record_of(store, key)) <= set(now[blind])
            held = {k: v for k, v in now[blind].items() if k in record_of(store, key)}  # the record, as it is shown
            assert not [person for person in people if person in json.dumps(held)
                        and person in json.dumps(record_of(store, key).get("history", []))
                        and person not in json.dumps(first[blind])]


@pytest.mark.parametrize("key", ["TKT-4101", "TKT-4116", "TKT-4131", "TKT-4144", "TKT-4155", "TKT-4157", "TKT-4153",
                                 *[f"TKT-416{n}" for n in (1, 2, 4, 5, 6)]])
def test_a_change_of_a_ticket_shows_in_the_company_and_every_read_answers(client, store, key):
    complaint = next((c["id"] for c in store.data["su_complaints"].values() if c["ticket_id"] == key), None)

    def reopenings():
        return [r for r in get(client, f"/escalations?ticket={key}")["added_by_the_company"]["rule_measures"]
                if r.get("rule") == "ES-7"]

    counted = reopenings()
    for action, more in STEPS:
        if action == "close" and record_of(store, key)["state"] not in ("resolved", "closed"):
            not_done(client, store, "parameter_invalid", key, "close")
            continue
        note(client, key) if action == "note" else act(client, key, action, **more)
        answers, record = own_answers(client, store, key), record_of(store, key)
        shown = answers[f"/tickets/{key}"]
        for name in ("owner_id", "team", "state", "closed_at", "resolved_at", "history"):
            assert shown[name] == record[name]
        assert reopenings() == counted
        if complaint:
            told = json.dumps(answers[f"/complaints/{complaint}/response"])
            assert all(entry["at"] in told and entry["what"] in told for entry in record["history"])
    assert (shown["owner_id"], shown["team"]) == (None, None) and len(shown["history"]) > 6


def test_the_company_reads_its_articles_after_each_change(client, store):
    applied(client, CREATE, title="New", body="Return it.", state="published", parent_id=800012)
    own_answers(client, store, "KB-9001")
    applied(client, CREATE, title="Empty")
    own_answers(client, store, "KB-9002")
    applied(client, REWRITE, id=9002, state="published")
    own_answers(client, store, "KB-9002")
    for given in ({"title": "Other"}, {"body": "New text."}, {"body": ""}, {"state": "draft"}, {"parent_id": 800001}):
        applied(client, REWRITE, id=12, **given)
        own_answers(client, store, "KB-12")
        for key in ("TKT-4101", "CHT-4401", "CHT-4403"):
            own_answers(client, store, key)


# ------------------------------------------------------------------ every conversation, every action
def starts(record):
    """The record as it is held, snoozed and with another teammate, and closed: three states to begin a call from."""
    yield record
    yield record | {"snoozed_until": "2026-12-04T09:30", "owner_id": OTHER, "team": "Complaints"} | (
        {"state": "open"} if "state" not in record else {})
    yield record | {"state": "closed"} | ({"closed_at": "2026-11-30T08:00"} if "opened_at" in record else {})


def every_call(record):
    yield NOTE, {"body": "<p>Seen.</p>"}
    yield NOTE, {"body": CARD}
    for action in ("close", "open", "snooze", "assign"):
        yield UPDATE, {"action": action}
    for until in (DECEMBER, 1):
        yield UPDATE, {"action": "snooze", "snoozed_until": until}
    for assignee in (0, 3384, 3386, 3389, 5000001, 5000005, 5000006):
        yield UPDATE, {"action": "assign", "assignee_id": assignee}


def walk_every_conversation(client, store, call):
    """call(tool, arguments) gives (whether it was refused, the answer). Gives how many were applied and refused."""
    start, done = copy.deepcopy(store.data), {"applied": 0, "refused": 0}
    for letters, name in SETS.items():
        reads = {"TKT": "/tickets/{}/reply-context", "EML": "/emails/{}/triage", "CALL": "/calls/{}/summary",
                 "CHT": "/conversations/{}/review", "CNV": "/conversations/{}/flag-review"}[letters]
        for key, held in start[name].items():
            for before in starts(held):
                for tool, args in every_call(before):
                    store.data[name][key] = record = copy.deepcopy(before)
                    seen = parts(store, key)
                    stopped, answer = call(tool, {"conversation_id": conv(key), **args})
                    assert store.data[name][key] is record
                    if stopped:
                        assert answer["errors"][0]["code"] in CODES and record == before, (key, args)
                    elif record != before:
                        assert record["history"][:-1] == before.get("history", [])
                        assert list(record)[:len(before)] == list(before)
                        assert record["history"][-1]["at"] == next_time(before)
                        assert parts(store, key)[:-1] == seen
                        get(client, reads.format(key))
                    else:
                        assert args["action"] == {"open": "open", "closed": "close"}[view(store, key)["state"]]
                    done["refused" if stopped else "applied"] += 1
                    store.data[name][key] = start[name][key]
                    assert store.data == start, (key, args)
                    store.data[name][key] = copy.deepcopy(start[name][key])
    assert not store.counters
    return done


def test_every_action_on_every_conversation_of_the_seed(client, store, app):
    """The code of the two tools is called as the door calls it: through the address it would take minutes."""
    def call(tool, args):
        try:
            given = Call(ctx=app.state.ctx, door=None, server=None, tool=tool, args=args, options={})
            return False, CHANGES[tool](given)
        except DoorError as stopped:
            return True, stopped.payload

    done = walk_every_conversation(client, store, call)
    assert sum(done.values()) == 112 * 3 * 15 and min(done.values()) > 1000


# ------------------------------------------------------------------ the lists of the service, and a reset
def test_changes_calls_and_a_reset(client, store):
    start = copy.deepcopy(store.data)
    for key in KINDS:
        note(client, key)
    applied(client, CREATE, title="One")
    applied(client, REWRITE, id=12, title="Two")
    refused(client, store, "not_found", NOTE, conversation_id="1009999", body="x")
    changes = client.get("/admin/changes", headers=H).json()
    sets = sorted([*SETS.values(), "su_articles"])
    assert sorted(changes["record_sets"]) == sets and changes["changed_by"] == {"support": sets}
    assert changes["record_sets"]["su_articles"] == {"added": ["KB-9001"], "removed": [], "changed": {
        "KB-12": ["changed_at", "changed_by", "title"]}}
    assert changes["record_sets"]["su_calls"]["changed"] == {"CALL-4301": ["history"]}
    calls = [c for c in client.get("/admin/calls", headers=H).json()["items"] if c.get("door") == "intercom"]
    assert [(c["operation"], c["outcome"], c["system"]) for c in calls] == [
        *[(NOTE, "applied", "support")] * 5, (CREATE, "applied", "support"), (REWRITE, "applied", "support"),
        (NOTE, "refused", "support")]
    assert client.post("/admin/reset/support", headers=H).json()["put_back"] == sets
    assert store.data == start and store.counters == {}
    assert client.get("/admin/changes", headers=H).json()["changed"] is False
    assert applied(client, CREATE, title="Again")["id"] == "9001"


def test_the_address_that_only_reads(client, store):
    spec = load_spec("intercom")["tools"]
    changing = [name for name, tool in spec.items() if tool["effect"] == "change"]
    assert len(changing) == 8 and set(CHANGES) < set(changing)
    listed = client.post(f"{MCP}?effects=read", headers=H,
                         json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"}).json()
    assert [t["name"] for t in listed["result"]["tools"]] == [name for name in spec if name not in changing]
    before = copy.deepcopy(store.data)
    for tool, args in ((NOTE, {"conversation_id": "1004101", "body": "x"}), (CREATE, {"title": "x"})):
        reply = raw(client, tool, args, "?effects=read")["result"]
        assert reply["isError"] is True and "not on this address" in reply["content"][0]["text"]
    assert store.data == before and not store.counters


# ------------------------------------------------------------------ a real client
@pytest.mark.parametrize("over", ["http", "sse"])
def test_a_real_client_writes_a_note(over):
    app, port = create_app(make_env()), free_port()
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    for _ in range(200):
        if server.started:
            break
        time.sleep(0.05)
    assert server.started

    async def talk(streams):
        async with ClientSession(streams[0], streams[1]) as session:
            await session.initialize()
            return await session.call_tool(NOTE, {"conversation_id": "1004101", "body": "From a client."})

    async def go():
        address = f"http://127.0.0.1:{port}/support/intercom"
        if over == "sse":
            async with sse_client(f"{address}/sse", headers=H) as streams:
                return await talk(streams)
        async with httpx.AsyncClient(headers={"X-API-Key": KEY}) as http:
            async with streamable_http_client(f"{address}/mcp", http_client=http) as streams:
                return await talk(streams)

    try:
        answer = asyncio.run(asyncio.wait_for(go(), 60))
    finally:
        server.should_exit = True
        thread.join(5)
    assert json.loads(answer.content[0].text)["conversation_part"]["part_type"] == "note"
    assert app.state.ctx.store.data["su_tickets"]["TKT-4101"]["history"][-1]["text"] == "From a client."
