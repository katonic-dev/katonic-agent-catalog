"""The 22 tools of the Intercom door that are not one of its four real changes, tried through its MCP address.

Every expected value is worked out here from the company's own records by plain Python, never from what the door
answered. The layouts, the ids and the query text have tests of their own.
"""

import asyncio
import copy
import json
import re
import threading
import time
from datetime import datetime, timezone

import httpx
import pytest
import uvicorn
from fastapi.testclient import TestClient
from mcp import ClientSession
from mcp.client.sse import sse_client
from mcp.client.streamable_http import streamable_http_client

import company_demo.named as named
from company_demo.named import load_spec
from conftest import H, KEY, create_app, free_port, make_env

SPEC = load_spec("intercom")
SERVER = SPEC["servers"][0]
BASE = "/support/intercom"
MCP = f"{BASE}/mcp"
REAL_CHANGES = {"add_internal_note", "update_conversation", "create_article", "update_article"}
MINE = [name for name in SPEC["tools"] if name not in REAL_CHANGES]
READS = [name for name in SPEC["tools"] if SPEC["tools"][name]["effect"] == "read"]
CHANGES = [name for name in SPEC["tools"] if SPEC["tools"][name]["effect"] == "change"]
KINDS = {"su_tickets": 1, "su_emails": 2, "su_calls": 3, "su_chats": 4, "su_service_conversations": 5}

TICKET = "1004101"
CONTACT = "636f6e740000000000002601"
COMPANY = "636f6d700000000000000601"
CHAT_ID = "5b1c9a52-7f1d-4c51-9e0e-2f4a6f1f0d11"
FEEDBACK = {"summary": "The list of articles has no filter by collection.", "category": "missing_capability",
            "feedback": "Finding the articles of one collection takes a walk through every page.",
            "task_context": "Answering a customer from the help centre.", "source": "agent"}

# tool -> good calls. Together they use every argument of the tool (a test holds them to it).
GOOD = {
    "search": [{"query": "object_type:conversations state:open"}, {"query": "object_type:contacts name:contains:a"}],
    "fetch": [{"id": f"conversation_{TICKET}"}, {"id": f"contact_{CONTACT}"}, {"id": f"company_{COMPANY}"}],
    "search_conversations": [
        {"ids": [TICKET, 2004201, "conversation_3004301"], "per_page": 1, "starting_after": None},  # the cursor: below
        {"source_type": "email", "source_author_name": "hester", "state": "open", "team_assignee_id": "5000001",
         "source_author_email": "hester.lanyon@brightwell-plumbing.example"},
        {"admin_assignee_id": 3384, "statistics_time_to_admin_reply": "<=36000",
         "statistics_time_to_first_close": {"operator": ">", "value": 10}, "source_type": "phone_call"},
        {"statistics_time_to_assignment": 60}],
    "get_conversation": [{"id": TICKET}, {"id": 1004101}],
    "search_contacts": [{"per_page": 2, "starting_after": None},
                        {"ids": [CONTACT], "name": "lany", "email": "hester", "phone": "0037",
                         "email_domain": "brightwell-plumbing.example",
                         "custom_attributes": {"role_at_customer": "buyer"}}],
    "get_contact": [{"id": CONTACT}],
    "list_companies": [{"page": 2, "per_page": 10}, {"name": "Brightwell Plumbing"}, {"company_id": "CUS-601"}],
    "get_company": [{"id": COMPANY}],
    "list_articles": [{"page": 2, "per_page": 7}],
    "search_articles": [{"phrase": "return", "state": "published", "help_center_id": 1, "highlight": True}],
    "get_article": [{"id": 12, "locale": "en"}, {"id": "12"}],
    "list_audiences": [{"page": 3, "per_page": 20}],
    "list_admins": [{"query": "bryony"}, {}],
    "list_teams": [{}],
    "submit_mcp_feedback": [{**FEEDBACK, "tool_name": "list_articles", "requested_capability": "a collection filter"}],
    "send_operator_message": [
        {"message": "Set up office hours"}, {"answers": {"0": "Yes"}, "chat_id": CHAT_ID},
        {"approval": {"approval_id": "a1", "decision": "deny"}, "chat_id": CHAT_ID}],
    "get_operator_response": [{"chat_id": CHAT_ID}],
    "get_proposal_details": [{"chat_id": CHAT_ID, "proposal_ids": ["p1"]}],
    "apply_proposals": [{"chat_id": CHAT_ID, "proposals": [{"proposal_id": "p1", "apply_mode": "draft"}]}],
    "reject_proposals": [{"chat_id": CHAT_ID, "proposal_ids": ["p1", "p2"]}],
}
REPORTING = {  # these two are listed and refuse every call
    "query_reporting_metric": {"start_date": "2026-10-01", "end_date": "2026-11-01", "metric": "anything"},
    "render_dashboard": {"title": "Support", "layout": {"type": "Text", "props": {"content": "x"}}, "more": 1}}
# arguments of a tool that no good call can use
REFUSED = {"list_companies": {"tag_id", "segment_id"}}  # the company holds neither, so every use of them is refused
REFUSABLE = {  # a call to which a named tool refuses with this code
    "search": {"query": "state:open"}, "fetch": {"id": "nothing"}}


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


def rpc(client, method, params=None, url=MCP, headers=H):
    return client.post(url, headers=headers, json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}})


def raw(client, tool, args=None, url=MCP):
    reply = rpc(client, "tools/call", {"name": tool, "arguments": args or {}}, url)
    assert reply.status_code == 200, reply.text
    return reply.json()["result"]


def ask(client, tool, args=None, url=MCP):
    """What a tool answered with: the value of its JSON, or its plain sentence."""
    result = raw(client, tool, args, url)
    text = result["content"][0]["text"]
    assert not result.get("isError"), text
    assert result["_meta"] == {"demo_data": True}
    return json.loads(text) if text.startswith("{") else text


def refused(client, code, tool, args=None, url=MCP):
    """The message of a call that the tool refused with this code, in the product's error layout."""
    result = raw(client, tool, args, url)
    assert result.get("isError") is True, result["content"][0]["text"][:300]
    payload = json.loads(result["content"][0]["text"])
    assert list(payload) == ["type", "request_id", "errors"]
    assert payload["type"] == "error.list" and payload["request_id"] is None
    (error,) = payload["errors"]
    assert error["code"] == code, error
    assert error["message"].strip()
    return error["message"]


def misfit(client, tool, args):
    """The sentence door.py refuses arguments with that do not fit the spec."""
    result = raw(client, tool, args)
    assert result.get("isError") is True
    return result["content"][0]["text"]


def good_calls(client, tool):
    """The good calls of a tool, with a true cursor where one is due."""
    for args in GOOD[tool]:
        if "starting_after" in args:
            first = {name: value for name, value in args.items() if name != "starting_after"}
            args = {**first, "starting_after": ask(client, tool, first)["pages"]["next"]["starting_after"]}
        yield args


# ------------------------------------------------------------------ the company's records, read by plain Python
def seconds(moment):
    if not moment:
        return None
    moment = moment if len(moment) > 10 else moment + "T00:00"
    return int(datetime.fromisoformat(moment).replace(tzinfo=timezone.utc).timestamp())


def number(key):
    return int(key.split("-")[1])


