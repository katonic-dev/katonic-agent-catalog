"""The ground every change stands on: the helper systems/decisions.py, the rules of who decides with their reads, and what
every change of every system must refuse. The cases of each system's changes are in its own test file."""
import json
import re
from datetime import date
from pathlib import Path
from typing import ClassVar, Literal

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from pydantic import Field

from company_it.common import make_subapp, reg
from company_it.seed import build_all
from company_it.seed_register import employee_of
from company_it.systems import decisions as D
from conftest import ALL_SYSTEMS, H, TODAY

END = "Nothing was granted."
BLANKS = ["", " ", "\t", "\u00a0", "\u200b", "\u3164", "\u115f", "\u1160", "\u2800", "\ufeff", "\u00ad", " \u200b\t"]
HALVES = ["x\ud800", "\udfff", "\ude00\ud83d"]
NOT_WHOLE = [True, False, "1", 1.5, float("inf"), float("nan"), None, [1], {}]
NOT_AN_OBJECT = ["[]", "null", "1", '"x"', "", "{", "[{}]"]
SENT = {**H, "Content-Type": "application/json"}
# The set that holds the record a rule's holder is found on, for each change with a holder that depends on the record.
RECORDS = {"record_access_approval": "id_access_requests", "decide_access_holding": "id_access_reviews",
           "close_ticket": "sd_tickets_resolution", "reopen_ticket": "sd_tickets_resolution",
           "send_major_incident_update": "sd_major_incidents", "decide_software_renewal": "as_renewals"}


def refused(call, *args, **kwargs) -> str:
    """The reason of a refusal of 409, which ends with the closing sentence."""
    with pytest.raises(HTTPException) as stop:
        call(*args, **kwargs)
    assert stop.value.status_code == 409 and stop.value.detail.endswith(" " + END)
    return stop.value.detail


# ------------------------------------------------------------------ the rules of who decides, and their reads

def test_every_rule_names_people_of_the_register(store):
    d = store.data
    rules = D.authority_rules(d)
    assert D.own_request_rule(d)["id"] == "IT-AU-1" and D.own_request_rule(d)["held_by"] == []
    for i, rule in rules.items():
        assert i == rule["id"] and rule["title"] and rule["words"].rstrip(")").rstrip("0123456789").strip()
        if rule["operation_id"] is None:
            continue
        assert rule["decision"] and rule["held_by"] and any(not h.get("when") for h in rule["held_by"]), i
        for h in rule["held_by"]:
            fixed = h["who"].startswith(("EMP-", "title "))
            records = [{}] if fixed else d[RECORDS[rule["operation_id"]]].values()
            assert records, i
            for record in records:
                people = D.found(d, h["who"], record)
                assert people or "id_groups" in h["who"], (i, h, record.get("id"))  # a group of no business system has no owner
                assert all(employee_of(d, e) for e in people), (i, h, record.get("id"))


def test_every_change_is_named_by_a_rule_and_decides_in_its_words(client, store):
    rules = D.authority_rules(store.data).values()
    for system, _, op, body in changes(client):
        mine = [r for r in rules if r["operation_id"] == op["operationId"]]
        assert mine, f"{op['operationId']}: no rule says who decides"
        assert "decided_by" in body["required"], op["operationId"]
        words = body["properties"].get("decision", {}).get("enum")
        if words:
            assert set(words) == {w for r in mine for w in r["decision"]}, op["operationId"]


@pytest.mark.parametrize("system, ids", [
    ("identity", [2, 3, 4]), ("servicedesk", [11, 12, 13, 14, 15, 16, 17]), ("assets", [31, 32, 33]), ("operations", [41]),
    ("cloud", [51, 52])])
