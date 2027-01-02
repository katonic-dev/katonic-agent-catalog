"""The ids of the Intercom door, on the real seed: every record has one id, and every id turns back into its key."""

import pytest
from fastapi.testclient import TestClient

from company_demo.named.intercom import ids
from company_demo.named.intercom.shared import (as_html, as_text, card_endings, masked, moment, spaced, stamp, still_ahead,
                                                 teammates, unix)
from conftest import create_app, make_env


@pytest.fixture(scope="module")
def data():
    app = create_app(make_env())
    with TestClient(app):
        yield app.state.ctx.store.data


def test_every_conversation_has_one_id_and_it_turns_back(data):
    seen = {}
    for digit, (letters, record_set) in ids.KINDS.items():
        assert data[record_set], record_set
        for key in data[record_set]:
            given = ids.conversation_id(key)
            assert given.startswith(digit) and len(given) == 7 and given.isdigit()
            assert given not in seen, (key, seen.get(given))
            seen[given] = key
            assert ids.conversation_key(given) == key
            assert ids.record_set(key) == record_set
            for form in (int(given), f"conversation_{given}", f" {given} ",
                         f"https://app.example/a/inbox/abc123/inbox/conversation/{given}",
                         f"http://app.example/a/inbox/abc123/inbox/conversation/{given}/?view=1"):
                assert ids.conversation_key(form) == key, form
    assert len(seen) == 112


@pytest.mark.parametrize("given", ["TKT-4101", "4101", 4101, "", None, True, "conversation_", "conversation_4101",
                                   "9004101", "10041010", "1004101002", "ticket_1004101", "1004101.0", -1004101,
                                   "ftp://x.example/1004101", "https://x.example/1004101/extra", 1004101.0])
def test_what_is_not_the_id_of_a_conversation_names_none(given):
    assert ids.conversation_key(given) is None


def test_a_part_has_the_id_of_its_conversation_and_its_place():
    assert ids.part_id("1004101", 2) == "1004101002"
    assert ids.part_id("1004101", 1234) == "10041011234"
    assert ids.part_place("1004101002") == ("1004101", 2) and ids.part_place(10041011234) == ("1004101", 1234)
    for given in ("1004101", "1004101000", "9004101002", "x", None):
        assert ids.part_place(given) is None
    with pytest.raises(ValueError):
        ids.part_id("1004101", 0)
    with pytest.raises(ValueError):
        ids.part_id("4101", 1)


def test_contacts_and_companies_have_ids_of_24_hexadecimal_characters(data):
    seen = set()
    for key in data["su_contacts"]:
        given = ids.contact_id(key)
        assert len(given) == 24 and int(given, 16) >= 0 and given.startswith("636f6e74")
        assert ids.contact_key(given) == key == ids.contact_key(f"contact_{given}")
        assert ids.company_key(given) is None and ids.kind_of(ids.prefixed("contact", given)) == "contact"
        seen.add(given)
    for key in data["rg_customers"]:
        given = ids.company_id(key)
        assert len(given) == 24 and int(given, 16) >= 0 and given.startswith("636f6d70")
        assert ids.company_key(given) == key == ids.company_key(f"company_{given}")
        assert ids.contact_key(given) is None and ids.kind_of(ids.prefixed("company", given)) == "company"
        seen.add(given)
    assert len(seen) == len(data["su_contacts"]) + len(data["rg_customers"])
    for given in ("CNT-2601", "2601", 2601, "636f6e74000000000000260", "636F6E740000000000002601", None,
                  "636f6e7400000000000026011", "contact_", "636f6e74000000000000abcd"):
        assert ids.contact_key(given) is None, given
    assert ids.kind_of("conversation_1004101") == "conversation" and ids.kind_of("1004101") is None


def test_articles_collections_teammates_and_teams(data):
    for key in data["su_articles"]:
        assert ids.article_key(ids.article_id(key)) == key and ids.article_key(int(ids.article_id(key))) == key
    for key in data["su_topics"]:
        assert ids.collection_key(ids.collection_id(key)) == key == ids.collection_key(str(ids.collection_id(key)))
        assert ids.collection_id(key) > 800000
    people = teammates(type("S", (), {"data": data})())
    assert len(people) == 19 and "EMP-3384" in people
    team_ids = {ids.team_id(key) for key in data["su_teams"]}
    admin_ids = {ids.admin_id(key) for key in people}
    assert not team_ids & admin_ids and len(team_ids) == 5
    for key in people:
        assert ids.admin_key(ids.admin_id(key)) == key and ids.team_key(ids.admin_id(key)) is None
    for key in data["su_teams"]:
        assert ids.team_key(ids.team_id(key)) == key and ids.admin_key(ids.team_id(key)) is None
    for given in (0, "0", -1, None, "x", True, ""):
        assert ids.admin_key(given) is None and ids.team_key(given) is None and ids.article_key(given) is None
        assert ids.collection_key(given) is None


def test_a_key_that_is_not_of_the_kind_cannot_be_given_an_id():
    for make, key in ((ids.conversation_id, "KB-1"), (ids.contact_id, "CUS-601"), (ids.company_id, "CNT-2601"),
                      (ids.article_id, "TP-1"), (ids.collection_id, "KB-1"), (ids.admin_id, "TEAM-1"),
                      (ids.team_id, "EMP-3384"), (ids.conversation_id, "tkt-4101"), (ids.contact_id, None)):
        with pytest.raises(ValueError):
            make(key)


