"""The lists of the desk at the Zendesk door: views and the tickets in them, the SLA policy, and the four lists that are
empty by design. The lists of views and of a view's tickets are walked by pages in test_named_zendesk_paging.py."""

import pytest
from fastapi.testclient import TestClient

import named_zendesk_second as second
import named_zendesk_second_trail as trail
from company_demo.named import load_spec
from company_demo.systems.support_shared import FIRST_RESPONSE_HOURS, RESOLUTION_DAYS
from conftest import H, create_app, make_env
from named_zendesk_second import AGENT, HOST, REST, get, last, num, tool

SPEC = load_spec("zendesk")["api"]["routes"]
NOT_FOUND = {"error": "RecordNotFound", "description": "Not found"}
SAYS = "Only an administrator may do this. EMP-3384 is an agent; EMP-3043 is the administrator."
FORBIDDEN = {"error": "Forbidden", "description": SAYS}
AS_AGENT = {**H, "X-Demo-User": AGENT}
EMPTY = {"/macros": "macros", "/requests": "requests", "/satisfaction_ratings": "satisfaction_ratings"}
UNSOLVED = "/views/6000002/tickets"
COLUMNS = SPEC["ListTicketsFromView"]["query"]["properties"]["sort_by"]["enum"]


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


def nothing(wrapper):
    return {wrapper: [], "count": 0, "next_page": None, "previous_page": None}


def nothing_by_cursor(wrapper):
    return {wrapper: [], "meta": {"has_more": False, "after_cursor": None, "before_cursor": None},
            "links": {"next": None, "prev": None}}


# ------------------------------------------------------------------ views
def same_views(client, store):
    """Every view and the tickets in it, which are those of the second mapping."""
    expected = trail.views(store.data)
    held = body(get(client, "/views"))
    assert held == {"views": [view for view, _ in expected], "count": len(expected), "next_page": None, "previous_page": None}
    for view, keys in expected:
        assert body(get(client, f"/views/{view['id']}")) == {"view": view}
        inside = body(get(client, f"/views/{view['id']}/tickets"))
        assert inside == {"tickets": [second.ticket(store.data, key) for key in keys], "count": len(keys), "next_page": None,
                          "previous_page": None}, view["title"]
    return expected


def test_the_8_views_with_the_tickets_in_them(client, store):
    expected = same_views(client, store)
    assert [(view["id"], len(keys)) for view, keys in expected] == [
        (6000001, 6), (6000002, 39), (6000003, 1), (6000011, 13), (6000012, 6), (6000013, 5), (6000014, 4), (6000015, 5)]
    assert all(set(view) == trail.VIEW_KEYS for view, _ in expected)
    assert [view["title"] for view, _ in expected][:4] == [
        "Unassigned tickets", "All unsolved tickets", "Pending tickets", "Unsolved: Orders and deliveries"]


def test_the_conditions_of_a_view_written_out(client):
    assert body(get(client, "/views/6000001"))["view"]["conditions"] == {"any": [], "all": [
        {"field": "status", "operator": "less_than", "value": "solved"}, {"field": "assignee_id", "operator": "is", "value": ""}]}
    assert body(get(client, "/views/6000012"))["view"]["conditions"]["all"][1] == {
        "field": "group_id", "operator": "is", "value": "4000002"}


def test_a_ticket_moves_between_views_as_it_changes(client, store):
    tickets = store.data["su_tickets"]
    tickets["TKT-4101"] |= {"owner_id": "EMP-3384", "team": "Complaints", "state": "waiting on us"}
    tickets["TKT-4102"] |= {"state": "pending customer"}
    tickets["TKT-4157"] |= {"state": "closed"}
    counts = [len(keys) for _, keys in same_views(client, store)]
    assert counts == [5, 38, 2, 13, 6, 4, 4, 6]


def test_the_views_of_the_teams_come_from_the_teams(client, store):
    store.data["su_teams"]["TEAM-1"]["name"] = "Orders"
    store.data["su_teams"]["TEAM-7"] = {**store.data["su_teams"]["TEAM-2"], "id": "TEAM-7", "name": "Night desk"}
    expected = same_views(client, store)
    assert (expected[3][0]["title"], len(expected[3][1])) == ("Unsolved: Orders", 0)  # its tickets name the team as it was
    assert (expected[-1][0]["id"], expected[-1][0]["title"], expected[-1][0]["position"]) == (6000017, "Unsolved: Night desk", 9)


