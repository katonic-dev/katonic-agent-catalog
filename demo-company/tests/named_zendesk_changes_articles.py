"""What the tests of the help centre's changes at the Zendesk door share. This file holds no test and imports nothing of the
door.

changed() and made() send a change and compare the whole store with what the test wrote out by hand. refused() sends what
is refused and compares the whole store with what it was. What an answer must hold is worked out by the second mapping
(named_zendesk_second_help.py).
"""

import named_zendesk_second as second
import named_zendesk_second_help as help_
from conftest import H, TODAY
from named_zendesk_changes import intercom, picture
from named_zendesk_second import ADMIN, API, get, last, num, tool
from named_zendesk_second_help import CATEGORY, aid, sid

HC = "/help_center"
MIDNIGHT = f"{TODAY}T00:00"            # the time of the first change of an article: the company's date has begun
NOT_FOUND = {"error": "RecordNotFound", "description": "Not found"}
LEAST = {"title": "Bank holidays", "locale": "en-gb"}
# the record that a new article with the least becomes, in the door's own section
MADE = {"id": "KB-9001", "title": "Bank holidays", "text": "", "topics": [], "reviewed_on": TODAY, "published": True,
        "written_in_full": False, "restates": [], "figures": [], "owner_id": ADMIN, "created_at": MIDNIGHT,
        "changed_at": MIDNIGHT, "created_by": ADMIN, "changed_by": ADMIN}
CREATE, UPDATE, UPDATE_BY_LOCALE, TRANSLATE = "CreateArticle", "UpdateArticle", "UpdateArticleByLocale", "UpdateTranslation"
WRAPPER = {CREATE: "article", UPDATE: "article", UPDATE_BY_LOCALE: "article", TRANSLATE: "translation"}


# ------------------------------------------------------------------ sending
def path_of(route, key="KB-12", topic=None):
    """The path of one of the four routes: for an article, or for the section of a topic, None for the door's own."""
    return {CREATE: f"{HC}/en-gb/sections/{sid(topic)}/articles", UPDATE: f"{HC}/articles/{aid(key)}",
            UPDATE_BY_LOCALE: f"{HC}/en-gb/articles/{aid(key)}", TRANSLATE: f"{HC}/articles/{aid(key)}/translations/en-gb"}[route]


def send(client, route, path, sent, user=None, **more):
    """Send the fields of an article or a translation. more stands beside them in the body."""
    return client.request("POST" if route == CREATE else "PUT", f"{API}{path}", headers=H, params={"user": user} if user else None,
                          json={WRAPPER[route]: sent, **more})


# ------------------------------------------------------------------ a change that takes, and one that does not
def changed(client, store, route, key, sent, fields=None, at=MIDNIGHT, user=None):
    """Send an update. fields are ALL that differs in the record afterwards, without the time and the person. None: the
    update writes nothing."""
    expected, counters = picture(store)
    if fields is not None:
        expected["su_articles"][key] |= {**fields, "changed_at": at, "changed_by": user or ADMIN}
    reply = send(client, route, path_of(route, key), sent, user)
    assert reply.status_code == 200, reply.text
    assert store.data == expected and store.counters == counters
    shown = help_.translation if route == TRANSLATE else help_.article
    assert reply.json() == {WRAPPER[route]: shown(expected, key)}
    listed = last(store)
    assert (listed["operation"], listed["outcome"], listed["status"]) == (route, "applied", 200)
    return reply.json()[WRAPPER[route]]


def made(client, store, sent, fields=None, topic=None, user=None, number=9001, **more):
    """Send a new article. fields are what differs from MADE."""
    by, key, (expected, counters) = user or ADMIN, f"KB-{number}", picture(store)
    record = {**MADE, **dict.fromkeys(("owner_id", "created_by", "changed_by"), by), **(fields or {}), "id": key,
              "topics": [topic] if topic else []}
    expected["su_articles"][key] = record
    reply = send(client, CREATE, path_of(CREATE, topic=topic), sent, user, **more)
    assert reply.status_code == 201, reply.text
    assert store.data == expected and store.counters == {**counters, "intercom-article": number + 1}
    assert reply.json() == {"article": help_.article(expected, key)}
    assert (last(store)["operation"], last(store)["outcome"], last(store)["status"]) == (CREATE, "applied", 201)
    return reply.json()["article"]


