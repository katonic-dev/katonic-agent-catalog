"""The changes of the security incident register, set_incident_severity and close_incident: every case of
scenarios/incidents-decisions.md, what each refuses, and the closing review a close opens."""
import copy
import json
from datetime import date

import pytest
from fastapi.testclient import TestClient

from company_security.app import create_app
from company_security.seed import build_all
from company_security.seed_register import employee_of
from company_security.systems import incidents_factsheet, incidents_postincident, incidents_severity
from company_security.systems import decisions as D
from company_security.systems.incidents_decisions import AN_ACCOUNT, role_of
from conftest import H, TODAY, make_env
from test_decisions_monitoring import DAYS, HALVES, UNSEEN, answers, back_to_the_start, call, mcp, read, refused, save, standings, without

START = build_all(date.fromisoformat(TODAY))
SEVERITY, CLOSE = "/incidents/incidents/%s/severity", "/incidents/incidents/%s/close"
END_SET, END_CLOSE = " Nothing was changed.", " Nothing was closed."
WHY = "The mail log shows that nothing was sent out."


def draft_severity(client, inc, **marks) -> int:
    return save(client, f"/incidents/incidents/{inc}/severity-proposals", read(client, f"/incidents/incidents/{inc}/severity-check"),
                incidents_severity.PROPOSALS[0], **marks)


def draft_facts(client, inc, **marks) -> int:
    return save(client, f"/incidents/incidents/{inc}/fact-sheets", read(client, f"/incidents/incidents/{inc}/fact-sheet"),
                incidents_factsheet.PROPOSALS[0], **marks)


def severity(by, level, version=1, **more) -> dict:
    return {"decided_by": by, "draft_version": version, "severity_id": level, **more}


def close(by, version=1, at="09:00", **more) -> dict:
    return {"decided_by": by, "draft_version": version, "at": at, "closing_account": AN_ACCOUNT, **more}


# ------------------------------------------------------------------ every case of the page, on any date

def every_case(client, store):
    """Each row of the two tables, in the order of the page."""
    for inc in ("SEIN-7105", "SEIN-7106", "SEIN-7107", "SEIN-7108"):
        draft_severity(client, inc)
        draft_facts(client, inc)
    refused(client, store, CLOSE % "SEIN-7105", close("EMP-3704"), 409, END_CLOSE, "SEIN-7105 has no severity on record")
    status, out = call(client, SEVERITY % "SEIN-7105", severity("EMP-3704", "SESV-3"))
    assert status == 200 and out["incident"]["severity_id"] == "SESV-3" and out["incident"]["lead_id"] == "EMP-3704"
    refused(client, store, SEVERITY % "SEIN-7106", severity("EMP-3705", "SESV-1"), 409, END_SET, "The head of information security leads "
            "it. (SESV-1) Tegwen Moyse (EMP-3705), incident response lead, does not hold that role. Name the lead in lead_id: Isaura "
            "Penhaligon (EMP-3700).")
    refused(client, store, SEVERITY % "SEIN-7106", severity("EMP-3705", "SESV-2"), 409, END_SET, "Severity 2 is below the severity "
            "proposed, Severity 1. Met: data of 100 people has left the company, exactly the 100 that count.", "(SE-SC-2)")
    status, out = call(client, SEVERITY % "SEIN-7106", severity("EMP-3705", "SESV-1", lead_id="EMP-3700"))
    assert status == 200 and out["incident"]["lead_id"] == "EMP-3700" and out["decision"]["previous_lead_id"] == "EMP-3705"
    refused(client, store, SEVERITY % "SEIN-7107", severity("EMP-3705", "SESV-2", lead_id="EMP-3705"), 409, END_SET, "Unknown: how many "
            "people's data has left the company is not yet known.", "(SE-SC-2)", "to set Severity 2 needs a reason.")
    status, out = call(client, SEVERITY % "SEIN-7107", severity("EMP-3705", "SESV-2", lead_id="EMP-3705", reason=WHY))
    assert status == 200 and out["decision"]["reason"] == WHY and out["decision"]["as"] == "incident response lead"

    refused(client, store, CLOSE % "SEIN-7108", close("EMP-3702"), 409, END_CLOSE, "By SE-AU-42 it is held by the lead of the incident, "
            "Annis Carlyon (EMP-3704).")
    status, out = call(client, CLOSE % "SEIN-7108", close("EMP-3704"))
    assert status == 200 and out["closing_review"]["id"] == "SEPI-7901" and out["incident"]["status"] == "closed"
    refused(client, store, CLOSE % "SEIN-7105", close("EMP-3704"), 409, END_CLOSE, "Not yet contained: the incident's status is open, and "
            "no minute of containment is recorded. (SE-FS-7)")
    refused(client, store, CLOSE % "SEIN-7107", close("EMP-3705"), 409, END_CLOSE, "How many people's data has left the company is not yet "
            "known. (SE-FS-5)")
    refused(client, store, CLOSE % "SEIN-7106", close("EMP-3705"), 409, END_CLOSE, "the head of information security, Isaura Penhaligon (EMP-3700)")
    status, out = call(client, CLOSE % "SEIN-7106", close("EMP-3700"))
    assert status == 200 and out["closing_review"]["id"] == "SEPI-7902" and out["decision"]["as"] == "head of information security"