@pytest.mark.parametrize("query, count", [
    ("access=personal", 0), ("access=shared", 8), ("access=account", 8), ("active=true", 8), ("active=false", 0),
    ("group_id=4000001", 0), ("group_id=9", 0), ("access=shared&active=true", 8), ("access=shared&active=false", 0)])
def test_which_views_a_caller_asks_for(client, query, count):
    held = body(get(client, f"/views?{query}"))
    assert held["count"] == len(held["views"]) == count


@pytest.mark.parametrize("query, order", [
    ("sort_by=position", "up"), ("sort_by=position&sort_order=desc", "down"), ("sort_order=desc", "down"),
    ("sort_order=asc", "up"), ("sort_by=alphabetical", "title"), ("sort_by=alphabetical&sort_order=asc", "title"),
    ("sort_by=alphabetical&sort_order=desc", "title down"), ("sort_by=created_at", "up"),
    ("sort_by=updated_at&sort_order=asc", "up"), ("page[size]=9&sort=position", "up"), ("page[size]=9&sort=-position", "down"),
    ("page[size]=9&sort=title", "title"), ("page[size]=9&sort=-title", "title down"), ("page[size]=9&sort=created_at", "up"),
    ("page[size]=9&sort=-created_at", "up"), ("page[size]=9&sort=updated_at", "up"), ("page[size]=9&sort=-updated_at", "up")])
def test_every_order_of_the_views(client, store, query, order):
    """No date is held, so a sort by one gives the order of ids, which is that of the positions."""
    rows = [view for view, _ in trail.views(store.data)]
    if order.startswith("title"):
        rows = sorted(rows, key=lambda view: view["title"].casefold())
    assert body(get(client, f"/views?{query}"))["views"] == (rows[::-1] if order.endswith("down") else rows)


def test_sort_and_sort_by_each_go_with_one_style(client):
    for path in ("/views", "/macros"):
        says = "sort goes with paging by cursor. Send page[size] with it, or sort_by and sort_order in its place."
        assert body(get(client, f"{path}?sort=position"), 400) == bad_page(says)
        says = "sort_by cannot come with page[size]. Send sort in its place, or page and per_page for numbered pages."
        assert body(get(client, f"{path}?page[size]=2&sort_by=alphabetical"), 400) == bad_page(says)


# ------------------------------------------------------------------ the tickets in a view, by column
def column(data, name):
    """(what a ticket of the answer is sorted by), from the second mapping alone."""
    status, priority = ["new", "open", "pending", "hold", "solved", "closed"], ["low", "normal", "high", "urgent"]
    plain = {"nice_id": "id", "created": "created_at", "updated": "updated_at", "assignee": "assignee_id", "group": "group_id",
             "requester": "requester_id", "organization": "organization_id"}
    timed = {"solved": "solved_at", "assigned": "assigned_at", "updated_assignee": "assignee_updated_at",
             "updated_requester": "requester_updated_at"}
    if name in timed:
        return lambda one: trail.metric(data, one["external_id"])[timed[name]]
    if name == "status":
        return lambda one: status.index(one["status"])
    if name == "priority":
        return lambda one: priority.index(one["priority"])
    return lambda one: one[plain[name]]


def in_order(rows, key, down):
    held = sorted([one for one in rows if key(one) is not None], key=key, reverse=down)
    return [one["id"] for one in held + [one for one in rows if key(one) is None]]


@pytest.mark.parametrize("name", COLUMNS)
def test_every_column_of_a_view_downwards_unless_told_otherwise(client, store, name):
    assert len(COLUMNS) == 13
    tickets = store.data["su_tickets"]
    for key, at in (("TKT-4157", "2026-11-30T09:00"), ("TKT-4153", "2026-11-30T09:05")):  # so that no column is all null
        ticket = tickets[key]
        ticket["history"].append({"at": at, "by": "EMP-3384", "what": "assigned", "owner_from": ticket["owner_id"],
                                  "owner_to": "EMP-3384", "team_from": ticket["team"], "team_to": ticket["team"]})
        ticket |= {"owner_id": "EMP-3384", "resolved_at": at}  # a time without the state, to have something to sort by
    rows, key = body(get(client, UNSOLVED))["tickets"], column(store.data, name)
    assert any(key(one) is not None for one in rows)

    def idents(query):
        return [one["id"] for one in body(get(client, f"{UNSOLVED}?{query}"))["tickets"]]

    down, up = in_order(rows, key, True), in_order(rows, key, False)
    assert down != up
    assert idents(f"sort_by={name}") == idents(f"sort_by={name}&sort_order=desc") == down
    assert idents(f"sort_by={name}&sort_order=asc") == up
    assert idents(f"page[size]=100&sort_by={name}") == down  # the reference prints no sort here, so both styles take it