def test_times_are_unix_seconds_read_as_utc_and_turn_back():
    assert unix("2026-11-30T08:30") == 1796027400 and unix("2026-11-30") == 1795996800
    assert unix("2026-11-30T09:08:20") == 1796029700 and unix(None) is None and unix("") is None
    assert moment(1796027400) == "2026-11-30T08:30" and moment(unix("2026-11-30")) == "2026-11-30T00:00"
    assert moment(1796029700) == "2026-11-30T09:08:20" and unix(moment(1796029700)) == 1796029700


def test_a_door_writes_the_minute_after_the_latest_moment_or_the_start_of_the_company_date():
    today = "2026-11-30"
    assert stamp(None, today) == "2026-11-30T00:00" and stamp("", today) == "2026-11-30T00:00"
    assert stamp("2026-11-12T16:40", today) == "2026-11-30T00:00"      # an old record: the start of the date
    assert stamp("2026-11-30T00:00", today) == "2026-11-30T00:01"      # a second call on the same record
    assert stamp("2026-11-30T08:30", today) == "2026-11-30T08:31"
    assert stamp("2026-11-30T08:30:40", today) == "2026-11-30T08:31"   # a time with seconds: the next whole minute
    assert stamp("2026-11-30T23:59", today) == "2026-12-01T00:00"
    assert stamp("2026-12-02T10:00", today) == "2026-12-02T10:01"      # never before what the record already holds
    import datetime
    assert stamp("2026-11-12T16:40", datetime.date(2026, 11, 30)) == "2026-11-30T00:00"
    first = stamp("2026-11-29T10:00", today)
    assert stamp(first, today) > first


def test_a_time_on_the_company_date_has_not_passed_and_one_before_it_has():
    assert still_ahead("2026-11-30T00:00", "2026-11-30") and still_ahead("2026-12-01T09:00:20", "2026-11-30")
    assert not still_ahead("2026-11-29T23:59", "2026-11-30") and not still_ahead(None, "2026-11-30")
    assert not still_ahead("", "2026-11-30")


def test_a_card_number_is_found_and_masked_by_the_company_own_rule():
    text = "Please charge 4111 1111 1111 1111 for order ORD-4502."
    assert card_endings(text) == ["1111"] and card_endings("no number here", None, "") == []
    assert card_endings("a", "4111-1111-1111-1111", "5500000000000004") == ["1111", "0004"]
    assert masked(text) == "Please charge [card number ending 1111] for order ORD-4502." and masked(None) is None
    for mine in ("636f6e740000000000002601", "conversation_1004101", "10041011234", "1796027400", "TKT-4101"):
        assert card_endings(mine) == [], mine      # the ids and times of this door are never taken for a card number


def test_text_becomes_paragraphs_and_a_body_becomes_text():
    assert as_html("One.\n\nTwo & <three>.") == "<p>One.</p><p>Two &amp; &lt;three&gt;.</p>"
    assert as_html("One.\nStill one.") == "<p>One.<br>Still one.</p>" and as_html(None) is None and as_html("") == ""
    assert as_text("<p>One.</p><p>Two &amp; <b>three</b>.</p>") == "One.\n\nTwo & three."
    assert as_text("Plain text.") == "Plain text." and as_text(None) == ""
    assert as_text("<ul><li>a</li><li>b</li></ul>") == "a\n\nb"
    assert as_text(as_html("One.\n\nTwo.")) == "One.\n\nTwo."
    assert as_text(as_html("One.\nStill one.\n\nTwo.")) == "One.\nStill one.\n\nTwo."
    assert as_text("One.<br>Still one.<br/>And still.") == "One.\nStill one.\nAnd still."
    # where a block begins or ends, also without its closing tag, the words on either side stay apart
    assert as_text("Hello<p>World</p>") == "Hello\n\nWorld" and as_text("<p>One<p>Two") == "One\n\nTwo"
    assert as_text("<tr><td>30</td><td>14 days</td></tr>") == "30\n\n14 days" and as_text("a<hr>b") == "a\n\nb"
    assert as_text('<div class="x">a</div><DIV>b</DIV>c') == "a\n\nb\n\nc" and as_text("<pre>a</pre>b") == "a\n\nb"
    assert as_text("a <b>bold</b> and <i>slanted</i> word") == "a bold and slanted word"  # no break inside a line
    assert spaced("<b>Card</b>4111</b><i>1111</i> x<td>7</td>") == "Card 4111 1111 x\n\n7\n\n" and spaced(None) is None
    assert moment(253402300799) == "9999-12-31T23:59:59" and moment(0) == "1970-01-01T00:00"


def test_a_sign_that_is_no_tag_stays_in_the_text():
    """A plain text may hold < and >: only what starts like a tag is taken off."""
    assert as_text("stock is < 5 and price > 3 now") == "stock is < 5 and price > 3 now"
    assert as_text("a <b>bold</b> word, 2 < 3, 4 > 1 <!-- a remark -->and the end") == (
        "a bold word, 2 < 3, 4 > 1 and the end")
    assert as_text("<p>if x &lt; 5 then</p><p>y &gt; 3</p>") == "if x < 5 then\n\ny > 3"
    assert as_text("5 <6 and 7> 2") == "5 <6 and 7> 2"
    assert as_text(as_html("stock is < 5 and price > 3 now")) == "stock is < 5 and price > 3 now"


@pytest.mark.parametrize("given", ["1" * 31, "1" * 5000, 10 ** 30, 10 ** 4000, -1, True, 1.5, "1e3", "", " ", None])
def test_a_run_of_digits_too_long_for_an_id_is_no_id(given):
    """Nothing here may fail on a number: a text of 5,000 digits is simply not an id."""
    for read in (ids.conversation_key, ids.article_key, ids.collection_key, ids.part_place, ids.contact_key,
                 ids.company_key, ids.admin_key, ids.team_key):
        assert read(given) is None
