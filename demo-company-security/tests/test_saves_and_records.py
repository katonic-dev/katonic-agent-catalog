"""The saves of every agent and the records of the systems, held to what the pages say of them. This file is written by
hand; the generator does not write it."""
import json
from datetime import date
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from company_security.app import create_app
from company_security.seed import build_all
from conftest import H, SYSTEMS, TODAY, make_env

SPECS = {s["id"]: s for s in (yaml.safe_load(p.read_text(encoding="utf-8")) for p in sorted(
    (Path(__file__).resolve().parents[1] / "tools" / "specs").glob("*.yaml")))}
BLANKS = (" ", "\t", "\u00a0", "\u200b", "\u3164", "\u115f", "\u2800")
TODAY_D = date.fromisoformat(TODAY)


def drafts_path(spec, ident=None):
    return "/%s%s" % (spec["system"], spec["drafts_path"] % (ident or spec["cases"][0]["id"]))


def body_of(spec):
    row = {"what_the_records_show": "what the records show", "source": "-", "mark": spec["marks"][0]}
    return {"rows": [{"item": "ZZ-1 one", **row}, {"item": "ZZ-2 two", **row}], "proposal": spec["otherwise"],
            "drafted_by": "a tester"}


# ------------------------------------------------------------ the saves

@pytest.mark.parametrize("agent", SPECS)
def test_a_save_refuses_a_blank_author_item_or_text(client, agent):
    spec = SPECS[agent]
    path = drafts_path(spec)
    for blank in BLANKS:
        for field in ("drafted_by", "item", "what_the_records_show"):
            body = body_of(spec)
            (body if field == "drafted_by" else body["rows"][1])[field] = blank
            got = client.post(path, json=body, headers=H)
            assert got.status_code == 422, (field, blank, got.text)
            assert field + ": " in got.json()["detail"] and "is blank" in got.json()["detail"]
            assert got.json()["detail"].endswith("Nothing was saved.")
    assert client.get(path, headers=H).json()["count"] == 0
    assert client.post(path, json=body_of(spec), headers=H).json()["draft"]["drafted_by"] == "a tester"


def test_a_save_with_no_author_is_stored_as_agent(client):
    spec = SPECS["security-alert-triage-preparation"]
    left_out = {k: v for k, v in body_of(spec).items() if k != "drafted_by"}
    for body in (left_out, {**left_out, "drafted_by": ""}):
        assert client.post(drafts_path(spec), json=body, headers=H).json()["draft"]["drafted_by"] == "agent"


@pytest.mark.parametrize("agent", SPECS)
def test_a_save_refuses_two_rows_on_the_same_item(client, agent):
    spec = SPECS[agent]
    path = drafts_path(spec)
    for item in ("ZZ-1 one", "zz-1: said another way", "ZZ-1"):
        body = body_of(spec)
        body["rows"][1]["item"] = item
        got = client.post(path, json=body, headers=H)
        assert got.status_code == 422, (item, got.text)
        assert 'more than one row for "%s"' % item in got.json()["detail"]
        assert got.json()["detail"].endswith("Nothing was saved.")
    assert client.get(path, headers=H).json()["count"] == 0


def test_items_with_no_id_are_the_same_only_when_their_whole_text_is(client):
    spec = SPECS["phishing-simulation-results-summary"]
    body = body_of(spec)
    body["rows"][0]["item"], body["rows"][1]["item"] = "small departments", "small teams"
    assert client.post(drafts_path(spec), json=body, headers=H).status_code == 200
    body["rows"][1]["item"] = "Small  departments"
    assert client.post(drafts_path(spec), json=body, headers=H).status_code == 422


SENT = {**H, "Content-Type": "application/json"}  # for a body the test writes out itself
HALVES = ("x\ud800", "\udfff", "\ude00\ud83d", "a \udbff b")


def saves_of(client, system):
    """Every operation of a system that saves a draft, by name, from its OpenAPI document. A change has its own tests."""
    paths = client.get("/%s/openapi.json" % system, headers=H).json()
    return paths, {op["operationId"]: op for item in paths["paths"].values() for op in item.values()
                   if isinstance(op, dict) and op.get("x-effect") == "draft"}


