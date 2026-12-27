"""The ground every change stands on: the helper systems/decisions.py, the rules of who decides with their reads, and what
every change of every system must refuse. The cases of each system's changes are in its own test file."""
import json
import re
from datetime import date
from pathlib import Path
from typing import ClassVar, Literal

import pytest
import yaml
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from pydantic import Field

from company_security.common import make_subapp, reg
from company_security.seed import build_all
from company_security.seed_register import employee_of
from company_security.systems import decisions as D
from conftest import ALL_SYSTEMS, H, TODAY

END = "Nothing was granted."
SPECS = Path(__file__).resolve().parent.parent / "tools" / "specs"
BLANKS = ["", " ", "\t", "\u00a0", "\u200b", "\u3164", "\u115f", "\u1160", "\u2800", "\ufeff", "\u00ad", " \u200b\t"]
HALVES = ["x\ud800", "\udfff", "\ude00\ud83d"]
NOT_WHOLE = [True, False, "1", 1.5, float("inf"), float("nan"), None, [1], {}]
NOT_AN_OBJECT = ["[]", "null", "1", '"x"', "", "{", "[{}]"]
SENT = {**H, "Content-Type": "application/json"}
# The set that holds the record a rule's holder is found on, for each change with a holder that depends on the record.
RECORDS = {"set_incident_severity": "ir_incidents", "close_incident": "ir_incidents", "send_reporter_replies": "ml_confirmed_verdicts",
           "decide_privileged_assignment": "ac_privileged_assignments"}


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
    own = D.own_request_rule(d)
    assert own["id"] == "SE-AU-1" and D.found(d, own["held_by"][0]["who"], {"employee_id": "EMP-3709"}) == ["EMP-3700"]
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
                assert people, (i, h, record.get("id"))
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
    ("access", [11, 12, 13]), ("exposure", [21, 22, 23, 24]), ("monitoring", [31, 32]), ("incidents", [41, 42]),
    ("mail", [51, 52]), ("assurance", [61, 62])])
def test_each_system_reads_its_rules_after_the_one_for_every_change(client, store, system, ids):
    r = client.get(f"/{system}/authority-rules", headers=H)
    body = r.json()
    assert r.status_code == 200 and [x["id"] for x in body["items"]] == [f"SE-AU-{n}" for n in [1, *ids]]
    assert body["count"] == len(ids) + 1 and "SE-AU-1 stands for every change." in body["sentence"]
    for item in body["items"]:
        assert {k: v for k, v in item.items() if k != "held_now"} == D.authority_rules(store.data)[item["id"]]
        assert [h["employee_id"] for h in item["held_now"]] == [e for h in item["held_by"] if h["who"].startswith(("EMP-", "title "))
                                                                for e in D.found(store.data, h["who"], {})]
        assert all(h["title"] == employee_of(store.data, h["employee_id"])["title"] for h in item["held_now"])
    call = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": f"get_{system}_authority_rules", "arguments": {}}}
    said = client.post(f"/{system}/mcp", headers=H, json=call).json()["result"]
    assert not said.get("isError") and json.loads(said["content"][0]["text"])["items"] == body["items"]
    assert client.get(f"/{system}/authority-rules").status_code == 401
    assert store.data == build_all(date.fromisoformat(TODAY))


def test_a_rule_changed_in_one_store_is_not_changed_at_the_start_of_another(store):
    for rule in D.authority_rules(store.data).values():
        rule["held_by"].append({"as": "nobody", "who": "EMP-9999"})
        rule["decision"].clear()
    rules = D.authority_rules(build_all(date.fromisoformat(TODAY))).values()
    assert all(h["who"] != "EMP-9999" for r in rules for h in r["held_by"])
    assert all(r["decision"] for r in rules if r["operation_id"])


# ------------------------------------------------------------------ the helper

OWN = {"asked_by": "asked for SEXR-9402", "for": "is the person SEXR-9402 is for"}


