"""The workflow of Citizen Case Triage: its code steps, held to this authority at the authority's date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the case system's read
gives every finding, and code writes the triage.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import (FORMS, code_files_of, failures, form_shapes, one_authority, pasted, read, record_holds, run,
                                 save, step, table_faults, the_test)

CT = "citizen-case-triage"
if CT not in FORMS:
    pytest.skip("the workflow folder of Citizen Case Triage is not next to this copy of the authority", allow_module_level=True)



@pytest.fixture(scope="module")
def authority():
    return one_authority()


REQUESTS = ("REQ-6101", "REQ-6102", "REQ-6103", "REQ-6104", "REQ-6105", "REQ-6106")


def ct_run(client, request_id: str):
    """One run of the workflow on this authority: steps 2 to 6 of workflow/README.md."""
    s = step(CT)
    asked = s.find_request_id("Triage service request %s." % request_id)
    case = s.checked_read(read(client, "/cases/requests/%s/triage" % asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, "/cases/requests/%s/triages" % asked, args, "request_id")
    return case, args, saved, s.render_reply(case, saved)


@pytest.mark.parametrize("request_id", REQUESTS)
def test_ct_a_run_passes_the_checks_of_its_test(authority, request_id):
    test = the_test(CT, "Triage service request %s." % request_id)
    before = read(authority, "/cases/requests/%s" % request_id)
    case, args, saved, reply = ct_run(authority, request_id)
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(authority, holds[0], "/cases/requests/%s/triages" % request_id) == []
    after = read(authority, "/cases/requests/%s" % request_id)
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_ct_a_vulnerable_resident_has_a_row_of_their_own_that_changes_no_proposal(authority):
    *_, args, saved, reply = ct_run(authority, "REQ-6101")
    rows = [r for r in args["rows"] if r["finding"] == "Vulnerable resident"]
    assert len(rows) == 1 and rows[0]["source"] == "RES-3197" and rows[0]["mark"] == "recorded"
    assert "lives alone, aged over 80" in rows[0]["what_the_record_shows"]
    assert "Joram Vell" in reply.split("Saved:")[0] and args["proposal"] == "for the case officer, one route"


def test_ct_two_rules_that_match_are_both_given_and_neither_is_chosen(authority):
    *_, args, saved, reply = ct_run(authority, "REQ-6102")
    row = args["rows"][1]
    assert row["mark"] == "disagree" and row["source"] == "RR-2, RR-8"
    assert "Street Cleansing" in row["what_the_record_shows"] and "Environmental Health, hazardous waste" in row["what_the_record_shows"]
    assert "The due date cannot be told." in args["rows"][2]["what_the_record_shows"]


def test_ct_no_rule_that_matches_names_no_team_and_no_due_date(authority):
    *_, args, saved, reply = ct_run(authority, "REQ-6103")
    assert [r["mark"] for r in args["rows"]] == ["met", "rules silent", "recorded", "nothing found"]
    assert "Due " not in reply and args["rows"][1]["source"] == "REQ-6103"


def test_ct_the_rows_are_in_the_order_of_the_instructions(authority):
    *_, args, saved, reply = ct_run(authority, "REQ-6106")
    assert [r["finding"] for r in args["rows"]] == ["Required attributes", "Routing rule", "Clock", "Open requests"]
    assert [r["mark"] for r in args["rows"]] == ["missing", "met", "recorded", "nothing found"]


def test_ct_a_request_that_arrives_by_the_event_is_triaged(client):
    """The arrival service-request adds a request routed by one rule. The run triages it with one route."""
    made = client.post("/admin/simulate/service-request", headers=H).json()
    *_, args, saved, reply = ct_run(client, made["item_id"])
    assert args["proposal"] == "for the case officer, one route" and saved["applied"] is True


@pytest.mark.parametrize("message, field", form_shapes("request_id", "REQ-6101", "Triage service request REQ-6101."))
def test_ct_the_first_step_reads_the_id_in_every_shape_the_platform_sends(message, field):
    assert step(CT).find_request_id("%s %s" % (message, field)) == "REQ-6101"
    assert run(pasted(code_files_of(CT)["1"], message, {"trigger.request_id": field})) == "REQ-6101"


@pytest.mark.parametrize("message, fault", [("Triage the missed bin on Netmaker Row.", "It names none."),
                                            ("Compare REQ-6101 with REQ-6102.", "It names REQ-6101, REQ-6102.")])
def test_ct_a_message_without_one_request_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(CT).find_request_id(message)
    assert fault in str(stop.value)


def test_ct_a_request_the_system_does_not_hold_ends_at_the_read(authority):
    """The test of tests.yaml with REQ-6199: the Tool step's read fails with the system's own words and the run ends
    before any save."""
    answer = authority.get("/cases/requests/REQ-6199/triage", headers=H)
    assert answer.status_code == 404 and "No service request with id REQ-6199" in answer.text and "nothing was saved" in answer.text


def test_ct_another_request_than_the_one_asked_for_stops(authority):
    with pytest.raises(SystemExit) as stop:
        step(CT).checked_read(read(authority, "/cases/requests/REQ-6101/triage"), "REQ-6102")
    assert "The message names REQ-6102 and the request that was read is REQ-6101." in str(stop.value)


def test_ct_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(authority):
    s = step(CT)
    case, args, saved, _ = ct_run(authority, "REQ-6101")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the case officer, two rules match"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, changed)
    assert "does not hold the triage that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, {"applied": False, "message": "refused"})
    assert "did not say that the triage of REQ-6101 was saved" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("request_id", ["REQ-6101", "REQ-6102"])
def test_ct_the_code_steps_as_pasted_give_what_step_py_gives(authority, as_json, request_id):
    s = step(CT)
    message = "Triage service request %s." % request_id
    files = code_files_of(CT)
    found = run(pasted(files["1"], "", {"trigger.request_id": request_id}, as_json))
    assert found == request_id
    case = read(authority, "/cases/requests/%s/triage" % request_id)
    args = json.loads(run(pasted(files["2"], message, {"get_request_triage": case, "find_the_request": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, request_id))
    saved = save(authority, "/cases/requests/%s/triages" % request_id, args, "request_id")
    reply = run(pasted(files["3"], message, {"get_request_triage": case, "save_request_triage": saved}, as_json))
    assert reply == s.render_reply(case, saved)
