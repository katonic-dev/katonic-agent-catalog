"""The texts a door reads and writes (company_demo/named/texts.py): entities, tags, control signs, plain fields.

The same texts are sent through the addresses of the two support doors, because each door chooses which of its fields
are HTML and which are plain. The rulings O3, O4, O5 and O12 on the Zendesk door stand behind them.
"""

import json
import re
import sys
import unicodedata

import pytest

from company_demo.named import support_records, texts
from conftest import H
from named_zendesk_changes import INTERCOM, LEAST, intercom, post, put
from named_zendesk_changes_articles import CREATE, TRANSLATE, path_of
from named_zendesk_changes_articles import LEAST as ARTICLE
from named_zendesk_changes_articles import send as send_article
from named_zendesk_second import API, get

OPEN = "TKT-4118"
GONE = "\ufffd"
LONG = "9" * 5000                              # Python reads no number of more than 4,300 digits
CONTROLS = [chr(code) for code in range(sys.maxunicode + 1) if unicodedata.category(chr(code)) == "Cc" and code != 10]
LEFT_OUT = [sign for sign in CONTROLS if not sign.isspace()]


# ------------------------------------------------------------------ the functions
def test_the_writer_offers_the_functions_under_the_same_names():
    for name in ("as_html", "as_text", "clean", "plain_text", "spaced"):
        assert getattr(support_records, name) is getattr(texts, name)


@pytest.mark.parametrize("sent, read", [
    (f"&#{LONG};", GONE), (f"a&#{LONG}b", f"a{GONE}b"), (f"&#{LONG};&#{LONG};", GONE * 2), ("&#1114112;", GONE),
    ("&#99999999;", GONE), ("&#1114109;", "\U0010fffd"), ("&#xD800;", GONE), ("&#0;", GONE),
    (f"&#x{'f' * 5000};", GONE), ("&#65;", "A"), (f"&#{'0' * 5000}65;", "A"), (f"&#x{'0' * 5000}41;", "A"),
    (f"&#{'0' * 5000};", GONE), ("&#65", "A"),
    (f"&amp;#{LONG[:20]};", f"&#{LONG[:20]};"), ("&#;", "&#;"), ("&#x;", "&#x;"), ("&amp;lt;", "&lt;")])
def test_a_number_that_is_no_character(sent, read):
    assert texts.as_text(sent) == read and texts.spaced(sent) == read
    assert texts.plain_text(sent) == texts.clean(sent) == sent


def test_no_control_sign_and_no_half_of_a_pair_is_left():
    assert len(CONTROLS) == 64
    for sign in [*CONTROLS, "\ud800", "\udbff", "\udc00", "\udfff"]:
        for read in (texts.as_text, texts.plain_text, texts.clean, texts.spaced):
            assert read(f"a{sign}b") == ("a b" if sign.isspace() else "ab"), (hex(ord(sign)), read)
    assert texts.clean("a\nb\r\nc") == "a\nb\nc" and texts.clean("\U0001f600") == "\U0001f600"
    for code in range(160):
        assert not set(texts.as_text(f"a&#{code};b")) & set(CONTROLS), code


@pytest.mark.parametrize("sent, kept", [
    ("size <M12> bolt", "size <M12> bolt"), ("AT&amp;T &lt;b&gt;", "AT&amp;T &lt;b&gt;"),
    ("<p>a</p><p>b</p>", "<p>a</p><p>b</p>"), ("  a \t b \r\n c ", "a b\nc"), ("a\n\n\n\nb\n\n", "a\n\nb"), ("", ""),
    (" \n ", ""), ("&nbsp;", "&nbsp;"), ("a \x00 b\n\x01\nc", "a b\n\nc")])
def test_a_plain_text_keeps_its_signs_and_is_the_same_the_second_time(sent, kept):
    assert texts.plain_text(sent) == kept == texts.plain_text(kept)
    assert texts.as_text(texts.as_html(kept)) == kept  # what html_body shows, sent back


