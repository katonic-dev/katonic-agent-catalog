"""The API face of a named door, on two made-up doors: repeated writes, reads that wait for nobody and write nothing, and
the service on a real server."""

import json
import re
import socket
import threading
import time
from urllib.parse import urlsplit

import httpx
import pytest
import uvicorn
from fastapi.testclient import TestClient

import named_guard
from company_demo.named import NamedDoor, install_door, reads_only
from company_demo.named.routes import RouteCall
from conftest import H, KEY, create_app, free_port, make_env
from named_doors_made_up import (  # noqa: F401  (app, store and client are fixtures)
    BOXES, OTHER_SELLER, ROUTES_A, SELLER, SPEC_A, THINGS, accepts_a, app, client, door_a, door_b, last, post,
    refusal_a, refused, rpc, sales_of, state, store, tool, with_a_tool, with_doors
)

# ------------------------------------------------------------ a repeated write

def test_a_repeated_write_gets_the_first_answer_and_writes_nothing(client, store):
    key = {**H, "Idempotency-Key": "k-1"}
    first = client.post(THINGS, headers=key, json={"thing": {"name": "Once Ltd", "town": "Tallowby"}})
    assert first.status_code == 201 and first.headers["x-idempotency-lookup"] == "miss"
    after = state(store)
    again = post(client, THINGS, b'{"thing": {"town": "Tallowby",  "name": "Once Ltd"}}', headers=key)
    assert again.status_code == 201 and again.content == first.content
    assert again.headers["x-idempotency-lookup"] == "hit"
    assert state(store) == after
    assert last(store)["repeated"] is True and last(store)["outcome"] == "answered"
    assert store.calls[-2]["outcome"] == "applied" and "repeated" not in store.calls[-2]

    refused(client.post(THINGS, headers=key, json={"thing": {"name": "Twice Ltd"}}), 409, "repeated_key",
            "The key in Idempotency-Key was sent before with another request. Send a new key for a new request.")
    assert state(store) == after
    other = client.post(THINGS, headers={**key, "X-Demo-User": OTHER_SELLER}, json={"thing": {"name": "Twice Ltd"}})
    assert other.status_code == 201  # another user's key is another key
    named = client.post(THINGS, headers={**key, "X-Demo-User": SELLER}, json={"thing": {"name": "Once Ltd", "town": "Tallowby"}})
    assert named.content == first.content  # the default user, named


def test_an_empty_key_is_no_key(client, store):
    empty = {**H, "Idempotency-Key": ""}
    made = [client.post(THINGS, headers=empty, json={"thing": {"name": name}}) for name in ("One", "One", "Two")]
    assert [reply.status_code for reply in made] == [201, 201, 201]
    assert len({reply.json()["thing"]["id"] for reply in made}) == 3
    assert all("x-idempotency-lookup" not in reply.headers for reply in made)
    assert [(c["outcome"], c.get("repeated")) for c in store.calls] == [("applied", None)] * 3


def test_past_the_number_of_keys_that_are_kept_the_oldest_is_forgotten(client, store, monkeypatch):
    monkeypatch.setattr("company_demo.named.routes.KEYS_KEPT", 2)

    def send(key):
        reply = client.post(THINGS, headers={**H, "Idempotency-Key": key}, json={"thing": {"name": "N"}})
        return reply.headers["x-idempotency-lookup"]

    assert [send(key) for key in ("k0", "k1", "k1", "k2", "k0")] == ["miss", "miss", "hit", "miss", "miss"]


def test_a_repeated_key_is_refused_with_the_header_it_came_in(client):
    key = {**H, "Idempotency-Key": "k-3"}
    client.post(THINGS, headers=key, json={"thing": {"name": "One"}})
    body = refused(client.post(THINGS, headers=key, json={"thing": {"name": "Two"}}), 409, "repeated_key")
    assert (body["about"], body["place"], body["more"]) == ("Idempotency-Key", "header", {"value": "k-3"})


