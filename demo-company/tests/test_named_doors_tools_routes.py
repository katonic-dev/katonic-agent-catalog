"""Tools of a named door that are routes of its API face, and tools that ask routes, on the made-up door Alpha Desk.

A tool that is a route has no schema and no checks of its own: its input schema comes from the route's recorded
parameters, and its answers and refusals are the route's, body for body.
"""

import copy
import json

import pytest
from fastapi.testclient import TestClient

from company_demo.named import NamedDoor, forget, install_door
from company_demo.named.door import INSTALLED
from conftest import H, KEY, create_app, make_env
from named_doors_made_up import (ADVISER, OTHER_SELLER, ROUTES_A, SELLER, SPEC_A, THINGS, accepts_a, last, refusal_a, sales_of,
                                 state, tool)
from named_key_outside import SHORT, with_a_short_key

MCP = "/sales/alphadesk/mcp"
TOOLS = {
    "show_thing": tool("read", route="ShowThing", arguments_to={"id": {"in": "path", "name": "thing_id"}}),
    "list_things": tool("read", route="ListThings", arguments_to={
        "town": "query", "limit": {"in": "query", "description": "A limit in our words."},
        "ids": {"in": "query", "style": "comma"}, "fields": {"in": "query", "style": "comma"},
        "page": {"in": "query", "style": "brackets"}, "offset": {"in": "query", "style": "brackets"},
        "depth": {"in": "header", "name": "X-Depth"}}),
    "things_of_tallowby": tool("read", route="ListThings", arguments_to={"limit": "query"},
                               fixed={"query": {"town": "Tallowby"}}),
    "find": tool("read", route=[{"route": "SearchThings", "when": ["term"]}, {"route": "CountThings"}],
                 arguments_to={"term": "query"}),
    "numbered": tool("read", route=[{"route": "SearchThings", "when": ["term"]},
                                    {"route": "ListThings", "when": ["town", "limit"]}, {"route": "CountThings"}],
                     arguments_to={"term": "query", "town": "query", "limit": "query"}),
    "pages_or_list": tool("read", route=[{"route": "ListThings", "when": ["page"]}, {"route": "ListThings"}],
                          arguments_to={"town": "query", "page": {"in": "query", "style": "brackets"}},
                          fixed={"query": {"limit": 9}}),
    "create_thing": tool("change", route="CreateThing", arguments_to={
        "thing": {"in": "body", "name": "thing"}, "key": {"in": "header", "name": "Idempotency-Key"}}),
    "rename_thing": tool("change", route="RenameThing", arguments_to={"thing_id": "path", "body": {"in": "body", "name": ""}}),
    "delete_thing": tool("change", route="DeleteThing", arguments_to={"thing_id": "path"}),
    "rename_many": tool("change", route="RenameMany", arguments_to={"renames": {"in": "body", "name": ""}}),
    "boom": tool("read", route="Boom", arguments_to={}),
    "overview": tool("read", inputSchema={"type": "object", "properties": {"id": {"type": "string"}}, "required": ["id"]}),
    "copy_thing": tool("change", inputSchema={"type": "object", "properties": {"id": {"type": "string"}}, "required": ["id"]}),
    "make_once": tool("change", inputSchema={"type": "object", "properties": {
        "names": {"type": "array", "items": {"type": "string"}}, "colour": {"type": "string"}}, "required": ["names"]}),
    "wrongly_writes": tool("read", inputSchema={"type": "object", "properties": {}}),
}


def overview(call):
    shown = call.ask("ShowThing", path={"thing_id": call.args["id"]})
    count = call.ask("CountThings", body={"filter": {"town": shown.body["town"]}})
    return (f"{shown.body['name']} is one of {count.body['count']} in {shown.body['town']}, {shown.status}, "
            f"{call.option('user', 'the default')}, {shown.body['url']}")


def copy_thing(call):
    name = call.ask("ShowThing", path={"thing_id": call.args["id"]}).body["name"]
    return call.ask("CreateThing", body={"thing": {"name": f"{name} copy"}}).body