# ------------------------------------------------------------------ O3: a long number, on every field of both doors
def test_a_long_number_at_the_zendesk_door(client, store):
    long, tickets, articles = f"a &#{LONG};", store.data["su_tickets"], store.data["su_articles"]
    assert put(client, OPEN, {"comment": {"html_body": long}}).status_code == 200
    assert tickets[OPEN]["messages"][-1]["text"] == f"a {GONE}"
    assert put(client, OPEN, {"comment": {"body": long}, "subject": long, "custom_fields": [
        {"id": 5000103, "value": long}]}).status_code == 200
    held = tickets[OPEN]
    assert held["messages"][-1]["text"] == held["subject"] == held["order_id"] == long
    assert post(client, {**LEAST, "comment": {"html_body": long}, "subject": long}).status_code == 201
    assert (tickets["TKT-4170"]["description"], tickets["TKT-4170"]["subject"]) == (f"a {GONE}", long)
    sent = {"title": long, "body": long}
    assert send_article(client, TRANSLATE, path_of(TRANSLATE), sent).status_code == 200
    assert (articles["KB-12"]["title"], articles["KB-12"]["text"]) == (long, f"a {GONE}")
    assert send_article(client, CREATE, path_of(CREATE), {**ARTICLE, **sent}).status_code == 201
    assert (articles["KB-9001"]["title"], articles["KB-9001"]["text"]) == (long, f"a {GONE}")


def test_a_long_number_at_the_intercom_door(client, store):
    long, articles = f"a &#{LONG};", store.data["su_articles"]
    assert intercom(client, "add_internal_note", {"conversation_id": "1004118", "body": long})[0] is False
    assert store.data["su_tickets"][OPEN]["history"][-1]["text"] == f"a {GONE}"
    sent = {"title": long, "body": long, "description": long}
    assert intercom(client, "create_article", sent)[0] is False
    assert intercom(client, "update_article", {"id": 12, **sent})[0] is False
    for key in ("KB-9001", "KB-12"):
        held = articles[key]
        assert (held["title"], held["text"], held["description"]) == (long, f"a {GONE}", long)


# ------------------------------------------------------------------ O4 and O5: a plain field is kept as it was sent
PLAIN = ["Write to <help@example.com> or see <https://x.example/a>.", "size <M12> bolt", "a &lt;b&gt; c",
         "AT&amp;amp;T", "a <b> c", "AT&amp;T", "<p>One</p>", "&#65;&nbsp;x", "stock < 5 & price > 3"]


@pytest.mark.parametrize("text", PLAIN)
def test_a_plain_field_is_kept_and_can_be_sent_back(client, store, text):
    sent = {"subject": text, "comment": {"body": text}, "custom_fields": [{"id": 5000103, "value": text}]}
    assert put(client, OPEN, sent).status_code == 200
    held = store.data["su_tickets"][OPEN]
    assert held["subject"] == held["order_id"] == held["messages"][-1]["text"] == text
    shown = get(client, "/tickets/4118").json()["ticket"]
    order = next(one for one in shown["custom_fields"] if one["id"] == 5000103)
    comment = get(client, "/tickets/4118/comments").json()["comments"][-1]
    assert shown["subject"] == shown["raw_subject"] == order["value"] == text
    assert comment["body"] == comment["plain_body"] == text
    # what was read, sent back: nothing to write
    again = put(client, OPEN, {"subject": shown["subject"], "raw_subject": shown["raw_subject"],
                               "custom_fields": [order]})
    assert again.status_code == 200 and again.json()["audit"] is None
    for form in ({"body": comment["body"]}, {"html_body": comment["html_body"]}):
        assert put(client, OPEN, {"comment": form}).status_code == 200
        assert held["messages"][-1]["text"] == text