def test_each_system_reads_its_rules_after_the_one_for_every_change(client, store, system, ids):
    r = client.get(f"/{system}/authority-rules", headers=H)
    body = r.json()
    assert r.status_code == 200 and [x["id"] for x in body["items"]] == [f"IT-AU-{n}" for n in [1, *ids]]
    assert body["count"] == len(ids) + 1 and "IT-AU-1 stands for every change." in body["sentence"]
    for item in body["items"]:
        assert {k: v for k, v in item.items() if k != "held_now"} == D.authority_rules(store.data)[item["id"]]
        assert [h["employee_id"] for h in item["held_now"]] == [h["who"] for h in item["held_by"] if h["who"].startswith("EMP-")]
        assert all(h["title"] == employee_of(store.data, h["employee_id"])["title"] for h in item["held_now"])
    call = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": f"get_{system}_authority_rules", "arguments": {}}}
    said = client.post(f"/{system}/mcp", headers=H, json=call).json()["result"]
    assert not said.get("isError") and json.loads(said["content"][0]["text"])["items"] == body["items"]
    assert client.get(f"/{system}/authority-rules").status_code == 401
    assert store.data == build_all(date.fromisoformat(TODAY))


def test_a_rule_changed_in_one_store_is_not_changed_at_the_start_of_another(store):
    for rule in D.authority_rules(store.data).values():
        rule["held_by"].append({"as": "nobody", "who": "EMP-9999"})
        for part in (rule["decision"], rule["limit"]):
            if part:
                part.clear()
    rules = D.authority_rules(build_all(date.fromisoformat(TODAY))).values()
    assert all(h["who"] != "EMP-9999" for r in rules for h in r["held_by"])
    assert all(r["decision"] for r in rules if r["operation_id"]) and any(r["limit"] for r in rules)


def test_a_rule_cites_a_clause_only_for_what_the_clause_says(store):
    rules = D.authority_rules(store.data)
    assert "nobody approves a change they asked for" in " ".join(store.data["sd_it_policy"]["ITP-15"]["text"].split())
    assert "ITP-" not in rules["IT-AU-12"]["words"]  # ITP-15 names the IT manager only for an emergency change


# ------------------------------------------------------------------ the helper

def test_the_parts_use_only_the_public_names_of_the_helper():
    for part in Path(D.__file__).parent.glob("*.py"):
        for names in re.findall(r"^from \.decisions import (\([^)]*\)|.*)$", part.read_text(encoding="utf-8"), re.M):
            assert not re.search(r"\b_\w", names), part.name


def test_a_holder_is_found_by_id_by_title_by_a_field_and_by_a_field_of_a_named_record(store):
    d = store.data
    request = d["id_access_requests"]["ARQ-6002"]
    assert D.found(d, "EMP-3018", {}) == ["EMP-3018"]
    assert D.found(d, "title service desk analyst", {}) == ["EMP-3601", "EMP-3602"]
    assert D.found(d, "asked_by", request) == ["EMP-3041"]
    assert D.found(d, "manager_id of rg_employees of for", request) == ["EMP-3039"]
    assert D.found(d, "owner_id of id_business_systems of business_system_id of id_groups of group_id", request) == ["EMP-3018"]
    assert D.found(d, "manager_id of rg_employees of for", {}) == [] == D.found(d, "manager_id of rg_employees of for", {"for": "EMP-9999"})


def test_the_role_is_held_or_the_refusal_names_who_holds_it(store):
    d = store.data
    request = d["id_access_requests"]["ARQ-6002"]
    assert D.must_hold(d, "IT-AU-2", request, "EMP-3039", END) == "line manager"
    assert D.must_hold(d, "IT-AU-2", request, "EMP-3018", END, roles=("business system owner",)) == "business system owner"
    said = refused(D.must_hold, d, "IT-AU-2", request, "EMP-3023", END, roles=("business system owner",))
    assert "does not hold this decision. By IT-AU-2 it is held by the business system owner, Kit Sandercock (EMP-3018)." in said
    said = refused(D.must_hold, d, "IT-AU-13", {"assignee_id": "EMP-3605"}, "EMP-3602", END)
    assert said.startswith("Lowenna Bassett (EMP-3602), service desk analyst, ")
    assert "the technician who holds the ticket, Treve Polsue (EMP-3605) or the service desk lead, Isolde Penwarden (EMP-3600)" in said
    said = refused(D.must_hold, d, "IT-AU-3", request, "EMP-3018", END)  # who holds it only when the access is the administrator's
    assert said.endswith(f"it is held by the identity administrator, Austol Coad (EMP-3610). {END}")
    assert "held by nobody the records name" in refused(D.must_hold, d, "IT-AU-17", {}, "EMP-3616", END)


