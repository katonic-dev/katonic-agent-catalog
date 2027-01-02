"""The chats and the two figures of the voice channel at the Zendesk door."""

import json

import pytest
from fastapi.testclient import TestClient

import named_zendesk_second_help as help_
from company_demo.named import load_spec
from conftest import H, KEY, create_app, make_env
from named_zendesk_second import AGENT, READ, basic, get, last, tool

SPEC = load_spec("zendesk")["api"]["routes"]
NOT_FOUND = {"error": "RecordNotFound", "description": "Not found"}
SAYS = "Only an administrator may do this. EMP-3384 is an agent; EMP-3043 is the administrator."
FORBIDDEN = {"error": "Forbidden", "description": SAYS}
AS_AGENT = {**H, "X-Demo-User": AGENT}
CHATS, OVERVIEW, QUEUE = "/chat/chats", "/channels/voice/stats/account_overview", "/channels/voice/stats/current_queue_activity"
CARD = "4111 1111 1111 1111"
MASKED = "[card number ending 1111]"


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


def body(reply, status=200):
    assert reply.status_code == status, reply.text
    assert reply.headers["x-demo-data"] == "simulated"
    return reply.json()


def bad(name, value, sentence):
    return {"error": f"Invalid {name} parameter: {value}", "description": sentence}


def lines(*spoken):
    return [{"at_second": at, "speaker": who, "text": "Yes."} for at, who in spoken]


# ------------------------------------------------------------------ chats
def test_the_22_chats_the_newest_first_and_each_alone(client, store):
    keys = help_.newest_chats(store.data)
    rows = [help_.chat(store.data, key) for key in keys]
    assert body(get(client, CHATS)) == {"chats": rows, "count": 22, "next_url": None, "prev_url": None}
    assert keys[:5] == ["CHT-4405", "CHT-4404", "CHT-4403", "CHT-4402", "CHT-4401"]
    assert keys.index("CHT-4420") + 1 == keys.index("CHT-4411")  # both began at one time
    for row in rows:
        assert set(row) == help_.CHAT_KEYS and set(row["session"]) == help_.SESSION_KEYS
        assert all(set(line) == help_.LINE_KEYS for line in row["history"])
        assert body(get(client, f"{CHATS}/{row['id']}")) == row == body(get(client, f"{CHATS}/{row['id']}.json"))


def test_one_chat_written_out(client):
    held = body(get(client, f"{CHATS}/CHT-4405"))
    assert (held["timestamp"], held["duration"], held["zendesk_ticket_id"]) == ("2026-11-28T15:00:00Z", 300, None)
    assert held["tags"] == ["asked-not-to-keep"] and held["count"] == {"agent": 2, "visitor": 1, "total": 3}
    assert held["response_time"] == {"first": 40, "avg": 40, "max": 40} and held["started_by"] is None
    assert held["agent_ids"] == ["2003384"] and held["visitor"]["id"] == "1002628"
    name = held["visitor"]["name"]
    assert held["history"][1] == {
        "type": "chat.msg", "timestamp": "2026-11-28T15:00:20Z", "channel": "#CHT-4405", "name": name, "nick": "visitor:1002628",
        "msg": "Before we start, please do not keep this chat.", "options": ""}
    assert held["history"][2]["nick"] == "agent:2003384" and held["history"][2]["timestamp"] == "2026-11-28T15:01:00Z"


def test_the_four_chats_with_a_ticket_and_the_ids_that_lead_somewhere(client):
    rows = body(get(client, CHATS))["chats"]
    assert {row["id"]: row["zendesk_ticket_id"] for row in rows if row["zendesk_ticket_id"]} == {
        "CHT-4401": 4191, "CHT-4402": 4192, "CHT-4403": 4193, "CHT-4404": 4194}
    for kind, idents in (("users", {row["visitor"]["id"] for row in rows} | {row["agent_ids"][0] for row in rows}),
                         ("tickets", {4191, 4192, 4193, 4194})):
        assert all(get(client, f"/{kind}/{ident}").status_code == 200 for ident in idents)
    assert [row["id"] for row in rows if row["tags"]] == ["CHT-4405"]


def test_what_of_a_chat_does_not_travel(client, store):
    text = get(client, CHATS).text
    flag = next(iter(store.data["su_vulnerability_flags"].values()))
    for word in (flag["id"], flag["note"], *flag["indicators"], "wrap_up", "topic_id", "articles_sent", "customer_id",
                 "identity checked", "demo_data", "phone_ending"):
        assert word not in text, word


