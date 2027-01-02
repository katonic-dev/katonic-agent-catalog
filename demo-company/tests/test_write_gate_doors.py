"""What the turn-taking of requests that may write (app.py, WriteNotes) does beyond test_write_gate.py: the limit on a body,
the calls to a named door that only read and wait for nobody, and the named doors under a caller who does not finish.

The slow callers here are plain sockets that send a part of what they announce and then wait.
"""

import asyncio
import json
import socket
import threading
import time
from urllib.parse import urlsplit

import httpx
import pytest
import uvicorn
from fastapi.testclient import TestClient

from company_demo import app as service
from company_demo import named
from company_demo.app import WriteNotes
from conftest import H, KEY, create_app, free_port, make_env
from named_doors_made_up import THINGS, basic, with_doors

WITHIN = 2.0  # the most seconds that a stalled caller may add to the answer of another
MB = 1024 * 1024
KEY_LINE = f"X-API-Key: {KEY}\r\n"
RPC = {"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}}
SALESFORCE = "/sales/salesforce/mcp"
RECORD = "/sales/opportunities/OPP-2001/approval/record"  # a plain route that takes a body
SUBSCRIBE = "/admin/subscriptions"


def waiting(app):
    """Adds a route that changes nothing, keeps its turn until it is told to go on, and leaves the service free meanwhile."""
    app.state.has_turn, app.state.go_on = threading.Event(), threading.Event()

    def wait():  # not async: it waits in a thread of its own
        app.state.has_turn.set()
        return {"went_on": app.state.go_on.wait(30)}

    app.add_api_route("/admin/wait", wait, methods=["POST"])


@pytest.fixture(scope="module")
def served():
    app = with_doors(create_app(make_env()))
    waiting(app)
    port = free_port()
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    for _ in range(200):
        if server.started:
            break
        time.sleep(0.05)
    assert server.started, "the local server did not start within 10 seconds"
    yield f"http://127.0.0.1:{port}", app
    server.should_exit = True
    thread.join(5)


@pytest.fixture()
def http(served):
    with httpx.Client(base_url=served[0], headers=H, timeout=30) as client:
        client.post("/admin/reset")
        yield client


def open_post(base: str, path: str, key_line: str, sent: bytes, announced: int) -> socket.socket:
    """A POST that announces a body and sends only a part of it."""
    where = urlsplit(base)
    held = socket.create_connection((where.hostname, where.port), timeout=5)
    held.sendall((f"POST {path} HTTP/1.1\r\nHost: {where.netloc}\r\n{key_line}Content-Type: application/json\r\n"
                  f"Content-Length: {announced}\r\n\r\n").encode("ascii") + sent)
    time.sleep(0.3)  # the server has the head of the request and waits for the rest
    return held


def has_no_answer(held: socket.socket) -> bool:
    held.settimeout(0.3)
    try:
        return held.recv(100) is None
    except (TimeoutError, socket.timeout):
        return True


def taken(send) -> float:
    """How long a request takes that must be answered with 200."""
    started = time.monotonic()
    answer = send()
    assert answer.status_code == 200, answer.text
    return time.monotonic() - started


STALLED = {  # the other callers, on an admin route, a plain route and a plain MCP address, are in test_write_gate.py
    "a plain route with a wrong key": (RECORD, "X-API-Key: wrong\r\n"),
    "a named door with the right key": (SALESFORCE, KEY_LINE),
}


@pytest.mark.parametrize("path, key_line", list(STALLED.values()), ids=list(STALLED))
def test_an_unfinished_post_holds_up_nobody(served, http, path, key_line):
    base, store = served[0], served[1].state.ctx.store
    subscriptions = list(store.subscriptions)
    others = (lambda: http.post("/sales/mcp", json=RPC), lambda: http.post(SALESFORCE, json=RPC),
              lambda: http.post("/admin/reset/sales"), lambda: http.post("/admin/mark"))
    alone = [taken(send) for send in others]  # on a busy machine an answer is slow with nobody in the way
    held = open_post(base, path, key_line, b'{"event_kind": "*", ', 400)
    try:
        for send, before in zip(others, alone):
            assert taken(send) < WITHIN + before
        assert has_no_answer(held)
    finally:
        held.close()
    time.sleep(0.2)
    assert store.subscriptions == subscriptions
    assert http.get("/admin/changes").json()["changed"] is False
    assert http.post("/sales/mcp", json=RPC).status_code == 200  # the one who left holds nothing either


def test_the_path_that_a_stalled_caller_uses_is_a_plain_route_that_takes_a_body(served, http):
    """Without this the case above could pass on an address that reads no body."""
    document = http.get("/sales/openapi.json").json()
    posts = [path for path, item in document["paths"].items() if "requestBody" in item.get("post", {})]
    assert "/opportunities/{opportunity_id}/approval/record" in posts, posts


def test_a_complete_post_still_writes_and_is_put_down_to_its_system(served, http):
    answer = http.post(SALESFORCE, json={"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {
        "name": "createSobjectRecord", "arguments": {"sobject-name": "Account", "body": {
            "Name": "Gate Test Ltd"}}}}).json()["result"]
    assert not answer.get("isError"), answer
    changes = http.get("/admin/changes").json()
    assert changes["changed"] is True and list(changes["changed_by"]) == ["sales"]
    assert http.post("/admin/reset/sales").json()["put_back"] == changes["changed_by"]["sales"]
    assert http.get("/admin/changes").json()["changed"] is False

    arrived = http.post("/admin/simulate/ticket-opened")  # a POST without a body, for another system
    assert arrived.status_code == 200, arrived.text
    assert list(http.get("/admin/changes").json()["changed_by"]) == ["support"]