def refused(client, store, route, path, sent, body, status=400, user=None, **more):
    """Send what is refused with this body. Nothing in the store may differ, and no number is used."""
    before = picture(store)
    reply = send(client, route, path, sent, user, **more)
    assert (reply.status_code, reply.json()) == (status, body), reply.text
    assert picture(store) == before
    listed = last(store)
    assert (listed["operation"], listed["outcome"], listed["status"]) == (route, "refused", status)
    if "errors" in body:
        says = " ".join(one for rows in body["errors"].values() for one in rows)
        assert listed["reason"] and says.startswith(listed["reason"][:200])
    return listed["reason"]


def errors(**fields):
    """The body of a refusal of the help centre. A value is a sentence or a list of them."""
    return {"errors": {name: says if isinstance(says, list) else [says] for name, says in fields.items()}}


# ------------------------------------------------------------------ the same article on every address
def listed_in(client, path):
    """Every article of a list, by id, walked page by page."""
    out, page = {}, 1
    while page:
        held = get(client, f"{path}{'&' if '?' in path else '?'}per_page=100&page={page}").json()
        out |= {one["id"]: one for one in held["articles"]}
        page = page + 1 if held["next_page"] else None
    return out


def seen_everywhere(client, store, key):
    """The article as the records now hold it, on every address that shows it: this door's routes and tools, the company's
    own help centre, and the Intercom door."""
    d, ident = store.data, aid(key)
    held, article, words = d["su_articles"][key], help_.article(d, key), help_.translation(d, key)
    topic = help_.topic_of(d, key)
    beside = {"users": [second.user(d, held["owner_id"])], "sections": [help_.section(d, topic)], "categories": [CATEGORY]}
    for more, place in (({}, ""), ({"locale": "en-gb"}, "/en-gb")):
        path = f"{HC}{place}/articles"
        assert get(client, f"{path}/{ident}").json() == {"article": article}
        assert get(client, f"{path}/{ident}?include=translations,users,sections,categories").json() == {
            "article": {**article, "translations": [words]}, **beside}
        assert listed_in(client, path)[ident] == article
        assert listed_in(client, f"{path}?include=translations")[ident] == {**article, "translations": [words]}
        assert tool(client, "C_helpcenter_showArticle", {"article_id": ident, **more}) == (False, {"article": article})
        assert ident in [one["id"] for one in tool(client, "C_helpcenter_listArticles", {"per_page": 100, **more})[1]["articles"]]
        for one in (*d["su_topics"], None):
            found = listed_in(client, f"{HC}{place}/sections/{sid(one)}/articles")
            assert found.get(ident) == (article if one == topic else None), one
    assert get(client, f"{HC}/articles/{ident}/translations").json()["translations"] == [words]
    assert get(client, f"{HC}/articles/{ident}/translations?draft={str(held['published']).lower()}").json()["translations"] == []
    assert get(client, f"{HC}/articles/{ident}/translations/en-gb").json() == {"translation": words}
    # the company's own help centre shows what is published
    plain = client.get(f"/support/help-articles/{key}", headers=H)
    items = {one["id"]: one for one in client.get("/support/help-articles", headers=H).json()["items"]}
    assert (plain.status_code == 200) is held["published"] is (key in items)
    if held["published"]:
        for shown in (plain.json(), items[key]):
            assert {name: shown[name] for name in ("title", "text", "written_in_full", "restates")} == {
                name: held[name] for name in ("title", "text", "written_in_full", "restates")}
    # the Intercom door
    stopped, other = intercom(client, "get_article", {"id": num(key)})
    assert stopped is False, other
    assert (other["title"], other["body"], other["body_markdown"], other["state"]) == (
        held["title"], words["body"], held["text"], "published" if held["published"] else "draft")
    assert other["parent_id"] == (800000 + num(topic) if topic else None)
    assert other["updated_at"] == second.secs(help_.last_change(held))
    assert other["updated_by_id"] == (num(held["changed_by"]) if held.get("changed_by") else None)
    return other
