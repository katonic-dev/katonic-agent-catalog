"""The company's key outside its credential, in the shared part of the named doors.

A call that holds it is refused at the front, for every door: through every tool of every door there is, and on the API face
of the two made-up doors. A key of fewer than 8 characters is not looked for there, and is cleaned out of what is repeated.
"""

import json
from urllib.parse import quote

import pytest
from fastapi.testclient import TestClient

from company_demo.named import doors, forget, install_door
from company_demo.named.checks import cut_at_commas, key_anywhere, key_in, key_out_of
from company_demo.named.routes import without_key
from conftest import create_app, make_env
from named_doors_made_up import A, B, basic, door_a, last, refused, sales_of, state, with_doors
from named_key_outside import (KEY, SAYS, SHORT_WITH_COMMA as SHORT, WITH_COMMA, message, no_piece, picture, piece_of,
                               protocol_refused, shapes, tool_refused)

H = {"X-API-Key": KEY}
TOOLS = [(door.key, name) for door in doors() for name in door.tools]
THINGS, BOXES = f"{A}/api/v3/things", f"{B}/crm/objects/boxes"


def service(key=KEY, change=None):
    app = create_app(make_env(COMPANY_API_KEY=key))
    if change:
        app.state.door = door_a(change)
        install_door(sales_of(app), app.state.ctx, app.state.door)
        return app
    return with_doors(app)


@pytest.fixture(scope="module")
def app():
    return service()


@pytest.fixture()
def store(app):
    app.state.ctx.store.reset()
    forget()
    kept = app.state.ctx.store
    before = picture(kept)
    yield kept
    assert picture(kept) == before  # no test of this file with the long key writes anything


@pytest.fixture()
def client(app, store):
    return TestClient(app)


# ------------------------------------------------------------ every tool of every door

def address(door):
    return f"/{door.system}/{door.key}/mcp"


def door_with(key):
    return next(door for door in doors() if door.key == key)


@pytest.mark.parametrize("key, name", TOOLS)
def test_every_tool_of_every_door_refuses_the_key_in_an_argument(client, store, key, name):
    door = door_with(key)
    server = next(one for one in door.servers.values() if name in one.tools)
    url, takes = f"/{door.system}/{door.key}/{server.path}", door.tools[name]["inputSchema"].get("properties", {})
    for shape in shapes(KEY):
        for one in takes:
            for value in (shape, [shape], {shape: 1}, {"a": [{"b": shape}]}):
                tool_refused(KEY, client.post(url, headers=H, json=message(name, {one: value})), store, name)
        tool_refused(KEY, client.post(url, headers=H, json=message(name, {shape: 1})), store, name)
        for query in ({"user": shape}, {"effects": shape}, {shape: "1"}):
            tool_refused(KEY, client.post(url, headers=H, params=query, json=message(name, {})), store, name)


@pytest.mark.parametrize("key", [door.key for door in doors()])
def test_a_message_that_is_no_call_of_a_tool(client, store, key):
    url = address(door_with(key))
    for shape in shapes(KEY):
        for sent in ({"method": shape}, {"method": "ping", "params": {"a": shape}}, {"method": "tools/list", shape: 1},
                     {"method": "initialize", "params": {"protocolVersion": shape}}, {"method": "tools/call", "params": [shape]},
                     {"method": "tools/call", "params": {"name": shape}}, {"method": "tools/call", "params": {"name": [shape]}}):
            protocol_refused(KEY, client.post(url, headers=H, json={"jsonrpc": "2.0", "id": 1, **sent}), store)
        protocol_refused(KEY, client.post(url, headers=H, params={"user": shape}, json={"id": 1, "method": "ping"}), store)
        protocol_refused(KEY, client.post(url, headers=H, json={"id": shape, "method": "ping"}), store, mid=None)
        assert client.post(url, headers=H, json={"method": shape}).status_code == 202  # a notification gets no reply
    assert store.calls == []