@pytest.mark.parametrize("spoken, expected", [
    (((5, "adviser"), (20, "caller"), (30, "caller"), (45, "adviser"), (50, "adviser"), (60, "caller"), (70, "adviser")),
     (25, 18, 25)),  # 25 and 10: 17.5 is 18
    (((0, "caller"), (7, "adviser"), (9, "caller")), (7, 7, 7)),  # nobody answered the last line
    (((1, "caller"), (2, "adviser"), (3, "caller"), (4, "adviser"), (5, "caller"), (9, "adviser")), (1, 2, 4)),
    (((5, "adviser"), (9, "caller")), (None, None, None)), ((), (None, None, None))])
def test_how_long_a_customer_waited(client, store, spoken, expected):
    store.data["su_chats"]["CHT-4401"]["lines"] = lines(*spoken)
    held = body(get(client, f"{CHATS}/CHT-4401"))
    assert held["response_time"] == dict(zip(("first", "avg", "max"), expected))
    assert held == help_.chat(store.data, "CHT-4401")


def test_a_card_number_is_cut_and_a_missing_address_is_an_empty_text(client, store):
    held = store.data["su_chats"]["CHT-4401"]
    held["lines"][1]["text"] = f"My card is {CARD}."
    store.data["su_contacts"][held["contact_id"]]["email"] = None
    reply = get(client, f"{CHATS}/CHT-4401")
    assert CARD not in reply.text + get(client, CHATS).text
    assert body(reply)["history"][1]["msg"] == f"My card is {MASKED}." and reply.json()["visitor"]["email"] == ""


def test_a_speaker_the_door_does_not_know_is_a_fault_and_no_missing_line(client, store):
    store.data["su_chats"]["CHT-4401"]["lines"][0]["speaker"] = "robot"
    assert body(get(client, f"{CHATS}/CHT-4401"), 500) == {
        "error": {"title": "Internal error", "message": "The door failed on this call."}}


def test_the_chats_that_were_asked_for_by_id(client, store):
    held = body(get(client, CHATS, ids="CHT-4402,CHT-9999,CHT-4401,cht-4403,CHT-4402"))
    assert held == {"docs": {key: help_.chat(store.data, key) for key in ("CHT-4402", "CHT-4401")}, "count": 2}
    assert list(held["docs"]) == ["CHT-4402", "CHT-4401"]
    assert body(get(client, CHATS, ids="4401")) == {"docs": {}, "count": 0}
    fifty = ",".join(["CHT-4401"] * 50)
    assert body(get(client, CHATS, ids=fifty))["count"] == 1
    for value, says in ((f"{fifty},CHT-4401", "Parameter ids holds more than 50 items."),
                        ("", "Parameter ids holds fewer than 1 items.")):
        reply = body(get(client, CHATS, ids=value), 400)
        assert reply["description"] == says and reply["error"].startswith("Invalid ids parameter: ")


def test_a_chat_that_is_not_there(client, store):
    for given in ("CHT-9999", "cht-4401", "4401", "TKT-4191"):
        assert body(get(client, f"{CHATS}/{given}"), 404) == NOT_FOUND
        assert last(store)["reason"] == f"There is no chat with the id {given}."


def test_the_chats_are_the_administrator_s(client, store):
    for path in (CHATS, f"{CHATS}?ids=CHT-4401", f"{CHATS}/CHT-4401", f"{CHATS}/CHT-9999"):  # also one that is not there
        assert body(get(client, path, headers=AS_AGENT), 403) == FORBIDDEN and last(store)["reason"] == SAYS
    for name, args in (("list_chats", {}), ("get_chat", {"chat_id": "CHT-4401"})):
        assert tool(client, f"C_zendesk-public-api_{name}", args, f"/support/zendesk/mcp?user={AGENT}") == (True, FORBIDDEN)


def test_the_chat_routes_take_no_basic(client):
    bearer = {"Authorization": f"Bearer {KEY}"}
    for path in (CHATS, f"{CHATS}/CHT-4401"):
        assert body(get(client, path, headers=bearer)) == body(get(client, path))  # H sends X-API-Key
        assert body(get(client, path, headers=basic("EMP-3043/token")), 401) == {"error": "Couldn't authenticate you"}
    assert body(get(client, OVERVIEW, headers=basic("EMP-3043/token"))) == body(get(client, OVERVIEW))
    assert [name for name, route in SPEC.items() if route.get("credential")] == ["ListChats", "ShowChat"]


