"""The MCP side of the Zendesk door as a whole: the 34 tools against the spec, every tool that reads against its route, the
three tools with code of their own, and the refusals a tool gives. The arguments are written out from the brief."""

import asyncio
import json
import threading
import time

import httpx
import pytest
import uvicorn
from fastapi.testclient import TestClient
from mcp import ClientSession
from mcp.client.sse import sse_client
from mcp.client.streamable_http import streamable_http_client

from company_demo.named import load_spec
from company_demo.named.zendesk import pending
from company_demo.named.zendesk.tools import HANDLERS
from conftest import H, KEY, create_app, free_port, make_env
from named_zendesk_second import AGENT, API, MCP, last, tool

DOOR = "/support/zendesk"
VENDORS = f"{DOOR}/integrations/mcp"
SPEC = load_spec("zendesk")
SERVER = SPEC["servers"][0]
TOOLS = SPEC["tools"]
CHANGING = ("C_helpcenter_createArticle", "C_helpcenter_updateArticle", "C_helpcenter_updateTranslation",
            "C_tickets_createTicket", "C_tickets_updateTicket")
READING = [name for name in SERVER["tools"] if name not in CHANGING]
OWN = ("C_incidents_list_active_incidents", "check_execution", "resolve_tool_schema")
ZPA = "C_zendesk-public-api_"

# The recorded arguments of the 31 tools that are routes (section 10 of the brief). ! marks one that is needed.
ARGUMENTS = {
    "C_helpcenter_createArticle": "!locale:text !section_id:number !article:object notify_subscribers:yes",
    "C_helpcenter_listArticles":
        "locale:text include:texts label_names:texts sort_by:text sort_order:text start_time:number page:page "
        "per_page:number",
    "C_helpcenter_listCategories": "locale:text sort_by:text sort_order:text page:page per_page:number",
    "C_helpcenter_listSections": "locale:text include:texts sort_by:text sort_order:text page:page per_page:number",
    "C_helpcenter_showArticle": "!article_id:number locale:text include:texts",
    "C_helpcenter_updateArticle": "!article_id:number locale:text !article:object",
    "C_helpcenter_updateTranslation": "!article_id:number !locale:text !translation:object",
    "C_tickets_createTicket": "!ticket:object include:texts",
    "C_tickets_getTicketById": "!ticket_id:number include:texts",
    "C_tickets_updateTicket": "!ticket_id:number !ticket:object",
    "C_users_getUserById": "!user_id:number include:texts",
    "C_zendesk-public-api_get_chat": "!chat_id:text",
    "C_zendesk-public-api_get_talk_account_overview": "",
    "C_zendesk-public-api_get_talk_current_queue_activity": "",
    "C_zendesk-public-api_list_chats": "ids:texts",
    "C_zendesk-public-api_list_groups": "exclude_deleted:yes include:texts sort:text page:page per_page:number",
    "C_zendesk-public-api_list_macros":
        "access:text active:yes category:number group_id:number only_viewable:yes sort:text sort_by:text "
        "sort_order:text page:page per_page:number",
    "C_zendesk-public-api_list_organizations": "sort:text page:page per_page:number",
    "C_zendesk-public-api_list_queues": "",
    "C_zendesk-public-api_list_requests":
        "include:texts sort_by:text sort_order:text status:texts page:page per_page:number",
    "C_zendesk-public-api_list_satisfaction_ratings":
        "score:text start_time:number end_time:number sort:text page:page per_page:number",
    "C_zendesk-public-api_list_search_results":
        "!query:text include:text sort_by:text sort_order:text page:number per_page:number",
    "C_zendesk-public-api_list_slapolicies": "",
    "C_zendesk-public-api_list_ticket_audits": "page:cursor",
    "C_zendesk-public-api_list_ticket_metrics": "sort:text page:page per_page:number",
    "C_zendesk-public-api_list_tickets":
        "external_id:text include:texts sort:text sort_by:text sort_order:text support_type_scope:text page:page "
        "per_page:number",
    "C_zendesk-public-api_list_tickets_from_view":
        "!view_id:number sort_by:text sort_order:text page:page per_page:number",
    "C_zendesk-public-api_list_users":
        "external_id:text include:texts sort:text role:texts page:page per_page:number",
    "C_zendesk-public-api_list_views":
        "access:text active:yes group_id:number sort:text sort_by:text sort_order:text page:page per_page:number",
    "C_zendesk-public-api_show_request": "!request_id:number include:texts",
    "C_zendesk-public-api_show_ticket_metrics": "!ticket_metric_id:number",
}
_PAGE = {"size": "integer", "after": "string", "before": "string"}
_KINDS = {"text": {"string"}, "number": {"integer"}, "yes": {"boolean"}, "object": {"object"}, "texts": {"array of string"},
          "page": {"integer", "object"}, "cursor": {"object"}}

