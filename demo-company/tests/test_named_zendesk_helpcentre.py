"""The help centre at the Zendesk door: articles, translations, sections, the category, and what the door supplies. The
lists are walked by pages in test_named_zendesk_paging.py."""

import pytest
from fastapi.testclient import TestClient

import named_zendesk_second as second
import named_zendesk_second_help as help_
from company_demo.named import load_spec
from company_demo.named.zendesk import helpcentre, ids
from conftest import H, create_app, make_env
from named_zendesk_second import AGENT, HOST, READ, REST, get, last, tool
from named_zendesk_second_help import CATEGORY, OWN, PERMISSION_GROUP, aid, sid

SPEC = load_spec("zendesk")["api"]["routes"]
HC = "/help_center"
NOT_FOUND = {"error": "RecordNotFound", "description": "Not found"}
INTERCOM = "/support/intercom/mcp"
AS_AGENT = {**H, "X-Demo-User": AGENT}
# every address of the help centre that has a spelling with the language and one without: the part behind help_center
TWINS = ["/articles", "/articles/12000005", "/sections", "/sections/9000003", "/sections/9900000/articles", "/categories",
         "/categories/10000001"]
ARTICLE_LISTS = ["/articles", "/sections/9900000/articles"]
LISTS = [*ARTICLE_LISTS, "/sections", "/categories"]
ONLY = "The help centre has en-gb only."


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


def bad(name, sentence):
    return {"errors": {name: [sentence]}}


def bad_page(sentence):
    return {"errors": [{"code": "InvalidPaginationParameter", "title": sentence}]}


def whole(wrapper, rows):
    return {wrapper: rows, "count": len(rows), "next_page": None, "previous_page": None}


def idents(client, path, name):
    return [one["id"] for one in body(get(client, path))[name]]


# ------------------------------------------------------------------ every record, whole
def same_article(client, store, key):
    """The article and its translation as the second mapping has them, on every address that shows them."""
    expected, words = help_.article(store.data, key), help_.translation(store.data, key)
    for path in (f"{HC}/articles/{aid(key)}", f"{HC}/en-gb/articles/{aid(key)}"):
        assert body(get(client, path)) == {"article": expected}
    assert body(get(client, f"{HC}/articles/{aid(key)}/translations")) == whole("translations", [words])
    assert body(get(client, f"{HC}/articles/{aid(key)}/translations/en-gb")) == {"translation": words}
    return expected, words


def test_the_40_articles_and_their_40_translations(client, store):
    rows = [help_.article(store.data, key) for key in help_.article_keys(store.data)]
    for path in (f"{HC}/articles", f"{HC}/en-gb/articles"):
        assert body(get(client, path, per_page=100)) == whole("articles", rows)
    assert len(rows) == 40 and all(set(row) == help_.ARTICLE_KEYS for row in rows)
    for key in help_.article_keys(store.data):
        assert set(same_article(client, store, key)[1]) == help_.TRANSLATION_KEYS


def test_what_the_40_articles_add_up_to(client):
    rows = body(get(client, f"{HC}/articles", per_page=100))["articles"]
    assert [row["id"] for row in rows if row["draft"]] == [12000038]
    assert sum(row["section_id"] == OWN for row in rows) == 23 and {row["author_id"] for row in rows} == {2003389}
    assert {(row["created_at"], row["edited_at"]) for row in rows} == {(None, None)}


def test_one_article_and_its_translation_written_out(client):
    text = ("<p>Tarnwell Distribution delivers from Ferry Row. Ferry Row and Port Ilvane are served every working day; "
            "Northgate and Marlow Reach on two set days a week; Tallowby and the farms around it once a week. The promised "
            "date is on your order confirmation.</p>")
    base = f"{HOST}{REST}/api/v2/help_center"
    same = {"html_url": None, "title": "Delivery days by area", "body": text, "locale": "en-gb", "draft": False,
            "outdated": False, "created_at": None, "updated_at": "2026-10-16T00:00:00Z"}
    assert body(get(client, f"{HC}/articles/12000005"))["article"] == {
        **same, "id": 12000005, "url": f"{base}/en-gb/articles/12000005.json", "source_locale": "en-gb", "author_id": 2003389,
        "section_id": 9000001, "user_segment_id": None, "user_segment_ids": [], "label_names": [], "content_tag_ids": [],
        "outdated_locales": [], "permission_group_id": 11000001, "promoted": False, "position": 0, "comments_disabled": True,
        "vote_count": None, "vote_sum": None, "upvote_count": None, "downvote_count": None, "edited_at": None}
    assert body(get(client, f"{HC}/articles/12000005/translations/en-gb"))["translation"] == {
        **same, "id": 13000005, "url": f"{base}/articles/12000005/translations/en-gb.json", "source_id": 12000005,
        "source_type": "Article", "created_by_id": None, "updated_by_id": None}