def test_the_saves_are_the_only_operations_that_draft(client):
    named = [name for system in SYSTEMS for name in saves_of(client, system)[1]]
    assert sorted(named) == sorted(s["save_op"] for s in SPECS.values()) and len(named) == 35


def text_fields(client, spec):
    """Every field of the body of a save that takes a text, as (the field, whether it is a field of a row)."""
    doc, saves = saves_of(client, spec["system"])
    forms = doc["components"]["schemas"]
    body = forms[saves[spec["save_op"]]["requestBody"]["content"]["application/json"]["schema"]["$ref"].split("/")[-1]]
    row = forms[body["properties"]["rows"]["items"]["$ref"].split("/")[-1]]
    found = [(name, held is row) for held in (body, row) for name, form in held["properties"].items() if name != "rows"]
    assert all(form["type"] == "string" for held in (body, row) for name, form in held["properties"].items()
               if name != "rows")
    assert sorted(name for name, _ in found) == ["drafted_by", "item", "mark", "proposal", "source", "summary",
                                                 "what_the_records_show"]
    return found


def with_text(spec, name, in_row, text):
    body = {**body_of(spec), "summary": "a summary"}
    (body["rows"][1] if in_row else body)[name] = text
    return body


@pytest.mark.parametrize("agent", SPECS)
def test_a_save_refuses_half_of_a_character_pair_in_every_text(client, agent):
    spec = SPECS[agent]
    path = drafts_path(spec)
    assert client.post(path, json=body_of(spec), headers=H).status_code == 200
    read = "/%s%s" % (spec["system"], spec["read_path"] % spec["cases"][0]["id"])
    before, record = client.get(path, headers=H).json(), client.get(read, headers=H).json()
    quiet = TestClient(client.app, raise_server_exceptions=False)
    for name, in_row in text_fields(client, spec):
        for half in HALVES:
            got = quiet.post(path, content=json.dumps(with_text(spec, name, in_row, half)), headers=SENT)
            assert got.status_code == 422, (name, ascii(half), got.text)
            said = got.json()["detail"]
            assert ("body.rows.1.%s: " if in_row else "body.%s: ") % name in said, said
            assert "half of a character pair" in said and said.endswith("Nothing was saved."), said
            after = quiet.get(path, headers=H)
            assert after.status_code == 200 and after.json() == before, (name, ascii(half))
    assert client.get(read, headers=H).json() == record


@pytest.mark.parametrize("agent", SPECS)
def test_a_save_over_mcp_refuses_half_of_a_character_pair_in_every_text(client, agent):
    spec = SPECS[agent]
    quiet = TestClient(client.app, raise_server_exceptions=False)
    for name, in_row in text_fields(client, spec):
        call = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": spec["save_op"], "arguments": {
            spec["id_field"]: spec["cases"][0]["id"], **with_text(spec, name, in_row, HALVES[0])}}}
        got = quiet.post("/%s/mcp" % spec["system"], content=json.dumps(call), headers=SENT)
        assert got.status_code == 200, (name, got.text)
        said = got.json()["result"]
        assert said["isError"] and said["content"][0]["text"].startswith("HTTP 422"), (name, said)
        assert "half of a character pair" in said["content"][0]["text"]
        assert said["content"][0]["text"].endswith("Nothing was saved.")
    assert client.get(drafts_path(spec), headers=H).json()["count"] == 0


@pytest.mark.parametrize("agent", SPECS)
def test_a_save_keeps_every_text_that_can_be_written(client, agent):
    spec = SPECS[agent]
    path = drafts_path(spec)
    for text in ("\U0001f600", "a \U0001d11e b \U0010ffff", "\ufffd \ud7ff\ue000\uffff",
                 "caf\u00e9 \u6f22\u5b57 " * 5000):
        body = {**body_of(spec), "summary": text, "drafted_by": text}
        body["rows"][1].update(item=text, what_the_records_show=text, source=text)
        for escaped in (True, False):  # the character as a full pair of escapes, and as itself
            got = client.post(path, content=json.dumps(body, ensure_ascii=escaped).encode("utf-8"), headers=SENT)
            assert got.status_code == 200, (ascii(text[:20]), got.text[:300])
            draft = client.get(path, headers=H).json()["items"][-1]
            assert {k: draft[k] for k in body} == body


