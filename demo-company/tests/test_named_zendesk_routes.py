"""The routes of the Zendesk door for tickets, comments, ticket fields and people: parameters, order, side data, links.
Paging is in test_named_zendesk_paging.py, the refusals before a route runs are in test_named_zendesk_refusals.py."""

import pytest
from fastapi.testclient import TestClient

import named_zendesk_second as second
from company_demo.named import load_spec
from company_demo.named.zendesk import pending
from company_demo.named.zendesk.routes import ROUTES
from company_demo.named.zendesk.tools import HANDLERS
from conftest import H, create_app, make_env
from named_zendesk_second import AGENT, HOST, READ, REST, ask, basic, get, gid, last, num, oid, people, tool, uid

SPEC = load_spec("zendesk")["api"]["routes"]
HERE = ("ListTickets", "ShowTicket", "ListTicketComments", "ListTicketFields", "ShowTicketField", "ListUsers", "ShowUser",
        "ShowCurrentUser", "ListOrganizations", "ShowOrganization", "ListGroups", "ShowGroupById")
PATHS = {"ListTickets": "/tickets", "ShowTicket": "/tickets/4153", "ListTicketComments": "/tickets/4153/comments",
         "ListTicketFields": "/ticket_fields", "ShowTicketField": "/ticket_fields/5000101", "ListUsers": "/users",
         "ShowUser": "/users/1002650", "ShowCurrentUser": "/users/me", "ListOrganizations": "/organizations",
         "ShowOrganization": "/organizations/3000601", "ListGroups": "/groups", "ShowGroupById": "/groups/4000001"}
WRAPPER = {"ListTickets": "tickets", "ListTicketComments": "comments", "ListTicketFields": "ticket_fields",
           "ListUsers": "users", "ListOrganizations": "organizations", "ListGroups": "groups"}
SORTS = [(route, word) for route in WRAPPER for word in SPEC[route]["query"]["properties"].get("sort", {}).get("enum", [])]
BY = SPEC["ListTickets"]["query"]["properties"]["sort_by"]["enum"]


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


def body(reply, status=200):
    assert reply.status_code == status, reply.text
    assert reply.headers["x-demo-data"] == "simulated"
    return reply.json()


def bad(name, value, sentence):
    return {"error": f"Invalid {name} parameter: {value}", "description": sentence}


def bad_page(sentence):
    return {"errors": [{"code": "InvalidPaginationParameter", "title": sentence}]}


# ------------------------------------------------------------------ what is built and what is not
def test_every_recorded_route_is_built_or_stands_in_one_tuple_of_pending():
    waiting = [*pending.STAGE_B1, *pending.STAGE_B2, *pending.STAGE_C, *pending.PART_TWO]
    assert len(set(waiting)) == len(waiting) and set(waiting) == set(pending.ROUTES)
    assert set(ROUTES) == set(SPEC) and set(HERE) & set(waiting) == set()
    assert all(ROUTES[name] is pending.ROUTES[name] for name in waiting)  # a route that is built is taken out of its tuple
    assert all(HANDLERS[name] is pending.HANDLERS[name] for name in pending.STAGE_D)


VALUES = {"ticket_id": 4101, "ticket_audit_id": 4101300001, "ticket_metric_id": 8004101, "view_id": 6000001, "locale": "en-gb",
          "sla_policy_id": 7000001, "request_id": 4101, "article_id": 12000005, "section_id": 9000003, "category_id": 10000001,
          "chat_id": "CHT-4401"}
BODIES = {"CreateTicket": {"ticket": {}}, "UpdateTicket": {"ticket": {}}, "CreateArticle": {"article": {}},
          "UpdateArticle": {"article": {}}, "UpdateArticleByLocale": {"article": {}}, "UpdateTranslation": {"translation": {}}}


@pytest.mark.parametrize("names, says", [
    ((*pending.STAGE_B1, *pending.STAGE_B2, *pending.STAGE_C), "This route is not built yet."),
    (pending.PART_TWO, "This route is part two and is not built yet.")])
def test_a_route_that_is_not_built_says_so_as_a_fault(client, store, names, says):
    for name in names:
        path = SPEC[name]["path"]
        for word, value in VALUES.items():
            path = path.replace("{" + word + "}", str(value))
        query = {"query": "valve"} if name == "ListSearchResults" else None
        reply = client.request(SPEC[name]["method"], f"{REST}/{path}", headers=H, params=query, json=BODIES.get(name))
        assert body(reply, 501) == {"error": {"title": "Internal error", "message": says}}, name
        assert (last(store)["operation"], last(store)["outcome"], last(store)["reason"]) == (name, "refused", says)