def test_the_21_sections_with_their_articles(client, store):
    rows = help_.sections(store.data)
    for path in (f"{HC}/sections", f"{HC}/en-gb/sections"):
        assert body(get(client, path)) == whole("sections", rows)
        for row in rows:
            assert body(get(client, f"{path}/{row['id']}")) == {"section": row}
            inside = [help_.article(store.data, key) for key in help_.article_keys(store.data)
                      if sid(help_.topic_of(store.data, key)) == row["id"]]
            assert body(get(client, f"{path}/{row['id']}/articles")) == whole("articles", inside)
    assert len(rows) == 21 and all(set(row) == help_.SECTION_KEYS for row in rows)
    empty = [row["description"] for row in rows if not idents(client, f"{HC}/sections/{row['id']}/articles", "articles")]
    assert empty == ["TP-12", "TP-13", "TP-14", "TP-20"]
    assert (rows[19]["name"], rows[20]["id"], rows[20]["position"]) == ("Other", 9900000, 1000)


def test_what_the_door_supplies_so_that_the_product_s_rules_hold(client, store):
    """The company holds nothing above its topics, no right to edit and no segment of readers."""
    for path in (f"{HC}/categories", f"{HC}/en-gb/categories"):
        assert body(get(client, path)) == whole("categories", [CATEGORY])
        assert body(get(client, f"{path}/10000001")) == {"category": CATEGORY}
    assert set(CATEGORY) == help_.CATEGORY_KEYS
    assert body(get(client, "/guide/permission_groups")) == whole("permission_groups", [PERMISSION_GROUP])
    assert body(get(client, f"{HC}/locales")) == {"locales": ["en-gb"], "default_locale": "en-gb"}
    assert body(get(client, f"{HC}/user_segments")) == whole("user_segments", [])
    assert not [name for name in store.data if name.startswith("su_") and ("segment" in name or "categor" in name)
                and name != "su_categories"]


# ------------------------------------------------------------------ records that another door makes
def test_an_article_that_the_intercom_door_makes_and_changes(client, store):
    def intercom(name, **args):
        assert second.tool(client, name, args, INTERCOM)[0] is False

    parent = second.tool(client, "get_article", {"id": "7"}, INTERCOM)[1]["parent_id"]  # KB-7 is filed under TP-3
    intercom("create_article", title="Lifting gear", body="<p>Two people.</p><p>Gloves & boots.</p>")
    made, words = same_article(client, store, "KB-9001")
    assert made["draft"] is True and made["section_id"] == OWN and made["created_at"] == made["edited_at"] is not None
    assert made["body"] == "<p>Two people.</p><p>Gloves &amp; boots.</p>"
    assert words["created_by_id"] == words["updated_by_id"] == made["author_id"]
    intercom("update_article", id="9001", state="published", parent_id=parent)
    moved, _ = same_article(client, store, "KB-9001")
    assert (moved["draft"], moved["section_id"]) == (False, 9000003) and moved["edited_at"] > made["edited_at"]
    intercom("update_article", id="5", title="Days of delivery")
    old, words = same_article(client, store, "KB-5")
    assert old["created_at"] is None and old["updated_at"] == old["edited_at"] and words["created_by_id"] is None
    assert words["updated_by_id"] is not None and old["author_id"] == 2003389
    assert body(get(client, f"{HC}/articles"))["count"] == 41


def test_a_review_after_the_last_change_is_when_the_article_was_updated(client, store):
    store.data["su_articles"]["KB-5"] |= {"changed_at": "2026-10-01T09:00", "changed_by": "EMP-3384"}
    held, _ = same_article(client, store, "KB-5")
    assert (held["edited_at"], held["updated_at"]) == ("2026-10-01T09:00:00Z", "2026-10-16T00:00:00Z")


