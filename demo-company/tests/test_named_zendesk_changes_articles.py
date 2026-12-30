"""The four routes of the Zendesk door that change the help centre: what each field writes and what each refusal says, with
its body written out. The tools, the other doors and the lists stand in test_named_zendesk_changes_help_centre.py.

Every change is compared with the whole store, written out by hand, and after every refusal the store is as it was.
"""

import html

import pytest
from fastapi.testclient import TestClient

from company_demo.named import load_spec
from conftest import KEY, TODAY, create_app, make_env
from named_zendesk_changes import CARD, card
from named_zendesk_changes_articles import (CREATE, HC, LEAST, NOT_FOUND, TRANSLATE, UPDATE, UPDATE_BY_LOCALE, changed, errors,
                                            made, path_of, refused, seen_everywhere, send)
from named_zendesk_second import ADMIN, AGENT, as_html, get, last, staff, uid
from named_zendesk_second_help import aid, sid

BOTH = (UPDATE, UPDATE_BY_LOCALE)
WRITER = "EMP-3389"                                   # who owns all articles of the starting data
NO_TITLE, NO_LOCALE, ONLY = "An article needs a title.", "Send locale: en-gb.", "The help centre has en-gb only."
MOVES_ONLY = ("This route moves an article only. Send title, body and draft to UpdateTranslation "
              "(C_helpcenter_updateTranslation).")
EMPTY = {"written_in_full": False, "restates": [], "figures": []}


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


def no_place(name):
    return f"The company's records have no place for {name}."


# ------------------------------------------------------------------ a new article
@pytest.mark.parametrize("user", [None, AGENT])
def test_an_article_with_the_least(client, store, user):
    shown = made(client, store, LEAST, user=user)
    assert (shown["id"], shown["draft"], shown["section_id"], shown["body"]) == (12009001, False, sid(None), "")
    assert shown["author_id"] == uid(user or ADMIN) and shown["created_at"] == shown["edited_at"] == f"{TODAY}T00:00:00Z"
    seen_everywhere(client, store, "KB-9001")


@pytest.mark.parametrize("sent, fields", [
    ({"title": "  Two words \n"}, {"title": "Two words"}), ({"title": "a <b>c</b>  d"}, {"title": "a <b>c</b>  d"}),
    ({"body": "<h1>Book</h1><p>Call us &amp; say when.</p>"}, {"text": "Book\n\nCall us & say when.", "written_in_full": True}),
    ({"body": "One\ntwo"}, {"text": "One\ntwo", "written_in_full": True}), ({"body": ""}, {}), ({"body": "<p> </p>"}, {}),
    ({"draft": True}, {"published": False}), ({"draft": False}, {}), ({"author_id": 2003389}, {"owner_id": WRITER}),
    ({"author_id": 2003043}, {}), ({"section_id": 9900000}, {})])
def test_each_field_of_a_new_article(client, store, sent, fields):
    made(client, store, {**LEAST, **sent}, fields)
    seen_everywhere(client, store, "KB-9001")


def test_an_article_in_each_section(client, store):
    for number, topic in enumerate([*store.data["su_topics"], None], 9001):
        shown = made(client, store, {**LEAST, "section_id": sid(topic)}, topic=topic, number=number)
        assert shown["section_id"] == sid(topic)
    seen_everywhere(client, store, "KB-9003")


def test_each_of_the_19_as_the_author(client, store):
    for number, key in enumerate(staff(store.data), 9001):
        made(client, store, {**LEAST, "author_id": uid(key)}, {"owner_id": key}, number=number)
    assert number == 9019


PASSES = {"permission_group_id": 11000001, "user_segment_id": None, "position": 0, "promoted": False, "comments_disabled": True,
          "label_names": [], "content_tag_ids": [], "user_segment_ids": []}