def test_a_body_over_16_mb_is_refused_in_the_words_of_the_service(served, http):
    for path in ("/sales/mcp", SALESFORCE, SUBSCRIBE, "/sales/mcp?x=1"):
        answer = http.post(path, content=b"x" * (17 * MB), headers={"Content-Type": "application/json"})
        assert answer.status_code == 413, path
        assert answer.headers["x-demo-data"] == "simulated"
        assert answer.json() == {"demo_data": True, "detail": "The body is over 16 MB. Send a smaller one. Nothing was "
                                                              "read, saved or changed."}
    assert http.get("/admin/calls").json()["count"] == 0


def test_a_body_of_just_16_mb_goes_on_to_the_application(served, http):
    text = json.dumps(RPC).encode()
    answer = http.post("/sales/mcp", content=text + b" " * (16 * MB - len(text)),
                       headers={"Content-Type": "application/json"})
    assert answer.status_code == 200 and answer.json()["result"]["tools"]
    over = http.post("/sales/mcp", content=text + b" " * (16 * MB - len(text) + 1),
                     headers={"Content-Type": "application/json"})
    assert over.status_code == 413


def test_a_body_sent_in_pieces_without_its_length_arrives_whole(served, http):
    text = json.dumps(RPC).encode()

    def pieces():
        for start in range(0, len(text), 7):
            yield text[start:start + 7]

    answer = http.post("/sales/mcp", content=pieces(), headers={"Content-Type": "application/json"})
    assert answer.status_code == 200 and answer.json()["result"]["tools"]


# ------------------------------------------------------------ a call that only reads takes no turn