def test_an_author_who_is_no_user_of_the_account_is_null(client, store):
    other = next(key for key, one in store.data["rg_employees"].items() if one["department_id"] != "DEP-21")
    store.data["su_articles"]["KB-5"]["owner_id"] = other
    held = body(get(client, f"{HC}/articles/12000005?include=users"))
    assert held["article"]["author_id"] is None and held["users"] == []


# ------------------------------------------------------------------ ids that lead somewhere
def test_every_id_and_every_address_of_the_help_centre_is_found(client):
    asked = "users,sections,categories,translations"
    held = body(get(client, f"{HC}/articles", per_page=100, include=asked))
    beside = {name: {one["id"] for one in held[name]} for name in ("users", "sections", "categories")}
    for one in held["articles"]:
        assert one["author_id"] in beside["users"] and one["section_id"] in beside["sections"]
        assert body(client.get(one["translations"][0]["url"], headers=H)) == {"translation": one["translations"][0]}
        plain = {name: value for name, value in one.items() if name != "translations"}
        assert body(client.get(one["url"], headers=H)) == {"article": plain}
    for one in body(get(client, f"{HC}/sections"))["sections"]:
        assert body(client.get(one["url"], headers=H)) == {"section": one} and one["category_id"] in beside["categories"]
    assert body(client.get(CATEGORY["url"], headers=H)) == {"category": CATEGORY}
    assert get(client, f"/users/{beside['users'].pop()}").status_code == 200
    group = body(get(client, "/guide/permission_groups"))["permission_groups"][0]["id"]
    assert {one["permission_group_id"] for one in held["articles"]} == {group}


# ------------------------------------------------------------------ both spellings, and the language
@pytest.mark.parametrize("path", TWINS)
def test_an_address_with_the_language_and_without(client, path):
    plain = body(get(client, f"{HC}{path}"))
    for other in (f"{HC}/en-gb{path}", f"{HC}/en-gb{path}.json", f"{HC}{path}.json", f"{HC}{path}/"):
        answer = body(get(client, other))
        for name in ("next_page",):  # the address of a page is that of the list that was asked
            if answer.get(name):
                answer[name] = answer[name].replace(f"{HC}/en-gb/", f"{HC}/")
        assert answer == plain, other
    read = client.get(f"{READ}{HC}{path}", headers=H)
    assert body(read) and read.text.replace("/rest-read/", "/rest/") == get(client, f"{HC}{path}").text
    assert body(get(client, f"{HC}{path}", headers=AS_AGENT)) == plain


@pytest.mark.parametrize("given", ["fr", "en-us", "EN-GB", "en"])
def test_another_language_is_not_there(client, store, given):
    paths = [f"{HC}/{given}{path}" for path in TWINS] + [f"{HC}/articles/12000005/translations/{given}"]
    for path in [*paths, *(f"{HC}{path}?locale={given}" for path in LISTS if path != "/categories")]:
        assert body(get(client, path), 404) == NOT_FOUND, path
        assert last(store)["reason"] == ONLY


def test_the_language_as_a_parameter(client, store):
    for path in (*ARTICLE_LISTS, "/sections"):
        held = body(get(client, f"{HC}{path}?locale=en-gb&per_page=100"))
        assert held == body(get(client, f"{HC}{path}?per_page=100"))
        assert body(get(client, f"{HC}{path}?locale="), 400) == bad("locale", "Parameter locale is shorter than 1 characters.")
    paged = body(get(client, f"{HC}/articles?locale=en-gb&per_page=30"))["next_page"]
    assert "locale=en-gb" in paged and len(body(client.get(paged, headers=H))["articles"]) == 10
    assert body(get(client, f"{HC}/en-gb/articles?locale=fr"))["count"] == 40  # the reference prints it for the other path
    assert last(store)["ignored"] == ["locale"]


# ------------------------------------------------------------------ which articles
@pytest.mark.parametrize("path", ARTICLE_LISTS)
def test_a_label_finds_nothing_because_the_company_keeps_none(client, path):
    ten = ",".join(f"label{n}" for n in range(10))
    for where in (f"{HC}{path}", f"{HC}/en-gb{path}"):
        for labels in ("delivery", "a,b", ten):
            assert body(get(client, where, label_names=labels)) == whole("articles", [])
        assert body(get(client, where, label_names=f"{ten},one"), 400) == bad(
            "label_names", "Parameter label_names holds more than 10 items.")
        assert body(get(client, where, label_names=""), 400) == bad(
            "label_names", "Parameter label_names holds fewer than 1 items.")


