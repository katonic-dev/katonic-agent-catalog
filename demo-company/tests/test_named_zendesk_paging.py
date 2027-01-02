"""The paging of the Zendesk door on the lists of tickets, their trail, people, views and the help centre: both styles walked forth and back, and what is refused."""

import base64
from urllib.parse import parse_qsl, urlsplit

import pytest
from fastapi.testclient import TestClient

from company_demo.named import load_spec
from company_demo.named.routes import RouteCall, RouteError
from company_demo.named.zendesk import DOOR, paging
from conftest import H, create_app, make_env
from named_zendesk_second import AGENT, HOST, REST, get, last, tool

LISTS = {"/tickets": ("tickets", 44), "/tickets/4153/comments": ("comments", 4), "/users": ("users", 50),
         "/organizations": ("organizations", 25), "/groups": ("groups", 5), "/ticket_fields": ("ticket_fields", 18),
         "/tickets/4157/audits": ("audits", 5), "/ticket_metrics": ("ticket_metrics", 44), "/views": ("views", 8),
         "/views/6000011/tickets": ("tickets", 13), "/help_center/articles": ("articles", 40),
         "/help_center/en-gb/articles": ("articles", 40), "/help_center/sections/9900000/articles": ("articles", 23),
         "/help_center/en-gb/sections/9900000/articles": ("articles", 23), "/help_center/sections": ("sections", 21),
         "/help_center/en-gb/sections": ("sections", 21), "/help_center/categories": ("categories", 1),
         "/help_center/en-gb/categories": ("categories", 1),
         "/help_center/articles/12000005/translations": ("translations", 1)}
NUMBERED = [path for path in LISTS if path != "/ticket_fields"]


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
    return reply.json()


def bad_page(sentence):
    return {"errors": [{"code": "InvalidPaginationParameter", "title": sentence}]}


def everyone(client, path):
    """The ids of the whole list, in its order."""
    held = body(get(client, path, **({"per_page": 100} if path in NUMBERED else {})))
    ids = [one["id"] for one in held[LISTS[path][0]]]
    assert held["count"] == len(ids) == len(set(ids)) == LISTS[path][1] and held["next_page"] is None
    return ids


def follow(client, address):
    assert address.startswith(f"{HOST}{REST}/api/v2/") and address.split("?")[0].endswith(".json")
    return body(client.get(address, headers=H))


# ------------------------------------------------------------------ numbered pages
@pytest.mark.parametrize("size", [1, 7, 100])
@pytest.mark.parametrize("path", NUMBERED)
def test_numbered_pages_forth_and_back(client, path, size):
    name, whole, pages = LISTS[path][0], everyone(client, path), []
    held = body(get(client, path, per_page=size))
    assert held["previous_page"] is None
    while True:
        assert held["count"] == len(whole) and "meta" not in held and "links" not in held
        pages.append([one["id"] for one in held[name]])
        if held["next_page"] is None:
            break
        held = follow(client, held["next_page"])
    assert [ident for page in pages for ident in page] == whole and all(len(page) == size for page in pages[:-1])
    for page in pages[-2::-1]:
        held = follow(client, held["previous_page"])
        assert [one["id"] for one in held[name]] == page
    assert held["previous_page"] is None


def test_the_edges_of_numbered_pages(client):
    held = body(get(client, "/tickets?page=9&per_page=20&include=users"))
    assert held["tickets"] == held["users"] == [] and held["count"] == 44 and held["next_page"] is None
    assert held["previous_page"] == f"{HOST}{REST}/api/v2/tickets.json?include=users&per_page=20&page=8"
    assert len(body(get(client, "/tickets?per_page=500"))["tickets"]) == 44
    assert body(get(client, "/tickets?page=100&per_page=500"))["tickets"] == []
    says = "page goes to 100. Narrow the list, or use page[size]."
    assert body(get(client, "/tickets?page=101&per_page=1"), 400) == bad_page(says)


def test_more_than_100_records_a_page_is_cut_to_100(client, store):
    model = store.data["su_contacts"]["CNT-2601"]
    store.data["su_contacts"] |= {f"CNT-{n}": {**model, "id": f"CNT-{n}"} for n in range(5000, 5060)}
    held = body(get(client, "/users?per_page=500"))
    assert len(held["users"]) == 100 and held["count"] == 110
    assert len(follow(client, held["next_page"])["users"]) == 10


