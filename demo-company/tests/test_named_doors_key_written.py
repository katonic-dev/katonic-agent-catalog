"""The company's key as a record would hold it, as an address was sent, without its padding, and in the names of a
refusal (the rulings O7, O8, O10 and O18). Also what an empty effects opens (O11), and the size of a message to a tool
(O20)."""

import html

import pytest
from fastapi.testclient import TestClient

from company_demo.named import checks, forget
from company_demo.named.api_http import MOST
from company_demo.named.checks import key_anywhere, key_in, key_out_of
from company_demo.named.routes import plain_problem, without_key
from conftest import H as USUAL
from conftest import create_app, make_env
from named_key_outside import KEY, SAYS, message, no_piece, picture, protocol_refused, tool_refused
from named_zendesk_second import MCP, REST

INTERCOM = "/support/intercom/mcp"
SIGNS = "Ab7&Cd9+<Ef2>\"x'yz"            # HTML has to write four of its signs another way
ESCAPE = "Sk%41ds7Pq9xyz"
HELP = "/api/v2/help_center"


def service(key):
    app = create_app(make_env(COMPANY_API_KEY=key))
    return TestClient(app), app.state.ctx.store, {"X-API-Key": key}


@pytest.fixture(scope="module")
def services():
    return {key: service(key) for key in (KEY, SIGNS, ESCAPE)}


def written_as(key):
    """Texts that show the key once their tags are off and their entities are signs."""
    whole, half = html.escape(key), len(key) // 2
    return [f"<p>{whole}</p>", f"a {html.escape(key.lower())}&nbsp;b", "".join(f"&#{ord(sign)};" for sign in key),
            "".join(f"&#x{ord(sign):x};" for sign in key), f"<b>{html.escape(key[:2])}</b>{html.escape(key[2:])}",
            f"{html.escape(key[:half])}<!-- x --><i>{html.escape(key[half:])}</i>"]


# ------------------------------------------------------------------ O7: as the writer would read it
@pytest.mark.parametrize("key", [KEY, SIGNS])
def test_the_key_in_a_body_that_is_whole_once_it_is_read(services, key):
    client, store, headers = services[key]
    before = picture(store)
    for text in written_as(key):
        for method, path, body in (
                ("PUT", "/api/v2/tickets/4101", {"ticket": {"comment": {"html_body": text}}}),
                ("PUT", "/api/v2/tickets/4101", {"ticket": {"comment": {"body": text}}}),
                ("PUT", "/api/v2/tickets/4101", {"ticket": {"custom_fields": [{"id": 5000103, "value": text}]}}),
                ("POST", "/api/v2/tickets", {"ticket": {"description": text}}),
                ("PUT", f"{HELP}/articles/12000012/translations/en-gb", {"translation": {"body": text}}),
                ("POST", f"{HELP}/en-gb/sections/9000003/articles", {"article": {"body": text}})):
            reply = client.request(method, f"{REST}{path}", headers=headers, json=body)
            assert reply.status_code == 400 and SAYS in reply.text, (text, reply.text)
            assert (store.calls[-1]["outcome"], store.calls[-1]["reason"]) == ("refused", SAYS)
            no_piece(key, reply, store)
        for url, name, args in ((MCP, "C_tickets_updateTicket", {
                                    "ticket_id": 4101, "ticket": {"comment": {"html_body": text}}}),
                                (INTERCOM, "add_internal_note", {"conversation_id": "1004101", "body": text}),
                                (INTERCOM, "create_article", {"title": "x", "body": text}),
                                (INTERCOM, "update_article", {"id": 12, "description": text})):
            tool_refused(key, client.post(url, headers=headers, json=message(name, args)), store, name)
        protocol_refused(key, client.post(INTERCOM, headers=headers, json=message("no_such_tool", {"a": text})), store)
    assert picture(store) == before


def test_only_a_text_that_can_read_differently_is_read_twice(monkeypatch):
    read = []
    monkeypatch.setattr(checks, "as_text", lambda text: read.append(text) or text)
    body = {"a<b": ["plain", "a & b", {"c": "1 < 2"}], "n": 5}
    assert key_anywhere(body, KEY, as_written=True) is False and sorted(read) == ["1 < 2", "a & b"]
    read.clear()
    assert key_anywhere(body, KEY) is False and read == []
    assert key_anywhere({f"x{KEY}": 1}, KEY) and key_anywhere([{"a": KEY}], KEY)


def test_a_key_in_two_texts_and_a_short_key_are_read_as_before():
    client, store, headers = service(KEY)
    sent = {"ticket": {"subject": KEY[:10], "comment": {"html_body": KEY[10:]}}}
    assert client.put(f"{REST}/api/v2/tickets/4118", headers=headers, json=sent).status_code == 200
    client, store, headers = service("a&b;c")
    sent = {"ticket": {"comment": {"html_body": "a&amp;b;c"}}}
    assert client.put(f"{REST}/api/v2/tickets/4118", headers=headers, json=sent).status_code == 200
    forget()