@pytest.mark.parametrize("path", ARTICLE_LISTS)
def test_articles_changed_at_or_after_a_time(client, store, path):
    held = body(get(client, f"{HC}{path}?per_page=100"))["articles"]
    edge = second.secs("2026-09-01")
    for start in (0, edge, edge + 1, second.secs("2027-01-01")):
        expected = [one["id"] for one in held if second.secs(one["updated_at"][:-1]) >= start]
        for where in (f"{HC}{path}", f"{HC}/en-gb{path}"):
            assert idents(client, f"{where}?per_page=100&start_time={start}", "articles") == expected
    assert 12000003 in idents(client, f"{HC}{path}?per_page=100&start_time={edge}", "articles")
    assert 12000003 not in idents(client, f"{HC}{path}?per_page=100&start_time={edge + 1}", "articles")


# ------------------------------------------------------------------ the order
def in_order(rows, name, down):
    key = {"title": lambda one: one["title"].casefold()}.get(name, lambda one: one[name])
    held = sorted([one for one in rows if one[name] is not None], key=key, reverse=down)
    return [one["id"] for one in held + [one for one in rows if one[name] is None]]


@pytest.mark.parametrize("name", ["position", "title", "created_at", "updated_at", "edited_at"])
@pytest.mark.parametrize("path", ARTICLE_LISTS)
def test_every_order_of_the_articles(client, store, path, name):
    for key, at in (("KB-3", "2026-11-02T09:00"), ("KB-1", "2026-11-03T09:00"), ("KB-2", "2026-11-02T09:00")):
        store.data["su_articles"][key] |= {"created_at": at, "changed_at": at}
    rows = body(get(client, f"{HC}{path}?per_page=100"))["articles"]
    up, down = in_order(rows, name, False), in_order(rows, name, True)
    assert (up == down) is (name == "position")  # the position is 0 on all, so equal values stand by id
    for style in ("per_page=100", "page[size]=100"):
        for query, order in ((f"sort_by={name}", up), (f"sort_by={name}&sort_order=asc", up),
                             (f"sort_by={name}&sort_order=desc", down)):
            assert idents(client, f"{HC}/en-gb{path}?{style}&{query}", "articles") == order
            assert idents(client, f"{HC}{path}?{style}&{query}&locale=en-gb", "articles") == order


@pytest.mark.parametrize("path", ARTICLE_LISTS)
def test_two_orders_want_a_language(client, store, path):
    for name in ("title", "edited_at"):
        says = f"Parameter sort_by takes {name} only with a language. Send locale=en-gb with it."
        assert body(get(client, f"{HC}{path}?sort_by={name}"), 400) == bad("sort_by", says)
        assert last(store)["reason"] == says
    assert body(get(client, f"{HC}{path}?sort_by=updated_at"))["count"] in (40, 23)


@pytest.mark.parametrize("place", ["", "/en-gb"])
def test_the_direction_alone_is_the_direction_of_the_position(client, place):
    """The position is 0 on every article, so neither spelling turns them. A section has a position of its own."""
    for path, name, turned in (("/articles", "articles", False), ("/sections/9900000/articles", "articles", False),
                               ("/sections", "sections", True), ("/categories", "categories", False)):
        for style in ("per_page=100", "page[size]=100"):
            address = f"{HC}{place}{path}?{style}"
            usual = idents(client, address, name)
            assert usual == sorted(usual)
            for word in ("asc", "desc"):
                expected = usual[::-1] if turned and word == "desc" else usual
                assert idents(client, f"{address}&sort_order={word}", name) == expected
                assert idents(client, f"{address}&sort_by=position&sort_order={word}", name) == expected


def test_the_direction_changes_nothing_on_the_one_translation(client):
    for word in ("asc", "desc"):
        assert idents(client, f"{HC}/articles/12000005/translations?sort_order={word}", "translations") == [13000005]


@pytest.mark.parametrize("place", ["", "/en-gb"])
def test_every_order_of_the_sections_and_the_category(client, place):
    """No date is held, so a sort by one gives the order of ids both ways."""
    usual = idents(client, f"{HC}/sections", "sections")
    for name in ("position", "created_at", "updated_at"):
        for word in ("", "&sort_order=asc", "&sort_order=desc"):
            turned = name == "position" and word.endswith("desc")
            found = idents(client, f"{HC}{place}/sections?sort_by={name}{word}", "sections")
            assert found == (usual[::-1] if turned else usual)
            assert idents(client, f"{HC}{place}/categories?sort_by={name}{word}", "categories") == [10000001]