@pytest.mark.parametrize("query, says", [
    ("page=0", "Parameter page is below 1."), ("page=x", "Parameter page must be a whole number."),
    ("page=", "Parameter page must be a whole number."), ("per_page=0", "Parameter per_page is below 1."),
    ("per_page=ten", "Parameter per_page must be a whole number."),
    ("page=1&page=2", "Parameter page is sent more than once. Send it once."),
])
def test_a_page_that_is_no_number_is_refused(client, store, query, says):
    assert body(get(client, f"/tickets?{query}"), 400) == bad_page(says)
    assert last(store)["reason"] == says


# ------------------------------------------------------------------ pages by cursor
@pytest.mark.parametrize("size", [1, 7, 100])
@pytest.mark.parametrize("path", list(LISTS))
def test_pages_by_cursor_forth_and_back(client, path, size):
    name, whole, pages = LISTS[path][0], everyone(client, path), []
    held = body(get(client, f"{path}?page[size]={size}"))
    assert held["links"]["prev"] is None
    links = {"next", "prev", "last"} if path.startswith("/help_center/") else {"next", "prev"}
    final = follow(client, held["links"]["last"])[name] if "last" in links else None
    while True:
        assert "count" not in held and set(held["links"]) == links
        assert set(held["meta"]) == {"has_more", "after_cursor", "before_cursor"}
        pages.append([one["id"] for one in held[name]])
        assert held["meta"]["has_more"] is (held["links"]["next"] is not None)
        if not held["meta"]["has_more"]:
            break
        by_hand = body(get(client, f"{path}?page[size]={size}&page[after]={held['meta']['after_cursor']}"))
        held = follow(client, held["links"]["next"])
        assert by_hand == held
    assert [ident for page in pages for ident in page] == whole and all(len(page) == size for page in pages[:-1])
    assert final is None or [one["id"] for one in final] == pages[-1]
    for page in pages[-2::-1]:
        by_hand = body(get(client, f"{path}?page[size]={size}&page[before]={held['meta']['before_cursor']}"))
        held = follow(client, held["links"]["prev"])
        assert by_hand == held and [one["id"] for one in held[name]] == page
        assert held["links"]["next"] is not None  # has_more speaks of the way the caller goes, the links of both
        assert held["meta"]["has_more"] is (held["links"]["prev"] is not None)
    assert held["links"]["prev"] is None


@pytest.mark.parametrize("size", [1, 7])
@pytest.mark.parametrize("path", ["/tickets", "/help_center/articles"])
def test_backwards_by_the_loop_of_the_product(client, path, size):
    """From the last page follow links.prev, and go on as long as has_more is true."""
    name, whole = LISTS[path][0], everyone(client, path)
    held = body(get(client, f"{path}?page[size]={size}"))
    while held["meta"]["has_more"]:
        held = follow(client, held["links"]["next"])
    pages, going = [[one["id"] for one in held[name]]], True
    while going:
        held = follow(client, held["links"]["prev"])
        pages.insert(0, [one["id"] for one in held[name]])
        going = held["meta"]["has_more"]
    assert [ident for page in pages for ident in page] == whole and pages[0] == whole[:size]
    assert held["links"]["prev"] is None


def test_an_empty_page_has_no_cursor_and_no_link(client):
    held = body(get(client, "/tickets?page[size]=5&external_id=none"))
    assert held == {"tickets": [], "meta": {"has_more": False, "after_cursor": None, "before_cursor": None},
                    "links": {"next": None, "prev": None}}
    first = body(get(client, "/groups?page[size]=5"))
    behind = body(get(client, f"/groups?page[size]=5&page[after]={first['meta']['after_cursor']}"))
    assert behind == {"groups": [], "meta": held["meta"], "links": held["links"]}
    before = body(get(client, f"/groups?page[size]=5&page[before]={first['meta']['before_cursor']}"))
    assert before == behind
    first = body(get(client, "/help_center/sections?page[size]=21"))  # the last page is still the last page
    behind = body(get(client, f"/help_center/sections?page[size]=21&page[after]={first['meta']['after_cursor']}"))
    assert behind == {"sections": [], "meta": held["meta"], "links": {**held["links"], "last": first["links"]["last"]}}


def test_a_list_that_shrank_ends_and_does_not_fail(client, store):
    cursor = body(get(client, "/tickets?page[size]=40"))["meta"]["after_cursor"]
    for key in list(store.data["su_tickets"])[:10]:
        del store.data["su_tickets"][key]
    held = body(get(client, f"/tickets?page[size]=40&page[after]={cursor}"))
    assert held["tickets"] == [] and held["meta"]["has_more"] is False
    assert held["links"] == {"next": None, "prev": None}