def test_a_holder_is_found_by_id_by_title_by_a_field_and_by_a_field_of_a_named_record(store):
    d = store.data
    assignment = d["ac_privileged_assignments"]["SEPA-8501"]
    assert D.found(d, "EMP-3018", {}) == ["EMP-3018"]
    assert D.found(d, "title security analyst", {}) == ["EMP-3702", "EMP-3703", "EMP-3713", "EMP-3714"]
    assert D.found(d, "lead_id", d["ir_incidents"]["SEIN-7101"]) == ["EMP-3705"]
    assert D.found(d, "owner_id of ac_privileged_roles of role_id", assignment) == ["EMP-3018"]
    assert D.found(d, "manager_id of rg_employees of employee_id of ac_accounts of account_id",
                   assignment) == [employee_of(d, d["ac_accounts"][assignment["account_id"]]["employee_id"])["manager_id"]]
    assert D.found(d, "manager_id of rg_employees of for", {}) == [] == D.found(d, "manager_id of rg_employees of for", {"for": "EMP-9999"})


def test_the_role_is_held_or_the_refusal_names_who_holds_it(store):
    d = store.data
    assert D.must_hold(d, "SE-AU-41", {"lead_id": "EMP-3704"}, "EMP-3704", END) == "lead of the incident"
    assert D.must_hold(d, "SE-AU-31", {}, "EMP-3700", END, roles=("head of information security",)) == "head of information security"
    said = refused(D.must_hold, d, "SE-AU-41", {"lead_id": "EMP-3704"}, "EMP-3702", END)
    assert said.startswith("Mireille Tangye (EMP-3702), security analyst, does not hold this decision. By SE-AU-41 it is held by ")
    assert "the lead of the incident, Annis Carlyon (EMP-3704) or the incident response lead, Tegwen Moyse (EMP-3705)" in said
    said = refused(D.must_hold, d, "SE-AU-31", {}, "EMP-3700", END)  # who holds it only for a critical target
    assert said.endswith(f"it is held by the security operations lead, Corentin Hosking (EMP-3701). {END}")
    assert "held by nobody the records name" in refused(D.must_hold, d, "SE-AU-52", {}, "EMP-3702", END)


def test_nobody_decides_on_their_own_request(store):
    d = store.data
    request = {"asked_by": "EMP-3024", "for": "EMP-3024"}
    D.not_own(d, request, OWN, "EMP-3708", END)
    said = refused(D.not_own, d, request, OWN, "EMP-3024", END, "Their line manager decides.")
    assert "(EMP-3024) asked for SEXR-9402, and nobody decides on their own request (SE-AU-1). Their line manager decides. " in said


def test_the_line_manager_decides_in_place_of_a_holder_whose_own_record_it_is(store):
    d, rule = store.data, ("SE-AU-31",)
    ask = {"asked_by": "EMP-3714"}
    assert D.must_decide(d, rule, ask, OWN, "EMP-3701", END) == ("security operations lead", ["SE-AU-31"])
    assert "held by the security operations lead, Corentin Hosking (EMP-3701)." in refused(D.must_decide, d, rule, ask, OWN, "EMP-3700", END)
    ask = {"asked_by": "EMP-3701"}
    said = refused(D.must_decide, d, rule, ask, OWN, "EMP-3701", END)
    assert "nobody decides on their own request (SE-AU-1). Their line manager decides: Isaura Penhaligon (EMP-3700). " in said
    role, ids = D.must_decide(d, rule, ask, OWN, "EMP-3700", END)
    assert role == "line manager, in place of the security operations lead" and ids == ["SE-AU-31", "SE-AU-1"]
    assert ("held by the line manager, in place of the security operations lead, Isaura Penhaligon (EMP-3700)."
            in refused(D.must_decide, d, rule, ask, OWN, "EMP-3702", END))
    both = {"asked_by": "EMP-3701", "for": "EMP-3700"}  # the line manager's own as well: the next one
    assert D.must_decide(d, rule, both, OWN, "EMP-3018", END)[1] == ["SE-AU-31", "SE-AU-1"]
    refused(D.must_decide, d, rule, both, OWN, "EMP-3700", END)
    top = next(e["id"] for e in d["rg_employees"].values() if not e["manager_id"])  # who has no line manager
    said = refused(D.must_decide, d, ("SE-AU-41",), {"lead_id": top, "asked_by": top}, OWN, top, END)
    assert said.endswith(f"nobody decides on their own request (SE-AU-1). {END}")