# For every tool that is a route: arguments that find something, and the call of the route that they stand for.
# None stands for the three lists and the request that are empty by nature (section 4.8 of the brief).
CALLS = [
    ("C_helpcenter_listArticles", {"sort_by": "title", "locale": "en-gb", "per_page": 7, "include": ["sections", "users"]},
     "/help_center/en-gb/articles?sort_by=title&include=sections,users&per_page=7", "articles"),
    ("C_helpcenter_listArticles", {"page": {"size": 5}}, "/help_center/articles?page[size]=5", "articles"),
    ("C_helpcenter_listCategories", {}, "/help_center/categories", "categories"),
    ("C_helpcenter_listCategories", {"locale": "en-gb"}, "/help_center/en-gb/categories", "categories"),
    ("C_helpcenter_listSections", {"sort_order": "desc"}, "/help_center/sections?sort_order=desc", "sections"),
    ("C_helpcenter_listSections", {"locale": "en-gb", "page": 2, "per_page": 4},
     "/help_center/en-gb/sections?page=2&per_page=4", "sections"),
    ("C_helpcenter_showArticle", {"article_id": 12000005}, "/help_center/articles/12000005", "article"),
    ("C_helpcenter_showArticle", {"article_id": 12000005, "locale": "en-gb", "include": ["sections"]},
     "/help_center/en-gb/articles/12000005?include=sections", "article"),
    ("C_tickets_getTicketById", {"ticket_id": 4153, "include": ["users", "groups"]},
     "/tickets/4153?include=users,groups", "ticket"),
    ("C_users_getUserById", {"user_id": 1002650}, "/users/1002650", "user"),
    (f"{ZPA}get_chat", {"chat_id": "CHT-4401"}, "/chat/chats/CHT-4401", "history"),
    (f"{ZPA}get_talk_account_overview", {}, "/channels/voice/stats/account_overview", "account_overview"),
    (f"{ZPA}get_talk_current_queue_activity", {}, "/channels/voice/stats/current_queue_activity", "current_queue_activity"),
    (f"{ZPA}list_chats", {"ids": ["CHT-4401", "CHT-4405"]}, "/chat/chats?ids=CHT-4401,CHT-4405", None),
    (f"{ZPA}list_chats", {}, "/chat/chats", "chats"),
    (f"{ZPA}list_groups", {"exclude_deleted": True, "include": ["users"]}, "/groups?exclude_deleted=true&include=users",
     "groups"),
    (f"{ZPA}list_macros", {"active": True}, "/macros?active=true", None),
    (f"{ZPA}list_organizations", {"page": {"size": 3}, "sort": "-id"}, "/organizations?page[size]=3&sort=-id",
     "organizations"),
    (f"{ZPA}list_queues", {}, "/queues", None),
    (f"{ZPA}list_requests", {"status": ["open", "new"]}, "/requests?status=open,new", None),
    (f"{ZPA}list_satisfaction_ratings", {"score": "good"}, "/satisfaction_ratings?score=good", None),
    (f"{ZPA}list_search_results", {"query": 'type:ticket status<solved delivery', "include": "tickets(users)"},
     "/search?query=type:ticket status<solved delivery&include=tickets(users)", "results"),
    (f"{ZPA}list_slapolicies", {}, "/slas/policies", "sla_policies"),
    (f"{ZPA}list_ticket_audits", {"page": {"size": 9}}, "/ticket_audits?page[size]=9", "audits"),
    (f"{ZPA}list_ticket_metrics", {"per_page": 5, "page": 3}, "/ticket_metrics?per_page=5&page=3", "ticket_metrics"),
    (f"{ZPA}list_tickets", {"sort_by": "status", "sort_order": "desc", "include": ["organizations"]},
     "/tickets?sort_by=status&sort_order=desc&include=organizations", "tickets"),
    (f"{ZPA}list_tickets", {"external_id": "TKT-4101"}, "/tickets?external_id=TKT-4101", "tickets"),
    (f"{ZPA}list_tickets_from_view", {"view_id": 6000011, "page": {"size": 4}}, "/views/6000011/tickets?page[size]=4",
     "tickets"),
    (f"{ZPA}list_users", {"role": ["agent", "admin"]}, "/users?role[]=agent&role[]=admin", "users"),
    (f"{ZPA}list_views", {"access": "shared"}, "/views?access=shared", "views"),
    (f"{ZPA}show_ticket_metrics", {"ticket_metric_id": 8004153}, "/ticket_metrics/8004153", "ticket_metric"),
]
# One call of every such tool that the route refuses, with the call of the route.
REFUSED = [
    ("C_helpcenter_listArticles", {"locale": "fr"}, "/help_center/fr/articles"),
    ("C_helpcenter_listCategories", {"per_page": 0}, "/help_center/categories?per_page=0"),
    ("C_helpcenter_listSections", {"sort_by": "colour"}, "/help_center/sections?sort_by=colour"),
    ("C_helpcenter_showArticle", {"article_id": 5}, "/help_center/articles/5"),
    ("C_tickets_getTicketById", {"ticket_id": 4101, "include": ["brands"]}, "/tickets/4101?include=brands"),
    ("C_users_getUserById", {"user_id": 4101}, "/users/4101"),
    (f"{ZPA}get_chat", {"chat_id": "TKT-4101"}, "/chat/chats/TKT-4101"),
    (f"{ZPA}list_groups", {"sort": "colour", "page": {"size": 2}}, "/groups?sort=colour&page[size]=2"),
    (f"{ZPA}list_macros", {"access": "nobody"}, "/macros?access=nobody"),
    (f"{ZPA}list_organizations", {"page": {"size": 101}}, "/organizations?page[size]=101"),
    (f"{ZPA}list_requests", {"status": ["lost"]}, "/requests?status=lost"),
    (f"{ZPA}list_satisfaction_ratings", {"score": "splendid"}, "/satisfaction_ratings?score=splendid"),
    (f"{ZPA}list_search_results", {"query": "colour:red"}, "/search?query=colour:red"),
    (f"{ZPA}list_ticket_audits", {"page": {"size": 101}}, "/ticket_audits?page[size]=101"),
    (f"{ZPA}list_ticket_metrics", {"per_page": -1}, "/ticket_metrics?per_page=-1"),
    (f"{ZPA}list_tickets", {"page": {"size": 5, "after": "nothing"}}, "/tickets?page[size]=5&page[after]=nothing"),
    (f"{ZPA}list_tickets_from_view", {"view_id": 6000099}, "/views/6000099/tickets"),
    (f"{ZPA}list_users", {"role": ["owner"]}, "/users?role=owner"),
    (f"{ZPA}list_views", {"access": "nobody"}, "/views?access=nobody"),
    (f"{ZPA}show_request", {"request_id": 4101}, "/requests/4101"),
    (f"{ZPA}show_ticket_metrics", {"ticket_metric_id": 4101}, "/ticket_metrics/4101"),
]
FOR_CHANGES = {
    "C_helpcenter_createArticle": {"locale": "en-gb", "section_id": 9000003, "article": {"title": "A title"}},
    "C_helpcenter_updateArticle": {"article_id": 12000005, "article": {"section_id": 9000004}},
    "C_helpcenter_updateTranslation": {"article_id": 12000005, "locale": "en-gb", "translation": {"draft": True}},
    "C_tickets_createTicket": {"ticket": {"comment": {"body": "A text"}}},
    "C_tickets_updateTicket": {"ticket_id": 4101, "ticket": {"priority": "high"}}}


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