# ------------------------------------------------------------------ side data
@pytest.mark.parametrize("place", ["", "/en-gb"])
def test_the_side_data_of_articles(client, store, place):
    data = store.data
    beside = {"users": [second.user(data, "EMP-3389")], "categories": [CATEGORY],
              "sections": [help_.section(data, "TP-1"), help_.section(data, "TP-2"), help_.section(data, None)]}
    for name, rows in beside.items():
        held = body(get(client, f"{HC}{place}/articles?per_page=6&include={name}"))
        assert held[name] == rows and not set(beside) - {name} & set(held) and "translations" not in held["articles"][0]
        assert f"include={name}" in held["next_page"]
    held = body(get(client, f"{HC}{place}/articles?per_page=6&include=translations"))
    assert "translations" not in held and [one["translations"] for one in held["articles"]] == [
        [help_.translation(data, f"KB-{n}")] for n in range(1, 7)]
    asked = "translations,categories,sections,users"
    held = body(get(client, f"{HC}{place}/articles/12000005?include={asked}"))
    assert held == {"article": {**help_.article(data, "KB-5"), "translations": [help_.translation(data, "KB-5")]},
                    "users": beside["users"], "categories": [CATEGORY], "sections": [help_.section(data, "TP-1")]}
    held = body(get(client, f"{HC}{place}/sections/9900000/articles?include=sections&page[size]=2"))
    assert held["sections"] == [help_.section(data, None)] and "include=sections" in held["links"]["last"]


def test_the_side_data_of_no_article_is_empty(client):
    asked = "users,sections,categories,translations"
    assert body(get(client, f"{HC}/sections/9000020/articles?include={asked}")) == {
        **whole("articles", []), "users": [], "sections": [], "categories": []}


@pytest.mark.parametrize("place", ["", "/en-gb"])
def test_the_side_data_of_sections(client, store, place):
    assert body(get(client, f"{HC}{place}/sections?include=categories")) == {
        **whole("sections", help_.sections(store.data)), "categories": [CATEGORY]}


# ------------------------------------------------------------------ translations and segments
def test_which_translations_a_caller_asks_for(client):
    for query, live, draft in (("draft=true", 0, 1), ("draft=false", 1, 0), ("outdated=true", 0, 0), ("outdated=false", 1, 1),
                               ("locales=en-gb", 1, 1), ("locales=fr", 0, 0), ("locales=fr,en-gb", 1, 1),
                               ("locales=EN-GB", 0, 0), ("draft=true&locales=en-gb&outdated=false", 0, 1)):
        for ident, count in ((12000005, live), (12000038, draft)):
            held = body(get(client, f"{HC}/articles/{ident}/translations?{query}"))
            assert held["count"] == len(held["translations"]) == count, query


def test_no_segment_because_every_article_is_for_everyone(client, store):
    path = f"{HC}/user_segments"
    nothing = {"user_segments": [], "meta": {"has_more": False, "after_cursor": None, "before_cursor": None},
               "links": {"next": None, "prev": None, "last": None}}
    for size in (1, 7, 100):
        assert body(get(client, f"{path}?page[size]={size}")) == nothing
        assert body(get(client, f"{path}?per_page={size}")) == whole("user_segments", [])
    for word in ("true", "false"):
        assert body(get(client, path, built_in=word)) == whole("user_segments", [])
    assert body(get(client, path, built_in="x"), 400) == bad("built_in", "Parameter built_in must be true or false.")
    assert body(get(client, f"{path}?page[size]=101"), 400) == bad_page(
        "page[size] must be a positive integer <= 100; got 101")
    assert body(get(client, f"{path}?page[size]=5&page=1"), 400)["errors"][0]["code"] == "InvalidPaginationParameter"
    assert body(get(client, f"{path}?page[size]=5&page[after]=x"), 400) == bad_page("page[after] is not valid")
    assert {one["user_segment_id"] for one in body(get(client, f"{HC}/articles"))["articles"]} == {None}