# ------------------------------------------------------------------ O8: the address as it was sent
@pytest.mark.parametrize("address, place", [
    (f"tickets/{ESCAPE}", "path"), (f"{ESCAPE}/{ESCAPE}", "path"), (f"tickets/{ESCAPE.lower()}", "path"),
    (f"search?query={ESCAPE}:x", "query"), (f"tickets?user={ESCAPE}", "query"), (f"tickets?sort_by={ESCAPE}", "query"),
    (f"tickets?{ESCAPE}=1", "query"), ("tickets?user=Sk%2541ds7Pq9xyz", "query"), ("tickets/Sk%2541ds7Pq9xyz", "path")])
def test_a_key_with_a_percent_escape_pasted_into_an_address(services, address, place):
    client, store, headers = services[ESCAPE]
    reply = client.get(f"{REST}/api/v2/{address}", headers=headers)
    assert reply.status_code == 400 and SAYS in reply.text
    assert store.calls[-1]["reason"] == SAYS and "ds7pq9" not in f"{store.calls[-1]}{reply.text}".lower()
    if place == "query":
        url = f"{MCP}?{address.partition('?')[2]}"
        told = client.post(url, headers=headers, json={"jsonrpc": "2.0", "id": 1, "method": "ping"})
        assert told.json() == {"jsonrpc": "2.0", "id": 1, "error": {"code": -32602, "message": SAYS}}


def test_an_address_that_reads_like_the_key_and_was_not_sent_so_is_no_key(services):
    client, _, headers = services[ESCAPE]
    assert client.get(f"{REST}/api/v2/search?query=SkAds7Pq9xyz", headers=headers).status_code == 200


# ------------------------------------------------------------------ O10: the names of a refusal stay
@pytest.mark.parametrize("key", ["tail", "a", "e", "details", "type"])
def test_a_short_key_that_is_a_piece_of_a_name_of_a_refusal(key):
    client, store, headers = service(key)
    before = picture(store)
    reply = client.put(f"{REST}/api/v2/tickets/4101", headers=headers, json={"ticket": {"tags": ["a b"]}})
    assert reply.status_code == 422, reply.text
    body = reply.json()
    assert set(body) == {"error", "description", "details"} and list(body["details"]) == ["tags"]
    assert [set(one) for one in body["details"]["tags"]] == [{"type", "description"}]
    told = client.post(MCP, headers=headers, json=message("C_tickets_updateTicket", {
        "ticket_id": 4101, "ticket": {"tags": ["a b"]}})).json()["result"]
    assert told["isError"] is True and '"details": {"tags": [{"type": ' in told["content"][0]["text"]
    reply = client.put(f"{REST}{HELP}/articles/12000012/translations/en-gb", headers=headers,
                       json={"translation": {"title": "", "outdated": True}})
    assert reply.status_code == 400 and list(reply.json()["errors"]) == ["title", "outdated"]
    told = client.post(INTERCOM, headers=headers, json=message("add_internal_note", {"conversation_id": "1004101"}))
    assert told.json()["result"]["isError"] is True
    assert picture(store) == before


@pytest.fixture(scope="module")
def short():
    return create_app(make_env(COMPANY_API_KEY="kEy_7"))


def test_without_key_cleans_the_texts_of_an_object_and_keeps_its_names(short):
    held = {"kEy_7": ["akey_7b", {"xkEy_7": "kEy_7"}], "n": ("KEY_7", 5)}
    assert without_key(short.state.ctx, held) == {"kEy_7": ["a***b", {"xkEy_7": "***"}], "n": ("***", 5)}


def test_the_sentence_of_a_tool_shows_no_part_of_the_key(short):
    class Door:
        api = {"routes": {}}

    class Asked:
        ctx, door, args = short.state.ctx, Door, {}

    schema = {"type": "object", "properties": {"n": {"type": "integer"}, "o": {
        "type": "object", "properties": {}, "additionalProperties": False}}}
    for args, says in (({"kEy_7": 1}, "Unknown argument ***. This tool takes n, o."),
                       ({"y" * 55 + "kEy_7": 1}, f"Unknown argument {'y' * 55}***. This tool takes n, o."),
                       ({"n": "a"}, "Argument n must be a whole number."),
                       ({"o": {"akEy_7": 1}}, "Argument o has no field a***. It takes nothing.")):
        Asked.args = args
        assert plain_problem(Asked, schema) == says
    Asked.args = {"n": 1}
    assert plain_problem(Asked, schema) is None