def test_the_fields_that_pass_with_one_value(client, store):
    everything = {**LEAST, **PASSES, "translations": [], "section_id": 9000003, "author_id": 2003384}
    made(client, store, everything, {"owner_id": AGENT}, topic="TP-3", notify_subscribers=False)
    for number, (name, value) in enumerate({**PASSES, "translations": []}.items(), 9002):
        made(client, store, {**LEAST, name: value}, number=number)
    for route in BOTH:
        for sent in (PASSES, *({name: value} for name, value in PASSES.items()), {"author_id": 2003389}, {}):
            changed(client, store, route, "KB-12", sent)
    for sent in ({"outdated": False}, {"locale": "en-gb"}, {}):
        changed(client, store, TRANSLATE, "KB-12", sent)


SHARED_FAULTS = [  # on a new article and on an update alike
    ({"permission_group_id": 5}, {"permission_group_id": "There is no permission group 5."}),
    ({"user_segment_id": 7}, {"user_segment_id": "There are no user segments. Every article is for everyone."}),
    ({"user_segment_id": 0}, {"user_segment_id": "There are no user segments. Every article is for everyone."}),
    *(({name: value}, {name: no_place(name)}) for name, value in (
        ("position", 1), ("position", -1), ("promoted", True), ("comments_disabled", False), ("label_names", ["a"]),
        ("content_tag_ids", ["01"]), ("user_segment_ids", [7])))]


@pytest.mark.parametrize("sent, says", [
    *SHARED_FAULTS, ({"translations": [{}]}, {"translations": no_place("translations")}),
    ({"title": ""}, {"title": NO_TITLE}), ({"title": " \n "}, {"title": NO_TITLE}),
    *(({"locale": word}, {"locale": ONLY}) for word in ("fr", "EN-GB", "en-us", "")),
    ({"author_id": 99}, {"author_id": "There is no employee 99."}),
    ({"author_id": 1002601}, {"author_id": "There is no employee 1002601."}),      # a contact
    ({"author_id": 2003032}, {"author_id": "There is no employee 2003032."}),      # an employee of another department
    ({"section_id": 9000004}, {"section_id": "The address names section 9000003."}),
    ({"section_id": 99}, {"section_id": "The address names section 9000003."}),
    ({"title": CARD}, {"title": card()}), ({"body": f"<p>{CARD}</p>"}, {"body": card()}),
    ({"title": f"Card<b>{CARD}</b>now"}, {"title": card()}), ({"body": f"Card<span>{CARD}</span>now"}, {"body": card()}),
    ({"body": "4111-1111-1111-1111 and 5500000000000004"}, {"body": card("1111 and 0004")})])
def test_what_a_new_article_is_refused_for(client, store, sent, says):
    refused(client, store, CREATE, path_of(CREATE, topic="TP-3"), {**LEAST, **sent}, errors(**says))


def test_what_lacks_is_named_in_one_answer(client, store):
    path = path_of(CREATE, topic="TP-3")
    refused(client, store, CREATE, path, {}, errors(title=NO_TITLE, locale=NO_LOCALE))
    refused(client, store, CREATE, path, {"title": "x"}, errors(locale=NO_LOCALE))
    refused(client, store, CREATE, path, {"locale": "en-gb"}, errors(title=NO_TITLE))


def test_no_mail_to_subscribers(client, store):
    refused(client, store, CREATE, path_of(CREATE), LEAST, errors(notify_subscribers="This door sends no mail."),
            notify_subscribers=True)


def test_every_fault_of_a_new_article_in_one_answer(client, store):
    sent = {"title": CARD, "body": CARD, "locale": "fr", "author_id": 99, "section_id": 1, "permission_group_id": 5,
            "user_segment_id": 1, "promoted": True, "label_names": ["a"], "draft": True}
    refused(client, store, CREATE, path_of(CREATE), sent, errors(
        title=card(), body=card(), locale=ONLY, author_id="There is no employee 99.",
        section_id="The address names section 9900000.", permission_group_id="There is no permission group 5.",
        user_segment_id="There are no user segments. Every article is for everyone.", promoted=no_place("promoted"),
        label_names=no_place("label_names"), notify_subscribers="This door sends no mail."), notify_subscribers=True)


