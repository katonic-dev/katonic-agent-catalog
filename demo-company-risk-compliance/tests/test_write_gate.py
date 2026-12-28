"""A request that may write takes its turn only once its whole body has arrived.

Requests that may write go through one at a time (app.py, WriteNotes). The turn used to be taken first and the body
read while it was held. So one POST whose body never ended held up every other change in the service until its
connection closed, and it needed no key to do so. These tests hold such a request open and send another.

The answer used to be sent while the turn was held, too. So a caller who did not read its answers held up every
other change in the same way. The answer is now sent only once the turn is given back.
"""

import asyncio
import re
import socket
import time

import httpx
import pytest
from fastapi.routing import APIRoute
from starlette.routing import Mount

from company_risk_compliance.app import WriteNotes, create_app
from conftest import H, KEY, SYSTEMS, make_env

MCP = f"/{SYSTEMS[0]}/mcp"


# ----- the gate alone: a made-up application behind it, made-up callers in front of it
class Notes:
    """What the gate needs of the store."""

    def __init__(self):
        self.noted = []

    def note_writes(self, system):
        self.noted.append(system)


class Inner:
    """An application that reads the body it is handed, in as many pieces as it comes, and answers 200."""

    def __init__(self, pause: float = 0.0):
        self.pause, self.bodies, self.pieces, self.order, self.after = pause, [], [], [], []

    async def __call__(self, scope, receive, send):
        self.order.append("in " + scope["path"])
        body, pieces = b"", 0
        while True:
            message = await receive()
            body, pieces = body + message.get("body", b""), pieces + 1
            if not message.get("more_body", False):
                break
        self.bodies.append(body)
        self.pieces.append(pieces)
        if scope.get("then_listen"):
            self.after.append(await receive())
        await asyncio.sleep(self.pause)
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"ok"})
        self.order.append("out " + scope["path"])


def owner_of(path: str) -> str:
    return path.strip("/").split("/")[0]


def caller(*messages, then_never: bool = False):
    """A caller's side of a request: the messages it sends, in order. With then_never it then sends nothing more."""
    left = list(messages)
    never = asyncio.Event()

    async def receive():
        if left:
            return left.pop(0)
        if then_never:
            await never.wait()
        return {"type": "http.disconnect"}

    return receive


def piece(body: bytes, more: bool = False) -> dict:
    return {"type": "http.request", "body": body, "more_body": more}


def post(path: str, **extra) -> dict:
    return {"type": "http", "method": "POST", "path": path, **extra}


class Sent(list):
    async def __call__(self, message):
        self.append(message)


def test_a_request_whose_body_never_ends_holds_up_no_other_request():
    async def go():
        inner, notes = Inner(), Notes()
        gate = WriteNotes(inner, notes, owner_of)
        first_sent, second_sent = Sent(), Sent()
        unfinished = caller(piece(b'{"a": ', more=True), then_never=True)
        stalled = asyncio.create_task(gate(post("/one/x"), unfinished, first_sent))
        await asyncio.sleep(0.05)
        await asyncio.wait_for(gate(post("/two/y"), caller(piece(b"{}")), second_sent), timeout=2)
        assert second_sent[0]["status"] == 200
        assert inner.bodies == [b"{}"] and notes.noted == ["two"]
        assert first_sent == [] and not stalled.done()  # the first caller is still sending and has reached no route
        stalled.cancel()

    asyncio.run(go())


def test_a_caller_who_goes_away_before_the_body_is_complete_reaches_no_route():
    async def go():
        inner, notes, sent = Inner(), Notes(), Sent()
        gate = WriteNotes(inner, notes, owner_of)
        await gate(post("/one/x"), caller(piece(b'{"a": ', more=True)), sent)  # then the caller is gone
        assert inner.bodies == [] and sent == [] and notes.noted == []
        assert gate.gate.acquire(blocking=False)  # and it is nobody's turn

    asyncio.run(go())


def test_a_body_sent_in_pieces_reaches_the_route_whole_and_once():
    async def go():
        inner, notes, sent = Inner(), Notes(), Sent()
        gate = WriteNotes(inner, notes, owner_of)
        pieces = (piece(b'{"a"', more=True), piece(b": [1, 2", more=True), piece(b"]}"))
        await gate(post("/one/x", then_listen=True), caller(*pieces), sent)
        assert inner.bodies == [b'{"a": [1, 2]}'] and inner.pieces == [1]
        assert inner.after == [{"type": "http.disconnect"}]  # after the body, the route hears the caller itself again
        assert sent[0]["status"] == 200 and notes.noted == ["one"]

    asyncio.run(go())