@pytest.mark.parametrize("day", [TODAY, *DAYS])
def test_every_case_of_the_page_holds_on_any_date(day):
    app = create_app(make_env(COMPANY_TODAY=day))
    with TestClient(app) as client:
        every_case(client, app.state.ctx.store)
        back_to_the_start(client, app.state.ctx.store, "incidents", day)


def test_the_planted_records_move_no_case_of_an_agent(client, store):
    with_them = answers(client, "incidents")
    assert len(with_them) > 10 and all("added_by_the_company" in a for a in with_them)
    ids = (7105, 7106, 7107, 7108)
    without(store, {"ir_incidents": [f"SEIN-{n}" for n in ids], "ir_incident_facts": [f"SEIF-{n}" for n in ids],
                    "ir_notice_details": [f"SEND-{n}" for n in ids]})
    assert answers(client, "incidents") == with_them


# ------------------------------------------------------------------ set_incident_severity

def test_each_level_names_a_title_that_somebody_holds(store):
    levels = store.data["ir_severity_levels"]
    assert {i: role_of(x) for i, x in levels.items()} == {
        "SESV-1": "head of information security", "SESV-2": "incident response lead", "SESV-3": "senior security analyst",
        "SESV-4": "security analyst"}
    assert all(D.found(store.data, f"title {role_of(x)}", {}) for x in levels.values())
    for inc in START["ir_incidents"].values():  # the levels on record at the start already have such a lead
        if inc["severity_id"]:
            assert employee_of(store.data, inc["lead_id"])["title"] == role_of(levels[inc["severity_id"]])


def test_a_severity_stands_on_the_incident_and_the_reads_show_it(client, store):
    draft_severity(client, "SEIN-7106")
    before = copy.deepcopy({k: v for k, v in store.data.items() if k != "ir_incidents"})
    status, out = call(client, SEVERITY % "sein-7106", severity("EMP-3705", "SESV-1", lead_id="emp-3700", note="Told the head."))
    made = {"decision": "set", "decided_by": "EMP-3705", "decided_on": TODAY, "as": "lead of the incident",
            "rule_ids": ["SE-AU-41", "SE-SC-7", "SESV-1"], "draft_version": 1, "reason": None, "note": "Told the head.",
            "severity_id": "SESV-1", "lead_id": "EMP-3700", "previous_lead_id": "EMP-3705"}
    assert status == 200 and out["kind"] == "change" and out["decision"] == made and out["incident"]["status"] == "contained"
    for what in ("severity-check", "fact-sheet", "timeline"):
        shown = read(client, f"/incidents/incidents/SEIN-7106/{what}")
        facts = {f["label"]: f["value"] for f in shown["added_by_the_company"]["facts"]}
        assert shown["severity_decision"] == made and shown["severity_id"] == "SESV-1"
        assert facts.get("lead", facts.get("incident lead")) == "Isaura Penhaligon (EMP-3700)"
        assert facts.get("severity on record", "Severity 1") == "Severity 1"
    assert {k: v for k, v in store.data.items() if k != "ir_incidents"} == before
    for level in ("SESV-1", "SESV-2"):
        refused(client, store, SEVERITY % "SEIN-7106", severity("EMP-3705", level, reason=WHY), 409, END_SET,
                "A decision is already recorded on SEIN-7106, by Tegwen Moyse (EMP-3705) on 30 Nov 2026: set.")
    back_to_the_start(client, store, "incidents")