def test_a_direction_without_a_column_changes_nothing(client):
    whole = body(get(client, UNSOLVED))
    assert body(get(client, f"{UNSOLVED}?sort_order=desc")) == whole == body(get(client, f"{UNSOLVED}?sort_order=asc"))
    by_cursor = body(get(client, f"{UNSOLVED}?page[size]=100&sort_order=desc"))
    assert by_cursor["tickets"] == whole["tickets"]


def test_a_sorted_view_walked_by_both_styles(client):
    whole = [one["id"] for one in body(get(client, f"{UNSOLVED}?sort_by=priority"))["tickets"]]
    for style in ("per_page=10", "page[size]=10"):
        address, found = f"{HOST}{REST}/api/v2{UNSOLVED}?sort_by=priority&{style}", []
        while address:
            held = body(client.get(address, headers=H))
            found += [one["id"] for one in held["tickets"]]
            address = held["links"]["next"] if "links" in held else held["next_page"]
        assert found == whole and len(whole) == 39


@pytest.mark.parametrize("name", ["id", "subject", "submitter", "updated_by_type"])
def test_a_column_that_is_not_served(client, store, name):
    says = f"Parameter sort_by must be one of: {', '.join(COLUMNS)}."
    assert body(get(client, f"{UNSOLVED}?sort_by={name}"), 400) == bad("sort_by", name, says)
    assert last(store)["reason"] == says


# ------------------------------------------------------------------ the SLA policy
def test_the_policy_against_the_two_constants(client):
    expected = trail.policy(FIRST_RESPONSE_HOURS, RESOLUTION_DAYS)
    held = body(get(client, "/slas/policies"))
    assert held == {"sla_policies": [expected], "count": 1, "next_page": None, "previous_page": None}
    assert body(get(client, "/slas/policies/7000001")) == {"sla_policy": expected}
    assert set(held["sla_policies"][0]) == trail.POLICY_KEYS and "breached" not in str(held)
    assert [(one["metric"], one["priority"], one["target"]) for one in expected["policy_metrics"]] == [
        ("first_reply_time", "urgent", 120), ("first_reply_time", "high", 480), ("first_reply_time", "normal", 1440),
        ("first_reply_time", "low", 4320), ("total_resolution_time", "urgent", 2880), ("total_resolution_time", "high", 7200),
        ("total_resolution_time", "normal", 14400), ("total_resolution_time", "low", 28800)]


def test_the_policy_follows_the_constants_and_not_the_figures_of_the_policy_records(client, store, monkeypatch):
    before = body(get(client, "/slas/policies"))
    store.data["su_policy_values"].clear()
    assert body(get(client, "/slas/policies")) == before
    monkeypatch.setitem(FIRST_RESPONSE_HOURS, "urgent", 3)
    held = body(get(client, "/slas/policies/7000001"))["sla_policy"]["policy_metrics"][0]
    assert (held["target"], held["target_in_seconds"]) == (180, 10800)


# ------------------------------------------------------------------ the lists that are empty by design
def test_no_macro_because_the_company_holds_titles_of_templates_and_no_text(client, store):
    assert body(get(client, "/macros")) == nothing("macros")
    held = list(store.data["su_template_sets"].values())
    assert held and not any({"text", "body", "actions"} & set(one) for one in held)


def test_no_queue_because_the_company_routes_by_hand(client):
    assert body(get(client, "/queues")) == {"queues": []}


def test_no_rating_because_no_survey_score_names_a_ticket(client):
    assert body(get(client, "/satisfaction_ratings")) == nothing("satisfaction_ratings")


