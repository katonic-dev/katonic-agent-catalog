"""The search of the Zendesk door: what each term finds, how terms are joined, the order, the pages and the side data.
What it refuses stands in test_named_zendesk_search_refusals.py."""

import pytest
from fastapi.testclient import TestClient

import named_zendesk_second as second
import named_zendesk_second_search as plain
from company_demo.named import load_spec
from conftest import H, create_app, make_env
from named_zendesk_second import AGENT, API, HOST, READ, get, last, tool

TOOL = "C_zendesk-public-api_list_search_results"
SPEC = load_spec("zendesk")
KEYWORDS = ("type status priority created updated solved assignee requester submitter commenter group organization subject "
            "description comment tags via custom_field_5000101 fieldvalue name email role details external_id").split()
SORTS = ("created_at", "updated_at", "priority", "status")
COUNTS = {
    "type:ticket": 44, "status<solved": 39, "type:ticket -status:closed": 43, "status:new status:pending": 7,
    "priority>normal status<solved": 5, "assignee:none": 6, "assignee:2003384": 7, "assignee:2003384 status<solved": 6,
    'group:"Returns and refunds" type:ticket': 6, "created:2026-11-30": 10, "created>=2026-11-28": 14,
    "updated:2026-11-30": 13, "type:user role:end-user": 31, "type:organization": 25, "ORD-4512": 1, "fieldvalue:ORD-4512": 1,
    "leak": 5, "refund": 4, "4101": 1, "tags:vip": 0}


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


def search(client, query, headers=None, **more):
    return body(get(client, "/search", headers=headers, query=query, **more))


def idents(client, query, headers=None, **more):
    """The ids of what a query finds, in order. All stand on two pages at most."""
    first = search(client, query, headers, **more)
    rows = first["results"] + (search(client, query, headers, **more, page=2)["results"] if first["next_page"] else [])
    assert first["count"] == len(rows)
    return [one["id"] for one in rows]


# ------------------------------------------------------------------ what is found
@pytest.mark.parametrize("query, count", COUNTS.items())
def test_the_numbers_of_the_design(client, query, count):
    held = search(client, query)
    assert held["count"] == len(held["results"]) == count


@pytest.mark.parametrize("query", plain.FINDS)
def test_what_a_query_finds(client, store, query):
    assert idents(client, query) == plain.usual(store.data, plain.FINDS[query](store.data))


def test_every_keyword_finds_something_and_finds_nothing(store):
    """The table above holds both for every keyword of the search. external_id:none is one that finds nothing."""
    hits, misses = set(), set()
    for query, of in plain.FINDS.items():
        for name in KEYWORDS:
            if query.lower().startswith((f"{name}:", f"{name}<", f"{name}>")) and " " not in query.partition('"')[0]:
                (hits if of(store.data) else misses).add(name)
    # No ticket is without a type, and every type, role and channel has records at the start.
    assert hits == set(KEYWORDS) and set(KEYWORDS) - misses == {"type", "role", "via", "custom_field_5000101"}


def test_a_type_a_role_and_a_channel_that_find_nothing(client, store):
    assert search(client, "type:group valve")["results"] == []
    assert search(client, "role:admin name:Bryony")["results"] == []
    for one in store.data["su_tickets"].values():
        one["channel"], one["category"] = "phone", "delivery"
    assert search(client, "via:chat")["count"] == search(client, "custom_field_5000101:installation")["count"] == 0


@pytest.mark.parametrize("query", ["type:ticket", "type:user", "type:organization", "type:group"])
def test_every_result_is_the_whole_record_with_its_type(client, store, query):
    held = search(client, query)
    assert set(held) == {"results", "facets", "count", "next_page", "previous_page"} and held["facets"] is None
    assert held["results"] == [plain.shown(store.data, one["id"]) for one in held["results"]] != []
    assert {one["result_type"] for one in held["results"]} == {query[5:]}
    first = held["results"][0]
    path = f"/{query[5:]}s/{first['id']}"
    assert body(get(client, path)) == {query[5:]: {name: value for name, value in first.items() if name != "result_type"}}