def test_a_refused_write_keeps_nothing_and_a_reset_forgets_the_keys(client, store):
    key = {**H, "Idempotency-Key": "k-2"}
    assert client.post(THINGS, headers=key, json={"thing": {"name": "Not allowed"}}).status_code == 422
    made = client.post(THINGS, headers=key, json={"thing": {"name": "Allowed"}})
    assert made.status_code == 201
    for reset in ("/admin/reset/sales", "/admin/reset"):
        assert client.post(reset, headers=H).status_code == 200
        new = client.post(THINGS, headers=key, json={"thing": {"name": f"After {reset}"}})
        assert new.status_code == 201 and new.headers["x-idempotency-lookup"] == "miss"
    client.post("/admin/reset/support", headers=H)
    refused(client.post(THINGS, headers=key, json={"thing": {"name": "Else"}}), 409, "repeated_key")
    assert "k-2" not in json.dumps(store.calls) and "k-2" not in json.dumps(store.data, default=str)


def test_a_door_without_a_repeated_write_does_not_know_the_header(client):
    for _ in range(2):
        reply = client.patch(f"{BOXES}/ACC-1201", headers={**H, "Idempotency-Key": "k"}, json={"properties": {"name": "N"}})
        assert reply.status_code == 200 and "x-idempotency-lookup" not in reply.headers


# ------------------------------------------------------------ reads wait for nobody and are not followed by the pass

@pytest.mark.parametrize("path, method, body, reads", [
    ("/sales/alphadesk/rest/api/v3/things/count", "POST", b"{}", True),
    ("/sales/alphadesk/rest-read/api/v3/things/count", "POST", b"not json", True),
    ("/sales/alphadesk/rest/api/v3/things", "POST", b"{}", False),
    ("/sales/alphadesk/rest-read/api/v3/things", "POST", b"{}", False),
    ("/sales/alphadesk/rest/api/v3/things%2Fcount", "POST", b"{}", False),
    ("/sales/alphadesk/rest/nowhere", "POST", b"{}", False),
    ("/sales/alphadesk/mcp", "POST", json.dumps(rpc("say_hello")).encode(), True),
    ("/sales/alphadesk", "POST", json.dumps(rpc("say_hello")).encode(), True),
    ("/sales/alphadesk/mcp/sse", "POST", json.dumps(rpc("say_hello")).encode(), True),
    ("/sales/alphadesk/messages", "POST", json.dumps(rpc("say_hello")).encode(), True),
    ("/sales/alphadesk/other", "POST", json.dumps(rpc("say_hello")).encode(), False),
    ("/sales/alphadesk/mcp", "DELETE", b"", False),
    ("/sales/alphadesk/mcp", "POST", b"not json", False),
    ("/sales/alphadesk/mcp", "POST", b"[]", False),
    ("/sales/alphadesk/mcp", "POST", b"[" * 100000, False),
    ("/sales/alphadesk/mcp", "POST", json.dumps([{"jsonrpc": "2.0", "method": "notifications/initialized"},
                                                 {"id": 1, "method": "ping"}, {"id": 2, "method": "tools/list"},
                                                 {"id": 3, "method": "initialize"}]).encode(), True),
    ("/sales/alphadesk/mcp", "POST", json.dumps({"id": 1, "method": "resources/list"}).encode(), False),
    ("/sales/salesforce/mcp", "POST", json.dumps(rpc("soqlQuery")).encode(), True),
    ("/sales/salesforce/mcp", "POST", json.dumps(rpc("createSobjectRecord")).encode(), False),
    ("/sales/salesforce/mcp", "POST", json.dumps([rpc("soqlQuery"), rpc("createSobjectRecord")]).encode(), False),
    ("/sales/mcp", "POST", json.dumps(rpc("soqlQuery")).encode(), False),
    ("/admin/reset", "POST", b"", False),
    ("/support/sales/salesforce/mcp", "POST", json.dumps(rpc("soqlQuery")).encode(), False),
    ("", "POST", b"", False),
])
def test_what_certainly_reads(app, path, method, body, reads):
    assert reads_only(path, method, body) is reads


def test_only_a_request_that_may_write_is_followed_by_the_pass(client, store, monkeypatch):
    passes = []
    real = store.note_writes
    monkeypatch.setattr(store, "note_writes", lambda system: (passes.append(system), real(system)))
    client.post(f"{THINGS}/count", headers=H, json={})
    client.post("/sales/alphadesk/mcp", headers=H, json=rpc("say_hello"))
    assert passes == []
    client.post(THINGS, headers=H, json={"thing": {"name": "New"}})
    assert passes == ["sales"]