def test_a_decision_may_be_held_by_more_than_one_rule(store):
    d, rules = store.data, ("SE-AU-21", "SE-AU-22")
    request = {"id": "SEXR-9402", "asked_by": "EMP-3024"}
    assert D.must_decide(d, rules, request, OWN, "EMP-3708", END) == ("vulnerability management lead", ["SE-AU-21"])
    assert D.must_decide(d, rules, request, OWN, "EMP-3700", END) == ("head of information security", ["SE-AU-22"])
    assert ("By SE-AU-21 it is held by the vulnerability management lead, Ewart Trounson (EMP-3708), and by SE-AU-22 it is held by "
            "the head of information security, Isaura Penhaligon (EMP-3700).") in refused(
        D.must_decide, d, rules, request, OWN, "EMP-3701", END)
    own = {"asked_by": "EMP-3708"}  # the head has a role of her own, and is the line manager as well
    assert D.must_decide(d, rules, own, OWN, "EMP-3700", END) == ("head of information security", ["SE-AU-22"])


def test_two_approvals_of_one_record_are_given_by_two_people(store):
    d = store.data
    record, roles = d["ex_exception_requests"]["SEXR-9402"], ("vulnerability management lead", "head of information security")
    assert D.approvals_awaited(record, roles) == list(roles)
    D.approval_open(d, record, "EMP-3708", roles[0], END)
    D.decide(store, record, decision="approve", decided_by="EMP-3708", held_as=D.IN_PLACE + roles[0], rule_ids=["SE-AU-21"],
             field="approvals", one_of_several=True)
    assert D.approvals_awaited(record, roles) == [roles[1]] and "decision" not in record
    assert re.search(r"Ewart Trounson \(EMP-3708\) gave an approval of SEXR-9402 on 30 Nov 2026, and each approval is given by another "
                     r"person\.", refused(D.approval_open, d, record, "EMP-3708", roles[1], END))
    assert "The approval of the vulnerability management lead is already recorded on SEXR-9402, by Ewart Trounson" in refused(
        D.approval_open, d, record, "EMP-3700", roles[0], END)
    D.approval_open(d, record, "EMP-3700", roles[1], END)
    D.decide(store, record, decision="approve", decided_by="EMP-3700", held_as=roles[1], rule_ids=["SE-AU-22"], field="approvals", one_of_several=True)
    assert D.approvals_awaited(record, roles) == []


def test_a_decision_is_written_in_one_shape_and_made_once(store):
    d = store.data
    record = d["ex_exception_requests"]["SEXR-9402"]
    D.once(d, record, END)
    made = D.decide(store, record, decision="refuse", decided_by="EMP-3708", held_as="vulnerability management lead", rule_ids=["SE-AU-21"], reason="No need for it.")
    assert record["decision"] == made == {"decision": "refuse", "decided_by": "EMP-3708", "decided_on": TODAY, "as": "vulnerability management lead",
                                          "rule_ids": ["SE-AU-21"], "draft_version": None, "reason": "No need for it.", "note": None}
    assert re.fullmatch(r"A decision is already recorded on SEXR-9402, by .+ \(EMP-3708\) on 30 Nov 2026: refuse\. " + re.escape(END),
                        refused(D.once, d, record, END))
    same = dict(decided_by="EMP-3018", held_as="owner of the role", rule_ids=["SE-AU-11"], field="assignment_decisions")
    D.decide(store, record, decision="keep", item="SEPA-8502", **same)
    D.once(d, record, END, field="assignment_decisions", item="SEPA-8501")
    assert "recorded on SEPA-8502 in SEXR-9402" in refused(D.once, d, record, END, field="assignment_decisions", item="SEPA-8502")
    D.decide(store, record, decision="keep", item="SEPA-8501", **same)
    D.decide(store, record, decision="approve", decided_by="EMP-3700", held_as="head of information security", rule_ids=["SE-AU-22"], field="approvals", one_of_several=True)
    assert [x["item"] for x in record["assignment_decisions"]] == ["SEPA-8502", "SEPA-8501"] and "item" not in record["approvals"][0]


