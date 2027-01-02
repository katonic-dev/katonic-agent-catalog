"""Two made-up doors with an API face, on sales, and the helpers of the tests that try them. This file holds no test.

Neither door is a product. Between them they cover both settings of everything a door may choose: where the version
travels, how links are given, the forms of the key, what an unknown name does, what an empty list gets, whether a
write may be repeated, and whether every refusal has one layout. The tests write out what they expect.
"""

import base64
import copy

import pytest
from fastapi.testclient import TestClient

from company_demo.named import Answer, Fault, NamedDoor, RouteError, cursor_for, fault_of, forget, install_door, place_of
from company_demo.store import digest
from conftest import H, KEY, create_app, make_env

SOURCE = ["https://vendor.example/reference"]
SELLER, OTHER_SELLER, ADVISER = "EMP-3352", "EMP-3351", "EMP-3384"  # two of sales, one of customer service
MB = 1024 * 1024


def cases(**statuses):
    return {case: {"status": status, "layout": "ours", "source": None, "class": "O"} for case, status in statuses.items()}


def server(key):
    return {"id": "main", "name": "Main", "real_address": f"https://{key}.example/mcp", "path": "mcp",
            "server_info": {"name": key, "version": "1.0"}, "server_info_published": True, "tools": []}


def tool(effect, **more):
    return {"effect": effect, "title": None, "description": "A tool of a made-up product.",
            "published": {"arguments": "full", "result": "none"}, "result_follows": "Ours.", "sources": [], **more}


# ------------------------------------------------------------ made-up door A: version in the path, links from the base

THING = {"type": "object", "required": ["name"], "properties": {
    "name": {"type": "string", "maxLength": 60}, "town": {"type": "string"}, "size": {"type": "number"},
    "tags": {"type": "array", "items": {"type": "object", "properties": {"label": {"type": "string"}}}},
    "extra": {"type": "object", "additionalProperties": True, "properties": {"known": {"type": "string"}}}}}
THING_ID = {"type": "object", "properties": {"thing_id": {"type": "string", "description": "The id of a thing."}}}


def route(method, path, effect, answers=200, **more):
    return {"method": method, "path": path, "effect": effect, "answers": answers, "summary": "A route of ours.",
            "params": {}, "query": {}, "headers": {}, "body": None, "sources": SOURCE, **more}