PAIRS = [("valve", "leak"), ("status<solved", "valve"), ("type:ticket", "delivery"), ("type:user", "refund"),
         ("priority>normal", "status:open"), ("created>=2026-11-28", "assignee:none"), ("via:mail", "status:open"),
         ("group:none", "type:user"), ("subject:valv*", "-status:new"), ("updated:2026-11-30", "-valve"),
         ("role:agent", "group:none"), ("organization:3000620", "type:ticket"), ("comment:delivery", "submitter:2003385"),
         ("fieldvalue:delivery", "priority:low"), ("-type:user", "refund"), ("email:none", "details:adviser"),
         ("solved<2026-12-01", "via:chat"), ("tags:none", "name:Wilf"), ("4101", "status:new"), ('"valves"', "ORD")]


@pytest.mark.parametrize("one, other", PAIRS)
def test_two_terms_find_what_both_find(client, one, other):
    both = set(idents(client, one)) & set(idents(client, other))
    assert set(idents(client, f"{one} {other}")) == set(idents(client, f"{other} {one}")) == both


# ------------------------------------------------------------------ what the records hold later
def test_tags(client, store):
    data = store.data["su_tickets"]
    data["TKT-4101"]["zendesk_tags"], data["TKT-4102"]["zendesk_tags"] = ["vip", "late"], ["VIP"]
    assert set(idents(client, "tags:vip")) == {4101, 4102}
    assert idents(client, 'tags:"late vip"') == idents(client, "tags:late") == [4101]
    assert set(idents(client, "tags:late tags:VIP")) == {4101, 4102}
    assert idents(client, "tags:la") == [] and len(idents(client, "tags:none type:ticket")) == 42
    assert len(idents(client, "-tags:vip type:ticket")) == 42


def test_an_internal_note_is_looked_at(client, store):
    entry = {"at": "2026-11-30T12:00", "by": "EMP-3390", "what": "note", "text": "Ask the zebra keeper."}
    store.data["su_tickets"]["TKT-4101"]["history"].append(entry)
    assert idents(client, "zebra") == idents(client, "comment:zebra") == idents(client, "commenter:2003390") == [4101]
    assert idents(client, "description:zebra") == idents(client, "subject:zebra") == []
    assert idents(client, "updated>1minutes") == []  # now is the minute after the latest moment
    assert idents(client, "updated>2minutes") == [4101]


def test_a_card_number_is_found_by_its_last_digits_only(client, store):
    held = store.data["su_tickets"]["TKT-4101"]
    held["subject"] = held["description"] = "Paid with 4111 1111 1111 1111 today"
    shown = search(client, "subject:paid")["results"][0]["subject"]
    assert "4111 1111" not in shown and "1111" in shown
    for query in ('"4111 1111 1111 1111"', 'subject:"4111 1111"', 'description:"4111 1111"', 'comment:"4111 1111"'):
        assert idents(client, query) == [], query
    assert idents(client, "subject:1111") == [4101]


def test_nothing_of_a_vulnerable_customer_is_found(client, store):
    flag = next(iter(store.data["su_vulnerability_flags"].values()))
    for text in (flag["id"], flag["note"], *flag["indicators"], "vulnerable"):
        assert idents(client, '"' + text.replace('"', " ") + '"') == [], text


def test_the_edges_of_a_day(client, store):
    data = store.data["su_tickets"]
    for key, at in (("TKT-4101", "2026-10-02T23:59"), ("TKT-4102", "2026-10-03T00:00"), ("TKT-4103", "2026-10-03T23:59"),
                    ("TKT-4104", "2026-10-04T00:00")):
        data[key]["opened_at"] = at
    for sign, found in ((":", {4102, 4103}), ("<", {4101}), ("<=", {4101, 4102, 4103}), (">=", {4102, 4103, 4104}),
                        (">", {4104})):
        assert set(idents(client, f"created{sign}2026-10-03 created<2026-10-20")) == found


def test_months_and_years_go_back_by_the_calendar(client, store):
    data = store.data["su_tickets"]
    data["TKT-4105"]["history"].append({"at": "2028-03-31T09:59", "by": "EMP-3384", "what": "acknowledged"})
    data["TKT-4101"]["opened_at"], data["TKT-4102"]["opened_at"] = "2028-02-29T10:00", "2028-02-29T10:01"
    assert idents(client, "created>1month") == [4102]  # now is 31 March at 10:00, and February ends on the 29th
    data["TKT-4105"]["history"][-1]["at"] = "2028-02-29T09:59"
    data["TKT-4101"]["opened_at"], data["TKT-4102"]["opened_at"] = "2027-02-28T10:00", "2027-02-28T10:01"
    assert idents(client, "created>1year") == [4102]


