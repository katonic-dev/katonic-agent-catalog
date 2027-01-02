"""The HubSpot door writes: the number 0 where the company reads it as not known, and words that read well.

The tests that are only refused share one app that nothing else writes to.
"""

import json
import re

import pytest
from fastapi.testclient import TestClient

from conftest import create_app, make_env
from test_named_hubspot_changes import (CREATE, DEAL, LINK, UPDATE, app, client, create, last_call,  # noqa: F401
                                        not_changed, not_made, raw, rec, says, show, store, update)
from test_named_hubspot_changes_links import arguments, bare, link, not_linked


@pytest.fixture(scope="module")
def still():
    """An app that nothing writes to: for the calls that are refused."""
    app = create_app(make_env())
    return TestClient(app), app.state.ctx.store


# ------------------------------------------------------------------ the number 0
def test_0_where_the_company_reads_it_as_not_known(still):
    client, store = still
    for zero in ("0", "0.00", "-0", "000"):
        for kind, name, good, record_id in (("deals", "amount", DEAL, "231502"),
                                            ("contacts", "enquiry_employees", {"email": "a@n.example"}, "221401")):
            said = f"The company's records read 0 as not known, so {name} cannot be 0. An empty {name} says the same."
            assert says(not_made(client, store, "held", kind, {**good, name: zero})) == said
            assert says(not_changed(client, store, "held", kind, record_id, **{name: zero})) == said


def test_every_other_0_is_taken(client, store):
    made = create(client, "deals", {**DEAL, "term_years": "0", "delivery_days": "0"})
    assert (rec(store, made)["term_years"], rec(store, made)["delivery_days"]) == (0, 0)
    assert {k: v for k, v in show(client, "deals", made, "term_years", "delivery_days").items() if k[0] in "td"} == {
        "term_years": "0", "delivery_days": "0"}
    line = create(client, "line_items", {"hs_product_id": "261703", "quantity": "0", "price": "0"}, (20, made))
    assert (rec(store, line)["quantity"], rec(store, line)["unit_price"]) == (0, 0)
    found = show(client, "line_items", line, "quantity", "price", "amount")
    assert (found["quantity"], found["price"], found["amount"]) == ("0", "0", "0")
    update(client, "line_items", line, quantity="2", price="0.01")
    for name in ("term_years", "delivery_days"):
        assert update(client, "deals", "231503", **{name: "0"})[name] == "0" and rec(store, "231503")[name] == 0
    # on a deal with lines 0 is an amount: they may add up to it
    assert update(client, "deals", "231503", amount="0")["amount"] == "0" and rec(store, "231503")["amount"] == 0


def test_the_amount_that_is_cleared(client, store):
    assert rec(store, "231502")["lines"] == [] and rec(store, "231503")["lines"]
    assert update(client, "deals", "231502", amount="7")["amount"] == "7"
    assert update(client, "deals", "231502", amount="")["amount"] is None and rec(store, "231502")["amount"] == 0
    assert update(client, "deals", "231503", amount="")["amount"] == "0" and rec(store, "231503")["amount"] == 0
    assert update(client, "contacts", "221401", enquiry_employees="7")["enquiry_employees"] == "7"
    assert update(client, "contacts", "221401", enquiry_employees="")["enquiry_employees"] is None
    assert rec(store, "221401")["employees"] == 0


# ------------------------------------------------------------------ words
def test_the_article_follows_the_word(client, store):
    """Every sentence that names a kind of record, for the one that starts with a vowel."""
    made, deal, on = bare(client, "emails"), bare(client, "deals"), bare(client, "emails")
    link(client, "emails", "deals", made, "231503")
    link(client, "emails", "companies", on, "201201")
    told = [not_linked(client, store, "emails", "deals", made, "231504"),
            not_linked(client, store, "emails", "companies", made, "201201"),
            not_linked(client, store, "emails", "companies", on, "201202"),
            not_linked(client, store, "emails", "deals", on, deal),
            says(not_changed(client, store, "held", "emails", made, hs_timestamp="")),
            says(not_changed(client, store, "held", "emails", made, hubspot_owner_id=""))]
    assert [re.search(r"\ban? email\b", one).group(0) for one in told] == ["an email"] * 6, told
    text = raw(client, "update-engagement", engagementId=int(made), metadata={"body": "x"}, associations={})
    assert "hold no text of an email, and have no place for metadata.body" in text["content"][0]["text"]
    for one in (*told, text["content"][0]["text"]):
        assert not re.search(r"\ba [aeiou]|\ban [^aeiou]", one), one


