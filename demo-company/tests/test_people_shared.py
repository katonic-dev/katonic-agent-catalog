"""What the parts of the people system share: a date and a month read from an agent's words, and the texts a saved draft
cannot go without."""

import pytest
from company_demo.app import create_app
from conftest import H, make_env
from fastapi.testclient import TestClient

IDS = {"requisition_id": "REQ-5101", "candidate_id": "CAN-5201", "offer_id": "OFR-5301", "case_id": "ONB-5401",
       "grievance_id": "GRV-5801", "review_id": "PRB-5701", "leaver_id": "LVR-5901", "leave_id": "LV-5501",
       "nomination_id": "PRN-5601", "check_id": "RFC-5401", "proposal_id": "SBP-5501"}
NOTHING = ["\u200b", "\u3164", " \u2060 ", "\ufe0f", "\u034f"]


@pytest.fixture(scope="module")
def client():
    return TestClient(create_app(make_env()))


def said(client, method, path, **kw):
    r = client.request(method, f"/people{path}", headers=H, **kw)
    assert r.status_code == 422, (path, kw, r.status_code, r.text[:200])
    return r.text


READS = [("/training-compliance", "month"), ("/training-compliance/reviews", "month"),
         ("/work-permits/expiry-watch", "as_at"), ("/work-permits/expiry-watches", "as_at"),
         ("/absence/pattern-review", "as_at"), ("/absence/pattern-reviews", "as_at"), ("/onboarding", "on_date"),
         ("/probation-reviews", "on_date"), ("/leavers", "last_day"), ("/time-sheets/exceptions", "week"),
         ("/time-sheets/exception-reviews", "week")]


@pytest.mark.parametrize("path,name", READS)
def test_a_date_that_cannot_be_read_is_refused(client, path, name):
    for value in ("9999-12-31", "0001-01-01", "1999-12-31", "2101-01-01", "2026-99-99", "\u00b2026-11-30", "1 Dec 9999"):
        assert "cannot be read as a" in said(client, "GET", path, params={name: value})
    for value in ("2000-06-01", "2100-12-31"):
        assert client.get(f"/people{path}", headers=H, params={name: value}).status_code == 200, (path, value)


def test_a_month_that_cannot_be_read_is_refused(client):
    for value in ("9999-12", "0000-05", "1999-12", "2101-01", "2026-\u00b21", "2026-13", "2026-11-30 99:00", "Dec 9999", "Dec \u0662\u0660\u0662\u0666"):
        assert "cannot be read as a month" in said(client, "GET", "/training-compliance", params={"month": value})
    assert client.get("/people/training-compliance", headers=H, params={"month": "Dec 2026"}).json()["month"] == "2026-12"


def saves(client):
    """Every save of a draft of the people system, with a body its schema allows."""
    doc = client.get("/people/openapi.json", headers=H).json()
    schemas = doc["components"]["schemas"]

    def at(node):
        while "$ref" in node:
            node = schemas[node["$ref"].rsplit("/", 1)[1]]
        return node["allOf"][0] if "allOf" in node and len(node["allOf"]) == 1 else node

    out = []
    for path, item in doc["paths"].items():
        if "post" not in item:
            continue
        body = at(at(item["post"]["requestBody"]["content"]["application/json"]["schema"]))
        if "rows" not in body["properties"]:
            continue
        row = at(at(body["properties"]["rows"]["items"]))
        cells = {k: at(v).get("enum", ["A text."])[0] for k, v in row["properties"].items()}
        free = [k for k in row.get("required", []) if "enum" not in at(row["properties"][k])]
        good = {"rows": [cells], "proposal": at(body["properties"]["proposal"])["enum"][0], "summary": ""}
        if "letter" in body["properties"]:
            good["letter"] = "A covering note."
        for k, v in IDS.items():
            path = path.replace("{" + k + "}", v)
        out.append((path.removeprefix("/people"), good, free))
    return out


def test_no_draft_is_saved_with_a_text_that_shows_nothing(client):
    found = saves(client)
    assert len(found) == 15
    for path, good, free in found:
        assert len(free) == 2, path
        for nothing in NOTHING:
            for cell in free:
                assert "a text is needed here" in said(client, "POST", path, json={**good, "rows": [{**good["rows"][0], cell: nothing}]})
            if "letter" in good:
                assert "a text is needed here" in said(client, "POST", path, json={**good, "letter": nothing})
                assert "a text is needed here" in said(client, "POST", path, json={**good, "letter": "-"})
        for nothing in ["", *NOTHING]:
            r = client.post(f"/people{path}", headers=H, json={**good, "drafted_by": nothing})
            assert r.status_code == 200, (path, r.text)
            assert r.json()["draft"]["drafted_by"] == "agent", path


def test_a_save_for_a_week_or_a_month_that_cannot_be_read_is_refused(client):
    bodies = {path: good for path, good, _ in saves(client)}
    said(client, "POST", "/time-sheets/exception-reviews", json={**bodies["/time-sheets/exception-reviews"], "week": "9999-12-31"})
    for month in ("2026-\u00b21", "0000-05", "9999-12"):
        said(client, "POST", "/training-compliance/reviews", json={**bodies["/training-compliance/reviews"], "month": month})
    for path in ("/work-permits/expiry-watches", "/absence/pattern-reviews"):
        said(client, "POST", path, json={**bodies[path], "as_at": "9999-12-31"})