# ------------------------------------------------------------------ what is refused
SORTS = "Parameter sort_by must be one of: position, title, created_at, updated_at, edited_at."
FEWER = "Parameter include holds fewer than 1 items."
BAD = [("/articles", "include", "labels", "Parameter include takes users, sections, categories, translations."),
       ("/articles", "include", "", FEWER), ("/articles", "sort_by", "votes", SORTS),
       ("/articles", "sort_order", "up", "Parameter sort_order must be one of: asc, desc."),
       ("/articles", "start_time", "-1", "Parameter start_time is below 0."),
       ("/articles", "start_time", "2026-11-30", "Parameter start_time must be a whole number."),
       ("/articles/12000005", "include", "comments", "Parameter include takes users, sections, categories, translations."),
       ("/articles/12000005", "include", "", FEWER),
       ("/sections/9000003/articles", "include", "labels",
        "Parameter include takes users, sections, categories, translations."),
       ("/sections/9000003/articles", "sort_by", "votes", SORTS),
       ("/sections/9000003/articles", "sort_order", "", "Parameter sort_order must be one of: asc, desc."),
       ("/sections/9000003/articles", "start_time", "x", "Parameter start_time must be a whole number."),
       ("/sections", "include", "translations", "Parameter include takes categories."), ("/sections", "include", "", FEWER),
       ("/sections", "sort_by", "title", "Parameter sort_by must be one of: position, created_at, updated_at."),
       ("/sections", "sort_order", "up", "Parameter sort_order must be one of: asc, desc."),
       ("/categories", "sort_by", "name", "Parameter sort_by must be one of: position, created_at, updated_at."),
       ("/categories", "sort_order", "up", "Parameter sort_order must be one of: asc, desc.")]
BAD_HERE = [("draft", "yes", "Parameter draft must be true or false."),
            ("outdated", "1", "Parameter outdated must be true or false."),
            ("locales", "", "Parameter locales holds fewer than 1 items."),
            ("sort_order", "up", "Parameter sort_order must be one of: asc, desc.")]


@pytest.mark.parametrize("path, name, value, sentence", [
    *((f"{HC}{place}{path}", *more) for path, *more in BAD for place in ("", "/en-gb")),
    *((f"{HC}/articles/12000005/translations", *more) for more in BAD_HERE)])
def test_a_bad_value_is_refused_in_the_layout_of_the_help_centre(client, store, path, name, value, sentence):
    assert body(get(client, path, **{name: value}), 400) == bad(name, sentence)
    assert (last(store)["outcome"], last(store)["reason"]) == ("refused", sentence)


NOT_SERVED = {"ListArticlesByLocale": ("limit", "use per_page", f"{HC}/en-gb/articles"),
              "ShowSection": ("include", "no side data here", f"{HC}/sections/9000003"),
              "ShowSectionByLocale": ("include", "no side data here", f"{HC}/en-gb/sections/9000003"),
              "ShowCategory": ("include", "no side data here", f"{HC}/categories/10000001"),
              "ShowCategoryByLocale": ("include", "no side data here", f"{HC}/en-gb/categories/10000001"),
              "ListCategories": ("include", "no side data here", f"{HC}/categories"),
              "ListCategoriesByLocale": ("include", "no side data here", f"{HC}/en-gb/categories"),
              "ListTranslations": ("include", "no side data here", f"{HC}/articles/12000005/translations")}


def test_a_parameter_that_is_not_served_is_refused_by_name(client, store):
    def refused(path, name, why):
        says = f"This door does not serve the parameter {name}: {why}."
        for value in ("5", "categories", ""):
            assert body(get(client, path, **{name: value}), 400) == bad(name, says), path
            assert last(store)["reason"] == says

    for name, why, path in NOT_SERVED.values():
        refused(path, name, why)
    for name in ("page", "sort_order"):
        refused(f"{HC}/en-gb/articles/12000005", name, "the answer is one record")
    here = {route: set(record["not_served"]) for route, record in SPEC.items() if record["effect"] == "read"
            and record["path"].startswith(("api/v2/help_center", "api/v2/guide")) and record["not_served"]}
    assert here == {**{route: {name} for route, (name, _, _) in NOT_SERVED.items()},
                    "ShowArticleByLocale": {"page", "sort_order"}}


def test_names_the_reference_does_not_print_are_ignored_and_listed(client, store):
    assert body(get(client, f"{HC}/locales?colour=red")) == body(get(client, f"{HC}/locales"))
    assert store.calls[-2]["ignored"] == ["colour"]