@pytest.mark.parametrize("text", PLAIN)
def test_a_new_ticket_and_an_article_keep_a_plain_field(client, store, text):
    rest = {**{name: value for name, value in LEAST.items() if name != "comment"}, "subject": text}
    forms = ({"comment": {"body": text}}, {"description": text}, {"comment": {"body": text}, "description": text})
    for number, form in enumerate(forms, 4170):
        assert post(client, {**rest, **form}).status_code == 201
        held = store.data["su_tickets"][f"TKT-{number}"]
        assert held["description"] == held["subject"] == text
    assert send_article(client, TRANSLATE, path_of(TRANSLATE), {"title": text}).status_code == 200
    assert store.data["su_articles"]["KB-12"]["title"] == text
    assert send_article(client, CREATE, path_of(CREATE), {**ARTICLE, "title": text}).status_code == 201
    assert store.data["su_articles"]["KB-9001"]["title"] == text


def test_an_html_field_still_loses_its_tags(client, store):
    sent = "<p>AT&amp;T <b>and</b></p><p>us</p>"
    assert put(client, OPEN, {"comment": {"html_body": sent}}).status_code == 200
    assert store.data["su_tickets"][OPEN]["messages"][-1]["text"] == "AT&T and\n\nus"
    assert send_article(client, TRANSLATE, path_of(TRANSLATE), {"body": sent}).status_code == 200
    assert store.data["su_articles"]["KB-12"]["text"] == "AT&T and\n\nus"


@pytest.mark.parametrize("text", PLAIN)
def test_the_description_of_an_article_at_the_intercom_door_is_plain(client, store, text):
    assert intercom(client, "update_article", {"id": 12, "description": text})[0] is False
    assert store.data["su_articles"]["KB-12"]["description"] == text
    assert intercom(client, "get_article", {"id": 12})[1]["description"] == text


# ------------------------------------------------------------------ O12: no control sign reaches a record
def controls_in(value):
    return re.findall("[\x00-\x09\x0b-\x1f\x7f-\x9f\ud800-\udfff]", "".join(all_texts(value)))


def all_texts(value):
    if isinstance(value, str):
        return [value]
    inner = value.values() if isinstance(value, dict) else value if isinstance(value, (list, tuple)) else ()
    return [text for one in inner for text in all_texts(one)]


def test_no_control_sign_reaches_a_record_of_either_door(client, store):
    dirty = "a" + "".join(CONTROLS) + "b\nc"
    entity = "a" + "".join(f"&#{ord(sign)};" for sign in CONTROLS if 0 < ord(sign) < 127) + "b\nc"
    # the number 0 is no character, so HTML reads it as U+FFFD (O3)
    assert controls_in({"x": [dirty]})
    for body in ({"body": dirty}, {"html_body": dirty}, {"html_body": entity}, {"body": dirty, "public": False}):
        assert put(client, OPEN, {"comment": body, "subject": dirty, "tags": [f"v{''.join(LEFT_OUT)}ip"],
                                   "custom_fields": [{"id": 5000105, "value": dirty}]}).status_code == 200
    held = store.data["su_tickets"][OPEN]
    assert (held["subject"], held["site_address"], held["zendesk_tags"]) == ("a b c", "a b c", ["vip"])
    assert [one["text"] for one in held["messages"][-3:]] == ["a b\nc"] * 3 and held["history"][-1]["text"] == "a b\nc"
    new = {**LEAST, "comment": {"body": dirty}, "subject": dirty, "tags": ["\x00vip", "vip"]}
    assert post(client, new).status_code == 201
    assert store.data["su_tickets"]["TKT-4170"]["zendesk_tags"] == ["vip"]
    for route in (TRANSLATE, CREATE):
        sent = {**(ARTICLE if route == CREATE else {}), "title": f"{dirty}\x00 ", "body": dirty}
        assert send_article(client, route, path_of(route), sent).status_code in (200, 201)
    assert store.data["su_articles"]["KB-9001"]["title"].split() == ["a", "b", "c"]
    assert intercom(client, "add_internal_note", {"conversation_id": "1004118", "body": dirty})[0] is False
    sent = {"title": dirty, "body": dirty, "description": dirty}
    assert intercom(client, "create_article", sent)[0] is False
    assert intercom(client, "update_article", {"id": 13, **sent})[0] is False
    assert not controls_in([store.data["su_tickets"], store.data["su_articles"]])