def test_a_tool_of_another_server_is_listed_as_refused_and_of_a_batch_only_the_message_with_the_key(client, store):
    door = door_with("salesforce")
    reads = next(one for one in door.servers.values() if one.id == "sobject-reads")
    other = next(name for name in door.tools if name not in reads.tools)
    url = f"/{door.system}/{door.key}/{reads.path}"
    protocol_refused(KEY, client.post(url, headers=H, json=message(other, {"a": KEY})), store)
    assert (last(store)["operation"], last(store)["outcome"], last(store)["reason"]) == (other, "refused", SAYS)
    replies = client.post(url, headers=H, json=[{"id": 1, "method": "ping"}, {"id": 2, "method": KEY}])
    assert [(one["id"], "error" in one) for one in replies.json()] == [(1, False), (2, True)]
    no_piece(KEY, replies, store)


def test_the_sse_side(client, store):
    reply = client.get("/support/zendesk/sse", headers=H, params={"user": KEY})  # the stream would repeat the address
    assert (reply.status_code, reply.json()) == (400, {"demo_data": True, "detail": SAYS, "applied": False})
    no_piece(KEY, reply, store)
    tool_refused(KEY, client.post("/support/zendesk/sse", headers=H, json=message("check_execution", {"execution_id": KEY})),
                 store, "check_execution")
    reply = client.post("/support/zendesk/messages", headers=H, params={"session_id": KEY}, json={})
    assert reply.status_code == 404
    no_piece(KEY, reply, store)


def test_who_has_not_the_key_learns_nothing_on_the_mcp_side(client, store):
    for headers in ({}, {"X-API-Key": "wrong"}):
        reply = client.post("/support/zendesk/mcp", headers=headers, params={"user": KEY}, json=message(KEY, {}))
        assert reply.status_code == 401 and SAYS not in reply.text
    assert store.calls == []


# ------------------------------------------------------------ the API face, on the two made-up doors

def misplaced(reply, store, place, operation=None):
    """400 with the door's own layout of a bad value, no value, and the place where the name would stand."""
    body = refused(reply, 400, "bad_value", SAYS)
    assert (body["about"], body["place"], body["more"]) == (place, "", {}), body
    assert (last(store)["outcome"], last(store)["reason"], last(store)["status"]) == ("refused", SAYS, 400)
    assert operation is None or last(store)["operation"] == operation
    no_piece(KEY, reply, store)


@pytest.mark.parametrize("url, operation", [
    (THINGS, "ListThings"), (BOXES, "getBoxes"), (f"{BOXES}/ACC-1201", "getBox"), (f"{A}/nowhere", ""),
    (f"{A.replace('rest', 'rest-read')}/api/v3/things", "ListThings")])
def test_the_key_in_the_query_and_in_the_headers_of_a_route(client, store, url, operation):
    for shape in shapes(KEY):
        for name in ("town", "ids", "names", "role[]", "page[size]", "page[odd]", "archived", "api_key", "user", "effects", "x"):
            misplaced(client.get(url, headers=H, params={name: shape}), store, "query", operation)
        misplaced(client.get(url, headers=H, params={shape: 1}), store, "query", operation)
        read = ["X-Demo-User", "Accept", "Content-Type", "If-Match"]
        read += ["X-Trace", "X-Depth", "Idempotency-Key"] if url.startswith(A.removesuffix("rest")) else ["Beta-Version"]
        for name in read:
            misplaced(client.get(url, headers={**H, name: shape}), store, "header", operation)
        misplaced(client.get(url, headers={**H, **basic(shape, "x")}), store, "header", operation)


def test_the_key_in_a_path_and_in_a_body(client, store):
    for shape in shapes(KEY):
        sent = quote(shape, safe="")
        for url in (f"{THINGS}/{sent}", f"{A}/api/{sent}/things", f"{BOXES}/{sent}", f"{B}/{sent}", f"{A}/{sent}/a/b/c/d"):
            misplaced(client.get(url, headers=H), store, "path")
        for body in (shape, {shape: 1}, {"thing": {"name": shape}}, {"thing": {"name": "x", "extra": {"a": [[{"b": shape}]]}}},
                     [{"id": "ACC-1201", "name": shape}]):
            misplaced(client.post(THINGS, headers=H, json=body), store, "body", "CreateThing")
            misplaced(client.request("DELETE", f"{THINGS}/ACC-1202", headers=H, json=body), store, "body", "DeleteThing")
        misplaced(client.post(THINGS, headers={**H, "Idempotency-Key": shape}, json={"thing": {"name": "x"}}), store, "header")