def test_a_severity_on_record_and_a_closed_incident_stand(client, store):
    for inc, by, words in (("SEIN-7101", "EMP-3705", "SEIN-7101 has its severity on record, Severity 2, and a severity is set once."),
                           ("SEIN-7108", "EMP-3704", "SEIN-7108 has its severity on record, Severity 3, and a severity is set once."),
                           ("SEIN-7103", "EMP-3713", "SEIN-7103 is closed, and the severity of a closed incident stands.")):
        draft_severity(client, inc)
        refused(client, store, SEVERITY % inc, severity(by, "SESV-1", lead_id="EMP-3700", reason=WHY), 409, END_SET, words)


def test_who_sets_a_severity(client, store):
    draft_severity(client, "SEIN-7105")
    for by in ("EMP-3700", "EMP-3702"):
        refused(client, store, SEVERITY % "SEIN-7105", severity(by, "SESV-3"), 409, END_SET, "By SE-AU-41 it is held by the lead of the "
                "incident, Annis Carlyon (EMP-3704) or the incident response lead, Tegwen Moyse (EMP-3705).")
    status, out = call(client, SEVERITY % "SEIN-7105", severity("EMP-3705", "SESV-3"))
    assert status == 200 and out["decision"]["as"] == "incident response lead" and out["decision"]["previous_lead_id"] is None


def test_a_severity_above_the_one_proposed_needs_a_reason_and_one_below_is_never_set(client, store):
    draft_severity(client, "SEIN-7105")
    refused(client, store, SEVERITY % "SEIN-7105", severity("EMP-3704", "SESV-4", lead_id="EMP-3702", reason=WHY), 409, END_SET,
            "Severity 4 is below the severity proposed, Severity 3.", "(SE-SC-5)")
    above = severity("EMP-3704", "SESV-2", lead_id="EMP-3705")
    for reason in UNSEEN:
        refused(client, store, SEVERITY % "SEIN-7105", {**above, "reason": reason}, 409, END_SET, "Severity 3, the highest level with a "
                "criterion met.", "(SE-SC-7) To set Severity 2 needs a reason.")
    assert call(client, SEVERITY % "SEIN-7105", {**above, "reason": "The warehouse site is at risk."})[0] == 200


def test_a_severity_with_no_criterion_met_needs_a_reason(client, store):
    store.data["ir_incident_facts"]["SEIF-7105"]["hosts_affected"] = 0
    draft_severity(client, "SEIN-7105")
    sent = severity("EMP-3704", "SESV-4", lead_id="EMP-3702")
    refused(client, store, SEVERITY % "SEIN-7105", sent, 409, END_SET, "No criterion is met, so no severity is proposed. (SE-SC-7)")
    assert call(client, SEVERITY % "SEIN-7105", {**sent, "reason": "The program did not run."})[0] == 200


def test_the_lead_a_level_names(client, store):
    draft_severity(client, "SEIN-7107")
    sent = severity("EMP-3704", "SESV-2", reason=WHY)
    for lead in ("", "EMP-3704", "EMP-3700"):
        refused(client, store, SEVERITY % "SEIN-7107", {**sent, "lead_id": lead}, 409, END_SET, "The incident response lead leads it. "
                "(SESV-2)", "Name the lead in lead_id: Tegwen Moyse (EMP-3705).")
    refused(client, store, SEVERITY % "SEIN-7107", {**sent, "lead_id": "EMP-9999"}, 404, END_SET, "No employee with id EMP-9999.")
    assert call(client, SEVERITY % "SEIN-7107", {**sent, "lead_id": "EMP-3705"})[0] == 200


def test_a_severity_rests_on_a_draft_that_is_saved_and_agrees(client, store):
    path = SEVERITY % "SEIN-7106"
    sent = severity("EMP-3705", "SESV-1", lead_id="EMP-3700")
    refused(client, store, path, sent, 409, END_SET, "SEIN-7106 has no saved severity proposal with version 1. None is saved.")
    draft_severity(client, "SEIN-7106", SE_SC_2="not met")
    refused(client, store, path, sent, 409, END_SET, "Version 1 marks SE-SC-2 not met, and the records now show met")
    draft_severity(client, "SEIN-7106")
    store.data["ir_incident_facts"]["SEIF-7106"]["people_data_left"] = 99  # one fewer than counts
    refused(client, store, path, {**sent, "draft_version": 2}, 409, END_SET, "Version 2 marks SE-SC-2 met, and the records now show not met")
    draft_severity(client, "SEIN-7106")
    status, out = call(client, path, severity("EMP-3705", "SESV-2", 3))
    assert status == 200 and out["incident"]["lead_id"] == "EMP-3705"


# ------------------------------------------------------------------ close_incident

