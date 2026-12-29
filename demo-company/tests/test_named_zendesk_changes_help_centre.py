"""The changes of the help centre at the Zendesk door, seen from outside: through the tools, from the Intercom door, in the
company's own reads, and in the lists of the service. What each field does stands in test_named_zendesk_changes_articles.py.
"""

import copy

import pytest
from fastapi.testclient import TestClient

from company_demo.named.zendesk import article_changes, ticket_changes
from company_demo.named.zendesk.routes import ROUTES
from company_demo.named import load_spec
from conftest import H, TODAY, create_app, make_env
from named_zendesk_changes import CARD, intercom, picture, put
from named_zendesk_changes_articles import (CREATE, HC, LEAST, TRANSLATE, UPDATE, UPDATE_BY_LOCALE, changed, made, path_of,
                                            seen_everywhere, send)
from named_zendesk_second import ADMIN, AGENT, API, MCP, READ, get, last, num, tool, uid
from named_zendesk_second_help import aid, article, sid

SPEC = load_spec("zendesk")
MAKE, MOVE, WRITE = "C_helpcenter_createArticle", "C_helpcenter_updateArticle", "C_helpcenter_updateTranslation"
A_TEXT = "<h1>Book</h1><p>Call us &amp; say when.<br>Any day.</p>"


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


def test_the_six_routes_that_change_stand_in_two_files():
    both = {**ticket_changes.ROUTES, **article_changes.ROUTES}
    assert set(article_changes.ROUTES) == {CREATE, UPDATE, UPDATE_BY_LOCALE, TRANSLATE} and len(both) == 6
    assert set(both) == {name for name, one in SPEC["api"]["routes"].items() if one["effect"] == "change"}
    assert all(ROUTES[name] is made_by for name, made_by in both.items())


# ------------------------------------------------------------------ the tool is the route
PLACE, HERE = {"locale": "en-gb", "section_id": 9000003}, {"article_id": 12000012}
CALLS = [  # the tool, its arguments, the route it is
    (MAKE, {**PLACE, "article": {**LEAST, "body": A_TEXT, "draft": True}}, CREATE),
    (MAKE, {**PLACE, "article": LEAST, "notify_subscribers": False}, CREATE),
    (MAKE, {**PLACE, "article": {"promoted": True}, "notify_subscribers": True}, CREATE),
    (MAKE, {**PLACE, "locale": "fr", "article": LEAST}, CREATE), (MAKE, {**PLACE, "section_id": 3, "article": LEAST}, CREATE),
    (MOVE, {**HERE, "article": {"section_id": 9000003}}, UPDATE), (MOVE, {**HERE, "article": {}}, UPDATE),
    (MOVE, {**HERE, "article": {"title": "New"}}, UPDATE), (MOVE, {**HERE, "article": {"section_id": 1}}, UPDATE),
    (MOVE, {**HERE, "locale": "en-gb", "article": {"section_id": 9900000}}, UPDATE_BY_LOCALE),
    (MOVE, {**HERE, "locale": "en-gb", "article": {"draft": True, "section_id": 9000003}}, UPDATE_BY_LOCALE),
    (MOVE, {**HERE, "locale": "fr", "article": {"section_id": 9000003}}, UPDATE_BY_LOCALE),
    (WRITE, {**HERE, "locale": "en-gb", "translation": {"title": "New", "body": A_TEXT, "draft": True}}, TRANSLATE),
    (WRITE, {**HERE, "locale": "en-gb", "translation": {"title": "", "body": CARD}}, TRANSLATE),
    (WRITE, {**HERE, "locale": "en-gb", "translation": {}}, TRANSLATE),
    # refused by the shared checks: the field stands under its own name, by the tool as by the route
    (MOVE, {**HERE, "article": {"position": "x"}}, UPDATE), (MAKE, {**PLACE, "article": {**LEAST, "colour": 1}}, CREATE),
    (WRITE, {**HERE, "locale": "en-gb", "translation": {"title": 5}}, TRANSLATE),
    (WRITE, {**HERE, "locale": "fr", "translation": {"title": "New"}}, TRANSLATE)]


@pytest.mark.parametrize("name, args, route", CALLS)
def test_a_tool_answers_and_writes_as_its_route(client, store, name, args, route):
    record = SPEC["api"]["routes"][route]
    inside = {word: value for word, value in args.items() if word in ("article", "translation", "notify_subscribers")}
    path = record["path"].format(**{word: value for word, value in args.items() if word not in inside})
    reply = client.request(record["method"], f"/support/zendesk/rest/{path}", headers=H, json=inside)
    assert last(store)["operation"] == route
    by_route, listed = picture(store), last(store)
    store.reset()
    refused, says = tool(client, name, args)
    assert (refused, says) == (reply.status_code >= 400, reply.json())
    assert picture(store) == by_route
    assert (last(store)["operation"], last(store)["outcome"], last(store)["system"]) == (name, listed["outcome"], "support")
    assert last(store).get("reason") == listed.get("reason")