@pytest.mark.parametrize("path, says", [
    *((f"/articles/{n}{more}", f"There is no article with the id {n}.")
      for n in (12000099, 13000005, 5, 9000003) for more in ("", "/translations", "/translations/en-gb")),
    *((f"/sections/{n}{more}", f"There is no section with the id {n}.")
      for n in (9000099, 12000005, 3, 10000001) for more in ("", "/articles")),
    *((f"/categories/{n}", f"There is no category with the id {n}.") for n in (10000002, 1, 9000003))])
def test_a_record_that_is_not_there(client, store, path, says):
    for place in ("", "/en-gb") if "/translations" not in path else ("",):
        assert body(get(client, f"{HC}{place}{path}"), 404) == NOT_FOUND
        assert last(store)["reason"] == says


@pytest.mark.parametrize("path", ["/articles/KB-5", "/articles/x/translations", "/sections/TP-3", "/sections/own/articles",
                                  "/categories/first", "/en-gb/articles/KB-5", "/en-gb/sections/x"])
def test_a_word_where_an_id_stands(client, path):
    assert body(get(client, f"{HC}{path}"), 404) == NOT_FOUND


def test_the_permission_groups_are_the_administrator_s(client, store):
    says = "Only an administrator may do this. EMP-3384 is an agent; EMP-3043 is the administrator."
    assert body(get(client, "/guide/permission_groups", headers=AS_AGENT), 403) == {"error": "Forbidden", "description": says}
    assert last(store)["reason"] == says
    for path in (f"{HC}/locales", f"{HC}/user_segments", f"{HC}/articles/12000038", f"{HC}/articles/12000005/translations"):
        assert body(get(client, path, headers=AS_AGENT)) == body(get(client, path))


# ------------------------------------------------------------------ tools
@pytest.mark.parametrize("name, args, rest", [
    ("listArticles", {"include": ["users", "translations"], "page": {"size": 3}, "sort_by": "updated_at",
                      "sort_order": "desc"}, "/articles?include=users,translations&page[size]=3&sort_by=updated_at&sort_order=desc"),
    ("listArticles", {"label_names": ["a", "b"], "start_time": 5, "page": 1, "per_page": 4},
     "/articles?label_names=a,b&start_time=5&page=1&per_page=4"),
    ("listSections", {"include": ["categories"], "per_page": 5, "page": 2}, "/sections?include=categories&per_page=5&page=2"),
    ("listCategories", {"sort_by": "position"}, "/categories?sort_by=position"),
    ("showArticle", {"article_id": 12000005, "include": ["sections"]}, "/articles/12000005?include=sections")])
def test_a_tool_is_the_route_with_the_language_or_the_one_without(client, store, name, args, rest):
    for more, place in (({}, ""), ({"locale": "en-gb"}, "/en-gb")):
        expected = body(get(client, f"{HC}{place}{rest}"))
        assert tool(client, f"C_helpcenter_{name}", {**args, **more}) == (False, expected)
    assert tool(client, f"C_helpcenter_{name}", {**args, "locale": "fr"}) == (True, NOT_FOUND)
    assert last(store)["reason"] == ONLY


def test_a_tool_refuses_as_its_route(client):
    path = f"{HC}/articles?sort_by=title"
    assert tool(client, "C_helpcenter_listArticles", {"sort_by": "title"}) == (True, body(get(client, path), 400))
    assert tool(client, "C_helpcenter_listArticles", {"sort_by": "title", "locale": "en-gb"})[0] is False
    assert tool(client, "C_helpcenter_showArticle", {"article_id": 5}) == (True, NOT_FOUND)


# ------------------------------------------------------------------ what part two calls
def test_what_is_ready_for_the_routes_that_change(store):
    assert set(helpcentre.CHANGEABLE["article"].values()) | set(helpcentre.CHANGEABLE["translation"].values()) <= set(
        store.data["su_articles"]["KB-5"])
    assert helpcentre.CHANGEABLE["translation"].keys() < help_.TRANSLATION_KEYS
    for key in (*store.data["su_topics"], ids.OWN_SECTION):
        assert helpcentre.section_of({"topics": helpcentre.topics_of(key)}) == key
        assert ids.section_key(store, ids.section_id(key)) == key
