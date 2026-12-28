"""The reading side of the Zendesk door as a whole: that nothing it answers changes a record, and what all 52 routes have in
common. One record type at a time stands in the other files; here every rule goes over every route the spec names."""

import json
import re

import pytest
from fastapi.testclient import TestClient

from company_demo.named import load_spec
from company_demo.store import digest
from conftest import H, KEY, create_app, make_env
from named_zendesk_second import AGENT, API, HOST, MCP, READ, ask, last, tool

SPEC = load_spec("zendesk")
ROUTES = {name: route for name, route in SPEC["api"]["routes"].items() if route["effect"] == "read"}
PLACES = {"ticket_id": 4153, "ticket_audit_id": 4153300001, "ticket_metric_id": 8004153, "view_id": 6000002,
          "locale": "en-gb", "sla_policy_id": 7000001, "request_id": 4153, "article_id": 12000005, "section_id": 9000003,
          "category_id": 10000001, "chat_id": "CHT-4401", "user_id": 1002650, "organization_id": 3000601,
          "group_id": 4000001, "ticket_field_id": 5000101}
NEVER_FOUND = "ShowRequest"  # an employee made no request, so its good answer is 404
ADMINISTRATORS = {"ListTicketAudits", "ListSLAPolicies", "ShowSLAPolicy", "ListQueues", "ListSatisfactionRatings",
                  "ListChats", "ShowChat", "ListPermissionGroups"}
NUMBERED = {"count", "next_page", "previous_page"}
# What stands at the top of the answer of each route, side data left out. + marks the fields of a numbered list.
TOP = {
    "ListTickets": "tickets +", "ShowTicket": "ticket", "ListTicketComments": "comments +",
    "ListAuditsForTicket": "audits +", "ShowTicketAudit": "audit", "ShowTicketMetricsByTicket": "ticket_metric",
    "ListTicketAudits": "audits after_url after_cursor before_url before_cursor", "ListTicketMetrics": "ticket_metrics +",
    "ShowTicketMetrics": "ticket_metric", "ListTicketFields": "ticket_fields +", "ShowTicketField": "ticket_field",
    "ListUsers": "users +", "ShowUser": "user", "ShowCurrentUser": "user", "ListOrganizations": "organizations +",
    "ShowOrganization": "organization", "ListGroups": "groups +", "ShowGroupById": "group", "ListViews": "views +",
    "ShowView": "view", "ListTicketsFromView": "tickets +", "ListMacros": "macros +", "ListSLAPolicies": "sla_policies +",
    "ShowSLAPolicy": "sla_policy", "ListQueues": "queues", "ListRequests": "requests +", "ShowRequest": "error description",
    "ListSatisfactionRatings": "satisfaction_ratings +", "ListSearchResults": "results facets +", "ListArticles": "articles +",
    "ListArticlesByLocale": "articles +", "ShowArticle": "article", "ShowArticleByLocale": "article",
    "ListSections": "sections +", "ListSectionsByLocale": "sections +", "ShowSection": "section",
    "ShowSectionByLocale": "section", "ListCategories": "categories +", "ListCategoriesByLocale": "categories +",
    "ShowCategory": "category", "ShowCategoryByLocale": "category", "ListArticlesInSection": "articles +",
    "ListArticlesInSectionByLocale": "articles +", "ListTranslations": "translations +", "ShowTranslation": "translation",
    "ListHelpCenterLocales": "locales default_locale", "ListPermissionGroups": "permission_groups +",
    "ListUserSegments": "user_segments +", "ListChats": "chats count next_url prev_url", "ShowChat": None,
    "ShowAccountOverview": "account_overview", "ShowCurrentQueueActivity": "current_queue_activity"}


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


def below(name):
    """The address of a route below api/v2, with ids that are there."""
    return ROUTES[name]["path"].removeprefix("api/v2").format(**PLACES)


def needed(name):
    return {"query": "type:ticket"} if name == "ListSearchResults" else {}


def parameters(name):
    return (ROUTES[name]["query"] or {}).get("properties", {})


def by_cursor():
    return [name for name in ROUTES if "cursor" in (ROUTES[name].get("paging") or {}).get("styles", [])]


def everything(client, base=API, headers=H):
    """The answer of all 52 routes, each asked once with ids that are there."""
    return {name: client.get(base + below(name), headers=headers, params=needed(name)) for name in ROUTES}