SPEC_A = {
    "door": "alphadesk", "product": "Alpha Desk", "vendor": "Alpha Vendor, Inc.", "system": "sales",
    "follows": "A made-up product.", "checked_on": "2026-12-28", "sources": SOURCE, "default_server": "main",
    "servers": [server("alphadesk")], "tools": {}, "not_published": [], "not_served": [],
    "api": {
        "name": "Alpha Desk API", "follows": "Version v3.", "real_base": "https://alpha.vendor.example",
        "checked_on": "2026-12-28", "sources": SOURCE, "media_type": "application/json", "acts_as": "user",
        "users": {"default": SELLER, "accepted": "It accepts the employees of sales."},
        "credential": {"bearer": True, "basic": {"user_form": "{user}/token", "source": SOURCE[0]},
                       "refused_parameters": ["api_key"]},
        "suffixes": [".json"], "links": "from_base", "links_of": {"url": "full"},
        "version": {"in": "path", "name": "version", "recorded": "v3", "accepts": ["v2", "v3", "v4"],
                    "default": "latest", "source": SOURCE[0]},
        "unknown": {"query": "ignore", "body": "refuse", "source": None},
        "headers_not_served": {"If-Match": "ignore"},
        "idempotency": {"header": "Idempotency-Key", "lasts": "24 hours", "source": SOURCE[0],
                        "answer_header": {"name": "X-Idempotency-Lookup", "first": "miss", "again": "hit"}},
        "errors": cases(no_key=401, wrong_key=401, unknown_user=403, no_route=404, wrong_method=405, read_only=403,
                        not_json=400, too_large=413, not_served=422, bad_value=400, missing=422, unknown_field=422,
                        fault=500, bad_cursor=400, repeated_key=409, retired_version=410, not_found=404,
                        bad_page=422),
        "clients": [{"name": "alpha-py", "language": "Python", "repository": "https://vendor.example/alpha-py",
                     "base": "<base>/api/v3", "note": "It takes a base with a path."},
                    {"name": "alpha-php", "language": "PHP", "repository": "https://vendor.example/alpha-php",
                     "base": None, "note": "It takes a host and no path."}],
        "routes": {
            "ListThings": route("GET", "api/{version}/things", "read", query={"type": "object", "properties": {
                "town": {"type": "string"}, "ids": {"type": "array", "items": {"type": "string"}, "list": ["comma"]},
                "limit": {"type": "integer", "minimum": 1}, "share": {"type": "number"}, "open": {"type": "boolean"},
                "page[size]": {"type": "integer", "description": "How many things a page holds."},
                "page[after]": {"type": "string"}, "page[before]": {"type": "string"}}},
                not_served={"include": None, "sort_by": "name", "archived": False},
                paging={"styles": ["cursor"], "default": 100, "max": 100, "over": "cut", "cursor": "with_query",
                        "cursor_in": ["page[after]", "page[before]"]},
                headers={"type": "object", "properties": {"X-Trace": {"type": "string"}, "X-Depth": {"type": "integer"}}}),
            "SearchThings": route("GET", "api/{version}/things/search", "read", query={
                "type": "object", "required": ["term"], "properties": {"term": {"type": "string"}}}),
            "ShowThing": route("GET", "api/{version}/things/{thing_id}", "read", params=THING_ID,
                               also=[{"path": "api/{version}/accounts/{thing_id}", "source": SOURCE[0]}]),
            "ShowNumber": route("GET", "api/{version}/things/{number}", "read", params={"type": "object", "properties": {
                "number": {"type": "integer", "pattern": "^[0-9]+$"}}}),
            "ThingCard": route("GET", "api/{version}/things/{thing_id}/card", "read", params=THING_ID),
            "CountThings": route("POST", "api/{version}/things/count", "read", body={"type": "object", "properties": {
                "filter": {"type": "object", "properties": {"town": {"type": "string"}}}}}),
            "CreateThing": route("POST", "api/{version}/things", "change", 201, scope="things:write", body={
                "type": "object", "required": ["thing"], "properties": {"thing": THING}},
                headers={"type": "object", "properties": {"Idempotency-Key": {"type": "string"}}},
                not_served={"async": False}),
            "RenameThing": route("PUT", "api/{version}/things/{thing_id}", "change", params=THING_ID, body={
                "type": "object", "required": ["name"], "properties": {"name": {"type": "string"}}}),
            "DeleteThing": route("DELETE", "api/{version}/things/{thing_id}", "change", 204, params=THING_ID),
            "RenameMany": route("POST", "api/{version}/things/many", "change", body={"type": "array", "items": {
                "type": "object", "properties": {"id": {"type": "string"}, "name": {"type": "string"}}}}),
            "Chat": route("GET", "api/{version}/chat", "read", credential=["bearer"]),
            "Boom": route("GET", "api/{version}/boom", "read"),
        }}}


def refusal_a(fault: Fault) -> RouteError:
    headers = {"Allow": ", ".join(fault.allow)} if fault.allow else {}
    if fault.form:  # in a header: a tool has no form of a key, and its body is compared with the route's
        headers["X-Key-Form"] = fault.form
    return RouteError(fault.status, {"error": fault.kind, "description": fault.reason, "about": fault.name,
                                     "place": fault.place, "more": fault.detail, "call": fault.request_id},
                      fault.reason, headers)


def accounts(call):
    return call.store.data["sl_accounts"]