def test_a_refused_article_takes_no_number(client, store):
    refused(client, store, CREATE, path_of(CREATE), {**LEAST, "promoted": True}, errors(promoted=no_place("promoted")))
    assert made(client, store, LEAST)["id"] == 12009001
    assert made(client, store, LEAST, number=9002)["id"] == 12009002


# ------------------------------------------------------------------ an article that is there: its section
@pytest.mark.parametrize("route", BOTH)
@pytest.mark.parametrize("user", [None, AGENT])
def test_an_article_moves(client, store, route, user):
    reviewed = store.data["su_articles"]["KB-12"]["reviewed_on"]
    for topic, minute in (("TP-3", "00:00"), (None, "00:01"), ("TP-7", "00:02")):
        shown = changed(client, store, route, "KB-12", {"section_id": sid(topic)}, {"topics": [topic] if topic else []},
                        f"{TODAY}T{minute}", user)
        assert shown["section_id"] == sid(topic) and shown["edited_at"] == f"{TODAY}T{minute}:00Z"
        seen_everywhere(client, store, "KB-12")
        changed(client, store, route, "KB-12", {"section_id": sid(topic)})  # where it stands: nothing is written
    assert store.data["su_articles"]["KB-12"]["reviewed_on"] == reviewed


@pytest.mark.parametrize("route", BOTH)
def test_an_article_of_two_topics(client, store, route):
    """The section is the first topic. The same section writes nothing, so the second topic is not lost by it."""
    store.data["su_articles"]["KB-12"]["topics"] = ["TP-7", "TP-3"]
    changed(client, store, route, "KB-12", {"section_id": 9000007})
    changed(client, store, route, "KB-12", {"section_id": 9000003}, {"topics": ["TP-3"]})


@pytest.mark.parametrize("route", BOTH)
def test_every_article_can_be_sent_back_as_it_was_read(client, store, route):
    kept = ("author_id", "section_id", "permission_group_id", "user_segment_id", "user_segment_ids", "label_names",
            "content_tag_ids", "promoted", "position", "comments_disabled")
    for key in list(store.data["su_articles"]):
        read = get(client, f"{HC}/articles/{aid(key)}").json()["article"]
        changed(client, store, route, key, {name: read[name] for name in kept})


@pytest.mark.parametrize("route", BOTH)
@pytest.mark.parametrize("sent, says", [
    *SHARED_FAULTS, *(({"section_id": ident}, {"section_id": f"There is no section {ident}."}) for ident in (
        99, 9000021, 10000001, 0, -9000003)),
    ({"author_id": 2003384}, {"author_id": "The author of an article cannot be changed here."}),
    ({"author_id": 99}, {"author_id": "The author of an article cannot be changed here."}),
    ({"section_id": 99, "author_id": 99, "promoted": True, "position": 3}, {
        "section_id": "There is no section 99.", "author_id": "The author of an article cannot be changed here.",
        "position": no_place("position"), "promoted": no_place("promoted")}),
    ({"section_id": 9000003, "label_names": ["a"]}, {"label_names": no_place("label_names")})])  # whole or nothing
def test_what_a_move_is_refused_for(client, store, route, sent, says):
    refused(client, store, route, path_of(route), sent, errors(**says))


@pytest.mark.parametrize("route", BOTH)
def test_what_belongs_to_the_translation_is_sent_there(client, store, route):
    for name, value in (("title", "New"), ("body", "New"), ("draft", True), ("locale", "en-gb")):
        for sent in ({name: value}, {"section_id": 9000003, name: value}):
            refused(client, store, route, path_of(route), sent, errors(**{name: MOVES_ONLY}))
    takes = ", ".join(load_spec("zendesk")["api"]["routes"][route]["body"]["properties"]["article"]["properties"])
    refused(client, store, route, path_of(route), {"colour": "red"},
            errors(colour=f"Unknown field article.colour. article takes {takes}."))
    refused(client, store, route, path_of(route), {"position": "x"}, errors(position="Field article.position must be a whole number."))
    refused(client, store, TRANSLATE, path_of(TRANSLATE), {"title": 5}, errors(title="Field translation.title must be a string."))