def test_every_tool_and_route_that_reads_answers_and_writes_nothing(client, store):
    """Of the two made-up doors. The guard (named_guard.py) looks at the real ones, in every test of their own files."""
    before, answered = state(store), set()
    values = {"version": "v3", "thing_id": "ACC-1201", "number": "35", "box_id": "ACC-1201", "kind": "x", "part": "schema",
              "name": "y"}
    here = [door_a(), door_b()]
    for door in here:
        for name in door.tools:
            reply = client.post(f"/sales/{door.key}/mcp", headers=H, json=rpc(name)).json()
            if door.effect(name) == "read" and not reply["result"].get("isError"):
                answered.add((door.key, name))
            assert state(store) == before, (door.key, name)
        for ident, record in door.api["routes"].items():
            if record["effect"] == "read":
                path = re.sub(r"\{([a-z_]+)\}", lambda found: values[found.group(1)], record["path"])
                query = {"term": "Pell"} if ident == "SearchThings" else {}
                reply = client.request(record["method"], f"/sales/{door.key}/rest/{path}", headers=H, params=query)
                if reply.status_code == 200 and last(store)["operation"] == ident:
                    answered.add((door.key, ident))
                assert state(store) == before, (door.key, ident)
    marked = {(door.key, name) for door in here for records in (door.tools, door.api["routes"]) for name, record in records.items()
              if record["effect"] == "read"}
    assert marked - answered == {("alphadesk", "Boom")}  # the route whose code always fails


WRITES = {
    "the records": lambda store: store.data["sl_accounts"]["ACC-1201"].update(name="Changed by a read"),
    "the counters": lambda store: store.counters.update({"by-a-read": 1}),
    "the simulated arrivals": lambda store: store.simulated.update({"by-a-read": 1}),
    "the events": lambda store: store.events.append({"kind": "by-a-read"}),
    "the subscriptions": lambda store: store.subscriptions.append({"subscription_id": "by-a-read"}),
}


@pytest.mark.skipif(not named_guard.ALLOWED, reason="the guard is switched off")
@pytest.mark.parametrize("what", list(WRITES))
@pytest.mark.parametrize("through", ["route", "tool", "a route that a tool that changes asks"])
def test_the_guard_finds_a_reading_handler_that_changes_something(what, through):
    """Without this the guard could be blind and every test under it would still pass."""
    def writes(call):
        WRITES[what](call.store)
        return {}

    spec = with_a_tool(SPEC_A)
    spec["servers"][0]["tools"] = ["say_hello", "asks"]
    spec["tools"]["asks"] = tool("change", inputSchema={"type": "object", "properties": {}})
    door = NamedDoor(spec, {"say_hello": writes if through == "tool" else lambda call: "hello",
                            "asks": lambda call: call.ask("Chat").body},
                     routes={**ROUTES_A, "Chat": writes}, refusal=refusal_a, accepts=accepts_a)
    app = create_app(make_env())
    install_door(sales_of(app), app.state.ctx, door)
    client = TestClient(app)
    if through == "route":
        client.get("/sales/alphadesk/rest/api/v3/chat", headers=H)
    else:
        client.post("/sales/alphadesk/mcp", headers=H, json=rpc("say_hello" if through == "tool" else "asks"))
    name = "say_hello" if through == "tool" else "Chat"
    assert named_guard.taken() == [f"{name} of the door alphadesk is marked as reading and changed {what}."]
    client.post(THINGS, headers=H, json={"thing": {"name": "A change"}})
    assert named_guard.taken() == []  # a route that changes may change


def test_a_tool_that_changes_still_goes_through_the_gate_and_is_put_down_to_its_system(client, store):
    made = rpc("createSobjectRecord", {"sobject-name": "Account", "body": {"Name": "Gate Test Ltd"}}, 2)
    client.post("/sales/salesforce/mcp", headers=H, json=made)
    assert list(client.get("/admin/changes", headers=H).json()["changed_by"]) == ["sales"]