def make_once(call):
    """Asks for one thing for each name, each with a key of its own."""
    more = {"colour": call.args["colour"]} if "colour" in call.args else {}
    return [call.ask("CreateThing", body={"thing": {"name": name, **more}}, headers={"Idempotency-Key": f"once-{name}"}).body
            for name in call.args["names"]]


HANDLERS = {"overview": overview, "make_once": make_once, "copy_thing": copy_thing,
            "wrongly_writes": lambda call: call.ask("DeleteThing", path={"thing_id": "ACC-1201"}).body}


def made(change=None, handlers=None):
    spec = copy.deepcopy(SPEC_A)
    spec["tools"] = copy.deepcopy(TOOLS)
    query = spec["api"]["routes"]["ListThings"]["query"]["properties"]
    query["page"] = {"type": "integer", "description": "The number of a page."}
    query["fields"] = {"type": "string", "description": "Names of fields, with commas."}
    query["offset[from]"], query["offset[to]"] = {"type": "integer"}, {"type": "integer"}
    handlers = dict(HANDLERS if handlers is None else handlers)
    if change:
        change(spec, handlers)
    spec["servers"][0]["tools"] = list(spec["tools"])
    return NamedDoor(spec, handlers, routes=ROUTES_A, refusal=refusal_a, accepts=accepts_a)


@pytest.fixture(scope="module")
def app():
    app, door = create_app(make_env()), made()
    install_door(sales_of(app), app.state.ctx, door)
    yield app
    INSTALLED.discard(door)  # another test file has a door of this name with other tools


@pytest.fixture()
def store(app):
    app.state.ctx.store.reset()
    forget()
    return app.state.ctx.store


@pytest.fixture()
def client(app, store):
    return TestClient(app)