def measure(item, standing):
    return {"item": item, "title": "Title", "standing": standing, "sentence": f"The sentence on {item}.", "source": "-"}


def draft(*rows, version=2):
    return {"version": version, "rows": [{"item": i, "mark": m, "what_the_records_show": t, "source": s} for i, m, t, s in rows]}


def test_a_draft_is_found_by_its_version(store):
    record = {"id": "SEXR-9402", "preparation_drafts": [draft(version=1), draft(version=2)]}
    assert D.saved_draft(record, "preparation_drafts", 2, "preparation", END)["version"] == 2
    assert "SEXR-9402 has no saved preparation with version 3. The saved versions are 1 and 2." in refused(
        D.saved_draft, record, "preparation_drafts", 3, "preparation", END)
    assert "None is saved." in refused(D.saved_draft, {"id": "SEXR-9402"}, "preparation_drafts", 1, "preparation", END)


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


def test_a_draft_rests_on_the_picks_only_when_its_rows_name_their_choices():
    held = {"item": "R-1", "standing": "proposed", "sentence": "s", "facts": {"picked": "open an attachment"}}
    for shown in ('Open an attachment, from the words "the rota".', "The answer picks OPEN  an attachment."):
        D.rests_on_the_picks(draft(("R-1 One", "proposed", shown, "-"), ("R-10", "proposed", "Pay.", "-")), [held], END)
    said = refused(D.rests_on_the_picks, draft(("R-1 One", "proposed", "Pay.", "-")), [held], END)
    assert said == f"Version 2 does not rest on the picks sent: its row on R-1 does not name open an attachment, which the picks give. {END}"
    for facts in ({}, {"picked": ""}):  # a rule that takes no pick
        D.rests_on_the_picks(draft(("R-1", "proposed", "Pay.", "-")), [{**held, "facts": facts}], END)


def test_the_words_a_draft_quotes_stand_in_the_note_it_names():
    def fault(quote, text, missing):
        return None if quote in text else missing

    entries = {"N1": 'The client says "expired".', "N2": "Renewed it."}
    good = ("R-1 Cause", "proposed", 'N1 of 28 Nov 2026 at 09:00: "client says "expired"".', "CASE-1 n1")
    assert D.quotes_hold(draft(good, ("R-4", "met", "In time.", "CASE-1")), entries, END, fault) == {
        "R-1 Cause": {"note": "N1", "quote": 'client says "expired"'}}
    for text, source, said in (('N2: "Replaced it"', "CASE-1 N2", 'quotes "Replaced it", and N2 does not hold those words.'),
                               ('N7: "Renewed it"', "CASE-1 N7", 'rests on "CASE-1 N7", which is not one of the 2 notes'),
                               ("Renewed it", "CASE-1 N2", "quotes no words of N2"), ('"Renewed it"', "-", 'rests on "-"')):
        assert said in refused(D.quotes_hold, draft(("R-2", "proposed", text, source)), entries, END, fault)


