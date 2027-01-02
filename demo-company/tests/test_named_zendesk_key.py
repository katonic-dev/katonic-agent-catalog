"""The company's key outside its credential, over every route and every tool of the Zendesk door: the call is refused before
anything of it is read, no piece of the key comes back, and nothing is written. The key has capitals and signs."""

import json
from urllib.parse import quote

import pytest
from fastapi.testclient import TestClient

from company_demo.named import load_spec
from company_demo.named.zendesk import DOOR
from conftest import create_app, make_env
from named_key_outside import KEY, SAYS, WITH_COMMA, message, no_piece, picture, piece_of, protocol_refused, shapes, tool_refused
from named_zendesk_second import MCP, READ, REST, basic

SPEC = load_spec("zendesk")
ROUTES, TOOLS = SPEC["api"]["routes"], SPEC["tools"]
H = {"X-API-Key": KEY}
IDS = {"ticket_id": 4153, "ticket_audit_id": 4153300001, "ticket_metric_id": 8004153, "ticket_field_id": 5000101,
       "user_id": 1002650, "organization_id": 3000601, "group_id": 4000001, "view_id": 6000002, "sla_policy_id": 7000001,
       "request_id": 4153, "article_id": 12000005, "section_id": 9000003, "category_id": 10000001, "chat_id": "CHT-4401",
       "locale": "en-gb"}
CHANGING = [name for name, one in ROUTES.items() if one["effect"] == "change"]
HEADERS = ("X-Demo-User", "Idempotency-Key", "Accept", "Content-Type")


def service(key):
    app = create_app(make_env(COMPANY_API_KEY=key))
    return TestClient(app), app.state.ctx.store


@pytest.fixture(scope="module")
def made():
    return service(KEY)


@pytest.fixture()
def client(made):
    return made[0]


@pytest.fixture()
def store(made):
    """The records, which must be the same after the test, and an empty list of calls."""
    kept = made[1]
    kept.calls.clear()
    before = picture(kept)
    yield kept
    assert picture(kept) == before


def path_of(name, **other):
    return "/" + ROUTES[name]["path"].format(**{**IDS, **other})


def in_the_help_centre(name):
    return ROUTES[name]["path"].startswith(("api/v2/help_center/", "api/v2/guide/"))


def refused(key, reply, store, name, place):
    """The layout of a bad value without a value: the place stands where the name of the parameter would."""
    body = {"errors": {place: [SAYS]}} if in_the_help_centre(name) else {
        "error": f"Invalid {place} parameter", "description": SAYS}
    assert (reply.status_code, reply.json()) == (400, body), reply.request.url
    listed = store.calls[-1]
    assert (listed["operation"], listed["outcome"], listed["status"], listed["reason"]) == (name, "refused", 400, SAYS)
    no_piece(key, reply, store)
    store.calls.clear()


def call(client, name, url=None, **sent):
    sent["headers"] = {**H, **sent.get("headers", {})}
    return client.request(ROUTES[name]["method"], url or REST + path_of(name), **sent)


def needed(name):
    return {"query": "type:ticket"} if name == "ListSearchResults" else {}


# ------------------------------------------------------------------ the routes
@pytest.mark.parametrize("name", ROUTES)
def test_the_key_in_the_query_of_every_route(client, store, name):
    record = ROUTES[name]
    names = [*(record["query"] or {}).get("properties", {}), *(record.get("not_served") or {}), "page[odd]", "unknown",
             "include[]", "effects", "user"]
    pages = [{}, {"page": 2}, {"page[size]": 1}] if record.get("paging") else [{}]
    for shape in shapes(KEY):
        for page in pages:
            for one in names:
                refused(KEY, call(client, name, params={**needed(name), **page, one: shape}), store, name, "query")
            for one in (shape, f"page[{shape}]"):  # as the name of a parameter
                refused(KEY, call(client, name, params={**needed(name), **page, one: "1"}), store, name, "query")


@pytest.mark.parametrize("name", ROUTES)
def test_the_key_in_every_value_of_a_path_and_in_every_header(client, store, name):
    for shape in shapes(KEY):
        for value in (ROUTES[name].get("params") or {}).get("properties", {}):
            for base in (REST, READ.removesuffix("/api/v2")):
                url = base + path_of(name, **{value: quote(shape, safe="")})
                reply = call(client, name, url)
                # with the key in it the path may fit another route or none, so the layout is looked at by its sentence
                assert reply.status_code == 400 and SAYS in reply.text, url
                assert (store.calls[-1]["reason"], store.calls[-1]["outcome"]) == (SAYS, "refused")
                no_piece(KEY, reply, store)
                store.calls.clear()
        for header in HEADERS:
            refused(KEY, call(client, name, headers={header: shape}), store, name, "header")