def test_nobody_decides_on_their_own_request(store):
    d, words = store.data, {"asked_by": "asked for ARQ-6002", "for": "is the person ARQ-6002 is for"}
    request = d["id_access_requests"]["ARQ-6002"]
    D.not_own(d, request, words, "EMP-3018", END)
    said = refused(D.not_own, d, request, words, "EMP-3041", END, "The IT compliance lead decides.")
    assert "(EMP-3041) asked for ARQ-6002, and nobody decides on their own request (IT-AU-1). The IT compliance lead decides. " in said


def test_a_decision_is_written_in_one_shape_and_made_once(store):
    d = store.data
    record = d["id_access_requests"]["ARQ-6002"]
    D.once(d, record, END)
    made = D.decide(store, record, decision="refuse", decided_by="EMP-3039", held_as="line manager", rule_ids=["IT-AU-2"], reason="No need for it.")
    assert record["decision"] == made == {"decision": "refuse", "decided_by": "EMP-3039", "decided_on": TODAY, "as": "line manager",
                                          "rule_ids": ["IT-AU-2"], "draft_version": None, "reason": "No need for it.", "note": None}
    assert re.fullmatch(r"A decision is already recorded on ARQ-6002, by .+ \(EMP-3039\) on 30 Nov 2026: refuse\. " + re.escape(END),
                        refused(D.once, d, record, END))
    same = dict(decided_by="EMP-3603", held_as="business system owner", rule_ids=["IT-AU-4"], field="holding_decisions")
    D.decide(store, record, decision="keep", item="ADM-3604", **same)
    D.once(d, record, END, field="holding_decisions", item="ADM-3603")
    assert "recorded on ADM-3604 in ARQ-6002" in refused(D.once, d, record, END, field="holding_decisions", item="ADM-3604")
    D.decide(store, record, decision="keep", item="ADM-3603", **same)
    D.decide(store, record, decision="approve", decided_by="EMP-3614", held_as="IT finance manager", rule_ids=["IT-AU-51"], field="signed", one_of_several=True)
    assert [x["item"] for x in record["holding_decisions"]] == ["ADM-3604", "ADM-3603"] and "item" not in record["signed"][0]


def measure(item, standing):
    return {"item": item, "title": "Title", "standing": standing, "sentence": f"The sentence on {item}.", "source": "-"}


def draft(*rows, version=2):
    return {"version": version, "rows": [{"item": i, "mark": m, "what_the_records_show": t, "source": s} for i, m, t, s in rows]}


def test_a_draft_is_found_by_its_version(store):
    record = {"id": "ARQ-6002", "preparation_drafts": [draft(version=1), draft(version=2)]}
    assert D.saved_draft(record, "preparation_drafts", 2, "preparation", END)["version"] == 2
    assert "ARQ-6002 has no saved preparation with version 3. The saved versions are 1 and 2." in refused(
        D.saved_draft, record, "preparation_drafts", 3, "preparation", END)
    assert "None is saved." in refused(D.saved_draft, {"id": "ARQ-6002"}, "preparation_drafts", 1, "preparation", END)


def test_a_draft_agrees_only_when_every_row_shows_the_present_standing():
    measures = [measure("R-1", "met"), measure("R-10", "missing"), measure("R-1.2", "met"), measure("Untagged", "met")]
    rows = [("R-1 Title", "met", "x", "-"), ("r-10", "missing", "x", "-"), ("R-1.2: Title", "met", "x", "-"), ("Untagged  cost", "met", "x", "-")]
    D.draft_agrees(draft(*rows), measures, END)
    said = refused(D.draft_agrees, draft(rows[0], ("R-10 Title", "met", "x", "-"), *rows[2:]), measures, END)
    assert said == f"Version 2 marks R-10 met, and the records now show missing: The sentence on R-10. {END}"
    assert "has no row on R-10, and the records now show missing" in refused(D.draft_agrees, draft(rows[0], *rows[2:]), measures, END)
    assert 'has a row on "R-11 Title", which the system does not measure here' in refused(
        D.draft_agrees, draft(*rows, ("R-11 Title", "met", "x", "-")), measures, END)
    assert "marks R-1 missing" in refused(D.draft_agrees, draft(*rows, ("R-1 again", "missing", "x", "-")), measures, END)
    stale = draft(rows[0], ("R-10", "met", "x", "-"))
    D.draft_agrees(stale, measures, END, item="R-1")
    refused(D.draft_agrees, stale, measures, END, item="R-10")
    refused(D.draft_agrees, stale, measures, END, item="R-1.2")