# ------------------------------------------------------------------ O18: the key without its padding
def test_the_key_is_known_without_the_signs_at_its_end():
    for key, bare in ((KEY, KEY[:-1]), ("Abcdefgh==", "Abcdefgh"), ("Abcdefgh==", "Abcdefgh=")):
        for text in (bare, bare.lower(), key, key.replace("=", "%3D")):
            assert key_in(f"x{text}y", key) and key_out_of(f"x{text}y", key) == "x***y", (key, text)
    # with fewer than 8 characters left the whole key is looked for
    assert not key_in("Abcdefg", "Abcdefg==") and key_out_of("Abcdefg==", "Abcdefg==") == "***"
    assert not key_in("===", "===="), "a key of such signs alone is itself"


def test_a_key_pasted_without_its_padding_is_refused_and_is_no_credential(services):
    client, store, headers = services[KEY]
    bare = KEY[:-1]
    reply = client.get(f"{REST}/api/v2/tickets", headers=headers, params={"user": bare})
    assert reply.status_code == 400 and SAYS in reply.text
    no_piece(KEY, reply, store)
    reply = client.put(f"{REST}/api/v2/tickets/4101", headers=headers, json={"ticket": {"subject": f"my {bare}"}})
    assert reply.status_code == 400 and SAYS in reply.text
    tool_refused(KEY, client.post(INTERCOM, headers=headers, json=message("add_internal_note", {
        "conversation_id": "1004101", "body": bare})), store, "add_internal_note")
    for sent in ({"X-API-Key": bare}, {"Authorization": f"Bearer {bare}"}):
        assert client.get(f"{REST}/api/v2/tickets", headers=sent).status_code == 401
        assert client.post(MCP, headers=sent, json={"jsonrpc": "2.0", "id": 1, "method": "ping"}).status_code == 401


# ------------------------------------------------------------------ O11: what an empty effects opens
def test_an_effects_sent_empty_counts_as_not_sent_and_one_of_commas_serves_nothing(client):
    def change(effects):
        return client.put(f"{REST}/api/v2/tickets/4118?effects={effects}", headers=USUAL,
                          json={"ticket": {"priority": "low"}})

    def tools(effects):
        return client.post(f"{MCP}?effects={effects}", headers=USUAL,
                           json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"})

    everything = client.post(MCP, headers=USUAL, json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"}).json()
    for effects in ("", "%20", "+"):
        assert change(effects).status_code == 200 and tools(effects).json() == everything, effects
    for effects in (",", "%20,%20,"):
        assert change(effects).status_code == 403 and tools(effects).json()["result"]["tools"] == [], effects
    for effects in ("reed", "read,all"):  # a word that is no effect is refused, and nothing is served
        assert change(effects).status_code == tools(effects).status_code == 400, effects


# ------------------------------------------------------------------ O20: the size of a message to a tool
TOO_LARGE = {"jsonrpc": "2.0", "id": None, "error": {
    "code": -32600, "message": "The body is over 5 MB. Send a smaller one."}}


def ping_of(size):
    start, end = b'{"jsonrpc": "2.0", "id": 1, "method": "ping", "x": "', b'"}'
    return start + b"x" * (size - len(start) - len(end)) + end


def test_a_message_over_the_limit_is_refused_before_the_key_is_looked_for(services, monkeypatch):
    client, store, headers = services[KEY]
    json_headers, before = {**headers, "Content-Type": "application/json"}, (picture(store), store.calls_made)
    assert MOST == 5 * 1024 * 1024
    for url in (MCP, INTERCOM, "/support/zendesk", "/support/zendesk/sse"):
        reply = client.post(url, headers=json_headers, content=ping_of(MOST))
        assert reply.json() == {"jsonrpc": "2.0", "id": 1, "result": {}}
        for content in (ping_of(MOST + 1), KEY.encode() * 300_000, b"[" + ping_of(MOST) + b"]"):
            reply = client.post(url, headers=json_headers, content=content)
            assert (reply.status_code, reply.json()) == (200, TOO_LARGE)
    looked = []
    monkeypatch.setattr("company_demo.named.door.holds_key", lambda *args, **more: looked.append(1))
    assert client.post(MCP, headers=json_headers, content=ping_of(MOST + 1)).json() == TOO_LARGE and looked == []
    monkeypatch.undo()
    # the key is asked for first, and one in the address is refused as on the API face
    assert client.post(MCP, headers={"X-API-Key": "no"}, content=ping_of(MOST + 1)).status_code == 401
    reply = client.post(MCP, headers=json_headers, params={"a": KEY}, content=ping_of(MOST + 1))
    protocol_refused(KEY, reply, store, None)
    assert (picture(store), store.calls_made) == before