def call(client, name, args=None, url=MCP):
    reply = client.post(url, headers=H, json={"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                                              "params": {"name": name, "arguments": args or {}}})
    assert reply.status_code == 200, reply.text
    return reply.json()


def answered(client, name, args=None, url=MCP):
    result = call(client, name, args, url)["result"]
    assert not result.get("isError"), result
    assert result["_meta"] == {"demo_data": True} and len(result["content"]) == 1
    return json.loads(result["content"][0]["text"])


def refused(client, name, args=None, url=MCP):
    result = call(client, name, args, url)["result"]
    assert result["isError"] is True, result
    return result["content"][0]["text"]


# ------------------------------------------------------------ the derived schema

@pytest.fixture(scope="module")
def listed(app):
    reply = TestClient(app).post(MCP, headers=H, json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
    return {t["name"]: t for t in reply.json()["result"]["tools"]}


def test_the_schema_of_every_style_of_argument(listed):
    assert listed["show_thing"]["inputSchema"] == {
        "type": "object", "properties": {"id": {"type": "string", "description": "The id of a thing."}},
        "required": ["id"], "additionalProperties": False}
    assert listed["list_things"]["inputSchema"] == {"type": "object", "properties": {
        "town": {"type": "string"},
        "limit": {"type": "integer", "minimum": 1, "description": "A limit in our words."},
        "ids": {"type": "array", "items": {"type": "string"}},
        "fields": {"type": "array", "items": {"type": "string"}, "description": "Names of fields, with commas."},
        "page": {"anyOf": [
            {"type": "integer", "description": "The number of a page."},
            {"type": "object", "properties": {"size": {"type": "integer", "description": "How many things a page holds."},
                                              "after": {"type": "string"}, "before": {"type": "string"}},
             "additionalProperties": False}]},
        "offset": {"type": "object", "properties": {"from": {"type": "integer"}, "to": {"type": "integer"}},
                   "additionalProperties": False},
        "depth": {"type": "integer"}}, "additionalProperties": False}
    assert listed["create_thing"]["inputSchema"]["required"] == ["thing"]
    assert listed["create_thing"]["inputSchema"]["properties"]["thing"]["required"] == ["name"]
    assert listed["create_thing"]["inputSchema"]["properties"]["key"] == {"type": "string"}
    assert listed["rename_thing"]["inputSchema"] == {"type": "object", "properties": {
        "thing_id": {"type": "string", "description": "The id of a thing."},
        "body": {"type": "object", "required": ["name"], "properties": {"name": {"type": "string"}}}},
        "required": ["thing_id", "body"], "additionalProperties": False}
    assert listed["rename_many"]["inputSchema"]["properties"]["renames"]["type"] == "array"


def test_a_tool_that_may_be_several_routes_requires_only_what_all_of_them_need(listed):
    assert listed["find"]["inputSchema"] == {"type": "object", "properties": {
        "term": {"type": "string"}}, "additionalProperties": False}


def test_a_fixed_value_is_no_argument_and_the_recorded_spec_is_not_changed(listed):
    assert listed["things_of_tallowby"]["inputSchema"] == {"type": "object", "properties": {
        "limit": {"type": "integer", "minimum": 1}}, "additionalProperties": False}
    assert listed["boom"]["inputSchema"] == {"type": "object", "properties": {}, "additionalProperties": False}
    assert listed["delete_thing"]["annotations"]["readOnlyHint"] is False
    assert "inputSchema" not in made().spec["tools"]["show_thing"]


# ------------------------------------------------------------ the same body and the same refusal

def test_a_tool_gives_the_body_of_its_route_and_is_listed_once_as_the_tool(client, store):
    text = call(client, "show_thing", {"id": "ACC-1201"})["result"]["content"][0]["text"]
    assert [(c["operation"], c["server"], c["method"], c["status"], c["effect"], c["outcome"]) for c in store.calls] == [
        ("show_thing", "main", "MCP", None, "read", "answered")]
    assert text == client.get(f"{THINGS}/ACC-1201", headers=H).text
    assert json.loads(text)["url"] == "http://testserver/sales/alphadesk/rest/api/v3/things/ACC-1201.json"


def test_a_refusal_of_the_route_is_the_refusal_of_the_tool(client, store):
    pairs = [(("show_thing", {"id": "ACC-0"}), client.get(f"{THINGS}/ACC-0", headers=H)),
             (("create_thing", {"thing": {"town": "x"}}), client.post(THINGS, headers=H, json={"thing": {"town": "x"}})),
             (("create_thing", {"thing": {"name": 5}}), client.post(THINGS, headers=H, json={"thing": {"name": 5}})),
             (("create_thing", {}), client.post(THINGS, headers=H, json={})),
             (("create_thing", {"thing": {"name": "x", "colour": 1}}),
              client.post(THINGS, headers=H, json={"thing": {"name": "x", "colour": 1}})),
             (("list_things", {"limit": 0}), client.get(f"{THINGS}?limit=0", headers=H)),
             (("create_thing", {"thing": {"name": "Not allowed"}}),
              client.post(THINGS, headers=H, json={"thing": {"name": "Not allowed"}}))]
    for (name, args), over_http in pairs:
        before = state(store)
        told, expected = json.loads(refused(client, name, args)), over_http.json()
        number = store.calls[-1]["n"]
        assert told.pop("call", str(number)) == str(number)  # the number of this very call
        expected.pop("call", None)
        assert told == expected and expected["error"], (name, args)
        assert last(store)["operation"] == name and last(store)["outcome"] == "refused"
        assert state(store) == before
    assert json.loads(refused(client, "list_things", {"limit": "5"}))["description"] == "Parameter limit must be a whole number."


@pytest.mark.parametrize("name, args, says", [
    ("show_thing", {"thing_id": "ACC-1201"}, "Unknown argument thing_id. This tool takes id."),
    ("show_thing", {}, "Missing argument id."),
    ("show_thing", {"id": "x\ud83d"}, "Argument id holds half of a character pair (U+D83D), such as an emoji cut in two. "
                                      "That is not text: send the whole character or leave it out."),
    ("create_thing", {"thing": {"name": "x", "size": float("inf")}}, "Argument thing.size is not a finite number (NaN, "
     "infinity, or a number too large to hold). Send an ordinary number or leave it out."),
])
def test_what_a_route_could_never_be_handed_is_refused_in_a_plain_sentence(client, store, name, args, says):
    before = state(store)
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": args}})
    result = client.post(MCP, headers=H, content=body).json()["result"]
    assert result["isError"] is True and result["content"][0]["text"] == says
    assert last(store)["reason"] == says and state(store) == before


def test_arguments_reach_their_places_typed(client):
    seen = answered(client, "list_things", {"ids": ["ACC-1201", "ACC-1202"], "fields": ["a", "b"], "depth": 2,
                                            "page": {"size": 1}, "offset": {"from": 3}})["asked"]
    assert seen["query"] == {"ids": ["ACC-1201", "ACC-1202"], "fields": "a,b", "page[size]": 1, "offset[from]": 3}
    assert seen["headers"] == {"x-depth": 2} and seen["version"] == "v3"
    assert answered(client, "list_things", {"page": 4})["asked"]["query"] == {"page": 4}
    assert json.loads(refused(client, "list_things", {"page": {"number": 1}}))["about"] == "page[number]"
    assert json.loads(refused(client, "list_things", {"offset": 3}))["about"] == "offset"


@pytest.mark.parametrize("fields, says", [
    ("a,b", "Argument fields must be a list."),
    (["a", {"x": 1}], "Argument fields[1] must be a string."),
    (["a", None], "Argument fields[1] must be a string."),
    ([5], "Argument fields[0] must be a string."),
    (["a", "b,c"], "Argument fields[1] holds a comma. Send each value as an item of its own."),
])
def test_a_list_that_the_route_takes_as_one_text_is_checked_by_the_tool(client, store, fields, says):
    assert refused(client, "list_things", {"fields": fields}) == says
    assert (last(store)["outcome"], last(store)["reason"]) == ("refused", says)


def test_a_tool_that_may_be_several_routes_is_the_first_that_fits(client):
    assert answered(client, "find", {"term": "Pellworth"}) == {"found": ["ACC-1201", "ACC-1211"]}
    assert answered(client, "pages_or_list", {"town": "Tallowby"})["asked"]["query"] == {"town": "Tallowby", "limit": 9}
    assert answered(client, "find") == {"count": 77}


def test_an_argument_that_the_chosen_route_has_no_place_for_is_refused_with_what_it_must_come_with(client, store, listed):
    assert listed["numbered"]["inputSchema"] == {"type": "object", "properties": {
        "term": {"type": "string"}, "town": {"type": "string"}, "limit": {"type": "integer", "minimum": 1}},
        "additionalProperties": False}
    assert answered(client, "numbered", {"town": "Tallowby", "limit": 2})["asked"]["query"] == {"town": "Tallowby", "limit": 2}
    assert answered(client, "numbered") == {"count": 77}
    for args, says in (({"town": "Tallowby"}, "Argument town must come with limit."),
                       ({"limit": 2}, "Argument limit must come with town."),
                       ({"term": "Pell", "limit": 2}, "Argument limit must come with town."),
                       ({"term": "Pell", "town": "x", "limit": 2}, "Argument town cannot come with term. Send one or the other.")):
        assert refused(client, "numbered", args) == says
        assert (last(store)["operation"], last(store)["outcome"], last(store)["reason"]) == ("numbered", "refused", says)


def test_a_fixed_value_is_added(client):
    seen = answered(client, "things_of_tallowby")
    assert len(seen["things"]) == 4 and seen["asked"]["query"] == {"town": "Tallowby"}


def test_the_user_and_the_narrower_address_of_the_tool_hold_for_its_route(client, store):
    seen = answered(client, "list_things", {"page": {"size": 1}}, f"{MCP}?user={OTHER_SELLER}&effects=read")
    assert seen["asked"]["user"] == OTHER_SELLER
    assert seen["things"][0]["url"] == "http://testserver/sales/alphadesk/rest-read/api/v3/things/ACC-1201.json"
    assert seen["next"].endswith(f"&user={OTHER_SELLER}")
    assert "is not on this address" in refused(client, "delete_thing", {"thing_id": "ACC-1201"}, f"{MCP}?effects=read")
    assert "ACC-1201" in store.data["sl_accounts"]


@pytest.mark.parametrize("user", ["EMP-9999", ADVISER])
def test_a_user_the_door_does_not_accept_is_refused_through_a_tool_as_on_the_route(client, store, user):
    before, thing = state(store), {"thing": {"name": "By nobody"}}
    over_http = client.post(f"{THINGS}?user={user}", headers=H, json=thing)
    assert over_http.status_code == 403
    expected = {**over_http.json(), "call": None}
    assert expected["error"] == "unknown_user" and expected["description"] == (
        f"{user} cannot act through this door. Send the id of an employee it accepts, or none, which is EMP-3352. It accepts "
        "the employees of sales.")
    for name, args in (("create_thing", thing), ("copy_thing", {"id": "ACC-1201"}), ("list_things", {}),
                       ("overview", {"id": "ACC-1201"})):  # two that are routes, and two that ask routes
        told = json.loads(refused(client, name, args, f"{MCP}?user={user}"))
        assert told["call"] == str(last(store)["n"])
        assert {**told, "call": None} == expected, name
        assert (last(store)["operation"], last(store)["outcome"]) == (name, "refused")
    assert state(store) == before
    assert answered(client, "list_things", {}, f"{MCP}?user=")["asked"]["user"] == "the default"
    assert answered(client, "list_things", {}, f"{MCP}?user=%20{SELLER}%20")["asked"]["user"] == SELLER


# ------------------------------------------------------------ changes

def test_a_change_through_a_tool_is_the_change_of_the_route(client, store):
    made_ = answered(client, "create_thing", {"thing": {"name": "Made by a tool"}})
    assert store.data["sl_accounts"][made_["thing"]["id"]]["name"] == "Made by a tool"
    assert made_["call"] == str(store.calls[-1]["n"]) and last(store)["outcome"] == "applied"
    assert answered(client, "rename_thing", {"thing_id": "ACC-1201", "body": {"name": "New"}})["thing"]["name"] == "New"
    gone = call(client, "delete_thing", {"thing_id": "ACC-1202"})["result"]
    assert gone == {"content": [{"type": "text", "text": ""}], "_meta": {"demo_data": True}}
    assert "ACC-1202" not in store.data["sl_accounts"]
    assert client.get("/admin/changes", headers=H).json()["changed_by"] == {"sales": ["sl_accounts"]}
    client.post("/admin/reset/sales", headers=H)
    assert "ACC-1202" in store.data["sl_accounts"]


def test_a_repeated_write_holds_across_the_tool_and_the_route(client, store):
    first = answered(client, "create_thing", {"thing": {"name": "Once"}, "key": "k-1"})
    after = state(store)
    assert answered(client, "create_thing", {"thing": {"name": "Once"}, "key": "k-1"}) == first
    assert last(store)["repeated"] is True and last(store)["outcome"] == "answered"
    again = client.post(THINGS, headers={**H, "Idempotency-Key": "k-1"}, json={"thing": {"name": "Once"}})
    assert again.json() == first and state(store) == after
    assert json.loads(refused(client, "create_thing", {"thing": {"name": "Else"}, "key": "k-1"}))["error"] == "repeated_key"


def test_a_repeated_write_that_a_tool_asks_for_is_listed_as_a_repeat(client, store):
    first = answered(client, "make_once", {"names": ["Once"]})
    assert last(store)["outcome"] == "applied" and "repeated" not in last(store)
    after = state(store)
    assert answered(client, "make_once", {"names": ["Once"]}) == first and state(store) == after
    assert (last(store)["outcome"], last(store)["repeated"]) == ("answered", True)
    answered(client, "make_once", {"names": ["Once", "New"]})  # one a repeat, one written now
    assert (last(store)["outcome"], last(store)["repeated"]) == ("applied", True)


def test_the_names_a_route_ignored_stand_in_the_entry_of_the_tool():
    def lenient(spec, handlers):
        spec["api"]["unknown"] = {"query": "ignore", "body": "ignore", "source": "https://vendor.example/reference"}

    app, door = create_app(make_env()), made(lenient)
    install_door(sales_of(app), app.state.ctx, door)
    client, store = TestClient(app), app.state.ctx.store
    assert not call(client, "create_thing", {"thing": {"name": "x", "colour": 1}})["result"].get("isError")
    assert (last(store)["operation"], last(store)["ignored"]) == ("create_thing", ["thing.colour"])
    answered(client, "copy_thing", {"id": "ACC-1201"})
    assert "ignored" not in last(store)
    refused(client, "create_thing", {"thing": {"name": "Not allowed", "colour": 1}})
    assert last(store)["ignored"] == ["thing.colour"]
    answered(client, "make_once", {"names": ["y"], "colour": "red"})
    assert last(store)["ignored"] == ["thing.colour"]
    INSTALLED.discard(door)


def test_the_outcome_a_route_states_is_the_outcome_of_the_tool(client, store):
    assert answered(client, "rename_many", {"renames": [{"id": "ACC-0", "name": "x"}]}) == {"done": 0, "refused": 1}
    assert (last(store)["outcome"], last(store)["reason"], last(store)["status"]) == (
        "refused", "0 of 1 were renamed, 1 refused.", None)


# ------------------------------------------------------------ tools that ask routes, and routes that ask routes

def test_a_tool_that_asks_two_routes_is_listed_once_as_the_tool(client, store):
    text = call(client, "overview", {"id": "ACC-1201"}, f"{MCP}?user={SELLER}")["result"]["content"][0]["text"]
    assert text == ("Pellworth Estates is one of 23 in Northgate, 200, EMP-3352, "
                    "http://testserver/sales/alphadesk/rest/api/v3/things/ACC-1201.json")
    assert [(c["operation"], c["outcome"]) for c in store.calls] == [("overview", "answered")]


def test_the_refusal_of_a_route_that_a_tool_asks_is_the_tools(client, store):
    assert json.loads(refused(client, "overview", {"id": "ACC-0"})) == {"error": "RecordNotFound", "description": "Not found"}
    assert refused(client, "overview", {}) == "Missing argument id."  # its own published schema is checked first
    assert [(c["operation"], c["outcome"]) for c in store.calls] == [("overview", "refused")] * 2


def test_a_tool_that_changes_may_ask_a_route_that_reads_and_one_that_changes(client, store):
    made_ = answered(client, "copy_thing", {"id": "ACC-1201"})
    assert made_["thing"]["name"] == "Pellworth Estates copy"
    assert [(c["operation"], c["outcome"]) for c in store.calls] == [("copy_thing", "applied")]


def test_a_tool_that_reads_cannot_ask_a_route_that_changes(client, store):
    reply = call(client, "wrongly_writes")
    assert reply["error"]["code"] == -32603 and "ACC-1201" in store.data["sl_accounts"]


def test_a_route_that_asks_a_route_is_listed_once(client, store):
    card = client.get(f"{THINGS}/ACC-1201/card?user={OTHER_SELLER}", headers=H)
    assert card.json() == {"card": "Pellworth Estates", "status": 200, "seen_by": OTHER_SELLER}
    gone = client.get(f"{THINGS}/ACC-0/card", headers=H)
    assert gone.status_code == 404 and gone.json()["error"] == "RecordNotFound"
    assert [c["operation"] for c in store.calls] == ["ThingCard", "ThingCard"]


def test_a_fault_of_a_route_is_a_fault_of_its_tool(client, store):
    reply = call(client, "boom")
    assert reply["error"]["message"] == "The door failed on this call: ValueError. Nothing more is known."
    assert [(c["operation"], c["outcome"]) for c in store.calls] == [("boom", "refused")]
    assert KEY not in json.dumps(store.calls)


READS = {  # arguments that each reading tool answers, where it needs some
    "show_thing": {"id": "ACC-1201"}, "find": {"term": "Pell"}, "overview": {"id": "ACC-1201"},
}


def test_every_tool_that_reads_answers_and_writes_nothing(client, store):
    before, reading = state(store), [name for name, record in TOOLS.items() if record["effect"] == "read"]
    left = set()
    for name in reading:
        result = call(client, name, READS.get(name)).get("result")
        if result is None or result.get("isError"):
            left.add(name)
        assert state(store) == before, name
    assert len(reading) == 9 and left == {"boom", "wrongly_writes"}  # their code fails, each for a test of its own


def test_no_part_of_the_key_is_left_in_the_sentence_of_a_tool():
    door = made()

    def with_the_door(app):
        install_door(sales_of(app), app.state.ctx, door)
        return app

    client, store = with_a_short_key(with_the_door)
    for name in ("show_thing", "overview"):  # a tool that is a route, and one with a schema of its own
        says = refused(client, name, {"x" * 57 + SHORT: 1})
        assert says.startswith("Unknown argument " + "x" * 57 + "***. ") and last(store)["reason"] == says
    INSTALLED.discard(door)


# ------------------------------------------------------------ what stops the service

def tools(name, **changes):
    return lambda spec, handlers: spec["tools"][name].update(changes)


@pytest.mark.parametrize("change, says", [
    (lambda s, h: h.update(show_thing=overview), "The tool show_thing is a route and has a handler. It must have one of the two."),
    (lambda s, h: h.pop("overview"), "The tool overview has no handler."),
    (tools("show_thing", route="Nothing"), "The tool show_thing is the route Nothing, which the spec does not record."),
    (tools("show_thing", inputSchema={"type": "object"}),
     "The tool show_thing is a route and records an inputSchema. Its schema comes from the route."),
    (tools("show_thing", effect="change"),
     "The tool show_thing has the effect 'change' and its route ShowThing 'read'. The two must agree."),
    (tools("show_thing", arguments_to={}), "The tool show_thing never gives thing_id, which the route ShowThing needs in its path."),
    (tools("create_thing", arguments_to={}), "The tool create_thing never gives thing, which the route CreateThing needs in its body."),
    (tools("list_things", arguments_to={"colour": "query"}),
     "The argument colour of the tool list_things reaches nothing on the route ListThings."),
    (tools("find", arguments_to={"term": "query", "town": "query"}),
     "The argument town of the tool find reaches nothing on the route SearchThings or CountThings."),
    (tools("numbered", route=[{"route": "ListThings", "when": ["town"]}, {"route": "CountThings"}],
           arguments_to={"town": "query", "limit": "query"}),
     "The argument limit of the tool numbered reaches nothing on the route CountThings and is named under no when."),
    (tools("numbered", route=[{"route": "SearchThings", "when": ["term", "town"]}, {"route": "ListThings"}]),
     "The tool numbered is the route SearchThings when town is there, which reaches nothing on that route."),
    (tools("things_of_tallowby", fixed={"query": {"town": "{user}"}}),
     "The tool things_of_tallowby has a fixed value with {user}. The acting user as a fixed value is not built yet."),
    (tools("things_of_tallowby", fixed={"query": {"colour": "red"}}),
     "The tool things_of_tallowby has a fixed value for colour in the query, which no route of it has."),
    (tools("things_of_tallowby", fixed={"query": {"limit": 1}}),
     "The tool things_of_tallowby has a fixed value for limit in the query and an argument that goes there."),
    (tools("find", route=[{"route": "CountThings"}, {"route": "SearchThings", "when": ["term"]}]),
     "The tool find can never be the route SearchThings at place 2: CountThings stands before it and is taken whenever its "
     "arguments are there."),
    (tools("numbered", route=[{"route": "SearchThings", "when": ["term"]}, {"route": "ListThings", "when": ["limit", "term"]},
                              {"route": "ListThings"}]),
     "The tool numbered can never be the route ListThings at place 2: SearchThings stands before it"),
    (tools("things_of_tallowby", fixed={}, arguments_to={"a": {"in": "query", "name": "town"}, "b": {"in": "query", "name": "town"}}),
     "The arguments a and b of the tool things_of_tallowby both go to town in the query of the route ListThings."),
    (tools("list_things", arguments_to={"page": {"in": "query", "style": "brackets"}, "size": {"in": "query", "name": "page[size]"}}),
     "The arguments page and size of the tool list_things both go to page[size] in the query of the route ListThings."),
    (tools("create_thing", arguments_to={"all": {"in": "body", "name": ""}, "thing": "body"}),
     "The arguments all and thing of the tool create_thing both go to thing in the body of the route CreateThing."),
])
def test_a_tool_and_its_route_that_do_not_agree_stop_the_service(change, says):
    with pytest.raises(RuntimeError) as stopped:
        made(change)
    assert says in str(stopped.value)