def test_a_read_called_through_its_route_measures_as_over_http(app, client):
    sub = {r.path: r.app for r in app.routes if getattr(r, "path", "") in ("/exposure", "/mail")}
    over_http = client.get("/exposure/exception-requests/SEXR-9401/review", headers=H).json()
    assert {"demo_data": True, **D.measured(sub["/exposure"], "get_exception_request_review", "SEXR-9401")} == over_http
    with pytest.raises(HTTPException) as stop:
        D.measured(sub["/exposure"], "get_exception_request_review", "SEXR-9999")
    assert stop.value.status_code == 404
    picks = [D.Pick(item="asks", choice="read or reply only", quote="an emoji \U0001f600 and a \"quote\""), D.Pick(item="pressure", choice="no pressure")]
    answer = D.answer_of(picks)
    assert json.loads(answer) == {"picks": [{"item": "asks", "choice": "read or reply only", "quote": "an emoji \U0001f600 and a \"quote\""},
                                            {"item": "pressure", "choice": "no pressure", "quote": ""}]}
    over_http = client.get("/mail/reported-emails/SERE-6301/review", headers=H, params={"answer": answer}).json()
    assert {"demo_data": True, **D.measured(sub["/mail"], "get_reported_email_review", "SERE-6301", answer=answer)} == over_http


def agents_of_changes() -> list:
    """The agents whose drafts the changes rest on."""
    names = ("security-exception-request-review", "vulnerability-fix-shortlist", "containment-request-preparation",
             "security-alert-triage-preparation", "security-incident-severity-check", "security-incident-fact-sheet",
             "reported-phishing-email-triage", "phishing-reporter-reply", "privileged-access-review-preparation",
             "dormant-and-ownerless-account-check", "privileged-group-change-review", "customer-security-questionnaire-draft",
             "supplier-security-evidence-review")
    return [yaml.safe_load((SPECS / f"{n}.yaml").read_text(encoding="utf-8")) for n in names]


@pytest.mark.parametrize("spec", agents_of_changes(), ids=lambda s: s["id"])
def test_the_draft_an_agent_saves_agrees_with_the_read_it_was_written_from(client, spec):
    """A row is written as the workflow writes it, with the item and its title, and one mark changed is found."""
    for case in spec["cases"]:
        answer = {"answer": json.dumps({"picks": case["picks"]})} if case.get("picks") else None
        read = client.get(f"/{spec['system']}" + spec["read_path"] % case["id"], headers=H, params=answer).json()
        measures = read["added_by_the_company"]["measures"]
        rows = [(" ".join((m["item"], m["title"])), m["standing"], m["sentence"], m["source"]) for m in measures]
        D.draft_agrees(draft(*rows), measures, END)
        D.rests_on_the_picks(draft(*rows), measures, END)
        for i, row in enumerate(rows):
            refused(D.draft_agrees, draft(*rows[:i], (row[0], "another mark", *row[2:]), *rows[i + 1:]), measures, END)
            refused(D.draft_agrees, draft(*rows[:i], *rows[i + 1:]), measures, END)


# ------------------------------------------------------------------ the fields of a change, on a change of the test's own

class TrialBody(D.StaffBody):
    reason_needed_to: ClassVar[tuple] = ("send back",)
    decision: Literal["approve", "send back"] = Field(..., description="The decision.")
    title: D.Text = Field(..., description="A title.")
    draft_version: D.Version
    ends_on: D.Day = Field("2026-12-31", description="The last day.")
    sent_at: D.Minute = Field("2026-11-30T10:00", description="The time.")
    seats: D.Whole = Field(1, description="The seats.")
    at: D.Clock = "10:00"
    until: D.ClockIfAny = Field("", description="The time it ends.")
    owner_id: D.StaffIdIfAny = Field("", description="The owner.")
    picks: D.Picks = Field([{"item": "asks", "choice": "a password"}], validate_default=True)
    reason: D.Reason = ""
    note: D.Note = ""


@pytest.fixture()
def trial(app) -> TestClient:
    """A system with one change, built from the helper, on the exception requests of the store."""
    ctx = app.state.ctx
    sub: FastAPI = make_subapp(ctx, key="trial", title="Trial", summary_line="Trial", description="A trial.")

    def decide_trial(request_id: str, body: TrialBody):
        d = ctx.store.data
        record = D.record_or_404(d["ex_exception_requests"], "exception request", request_id, END)
        D.person_or_404(d, body.decided_by, END)
        return {"applied": True, "decision": D.decide(ctx.store, record, decision=body.decision, decided_by=body.decided_by,
                held_as="", rule_ids=[], reason=body.reason, note=body.note, sent=body.model_dump())}

    reg(sub, "post", "/requests/{request_id}/decision", "decide_trial", "Decide a trial (change)", "A trial.")(decide_trial)
    return TestClient(sub, raise_server_exceptions=False)