def as_row(data, record_set, record):
    """What a conversation is expected to show, from the record alone."""
    teams = {team["name"]: 5000000 + number(team["id"]) for team in data["su_teams"].values()}
    row = {"key": record["id"], "id": f"{KINDS[record_set]}{number(record['id']):06d}", "owner": 0, "team": 0,
           "title": record.get("subject"), "email": None, "reply": None, "close": None}
    contact = data["su_contacts"].get(record.get("contact_id"))
    if record_set == "su_tickets":
        times = [record["opened_at"], record["first_response_at"], record["resolved_at"], record["closed_at"]]
        times += [one["at"] for one in record["messages"] + record["history"]]
        times += [one.get(name) for one in record["promised_updates"] for name in ("recorded_at", "given_at")]
        opened, answered, closed = (seconds(record[name]) for name in ("opened_at", "first_response_at", "closed_at"))
        row |= {"source": {"phone": "phone_call", "email": "email"}.get(record["channel"], "conversation"),
                "state": "closed" if record["state"] == "closed" else "open", "created": opened,
                "updated": max(seconds(one) for one in times if one), "name": record["reporter"],
                "owner": number(record["owner_id"]) if record["owner_id"] else 0, "team": teams.get(record["team"], 0),
                "reply": answered and answered - opened, "close": closed and closed - opened,
                "texts": [record["subject"], record["description"], *(one["text"] for one in record["messages"])],
                "parts": len(record["messages"]) + sum(one["what"] != "opened" for one in record["history"])}
    elif record_set == "su_emails":
        contact = next((one for one in data["su_contacts"].values()
                        if one["email"].lower() == record["from"].lower()), None)
        boxes = {team["mailbox_of_its_own"]: teams[team["name"]] for team in data["su_teams"].values()}
        row |= {"source": "email", "state": "open", "created": seconds(record["received_at"]), "name": None,
                "updated": seconds(record["received_at"]), "team": boxes.get(record["to"].split("@")[0], 0),
                "texts": [record["subject"], record["body"]], "email": record["from"], "parts": 0}
    else:
        start = seconds(record["started_at"])
        end = seconds(record["ended_at"]) if "ended_at" in record else start + record["length_seconds"]
        adviser = record.get("adviser_id")
        if "contact_name" in record:
            same = [one for one in data["su_contacts"].values() if one["name"] == record["contact_name"]
                    and record["customer_id"] in one["customer_ids"]]
            contact = same[0] if len(same) == 1 else None
        spoke = [line["speaker"] in ("caller", "customer") for line in record["lines"]]
        row |= {"source": "conversation" if record["channel"] == "chat" else "phone_call", "state": "closed",
                "created": start, "updated": end, "close": end - start, "name": record.get("contact_name"),
                "reply": next((line["at_second"] for line in record["lines"] if line["speaker"] == "adviser"), None),
                "owner": number(adviser) if adviser else 0,
                "team": next((teams[team["name"]] for team in data["su_teams"].values()
                    if adviser in team["advisers"]), 0),
                "texts": [line["text"] for line in record["lines"]], "parts": len(spoke) - any(spoke)}
    if contact:
        row |= {"name": contact["name"], "email": contact["email"]}
    return row


def talks(data):
    """Every conversation of the company, in the order the door gives them."""
    rows = [as_row(data, name, record) for name in KINDS for record in data[name].values()]
    return sorted(rows, key=lambda row: (row["updated"], int(row["id"])), reverse=True)


def ids_of(rows):
    return [row["id"] for row in rows]


def contact_id(key):
    return f"636f6e74{number(key):016d}"


def company_id(key):
    return f"636f6d70{number(key):016d}"


def contacts(data, fits=lambda contact: True):
    return [contact_id(key) for key in sorted(data["su_contacts"], key=number) if fits(data["su_contacts"][key])]


def found(client, **filters):
    """The ids of every conversation that fits, in one page."""
    answer = ask(client, "search_conversations", {"per_page": 150, **filters})
    assert answer["total_in_page"] == len(answer["conversations"]) and "pages" not in answer and "_note" not in answer
    return ids_of(answer["conversations"])


def people(client, **filters):
    answer = ask(client, "search_contacts", {"per_page": 150, **filters})
    assert answer["total_in_page"] == len(answer["data"])
    return ids_of(answer["data"])


def query(client, text):
    """The ids, without their prefix, that a query text finds in one page of 150."""
    answer = ask(client, "search", {"query": f"{text} limit:150"})
    assert answer["total_in_page"] == len(answer["results"]) and "pages" not in answer
    return [one["id"].split("_")[1] for one in answer["results"]]


# ------------------------------------------------------------------ the server and its list
def test_the_tools_are_exactly_those_of_the_spec(client):
    hints = {"read": {"readOnlyHint": True, "openWorldHint": False},
             "change": {"readOnlyHint": False, "destructiveHint": True, "openWorldHint": False}}
    for url in (MCP, BASE):
        tools = rpc(client, "tools/list", url=url).json()["result"]["tools"]
        assert [tool["name"] for tool in tools] == SERVER["tools"] and len(tools) == 26
        for tool in tools:
            spec = SPEC["tools"][tool["name"]]
            assert tool["inputSchema"] == spec["inputSchema"] and tool["description"] == spec["description"]
            assert tool["annotations"] == {**hints[spec["effect"]], **(spec.get("annotations") or {})}
    recorded = {name for name, tool in SPEC["tools"].items() if tool.get("annotations")}
    assert recorded == {"send_operator_message", "get_operator_response", "get_proposal_details", "apply_proposals",
                        "reject_proposals"}


def test_initialize_gives_the_server_and_the_notice(client):
    started = rpc(client, "initialize", {"protocolVersion": "2025-06-18"}).json()["result"]
    assert started["serverInfo"] == SERVER["server_info"]
    assert "simulated" in started["instructions"].lower() and "It is not Intercom" in started["instructions"]


def test_the_door_needs_the_key(client):
    assert rpc(client, "tools/list", headers={}).status_code == 401


def test_the_address_that_only_reads_lists_18_tools(client):
    url = f"{MCP}?effects=read"
    assert [t["name"] for t in rpc(client, "tools/list", url=url).json()["result"]["tools"]] == [
        name for name in SERVER["tools"] if name in READS]
    assert len(READS) == 18 and len(CHANGES) == 8
    for tool in CHANGES:
        result = raw(client, tool, GOOD.get(tool, [{}])[0], url)
        assert result["isError"] is True and "is not on this address" in result["content"][0]["text"]
    assert ask(client, "list_teams", url=url) == ask(client, "list_teams")


def test_the_good_calls_use_every_argument_and_are_answered(client):
    assert set(GOOD) | set(REPORTING) == set(MINE) and len(MINE) == 22
    for tool, calls in GOOD.items():
        used = {name for args in calls for name in args} | REFUSED.get(tool, set())
        assert used == set(SPEC["tools"][tool]["inputSchema"]["properties"]), tool
        for args in good_calls(client, tool):
            assert ask(client, tool, args), tool
            assert ask(client, tool, args) == ask(client, tool, args)  # the same each time, in the same order


def test_reading_changes_nothing_and_every_call_is_noted():
    app = create_app(make_env())
    client, store = TestClient(app), app.state.ctx.store
    before = copy.deepcopy(store.data)
    for tool in GOOD:
        for args in good_calls(client, tool):
            assert client.post("/admin/mark", headers=H).status_code == 200
            ask(client, tool, args)
            (one,) = client.get("/admin/calls", params={"since": "mark"}, headers=H).json()["items"]
            assert (one["system"], one["door"], one["server"], one["operation"], one["effect"], one["outcome"]) == (
                "support", "intercom", "intercom", tool, SPEC["tools"][tool]["effect"],
                "applied" if tool in CHANGES else "answered")
    client.post("/admin/mark", headers=H)
    for tool, args in {**REFUSABLE, **REPORTING}.items():
        assert raw(client, tool, args)["isError"] is True
    items = client.get("/admin/calls", params={"since": "mark"}, headers=H).json()["items"]
    assert [(one["operation"], one["outcome"]) for one in items] == [
        (tool, "refused") for tool in (*REFUSABLE, *REPORTING)]
    assert all(one["reason"] for one in items)
    assert store.data == before
    assert client.get("/admin/changes", headers=H).json()["changed"] is False