def test_a_close_opens_a_closing_review_with_the_times_on_record(client, store):
    draft_facts(client, "SEIN-7108")
    before = copy.deepcopy({k: v for k, v in store.data.items() if k not in ("ir_incidents", "ir_closing_reviews")})
    status, out = call(client, CLOSE % "SEIN-7108", close("EMP-3704", at="17:30", note="Closed after the check."))
    assert status == 200 and out["decision"] == {
        "decision": "close", "decided_by": "EMP-3704", "decided_on": TODAY, "as": "lead of the incident", "rule_ids": ["SE-AU-42"],
        "draft_version": 1, "reason": None, "note": "Closed after the check.", "closed_at": f"{TODAY}T17:30", "review_id": "SEPI-7901"}
    record = store.data["ir_closing_reviews"]["SEPI-7901"]
    assert out["closing_review"] == record == {
        "id": "SEPI-7901", "title": "Known tool found on a quality laptop", "lead_id": "EMP-3704", "earliest_activity_at": "2026-11-24T10:00",
        "detected_at": "2026-11-24T10:12", "contained_at": "2026-11-24T12:20", "closed_at": f"{TODAY}T17:30",
        "closing_account": AN_ACCOUNT, "status": "closed, report awaited"}
    assert list(record) == list(START["ir_closing_reviews"]["SEPI-7601"])
    assert {k: v for k, v in store.data.items() if k not in ("ir_incidents", "ir_closing_reviews")} == before
    for what in ("severity-check", "fact-sheet", "timeline"):
        shown = read(client, f"/incidents/incidents/SEIN-7108/{what}")
        assert shown["status"] == "closed" and shown["closing_decision"] == out["decision"]
    refused(client, store, CLOSE % "SEIN-7108", close("EMP-3704"), 409, END_CLOSE, "A decision is already recorded on SEIN-7108, by Annis "
            "Carlyon (EMP-3704) on 30 Nov 2026: close.")

    # the closing review is one the report agent can work on
    assert AN_ACCOUNT in json.dumps(read(client, "/incidents/closing-reviews/SEPI-7901/question")["added_by_the_company"])
    picks = [{"item": "worked", "choice": "detection", "quote": "The antivirus alert fired within minutes"},
             {"item": "gap", "choice": "SEKC-2", "quote": "had not been patched since the spring"},
             {"item": "cause", "choice": "not established", "quote": ""}]
    report = read(client, "/incidents/closing-reviews/SEPI-7901/review", answer=json.dumps({"picks": picks}))
    assert standings(report) == {"SE-PI-1": "stated", "SE-PI-2": "stated", "SE-PI-3": "stated", "SE-PI-4": "not established", "SE-PI-5": "proposed"}
    assert save(client, "/incidents/closing-reviews/SEPI-7901/report-drafts", report, incidents_postincident.PROPOSALS[0]) == 1
    back_to_the_start(client, store, "incidents")


def test_an_incident_closed_at_the_start_and_one_with_unknown_facts(client, store):
    for inc, by, words in (("SEIN-7103", "EMP-3713", "SEIN-7103 is closed already."), ("SEIN-7101", "EMP-3705", "is not yet known. (SE-FS-5)"),
                           ("SEIN-7102", "EMP-3704", "SEIN-7102 has no severity on record")):
        draft_facts(client, inc)
        refused(client, store, CLOSE % inc, close(by), 409, END_CLOSE, words)


def test_a_close_rests_on_a_draft_that_is_saved_and_agrees(client, store):
    path = CLOSE % "SEIN-7108"
    refused(client, store, path, close("EMP-3704"), 409, END_CLOSE, "SEIN-7108 has no saved fact sheet with version 1.")
    draft_facts(client, "SEIN-7108", SE_FS_5="not yet known")
    refused(client, store, path, close("EMP-3704"), 409, END_CLOSE, "Version 1 marks SE-FS-5 not yet known, and the records now show known")
    draft_facts(client, "SEIN-7108")
    store.data["ir_incident_facts"]["SEIF-7108"]["people_data_left"] = None
    refused(client, store, path, close("EMP-3704", 2), 409, END_CLOSE, "Version 2 marks SE-FS-5 known, and the records now show not yet known")