def test_a_title_of_control_signs_alone_is_empty(client, store):
    before = json.dumps(store.data["su_articles"])
    for title in ("\x00", " \x1b\x07 ", "\x9f"):
        for route in (CREATE, TRANSLATE):
            sent = {**(ARTICLE if route == CREATE else {}), "title": title}
            reply = send_article(client, route, path_of(route), sent)
            assert (reply.status_code, reply.json()) == (400, {"errors": {"title": ["An article needs a title."]}})
        for name, args in (("create_article", {}), ("update_article", {"id": 12})):
            stopped, says = intercom(client, name, {**args, "title": title})
            assert stopped is True and "the title given is empty" in str(says)
    assert json.dumps(store.data["su_articles"]) == before


def test_a_comment_or_a_tag_of_control_signs_alone_is_empty(client, store):
    for sent, says in (({"comment": {"body": "\x00"}}, "The comment has no text."),
                       ({"tags": ["\x00"]}, "A tag cannot be empty."),
                       ({"comment": {"html_body": "<p>&#1;</p>"}}, "The comment has no text.")):
        reply = put(client, OPEN, sent)
        assert reply.status_code == 422 and says in reply.text
    # this door takes an empty subject, and one of control signs alone is the same
    for subject in ("", "\x00\x1b"):
        assert post(client, {**LEAST, "subject": subject}).status_code == 201
    assert [store.data["su_tickets"][key]["subject"] for key in ("TKT-4170", "TKT-4171")] == ["", ""]


HALF = "\ud800"


def raw(client, method, url, body):
    """JSON whose text holds the half pair as an escape, as a caller would send it."""
    headers = {**H, "content-type": "application/json"}
    return client.request(method, url, headers=headers, content=json.dumps(body).encode())


@pytest.mark.parametrize("sent", [
    {"subject": HALF}, {"comment": {"body": f"a{HALF}"}}, {"comment": {"html_body": HALF}}, {"tags": [f"a {HALF}"]},
    {"requester": f"a{HALF}"}, {"requester": {"email": HALF}}, {"custom_fields": [{"id": 5000103, "value": HALF}]},
    {"custom_fields": [{"id": 5000101, "value": HALF}]}, {HALF: 1}])
def test_half_of_a_pair_is_refused_and_never_a_fault(client, store, sent):
    before = json.dumps(store.data["su_tickets"])
    for reply in (raw(client, "PUT", f"{API}/tickets/4118", {"ticket": sent}),
                  raw(client, "POST", f"{API}/tickets", {"ticket": {**LEAST, **sent}})):
        assert reply.status_code == 422 and "half of a character pair (U+D800)" in reply.text
    assert json.dumps(store.data["su_tickets"]) == before


def test_half_of_a_pair_at_the_help_centre_and_in_the_tools(client, store):
    for name in ("title", "body", "locale"):
        reply = raw(client, "POST", f"{API}{path_of(CREATE)}", {"article": {**ARTICLE, name: HALF}})
        assert reply.status_code == 400 and "half of a character pair" in reply.text
    for name, args in (("add_internal_note", {"conversation_id": "1004118", "body": HALF}),
                       ("create_article", {"title": HALF}),
                       ("update_article", {"id": 12, "body": HALF}), (HALF, {})):
        reply = raw(client, "POST", INTERCOM, {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {
            "name": name, "arguments": args}})
        assert reply.status_code == 200 and "failed" not in reply.text
        assert reply.json().get("result", {"isError": True})["isError"] is True
    assert "KB-9001" not in store.data["su_articles"]