def test_the_plain_door_of_support_is_the_same_with_and_without(client, monkeypatch):
    monkeypatch.setattr(named, "PACKAGES", tuple(one for one in named.PACKAGES if one != "intercom"))
    without = TestClient(create_app(make_env()))
    assert without.get(BASE).status_code == 404
    for method in ("tools/list", "initialize"):
        assert rpc(client, method, url="/support/mcp").json() == rpc(without, method, url="/support/mcp").json()


# ------------------------------------------------------------------ who the door acts as
def test_every_tool_is_refused_to_a_person_who_is_no_teammate(client, data):
    elsewhere = next(key for key, one in data["rg_employees"].items() if one["department_id"] != "DEP-21")
    for person in (elsewhere, "EMP-999999", "CNT-2601", "bryony"):
        for tool in MINE:
            args = REPORTING.get(tool) or next(good_calls(client, tool))
            message = refused(client, "unauthorized", tool, args, f"{MCP}?user={person}")
            assert person in message and "?user=EMP-" in message


def test_every_teammate_may_ask_and_sees_the_same(client, data):
    mates = [key for key, one in data["rg_employees"].items() if one["department_id"] == "DEP-21"]
    assert len(mates) == 19
    for person in mates:
        url = f"{MCP}?user={person}"
        assert ask(client, "list_admins", {}, url) == ask(client, "list_admins")
        assert "Operator" in ask(client, "get_operator_response", {"chat_id": CHAT_ID}, url)


# ------------------------------------------------------------------ one record whole
def test_every_conversation_is_read_whole(client, data):
    rows = talks(data)
    assert len(rows) == 112 == sum(len(data[name]) for name in KINDS)
    for row in rows:
        record = ask(client, "get_conversation", {"id": row["id"]})
        assert (record["type"], record["id"], record["title"]) == ("conversation", row["id"], row["title"]), row["key"]
        assert record["custom_attributes"]["company_key"] == row["key"]
        assert (record["state"], record["open"]) == (row["state"], row["state"] != "closed"), row["key"]
        assert (record["created_at"], record["updated_at"]) == (row["created"], row["updated"]), row["key"]
        assert (record["admin_assignee_id"], record["team_assignee_id"]) == (row["owner"], row["team"]), row["key"]
        author = record["source"]["author"]
        assert (record["source"]["type"], author["name"], author["email"]) == (row["source"], row["name"], row["email"])
        parts = record["conversation_parts"]
        assert parts["total_count"] == len(parts["conversation_parts"]) == row["parts"], row["key"]
        assert (record["ticket"] is not None) == row["id"].startswith("1")


def test_a_conversation_is_named_in_every_form_and_fetched(client):
    whole = ask(client, "get_conversation", {"id": TICKET})
    forms = [1004101, f"conversation_{TICKET}", f"https://app.intercom.com/a/inbox/x/inbox/conversation/{TICKET}",
             f"http://localhost/{TICKET}/", f" {TICKET} "]
    for form in forms:
        assert ask(client, "get_conversation", {"id": form}) == whole
        assert ask(client, "fetch", {"id": str(form)}) == {**whole, "url": None}


def test_every_contact_and_every_company_is_read_whole(client, data):
    for key, held in data["su_contacts"].items():
        record = ask(client, "get_contact", {"id": contact_id(key)})
        assert (record["type"], record["id"], record["external_id"]) == ("contact", contact_id(key), key)
        assert (record["name"], record["email"]) == (held["name"], held["email"])
        assert [one["id"] for one in record["companies"]["data"]] == [
            company_id(one) for one in sorted(held["customer_ids"], key=number)]
        assert ask(client, "get_contact", {"id": f"contact_{contact_id(key)}"}) == record
        assert ask(client, "fetch", {"id": f"contact_{contact_id(key)}"}) == {**record, "url": None}
        assert ask(client, "fetch", {"id": contact_id(key)}) == {**record, "url": None}
    for key, held in data["rg_customers"].items():
        record = ask(client, "get_company", {"id": company_id(key)})
        assert (record["type"], record["id"], record["company_id"], record["name"]) == (
            "company", company_id(key), key, held["name"])
        assert ask(client, "get_company", {"id": f"company_{company_id(key)}"}) == record
        assert ask(client, "fetch", {"id": f"company_{company_id(key)}"}) == {**record, "url": None}
        assert ask(client, "fetch", {"id": company_id(key)}) == {**record, "url": None}


def test_every_article_is_read_whole(client, data):
    assert len(data["su_articles"]) == 40
    for key, held in data["su_articles"].items():
        record = ask(client, "get_article", {"id": number(key)})
        assert (record["type"], record["id"], record["title"]) == ("article", str(number(key)), held["title"])
        assert record["state"] == ("published" if held["published"] else "draft")
        assert record["updated_at"] == seconds(held["reviewed_on"]) and record["author_id"] == number(held["owner_id"])
        topics = held["topics"]
        assert record["parent_ids"] == [800000 + number(one) for one in topics]
        assert record["parent_collection"] == (
            {"id": str(800000 + number(topics[0])), "name": data["su_topics"][topics[0]]["title"]} if topics else None)
        assert record["body"].startswith("<p>") and record["available_locales"] == ["en"]
        assert ask(client, "get_article", {"id": str(number(key)), "locale": "en"}) == record


@pytest.mark.parametrize("tool, given, says", [
    ("get_conversation", "TKT-4101", "1004101"), ("get_conversation", "tkt-4101", "1004101"),
    ("get_conversation", "4101", "1004101"), ("get_conversation", 4101, "1004101"),
    ("get_conversation", "#4101", "1004101"), ("get_conversation", "conversation_TKT-4101", "1004101"),
    ("get_conversation", "EML-4201", "2004201"), ("get_conversation", "1009999", "search_conversations"),
    ("get_conversation", "TKT-9999", "search_conversations"), ("get_conversation", "", "search_conversations"),
    ("get_conversation", -5, "search_conversations"), ("get_conversation", f"{TICKET}002", "search_conversations"),
    ("get_conversation", f"contact_{CONTACT}", "get_contact"), ("get_conversation", COMPANY, "get_company"),
    ("get_contact", "CNT-2601", CONTACT), ("get_contact", TICKET, "get_conversation"),
    ("get_contact", COMPANY, "get_company"), ("get_contact", "636f6e740000000000009999", "search_contacts"),
    ("get_company", "CUS-601", COMPANY), ("get_company", CONTACT, "get_contact"),
    ("get_company", "636f6d700000000000009999", "list_companies"),
    ("get_article", "KB-12", "is 12."), ("get_article", "9999", "list_articles"),
    ("get_article", TICKET, "get_conversation"),
    ("fetch", "TKT-4101", "1004101"), ("fetch", "CUS-601", COMPANY), ("fetch", "2601", CONTACT),
    ("fetch", "nothing", "search"), ("fetch", "article_12", "search"), ("fetch", "conversation_1009999", "search"),
    ("fetch", f"contact_{TICKET}", "contact"), ("fetch", "conversation_TKT-4101", "1004101"),
])
def test_an_id_that_names_no_record_is_refused_and_named(client, tool, given, says):
    message = refused(client, "not_found", tool, {"id": given})
    assert repr(given) in message and says in message