def test_no_request_because_an_employee_is_never_the_one_who_asked(client, store):
    asked = {one["contact_id"] for one in store.data["su_tickets"].values()}
    assert not asked & set(second.staff(store.data))
    for headers in (H, AS_AGENT):
        assert body(get(client, "/requests", headers=headers)) == nothing("requests")
        for ident in (4101, 9999):
            assert body(get(client, f"/requests/{ident}?include=users", headers=headers), 404) == NOT_FOUND
            assert last(store)["reason"] == "The door acts as an employee, who made no request."


@pytest.mark.parametrize("path", list(EMPTY))
def test_an_empty_list_in_both_styles_of_paging(client, store, path):
    name = EMPTY[path]
    for size in (1, 7, 100):
        assert body(get(client, f"{path}?page[size]={size}")) == nothing_by_cursor(name)
        assert body(get(client, f"{path}?per_page={size}")) == nothing(name)
    behind = body(get(client, f"{path}?page=2&per_page=5"))
    assert behind == {**nothing(name), "previous_page": f"{HOST}{REST}/api/v2{path}.json?per_page=5&page=1"}
    assert body(get(client, f"{path}?page[after]=x")) == nothing(name)
    assert last(store)["reason"] == "The cursor in page[after] was not read, because page[size] was missing."


@pytest.mark.parametrize("path", [*EMPTY, "/views", UNSOLVED])
def test_paging_that_does_not_fit_is_refused_on_an_empty_list_too(client, path):
    for sent in ("0", "-1", "101", "x"):
        says = f"page[size] must be a positive integer <= 100; got {sent}"
        assert body(get(client, f"{path}?page[size]={sent}"), 400) == bad_page(says)
    end = "Send page[size] for paging by cursor, or page and per_page for numbered pages."
    assert body(get(client, f"{path}?page[size]=5&page=1"), 400) == bad_page(f"page[size] cannot come with page. {end}")
    assert body(get(client, f"{path}?page[size]=5&page[after]=x"), 400) == bad_page("page[after] is not valid")
    assert body(get(client, f"{path}?page=101"), 400) == bad_page("page goes to 100. Narrow the list, or use page[size].")


GOOD = [("/macros", name, word) for name, words in (
    ("access", ("personal", "agents", "shared", "account")), ("active", ("true", "false")), ("category", ("5",)),
    ("group_id", ("4000001",)), ("only_viewable", ("true", "false")), ("sort_order", ("asc", "desc")),
    ("sort_by", SPEC["ListMacros"]["query"]["properties"]["sort_by"]["enum"])) for word in words]
GOOD += [("/requests", name, word) for name, words in (
    ("sort_by", ("updated_at", "created_at")), ("sort_order", ("asc", "desc")),
    ("status", ("new", "open,pending", "hold,solved,closed"))) for word in words]
GOOD += [("/satisfaction_ratings", name, word) for name, words in (
    ("score", SPEC["ListSatisfactionRatings"]["query"]["properties"]["score"]["enum"]), ("start_time", ("0", "1796028600")),
    ("end_time", ("1796028600",)), ("sort", SPEC["ListSatisfactionRatings"]["query"]["properties"]["sort"]["enum"]))
    for word in words]


@pytest.mark.parametrize("path", list(EMPTY))
def test_every_parameter_of_an_empty_list_finds_nothing(client, path):
    sent = [(name, word) for where, name, word in GOOD if where == path]
    names = set(SPEC[{"/macros": "ListMacros", "/requests": "ListRequests"}.get(path, "ListSatisfactionRatings")]["query"][
        "properties"])
    assert {name for name, _ in sent} >= {name for name in names if "page" not in name} - {"include", "sort"}
    for name, word in sent:
        assert body(get(client, path, **{name: word})) == nothing(EMPTY[path]), (name, word)
    for word in SPEC["ListMacros"]["query"]["properties"]["sort"]["enum"] if path == "/macros" else ():
        assert body(get(client, f"/macros?page[size]=5&sort={word}")) == nothing_by_cursor("macros"), word


def test_the_side_data_of_no_request(client):
    held = body(get(client, "/requests", include="organizations,users"))
    assert held == {**nothing("requests"), "users": [], "organizations": []}
    assert body(get(client, "/requests?page[size]=5&include=users")) == {**nothing_by_cursor("requests"), "users": []}


# ------------------------------------------------------------------ values that are refused
SCORES = ", ".join(SPEC["ListSatisfactionRatings"]["query"]["properties"]["score"]["enum"])