def test_a_page_of_chats_is_not_printed_by_the_reference(client, store):
    assert body(get(client, f"{CHATS}?limit=5"))["count"] == 22 and last(store)["ignored"] == ["limit"]


# ------------------------------------------------------------------ the voice channel
def test_the_calls_of_the_company_s_date(client, store):
    held = body(get(client, OVERVIEW))
    assert held == {"account_overview": help_.overview(store.data, "2026-11-30")}
    figures = {name: value for name, value in held["account_overview"].items() if value is not None}
    assert figures == {"total_calls": 5, "total_inbound_calls": 5, "total_outbound_calls": 0, "total_call_duration": 2335,
                       "average_call_duration": 467, "total_hold_time": 0, "average_hold_time": 0}
    assert len(held["account_overview"]) == 22


def test_calls_on_hold_and_a_mean_that_is_rounded(client, store):
    calls = store.data["su_calls"]
    for key in ("CALL-4311", "CALL-4312"):  # on hold for 180 and for 260 seconds
        length = calls[key]["ended_at"][10:]
        calls[key] |= {"started_at": "2026-11-30" + calls[key]["started_at"][10:], "ended_at": "2026-11-30" + length}
    held = body(get(client, OVERVIEW))["account_overview"]
    assert held == help_.overview(store.data, "2026-11-30")
    assert (held["total_calls"], held["total_call_duration"], held["average_call_duration"]) == (7, 3655, 522)
    assert (held["total_hold_time"], held["average_hold_time"]) == (440, 63)
    calls["CALL-4312"]["events"].pop()  # a hold that nothing ends: to the end of the call, 720 less 120
    assert body(get(client, OVERVIEW))["account_overview"]["total_hold_time"] == 780


def test_a_date_without_a_call(client, store):
    for key in [key for key, one in store.data["su_calls"].items() if one["started_at"].startswith("2026-11-30")]:
        del store.data["su_calls"][key]
    held = body(get(client, OVERVIEW))["account_overview"]
    assert held == help_.overview(store.data, "2026-11-30") and held["average_call_duration"] == held["total_calls"] == 0


def test_nobody_is_calling_a_simulated_line(client):
    assert body(get(client, QUEUE)) == {"current_queue_activity": {
        "agents_online": 0, "ai_agent_calls": 0, "average_wait_time": 0, "callbacks_waiting": 0, "calls_waiting": 0,
        "embeddable_callbacks_waiting": 0, "longest_wait_time": 0}}


@pytest.mark.parametrize("path", [OVERVIEW, QUEUE])
def test_the_figures_of_one_number_are_not_served(client, store, path):
    says = "This door does not serve the parameter phone_number_ids: the company records no phone numbers."
    for value in ("1", "1,2", ""):
        reply = body(get(client, path, phone_number_ids=value), 400)
        assert reply["description"] == says and last(store)["reason"] == says
    assert body(get(client, path, phone_number_ids="1"), 400) == bad("phone_number_ids", "1", says)
    assert body(get(client, path, headers=AS_AGENT)) == body(get(client, path)) == body(get(client, f"{path}.json"))
    assert body(client.get(f"{READ}{path}", headers=H)) == body(get(client, path))


# ------------------------------------------------------------------ tools
@pytest.mark.parametrize("name, args, path, status", [
    ("list_chats", {}, CHATS, 200), ("list_chats", {"ids": ["CHT-4402", "CHT-1"]}, f"{CHATS}?ids=CHT-4402,CHT-1", 200),
    ("get_chat", {"chat_id": "CHT-4401"}, f"{CHATS}/CHT-4401", 200), ("get_chat", {"chat_id": "x"}, f"{CHATS}/x", 404),
    ("get_talk_account_overview", {}, OVERVIEW, 200), ("get_talk_current_queue_activity", {}, QUEUE, 200)])
def test_a_tool_answers_as_its_route(client, name, args, path, status):
    assert tool(client, f"C_zendesk-public-api_{name}", args) == (status != 200, body(get(client, path), status))


def test_a_number_of_a_line_is_no_argument_of_a_tool(client):
    refused, says = tool(client, "C_zendesk-public-api_get_talk_account_overview", {"phone_number_ids": "1"})
    assert refused and "phone_number_ids" in (says if isinstance(says, str) else json.dumps(says))