PICK = {"item": "asks", "choice": "a password", "quote": "caf\u00e9 \U0001f600"}
NOT_PICKS = [None, "", "[]", {}, [], [None], ["x"], [[]], [{}], [{"item": "asks"}], [{"choice": "x"}], [PICK, PICK], [PICK, {**PICK, "item": " ASKS "}],
             [{**PICK, "mark": "met"}], *[[{**PICK, f: h}] for f in PICK for h in HALVES + [None, 5, []]],
             *[[{**PICK, f: b}] for f in ("item", "choice") for b in BLANKS]]
RIGHT = {"decided_by": "EMP-3018", "decision": "approve", "title": "A title", "draft_version": 1}
PATH = "/requests/SEXR-9402/decision"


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
                               ({"at": "23:59"}, "at", "23:59"), ({"until": "00:00"}, "until", "00:00"), ({"owner_id": "emp-3018"}, "owner_id", "EMP-3018"),
                               ({"picks": [PICK]}, "picks", [PICK]), ({"picks": [{**PICK, "quote": " "}]}, "picks", [{**PICK, "quote": ""}]),
                               *(({"until": b, "owner_id": b}, f, "") for b in BLANKS for f in ("until", "owner_id")),
                               *(({"note": b, "reason": b}, "note", "") for b in BLANKS)):
        status, made = send(trial, PATH, {**RIGHT, **extra})
        assert status == 200 and made["sent"][field] == kept, (extra, made)
    assert made["note"] is None and made["reason"] is None


def test_the_fields_refuse_what_they_do_not_take_and_change_nothing(trial, store):
    bad = [("title", x) for x in BLANKS + HALVES + [None, 5]] + [("note", x) for x in HALVES] + [("reason", x) for x in HALVES]
    bad += [("reason", x) for x in ("ok", "too short", "a         b", "short\u200b\u200b\u200b\u200b\u200b\u200b", "a\u3164\u3164\u3164\u3164\u3164\u3164\u3164\u3164\u3164")]
    bad += [("decided_by", x) for x in (*BLANKS, *HALVES, "Kit Sandercock", "EMP-301", "EMP-30188", "EMP-\u0663\u0660\u0661\u0668", "EMP-3018\nx", 3018, None)]
    bad += [(f, x) for f in ("draft_version", "seats") for x in (*NOT_WHOLE, 0, -1)] + [("decision", x) for x in ("refuse", "", None, 1)]
    bad += [("ends_on", x) for x in ("2026-02-29", "2026-13-01", "2026-1-5", "30 Nov 2026", "2026-11-30T10:00", "", 5, None, "\u0662026-11-30", *HALVES)]
    bad += [("ends_on", x) for x in ("0000-01-01", "02026-11-30", "2026-11-30 ", " 2026-11-30", "2026-11-30\n", "\uff12026-11-30", "2026/11/30",
                                     "20261130", "1-01-01", "999-12-31")]
    bad += [("sent_at", x) for x in ("2026-11-30T24:00", "2026-11-30T10:60", "2026-11-30 10:00", "2026-11-30T10:00:00", "10:00", "")]
    bad += [("sent_at", x) for x in ("2026-11-30t10:00", "2026-11-30T1:00", "0000-01-01T00:00", "2026-11-30T10:00 ", "1-01-01T00:00")]
    bad += [(f, x) for f in ("at", "until") for x in ("24:00", "10:60", "9:30", "10:00:00", "\u0661\u0660:00", "2026-11-30T10:00", 10, None, *HALVES)]
    bad += [("at", x) for x in BLANKS] + [("owner_id", x) for x in ("Kit Sandercock", "EMP-301", "EMP-3018\nx", 3018, None, *HALVES)]
    bad += [("picks", x) for x in NOT_PICKS]
    for field, value in bad:
        status, said = send(trial, PATH, {**RIGHT, field: value})
        assert status == 422 and f"body.{field}" in said, (field, ascii(value), said)
    status, said = send(trial, PATH, {**RIGHT, "decision": "send back"})
    assert status == 422 and "to send back needs a reason. Nothing was changed." in said
    assert send(trial, PATH, {**RIGHT, "decision": "send back", "reason": "\u3164"})[0] == 422
    assert send(trial, PATH, {**RIGHT, "role": "head"})[0] == 422
    for body in NOT_AN_OBJECT:
        assert send(trial, PATH, body)[0] == 422, body
    assert send(trial, "/requests/SEXR-9999/decision", RIGHT) == (
        404, f"No exception request with id SEXR-9999. The system holds no exception request with that id. {END}")
    assert send(trial, PATH, {**RIGHT, "decided_by": "EMP-9999"}) == (
        404, f"No employee with id EMP-9999. The register holds no person with that id. {END}")
    assert store.data == build_all(date.fromisoformat(TODAY))