def test_the_words_a_draft_quotes_stand_in_the_note_it_names():
    def fault(quote, text, missing):
        return None if quote in text else missing

    entries = {"N1": 'The client says "expired".', "N2": "Renewed it."}
    good = ("IT-RS-1 Cause", "proposed", 'N1 of 28 Nov 2026 at 09:00: "client says "expired"".', "SDT-1 n1")
    assert D.quotes_hold(draft(good, ("IT-RS-4", "met", "In time.", "SDT-1")), entries, END, fault) == {
        "IT-RS-1 Cause": {"note": "N1", "quote": 'client says "expired"'}}
    for text, source, said in (('N2: "Replaced it"', "SDT-1 N2", 'quotes "Replaced it", and N2 does not hold those words.'),
                               ('N7: "Renewed it"', "SDT-1 N7", 'rests on "SDT-1 N7", which is not one of the 2 notes'),
                               ("Renewed it", "SDT-1 N2", "quotes no words of N2"), ('"Renewed it"', "-", 'rests on "-"')):
        assert said in refused(D.quotes_hold, draft(("IT-RS-2", "proposed", text, source)), entries, END, fault)


def test_a_read_called_through_its_route_measures_as_over_http(app, client):
    sub = next(r.app for r in app.routes if getattr(r, "path", "") == "/identity")
    over_http = client.get("/identity/access-requests/ARQ-6001/review", headers=H).json()
    assert {"demo_data": True, **D.measured(sub, "get_access_request_review", "ARQ-6001")} == over_http
    with pytest.raises(HTTPException) as stop:
        D.measured(sub, "get_access_request_review", "ARQ-9999")
    assert stop.value.status_code == 404
    desk = next(r.app for r in app.routes if getattr(r, "path", "") == "/servicedesk")
    answer = json.dumps({"picks": [{"item": "cause", "choice": "N1", "quote": "certificate has expired"}]})
    assert D.measured(desk, "get_resolution_review", "SDT-4611", answer=answer)["added_by_the_company"]["measures"][0]["standing"] == "proposed"


# ------------------------------------------------------------------ the fields of a change, on a change of the test's own

class TrialBody(D.StaffBody):
    reason_needed_to: ClassVar[tuple] = ("send back",)
    decision: Literal["approve", "send back"] = Field(..., description="The decision.")
    title: D.Text = Field(..., description="A title.")
    draft_version: D.Version
    ends_on: D.Day = Field("2026-12-31", description="The last day.")
    sent_at: D.Minute = Field("2026-11-30T10:00", description="The time.")
    seats: D.Whole = Field(1, description="The seats.")
    reason: D.Reason = ""
    why: D.NeededReason = "It is needed."
    note: D.Note = ""


@pytest.fixture()
def trial(app) -> TestClient:
    """A system with one change, built from the helper, on the access requests of the store."""
    ctx = app.state.ctx
    sub: FastAPI = make_subapp(ctx, key="trial", title="Trial", summary_line="Trial", description="A trial.")

    def decide_trial(request_id: str, body: TrialBody):
        d = ctx.store.data
        record = D.record_or_404(d["id_access_requests"], "access request", request_id, END)
        D.person_or_404(d, body.decided_by, END)
        return {"applied": True, "decision": D.decide(ctx.store, record, decision=body.decision, decided_by=body.decided_by,
                held_as="", rule_ids=[], reason=body.reason, note=body.note, sent=body.model_dump())}

    reg(sub, "post", "/requests/{request_id}/decision", "decide_trial", "Decide a trial (change)", "A trial.")(decide_trial)
    return TestClient(sub, raise_server_exceptions=False)


RIGHT = {"decided_by": "EMP-3018", "decision": "approve", "title": "A title", "draft_version": 1}
PATH = "/requests/ARQ-6002/decision"