def test_a_read_a_change_and_a_read_in_one_request_leave_the_change_with_its_system(client, store):
    made = rpc("createSobjectRecord", {"sobject-name": "Account", "body": {"Name": "Gate Test Ltd"}}, 2)
    reply = client.post("/sales/salesforce/mcp", headers=H, json=[rpc("getUserInfo", mid=1), made, rpc("getUserInfo", mid=3)])
    assert [r["id"] for r in reply.json()] == [1, 2, 3]
    assert list(client.get("/admin/changes", headers=H).json()["changed_by"]) == ["sales"]
    assert "sl_accounts" in client.post("/admin/reset/sales", headers=H).json()["put_back"]


# ------------------------------------------------------------ on a real server

@pytest.fixture(scope="module")
def live():
    app = with_doors(create_app(make_env()))
    port = free_port()
    server_ = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server_.run, daemon=True)
    thread.start()
    for _ in range(200):
        if server_.started:
            break
        time.sleep(0.05)
    assert server_.started, "the local server did not start within 10 seconds"
    yield f"http://127.0.0.1:{port}", app.state.ctx.store
    server_.should_exit = True
    thread.join(5)


def test_the_number_a_route_is_handed_is_the_number_of_its_entry_with_many_reads_at_once(live):
    base, store = live
    failed = []

    def read(place):
        try:
            with httpx.Client(base_url=base, headers=H, timeout=60) as http:
                for turn in range(6):
                    number = http.get(f"{THINGS}?limit={place * 100 + turn + 1}").json()["asked"]["call"]
                    http.get("/sales/accounts")  # answered in another thread of the service, and listed as well
                    http.post("/sales/alphadesk/mcp", json=rpc("say_hello"))
                    entry = next(c for c in list(store.calls) if c["n"] == int(number))
                    assert entry["operation"] == "ListThings" and entry["request_id"] == number
        except Exception as problem:
            failed.append(repr(problem))

    threads = [threading.Thread(target=read, args=(place,)) for place in range(6)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(120)
    assert failed == []
    numbers = [c["n"] for c in store.calls]
    assert numbers == list(range(1, len(numbers) + 1)) and len(numbers) == 108
    assert len({c["request_id"] for c in store.calls if "request_id" in c}) == 36


def test_a_read_and_a_change_do_not_wait_behind_an_unfinished_post(live):
    """That a read does not wait behind a writer who has the turn is tried in test_write_gate_doors.py."""
    base, _ = live
    where = urlsplit(base)
    held = socket.create_connection((where.hostname, where.port), timeout=5)
    held.sendall(f"POST {THINGS} HTTP/1.1\r\nHost: x\r\nX-API-Key: {KEY}\r\nContent-Length: 50\r\n\r\n{{".encode())
    try:
        with httpx.Client(base_url=base, headers=H, timeout=20) as http:
            assert http.post(f"{THINGS}/count", json={}).status_code == 200
            assert http.put(f"{THINGS}/ACC-1201", json={"name": "Not held"}).status_code == 200
    finally:
        held.close()


def test_a_head_and_an_encoded_slash_over_a_real_connection(live):
    base, store = live
    with httpx.Client(base_url=base, headers=H, timeout=20) as http:
        head = http.head(f"{THINGS}/ACC-1201")
        assert head.status_code == 200 and int(head.headers["content-length"]) > 0
        assert http.get(f"{THINGS}/a%2Fb").json()["error"] == "RecordNotFound"
        assert store.calls[-1]["path"] == "/rest/api/v3/things/a%2Fb"
        assert http.get(f"{THINGS}/ACC-1201").json()["url"] == f"{base}{THINGS}/ACC-1201.json"


def test_a_route_that_reads_cannot_ask_one_that_changes(app, store):
    door = door_a()
    call = RouteCall(ctx=app.state.ctx, door=door, route="ShowThing", record=door.api["routes"]["ShowThing"])
    with pytest.raises(RuntimeError) as stopped:
        call.ask("DeleteThing", path={"thing_id": "ACC-1201"})
    assert "ShowThing reads and asked DeleteThing, which changes." in str(stopped.value)
    assert "ACC-1201" in store.data["sl_accounts"]