def test_a_close_is_not_before_the_last_time_on_the_record(client, store):
    draft_facts(client, "SEIN-7108")
    for name, record, field in (("ir_notice_details", "SEND-7108", "contained_at"), ("ir_incident_facts", "SEIF-7108", "updated_at"),
                                ("ir_incidents", "SEIN-7108", "window_to")):
        held = store.data[name][record]
        was, held[field] = held[field], f"{TODAY}T09:01"
        refused(client, store, CLOSE % "SEIN-7108", close("EMP-3704"), 409, END_CLOSE, "The last time on the record of SEIN-7108 is "
                "30 Nov 2026 at 09:01, after the time given, 30 Nov 2026 at 09:00.")
        held[field] = was
    store.data["ir_notice_details"]["SEND-7108"]["contained_at"] = f"{TODAY}T09:00"
    assert call(client, CLOSE % "SEIN-7108", close("EMP-3704"))[0] == 200  # the same minute counts


def test_a_closing_account_has_at_least_eighty_characters_a_reader_sees(client, store):
    draft_facts(client, "SEIN-7108")
    for account in (*UNSEEN, "a" * 79, "a" * 40 + " " * 60, "a" * 79 + "\u200b" * 5, "a" * 79 + "\u3164", "a" * 90 + "\ud800", None, 5, []):
        refused(client, store, CLOSE % "SEIN-7108", close("EMP-3704", closing_account=account), 422, "", "body.closing_account")
    account = "The caf\u00e9 laptop \U0001f600 " + "a" * 62
    assert D.characters_shown(account) == 80
    status, out = call(client, CLOSE % "SEIN-7108", close("EMP-3704", closing_account=account))
    assert status == 200 and out["closing_review"]["closing_account"] == account


# ------------------------------------------------------------------ both changes

def test_odd_input_is_refused_and_never_an_error(app, store):
    with TestClient(app, raise_server_exceptions=False) as client:
        draft_severity(client, "SEIN-7105")
        draft_facts(client, "SEIN-7108")
        for path, right, texts, end in (
                (SEVERITY % "SEIN-7105", severity("EMP-3704", "SESV-3"), ("decided_by", "severity_id", "lead_id", "reason", "note"), END_SET),
                (CLOSE % "SEIN-7108", close("EMP-3704"), ("decided_by", "at", "closing_account", "note"), END_CLOSE)):
            for field in texts:
                for value in (*HALVES, None, 5, True, [], {}):
                    refused(client, store, path, {**right, field: value}, 422, end, f"body.{field}")
            for value in (True, "1", 1.5, 0, -1, None, float("nan"), float("inf"), []):
                refused(client, store, path, {**right, "draft_version": value}, 422, end, "body.draft_version")
            refused(client, store, path, {**right, "draft_version": 10 ** 30}, 409, end, "has no saved")
            for body in ("[]", "null", "1", "", "{", {}, {**right, "role": "head"}, {k: v for k, v in right.items() if k != "draft_version"}):
                refused(client, store, path, body, 422, end)
            refused(client, store, path, {**right, "decided_by": "EMP-9999"}, 404, end, "No employee with id EMP-9999.")
            for ident in ("SEIN-0", "SEIN-7105x", "%20", "%F0%9F%98%80"):
                refused(client, store, path.replace("SEIN-7105", ident).replace("SEIN-7108", ident), right, 404, end)
        for at in ("24:00", "9:00", "09:60", "", "09:00:00"):
            refused(client, store, CLOSE % "SEIN-7108", close("EMP-3704", at=at), 422, "", "body.at")
        for level in ("SESV-5", "", "1", "SESV"):
            refused(client, store, SEVERITY % "SEIN-7105", severity("EMP-3704", level), 422, "", "body.severity_id")


def test_the_changes_answer_over_mcp_as_over_http(client, store):
    for path, ident, name, right, wrong in (
            (SEVERITY, "SEIN-7105", "set_incident_severity", severity("EMP-3704", "SESV-3"), severity("EMP-3702", "SESV-3")),
            (CLOSE, "SEIN-7108", "close_incident", close("EMP-3704"), close("EMP-3702"))):
        over_http = []
        for door in ("http", "mcp"):
            draft_severity(client, "SEIN-7105")
            draft_facts(client, "SEIN-7108")
            if door == "http":
                over_http = [call(client, path % ident, wrong)[1], call(client, path % ident, right)[1]]
            else:
                failed, said = mcp(client, "incidents", name, {"incident_id": ident, **wrong})
                assert failed and said.startswith("HTTP 409") and over_http[0] in said
                failed, said = mcp(client, "incidents", name, {"incident_id": ident, **right})
                assert not failed and json.loads(said) == over_http[1]
            back_to_the_start(client, store, "incidents")