@pytest.mark.parametrize("path, name, value, sentence", [
    ("/views", "access", "agents", "Parameter access must be one of: personal, shared, account."),
    ("/views", "active", "yes", "Parameter active must be true or false."),
    ("/views", "group_id", "TEAM-1", "Parameter group_id must be a whole number."),
    ("/views", "sort_by", "title", "Parameter sort_by must be one of: alphabetical, created_at, updated_at, position."),
    ("/views", "sort_order", "down", "Parameter sort_order must be one of: asc, desc."),
    (UNSOLVED, "sort_order", "down", "Parameter sort_order must be one of: asc, desc."),
    ("/macros", "access", "team", "Parameter access must be one of: personal, agents, shared, account."),
    ("/macros", "active", "1", "Parameter active must be true or false."),
    ("/macros", "category", "x", "Parameter category must be a whole number."),
    ("/macros", "group_id", "x", "Parameter group_id must be a whole number."),
    ("/macros", "only_viewable", "x", "Parameter only_viewable must be true or false."),
    ("/macros", "sort_by", "position", "Parameter sort_by must be one of: alphabetical, created_at, updated_at, usage_1h, "
                                       "usage_24h, usage_7d, usage_30d."),
    ("/macros", "sort_order", "down", "Parameter sort_order must be one of: asc, desc."),
    ("/requests", "include", "groups", "Parameter include takes users, organizations."),
    ("/requests", "include", "", "Parameter include holds fewer than 1 items."),
    ("/requests/4101", "include", "groups", "Parameter include takes users, organizations."),
    ("/requests", "sort_by", "id", "Parameter sort_by must be one of: updated_at, created_at."),
    ("/requests", "sort_order", "down", "Parameter sort_order must be one of: asc, desc."),
    ("/requests", "status", "open,lost", "Parameter status[1] must be one of: new, open, pending, hold, solved, closed."),
    ("/requests", "status", "", "Parameter status holds fewer than 1 items."),
    ("/satisfaction_ratings", "score", "great", f"Parameter score must be one of: {SCORES}."),
    ("/satisfaction_ratings", "start_time", "-1", "Parameter start_time is below 0."),
    ("/satisfaction_ratings", "end_time", "2026-11-30", "Parameter end_time must be a whole number."),
])
def test_a_bad_value_is_refused_by_its_name(client, store, path, name, value, sentence):
    held = body(get(client, path, **{name: value}), 400)
    assert held["description"] == sentence and held["error"].startswith(f"Invalid {name} parameter: ")
    assert held["error"].split(": ", 1)[1] in value.split(",") + [value]
    assert (last(store)["outcome"], last(store)["reason"]) == ("refused", sentence)


@pytest.mark.parametrize("path, route", [("/views", "ListViews"), ("/macros", "ListMacros"),
                                         ("/satisfaction_ratings", "ListSatisfactionRatings")])
def test_a_bad_sort_is_a_refusal_of_paging(client, path, route):
    words = ", ".join(SPEC[route]["query"]["properties"]["sort"]["enum"])
    assert body(get(client, f"{path}?page[size]=2&sort=age"), 400) == bad_page(f"Parameter sort must be one of: {words}.")


def test_side_data_that_is_not_served(client):
    says = "This door does not serve the parameter include: no side data here."
    for path in ("/views", "/views/6000001", "/macros"):
        assert body(get(client, path, include="permissions"), 400) == bad("include", "permissions", says)
    here = ("ListViews", "ShowView", "ListMacros")
    others = ("ListTicketsFromView", "ListSLAPolicies", "ShowSLAPolicy", "ListQueues", "ListRequests", "ShowRequest",
              "ListSatisfactionRatings")
    assert all(SPEC[name]["not_served"] == {"include": None} for name in here)
    assert not any(SPEC[name]["not_served"] for name in others)


# ------------------------------------------------------------------ who may ask
@pytest.mark.parametrize("path, name", [
    ("/slas/policies", "C_zendesk-public-api_list_slapolicies"), ("/slas/policies/7000001", None), ("/slas/policies/9", None),
    ("/queues", "C_zendesk-public-api_list_queues"),
    ("/satisfaction_ratings", "C_zendesk-public-api_list_satisfaction_ratings")])
def test_what_is_the_administrator_s(client, store, path, name):
    assert body(get(client, path, headers=AS_AGENT), 403) == FORBIDDEN and last(store)["reason"] == SAYS
    if name:
        assert tool(client, name, {}, f"/support/zendesk/mcp?user={AGENT}") == (True, FORBIDDEN)