# ------------------------------------------------------------------ the translation
@pytest.mark.parametrize("user", [None, AGENT])
@pytest.mark.parametrize("sent, fields", [
    ({"title": " New words "}, {"title": "New words"}), ({"draft": True}, {"published": False}),
    ({"body": "<p>Ask us.</p>"}, {"text": "Ask us.", **EMPTY, "written_in_full": True}),
    ({"body": ""}, {"text": "", **EMPTY}), ({"body": "<p></p>"}, {"text": "", **EMPTY}),
    ({"title": "T", "body": "a<br>b", "draft": True, "outdated": False, "locale": "en-gb"},
     {"title": "T", "text": "a\nb", "published": False, **EMPTY, "written_in_full": True})])
def test_each_field_of_a_translation(client, store, user, sent, fields):
    before = dict(store.data["su_articles"]["KB-12"])
    shown = changed(client, store, TRANSLATE, "KB-12", sent, fields, user=user)
    assert shown["updated_by_id"] == uid(user or ADMIN) and shown["created_by_id"] is None
    seen_everywhere(client, store, "KB-12")
    changed(client, store, TRANSLATE, "KB-12", sent)  # the same again writes nothing
    held = store.data["su_articles"]["KB-12"]
    assert (held["reviewed_on"], held["owner_id"]) == (before["reviewed_on"], WRITER)
    again = {"title": before["title"], "body": as_html(before["text"]), "draft": False}
    changed(client, store, TRANSLATE, "KB-12", again, {
        **{name: before[name] for name in ("title", "text", "published")}, "written_in_full": True},
        f"{TODAY}T00:01", user)  # the rules a text once lost do not come back


def test_a_draft_is_published(client, store):
    seen_everywhere(client, store, "KB-38")
    changed(client, store, TRANSLATE, "KB-38", {"draft": True})
    assert changed(client, store, TRANSLATE, "KB-38", {"draft": False}, {"published": True})["draft"] is False
    seen_everywhere(client, store, "KB-38")
    changed(client, store, TRANSLATE, "KB-38", {"draft": False})


@pytest.mark.parametrize("key", ["KB-8", "KB-12", "KB-30"])
def test_a_new_text_keeps_the_rules_and_figures_it_still_says(client, store, key):
    held = store.data["su_articles"][key]
    text, figures, laws = held["text"], held["figures"], held["restates"]
    for gone in laws:
        store.reset()
        words = store.data["su_rules"][gone]["text"]
        assert words in text
        new = text.replace(words, "Ask us.")
        changed(client, store, TRANSLATE, key, {"body": f"<p>{html.escape(new)}</p>"}, {
            "text": new, "restates": [rule for rule in laws if rule != gone],
            "figures": [one for one in figures if one["figure"] in new]})


def test_every_translation_can_be_sent_back_as_it_was_read(client, store):
    for key in list(store.data["su_articles"]):
        read = get(client, f"{HC}/articles/{aid(key)}/translations/en-gb").json()["translation"]
        changed(client, store, TRANSLATE, key, {name: read[name] for name in ("title", "body", "draft", "outdated", "locale")})


@pytest.mark.parametrize("sent, says", [
    ({"title": ""}, {"title": NO_TITLE}), ({"title": "  "}, {"title": NO_TITLE}), ({"outdated": True}, {"outdated": no_place("outdated")}),
    ({"locale": "fr"}, {"locale": ONLY}), ({"locale": "EN-GB"}, {"locale": ONLY}), ({"title": CARD}, {"title": card()}),
    ({"body": f"<td>{CARD}</td>"}, {"body": card()}), ({"title": f"a<i>{CARD}</i>b"}, {"title": card()}),
    ({"title": "New", "body": "New", "draft": True, "outdated": True}, {"outdated": no_place("outdated")}),  # whole or nothing
    ({"title": "", "body": CARD, "locale": "fr", "outdated": True}, {
        "title": NO_TITLE, "body": card(), "locale": ONLY, "outdated": no_place("outdated")})])