def test_the_host_name_of_the_address_is_not_looked_at():
    """The links of an answer carry the name the caller reached the service by. It is no secret, and it is not searched."""
    key = "Hq7xk2Vb9wLm4Tz8"
    client, store = service(key)
    reply = client.get(f"{REST}/api/v2/tickets?per_page=1", headers={"X-API-Key": key, "Host": "hq7xk2vb9wlm4tz8.example"})
    assert reply.status_code == 200
    assert reply.json()["next_page"].startswith("http://hq7xk2vb9wlm4tz8.example/support/zendesk/rest/api/v2/tickets.json?")
    assert not piece_of(key, json.dumps(store.calls, default=str))  # the list of calls does not keep the name


@pytest.mark.parametrize("name", CHANGING)
def test_the_key_in_the_body_of_every_route_that_changes(client, store, name):
    fields = ROUTES[name]["body"]["properties"]
    [wrapper] = [one for one, schema in fields.items() if schema.get("properties")]
    for shape in shapes(KEY):
        bodies = [{one: shape} for one in fields]
        bodies += [{shape: 1}, shape, [shape], {wrapper: {shape: 1}}, {wrapper: [[{"a": shape}]]}]
        bodies += [{wrapper: {one: value}} for one in fields[wrapper]["properties"] for value in (shape, [shape], {"a": [shape]})]
        for body in bodies:
            refused(KEY, call(client, name, json=body), store, name, "body")


def test_the_user_part_of_basic_is_looked_at_and_the_password_is_the_credential(client, store, caplog):
    for shape in shapes(KEY):
        for more in (basic(f"{shape}/token", KEY), {**basic(f"{shape}/token", "x"), **H}, {**basic(shape, "x"), **H}):
            refused(KEY, client.get(f"{REST}/api/v2/tickets", headers=more), store, "ListTickets", "header")
        # without /token the form does not fit, so the key check itself refuses, and repeats nothing either
        reply = client.get(f"{REST}/api/v2/tickets", headers=basic(shape, KEY))
        assert (reply.status_code, reply.json()) == (401, {"error": "Couldn't authenticate you"})
        no_piece(KEY, reply, store)
    assert not piece_of(KEY, caplog.text)
    for good in (basic("EMP-3384/token", KEY), {"Authorization": f"Bearer {KEY}"}, {**basic("EMP-3384/token", KEY), **H}):
        assert client.get(f"{REST}/api/v2/tickets/4101", headers=good).status_code == 200


@pytest.mark.parametrize("sent", ["%51z7-Wk9_Vx3%2BRj5%2FTn8%3D", "Qz7-Wk9_Vx3+Rj5/Tn8=", quote(quote(KEY, safe=""), safe=""),
                                  "a" + "".join(f"%{ord(sign):02x}" for sign in KEY.lower())])
def test_the_key_is_found_however_it_is_written_in_an_address(client, store, sent):
    """With another letter behind a percent sign, with none (+ is a space then), and with percent signs of percent signs."""
    for path, place in ((f"/api/v2/tickets?external_id={sent}&page=2", "query"), (f"/api/v2/tickets?{sent}", "query")):
        refused(KEY, client.get(REST + path, headers=H), store, "ListTickets", place)
    reply = client.get(f"{REST}/api/v2/tickets/{sent}", headers=H)
    assert reply.status_code == 400 and store.calls[-1]["reason"] == SAYS
    no_piece(KEY, reply, store)


def test_a_key_with_a_comma_is_refused_before_a_list_is_cut():
    client, store = service(WITH_COMMA)
    before = picture(store)
    for name, one in (("ListTickets", "include"), ("ListRequests", "status"), ("ListArticles", "label_names")):
        for shape in shapes(WITH_COMMA):
            reply = client.get(REST + path_of(name), headers={"X-API-Key": WITH_COMMA}, params={one: shape})
            refused(WITH_COMMA, reply, store, name, "query")
    assert picture(store) == before