def test_a_state_file_that_holds_half_of_a_character_pair_is_read(tmp_path):
    env = make_env(DATA_DIR=str(tmp_path))
    first = TestClient(create_app(env))
    for spec in SPECS.values():
        body = {**with_text(spec, "source", True, "x HALF"), "summary": "HALF y", "drafted_by": "z HALF"}
        assert first.post(drafts_path(spec), json=body, headers=H).status_code == 200
    held, = tmp_path.glob("*.json")
    held.write_text(held.read_text(encoding="utf-8").replace("HALF", "\\ud800"), encoding="utf-8")
    client = TestClient(create_app(env), raise_server_exceptions=False)
    for agent, spec in SPECS.items():
        got = client.get(drafts_path(spec), headers=H)
        assert got.status_code == 200, (agent, got.text)
        draft, = got.json()["items"]
        texts = (draft["rows"][1]["source"], draft["summary"], draft["drafted_by"])
        assert texts == ("x \ufffd", "\ufffd y", "z \ufffd")
        assert client.post(drafts_path(spec), json=body_of(spec), headers=H).json()["draft"]["version"] == 2
        assert [d["version"] for d in client.get(drafts_path(spec), headers=H).json()["items"]] == [1, 2]


# ------------------------------------------------------------ the records

def test_an_alert_that_arrives_has_no_draft_and_shares_none(client):
    spec = SPECS["security-alert-triage-preparation"]
    old = drafts_path(spec, "SEA-7251")
    assert client.post(old, json=body_of(spec), headers=H).status_code == 200
    new = drafts_path(spec, client.post("/admin/simulate/alert-raised", headers=H).json()["item_id"])
    assert client.get(new, headers=H).json()["count"] == 0
    assert client.post(new, json=body_of(spec), headers=H).json()["draft"]["version"] == 1
    assert [d["alert_id"] for d in client.get(old, headers=H).json()["items"]] == ["SEA-7251"]


def test_a_closed_case_is_said_to_be_closed_and_not_to_be_missing(client, store):
    for ident in store.data["mo_closed_cases"]:
        for path in ("evidence-check", "evidence-checklists"):
            got = client.get("/monitoring/cases/%s/%s" % (ident, path), headers=H)
            assert got.status_code == 404
            assert got.json()["detail"].startswith("%s is a closed case, kept as history" % ident)
            assert got.json()["detail"].endswith("nothing was saved.")
    got = client.get("/monitoring/cases/SEC-6999/evidence-check", headers=H).json()["detail"]
    assert "Security monitoring holds no case with that id." in got


def test_a_last_use_one_day_before_the_review_is_said_as_one_day(client):
    said = client.get("/access/privileged-reviews/SEPV-8401/proposals", headers=H).json()
    row = next(m for m in said["added_by_the_company"]["measures"] if m["item"] == "SEPA-8504")
    assert "last used 29 Nov 2026, 1 day before the review" in row["sentence"]


def test_a_containment_target_has_one_criticality_in_its_register_and_in_its_case(client, store):
    ask = client.post("/admin/simulate/containment-asked", headers=H).json()["item_id"]
    said = json.dumps(client.get("/monitoring/containment-asks/%s/request" % ask, headers=H).json())
    held = [e["source"] for e in store.data["mo_cases"]["SEC-6202"]["evidence"] if "criticality" in e["source"]]
    target = next(t for t in store.data["mo_containment_targets"].values() if t["name"] == "QA-LT-02")
    assert held and all(s.endswith("criticality " + target["criticality"]) for s in held)
    assert "criticality low" not in said


def test_no_privileged_assignment_is_older_than_its_account():
    data = build_all(TODAY_D)
    early = [a["id"] for a in data["ac_privileged_assignments"].values()
             if a["assigned_on"] < data["ac_accounts"][a["account_id"]]["created_on"]]
    assert early == []


@pytest.mark.parametrize("day", [TODAY_D, date(2027, 1, 1), date(2027, 4, 1), date(2027, 4, 4), date(2028, 10, 2)])
def test_a_privileged_review_is_of_the_quarter_it_was_opened_in(day):
    for review in build_all(day)["ac_privileged_reviews"].values():
        opened = date.fromisoformat(review["opened_on"])
        assert review["quarter"] == "Q%d %d" % ((opened.month + 2) // 3, opened.year), (day, review["id"])