def test_a_tool_that_is_not_built_says_so_as_a_fault(client):
    args = {"check_execution": {"execution_id": "1"}, "resolve_tool_schema": {"tool_name": "x"}}
    for name in pending.STAGE_D:
        assert tool(client, name, args.get(name)) == (
            True, {"error": {"title": "Internal error", "message": "This route is not built yet."}}), name


# ------------------------------------------------------------------ every route answers
@pytest.mark.parametrize("route", HERE)
def test_a_route_answers_with_json_at_its_end_under_both_addresses_and_to_an_agent(client, store, route):
    plain = body(get(client, PATHS[route]))
    assert last(store)["operation"] == route and last(store)["outcome"] == "answered"
    assert body(get(client, f"{PATHS[route]}.json")) == plain == body(get(client, f"{PATHS[route]}/"))
    read = body(client.get(f"{READ}{PATHS[route]}", headers=H))
    assert str(read).replace("/rest-read/", "/rest/") == str(plain)
    if route != "ShowCurrentUser":
        assert body(get(client, PATHS[route], headers={**H, "X-Demo-User": AGENT})) == plain


TOOLS = {"C_tickets_getTicketById": ("ShowTicket", {"ticket_id": 4153}, ""),
         "C_users_getUserById": ("ShowUser", {"user_id": 1002650}, ""),
         "C_zendesk-public-api_list_tickets": ("ListTickets", {"page": {"size": 3}, "sort": "-id"}, "?page[size]=3&sort=-id"),
         "C_zendesk-public-api_list_users": ("ListUsers", {"role": ["agent", "admin"], "per_page": 4, "page": 2},
                                             "?role=agent&role=admin&per_page=4&page=2"),
         "C_zendesk-public-api_list_organizations": ("ListOrganizations", {}, ""),
         "C_zendesk-public-api_list_groups": ("ListGroups", {"include": ["users"]}, "?include=users")}


@pytest.mark.parametrize("name", list(TOOLS))
def test_a_tool_answers_with_the_body_of_its_route(client, name):
    route, args, query = TOOLS[name]
    assert tool(client, name, args) == (False, body(get(client, PATHS[route] + query)))


# ------------------------------------------------------------------ parameters that are served
def test_an_outside_id_finds_one_ticket_or_user_in_any_case(client):
    for asked in ("TKT-4153", "tkt-4153"):
        assert [one["id"] for one in body(get(client, "/tickets", external_id=asked))["tickets"]] == [4153]
    assert body(get(client, "/tickets", external_id="TKT-415")) == {
        "tickets": [], "count": 0, "next_page": None, "previous_page": None}
    for asked in ("CNT-2650", "emp-3384"):
        held = body(get(client, "/users", external_id=asked))
        assert [one["external_id"] for one in held["users"]] == [asked.upper()]
    assert body(get(client, "/users", external_id="EMP-3032"))["count"] == 0  # an employee of another department


def test_whose_tickets(client):
    for word, count in (("all", 44), ("agent", 44), ("ai_agent", 0)):
        assert body(get(client, "/tickets", support_type_scope=word))["count"] == count


def test_the_roles_in_both_spellings(client):
    def count(query):
        return body(get(client, f"/users{query}"))["count"]

    assert [count(f"?role={role}") for role in ("end-user", "agent", "admin")] == [31, 18, 1]
    assert count("?role=agent&role=admin") == count("?role[]=agent&role[]=admin") == 19
    assert body(get(client, "/users?role=admin"))["users"][0]["external_id"] == "EMP-3043"


def test_only_the_product_s_own_fields(client):
    held = body(get(client, "/ticket_fields", only_system_fields="true"))
    assert [one["id"] for one in held["ticket_fields"]] == [5000001, 5000002, 5000003] and held["count"] == 3
    assert body(get(client, "/ticket_fields", only_system_fields="false"))["count"] == 18


def test_no_group_is_deleted(client):
    assert body(get(client, "/groups", exclude_deleted="true")) == body(get(client, "/groups", exclude_deleted="false"))