def test_a_time_of_the_day_is_written_as_the_records_write_one(store):
    assert D.on_the_day(store, "09:05") == f"{TODAY}T09:05"


# ------------------------------------------------------------------ every change of every system

def whole_form(doc: dict, form: dict) -> dict:
    """The form with the forms it names written out."""
    if "$ref" in form:
        return whole_form(doc, doc["components"]["schemas"][form["$ref"].split("/")[-1]])
    out = dict(form)
    if "properties" in form:
        out["properties"] = {k: whole_form(doc, v) for k, v in form["properties"].items()}
    if "items" in form:
        out["items"] = whole_form(doc, form["items"])
    return out


def example_of(parameter: dict) -> str:
    """The value a parameter of a path gives as its example, an id or a version number."""
    return re.search(r"for example ([A-Z0-9-]+)", parameter["description"]).group(1)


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
                body = whole_form(doc, body)
                for p in op["parameters"]:
                    path = path.replace("{" + p["name"] + "}", example_of(p))
                out.append((system, f"/{system}{path}", op, body))
    return out


def a_value(form: dict):
    if "enum" in form:
        return form["enum"][0]
    if form["type"] == "array":
        return [{f: a_value(x) for f, x in form["items"]["properties"].items()}]
    if "EMP-" in form.get("pattern", ""):
        return "EMP-3018"
    return {"integer": 1, "string": form.get("example") or "A text of some length"}[form["type"]]


def right_form(body: dict) -> dict:
    """A body whose every field has its form. Whether the rules allow it is another question."""
    return {**{f: a_value(form) for f, form in body["properties"].items()}, "decided_by": "EMP-3018"}


def test_every_change_refuses_a_body_out_of_form_and_changes_nothing(app, store):
    start = build_all(date.fromisoformat(TODAY))
    with TestClient(app, raise_server_exceptions=False) as client:
        for system, path, op, body in changes(client):
            name, right = op["operationId"], right_form(body)
            for sent in NOT_AN_OBJECT + [{}, {**right, "role": "head"}]:
                assert send(client, path, sent)[0] == 422, (name, sent)
            for field, form in body["properties"].items():
                assert form.get("description"), (name, field)
                bad = {"string": HALVES + [None, [], {}], "array": NOT_PICKS}.get(form["type"], NOT_WHOLE)
                if form["type"] == "string" and "enum" not in form and field in body["required"]:
                    bad = bad + BLANKS
                for value in bad:
                    status, said = send(client, path, {**right, field: value})
                    assert status == 422 and f"body.{field}" in said, (name, field, ascii(value), said)
                if form["type"] != "integer":
                    half = HALVES[0] if form["type"] == "string" else [{**PICK, "quote": HALVES[0]}]
                    ids = {p["name"]: example_of(p) for p in op["parameters"]}
                    call = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                            "params": {"name": name, "arguments": {**ids, **right, field: half}}}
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