def thing_of(call, key=None):
    key = key or call.path["thing_id"]
    if key not in accounts(call):
        raise RouteError(404, {"error": "RecordNotFound", "description": "Not found"}, f"There is no thing {key}.")
    row = accounts(call)[key]
    return {"id": row["id"], "name": row["name"], "town": row["town"],
            "url": call.link(f"/api/{call.version}/things/{key}.json", field="url"),
            "path": call.link(f"/api/{call.version}/things/{key}.json")}


def list_things(call):
    rows = [row for row in accounts(call).values() if call.query.get("town") in (None, row["town"])]
    if "ids" in call.query:
        rows = [row for row in rows if row["id"] in call.query["ids"]]
    size = min(call.query.get("page[size]", 100), call.record["paging"]["max"])
    if size == 13:
        raise fault_of(call, "bad_page", "A page cannot hold 13 things here.", "page[size]", size=size)
    start = place_of(call, call.query["page[after]"]) if "page[after]" in call.query else 0
    if "page[before]" in call.query:
        start = max(0, place_of(call, call.query["page[before]"]) - size)
    more = start + size < len(rows)
    following = {"page[size]": size, "page[after]": cursor_for(call, start + size)}
    town = {"town": call.query["town"]} if "town" in call.query else {}
    return {"things": [thing_of(call, row["id"]) for row in rows[start:start + size]],
            "next": call.page_link(f"/api/{call.version}/things.json", **town, **following) if more else None,
            "asked": {"query": call.query, "headers": call.headers, "user": call.option("user", "the default"),
                      "options": call.options, "version": call.version, "call": call.request_id}}


def create_thing(call):
    sent = call.body["thing"]
    if sent["name"] == "Not allowed":
        raise RouteError(422, {"error": "RecordInvalid", "description": "Name is not allowed"}, "The name is not allowed.")
    key = call.store.next_free("test-thing", 9001, accounts(call), lambda n: f"ACC-{n}")
    accounts(call)[key] = {**accounts(call)["ACC-1201"], "id": key, "name": sent["name"], "town": sent.get("town", "")}
    return {"thing": {"id": key, "name": sent["name"]}, "call": call.request_id}


def rename_thing(call):
    thing_of(call)
    accounts(call)[call.path["thing_id"]]["name"] = call.body["name"]
    return {"thing": thing_of(call)}


def delete_thing(call):
    thing_of(call)
    del accounts(call)[call.path["thing_id"]]


def rename_many(call):
    done = [item for item in call.body if item["id"] in accounts(call)]
    for item in done:
        accounts(call)[item["id"]]["name"] = item["name"]
    left = len(call.body) - len(done)
    return Answer({"done": len(done), "refused": left}, status=200 if not left else 207,
                  outcome="applied" if done else "refused", reason=f"{len(done)} of {len(call.body)} were renamed, {left} refused.")


def card(call):
    shown = call.ask("ShowThing", path={"thing_id": call.path["thing_id"]})
    return {"card": shown.body["name"], "status": shown.status, "seen_by": call.option("user", "the default")}


def boom(call):
    raise ValueError("a fault in the door's own code")


ROUTES_A = {
    "ListThings": list_things, "ShowThing": thing_of, "ThingCard": card, "CreateThing": create_thing,
    "RenameThing": rename_thing, "DeleteThing": delete_thing, "RenameMany": rename_many, "Boom": boom,
    "SearchThings": lambda call: {"found": [r["id"] for r in accounts(call).values() if call.query["term"] in r["name"]]},
    "ShowNumber": lambda call: {"number": call.path["number"], "kind": type(call.path["number"]).__name__},
    "CountThings": lambda call: {"count": sum(1 for r in accounts(call).values() if (call.body.get("filter") or {}).get(
        "town") in (None, r["town"]))},
    "Chat": lambda call: Answer({"chat": "\u00e9t\u00e9"}, headers={"X-Chat": "open"}),
}
SELLERS = "DEP-20"


def accepts_a(ctx, user):
    return ctx.store.data["rg_employees"].get(user, {}).get("department_id") == SELLERS