def test_now_is_midnight_of_the_company_s_date_when_that_is_later(client, store):
    for one in store.data["su_tickets"].values():
        one.update(opened_at="2026-11-29T23:00", first_response_at=None, resolved_at=None, closed_at=None, messages=[],
                   history=[], promised_updates=[])
    assert idents(client, "created>60minutes") == [] and len(idents(client, "created>61minutes")) == 44


def test_me_is_who_acts(client, store):
    mine = plain.tickets(store.data, lambda one: one["owner_id"] == AGENT)
    assert set(idents(client, "assignee:me", headers={**H, "X-Demo-User": AGENT})) == mine != set()
    assert set(idents(client, "assignee:ME", user=AGENT)) == mine
    assert idents(client, "assignee:me") == []
    refused, held = tool(client, TOOL, {"query": "assignee:me"}, address=f"{second.MCP}?user={AGENT}")
    assert not refused and {one["id"] for one in held["results"]} == mine


# ------------------------------------------------------------------ the order
@pytest.mark.parametrize("column", SORTS)
@pytest.mark.parametrize("query", ["type:ticket", "refund"])
def test_every_sort_both_ways(client, store, query, column):
    found = plain.FINDS[query](store.data)
    for more, down in (({}, True), ({"sort_order": "desc"}, True), ({"sort_order": "asc"}, False)):
        assert idents(client, query, sort_by=column, **more) == plain.sorted_by(store.data, found, column, down)


@pytest.mark.parametrize("word, column", [("created", "created_at"), ("commented", "commented"), ("priority", "priority"),
                                          ("status", "status")])
@pytest.mark.parametrize("query", ["type:ticket", "refund"])
def test_an_order_in_the_query(client, store, query, word, column):
    """order_by and sort narrow nothing: refund finds the people and the group as before."""
    found = plain.FINDS[query](store.data)
    for terms, down in ((f"order_by:{word}", True), (f"ORDER_BY:{word} sort:DESC", True), (f"sort:asc order_by:{word}", False)):
        assert idents(client, f"{terms} {query}") == plain.sorted_by(store.data, found, column, down)


def test_the_order_without_a_sort(client, store):
    """The newest ticket first, then users, organizations and groups. desc says the same, and asc turns it round."""
    whole = plain.usual(store.data, plain.everything(store.data))
    assert idents(client, "-zebra") == idents(client, "-zebra", sort_order="desc") == whole and len(whole) == 124
    assert idents(client, "-zebra", sort_order="asc") == whole[::-1]
    assert idents(client, "order_by:status") == plain.sorted_by(store.data, set(whole), "status", True)


# ------------------------------------------------------------------ the pages
@pytest.mark.parametrize("size", [1, 7, 100])
def test_the_pages_forth_and_back(client, store, size):
    query, more = 'status<solved -"stock take" created>=2026-11-20', {"sort_by": "updated_at", "sort_order": "asc"}
    whole, pages = idents(client, query, **more), []
    held = search(client, query, per_page=size, include="tickets(users,groups)", user=AGENT, **more)
    assert held["previous_page"] is None
    while True:
        assert held["count"] == len(whole) and {"users", "groups"} <= set(held) and "meta" not in held
        pages.append([one["id"] for one in held["results"]])
        if held["next_page"] is None:
            break
        assert held["next_page"].startswith(f"{HOST}{API}/search.json?") and f"user={AGENT}" in held["next_page"]
        held = body(client.get(held["next_page"], headers=H))
    assert [ident for page in pages for ident in page] == whole and all(len(page) == size for page in pages[:-1])
    for page in pages[-2::-1]:
        held = body(client.get(held["previous_page"], headers=H))
        assert [one["id"] for one in held["results"]] == page
    assert held["previous_page"] is None


PAST = "Page {} with {} records a page begins behind record 1,000, the last one that numbered pages reach."


@pytest.mark.parametrize("page, size, good", [
    (10, 100, True), (11, 100, False), (10, 500, True), (11, 500, False), (1000, 1, True), (1001, 1, False),
    (334, 3, True), (335, 3, False), (10 ** 12, 100, False)])