# ------------------------------------------------------------------ where the refusal stands among the others
def test_it_comes_after_the_key_and_before_everything_else(client, store):
    url = f"{REST}/api/v2/tickets?external_id={quote(KEY)}"
    for headers in ({}, {"X-API-Key": "wrong"}):  # whoever has not the key learns nothing
        reply = client.get(url, headers=headers)
        assert reply.status_code == 401 and SAYS not in reply.text and not store.calls
    everything = f"/api/v2/tickets?external_id={quote(KEY, safe='')}&user=EMP-9999&effects=fly&page=x&page[size]=0"
    refused(KEY, client.get(REST + everything, headers=H), store, "ListTickets", "query")
    refused(KEY, client.post(READ + "/tickets?effects=fly", headers=H, json={KEY: 1}), store, "CreateTicket", "body")
    reply = client.get(f"{REST}/api/v2/nowhere?a={quote(KEY, safe='')}", headers=H)
    assert (reply.status_code, reply.json()) == (400, {"error": "Invalid query parameter", "description": SAYS})
    no_piece(KEY, reply, store)


def test_a_body_that_cannot_be_read_keeps_its_own_refusal(client, store):
    url = f"{REST}/api/v2/tickets"
    for content, status, title in ((f'{{"ticket": "{KEY}"', 400, "Invalid JSON"),
                                   (f'{{"a": "{KEY}"}}'.encode() + b" " * (5 * 1024 * 1024), 413, "Request too large")):
        reply = client.post(url, headers=H, content=content)
        assert (reply.status_code, reply.json()["error"]["title"]) == (status, title)
        no_piece(KEY, reply, store)
        # the address is read all the same, before the body
        refused(KEY, client.post(url, headers=H, params={"a": KEY}, content=content), store, "CreateTicket", "query")


def test_a_repeated_write_whose_key_is_the_company_s_key_is_not_kept(client, store):
    reply = call(client, "CreateTicket", headers={"Idempotency-Key": KEY}, json={"ticket": {}})
    refused(KEY, reply, store, "CreateTicket", "header")
    assert not DOOR.kept.get(store)


# ------------------------------------------------------------------ the tools
def arguments(name):
    return DOOR.tools[name]["inputSchema"].get("properties", {})


@pytest.mark.parametrize("name", TOOLS)
def test_the_key_in_every_argument_of_every_tool(client, store, name):
    ids = {**IDS, "query": "type:ticket", "execution_id": "1", "tool_name": "check_execution", "ticket": {}, "article": {},
           "translation": {}}
    least = {one: ids[one] for one in DOOR.tools[name]["inputSchema"].get("required", [])}
    pages = ({}, {"page": 2}) if "page" in arguments(name) else ({},)
    for shape in shapes(KEY):
        for page in pages:
            for one in arguments(name):
                for value in (shape, [shape], {"size": 1, "after": shape}, {shape: 1}):
                    reply = client.post(MCP, headers=H, json=message(name, {**least, **page, one: value}))
                    tool_refused(KEY, reply, store, name)
                    store.calls.clear()
        tool_refused(KEY, client.post(MCP, headers=H, json=message(name, {**least, shape: 1})), store, name)
        for query in ({"user": shape}, {"effects": shape}, {shape: "1"}):
            tool_refused(KEY, client.post(MCP, headers=H, params=query, json=message(name, least)), store, name)
        store.calls.clear()


def test_the_key_in_the_name_of_a_tool_and_of_a_method(client, store):
    for address in (MCP, "/support/zendesk/integrations/mcp", "/support/zendesk"):
        for shape in shapes(KEY):
            protocol_refused(KEY, client.post(address, headers=H, json=message(shape, {})), store)
            protocol_refused(KEY, client.post(address, headers=H, json={"jsonrpc": "2.0", "id": 1, "method": shape}), store)
    assert store.calls == []


# ------------------------------------------------------------------ what is no such call
def test_a_call_with_the_key_in_its_credential_alone_is_answered(client, store):
    assert client.get(f"{REST}/api/v2/tickets", headers=H, params={"external_id": "TKT-4101", "page": 2}).status_code == 200
    # a piece of the key is not the key, but the key without the = at its end counts as the key
    for sent, status in ((KEY[:-2], 200), (KEY[:-1], 400)):
        assert client.get(f"{REST}/api/v2/tickets", headers=H, params={"external_id": sent}).status_code == status