# ------------------------------------------------------------ made-up door B: version in a header, full links

BOX_ID = {"type": "object", "properties": {"box_id": {"type": "string", "pattern": "^ACC-[0-9]+$"}}}
SPEC_B = {
    "door": "betabox", "product": "Beta Box", "vendor": "Beta Vendor Ltd", "system": "sales",
    "follows": "Another made-up product.", "checked_on": "2026-12-28", "sources": SOURCE, "default_server": "main",
    "servers": [server("betabox")], "tools": {}, "not_published": [], "not_served": [],
    "api": {
        "name": "Beta Box API", "follows": "Version 2026-03.", "real_base": "https://api.beta.example",
        "checked_on": "2026-12-28", "sources": SOURCE, "media_type": "application/json", "acts_as": "account",
        "users": {"default": ADVISER, "accepted": "It accepts every employee."},
        "credential": {"bearer": True, "basic": None}, "links": "full",
        "version": {"in": "header", "name": "Beta-Version", "recorded": "2026-03", "accepts": ["2025-09", "2026-03"],
                    "default": "2026-03", "source": SOURCE[0]},
        "unknown": {"query": "refuse", "body": "ignore", "source": SOURCE[0]},
        "headers_not_served": {"If-Match": "refuse"},
        "errors": cases(no_key=401, wrong_key=401, unknown_user=403, no_route=404, wrong_method=405, read_only=403,
                        not_json=400, too_large=413, not_served=400, bad_value=400, missing=400, unknown_field=400,
                        fault=500, retired_version=400, not_found=404, not_acceptable=406),
        "routes": {
            "getBoxes": route("GET", "crm/objects/boxes", "read", empty=404, query={"type": "object", "properties": {
                "ids": {"type": "array", "items": {"type": "integer"}, "list": ["repeat", "brackets"]},
                "role[]": {"type": "array", "items": {"type": "string", "enum": ["buyer", "seller"]}, "list": ["brackets"]},
                "names": {"type": "array", "items": {"type": "string"}, "list": ["comma", "repeat"]},
                "town": {"type": "string"}}}, not_served={"archived": False}),
            "getBox": route("GET", "crm/objects/boxes/{box_id}", "read", params=BOX_ID, bad_path="not_found",
                            errors=cases(bad_value=422)),
            "getSchema": route("GET", "crm/{kind}/{part}", "read", params={"type": "object", "properties": {
                "kind": {"type": "string"}, "part": {"type": "string", "enum": ["schema", "limits"]}}}),
            "getAnything": route("GET", "crm/{kind}/{name}", "read", params={"type": "object", "properties": {
                "kind": {"type": "string"}, "name": {"type": "string"}}}),
            "updateBox": route("PATCH", "crm/objects/boxes/{box_id}", "change", params=BOX_ID, body={
                "type": "object", "required": ["properties"], "properties": {"properties": {
                    "type": "object", "properties": {"name": {"type": "string"}}}}}),
            "oldBoxes": route("GET", "old/boxes", "read", query={"type": "object", "properties": {
                "count": {"type": "integer"}}}),
        }}}


def refusal_b(fault: Fault) -> RouteError:
    if fault.route == "oldBoxes":
        return RouteError(fault.status, {"status": "error", "old": True, "text": fault.reason}, fault.reason)
    return RouteError(fault.status, {"category": fault.kind, "message": fault.reason, "about": fault.name,
                                     "place": fault.place, "more": fault.detail, "correlationId": fault.request_id},
                      fault.reason, {"Allow": ",".join(fault.allow)} if fault.allow else None)


def box_of(call, key):
    if key not in accounts(call):
        raise RouteError(404, {"category": "OBJECT_NOT_FOUND"}, f"There is no box {key}.")
    return {"id": key, "name": accounts(call)[key]["name"], "url": call.link(f"/crm/objects/boxes/{key}")}