def send(client, path, body) -> tuple:
    r = client.post(path, headers=SENT, content=body if isinstance(body, str) else json.dumps(body))
    assert r.json()["applied"] is (r.status_code == 200), r.text
    return r.status_code, r.json().get("detail") or r.json()["decision"]


def test_the_fields_take_what_they_say(trial):
    for extra, field, kept in (({"decided_by": " emp-3018 "}, "decided_by", "EMP-3018"), ({"draft_version": 1.0}, "draft_version", 1),
                               ({"decision": "Send Back", "reason": "No way back out."}, "decision", "send back"),
                               ({"ends_on": "2028-02-29"}, "ends_on", "2028-02-29"), ({"reason": "ten chars."}, "reason", "ten chars."),
                               # a year below 1000 is written with its zeros, and is taken as written on every system
                               ({"ends_on": "0001-01-01"}, "ends_on", "0001-01-01"), ({"ends_on": "0999-12-31"}, "ends_on", "0999-12-31"),
                               ({"ends_on": "9999-12-31"}, "ends_on", "9999-12-31"),
                               ({"sent_at": "0001-01-01T00:00"}, "sent_at", "0001-01-01T00:00"),
                               ({"title": "caf\u00e9 \U0001f600"}, "title", "caf\u00e9 \U0001f600"), ({"seats": 2.0}, "seats", 2),
                               *(({"note": b, "reason": b}, "note", "") for b in BLANKS)):
        status, made = send(trial, PATH, {**RIGHT, **extra})
        assert status == 200 and made["sent"][field] == kept, (extra, made)
    assert made["note"] is None and made["reason"] is None


def test_the_fields_refuse_what_they_do_not_take_and_change_nothing(trial, store):
    bad = [("title", x) for x in BLANKS + HALVES + [None, 5]] + [("note", x) for x in HALVES] + [("reason", x) for x in HALVES]
    bad += [("why", x) for x in (*BLANKS, *HALVES, "too short", None)]
    bad += [("reason", x) for x in ("ok", "too short", "a         b", "short\u200b\u200b\u200b\u200b\u200b\u200b", "a\u3164\u3164\u3164\u3164\u3164\u3164\u3164\u3164\u3164")]
    bad += [("decided_by", x) for x in (*BLANKS, *HALVES, "Kit Sandercock", "EMP-301", "EMP-30188", "EMP-\u0663\u0660\u0661\u0668", "EMP-3018\nx", 3018, None)]
    bad += [(f, x) for f in ("draft_version", "seats") for x in (*NOT_WHOLE, 0, -1)] + [("decision", x) for x in ("refuse", "", None, 1)]
    bad += [("ends_on", x) for x in ("2026-02-29", "2026-13-01", "2026-1-5", "30 Nov 2026", "2026-11-30T10:00", "", 5, None, "\u0662026-11-30", *HALVES)]
    bad += [("ends_on", x) for x in ("0000-01-01", "02026-11-30", "2026-11-30 ", " 2026-11-30", "2026-11-30\n", "\uff12026-11-30", "2026/11/30",
                                     "20261130", "1-01-01", "999-12-31")]
    bad += [("sent_at", x) for x in ("2026-11-30T24:00", "2026-11-30T10:60", "2026-11-30 10:00", "2026-11-30T10:00:00", "10:00", "")]
    bad += [("sent_at", x) for x in ("2026-11-30t10:00", "2026-11-30T1:00", "0000-01-01T00:00", "2026-11-30T10:00 ", "1-01-01T00:00")]
    for field, value in bad:
        status, said = send(trial, PATH, {**RIGHT, field: value})
        assert status == 422 and f"body.{field}: " in said, (field, ascii(value), said)
    status, said = send(trial, PATH, {**RIGHT, "decision": "send back"})
    assert status == 422 and "to send back needs a reason. Nothing was changed." in said
    assert send(trial, PATH, {**RIGHT, "decision": "send back", "reason": "\u3164"})[0] == 422
    assert send(trial, PATH, {**RIGHT, "role": "IT manager"})[0] == 422
    for body in NOT_AN_OBJECT:
        assert send(trial, PATH, body)[0] == 422, body
    assert send(trial, "/requests/ARQ-9999/decision", RIGHT) == (
        404, f"No access request with id ARQ-9999. The system holds no access request with that id. {END}")
    assert send(trial, PATH, {**RIGHT, "decided_by": "EMP-9999"}) == (
        404, f"No employee with id EMP-9999. The register holds no person with that id. {END}")
    assert store.data == build_all(date.fromisoformat(TODAY))