def rpc(client, method, params=None, address=MCP):
    reply = client.post(address, headers=H, json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}})
    assert reply.status_code == 200, reply.text
    return reply.json()["result"]


def listed(client, address=MCP):
    return rpc(client, "tools/list", address=address)["tools"]


def routes_of(name):
    route = TOOLS[name].get("route") or []
    return [route] if isinstance(route, str) else [one["route"] for one in route]


# ------------------------------------------------------------------ the list
def test_the_34_tools_in_the_order_of_the_spec_with_their_descriptions(client):
    for address in (MCP, VENDORS, DOOR):
        tools = listed(client, address)
        assert [one["name"] for one in tools] == SERVER["tools"] and len(tools) == 34, address
        assert [one["description"] for one in tools] == [TOOLS[name]["description"] for name in SERVER["tools"]]


def test_the_29_that_read_and_the_hints_of_all(client):
    assert {name for name, one in TOOLS.items() if one["effect"] == "change"} == set(CHANGING)
    for address in (f"{MCP}?effects=read", f"{VENDORS}?effects=read"):
        assert [one["name"] for one in listed(client, address)] == READING and len(READING) == 29
    for one in listed(client):
        assert one["annotations"]["readOnlyHint"] is (one["name"] in READING), one["name"]
        assert one["annotations"]["openWorldHint"] is False
        assert one["annotations"].get("destructiveHint", False) is (one["name"] in CHANGING)