@pytest.mark.parametrize("path, name, value, sentence", [
    ("/tickets", "sort_by", "deleted_at", "Parameter sort_by must be one of: " + ", ".join(BY) + "."),
    ("/tickets", "sort_order", "up", "Parameter sort_order must be one of: asc, desc."),
    ("/tickets", "support_type_scope", "robot", "Parameter support_type_scope must be one of: all, agent, ai_agent."),
    ("/tickets", "include", "brands", "Parameter include takes users, groups, organizations."),
    ("/tickets/4153", "include", "comment_count", "Parameter include takes users, groups, organizations."),
    ("/tickets/4153/comments", "include", "groups", "Parameter include takes users."),
    ("/tickets/4153/comments", "sort_order", "", "Parameter sort_order must be one of: asc, desc."),
    ("/ticket_fields", "only_system_fields", "yes", "Parameter only_system_fields must be true or false."),
    ("/users", "role", "owner", "Parameter role[0] must be one of: end-user, agent, admin."),
    ("/users", "include", "identities", "Parameter include takes organizations, groups."),
    ("/users/1002650", "include", "roles", "Parameter include takes organizations, groups."),
    ("/users/me", "include", "abilities", "Parameter include takes organizations, groups."),
    ("/groups", "exclude_deleted", "1", "Parameter exclude_deleted must be true or false."),
    ("/groups", "include", "organizations", "Parameter include takes users."),
    ("/groups/4000001", "include", "members", "Parameter include takes users."),
    ("/tickets", "external_id", "", "Parameter external_id is shorter than 1 characters."),
    ("/users", "external_id", "", "Parameter external_id is shorter than 1 characters."),
    ("/tickets", "include", "", "Parameter include holds fewer than 1 items."),
    ("/users", "role", "", "Parameter role holds fewer than 1 items."),
])
def test_a_bad_value_is_refused_by_its_name(client, store, path, name, value, sentence):
    assert body(get(client, path, **{name: value}), 400) == bad(name, value, sentence)
    assert last(store)["reason"] == sentence and last(store)["outcome"] == "refused"


@pytest.mark.parametrize("path", ["/tickets", "/tickets/4153/comments", "/ticket_fields", "/users", "/organizations", "/groups"])
def test_a_bad_sort_is_a_refusal_of_paging(client, path):
    words = {"/tickets/4153/comments": "created_at, -created_at", "/ticket_fields": "id, -id, position, -position, title, -title",
             "/tickets": "id, -id, updated_at, -updated_at, status, -status"}.get(
                 path, "id, -id, name, -name, created_at, -created_at, updated_at, -updated_at")
    assert body(get(client, f"{path}?page[size]=2&sort=age"), 400) == bad_page(f"Parameter sort must be one of: {words}.")


# ------------------------------------------------------------------ parameters that are not served
WHY = {"include": "no side data here", "permission_set": "no custom roles are kept", "locale": "send it as en-gb or leave it out"}
NOT_SERVED = [(route, name, passes) for route in HERE for name, passes in SPEC[route]["not_served"].items()]


@pytest.mark.parametrize("route, name, passes", NOT_SERVED)
def test_a_parameter_that_is_not_served_is_refused_by_name_and_its_empty_value_passes(client, store, route, name, passes):
    sent = "fr" if name == "locale" else "true"
    why = WHY.get(name, "send it as false or leave it out")
    says = f"This door does not serve the parameter {name}: {why}."
    assert body(get(client, PATHS[route], **{name: sent}), 400) == bad(name, sent, says)
    assert last(store)["reason"] == says
    if passes is None:
        assert get(client, PATHS[route], **{name: "false"}).status_code == 400
    else:
        value = "en-gb" if name == "locale" else "false"
        assert body(get(client, PATHS[route], **{name: value})) == body(get(client, PATHS[route]))


def test_what_is_not_served_is_what_the_design_says():
    marks = {"include_boundary_indicators", "include_item_cursors"}
    assert {route: set(SPEC[route]["not_served"]) for route in HERE if SPEC[route]["not_served"]} == {
        "ListTicketComments": {"include_inline_images"}, "ShowTicketField": {"creator"},
        "ListTicketFields": {*marks, "active_forms_count", "creator", "include_anonymous_availability", "locale", "include"},
        "ListUsers": {*marks, "permission_set"}, "ListOrganizations": marks, "ShowOrganization": {*marks, "include"},
        "ListGroups": marks}
    for name in ("ShowSection", "ShowSectionByLocale", "ShowCategory", "ShowCategoryByLocale"):
        assert SPEC[name]["not_served"] == {"include": None}


def test_a_name_the_reference_does_not_print_is_ignored_and_listed(client, store):
    assert body(get(client, "/tickets", start_time="5", colour="red")) == body(get(client, "/tickets"))
    assert store.calls[-2]["ignored"] == ["start_time", "colour"] and "ignored" not in store.calls[-1]