def test_a_request_without_a_body_goes_through_as_before():
    async def go():
        inner, notes, sent = Inner(), Notes(), Sent()
        await WriteNotes(inner, notes, owner_of)(post("/admin/reset"), caller(piece(b"")), sent)
        assert inner.bodies == [b""] and sent[0]["status"] == 200 and notes.noted == ["admin"]

    asyncio.run(go())


def test_complete_requests_still_go_through_one_at_a_time_each_put_down_to_its_own_system():
    async def go():
        inner, notes = Inner(pause=0.05), Notes()
        gate = WriteNotes(inner, notes, owner_of)
        await asyncio.gather(gate(post("/one/x"), caller(piece(b"1")), Sent()),
                             gate(post("/two/y"), caller(piece(b"2")), Sent()),
                             gate(post("/three/z"), caller(piece(b"3")), Sent()))
        assert len(inner.order) == 6
        for i in range(0, 6, 2):  # nobody comes in before the one before has gone out
            assert inner.order[i].startswith("in ") and inner.order[i + 1] == "out " + inner.order[i][3:]
        assert notes.noted == [owner_of(line[3:]) for line in inner.order[::2]]

    asyncio.run(go())


def test_a_caller_who_does_not_take_its_answer_holds_up_no_other_request():
    async def go():
        inner, notes = Inner(), Notes()
        gate = WriteNotes(inner, notes, owner_of)
        never = asyncio.Event()

        async def never_takes(message):  # a caller who does not read: nothing it is sent is ever taken
            await never.wait()

        stalled = asyncio.create_task(gate(post("/one/x"), caller(piece(b"1")), never_takes))
        await asyncio.sleep(0.05)
        second_sent = Sent()
        await asyncio.wait_for(gate(post("/two/y"), caller(piece(b"2")), second_sent), timeout=2)
        assert second_sent[0]["status"] == 200
        assert inner.bodies == [b"1", b"2"] and notes.noted == ["one", "two"]  # the first was done and put down
        assert not stalled.done()  # and is still waiting for its caller to take the answer
        stalled.cancel()

    asyncio.run(go())


def test_a_request_that_only_reads_is_passed_straight_on():
    async def go():
        seen, notes = [], Notes()

        async def inner(scope, receive, send):
            seen.append(receive)

        receive = caller()
        await WriteNotes(inner, notes, owner_of)({"type": "http", "method": "GET", "path": "/one/x"}, receive, Sent())
        assert seen == [receive] and notes.noted == []

    asyncio.run(go())


# ----- the whole service, on a real server
def unfinished_post(base: str, path: str, key: str | None) -> socket.socket:
    """Open a POST that announces 1,000 bytes of body, send six of them, and leave the connection open."""
    host, port = base.removeprefix("http://").split(":")
    head = (f"POST {path} HTTP/1.1\r\nHost: {host}:{port}\r\nContent-Type: application/json\r\n"
            "Content-Length: 1000\r\n")
    if key:
        head += f"X-API-Key: {key}\r\n"
    sock = socket.create_connection((host, int(port)))
    sock.sendall((head + "\r\n" + '{"a": ').encode())
    return sock


def another_callers_post(base: str, while_open: str) -> int:
    """A complete POST by another caller, with the key. It goes through the gate and changes nothing."""
    try:
        r = httpx.post(base + MCP, headers={**H, "Accept": "application/json, text/event-stream"},
                       json={"jsonrpc": "2.0", "id": 1, "method": "ping"}, timeout=5.0)
    except httpx.TimeoutException:
        pytest.fail(f"another caller's POST got no answer in 5 seconds: {while_open} held it up")
    return r.status_code


def changed_by(base: str) -> dict:
    return httpx.get(base + "/admin/state", headers=H, timeout=10.0).json()["changed_by"]