def test_31_tools_are_routes_and_three_have_code_of_their_own():
    assert set(HANDLERS) == set(OWN) == {name for name in TOOLS if not TOOLS[name].get("route")}
    assert set(ARGUMENTS) == set(TOOLS) - set(OWN)
    answering = [route for name in TOOLS for route in routes_of(name)]
    assert len(answering) == len(set(answering)) == 36 and len(SPEC["api"]["routes"]) == 58
    assert sorted(name for name in TOOLS if len(routes_of(name)) == 2) == [
        "C_helpcenter_listArticles", "C_helpcenter_listCategories", "C_helpcenter_listSections", "C_helpcenter_showArticle",
        "C_helpcenter_updateArticle"]


def kinds(schema):
    """What a schema takes, in the words of the brief's table. An array says what it holds."""
    options = schema.get("anyOf") or schema.get("oneOf") or [schema]
    found = set()
    for one in options:
        for kind in [one["type"]] if isinstance(one["type"], str) else one["type"]:
            found.add(f"array of {one['items']['type']}" if kind == "array" else kind)
    return found


def test_the_arguments_of_the_31_against_the_table_of_the_brief(client):
    schemas = {one["name"]: one["inputSchema"] for one in listed(client)}
    for name, written in ARGUMENTS.items():
        expected = dict(word.lstrip("!").split(":") for word in written.split())
        schema = schemas[name]
        assert schema["type"] == "object" and schema["additionalProperties"] is False, name
        assert set(schema["properties"]) == set(expected), name
        assert set(schema.get("required", [])) == {word[1:].split(":")[0] for word in written.split() if word[0] == "!"}, name
        for argument, kind in expected.items():
            held = schema["properties"][argument]
            assert kinds(held) == _KINDS[kind], (name, argument, held)
            if kind in ("page", "cursor"):
                page = next(one for one in held.get("anyOf") or held.get("oneOf") or [held] if one["type"] == "object")
                assert {key: one["type"] for key, one in page["properties"].items()} == _PAGE, name


def test_the_arguments_of_the_three_others(client):
    schemas = {one["name"]: one["inputSchema"] for one in listed(client)}
    for name in OWN:
        assert schemas[name] == TOOLS[name]["inputSchema"], name
    assert schemas["check_execution"]["required"] == ["execution_id"]
    assert schemas["resolve_tool_schema"]["required"] == ["tool_name"]