# ------------------------------------------------------------------ the order
def column(data, route, name):
    """(what a record of the answer is sorted by), from the starting data alone."""
    names = {uid(key): (data["su_contacts"].get(key) or data["rg_employees"].get(key))["name"].casefold() for key in people(data)}
    status, plain = ["new", "open", "pending", "hold", "solved", "closed"], {"group": "group_id", "requester": "requester_id",
                                                                             "assignee": "assignee_id"}
    if name in ("assignee.name", "requester.name"):
        return lambda one: names.get(one[plain[name.split(".")[0]]])
    if name == "status":
        return lambda one: status.index(one["status"])
    if name in ("subject", "name", "title"):
        return lambda one: one[name].casefold()
    return lambda one: one[plain.get(name, name)]


def in_order(rows, key, down):
    held = sorted((one for one in rows if key(one) is not None), key=lambda one: one["id"])
    held = sorted(held, key=key, reverse=down)
    return held + sorted((one for one in rows if key(one) is None), key=lambda one: one["id"])


@pytest.mark.parametrize("route, word", SORTS)
def test_every_sort_with_paging_by_cursor(client, store, route, word):
    rows = body(get(client, PATHS[route]))[WRAPPER[route]]
    held = body(get(client, f"{PATHS[route]}?page[size]=100&sort={word}"))[WRAPPER[route]]
    assert held == in_order(rows, column(store.data, route, word.lstrip("-")), word.startswith("-"))


@pytest.mark.parametrize("word", BY)
def test_every_sort_by_with_numbered_pages(client, store, word):
    rows, key = body(get(client, "/tickets"))["tickets"], column(store.data, "ListTickets", word)
    up = body(get(client, "/tickets", sort_by=word))["tickets"]
    assert up == in_order(rows, key, False) == body(get(client, "/tickets", sort_by=word, sort_order="asc"))["tickets"]
    down = body(get(client, "/tickets", sort_by=word, sort_order="desc"))["tickets"]
    assert down == in_order(rows, key, True)
    if word in ("assignee", "group", "assignee.name"):  # the six new tickets have neither, and come last both times
        assert {one["status"] for one in up[-6:]} == {one["status"] for one in down[-6:]} == {"new"}
    if word == "requester":
        assert up[-1]["id"] == down[-1]["id"] == 4105


def test_the_direction_alone_turns_the_usual_order(client, store):
    rows = body(get(client, "/tickets"))["tickets"]
    assert body(get(client, "/tickets", sort_order="desc"))["tickets"] == rows[::-1]
    assert body(get(client, "/tickets", sort_order="asc"))["tickets"] == rows
    said = body(get(client, "/tickets/4153/comments"))["comments"]
    assert len({one["created_at"] for one in said}) == 4
    assert body(get(client, "/tickets/4153/comments", sort_order="desc"))["comments"] == said[::-1]


def test_a_sort_goes_with_numbered_pages_where_the_reference_prints_no_other(client):
    for path in ("/users", "/organizations", "/groups"):
        name = path[1:]
        rows = body(get(client, path))[name]
        assert body(get(client, path, sort="-name"))[name] == in_order(rows, lambda one: one["name"].casefold(), True)
        assert body(get(client, path, sort="-created_at"))[name] == rows  # no date is held: the order of ids
    rows = body(get(client, "/ticket_fields"))["ticket_fields"]
    assert body(get(client, "/ticket_fields", sort="-position"))["ticket_fields"] == rows[::-1]


def test_sort_and_sort_by_each_go_with_one_style(client):
    says = "sort goes with paging by cursor. Send page[size] with it, or sort_by and sort_order in its place."
    assert body(get(client, "/tickets?sort=id"), 400) == bad_page(says)
    says = "sort goes with paging by cursor. Send page[size] with it, or sort_order in its place."
    assert body(get(client, "/tickets/4153/comments?sort=created_at"), 400) == bad_page(says)
    for sent, says in (("sort_by=id", "sort_by cannot come with page[size]. Send sort in its place, or page and per_page for "
                                      "numbered pages."),
                       ("sort_by=id&sort_order=asc", "sort_by and sort_order cannot come with page[size]. Send sort in their "
                                                     "place, or page and per_page for numbered pages.")):
        assert body(get(client, f"/tickets?page[size]=5&{sent}"), 400) == bad_page(says)
    says = "sort_order cannot come with page[size]. Send sort in its place, or page and per_page for numbered pages."
    assert body(get(client, "/tickets/4153/comments?page[size]=5&sort_order=asc"), 400) == bad_page(says)


# ------------------------------------------------------------------ side data
def every(data, make, keys, ident):
    return [make(data, key) for key in sorted({key for key in keys if key}, key=ident)]