# ------------------------------------------------------------------ nothing is changed
def test_no_answer_and_no_refusal_changes_a_record(client, store):
    def picture():
        return {name: digest(rows) for name, rows in store.data.items()}, dict(store.counters), len(store.events)

    before = picture()
    everything(client)
    everything(client, READ)
    for name in ROUTES:
        ask(client, below(name), {**needed(name), "per_page": "x", "page[size]": "x", "include": "colour"})
    ids = {"ticket_id": 4153, "user_id": 1002650, "article_id": 12000005, "view_id": 6000002, "request_id": 4153,
           "ticket_metric_id": 8004153, "chat_id": "CHT-4401", "query": "type:ticket", "execution_id": "1",
           "tool_name": "check_execution"}
    tools = [name for name, one in SPEC["tools"].items() if one["effect"] == "read"]
    assert len(tools) == 29
    listed = {one["name"]: one["inputSchema"].get("required", []) for one in client.post(
        MCP, headers=H, json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"}).json()["result"]["tools"]}
    for name in tools:
        refused, _ = tool(client, name, {word: ids[word] for word in listed[name]})
        assert refused is (name in ("check_execution", "C_zendesk-public-api_show_request")), name
        assert tool(client, name, {"colour": "red"})[0]
    assert picture() == before


# ------------------------------------------------------------------ every route once
def test_the_52_routes_that_read(client):
    assert len(ROUTES) == 52 and set(TOP) == set(ROUTES)
    for base in (API, READ):
        for name, reply in everything(client, base).items():
            assert reply.status_code == (404 if name == NEVER_FOUND else 200), (name, reply.text[:200])
            assert reply.headers["x-demo-data"] == "simulated"
            if TOP[name]:
                expected = set(TOP[name].replace("+", "").split()) | (NUMBERED if "+" in TOP[name] else set())
                assert set(reply.json()) == expected, name


def test_eight_routes_are_the_administrator_s(client):
    replies = everything(client, headers={**H, "X-Demo-User": AGENT})
    assert {name for name, reply in replies.items() if reply.status_code == 403} == ADMINISTRATORS
    for name in ADMINISTRATORS:
        assert set(replies[name].json()) == {"error", "description"} and replies[name].json()["error"] == "Forbidden"


# ------------------------------------------------------------------ every parameter
GOOD = {"external_id": "TKT-4101", "query": "type:ticket", "label_names": "one", "ids": "CHT-4401", "locale": "en-gb",
        "category": "1", "include": "tickets(users)", "locales": "en-gb"}
PAGING = ("page", "per_page", "page[size]", "page[after]", "page[before]")


def words(schema):
    """The values a parameter prints, None when it takes more than a list of words."""
    return schema.get("enum") or schema.get("items", {}).get("enum")


def good_calls(name):
    """Every value the spec prints for every parameter of a route, one at a time, and one value where it prints none."""
    for parameter, schema in parameters(name).items():
        if parameter in PAGING:
            continue
        kind = schema.get("type")
        values = words(schema) or [GOOD.get(parameter) or {"integer": "1", "boolean": "true"}.get(kind)]
        for value in values:
            query = {**needed(name), parameter: value}
            if parameter == "sort" and {"page[size]", "page"} <= set(parameters(name)):
                query["page[size]"] = "5"      # sort goes with pages by cursor where a route has both styles
            if parameter == "sort_by" and "locale" in parameters(name):
                query["locale"] = "en-gb"      # two orders of the articles need the language
            yield parameter, value, query


@pytest.mark.parametrize("name", [name for name in ROUTES if parameters(name)])
def test_every_value_the_spec_prints_is_taken(client, name):
    for parameter, value, query in good_calls(name):
        assert value is not None, (name, parameter)
        reply = ask(client, below(name), query)
        assert reply.status_code == (404 if name == NEVER_FOUND else 200), (parameter, value, reply.text[:300])


@pytest.mark.parametrize("name", [name for name in ROUTES if parameters(name)])
def test_a_bad_and_an_empty_value_are_refused_by_name(client, store, name):
    for parameter, schema in parameters(name).items():
        if parameter in ("page[after]", "page[before]"):
            continue                           # not read without page[size]: a trap of the product, tested with the paging
        bad = [""] if parameter != "page[size]" else ["x"]
        if words(schema) or schema.get("type") in ("integer", "boolean"):
            bad.append("colour")
        for value in bad:
            reply = ask(client, below(name), {**needed(name), parameter: value})
            assert 400 <= reply.status_code < 500 and reply.status_code != 404, (parameter, value, reply.text[:300])
            assert parameter in reply.text + (last(store)["reason"] or ""), (parameter, value, reply.text[:300])


@pytest.mark.parametrize("name", [name for name in ROUTES if ROUTES[name]["not_served"]])
def test_a_parameter_that_is_not_served_is_refused_by_name(client, store, name):
    for parameter, passes in ROUTES[name]["not_served"].items():
        reply = ask(client, below(name), {parameter: "colour"})
        assert reply.status_code == 400 and parameter in reply.text, (parameter, reply.text[:300])
        if passes is not None:
            value = {False: "false", True: "true"}.get(passes, passes)
            assert ask(client, below(name), {parameter: value}).status_code == 200, parameter


def test_a_name_the_reference_does_not_print_is_passed_over_and_listed(client, store):
    for name in ROUTES:
        reply = ask(client, below(name), {**needed(name), "colour": "red"})
        assert reply.status_code == (404 if name == NEVER_FOUND else 200), name
        assert "colour" in str(last(store).get("ignored")), name


# ------------------------------------------------------------------ paging
def test_every_list_by_cursor_refuses_a_size_that_does_not_fit(client):
    assert len(by_cursor()) == 24
    for name in by_cursor():
        for size in ("0", "-1", "101", "x"):
            reply = ask(client, below(name), {"page[size]": size})
            assert reply.status_code == 400, (name, size)
            [error] = reply.json()["errors"]
            assert error["code"] == "InvalidPaginationParameter" and size in error["title"], (name, size, error)


def test_the_last_page_is_named_by_the_help_centre_only(client):
    for name in by_cursor():
        body = ask(client, below(name), {"page[size]": "2"}).json()
        if name == "ListTicketAudits":
            assert "links" not in body
            continue
        assert set(body["links"]) == ({"next", "prev", "last"} if "help_center" in ROUTES[name]["path"]
                                      else {"next", "prev"}), name


# ------------------------------------------------------------------ what no answer says
def test_what_no_answer_of_the_door_holds(client, store):
    card = "4111 1111 1111 1111"
    ticket, chat = store.data["su_tickets"]["TKT-4153"], store.data["su_chats"]["CHT-4401"]
    ticket["description"] += f" My card is {card}."
    ticket["subject"] += f" {card}"
    ticket["messages"][0]["text"] += f" {card}"
    chat["lines"][0]["text"] += f" {card}"
    for flag in store.data["su_vulnerability_flags"].values():
        flag["note"] = "a marker in the note"
    replies = everything(client)
    text = "\n".join(reply.text for reply in replies.values())
    assert "1111" in replies["ShowTicket"].text and "4111" not in replies["ShowTicket"].text
    assert "1111" in replies["ShowChat"].text and "1111" in replies["ListTicketComments"].text
    assert "4111 1111" not in text and "4111111111111111" not in text
    for word in (KEY, "a marker in the note", "vulnerab", "breached", "su_", "discount_percent", "written_in_full",
                 "wrap_up\""):
        assert word not in text.replace("average_wrap_up", ""), word


def links(value):
    if isinstance(value, dict):
        for one in value.values():
            yield from links(one)
    elif isinstance(value, list):
        for one in value:
            yield from links(one)
    elif isinstance(value, str) and value.startswith(HOST):
        yield value


def test_every_address_in_an_answer_opens(client):
    """The first five of each kind of address in each answer, so that every kind is followed."""
    found = {}
    for name, reply in everything(client).items():
        for address in links(reply.json()):
            kind = (name, re.sub(r"[0-9]+", "#", address))
            if len(found.setdefault(kind, [])) < 5:
                found[kind].append(address)
    addresses = {address for some in found.values() for address in some}
    assert len(addresses) > 50
    for address in addresses:
        assert address.startswith(f"{HOST}{API}/"), address
        reply = client.get(address, headers=H)
        # The product prints an address for an option of a drop-down. The route behind it is not among the 58.
        option = re.search(r"/ticket_fields/[0-9]+/options/[0-9]+\.json$", address)
        assert reply.status_code == (404 if option else 200), (address, reply.text[:200])


def ids_in(body):
    """Every (kind, id) an answer names by the field it stands in."""
    kinds = {"assignee_id": "users", "requester_id": "users", "submitter_id": "users", "author_id": "users",
             "updater_id": "users", "organization_id": "organizations", "group_id": "groups", "ticket_id": "tickets",
             "default_group_id": "groups", "section_id": "help_center/sections", "category_id": "help_center/categories"}
    if isinstance(body, dict):
        for field, value in body.items():
            if field in kinds and isinstance(value, int) and value > 0:
                yield kinds[field], value
            yield from ids_in(value)
    elif isinstance(body, list):
        for one in body:
            yield from ids_in(one)


def test_every_id_an_answer_names_is_found(client):
    named = {pair for reply in everything(client).values() for pair in ids_in(reply.json())}
    assert {kind for kind, _ in named} == {"users", "organizations", "groups", "tickets", "help_center/sections",
                                           "help_center/categories"}
    there = {}
    for kind in {kind for kind, _ in named}:
        rows = ask(client, f"/{kind}", {"per_page": "100"}).json()
        assert rows["next_page"] is None
        there[kind] = {row["id"] for row in rows[kind.split("/")[-1]]}
    assert not [(kind, one) for kind, one in named if one not in there[kind]]


def test_the_answers_are_json_of_the_product_and_say_that_they_are_simulated(client):
    for name, reply in everything(client).items():
        assert reply.headers["content-type"].startswith("application/json"), name
        assert json.loads(reply.text) == reply.json()