@pytest.mark.parametrize("path", list(LISTS))
def test_a_page_size_that_does_not_fit_gets_the_printed_text(client, path):
    for sent in ("0", "-1", "101", "x"):
        says = f"page[size] must be a positive integer <= 100; got {sent}"
        assert body(get(client, f"{path}?page[size]={sent}"), 400) == bad_page(says)


def test_a_page_size_that_does_not_fit_through_a_tool(client):
    for sent in (0, -1, 101, "x"):
        says = f"page[size] must be a positive integer <= 100; got {sent}"
        assert tool(client, "C_zendesk-public-api_list_tickets", {"page": {"size": sent}}) == (True, bad_page(says))


def test_a_name_inside_page_that_does_not_exist_is_refused(client):
    reply = body(get(client, "/tickets?page[number]=2"), 400)
    assert reply["errors"][0]["code"] == "InvalidPaginationParameter"
    assert reply["errors"][0]["title"].startswith("Unknown parameter page[number]. This route takes ")


# ------------------------------------------------------------------ a cursor without a size
@pytest.mark.parametrize("name", ["page[after]", "page[before]"])
def test_a_cursor_without_a_size_is_not_read_and_the_list_of_calls_says_so(client, store, name):
    for path in LISTS:
        assert body(get(client, f"{path}?{name}=anything")) == body(get(client, path))
        entry = store.calls[-2]
        assert entry["outcome"] == "answered"
        assert entry["reason"] == f"The cursor in {name} was not read, because page[size] was missing."
        assert "reason" not in store.calls[-1]


def test_a_cursor_without_a_size_leaves_the_numbered_page_that_was_named(client, store):
    held = body(get(client, "/tickets?page[after]=x&page[before]=y&page=2&per_page=3"))
    assert held == body(get(client, "/tickets?page=2&per_page=3"))
    assert "page[after]" not in held["next_page"]
    assert tool(client, "C_zendesk-public-api_list_tickets", {"page": {"after": "x"}, "per_page": 3})[1] == body(
        get(client, "/tickets?per_page=3"))
    assert store.calls[-2]["reason"] == "The cursor in page[after] was not read, because page[size] was missing."


# ------------------------------------------------------------------ two styles in one call, and cursors that are not ours
def test_two_styles_in_one_call_are_refused(client):
    end = "Send page[size] for paging by cursor, or page and per_page for numbered pages."
    for path in NUMBERED:
        assert body(get(client, f"{path}?page[size]=5&page=1"), 400) == bad_page(f"page[size] cannot come with page. {end}")
    assert body(get(client, "/users?page[size]=5&per_page=5"), 400) == bad_page(f"page[size] cannot come with per_page. {end}")
    assert body(get(client, "/users?page[size]=5&per_page=5&page=2"), 400) == bad_page(
        f"page[size] cannot come with page and per_page. {end}")
    assert body(get(client, "/users?page[size]=5&page[after]=x&page[before]=y"), 400) == bad_page(
        "page[after] cannot come with page[before]. Send one of them.")


def test_a_cursor_of_another_list_size_or_order_or_with_a_letter_changed_is_refused(client, store):
    held = body(get(client, "/tickets?page[size]=5"))
    after = held["meta"]["after_cursor"]
    changed = after[:-1] + ("A" if after[-1] != "A" else "B")
    longer = base64.urlsafe_b64encode(b"5.0000000000000000").decode().rstrip("=")
    for path, cursor in (("/users?page[size]=5", after), ("/tickets?page[size]=6", after),
                         ("/tickets?page[size]=5&sort=id", after), ("/tickets?page[size]=5&include=users", after),
                         ("/tickets?page[size]=5", changed), ("/tickets?page[size]=5", longer),
                         ("/tickets?page[size]=5", ""), ("/tickets?page[size]=5", "é")):
        for name in ("page[after]", "page[before]"):
            assert body(get(client, f"{path}&{name}={cursor}"), 400) == bad_page(f"{name} is not valid")
            assert last(store)["reason"] == "This is not a cursor of this list with the same parameters and page size."
    assert body(get(client, f"/tickets?page[size]=5&user={AGENT}&page[after]={after}"))["tickets"][0]["id"] == 4106