def rpc(name, **arguments):
    return {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": arguments}}


SOQL = rpc("soqlQuery", query="SELECT Id FROM Account LIMIT 1")
READS = {
    "a tool of a real door": lambda http: http.post(SALESFORCE, json=SOQL),
    "a route of a made-up door that reads by POST": lambda http: http.post(f"{THINGS}/count", json={}),
    "the same route with the key in Basic": lambda http: httpx.post(
        f"{http.base_url}{THINGS}/count".replace("//sales", "/sales"), json={}, headers=basic("/token"), timeout=30),
    "a GET": lambda http: http.get(f"{THINGS}/ACC-1201"),
}


def test_a_read_is_answered_while_a_writer_has_the_turn(served, http):
    app = served[1]
    app.state.has_turn.clear()
    app.state.go_on.clear()
    done = {}

    def send(name, ask):
        with httpx.Client(base_url=served[0], headers=H, timeout=60) as own:
            done[name] = ask(own)

    writer = threading.Thread(target=send, args=("writer", lambda own: own.post("/admin/wait")))
    second = threading.Thread(target=send, args=("second", lambda own: own.put(f"{THINGS}/ACC-1201", json={"name": "Later"})))
    writer.start()
    try:
        assert app.state.has_turn.wait(10), "the writer never got its turn"
        second.start()
        for name, read in READS.items():
            answer = read(http)
            assert answer.status_code == 200, (name, answer.text)
            assert "error" not in answer.json(), (name, answer.text)
        assert done == {}  # the writer still has the turn, and the change behind it still waits
    finally:
        app.state.go_on.set()
        writer.join(30)
        second.join(30)
    assert done["writer"].json()["went_on"] is True and done["second"].status_code == 200


def looked_at(monkeypatch):
    """The paths for which the service looks into a body to see whether the call reads."""
    seen = []
    real = service.reads_only
    monkeypatch.setattr(service, "reads_only", lambda path, method, body: (seen.append(path), real(path, method, body))[1])
    return seen


def test_a_body_is_looked_into_only_for_a_call_with_the_key(monkeypatch):
    client, seen = TestClient(with_doors(create_app(make_env()))), looked_at(monkeypatch)
    for headers in ({}, {"X-API-Key": "wrong"}, {"Authorization": "Bearer wrong"}, basic("/token", "wrong"),
                    {"X-API-Key": "wrong", "Authorization": f"Bearer {KEY}"}):
        assert client.post(SALESFORCE, headers=headers, json=SOQL).status_code == 401
        assert client.post(f"{THINGS}/count", headers=headers, json={}).status_code == 401
    assert seen == []
    for headers in (H, {"Authorization": f"Bearer {KEY}"}, basic("/token")):
        assert client.post(f"{THINGS}/count", headers=headers, json={}).status_code == 200
    assert seen == [f"{THINGS}/count"] * 3


def test_a_body_over_256_kb_is_not_read_as_json_to_see_whether_the_call_reads(monkeypatch):
    TestClient(create_app(make_env()))  # the doors of the company are installed
    read = []
    monkeypatch.setattr(named, "json", type("Watched", (), {"loads": lambda text: (read.append(len(text)), json.loads(text))[1]}))
    text = json.dumps(SOQL).encode()
    assert named.MOST_READ == 256 * 1024
    assert named.reads_only(SALESFORCE, "POST", text + b" " * (256 * 1024 - len(text))) is True
    assert set(read) == {256 * 1024}
    read.clear()
    assert named.reads_only(SALESFORCE, "POST", text + b" " * (256 * 1024 - len(text) + 1)) is False
    assert read == []


def test_a_long_call_that_reads_is_still_answered(served, http):
    text = json.dumps(SOQL).encode()
    answer = http.post(SALESFORCE, content=text + b" " * 300_000, headers={"Content-Type": "application/json"})
    assert answer.status_code == 200 and not answer.json()["result"].get("isError")


# ------------------------------------------------------------ the gate alone, with a made-up application behind it

def through(inner, body=b"{}", **more):
    """(the gate, what the caller was sent, the error that came up) after one POST."""
    noted, sent = [], []
    gate = WriteNotes(inner, type("Notes", (), {"note_writes": lambda self, system: noted.append(system)})(),
                      lambda path: path, **more)

    async def receive():
        return {"type": "http.request", "body": body, "more_body": False}

    async def send(message):
        sent.append((message["type"], gate.gate.locked(), list(noted)))

    async def go():
        try:
            await gate({"type": "http", "method": "POST", "path": "/one"}, receive, send)
        except ValueError as failed:
            return failed

    return gate, sent, asyncio.run(go())


async def answers(scope, receive, send):
    await send({"type": "http.response.start", "status": 200, "headers": []})
    await send({"type": "http.response.body", "body": b"ok"})


def test_the_answer_is_sent_after_the_writes_are_noted_and_the_turn_is_given_back():
    _, sent, failed = through(answers)
    assert failed is None
    assert sent == [("http.response.start", False, ["/one"]), ("http.response.body", False, ["/one"])]


def test_an_error_of_the_application_passes_on_with_nothing_sent_and_the_turn_given_back():
    async def fails(scope, receive, send):
        await answers(scope, receive, send)
        raise ValueError("a fault after the answer was handed over")

    gate, sent, failed = through(fails)
    assert isinstance(failed, ValueError) and sent == [] and not gate.gate.locked()


def test_a_body_that_is_too_large_reaches_no_application_and_takes_no_turn():
    reached = []

    async def inner(scope, receive, send):
        reached.append(scope)

    gate, sent, _ = through(inner, b"x" * (16 * MB + 1))
    assert reached == [] and [kind for kind, *_ in sent] == ["http.response.start", "http.response.body"]
    assert all(not locked and noted == [] for _, locked, noted in sent)