def test_an_article_in_another_language_is_refused_with_the_languages(client):
    for locale in ("fr", "EN", ""):
        message = refused(client, "not_found", "get_article", {"id": 12, "locale": locale})
        assert repr(locale) in message and "available_locales are: en" in message


# ------------------------------------------------------------------ search
def test_the_searches_of_the_vendors_guide(client, data):
    rows = talks(data)
    assert query(client, "object_type:conversations state:open source_type:email") == ids_of(
        row for row in rows if row["state"] == "open" and row["source"] == "email")
    assert query(client, 'object_type:contacts email_domain:"brightwell-plumbing.example"') == contacts(
        data, lambda one: one["email"].endswith("@brightwell-plumbing.example"))
    assert query(client, "object_type:conversations team_assignee_id:5000001") == ids_of(
        row for row in rows if row["team"] == 5000001)
    assert query(client, "object_type:conversations admin_assignee_id:3384") == ids_of(
        row for row in rows if row["owner"] == 3384)
    first = {row["id"]: (row["texts"][0] if row["id"][0] in "345" else row["texts"][1]) for row in rows}
    for name in ("su_calls", "su_chats", "su_service_conversations"):  # what the customer says first
        for record in data[name].values():
            said = [line["text"] for line in record["lines"] if line["speaker"] in ("caller", "customer")]
            first[as_row(data, name, record)["id"]] = said[0] if said else ""
    fits = [ident for ident in ids_of(rows) if "refund" in first[ident].lower()]
    answer = ask(client, "search", {"query": 'object_type:conversations source_body:contains:"refund" limit:20'})
    assert fits and [one["id"] for one in answer["results"]] == [f"conversation_{one}" for one in fits[:20]]


@pytest.mark.parametrize("words", ["refund", "valve leaking", "delivery VALVE", "Thank you", "unheardofword"])
def test_free_text_is_looked_for_in_the_parts_as_well(client, data, words):
    def fits(row):
        texts = [text.lower() for text in row["texts"]]
        return all(any(word in text for text in texts) for word in words.lower().split())

    rows = talks(data)
    assert query(client, f'object_type:conversations q:"{words}"') == ids_of(row for row in rows if fits(row))
    assert query(client, f'object_type:conversations q:"{words}" state:closed') == ids_of(
        row for row in rows if fits(row) and row["state"] == "closed")


def test_free_text_finds_a_word_that_stands_in_a_part_only(client, data):
    ticket = next(one for one in data["su_tickets"].values() if one["messages"])
    head = (ticket["subject"] + " " + ticket["description"]).lower()
    word = next(word for one in ticket["messages"] for word in re.findall(r"[a-z]{5,}", one["text"].lower())
                if word not in head)
    assert as_row(data, "su_tickets", ticket)["id"] in query(client, f"object_type:conversations q:{word}")


def test_a_card_number_in_an_email_is_never_given(client, data):
    long_run = re.compile(r"(?:[0-9][ -]?){13,19}")
    held = [one for one in data["su_emails"].values() if long_run.search(one["subject"] + " " + one["body"])]
    assert held
    for email in held:
        number_in_it = long_run.search(email["subject"] + " " + email["body"]).group().strip()
        ident = as_row(data, "su_emails", email)["id"]
        for tool, args in (("get_conversation", {"id": ident}), ("fetch", {"id": ident}),
                           ("search_conversations", {"ids": [ident]}),
                           ("search", {"query": f"object_type:conversations id:{ident}"})):
            assert number_in_it not in json.dumps(ask(client, tool, args))
        assert ident not in query(client, f'object_type:conversations q:"{number_in_it}"')


def test_one_ticket_is_found_by_the_companys_key_and_chats_by_either_word(client, data):
    for name in ("custom_attributes_company_key", "custom_attributes.company_key"):
        assert query(client, f"object_type:conversations {name}:TKT-4101") == [TICKET]
    assert query(client, "object_type:conversations source_type:chat") == ids_of(
        row for row in talks(data) if row["source"] == "conversation")


def test_the_short_form_of_a_conversation(client, data):
    rows = {row["id"]: row for row in talks(data)}
    answer = ask(client, "search", {"query": "object_type:conversations limit:150"})
    assert list(answer) == ["total_in_page", "results"] and len(answer["results"]) == 112
    states = {"new": "submitted", "open": "in_progress", "waiting on us": "in_progress",
              "pending customer": "waiting_on_customer", "resolved": "resolved", "closed": "resolved"}
    words = {"low": "low", "normal": "medium", "high": "high", "urgent": "urgent"}
    for one in answer["results"]:
        prefix, ident = one["id"].split("_")
        row, ticket = rows[ident], data["su_tickets"].get(rows[ident]["key"])
        assert prefix == "conversation" and one == {
            "id": f"conversation_{ident}", "type": "conversation", "title": row["title"], "state": row["state"],
            "priority": words[ticket["priority"]] if ticket else "none", "created_at": row["created"],
            "updated_at": row["updated"], "admin_assignee_id": row["owner"], "team_assignee_id": row["team"],
            "source": {"type": row["source"], "subject": row["title"],
                       "author": {"name": row["name"], "email": row["email"]}},
            "ticket": {"state": states[ticket["state"]], "ticket_type": ticket["category"]} if ticket else None}


def test_the_short_form_of_a_contact(client, data):
    answer = ask(client, "search", {"query": "object_type:contacts limit:150"})
    assert answer["results"] == [{
        "id": f"contact_{contact_id(key)}", "type": "contact", "name": held["name"], "email": held["email"],
        "role": "user",
        "companies": [data["rg_customers"][one]["name"] for one in sorted(held["customer_ids"], key=number)]}
        for key, held in sorted(data["su_contacts"].items(), key=lambda pair: number(pair[0]))]
    assert query(client, "object_type:contacts q:LANYON") == contacts(data, lambda one: "lanyon" in one["name"].lower()
                                                                      or "lanyon" in one["email"].lower())


@pytest.mark.parametrize("code, text, says", [
    ("invalid_query", "state:open", "object_type"), ("invalid_query", "object_type:companies", "object_type:companies"),
    ("invalid_query", "object_type:contacts lanyon", "lanyon"), ("invalid_query", "", "object_type"),
    ("invalid_field", "object_type:conversations colour:red", "colour"),
    ("invalid_operator", "object_type:conversations state:gt:open", "gt"),
    ("invalid_query", "object_type:conversations created_at:gt:2026-11-01", "1793491200"),
    ("parameter_invalid", "object_type:conversations limit:151", "limit"),
    ("client_error", "object_type:conversations starting_after:abc", "same filters"),
])
def test_a_query_that_cannot_be_read_is_refused(client, code, text, says):
    assert says in refused(client, code, "search", {"query": text})