def test_a_tool_acts_as_the_user_of_the_address(client, store):
    refused, says = tool(client, WRITE, {**HERE, "locale": "en-gb", "translation": {"title": "x"}}, f"{MCP}?user={AGENT}")
    assert refused is False and says["translation"]["updated_by_id"] == uid(AGENT)
    refused, says = tool(client, MAKE, {**PLACE, "article": LEAST}, f"{MCP}?user={AGENT}")
    assert refused is False and says["article"]["author_id"] == uid(AGENT)


def test_where_only_reading_is_open(client, store):
    before = picture(store)
    for route, sent in ((CREATE, LEAST), (UPDATE, {"section_id": 9000003}), (UPDATE_BY_LOCALE, {}), (TRANSLATE, {"title": "x"})):
        for address in (f"{READ}{path_of(route)}", f"{API}{path_of(route)}?effects=read"):
            reply = client.request("POST" if route == CREATE else "PUT", address, headers=H,
                                   json={"translation" if route == TRANSLATE else "article": sent})
            assert reply.status_code == 403 and reply.json()["error"]["title"] == "Forbidden", reply.text
            assert picture(store) == before and last(store)["outcome"] == "refused"
    for name, args, _ in CALLS:
        refused, says = tool(client, name, args, f"{MCP}?effects=read")
        assert refused and "lists only the tools that read" in says and picture(store) == before
    assert client.get("/admin/changes", headers=H).json()["changed"] is False


# ------------------------------------------------------------------ the other door
def through_both(client, store, by_intercom, route, key, sent, user=ADMIN):
    """The record after the same change through each door, each on a company of its own."""
    store.reset()
    name, args = by_intercom
    stopped, says = intercom(client, name, args, user)
    assert stopped is False, says
    there = picture(store)
    store.reset()
    assert send(client, route, path_of(route, key, None), sent, user).status_code in (200, 201)
    assert picture(store) == there
    return there[0]["su_articles"]


@pytest.mark.parametrize("args, route, sent", [
    ({"title": " New words "}, TRANSLATE, {"title": " New words "}), ({"body": A_TEXT}, TRANSLATE, {"body": A_TEXT}),
    ({"body": ""}, TRANSLATE, {"body": ""}), ({"state": "draft"}, TRANSLATE, {"draft": True}),
    ({"title": "T", "body": "Within 30 calendar days", "state": "draft"}, TRANSLATE,
     {"title": "T", "body": "Within 30 calendar days", "draft": True}),
    ({"parent_id": 800003}, UPDATE, {"section_id": 9000003}), ({"parent_id": 800003}, UPDATE_BY_LOCALE, {"section_id": 9000003})])
@pytest.mark.parametrize("user", [ADMIN, AGENT])
def test_the_same_change_through_both_doors_gives_the_same_record(client, store, args, route, sent, user):
    held = through_both(client, store, ("update_article", {"id": 12, **args}), route, "KB-12", sent, user)["KB-12"]
    assert (held["changed_at"], held["changed_by"]) == (f"{TODAY}T00:00", user)


@pytest.mark.parametrize("args, sent", [
    ({"title": " a <b>b</b> ", "state": "published"}, {"title": " a <b>b</b> "}),
    ({"title": "T", "body": A_TEXT}, {"title": "T", "body": A_TEXT, "draft": True})])
def test_the_same_new_article_through_both_doors(client, store, args, sent):
    assert "KB-9001" in through_both(client, store, ("create_article", args), CREATE, "KB-9001", {**sent, "locale": "en-gb"}, AGENT)


def test_a_draft_is_published_through_both_doors(client, store):
    assert through_both(client, store, ("update_article", {"id": 38, "state": "published"}), TRANSLATE, "KB-38",
                        {"draft": False})["KB-38"]["published"] is True


def test_a_change_there_is_seen_here(client, store):
    for args in ({"title": "Other"}, {"body": A_TEXT}, {"state": "draft"}, {"parent_id": 800003}, {"description": "Short"}):
        assert intercom(client, "update_article", {"id": 12, **args}, AGENT)[0] is False
        seen_everywhere(client, store, "KB-12")
    stopped, says = intercom(client, "create_article", {"title": "From there", "body": "x", "parent_id": 800012}, AGENT)
    assert stopped is False and says["id"] == "9001"
    seen_everywhere(client, store, "KB-9001")
    assert get(client, f"{HC}/articles/12009001").json()["article"]["author_id"] == uid(AGENT)
    # and the two doors count with one counter
    made(client, store, LEAST, number=9002)
    assert intercom(client, "create_article", {"title": "Third"})[1]["id"] == "9003"