def test_what_a_translation_is_refused_for(client, store, sent, says):
    refused(client, store, TRANSLATE, path_of(TRANSLATE), sent, errors(**says))


def test_four_digits_of_a_card_are_taken(client, store):
    changed(client, store, TRANSLATE, "KB-12", {"title": "The card ending 1111"}, {"title": "The card ending 1111"})


# ------------------------------------------------------------------ what the address names, and what the shared code refuses
def test_an_address_that_names_nothing(client, store):
    fine = {CREATE: LEAST, UPDATE: {"section_id": 9000003}, UPDATE_BY_LOCALE: {"section_id": 9000003}, TRANSLATE: {"title": "x"}}
    for route, path, says in [
            (CREATE, f"{HC}/fr/sections/9000003/articles", ONLY), (CREATE, f"{HC}/EN-GB/sections/9000003/articles", ONLY),
            (CREATE, f"{HC}/en-gb/sections/9000021/articles", "There is no section with the id 9000021."),
            (CREATE, f"{HC}/en-gb/sections/3/articles", "There is no section with the id 3."),
            (UPDATE, f"{HC}/articles/12000041", "There is no article with the id 12000041."),
            (UPDATE, f"{HC}/articles/13000012", "There is no article with the id 13000012."),
            (UPDATE_BY_LOCALE, f"{HC}/fr/articles/12000012", ONLY),
            (UPDATE_BY_LOCALE, f"{HC}/en-gb/articles/12", "There is no article with the id 12."),
            (TRANSLATE, f"{HC}/articles/12000012/translations/fr", ONLY),
            (TRANSLATE, f"{HC}/articles/12/translations/en-gb", "There is no article with the id 12.")]:
        assert refused(client, store, route, path, fine[route], NOT_FOUND, 404) == says
        refused(client, store, route, path, {"title": ""} if route in (CREATE, TRANSLATE) else {"section_id": 1}, NOT_FOUND, 404)
    for route, path in ((UPDATE, f"{HC}/articles/KB-12"), (CREATE, f"{HC}/en-gb/sections/TP-3/articles")):
        refused(client, store, route, path, fine[route], NOT_FOUND, 404)


@pytest.mark.parametrize("route", [CREATE, UPDATE, UPDATE_BY_LOCALE, TRANSLATE])
def test_a_value_of_another_kind(client, store, route):
    wrapper = "translation" if route == TRANSLATE else "article"
    name = "title" if route in (CREATE, TRANSLATE) else "section_id"
    kind = "a string" if name == "title" else "a whole number"
    for value in ([], None, True):
        reply = send(client, route, path_of(route), {name: value})
        assert reply.status_code == 400 and list(reply.json()["errors"]) == [name], reply.text
        assert kind in reply.text
    for body, says in (({}, f"Field {wrapper} is missing."), ({wrapper: 5}, f"Field {wrapper} must be an object.")):
        reply = client.request("POST" if route == CREATE else "PUT", f"/support/zendesk/rest/api/v2{path_of(route)}",
                               headers={"X-API-Key": KEY}, json=body)
        assert (reply.status_code, reply.json()) == (400, {"errors": {wrapper: [says]}})
    assert last(store)["outcome"] == "refused" and "KB-9001" not in store.data["su_articles"]


def test_somebody_without_a_seat(client, store):
    for route in (CREATE, UPDATE, UPDATE_BY_LOCALE, TRANSLATE):
        for who in ("CNT-2601", "EMP-3032"):
            refused(client, store, route, path_of(route), {}, {"error": "Couldn't authenticate you"}, 401, who)