PYTHON = re.compile(r"\b(None|True|False|dict|str|int|NoneType|KeyError|TypeError)\b|\blist\b(?!\.)|\{'|\['")
NOT_TEXTS = (None, True, ["DEAL"], {"a": None}, 5)
SPOTS = [  # a tool, its arguments with the value where a text is expected
    (CREATE, lambda v: {"objectType": "deals", "inputs": [{"properties": {**DEAL, "dealname": v}}]}),
    (CREATE, lambda v: {"objectType": v, "inputs": [{"properties": DEAL}]}),
    (CREATE, lambda v: {"objectType": "deals", "inputs": [{"properties": DEAL, "objectWriteTraceId": v}]}),
    (UPDATE, lambda v: {"objectType": "deals", "inputs": [{"id": "231503", "properties": {"dealname": v}}]}),
    (UPDATE, lambda v: {"objectType": "deals", "inputs": [{"id": v, "properties": {}}]}),
    (UPDATE, lambda v: {"objectType": "contacts", "inputs": [{"id": "x", "idProperty": v, "properties": {}}]}),
    (LINK, lambda v: arguments("deals", "companies", [5], (v, "201201"))),
    (LINK, lambda v: arguments("deals", v, [5], ("231503", "201201"))),
    ("create-property", lambda v: {"objectType": "deals", "name": v, "label": "x", "groupName": "x"}),
    ("update-property", lambda v: {"objectType": "deals", "propertyName": "amount", "label": v}),
    ("create-engagement", lambda v: {"type": "NOTE", "ownerId": 113351, "associations": {}, "metadata": {"body": v}}),
    ("create-engagement", lambda v: {"type": "TASK", "ownerId": 113351, "associations": {},
                                     "metadata": {"body": "x", "subject": "y", "status": v}}),
    ("create-engagement", lambda v: {"type": "TASK", "ownerId": 113351, "associations": {},
                                     "metadata": {"body": "x", "subject": "y", "forObjectType": v}}),
    ("create-engagement", lambda v: {"type": v, "ownerId": 113351, "associations": {}, "metadata": {"body": "x"}}),
    ("update-engagement", lambda v: {"engagementId": 302801, "metadata": {"body": v}, "associations": {}}),
    ("update-engagement", lambda v: {"engagementId": 302801, "metadata": v, "associations": {}})]


def test_what_is_no_text_is_refused_in_plain_words(still):
    client, store = still
    before = json.dumps([store.data, store.counters], sort_keys=True, default=str)
    seen = set()
    for tool, args in SPOTS:
        for value in NOT_TEXTS:
            result = raw(client, tool, **args(value))
            said = result["content"][0]["text"]
            assert result.get("isError") is True, (tool, value, said)
            reason = last_call(client)["reason"]
            assert not PYTHON.search(said) and not PYTHON.search(reason), (said, reason)
            seen.add(tool)
    assert len(seen) == 7
    assert (json.dumps([store.data, store.counters], sort_keys=True, default=str) == before) is True
    for value, word in ((None, "null"), (True, "true"), (["DEAL"], '["DEAL"]'), ({"a": None}, '{"a": null}')):
        result = raw(client, "create-engagement", type="TASK", ownerId=1, associations={},
                     metadata={"body": "x", "subject": "y", "status": value})
        assert result["content"][0]["text"] == (
            f"Error: metadata.status takes NOT_STARTED, IN_PROGRESS, COMPLETED, WAITING, not {word}.")