def test_the_macros_of_agents_are_the_administrator_s(client):
    assert body(get(client, "/macros?access=agents", headers=AS_AGENT), 403) == FORBIDDEN
    assert body(get(client, "/macros?access=agents&page[size]=5&page=1", headers=AS_AGENT), 403) == FORBIDDEN  # that first
    assert body(get(client, "/macros?access=shared", headers=AS_AGENT)) == nothing("macros")


def test_what_every_employee_may_see(client):
    for path in ("/views", "/views/6000003", UNSOLVED, "/macros", "/requests"):
        assert body(get(client, path, headers=AS_AGENT)) == body(get(client, path)) == body(get(client, f"{path}.json"))


# ------------------------------------------------------------------ records that are not there
@pytest.mark.parametrize("path, says", [
    ("/views/6000004", "There is no view with the id 6000004."), ("/views/6000016", "There is no view with the id 6000016."),
    ("/views/4000001", "There is no view with the id 4000001."), ("/views/1/tickets", "There is no view with the id 1."),
    ("/slas/policies/7000002", "There is no SLA policy with the id 7000002."),
    ("/slas/policies/1", "There is no SLA policy with the id 1.")])
def test_a_record_that_is_not_there(client, store, path, says):
    assert body(get(client, path), 404) == NOT_FOUND
    assert last(store)["reason"] == says


@pytest.mark.parametrize("path", ["/views/incoming", "/views/my", "/views/my_groups/tickets", "/slas/policies/first",
                                  "/requests/TKT-4101"])
def test_a_word_where_an_id_stands(client, path):
    assert body(get(client, path), 404) == NOT_FOUND


# ------------------------------------------------------------------ tools
@pytest.mark.parametrize("name, args, path", [
    ("list_views", {"access": "shared", "page": {"size": 3}, "sort": "-title"},
     "/views?access=shared&page[size]=3&sort=-title"),
    ("list_views", {"active": False}, "/views?active=false"),
    ("list_tickets_from_view", {"view_id": 6000002, "sort_by": "priority", "per_page": 5, "page": 2},
     f"{UNSOLVED}?sort_by=priority&per_page=5&page=2"),
    ("list_macros", {"access": "agents", "sort_by": "usage_7d"}, "/macros?access=agents&sort_by=usage_7d"),
    ("list_slapolicies", {}, "/slas/policies"), ("list_queues", {}, "/queues"),
    ("list_requests", {"status": ["new", "open"], "include": ["users"]}, "/requests?status=new,open&include=users"),
    ("list_satisfaction_ratings", {"score": "good", "start_time": 5, "end_time": 6, "page": {"size": 5}},
     "/satisfaction_ratings?score=good&start_time=5&end_time=6&page[size]=5"),
])
def test_a_tool_answers_with_the_body_of_its_route(client, name, args, path):
    assert tool(client, f"C_zendesk-public-api_{name}", args) == (False, body(get(client, path)))


@pytest.mark.parametrize("name, args, path, status", [
    ("show_request", {"request_id": 4101}, "/requests/4101", 404),
    ("list_tickets_from_view", {"view_id": 6000009}, "/views/6000009/tickets", 404),
    ("list_tickets_from_view", {"view_id": 6000002, "sort_by": "subject"}, f"{UNSOLVED}?sort_by=subject", 400),
    ("list_requests", {"page": {"size": 101}}, "/requests?page[size]=101", 400)])
def test_a_tool_refuses_as_its_route(client, name, args, path, status):
    assert tool(client, f"C_zendesk-public-api_{name}", args) == (True, body(get(client, path), status))


# ------------------------------------------------------------------ links
def test_the_ids_in_the_conditions_of_a_view_and_its_columns_lead_somewhere(client, store):
    for view, keys in trail.views(store.data)[3:]:
        group = view["conditions"]["all"][1]["value"]
        assert body(get(client, f"/groups/{group}"))["group"]["name"] == view["title"].removeprefix("Unsolved: ")
        assert all(body(get(client, f"/tickets/{num(key)}"))["ticket"]["group_id"] == int(group) for key in keys)
    policy = body(get(client, "/slas/policies"))["sla_policies"][0]
    assert body(client.get(policy["url"], headers=H)) == {"sla_policy": policy}