def test_the_search_reaches_its_first_1000_records(client, store, page, size, good):
    """More than 100 records a page are cut to 100, so the limit is counted with 100."""
    query = {"query": "type:user", "page": page, "per_page": size}
    if good:
        held = body(get(client, "/search", **query))
        assert held["results"] == [] and held["count"] == 50 and held["next_page"] is None
        return
    says = PAST.format(page, min(size, 100))
    refused = {"error": "Insufficient Resource Error", "description": says}
    assert body(get(client, "/search", **query), 422) == refused
    assert (last(store)["outcome"], last(store)["reason"]) == ("refused", says)
    assert tool(client, TOOL, query) == (True, refused)


def test_pages_with_more_than_1000_records(client, store):
    model = store.data["su_contacts"]["CNT-2601"]
    store.data["su_contacts"] |= {f"CNT-{n}": {**model, "id": f"CNT-{n}"} for n in range(5000, 6100)}
    held = search(client, "type:user", page=10)
    assert held["count"] == 1150 and len(held["results"]) == 100
    assert held["results"][-1]["id"] == 1005968  # 31 contacts, then the 969 first of the new ones
    assert body(client.get(held["next_page"], headers=H), 422)["error"] == "Insufficient Resource Error"


# ------------------------------------------------------------------ side data
def beside(data, names, found):
    """The side data written out from the records that were found: names holds (the type, the name) of each."""
    keys = {name: set() for _, name in names}
    for kind, name in names:
        for ident in found:
            if kind == "tickets" and ident < second.M:
                one = second.ticket(data, f"TKT-{ident}")
                keys[name] |= {"users": {one["requester_id"], one["submitter_id"], one["assignee_id"]},
                               "groups": {one["group_id"]}, "organizations": {one["organization_id"]}}[name]
            if kind == "users" and second.M < ident < 3 * second.M:
                one = plain.shown(data, ident)
                keys[name] |= {one["default_group_id" if name == "groups" else "organization_id"]}
    return {name: [{key: value for key, value in plain.shown(data, ident).items() if key != "result_type"}
                   for ident in sorted(held - {None})] for name, held in keys.items()}


@pytest.mark.parametrize("include, names", [
    ("tickets(users)", [("tickets", "users")]),
    ("tickets(users,groups,organizations)", [("tickets", "users"), ("tickets", "groups"), ("tickets", "organizations")]),
    ("users(organizations,groups)", [("users", "organizations"), ("users", "groups")]),
    ("tickets(groups),users(groups)", [("tickets", "groups"), ("users", "groups")]),
    (" tickets( organizations , users ) , users(organizations)",
     [("tickets", "organizations"), ("tickets", "users"), ("users", "organizations")])])
def test_side_data_by_type(client, store, include, names):
    for query in ("refund", "organization:3000602", "type:group"):
        held = search(client, query, include=include)
        found = [one["id"] for one in held["results"]]
        expected = beside(store.data, names, found)
        assert set(held) == {"results", "facets", "count", "next_page", "previous_page", *expected}
        assert {name: held[name] for name in expected} == expected
    assert any(expected.values()) is False  # beside groups there is nothing, and the lists stay


def test_side_data_is_that_of_the_page(client, store):
    held = search(client, "type:ticket", include="tickets(organizations)", per_page=1)
    assert held["organizations"] == [second.organization(store.data, "CUS-642")] and held["results"][0]["id"] == 4126


# ------------------------------------------------------------------ the tool
def test_only_one_tool_is_this_route():
    assert [name for name, one in SPEC["tools"].items() if "ListSearchResults" in str(one.get("route"))] == [TOOL]
    assert set(SPEC["tools"][TOOL]["arguments_to"]) == set(SPEC["api"]["routes"]["ListSearchResults"]["query"]["properties"])


@pytest.mark.parametrize("args", [
    {"query": "type:ticket status<solved"}, {"query": 'group:"Returns and refunds"', "include": "tickets(users),users(groups)"},
    {"query": "refund", "sort_by": "status", "sort_order": "asc"}, {"query": "-zebra", "page": 3, "per_page": 10}])
def test_the_tool_answers_as_the_route(client, store, args):
    assert tool(client, TOOL, args) == (False, search(client, **args))
    assert client.get(f"{READ}/search", headers=H, params=args).status_code == 200


def test_the_two_spellings_of_the_address(client):
    assert body(get(client, "/search.json", query="valve")) == search(client, "valve")