def test_a_header_the_door_does_not_read_and_the_credential_are_not_looked_at(client, store):
    assert client.get(THINGS, headers={**H, "X-Unread": KEY}).status_code == 200
    assert client.get(THINGS, headers={**H, "Authorization": f"Bearer {KEY}"}).status_code == 200
    assert client.get(THINGS, headers=basic("EMP-3351/token", KEY)).status_code == 200


def test_the_host_name_of_the_address_is_not_looked_at():
    """It is the service's own name and no secret: a service whose name held its key would otherwise refuse every call.
    Of X-Forwarded-Proto only http and https are taken, so nothing of it is ever repeated."""
    key = "Hq7xk2Vb9wLm4Tz8"
    app = service(key)
    client, store, headers = TestClient(app), app.state.ctx.store, {"X-API-Key": key}
    named = {**headers, "Host": "hq7xk2vb9wlm4tz8.example"}
    assert client.get(THINGS, headers=named).status_code == 200
    ping = client.post("/support/zendesk/mcp", headers=named, json={"jsonrpc": "2.0", "id": 1, "method": "ping"})
    assert ping.json() == {"jsonrpc": "2.0", "id": 1, "result": {}}
    assert not piece_of(key, json.dumps(store.calls, default=str))  # the list of calls does not keep the name
    reply = client.get(THINGS, headers={**headers, "X-Forwarded-Proto": key})
    assert reply.status_code == 200
    no_piece(key, reply, store)


def test_a_reading_call_with_a_body_that_holds_the_key(client, store):
    misplaced(client.post(f"{THINGS}/count", headers=H, json={"filter": {"town": KEY}}), store, "body", "CountThings")
    # the body of a GET is never read
    assert client.request("GET", THINGS, headers=H, json={"a": KEY}).status_code == 200


def test_where_it_stands_among_the_checks(client, store):
    """After the key, and before the user, the path, the method, the effects, the version and the size of the body."""
    held, huge = quote(KEY, safe=""), b"x" * (5 * 1024 * 1024 + 1)
    reads = "/sales/alphadesk/rest-read/api/v1"
    assert client.post(f"{reads}/nowhere?user=EMP-9999&a={held}").json()["error"] == "no_key"
    for url in (f"{reads}/nowhere?user=EMP-9999&a={held}", f"{reads}/things/search?a={held}", f"{reads}/things?a={held}",
                f"{A}/api/v1/things?a={held}", f"{THINGS}?a={held}"):
        misplaced(client.post(url, headers=H, content=huge), store, "query")
        misplaced(client.post(url, headers=H, content=f'{{"{KEY}'), store, "query")
    # a body that cannot be read is not looked at: it keeps its own refusal, which repeats nothing
    for content, kind in ((huge + KEY.encode(), "too_large"), (f'{{"a": "{KEY}"', "not_json"), (f"a={KEY}", "not_json")):
        reply = client.post(THINGS, headers=H, content=content)
        assert reply.json()["error"] == kind
        no_piece(KEY, reply, store)
    reply = client.request("DELETE", f"{THINGS}/ACC-1202", headers=H, content=f'{{"a": "{KEY}"')  # this one shows the body
    refused(reply, 400, "bad_value", "This route takes no body. Send none, or an empty object.")
    no_piece(KEY, reply, store)


# ------------------------------------------------------------ the second line: a key under 8 characters

@pytest.mark.parametrize("text, clean", [
    ("k3Y,aB", "***"), ("say K3y,Ab twice", "say *** twice"), ("k3Y%2CaB", "***"), ("%6B3y%2cab", "***"), ("k3Y,a", "k3Y,a"),
    ("\u212a3y,ab", "***"), ("%E2%84%AA3y,ab", "***"), ("k3y,abk3y,ab", "******"), ("%", "%"), ("", "")])
def test_the_key_is_taken_out_in_any_case_of_letters_and_behind_percent_signs(text, clean):
    assert key_out_of(text, SHORT) == clean and key_in(text, SHORT) is (text != clean)
    assert (key_in(text, ""), key_out_of(text, "")) == (False, text)