def hold_open_and_send_another(base: str, path: str, key: str | None):
    said = f"the unfinished POST to {path} with " + ("the key" if key == KEY else "a wrong key" if key else "no key")
    before = changed_by(base)
    sock = unfinished_post(base, path, key)
    try:
        time.sleep(0.3)
        assert another_callers_post(base, said) == 200
        assert httpx.get(base + "/admin/state", headers=H, timeout=5.0).status_code == 200
        sock.settimeout(0.5)
        with pytest.raises(socket.timeout):  # the unfinished request itself has had no answer
            sock.recv(1)
    finally:
        sock.close()
    time.sleep(0.2)
    assert another_callers_post(base, said + ", now closed,") == 200
    assert changed_by(base) == before


@pytest.mark.parametrize("path, key", [
    ("/admin/subscriptions", None), ("/admin/subscriptions", "not-the-key"), ("/admin/subscriptions", KEY), (MCP, KEY),
], ids=["an admin route, no key", "an admin route, a wrong key", "an admin route, the key", "an MCP address, the key"])
def test_an_unfinished_post_holds_up_no_other_change_on_a_real_server(live_server, path, key):
    hold_open_and_send_another(live_server, path, key)


def a_systems_post_that_takes_a_body() -> str | None:
    """The address of one POST of one of the systems that takes a body, with X-1 where it names a record."""
    for mount in create_app(make_env()).routes:
        if isinstance(mount, Mount):
            for route in getattr(mount.app, "routes", []):
                if isinstance(route, APIRoute) and "POST" in route.methods and route.body_field is not None:
                    return mount.path + re.sub(r"\{[^}]*\}", "X-1", route.path)
    return None


def test_an_unfinished_post_to_a_systems_own_route_holds_up_no_other_change(live_server):
    path = a_systems_post_that_takes_a_body()
    if path is None:
        pytest.skip("no system of this service has a POST that takes a body")
    hold_open_and_send_another(live_server, path, None)
    hold_open_and_send_another(live_server, path, KEY)


def test_a_body_that_arrives_slowly_is_still_answered_on_a_real_server(live_server):
    host, port = live_server.removeprefix("http://").split(":")
    body = b'{"jsonrpc": "2.0", "id": 7, "method": "ping"}'
    head = (f"POST {MCP} HTTP/1.1\r\nHost: {host}:{port}\r\nContent-Type: application/json\r\n"
            f"Accept: application/json, text/event-stream\r\nX-API-Key: {KEY}\r\nContent-Length: {len(body)}\r\n"
            "Connection: close\r\n\r\n").encode()
    with socket.create_connection((host, int(port))) as sock:
        sock.sendall(head + body[:10])
        time.sleep(0.2)
        sock.sendall(body[10:30])
        time.sleep(0.2)
        sock.sendall(body[30:])
        sock.settimeout(10.0)
        answer = b""
        while chunk := sock.recv(4096):
            answer += chunk
    assert answer.startswith(b"HTTP/1.1 200") and b'"id":7' in answer.replace(b" ", b"")


def unread_answers(base: str) -> socket.socket:
    """One connection that asks for a public page and then sends a complete POST without a key, sixty times over, and
    reads nothing. The answers pile up until the server can send no more on it."""
    host, port = base.removeprefix("http://").split(":")
    pair = (f"GET /{SYSTEMS[0]}/openapi.json HTTP/1.1\r\nHost: {host}:{port}\r\n\r\n"
            f"POST {MCP} HTTP/1.1\r\nHost: {host}:{port}\r\nContent-Type: application/json\r\n"
            "Content-Length: 2\r\n\r\n{}")
    sock = socket.socket()
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 2048)
    sock.connect((host, int(port)))
    sock.settimeout(3.0)
    try:
        sock.sendall(pair.encode() * 60)
    except OSError:  # the server takes no more for now: enough is waiting
        pass
    return sock


def test_a_caller_who_does_not_read_its_answers_holds_up_no_other_change_on_a_real_server(live_server):
    said = "a caller without a key who does not read its answers"
    before = changed_by(live_server)
    sock = unread_answers(live_server)
    try:
        time.sleep(2.0)
        assert another_callers_post(live_server, said) == 200
        assert another_callers_post(live_server, said) == 200
        assert httpx.get(live_server + "/admin/state", headers=H, timeout=5.0).status_code == 200
    finally:
        sock.close()
    time.sleep(0.2)
    assert another_callers_post(live_server, said + ", now gone,") == 200
    assert changed_by(live_server) == before