def test_changes_through_both_doors_in_turn_stand_a_minute_apart(client, store):
    changed(client, store, TRANSLATE, "KB-12", {"title": "One"}, {"title": "One"})
    assert intercom(client, "update_article", {"id": 12, "title": "Two"}, AGENT)[0] is False
    assert store.data["su_articles"]["KB-12"]["changed_at"] == f"{TODAY}T00:01"
    changed(client, store, UPDATE, "KB-12", {"section_id": sid(None)}, {"topics": []}, f"{TODAY}T00:02")
    seen_everywhere(client, store, "KB-12")


# ------------------------------------------------------------------ the company's own reads
OWN = ("/support/help-articles", "/support/help-articles?q=return", "/support/knowledge-gaps",
       "/support/knowledge-gaps?month=2026-11")


def test_the_company_reads_its_articles_after_every_kind_of_change(client, store):
    def read():
        for path in OWN:
            reply = client.get(path, headers=H)
            assert reply.status_code == 200, (path, reply.text)

    made(client, store, {**LEAST, "body": "Return it."}, {"text": "Return it.", "written_in_full": True}, topic="TP-12")
    read()
    for key in [one for one in store.data["su_articles"] if one != "KB-9001"]:
        for route, sent in ((UPDATE, {"section_id": 9000001}), (UPDATE_BY_LOCALE, {"section_id": 9900000}),
                            (TRANSLATE, {"title": "Other"}), (TRANSLATE, {"body": "New text."}), (TRANSLATE, {"body": ""}),
                            (TRANSLATE, {"draft": True}), (TRANSLATE, {"draft": False})):
            reply = send(client, route, path_of(route, key), sent)
            assert reply.status_code == 200, reply.text
        read()
        assert get(client, f"{HC}/articles/{aid(key)}").json()["article"] == article(store.data, key)
    for ticket in ("TKT-4101", "TKT-4118"):  # an answer quotes articles
        assert client.get(f"/support/tickets/{ticket}/reply-context", headers=H).status_code == 200


def test_the_company_s_search_finds_the_new_words(client, store):
    def found(word):
        return [one["id"] for one in client.get("/support/help-articles", headers=H, params={"q": word}).json()["items"]]

    assert found("zebra") == []
    changed(client, store, TRANSLATE, "KB-5", {"title": "Zebra crossing"}, {"title": "Zebra crossing"})
    assert found("zebra") == ["KB-5"]
    send(client, TRANSLATE, path_of(TRANSLATE, "KB-5"), {"draft": True})
    assert found("zebra") == []
    # the search of the door looks at tickets, people, organizations and groups, and at no article
    assert get(client, "/search?query=zebra").json()["count"] == 0


# ------------------------------------------------------------------ the lists of the service, and a reset
def test_changes_calls_and_a_reset(client, store):
    start = copy.deepcopy(store.data)
    send(client, CREATE, path_of(CREATE), {**LEAST, "draft": True})
    send(client, TRANSLATE, path_of(TRANSLATE, "KB-9001"), {"draft": False})
    send(client, TRANSLATE, path_of(TRANSLATE, "KB-12"), {"title": "New"})
    send(client, UPDATE, path_of(UPDATE, "KB-5"), {"section_id": 9000003})
    send(client, UPDATE_BY_LOCALE, path_of(UPDATE_BY_LOCALE, "KB-6"), {"section_id": 9000002})  # where it stands
    tool(client, WRITE, {"article_id": 12000038, "locale": "en-gb", "translation": {"draft": False}})
    send(client, CREATE, path_of(CREATE), {})
    changes = client.get("/admin/changes", headers=H).json()
    assert changes["record_sets"] == {"su_articles": {"added": ["KB-9001"], "removed": [], "changed": {
        "KB-5": ["changed_at", "changed_by", "topics"], "KB-12": ["changed_at", "changed_by", "title"],
        "KB-38": ["changed_at", "changed_by", "published"]}}}
    assert changes["changed_by"] == {"support": ["su_articles"]}
    calls = [one for one in client.get("/admin/calls", headers=H).json()["items"] if one.get("door") == "zendesk"]
    assert [(one["operation"], one["outcome"], one["status"]) for one in calls] == [
        (CREATE, "applied", 201), (TRANSLATE, "applied", 200), (TRANSLATE, "applied", 200), (UPDATE, "applied", 200),
        (UPDATE_BY_LOCALE, "applied", 200), (WRITE, "applied", None), (CREATE, "refused", 400)]
    assert {(one["system"], one["effect"]) for one in calls} == {("support", "change")}
    assert client.post("/admin/reset/support", headers=H).json()["put_back"] == ["su_articles"]
    assert store.data == start and not store.counters
    made(client, store, LEAST)  # the first number again


def test_a_change_of_a_ticket_and_of_an_article_leave_each_other_alone(client, store):
    changed(client, store, TRANSLATE, "KB-12", {"title": "New"}, {"title": "New"})
    articles = copy.deepcopy(store.data["su_articles"])
    assert put(client, "TKT-4118", {"comment": {"body": "x"}}).status_code == 200
    assert store.data["su_articles"] == articles and num("KB-12") == 12