# ------------------------------------------------------------------ every change of every system

def changes(client) -> list:
    """Every change served: its system, its path with the example ids of its description, the operation and its body."""
    out = []
    for system in ALL_SYSTEMS:
        doc = client.get(f"/{system}/openapi.json").json()
        for path, item in doc["paths"].items():
            for op in item.values():
                if op["x-effect"] != "change":
                    continue
                body = op["requestBody"]["content"]["application/json"]["schema"]
                body = doc["components"]["schemas"][body["$ref"].split("/")[-1]] if "$ref" in body else body
                for p in op["parameters"]:
                    example = re.search(r"for example ([A-Z0-9-]+)", p["description"]).group(1)
                    path = path.replace("{" + p["name"] + "}", example)
                out.append((system, f"/{system}" + path.removeprefix(f"/{system}"), op, body))
    return out


def a_value(form: dict):
    if "enum" in form:
        return form["enum"][0]
    return {"integer": 1, "string": form.get("example") or "A text of some length"}[form["type"]]


def right_form(body: dict) -> dict:
    """A body whose every field has its form. Whether the rules allow it is another question."""
    return {**{f: a_value(form) for f, form in body["properties"].items()}, "decided_by": "EMP-3018"}


def test_every_change_refuses_a_body_out_of_form_and_changes_nothing(app, store):
    start = build_all(date.fromisoformat(TODAY))
    with TestClient(app, raise_server_exceptions=False) as client:
        for system, path, op, body in changes(client):
            name, right = op["operationId"], right_form(body)
            for sent in NOT_AN_OBJECT + [{}, {**right, "role": "IT manager"}]:
                assert send(client, path, sent)[0] == 422, (name, sent)
            for field, form in body["properties"].items():
                assert form.get("description"), (name, field)
                bad = HALVES + [None, [], {}] if form["type"] == "string" else NOT_WHOLE
                if form["type"] == "string" and "enum" not in form and field in body["required"]:
                    bad = bad + BLANKS
                for value in bad:
                    status, said = send(client, path, {**right, field: value})
                    assert status == 422 and f"body.{field}" in said, (name, field, ascii(value), said)
                if form["type"] == "string":
                    ids = dict(zip([p["name"] for p in op["parameters"]], re.findall(r"[A-Z]{2,4}-[0-9A-Z-]+", path)))
                    call = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                            "params": {"name": name, "arguments": {**ids, **right, field: HALVES[0]}}}
                    r = client.post(f"/{system}/mcp", headers=SENT, content=json.dumps(call)).json()["result"]
                    assert r["isError"] and r["content"][0]["text"].startswith("HTTP 422"), (name, field, r)
            assert store.data == start, name


def test_every_change_refuses_a_record_and_a_person_that_are_not_held(app, store):
    start = build_all(date.fromisoformat(TODAY))
    with TestClient(app, raise_server_exceptions=False) as client:
        for system, path, op, body in changes(client):
            right = right_form(body)
            first = re.search(r"[A-Z]{2,4}-[0-9A-Z-]+", path).group(0)
            for wrong, sent, named in ((path.replace(first, "ZZZ-0"), right, "ZZZ-0"), (path, {**right, "decided_by": "EMP-9999"}, "EMP-9999")):
                status, said = send(client, wrong, sent)
                assert status == 404 and named in said, (op["operationId"], status, said)
                assert re.search(r"Nothing was \w+\.$", said), (op["operationId"], said)
            assert store.data == start, op["operationId"]


def test_the_description_of_every_change_names_its_refusals(client):
    for _, _, op, _ in changes(client):
        assert all(code in op["description"] for code in ("422", "404", "409")), op["operationId"]
        assert re.search(r"Nothing was \w+\.$", op["description"]), op["operationId"]