def test_the_server_s_own_words_at_the_start(client):
    started = rpc(client, "initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                         "clientInfo": {"name": "test", "version": "1"}})
    assert started["serverInfo"]["name"] == "zendesk-integrations" and started["serverInfo"]["version"] == "0"
    assert SERVER["server_info_published"] is False and SERVER["real_address"] == "https://mcp.zendesk.com/integrations/mcp"


def test_the_page_of_the_door_names_both_addresses_and_needs_no_key(client):
    about = client.get(DOOR)
    assert about.status_code == 200 and KEY not in about.text
    api = about.json()["api"]
    assert api["address"].endswith(f"{DOOR}/rest") and api["read_address"].endswith(f"{DOOR}/rest-read")
    assert len(api["routes"]) == 58


# ------------------------------------------------------------------ every tool that reads
def test_the_calls_cover_every_tool_that_reads():
    assert {row[0] for row in CALLS} | {f"{ZPA}show_request", *OWN} == set(READING)
    without_a_refusal = {f"{ZPA}{name}" for name in (
        "get_talk_account_overview", "get_talk_current_queue_activity", "list_chats", "list_queues", "list_slapolicies")}
    assert {row[0] for row in REFUSED} == set(READING) - set(OWN) - without_a_refusal  # those five take no value that is bad


@pytest.mark.parametrize("name, args, path, holds", CALLS, ids=[f"{row[0]}-{n}" for n, row in enumerate(CALLS)])
def test_a_tool_answers_as_its_route(client, store, name, args, path, holds):
    route = client.get(API + path, headers=H)
    assert route.status_code == 200, route.text
    assert tool(client, name, args) == (False, route.json())
    assert last(store)["operation"] == name and last(store)["outcome"] == "answered"
    if holds:
        assert route.json()[holds], name
    assert tool(client, name, dict(reversed(args.items()))) == (False, route.json())  # in any order of the arguments


@pytest.mark.parametrize("name, args, path", REFUSED, ids=[row[0] for row in REFUSED])
def test_a_tool_refuses_as_its_route(client, store, name, args, path):
    route = client.get(API + path, headers=H)
    assert 400 <= route.status_code < 500, route.text
    assert tool(client, name, args) == (True, route.json())
    assert last(store)["operation"] == name and last(store)["outcome"] == "refused" and last(store)["reason"]


# ------------------------------------------------------------------ the three with code of their own
def test_no_disturbance_of_the_vendor_s_service(client):
    empty = (False, {"data": [], "included": []})
    assert tool(client, "C_incidents_list_active_incidents") == empty
    wanted = TOOLS["C_incidents_list_active_incidents"]["inputSchema"]["properties"]
    assert tool(client, "C_incidents_list_active_incidents", {name: "tarnwell" for name in wanted}) == empty


def test_no_execution_is_ever_running(client, store):
    says = "No tool of this door starts an execution: every call answers at once, so there is nothing to ask about."
    for given in ("1", "", "TKT-4101"):
        assert tool(client, "check_execution", {"execution_id": given}) == (
            True, {"error": "RecordNotFound", "description": says})
        assert last(store)["reason"] == says and last(store)["outcome"] == "refused"


def test_the_schema_of_every_tool_as_the_list_has_it(client):
    for one in listed(client):  # also the five that change, and at the address that only reads
        for address in (MCP, f"{MCP}?effects=read"):
            assert tool(client, "resolve_tool_schema", {"tool_name": one["name"]}, address) == (
                False, {"tool_name": one["name"], "input_schema": one["inputSchema"]}), one["name"]


def test_the_schema_of_a_tool_that_is_not_there(client, store):
    def refused(given, shown):
        says = f"This door has no tool {shown}. tools/list gives the names."
        assert tool(client, "resolve_tool_schema", {"tool_name": given}) == (
            True, {"error": "RecordNotFound", "description": says})
        assert last(store)["reason"] == says

    refused("createTicket", "createTicket")
    refused("ListTickets", "ListTickets")          # a route is no tool
    refused("x" * 101, "x" * 100 + "...")
    refused(f"a{KEY}b", "a***b")
    refused("x" * 95 + KEY, "x" * 95 + "***")      # the key goes before the cut, so no part of it is left


# ------------------------------------------------------------------ who may ask, and what is refused in a plain sentence
def test_somebody_without_a_seat_is_refused_by_every_tool(client):
    args = {**FOR_CHANGES, **{name: args for name, args, _, _ in CALLS}, f"{ZPA}show_request": {"request_id": 1},
            "check_execution": {"execution_id": "1"}, "resolve_tool_schema": {"tool_name": "check_execution"},
            "C_incidents_list_active_incidents": {}}
    assert set(args) == set(TOOLS)
    for name, given in args.items():
        for who in ("CNT-2601", "EMP-9999"):
            assert tool(client, name, given, f"{MCP}?user={who}") == (True, {"error": "Couldn't authenticate you"}), name


def test_the_tools_of_the_administrator(client):
    closed = {name for name, args, _, _ in CALLS if tool(client, name, args, f"{MCP}?user={AGENT}")[0]}
    assert closed == {ZPA + name for name in ("get_chat", "list_chats", "list_queues", "list_satisfaction_ratings",
                                              "list_slapolicies", "list_ticket_audits")}


def test_an_argument_a_tool_does_not_have(client, store):
    args = {**FOR_CHANGES, **{name: args for name, args, _, _ in CALLS}, f"{ZPA}show_request": {"request_id": 1},
            "check_execution": {"execution_id": "1"}, "resolve_tool_schema": {"tool_name": "x"},
            "C_incidents_list_active_incidents": {}}
    for name in TOOLS:
        refused, says = tool(client, name, {**args[name], "colour": "red"})
        assert refused and isinstance(says, str) and "colour" in says, (name, says)
        assert last(store)["outcome"] == "refused"


def test_a_needed_argument_that_is_missing(client):
    needed = [name for name, words in ARGUMENTS.items() if "!" in words]
    for name in needed:
        if name in CHANGING or name == f"{ZPA}list_search_results":
            continue
        assert tool(client, name) == (True, f"Missing argument {ARGUMENTS[name].split(':')[0][1:]}."), name
    assert tool(client, "check_execution") == (True, "Missing argument execution_id.")
    assert tool(client, "resolve_tool_schema") == (True, "Missing argument tool_name.")
    route = client.get(f"{API}/search", headers=H)  # not in the path, so it is refused as the route refuses it
    assert tool(client, f"{ZPA}list_search_results") == (True, route.json()) and "query" in route.text


def test_the_company_s_key_is_no_id(client):
    for name, argument, key in (("C_tickets_getTicketById", "ticket_id", "TKT-4101"),
                                ("C_users_getUserById", "user_id", "CNT-2601"),
                                ("C_helpcenter_showArticle", "article_id", "KB-5"),
                                (f"{ZPA}list_tickets_from_view", "view_id", "TEAM-1")):
        assert tool(client, name, {argument: key}) == (True, {"error": "RecordNotFound", "description": "Not found"}), name


# ------------------------------------------------------------------ the tools that change: part two
def waiting():
    """The tools whose routes all stand in PART_TWO. When part two is built the tuple is empty, and so is this."""
    return [name for name in SERVER["tools"] if routes_of(name) and set(routes_of(name)) <= set(pending.PART_TWO)]


def test_a_tool_of_part_two_says_that_it_is_not_built(client, store):
    assert set(waiting()) <= set(CHANGING)
    for name in waiting():
        assert tool(client, name, FOR_CHANGES[name]) == (True, {"error": {
            "title": "Internal error", "message": "This route is part two and is not built yet."}}), name


def test_a_tool_that_changes_is_refused_where_only_reading_is_open(client, store):
    for name in CHANGING:
        refused, says = tool(client, name, FOR_CHANGES[name], f"{MCP}?effects=read")
        assert refused and name in says and "lists only the tools that read" in says, name


# ------------------------------------------------------------------ a real MCP client
@pytest.fixture(scope="module")
def live():
    port = free_port()
    server = uvicorn.Server(uvicorn.Config(create_app(make_env()), host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    for _ in range(200):
        if server.started:
            break
        time.sleep(0.05)
    assert server.started, "the local server did not start within 10 seconds"
    yield f"http://127.0.0.1:{port}"
    server.should_exit = True
    thread.join(5)


async def _session(streams):
    async with ClientSession(streams[0], streams[1]) as session:
        started = await session.initialize()
        return started, (await session.list_tools()).tools, await session.call_tool(
            "C_tickets_getTicketById", {"ticket_id": 4101})


async def _over_http(url):
    async with httpx.AsyncClient(headers={"X-API-Key": KEY}) as http:
        async with streamable_http_client(url, http_client=http) as streams:
            return await _session(streams)


async def _over_sse(url):
    async with sse_client(url, headers={"X-API-Key": KEY}) as streams:
        return await _session(streams)


@pytest.mark.parametrize("over, path", [(_over_http, "mcp"), (_over_http, "integrations/mcp"), (_over_sse, "sse"),
                                        (_over_sse, "integrations/mcp/sse")])
@pytest.mark.parametrize("query, count", [("", 34), ("?effects=read", 29)])
def test_a_real_client_on_every_address(live, over, path, query, count):
    started, tools, answer = asyncio.run(asyncio.wait_for(over(f"{live}{DOOR}/{path}{query}"), 60))
    assert started.server_info.name == "zendesk-integrations"
    assert [one.name for one in tools] == (SERVER["tools"] if count == 34 else READING) and len(tools) == count
    assert answer.is_error is False
    assert json.loads(answer.content[0].text)["ticket"]["external_id"] == "TKT-4101"