# ------------------------------------------------------------------ the addresses of the pages
def test_a_page_address_carries_the_same_parameters_and_lists_in_their_form(client):
    query = "role=end-user&role=agent&include=organizations,groups"
    whole = [one["id"] for one in body(get(client, f"/users?{query}"))["users"]]
    assert len(whole) == 49
    for style in ("per_page=30", "page[size]=30"):
        held = body(get(client, f"/users?{query}&{style}"))
        address = held["links"]["next"] if "links" in held else held["next_page"]
        assert "role=end-user&role=agent" in address and "include=organizations,groups" in address
        following = follow(client, address)
        assert [one["id"] for one in held["users"] + following["users"]] == whole
        assert "groups" in following and "organizations" in following


def test_the_lists_that_take_a_cursor_are_recorded_so():
    routes = load_spec("zendesk")["api"]["routes"].values()
    both = [route for route in routes if "page[size]" in route["query"]["properties"]] if routes else []
    assert len(both) == 24 and all(route["paging"]["cursor_in"] == ["page[after]", "page[before]"] for route in both)


# ------------------------------------------------------------------ what only the later routes use, by hand
@pytest.fixture()
def paged(app, store):
    """One page of the numbers 1 to count, through a route's own record of paging, whether its code is built or not."""
    def of(route, count, query=None, **more):
        call = RouteCall(ctx=app.state.ctx, door=DOOR, route=route, record=DOOR.api["routes"][route], query=query or {},
                         base=f"{HOST}{REST}")
        return paging.page_of(call, list(range(1, count + 1)), "rows", lambda n: n, **more).body
    return of


def cursor_in(address, name):
    return dict(parse_qsl(urlsplit(address).query))[name]


def test_the_list_of_all_audits_has_four_fields_at_the_top_and_its_own_size(paged):
    first = paged("ListTicketAudits", 250)
    assert list(first) == ["rows", "after_url", "after_cursor", "before_url", "before_cursor"]
    assert first["rows"] == list(range(1, 101)) and first["before_url"] is None
    second = paged("ListTicketAudits", 250, {"page[after]": first["after_cursor"]})
    assert second["rows"] == list(range(101, 201))
    assert cursor_in(first["after_url"], "page[after]") == first["after_cursor"]
    assert paged("ListTicketAudits", 250, {"page[before]": second["before_cursor"]})["rows"] == first["rows"]
    third = paged("ListTicketAudits", 250, {"page[after]": second["after_cursor"]})
    assert third["rows"] == list(range(201, 251)) and third["after_url"] is None


def test_a_search_reaches_its_first_1000_records(paged):
    held = paged("ListSearchResults", 1500, {"query": "x", "page": 10}, more={"facets": None})
    assert held["rows"][-1] == 1000 and held["count"] == 1500 and held["facets"] is None
    with pytest.raises(RouteError) as stopped:
        paged("ListSearchResults", 1500, {"query": "x", "page": 11})
    assert stopped.value.status == 422 and stopped.value.payload["error"] == "Insufficient Resource Error"


@pytest.mark.parametrize("count, final", [(0, None), (1, [1]), (10, list(range(6, 11))), (12, [11, 12])])
def test_a_list_of_the_help_centre_names_its_last_page(paged, count, final):
    address = paged("ListArticles", count, {"page[size]": 5}, last=True)["links"]["last"]
    if final is None:
        assert address is None
    else:
        query = {"page[size]": 5, "page[after]": cursor_in(address, "page[after]")}
        assert paged("ListArticles", count, query, last=True)["rows"] == final
    assert len(paged("ListArticles", 40)["rows"]) == 30  # the help centre's own size of a page


def test_the_directions_a_route_chooses_itself(app, store):
    def order(route, query, **more):
        call = RouteCall(ctx=app.state.ctx, door=DOOR, route=route, record=DOOR.api["routes"][route], query=query)
        return paging.sorted_as_asked(call, [3, 1, 2], {"created_at": lambda n: n, "status": lambda n: n}, lambda n: n, **more)

    falls = {"created_at"}
    assert order("ListSearchResults", {"sort_by": "created_at"}, falls=falls) == [3, 2, 1]
    assert order("ListSearchResults", {"sort_by": "created_at", "sort_order": "asc"}, falls=falls) == [1, 2, 3]
    assert order("ListSearchResults", {"sort_by": "status"}, falls=falls) == [1, 2, 3]
    assert order("ListTicketsFromView", {"sort_order": "desc"}, turns=False) == [3, 1, 2]
    assert order("ListTicketsFromView", {"sort_order": "desc"}) == [2, 1, 3]
    assert paging.whole_list("rows", [1]) == {"rows": [1], "count": 1, "next_page": None, "previous_page": None}