def get_boxes(call):
    rows = [row for row in accounts(call).values() if call.query.get("town") in (None, row["town"])]
    if not rows:
        return Answer({"category": "EMPTY"}, status=call.record["empty"])
    return {"results": [box_of(call, row["id"]) for row in rows[:2]], "asked": call.query, "version": call.version,
            "next": call.page_link("/crm/objects/boxes", **{"page[after]": "a b,c"})}


def update_box(call):
    box_of(call, call.path["box_id"])
    accounts(call)[call.path["box_id"]]["name"] = call.body["properties"]["name"]
    return {**box_of(call, call.path["box_id"]), "body": call.body, "by": call.option("user", "the default")}


ROUTES_B = {
    "getBoxes": get_boxes, "getBox": lambda call: box_of(call, call.path["box_id"]), "updateBox": update_box,
    "getSchema": lambda call: {"route": "getSchema", **call.path}, "getAnything": lambda call: {"route": "getAnything", **call.path},
    "oldBoxes": lambda call: [],
}


def accepts_b(ctx, user):
    return user in ctx.store.data["rg_employees"]


def with_a_tool(spec):
    """Every door has an MCP face too: one tool that is no route, so that these specs are whole."""
    spec = copy.deepcopy(spec)
    if not spec["tools"]:
        spec["servers"][0]["tools"] = ["say_hello"]
        spec["tools"] = {"say_hello": tool("read", inputSchema={"type": "object", "properties": {}})}
    return spec


def door_a(change=None):
    spec, routes = with_a_tool(SPEC_A), dict(ROUTES_A)
    given = {"refusal": refusal_a, "accepts": accepts_a}
    if change:
        change(spec, routes, given)
    return NamedDoor(spec, {"say_hello": lambda call: "hello"}, routes=routes, **given)


def door_b():
    return NamedDoor(with_a_tool(SPEC_B), {"say_hello": lambda call: "hello"}, routes=ROUTES_B, refusal=refusal_b,
                     accepts=accepts_b)


def sales_of(app):
    return next(r.app for r in app.routes if getattr(r, "name", None) == "sales")


def one_door(change=None):
    """(a service with Alpha Desk alone, changed as a test needs it, and a client of it)."""
    app = create_app(make_env())
    door = door_a(change)
    install_door(sales_of(app), app.state.ctx, door)
    app.state.door = door  # the service holds its doors weakly
    return app, TestClient(app)


def with_doors(app):
    for door in (door_a(), door_b()):
        install_door(sales_of(app), app.state.ctx, door)
    return app


A, B = "/sales/alphadesk/rest", "/sales/betabox/rest"
THINGS, BOXES = f"{A}/api/v3/things", f"{B}/crm/objects/boxes"


@pytest.fixture(scope="module")
def app():
    return with_doors(create_app(make_env()))


@pytest.fixture()
def store(app):
    app.state.ctx.store.reset()
    forget()
    return app.state.ctx.store


@pytest.fixture()
def client(app, store):
    return TestClient(app)


def state(store):
    return digest(store.data), dict(store.counters)


def last(store):
    return store.calls[-1]


def basic(user, key=KEY):
    return {"Authorization": "Basic " + base64.b64encode(f"{user}:{key}".encode()).decode()}


def refused(reply, status, body_or_kind, says=None):
    assert reply.status_code == status, reply.text
    assert reply.headers["x-demo-data"] == "simulated"
    body = reply.json()
    assert "demo_data" not in body
    if "error" in body:
        assert body["error"] == body_or_kind, body
        if says is not None:
            assert body["description"] == says
    else:
        assert body["category"] == body_or_kind, body
        if says is not None:
            assert body["message"] == says
    return body


HOST = "http://testserver"


def post(client, url, content, kind="application/json", headers=H):
    return client.post(url, headers={**headers, "Content-Type": kind}, content=content)


def rpc(name, args=None, mid=1):
    return {"jsonrpc": "2.0", "id": mid, "method": "tools/call", "params": {"name": name, "arguments": args or {}}}
