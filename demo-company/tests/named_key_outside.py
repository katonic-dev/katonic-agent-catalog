"""What the tests of the company's key outside its credential share. This file holds no test.

The key of the other tests is written in small letters, and a door that turns a text into small letters before it cleans it
hides its fault from them. This one has capitals and signs, and each of its pieces is looked for in any case of letters.
"""

import json
import marshal
from urllib.parse import unquote

from fastapi.testclient import TestClient

from conftest import create_app, make_env

KEY = "Qz7-Wk9_Vx3+Rj5/Tn8="
WITH_COMMA = "Alpha7:Bravo8,Charlie9<Delta1"
SHORT = "kEy_7"  # under 8 characters: a call that holds it is read, and what is repeated of it is cleaned
SHORT_WITH_COMMA = "k3Y,aB"
SAYS = "This call holds the company's key outside its credential. Send the key as the credential and nowhere else."


def with_a_short_key(more=lambda app: app):
    """(a client, the store) of a service whose key is SHORT. The client sends that key whatever its helper sends."""
    app = more(create_app(make_env(COMPANY_API_KEY=SHORT)))

    async def with_the_key(scope, receive, send):
        kept = [(name, value) for name, value in scope["headers"] if name != b"x-api-key"]
        await app({**scope, "headers": [*kept, (b"x-api-key", SHORT.encode())]}, receive, send)

    return TestClient(with_the_key), app.state.ctx.store


def shapes(key):
    """The key alone, inside a longer text, in small letters inside a word, and across the places where a text is cut."""
    return [key, f"say {key} twice", f"a{key.lower()}b", *("x" * (cut - 6) + key for cut in (100, 200))]


def piece_of(key, text):
    """A piece of the key of 5 characters or more that stands in a text, plain or behind percent signs. "" for none."""
    held = [text.lower(), unquote(text).lower()]
    small = key.lower()
    return next((small[at:at + 5] for at in range(len(small) - 4) if any(small[at:at + 5] in one for one in held)), "")


def no_piece(key, reply, store):
    """No piece of the key in the body, the headers and the list of calls."""
    for where, text in (("body", reply.text), ("headers", json.dumps(dict(reply.headers), ensure_ascii=False)),
                        ("list of calls", json.dumps(store.calls, ensure_ascii=False, default=str))):
        assert not piece_of(key, text), (where, text[:600])


def picture(store):
    return marshal.dumps([store.data, store.counters, store.simulated, store.events], 2)


def message(name, args, mid=1):
    return {"jsonrpc": "2.0", "id": mid, "method": "tools/call", "params": {"name": name, "arguments": args}}


def tool_refused(key, reply, store, name):
    """A tool that is refused for the key, listed once, and nothing of the key in it."""
    assert reply.status_code == 200, reply.text
    result = reply.json()["result"]
    assert result["isError"] is True and [one["text"] for one in result["content"]] == [SAYS], reply.text
    listed = store.calls[-1]
    assert (listed["operation"], listed["outcome"], listed["reason"]) == (name, "refused", SAYS)
    no_piece(key, reply, store)


def protocol_refused(key, reply, store, mid=1):
    """A message that is no call of a tool: the error of the protocol for invalid params."""
    assert reply.status_code == 200
    assert reply.json() == {"jsonrpc": "2.0", "id": mid, "error": {"code": -32602, "message": SAYS}}
    no_piece(key, reply, store)
