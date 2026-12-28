"""The saves of the sales system and the texts they need: a text that shows nothing is refused with 422 and nothing saved,
and a blank author is kept as agent."""
import copy

import pytest

from conftest import H

BLANKS = [" ", "\t", "\u00a0", "\u200b", "\u3164", "\u115f"]
# the save, and words of its body that are not the first of their list or a plain text
SAVES = [
    ("/leads/{lead_id}/checks", "LD-1401", {}),
    ("/leads/{lead_id}/routings", "LD-1411", {}),
    ("/accounts/{account_id}/checks", "ACC-1201", {}),
    ("/deal-registrations/{registration_id}/checks", "DR-2201", {}),
    ("/opportunities/{opportunity_id}/records", "OPP-1501", {}),
    ("/quotes/{quote_id}/checks", "QUO-1801", {}),
    ("/opportunities/{opportunity_id}/approval-packs", "OPP-1511", {}),
    ("/order-forms/{order_form_id}/checks", "ORF-1901", {}),
    ("/owners/{owner_id}/stalled-deal-lists", "EMP-3040", {}),
    ("/forecasts/{forecast_id}/preparations", "FCS-EMP-3040", {}),
    ("/subscriptions/{subscription_id}/renewals", "SUB-2301", {}),
    ("/accounts/{account_id}/plans", "ACC-1601", {}),
    ("/quotes/{quote_id}/discount-approval-checks", "QUO-1841", {}),
    ("/commission-statements/{statement_id}/checks", "CMS-2501", {}),
    ("/win-loss/{review_id}/reviews", "WLR-2026-01", {}),
    ("/territories/{territory_id}/coverage-checks", "TER-2601", {}),
    ("/reference-requests/{request_id}/checks", "RRQ-2701", {}),
    ("/opportunities/{opportunity_id}/proposal-decks", "OPP-1661", {"slides": [{"number": 1, "section": "asked", "title": "T", "points": [{"text": "a", "record_id": "b", "quote": "c"}]}],
     "findings": [{"mark": "to note", "text": "a", "record_id": "b", "quote": "c"}], "instructions": [{"record_id": "b", "quote": "c"}]}),
]


def model(doc, schema):
    while "$ref" in schema:
        schema = doc["components"]["schemas"][schema["$ref"].split("/")[-1]]
    return schema


def body_of(doc, schema):
    """A body the save takes: the first word of each list of words, and a plain text in each needed text."""
    schema = model(doc, schema)
    out = {}
    for name in schema["required"]:
        field = model(doc, schema["properties"][name])
        if "enum" in field:
            out[name] = field["enum"][0]
        elif field["type"] == "array":
            out[name] = [body_of(doc, field["items"])]
        else:
            out[name] = 1 if field["type"] == "integer" else "Written for the test."
    return out


def texts_of(body, words, at=()):
    """The place of each needed text: every text that is not one word of a list."""
    for name, value in (body.items() if isinstance(body, dict) else enumerate(body)):
        if isinstance(value, (dict, list)):
            yield from texts_of(value, words, at + (name,))
        elif isinstance(value, str) and name not in words:
            yield at + (name,)


def put(body, place, text):
    out = copy.deepcopy(body)
    at = out
    for step in place[:-1]:
        at = at[step]
    at[place[-1]] = text
    return out


def test_every_save_of_the_system_is_in_the_list(client):
    paths = client.get("/sales/openapi.json").json()["paths"]
    assert {p for p, i in paths.items() if i.get("post", {}).get("x-effect") == "draft"} == {s[0] for s in SAVES}


@pytest.mark.parametrize("path,ident,extra", SAVES, ids=[s[0].strip("/").replace("/", " ") for s in SAVES])
def test_a_text_that_shows_nothing_is_refused_and_a_blank_author_is_agent(client, path, ident, extra):
    doc = client.get("/sales/openapi.json").json()
    schema = next(iter(doc["paths"][path]["post"]["requestBody"]["content"].values()))["schema"]
    body = {**body_of(doc, schema), **extra}
    url = "/sales" + (path.split("{")[0] + ident + path.split("}")[1] if ident else path)
    places = list(texts_of(body, {"mark", "proposal", *extra} | ({"section"} if "decks" in path else set())))
    assert len(places) >= 2, places
    for place in places:
        for blank in BLANKS + [""]:
            r = client.post(url, headers=H, json=put(body, place, blank))
            assert r.status_code == 422 and r.json()["applied"] is False, (place, blank)
            assert "body." + ".".join(str(x) for x in place) in r.json()["detail"], (place, blank)
    assert client.get("/admin/changes", headers=H).json()["changed"] is False
    for author, kept in (("\u3164", "agent"), ("  ", "agent"), ("", "agent"), ("EMP-3382", "EMP-3382")):
        r = client.post(url, headers=H, json={**body, "drafted_by": author})
        assert r.status_code == 200, r.text
        assert r.json()["draft"]["drafted_by"] == kept