def test_the_whole_text_of_a_list_is_looked_at_before_it_is_cut():
    assert cut_at_commas("a,K3y,Ab,c", SHORT) == [("a", "a"), ("K3y", "***"), ("Ab", "***"), ("c", "c")]
    assert cut_at_commas("a,k3Y", SHORT) == [("a", "a"), ("k3Y", "k3Y")]
    assert cut_at_commas("a,k3y", "k3y") == [("a", "a"), ("k3y", "k3y")]  # each item holds it whole, and is cleaned later


def test_a_call_is_refused_for_a_key_of_8_characters_and_not_of_7():
    assert key_anywhere({"a": ["x Ab3-eF9h"]}, "aB3-Ef9H") and key_anywhere({"xaB3-Ef9H": 1}, "aB3-Ef9H")
    assert not key_anywhere({"a": ["aB3-Ef9", {"aB3-Ef9": "aB3-Ef9"}]}, "aB3-Ef9")
    assert not key_anywhere(["", None, 5, True], "")


def listed_kinds(spec, routes, given):
    spec["api"]["routes"]["ListThings"]["query"]["properties"]["kinds"] = {
        "type": "array", "items": {"type": "string", "enum": ["a", "b"]}, "list": ["comma"]}
    spec["api"]["routes"]["ListThings"]["query"]["properties"]["sizes"] = {
        "type": "array", "items": {"type": "integer"}, "list": ["comma"]}


def test_a_call_with_a_short_key_is_read_and_what_it_repeats_is_clean():
    app = service(SHORT, listed_kinds)
    client, store, headers = TestClient(app), app.state.ctx.store, {"X-API-Key": SHORT}
    for sent in (SHORT, "k3y,ab", "K3Y,AB"):
        for query in (f"kinds={sent}", f"kinds=a,{sent}", f"sizes={sent}", f"limit={sent}", f"{sent}=1&page[{sent}]=1",
                      f"effects={sent}", f"user={sent}", f"sort_by={sent}", f"town={sent}&town=b", f"page[after]={sent}"):
            reply = client.get(f"{THINGS}?{query}", headers=headers)
            told = reply.json()
            assert reply.status_code in (400, 403, 422) and told["description"] != SAYS, query
            text = (reply.text + json.dumps(last(store))).lower()
            assert "***" in text and "k3y" not in text, (query, text)
        assert client.get(f"{THINGS}?kinds=a,{sent}", headers=headers).json()["more"] == {"value": "***"}
        # a value that fits is what the caller sent, and nothing of it is refused
        assert client.get(f"{THINGS}?town={quote(sent)}", headers=headers).status_code == 200


def test_the_two_sentences_of_the_protocol_name_a_tool_and_a_method_without_the_key():
    app = service(SHORT)
    client, headers = TestClient(app), {"X-API-Key": SHORT}

    def says(sent):
        return client.post("/sales/salesforce/mcp", headers=headers, json={"jsonrpc": "2.0", "id": 1, **sent}).json()["error"]

    for held in (SHORT, SHORT.upper(), SHORT.lower()):
        assert says({"method": held}) == {"code": -32601, "message": "Method not found: ***"}
        assert says(message(f"a{held}", {})) == {"code": -32602, "message": "Unknown tool a***"}
        assert says(message("x" * 97 + held, {}))["message"] == "Unknown tool " + "x" * 97 + "***"  # cleaned before it is cut
    assert says({"method": "m" * 200})["message"] == "Method not found: " + "m" * 100 + "..."
    reply = client.post("/sales/salesforce/mcp?effects=read,K3y,Ab", headers=headers, json={"id": 1, "method": "ping"})
    assert reply.status_code == 400 and "***" in reply.text and "k3y" not in reply.text.lower()


def test_without_key_cleans_texts_at_any_depth_and_keeps_names(app):
    ctx = app.state.ctx
    for held in (KEY, KEY.lower(), quote(KEY), quote(KEY, safe=","), quote(KEY, safe="").lower()):
        assert without_key(ctx, {held: [f"a{held}b", 5, (held,)]}) == {held: ["a***b", 5, ("***",)]}
    assert piece_of(KEY, "a qz7-w b") == "qz7-w" and piece_of(KEY, "a qz7- b") == ""  # what the tests look with
    assert piece_of(WITH_COMMA, "BRAVO8%2Ccharlie") == "bravo"
    assert state(ctx.store)
