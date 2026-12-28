"""The saves of the support system and the texts they need: a text that shows nothing is refused with 422 and nothing saved,
and a blank author is kept as agent."""
import copy

import pytest

from conftest import H

BLANKS = [" ", "\t", "\u00a0", "\u200b", "\u3164", "\u115f"]
# the save, and words of its body that are not the first of their list or a plain text
SAVES = [
    ("/emails/{email_id}/triages", "EML-4201", {}),
    ("/tickets/{ticket_id}/triages", "TKT-4101", {}),
    ("/customers/{customer_id}/contexts", "CUS-601", {}),
    ("/calls/{call_id}/summaries", "CALL-4301", {}),
    ("/tickets/{ticket_id}/replies", "TKT-4121", {}),
    ("/escalations/drafts", "", {}),
    ("/complaints/{complaint_id}/responses", "CMP-4701", {}),
    ("/refunds/{refund_id}/eligibility-checks", "RFD-4601", {}),
    ("/conversations/{conversation_id}/reviews", "CHT-4401", {}),
    ("/review-samples/drafts", "", {"week": "2026-11-23"}),
    ("/knowledge-gaps/drafts", "", {}),
    ("/feedback-themes/drafts", "", {}),
    ("/service-levels/breach-review/drafts", "", {"day": "2026-11-25"}),
    ("/contacts/repeat-analysis/drafts", "", {"month": "2026-10"}),
    ("/goodwill-credits/{credit_id}/checks", "GWC-4851", {}),
    ("/conversations/{conversation_id}/flag-reviews", "CNV-4902", {}),
    ("/template-sets/{set_id}/audits", "TPS-4951", {}),
    ("/handovers/{handover_id}/notes", "HND-4962", {}),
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
    paths = client.get("/support/openapi.json").json()["paths"]
    assert {p for p, i in paths.items() if i.get("post", {}).get("x-effect") == "draft"} == {s[0] for s in SAVES}


@pytest.mark.parametrize("path,ident,extra", SAVES, ids=[s[0].strip("/").replace("/", " ") for s in SAVES])
def test_a_text_that_shows_nothing_is_refused_and_a_blank_author_is_agent(client, path, ident, extra):
    doc = client.get("/support/openapi.json").json()
    schema = next(iter(doc["paths"][path]["post"]["requestBody"]["content"].values()))["schema"]
    body = {**body_of(doc, schema), **extra}
    url = "/support" + (path.split("{")[0] + ident + path.split("}")[1] if ident else path)
    places = list(texts_of(body, {"mark", "proposal", *extra}))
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