def test_the_side_data_of_tickets(client, store):
    data = store.data
    held = body(get(client, "/tickets", include="users,groups,organizations", per_page="12", page="2"))
    keys = sorted(data["su_tickets"], key=num)[12:24]
    rows = [data["su_tickets"][key] for key in keys]
    persons = [key for one in rows for key in (one["contact_id"], one["owner_id"], one["opened_by"]) if key != "web form"]
    teams = {one["name"]: key for key, one in data["su_teams"].items()}
    assert list(held) == ["tickets", "users", "groups", "organizations", "count", "next_page", "previous_page"]
    assert held["users"] == every(data, second.user, persons, uid)
    assert held["groups"] == every(data, second.group, [teams.get(one["team"]) for one in rows], gid)
    assert held["organizations"] == every(data, second.organization, [one["customer_id"] for one in rows], oid)


def test_the_side_data_of_one_ticket_and_an_empty_list(client, store):
    held = body(get(client, "/tickets/4105", include="groups,users,groups"))
    assert list(held) == ["ticket", "groups", "users"]
    assert held["groups"] == [] and held["users"] == [second.user(store.data, "EMP-3386")]
    none = body(get(client, "/tickets", external_id="none", include="users,organizations"))
    assert none["users"] == none["organizations"] == none["tickets"] == []


def test_the_side_data_of_comments(client, store):
    held = body(get(client, "/tickets/4153/comments", include="users"))
    authors = {one["author_id"] for one in held["comments"]}
    assert [one["id"] for one in held["users"]] == sorted(authors)
    assert held["users"] == [second.user(store.data, key) for key in people(store.data) if uid(key) in authors]


def test_the_side_data_of_users_and_groups(client, store):
    data = store.data
    held = body(get(client, "/users", include="organizations,groups"))
    first = [one["customer_ids"][0] for one in data["su_contacts"].values()]
    assert held["organizations"] == every(data, second.organization, first, oid)
    assert {one["id"] for one in held["groups"]} == {one["default_group_id"] for one in held["users"]} - {None}
    both = body(get(client, "/users/1002650", include="organizations,groups"))
    assert both["organizations"] == [second.organization(data, "CUS-619")] and both["groups"] == []
    me = body(get(client, "/users/me", include="groups"))
    assert me["groups"] == [second.group(data, "TEAM-4")]
    teams = body(get(client, "/groups", include="users"))
    staff = [key for one in data["su_teams"].values() for key in (one["team_leader_id"], *one["advisers"])]
    assert teams["users"] == every(data, second.user, staff, uid) and len(teams["users"]) == 12
    assert body(get(client, "/groups/4000005", include="users"))["users"] == [second.user(data, "EMP-3382")]


# ------------------------------------------------------------------ links
def test_the_address_of_a_record_names_the_door_and_never_the_user(client, store):
    for how in ({"user": AGENT, "effects": "read"}, {}):
        held = body(get(client, "/tickets/4153", include="users", **how))
        assert held["ticket"]["url"] == f"{HOST}{REST}/api/v2/tickets/4153.json"
        assert [one["url"] for one in held["users"]] == [f"{HOST}{REST}/api/v2/users/{one['id']}.json" for one in held["users"]]
        assert body(client.get(held["ticket"]["url"], headers=H))["ticket"] == held["ticket"]
    assert "zendesk.com" not in ask(client, "/tickets", {"include": "users,groups,organizations"}).text


def test_a_page_address_keeps_the_user_and_the_effects_that_stood_in_the_address(client, store):
    for query in ("page[size]=2", "per_page=2"):
        held = body(get(client, f"/tickets?{query}&user={AGENT}&effects=read"))
        following = held["links"]["next"] if "links" in held else held["next_page"]
        assert f"user={AGENT}" in following and "effects=read" in following
        assert [one["id"] for one in body(client.get(following, headers=H))["tickets"]] == [4103, 4104]
        quiet = body(get(client, f"/tickets?{query}", headers={**H, "X-Demo-User": AGENT}))
        assert "user=" not in str(quiet.get("links") or quiet["next_page"])


# ------------------------------------------------------------------ who asks
def test_basic_with_a_user_and_the_other_ways_to_name_one(client):
    for headers in (basic(f"{AGENT}/token"), basic(f"{AGENT}%2Ftoken"), {**H, "X-Demo-User": AGENT}):
        assert body(get(client, "/users/me", headers=headers))["user"]["external_id"] == AGENT
    assert body(get(client, f"/users/me?user={AGENT}"))["user"]["external_id"] == AGENT
    assert body(get(client, "/users/me", headers=basic("/token")))["user"]["external_id"] == "EMP-3043"
    assert body(get(client, "/users/me", headers={"Authorization": f"Bearer {second.KEY}"}))["user"]["external_id"] == "EMP-3043"