# ------------------------------------------------------------------ pages by cursor
@pytest.mark.parametrize("size", [1, 5, 150])
@pytest.mark.parametrize("tool, name", [("search_conversations", "conversations"), ("search_contacts", "data")])
def test_walking_every_page_gives_every_record_once(client, data, tool, name, size):
    expected = ids_of(talks(data)) if name == "conversations" else contacts(data)
    seen, args, total = [], {"per_page": size}, -(-len(expected) // size)
    for page in range(1, total + 1):
        answer = ask(client, tool, args)
        assert answer["total_in_page"] == len(answer[name]) <= size
        seen += ids_of(answer[name])
        if total == 1:
            assert list(answer) == ["total_in_page", name]
        elif page == total:
            assert list(answer) == ["total_in_page", name, "pages"] and "next" not in answer["pages"]
        else:
            assert list(answer) == ["total_in_page", name, "pages", "_note"]
            pages = answer["pages"]
            cursor = pages["next"]["starting_after"]
            assert pages == {"type": "pages", "page": page, "per_page": size, "total_pages": total,
                             "next": {"page": page + 1, "starting_after": cursor}}
            assert f'starting_after set to "{cursor}"' in answer["_note"]
            args = {"per_page": size, "starting_after": cursor}
    assert seen == expected


@pytest.mark.parametrize("size", [1, 5, 150])
@pytest.mark.parametrize("text", ["object_type:conversations", "object_type:contacts",
                                  "object_type:conversations q:valve"])
def test_walking_the_pages_of_a_query_as_its_note_says(client, data, text, size):
    if "contacts" in text:
        expected = contacts(data)
    else:
        expected = ids_of(row for row in talks(data)
                          if "q:" not in text or any("valve" in one.lower() for one in row["texts"]))
    seen, more = [], ""
    while True:
        answer = ask(client, "search", {"query": f"{text} limit:{size} {more}"})
        seen += [one["id"].split("_")[1] for one in answer["results"]]
        if "_note" not in answer:
            break
        assert ("in place of the cursor" in answer["_note"]) == bool(more)
        more = re.search(r"starting_after:[0-9a-f]+", answer["_note"]).group()
        assert more == f"starting_after:{answer['pages']['next']['starting_after']}"
    assert seen == expected


def test_five_come_back_when_no_size_is_given(client, data):
    assert ids_of(ask(client, "search_conversations")["conversations"]) == ids_of(talks(data))[:5]
    assert ids_of(ask(client, "search_contacts")["data"]) == contacts(data)[:5]
    assert ask(client, "search", {"query": "object_type:contacts"})["total_in_page"] == 5


def test_a_cursor_of_other_filters_or_of_another_tool_is_refused(client):
    talk = ask(client, "search_conversations")["pages"]["next"]["starting_after"]
    person = ask(client, "search_contacts")["pages"]["next"]["starting_after"]
    text = ask(client, "search", {"query": "object_type:conversations"})["pages"]["next"]["starting_after"]
    assert len({talk, person, text}) == 3
    wrong = [("search_conversations", {"starting_after": one}) for one in (person, text, "abc", "", talk + "0")]
    wrong += [("search_conversations", {"state": "open", "starting_after": talk}),
              ("search_contacts", {"starting_after": talk}),
              ("search_contacts", {"name": "a", "starting_after": person}),
              ("search", {"query": f"object_type:contacts starting_after:{text}"}),
              ("search", {"query": f"object_type:conversations state:open starting_after:{text}"})]
    for tool, args in wrong:
        assert "same filters" in refused(client, "client_error", tool, args)


def test_a_page_size_out_of_bounds_is_refused_from_the_spec(client):
    for tool, most in (("search_conversations", 150), ("search_contacts", 150), ("list_companies", 60),
                       ("list_articles", 150), ("list_audiences", 50)):
        assert ("per_page" in misfit(client, tool, {"per_page": 0})
                and str(most) in misfit(client, tool, {"per_page": most + 1}))
        ask(client, tool, {"per_page": most})


# ------------------------------------------------------------------ search_conversations
def test_the_filters_of_search_conversations(client, data):
    rows = talks(data)
    cases = [({"ids": [TICKET, 2004201, "conversation_3004301", TICKET]}, lambda row: row["id"] in (
        TICKET, "2004201", "3004301"))]
    cases += [({"source_type": word}, lambda row, word=word: row["source"] == word)
              for word in ("conversation", "email", "phone_call")]
    cases += [
        ({"source_type": "chat"}, lambda row: row["source"] == "conversation"),
        ({"source_author_name": "HESTER lanyon"}, lambda row: row["name"] == "Hester Lanyon"),
        ({"source_author_name": "lany"}, lambda row: "lany" in (row["name"] or "").lower()),
        ({"source_author_email": "Hester.Lanyon@brightwell-plumbing.EXAMPLE"},
         lambda row: row["email"] == "hester.lanyon@brightwell-plumbing.example"),
        ({"source_author_email": "hester"}, lambda row: False),  # the whole address
        ({"state": "open"}, lambda row: row["state"] == "open"),
        ({"state": "closed"}, lambda row: row["state"] == "closed"),
        ({"state": "snoozed"}, lambda row: False),
        ({"team_assignee_id": "0"}, lambda row: row["team"] == 0),
        ({"admin_assignee_id": 0}, lambda row: row["owner"] == 0),
        ({"admin_assignee_id": 3384.0}, lambda row: row["owner"] == 3384),
        ({"state": "open", "source_type": "email", "team_assignee_id": "5000001"},
         lambda row: (row["state"], row["source"], row["team"]) == ("open", "email", 5000001))]
    cases += [({"team_assignee_id": str(5000000 + number(key))},
        lambda row, key=key: row["team"] == 5000000 + number(key))
              for key in data["su_teams"]]
    cases += [({"admin_assignee_id": number(key)}, lambda row, key=key: row["owner"] == number(key))
              for key, one in data["rg_employees"].items() if one["department_id"] == "DEP-21"]
    for filters, fits in cases:
        assert found(client, **filters) == ids_of(row for row in rows if fits(row)), filters
    assert (found(client, source_type="email") and found(client, state="closed")
            and found(client, admin_assignee_id=3384))


def test_the_timings_of_search_conversations(client, data):
    signs = {"<": lambda a, b: a < b, ">": lambda a, b: a > b, "=": lambda a, b: a == b, "!=": lambda a, b: a != b,
             "<=": lambda a, b: a <= b, ">=": lambda a, b: a >= b}
    rows = talks(data)
    for name, held in (("statistics_time_to_admin_reply", "reply"), ("statistics_time_to_first_close", "close")):
        middle = sorted(row[held] for row in rows if row[held] is not None)[20]
        for sign, fits in signs.items():
            expected = ids_of(row for row in rows if row[held] is not None and fits(row[held], middle))
            assert found(client, **{name: f"{sign}{middle}"}) == expected
            assert found(client, **{name: {"operator": sign, "value": middle}}) == expected
        assert found(client, **{name: middle}) == ids_of(row for row in rows if row[held] == middle) != []
    for asked in (60, ">=0", {"operator": "!=", "value": 1}):  # the company records no assignment times
        assert found(client, statistics_time_to_assignment=asked) == []


def test_a_conversation_in_a_list_is_whole_but_for_its_parts(client):
    whole = ask(client, "get_conversation", {"id": TICKET})
    del whole["conversation_parts"]
    assert ask(client, "search_conversations", {"ids": [TICKET]}) == {"total_in_page": 1, "conversations": [whole]}


def test_a_snoozed_conversation_is_found_by_its_state():
    app = create_app(make_env())
    client, tickets = TestClient(app), app.state.ctx.store.data["su_tickets"]
    tickets["TKT-4101"]["snoozed_until"] = "2026-12-05T09:00"
    tickets["TKT-4102"]["snoozed_until"] = "2026-11-29T09:00"  # it has passed
    assert found(client, state="snoozed") == [TICKET]
    assert query(client, "object_type:conversations state:snoozed") == [TICKET]
    assert TICKET not in found(client, state="open") and "1004102" in found(client, state="open")
    assert ask(client, "get_conversation", {"id": TICKET})["snoozed_until"] == seconds("2026-12-05T09:00")


@pytest.mark.parametrize("code, args, says", [
    ("not_found", {"ids": [TICKET, "TKT-4102"]}, "1004102"), ("not_found", {"ids": ["1009999"]}, "'1009999'"),
    ("parameter_invalid", {"ids": []}, "ids"), ("parameter_invalid", {"source_type": "fax"}, "phone_call"),
    ("parameter_invalid", {"source_type": ""}, "phone_call"),
    ("parameter_invalid", {"source_author_name": " "}, "empty"),
    ("parameter_invalid", {"source_author_email": ""}, "empty"),
    ("not_found", {"team_assignee_id": "3384"}, "list_teams"), ("not_found", {"team_assignee_id": "TEAM-1"}, "5000001"),
    ("not_found", {"team_assignee_id": "5000099"}, "list_teams"),
    ("not_found", {"admin_assignee_id": 5000001}, "list_admins"),
    ("not_found", {"admin_assignee_id": 999999}, "list_admins"), ("not_found", {"admin_assignee_id": 3384.5}, "3384.5"),
    ("parameter_invalid", {"statistics_time_to_assignment": "soon"}, "statistics_time_to_assignment"),
    ("parameter_invalid", {"statistics_time_to_admin_reply": "3600"}, "<="),
    ("parameter_invalid", {"statistics_time_to_first_close": {"operator": "lt", "value": 5}}, "<="),
])
def test_a_filter_of_conversations_that_cannot_be_read_is_refused(client, code, args, says):
    assert says in refused(client, code, "search_conversations", args)


def test_an_employee_of_another_department_is_no_assignee(client, data):
    other = next(key for key, one in data["rg_employees"].items() if one["department_id"] != "DEP-21")
    refused(client, "not_found", "search_conversations", {"admin_assignee_id": number(other)})


def test_arguments_outside_the_spec_never_reach_a_tool(client):
    assert "state" in misfit(client, "search_conversations", {"state": "waiting"})
    assert "Unknown argument colour" in misfit(client, "search_contacts", {"colour": "red"})
    assert "Unknown argument page" in misfit(client, "search_articles", {"phrase": "x", "page": 2})
    assert "Missing argument query" in misfit(client, "search", {})


@pytest.mark.parametrize("word", ["facebook", "instagram", "phone_switch", "push", "sms", "twitter", "whatsapp"])
def test_a_source_type_of_the_product_that_the_company_does_not_have_finds_nothing(client, word):
    """The vendor's public API takes ten words for how a conversation began; the records hold three of them."""
    assert found(client, source_type=word) == []
    assert query(client, f"object_type:conversations source_type:{word}") == []


def test_a_refusal_never_gives_a_very_long_text_back(client):
    long = "a" * 100_000
    for code, text in (("invalid_query", long), ("invalid_field", f"object_type:contacts {long}:x"),
                       ("invalid_query", f"object_type:contacts name:{long}.b"),
                       ("invalid_operator", f"object_type:contacts name:{long}:b")):
        assert len(refused(client, code, "search", {"query": text})) < 2_000, (code, text[:40])  # one lists the fields
    said = misfit(client, "search", {"query": "x", long: 1, "b" * 70: 2, **{f"c{i}": i for i in range(9)}})
    assert len(said) < 500 and said.startswith("Unknown argument a") and "and 6 more" in said and "takes query" in said


def test_a_long_run_of_digits_that_is_no_phone_is_refused_at_once(client):
    """One pattern read such a text again and again: 100,000 digits and a letter held the whole service for a minute."""
    started = time.monotonic()
    digits = "1" * 100_000 + "x"
    assert "not a telephone number" in refused(client, "parameter_invalid", "search_contacts", {"phone": digits})
    refused(client, "invalid_query", "search", {"query": f"object_type:contacts phone:{digits}"})
    assert time.monotonic() - started < 5
    assert ask(client, "search_contacts", {"phone": "+00 (0)37-51"})["total_in_page"] >= 0  # signs between digits pass
    refused(client, "parameter_invalid", "search_contacts", {"phone": "+-()"})  # signs alone are no number


# ------------------------------------------------------------------ search_contacts
def test_the_filters_of_search_contacts(client, data):
    profiles = data["su_service_profiles"].values()
    authorised = {key for one in profiles for key in one["authorised_contacts"]}
    preferred = {one["preferred_contact_id"] for one in profiles}
    held = data["su_contacts"]
    second = contact_id(sorted(held, key=number)[1])
    ending = held["CNT-2601"]["phone_ending"]
    cases = [
        ({}, lambda one: True),
        ({"ids": [second, f"contact_{CONTACT}"]}, lambda one: contact_id(one["id"]) in (second, CONTACT)),
        ({"name": "AN"}, lambda one: "an" in one["name"].lower()),
        ({"email": "Lanyon@"}, lambda one: "lanyon@" in one["email"]),
        ({"email_domain": "Brightwell-Plumbing.example"},
         lambda one: one["email"].split("@")[1] == "brightwell-plumbing.example"),
        ({"email_domain": "brightwell"}, lambda one: False),  # the whole domain
        ({"phone": f"+44 20 7946 {ending}"}, lambda one: one["phone_ending"] == ending),
        ({"phone": ending[-2:]}, lambda one: one["phone_ending"].endswith(ending[-2:])),
        ({"custom_attributes": {"role_at_customer": "Buyer"}}, lambda one: one["role"] == "buyer"),
        ({"custom_attributes": {"company_key": "CNT-2601"}}, lambda one: one["id"] == "CNT-2601"),
        ({"custom_attributes": {"phone_ending": ending}}, lambda one: one["phone_ending"] == ending),
        ({"custom_attributes": {"authorised_contact": True}}, lambda one: one["id"] in authorised),
        ({"custom_attributes": {"authorised_contact": True, "preferred_contact": False}},
         lambda one: one["id"] in authorised - preferred),
        ({"name": "a", "custom_attributes": {"role_at_customer": "buyer"}},
         lambda one: "a" in one["name"].lower() and one["role"] == "buyer")]
    for filters, fits in cases:
        assert people(client, **filters) == contacts(data, fits), filters
    (record,) = ask(client, "search_contacts", {"ids": [CONTACT]})["data"]
    assert record == ask(client, "get_contact", {"id": CONTACT})


@pytest.mark.parametrize("code, args, says", [
    ("not_found", {"ids": ["CNT-2601"]}, CONTACT), ("not_found", {"ids": [TICKET]}, "get_conversation"),
    ("parameter_invalid", {"ids": []}, "ids"), ("parameter_invalid", {"name": ""}, "name"),
    ("parameter_invalid", {"email": " "}, "email"), ("parameter_invalid", {"phone": ""}, "phone"),
    ("parameter_invalid", {"phone": "ask her"}, "telephone"), ("parameter_invalid", {"phone": "+"}, "telephone"),
    ("parameter_invalid", {"email_domain": ""}, "email_domain"),
    ("parameter_invalid", {"email_domain": "@brightwell-plumbing.example"}, "after"),
    ("invalid_field", {"custom_attributes": {"plan": "gold"}}, "role_at_customer"),
    ("parameter_invalid", {"custom_attributes": {}}, "custom_attributes"),
    ("parameter_invalid", {"custom_attributes": {"authorised_contact": 1}}, "true or false"),
    ("parameter_invalid", {"custom_attributes": {"phone_ending": 37}}, "a text"),
    ("parameter_invalid", {"custom_attributes": {"company_key": ""}}, "company_key is empty"),
    ("parameter_invalid", {"custom_attributes": {"role_at_customer": "  "}}, "role_at_customer is empty"),
    ("parameter_invalid", {"custom_attributes": {"phone_ending": ""}}, "phone_ending is empty"),
])
def test_a_filter_of_contacts_that_cannot_be_read_is_refused(client, code, args, says):
    assert says in refused(client, code, "search_contacts", args)


# ------------------------------------------------------------------ companies, articles
def test_the_companies_page_by_page(client, data):
    keys = sorted(data["rg_customers"], key=number)
    assert len(keys) == 25
    for size, args in ((15, {}), (4, {"per_page": 4}), (60, {"per_page": 60})):
        total = -(-25 // size)
        seen = []
        for page in range(1, total + 1):
            answer = ask(client, "list_companies", {**args, "page": page})
            assert list(answer) == ["type", "data", "pages", "total_count"] and answer["type"] == "list"
            assert answer["pages"] == {"type": "pages", "page": page, "per_page": size, "total_pages": total}
            assert answer["total_count"] == 25
            seen += [one["company_id"] for one in answer["data"]]
        assert seen == keys
        assert ask(client, "list_companies", {**args, "page": total + 1})["data"] == []
    assert ask(client, "list_companies") == ask(client, "list_companies", {"page": 1})


def test_one_company_by_its_name_or_its_key(client, data):
    for key, held in data["rg_customers"].items():
        by_name = ask(client, "list_companies", {"name": held["name"].upper()})
        assert [one["company_id"] for one in by_name["data"]] == [key] and by_name["total_count"] == 1
        assert ask(client, "list_companies", {"company_id": key.lower()}) == by_name
        assert by_name["data"][0] == ask(client, "get_company", {"id": company_id(key)})
    name = data["rg_customers"]["CUS-601"]["name"]
    assert ask(client, "list_companies", {"name": name[:4]})["total_count"] == 0  # the exact name only
    assert ask(client, "list_companies", {"name": name, "company_id": "CUS-602"})["data"] == []


@pytest.mark.parametrize("code, args, says", [
    ("not_found", {"tag_id": "7"}, "no tags or segments"), ("not_found", {"segment_id": "7"}, "no tags or segments"),
    ("not_found", {"company_id": "CUS-999"}, "CUS-999"), ("not_found", {"company_id": COMPANY}, "get_company"),
    ("parameter_invalid", {"name": ""}, "name"), ("parameter_invalid", {"company_id": ""}, "company_id"),
])
def test_what_list_companies_refuses(client, code, args, says):
    assert says in refused(client, code, "list_companies", args)


def test_the_articles_page_by_page(client, data):
    keys = sorted(data["su_articles"], key=number)
    for size, args in ((25, {}), (7, {"per_page": 7}), (150, {"per_page": 150})):
        total, seen = -(-len(keys) // size), []
        for page in range(1, total + 1):
            answer = ask(client, "list_articles", {**args, "page": page})
            assert (answer["type"], answer["total_count"]) == ("list", len(keys))
            assert answer["pages"] == {"type": "pages", "page": page, "per_page": size, "total_pages": total}
            seen += answer["data"]
        assert [(one["id"], one["title"], one["state"]) for one in seen] == [
            (str(number(key)), data["su_articles"][key]["title"],
             "published" if data["su_articles"][key]["published"] else "draft") for key in keys]
        assert ask(client, "list_articles", {**args, "page": total + 1})["data"] == []
    whole = ask(client, "get_article", {"id": 12})
    assert (set(whole) - set(seen[0]) == {"statistics", "available_locales", "parent_collection"}
            and set(seen[0]) < set(whole))


def times(article, words):
    """How often each word stands in the title and the text of an article."""
    return [article["title"].lower().count(word) + article["text"].lower().count(word) for word in words]


@pytest.mark.parametrize("phrase", ["return", "Refund DELIVERY", "15.0%", "return returns", "unheardofword"])
def test_articles_are_found_by_their_words(client, data, phrase):
    words = sorted(set(phrase.lower().split()))
    fits = [(-sum(times(one, words)), number(key)) for key, one in data["su_articles"].items()
        if one["published"] and all(times(one, words))]
    answer = ask(client, "search_articles", {"phrase": phrase})
    assert list(answer) == ["type", "total_count", "data", "pages"] and answer["data"]["highlights"] == []
    assert [int(one["id"]) for one in answer["data"]["articles"]] == [ident for _, ident in sorted(fits)]
    assert answer["total_count"] == len(fits)
    assert answer["pages"] == {"type": "pages", "page": 1, "per_page": max(len(fits), 10), "total_pages": 1}
    assert ask(client, "search_articles", {"phrase": phrase, "highlight": False}) == answer
    assert bool(fits) == (phrase != "unheardofword")


def test_articles_by_state_and_help_centre(client, data):
    held = data["su_articles"]
    for args, fits in (({"state": "published"}, lambda one: one["published"]),
                       ({"state": "draft"}, lambda one: not one["published"]),
                       ({"help_center_id": 1}, lambda one: one["published"]),
                       ({"highlight": True}, lambda one: one["published"]),
                       ({"state": "draft", "help_center_id": 1}, lambda one: not one["published"]),
                       ({"state": "published", "phrase": "refund"},
                           lambda one: one["published"] and any(times(one, ["refund"])))):
        answer = ask(client, "search_articles", args)
        expected = [number(key) for key in held if fits(held[key])]
        assert expected and sorted(int(one["id"]) for one in answer["data"]["articles"]) == sorted(expected)
        assert answer["data"]["highlights"] == []


def test_a_draft_is_found_only_when_drafts_are_asked_for(client, data):
    """Without a state the search looks at published articles only, as the vendor's public API does."""
    drafts = {number(key): one for key, one in data["su_articles"].items() if not one["published"]}
    assert drafts
    ident, held = sorted(drafts.items())[0]
    word = max(re.findall(r"[A-Za-z]{5,}", held["title"]), key=len)
    plain = ask(client, "search_articles", {"phrase": word})
    asked = ask(client, "search_articles", {"phrase": word, "state": "draft"})
    assert str(ident) not in [one["id"] for one in plain["data"]["articles"]]
    assert all(one["state"] == "published" for one in plain["data"]["articles"])
    assert str(ident) in [one["id"] for one in asked["data"]["articles"]]
    assert all(one["state"] == "draft" for one in asked["data"]["articles"])
    more = ask(client, "search_articles", {"state": "published"})
    assert more["total_count"] > 10 and more["pages"]["per_page"] == more["total_count"]
    assert len(more["data"]["articles"]) == more["total_count"]


def test_the_found_words_are_marked(client, data):
    answer = ask(client, "search_articles", {"phrase": "Return goods", "highlight": True})
    marks = answer["data"]["highlights"]
    assert marks and [one["article_id"] for one in marks] == [one["id"] for one in answer["data"]["articles"]]
    for one in marks:
        assert list(one) == ["article_id", "highlighted_title", "highlighted_summary"]
        held = data["su_articles"][f"KB-{one['article_id']}"]
        assert "".join(piece["text"] for piece in one["highlighted_title"]) == held["title"]
        for sentence in one["highlighted_summary"]:
            assert "".join(piece["text"] for piece in sentence) in held["text"]
            assert any(piece["type"] == "highlight" for piece in sentence)
        pieces = one["highlighted_title"] + [piece for sentence in one["highlighted_summary"] for piece in sentence]
        for piece in pieces:
            assert piece["text"] and set(piece) == {"type", "text"}
            assert (piece["type"] == "highlight") == (piece["text"].lower() in ("return", "goods"))
            if piece["type"] == "plain":
                assert "return" not in piece["text"].lower() and "goods" not in piece["text"].lower()
        assert sum(piece["type"] == "highlight" for piece in pieces) == sum(times(held, ["return", "goods"]))


@pytest.mark.parametrize("code, args, says", [
    ("parameter_invalid", {}, "at least one"), ("parameter_invalid", {"phrase": " "}, "phrase"),
    ("invalid_help_center_id", {"help_center_id": 2}, "number is 1"),
    ("invalid_help_center_id", {"help_center_id": 0, "phrase": "return"}, "number is 1"),
])
def test_what_search_articles_refuses(client, code, args, says):
    assert says in refused(client, code, "search_articles", args)


# ------------------------------------------------------------------ audiences, teammates, teams
def test_there_are_no_audiences(client):
    assert ask(client, "list_audiences") == {
        "type": "list", "data": [], "total_count": 0, "page": 1, "per_page": 50, "total_pages": 0}
    assert ask(client, "list_audiences", {"page": 3, "per_page": 20}) == {
        "type": "list", "data": [], "total_count": 0, "page": 3, "per_page": 20, "total_pages": 0}


def test_the_teammates_and_the_teams(client, data):
    teams = sorted(data["su_teams"].values(), key=lambda one: number(one["id"]))
    seats = {key: [5000000 + number(one["id"]) for one in teams if key in (one["team_leader_id"], *one["advisers"])]
             for key, person in data["rg_employees"].items() if person["department_id"] == "DEP-21"}
    expected = [{"id": str(number(key)), "name": data["rg_employees"][key]["name"], "email": None,
                 "job_title": data["rg_employees"][key]["title"], "away_mode_enabled": False,
                 "has_inbox_seat": bool(seats[key]), "team_ids": seats[key]} for key in sorted(seats, key=number)]
    assert ask(client, "list_admins") == {"type": "admin.list", "admins": expected, "total_count": 19}
    for text in ("bryony", "LISLE", "an", "nobody of that name", "customer service"):
        fits = [one for one in expected if text.lower() in one["name"].lower()]
        assert ask(client, "list_admins", {"query": text}) == {
            "type": "admin.list", "admins": fits, "total_count": len(fits)}
    assert ask(client, "list_teams") == {"type": "team.list", "total_count": 5, "teams": [
        {"id": str(5000000 + number(one["id"])), "name": one["name"],
         "admin_ids": [number(key) for key in dict.fromkeys([one["team_leader_id"], *one["advisers"]])]}
             for one in teams]}
    refused(client, "parameter_invalid", "list_admins", {"query": ""})


# ------------------------------------------------------------------ the tools that are listed and do not play
def test_operator_is_not_there(client):
    for args in GOOD["send_operator_message"]:
        words = ask(client, "send_operator_message", args)
        assert all(word in words for word in ("Operator", "simulated workspace", "trial", "admin", "add-on"))
    for tool in ("get_operator_response", "get_proposal_details", "apply_proposals", "reject_proposals"):
        assert ask(client, tool, GOOD[tool][0]) == "Operator is not available yet in this workspace."


@pytest.mark.parametrize("args, says", [
    ({}, "none of them"), ({"chat_id": CHAT_ID}, "none of them"),
    ({"message": "x", "answers": {"0": "y"}, "chat_id": CHAT_ID}, "message and answers"),
    ({"answers": {"0": "y"}}, "chat_id"), ({"answers": {"0": "y"}, "chat_id": " "}, "chat_id"),
    ({"approval": {"approval_id": "a", "decision": "approve"}}, "chat_id"),
])
def test_what_send_operator_message_refuses(client, args, says):
    assert says in refused(client, "parameter_invalid", "send_operator_message", args)


def test_the_two_reporting_tools_take_anything_and_refuse(client):
    for tool, args in REPORTING.items():
        for given in ({}, args):
            message = refused(client, "action_forbidden", tool, given)
            assert tool in message and "does not play" in message and "search_conversations" in message
            assert message.index("does not play") < message.index("reporting access")


def test_feedback_gets_a_receipt_that_depends_on_the_words_alone(client):
    receipt = ask(client, "submit_mcp_feedback", FEEDBACK)
    assert list(receipt) == ["status", "id", "note"] and receipt["status"] == "received"
    assert re.fullmatch(r"fb_[0-9a-f]{8}", receipt["id"])
    assert "Nobody will reply" in receipt["note"] and "list of calls" in receipt["note"]
    assert ask(client, "submit_mcp_feedback", dict(reversed(FEEDBACK.items()))) == receipt
    others = [{**FEEDBACK, name: value} for name, value in (
        ("summary", "Another plain sentence."), ("category", "bug"), ("feedback", "Other words here."),
        ("task_context", ""),
        ("source", "user"), ("tool_name", "search"), ("requested_capability", "a filter"))]
    given = {ask(client, "submit_mcp_feedback", one)["id"] for one in others}
    assert len(given | {receipt["id"]}) == 8
    for fine in ("Paging took 123456 calls, far too many.", "It reads well-formed text and 3 < 4 fails."):
        ask(client, "submit_mcp_feedback", {**FEEDBACK, "summary": fine})


@pytest.mark.parametrize("change, says", [
    ({"summary": "See https://example.org for the detail"}, "web address"),
    ({"summary": "See www.somewhere for the detail"}, "web address"),
    ({"summary": "The page on tarnwell.com is wrong"}, "web address"),
    ({"summary": "The answer has <b>bold</b> words"}, "markup"),
    ({"summary": f"The chat {CHAT_ID} is lost"}, "UUID"),
    ({"summary": "The tool list_articles is slow"}, "snake_case"),
    ({"summary": "Conversation 1004101 cannot be read"}, "seven or more digits"),
    ({"summary": "short" + " " * 20}, "15 characters"),
    ({"tool_name": "delete_article"}, "delete_article"), ({"tool_name": ""}, "tool_name"),
])
def test_feedback_that_breaks_a_printed_rule_is_refused(client, change, says):
    assert says in refused(client, "parameter_invalid", "submit_mcp_feedback", {**FEEDBACK, **change})


def test_feedback_outside_the_spec_is_refused(client):
    for change in ({"summary": "Too short"}, {"summary": "x" * 151}, {"feedback": "short"}, {"category": "praise"},
                   {"source": "robot"}, {"task_context": "x" * 1001}, {"requested_capability": "x" * 201}):
        assert next(iter(change)) in misfit(client, "submit_mcp_feedback", {**FEEDBACK, **change})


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


async def _session(streams, args):
    async with ClientSession(streams[0], streams[1]) as session:
        started = await session.initialize()
        return started, (await session.list_tools()).tools, await session.call_tool("search", args)


async def _over_http(url, args):
    async with httpx.AsyncClient(headers={"X-API-Key": KEY}) as http:
        async with streamable_http_client(url, http_client=http) as streams:
            return await _session(streams, args)


async def _over_sse(url, args):
    async with sse_client(url, headers={"X-API-Key": KEY}) as streams:
        return await _session(streams, args)


@pytest.mark.parametrize("over, path", [(_over_http, "mcp"), (_over_sse, "sse")])
def test_a_real_client_lists_the_tools_and_runs_a_search(live, data, over, path):
    started, tools, answer = asyncio.run(asyncio.wait_for(over(f"{live}{BASE}/{path}?user=EMP-3385", {
        "query": "object_type:conversations source_type:email limit:3"}), 60))  # a stuck client fails, never hangs
    assert started.server_info.name == SERVER["server_info"]["name"]
    assert [tool.name for tool in tools] == SERVER["tools"] and len(tools) == 26
    assert answer.is_error is False
    assert [one["id"] for one in json.loads(answer.content[0].text)["results"]] == [
        f"conversation_{row['id']}" for row in talks(data) if row["source"] == "email"][:3]
