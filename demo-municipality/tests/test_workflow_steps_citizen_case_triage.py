"""The workflow of Citizen Case Triage: its code steps, held to this authority at authority date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the case system's
read of a request for triage gives every finding, and code writes the triage.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

CCT = "citizen-case-triage"
if CCT not in FORMS:
    pytest.skip("the workflow folder of Citizen Case Triage is not next to this copy of the authority", allow_module_level=True)

REQUESTS = ("REQ-6101", "REQ-6102", "REQ-6103", "REQ-6104", "REQ-6105", "REQ-6106")


def cct_run(client, request_id: str):
    """One run of the workflow on this authority: steps 2 to 6 of workflow/README.md."""
    s = step(CCT)
    asked = s.find_request_id("Triage service request %s." % request_id)
    case = s.checked_read(read(client, "/cases/requests/%s/triage" % asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, "/cases/requests/%s/triages" % asked, args, "request_id")
    return case, args, saved, s.render_reply(case, saved)


def held(request):
    """The request as it stands, without the count of drafts on file."""
    return {k: v for k, v in request.items() if k != "drafts_on_file"}


@pytest.mark.parametrize("request_id", REQUESTS)
def test_cct_a_run_passes_the_checks_of_its_test(client, request_id):
    test = the_test(CCT, "Triage service request %s." % request_id)
    before = read(client, "/cases/requests/%s" % request_id)
    case, args, saved, reply = cct_run(client, request_id)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], "/cases/requests/%s/triages" % request_id) == []
    after = read(client, "/cases/requests/%s" % request_id)
    assert held(after) == held(before)
    assert after["status"] == "open" and after["agency_responsible"] is None and after["expected_datetime"] is None


def test_cct_the_reply_has_the_shape_the_desk_reads(client):
    *_, reply = cct_run(client, "REQ-6101")
    lines = reply.splitlines()
    assert lines[0] == "Summary"
    saved_at = next(i for i, line in enumerate(lines) if line.startswith("Saved: version"))
    assert 2 <= saved_at <= 6, "at most six lines under the heading, the last of them the Saved line"
    assert lines[saved_at + 1] == "" and lines[saved_at + 2] == "Draft case triage. For the case officer. Not issued."
    assert lines[-2] == "" and lines[-1].startswith("Proposal: ")
    table = [line for line in lines if line.startswith("|")]
    assert table[0] == "| # | Finding | What the record shows | Source | Mark |"
    assert all(line.count("|") == 6 for line in table)


def test_cct_a_vulnerable_resident_has_a_row_of_their_own_and_changes_no_proposal(client):
    *_, args, saved, reply = cct_run(client, "REQ-6101")
    rows = [r for r in args["rows"] if r["finding"] == "Vulnerable resident"]
    assert len(rows) == 1 and rows[0]["source"] == "RES-3197" and rows[0]["mark"] == "recorded"
    assert rows[0]["what_the_record_shows"] == "The registry flags RES-3197 Joram Vell as vulnerable: lives alone, aged over 80."
    assert [r["finding"] for r in args["rows"]] == ["Required attributes", "Routing rule", "Clock", "Open request REQ-6113",
                                                    "Vulnerable resident"]
    assert args["proposal"] == "for the case officer, one route"
    assert "The registry flags RES-3197 Joram Vell as vulnerable: lives alone, aged over 80." in args["summary"]


def test_cct_two_rules_that_match_are_both_given_and_neither_is_chosen(client):
    *_, args, saved, reply = cct_run(client, "REQ-6102")
    routing = args["rows"][1]
    assert routing["mark"] == "disagree" and routing["source"] == "RR-2; RR-8"
    assert "RR-2, Street Cleansing, 3 working days, due 3 Dec 2026" in routing["what_the_record_shows"]
    assert "RR-8, Environmental Health, hazardous waste, 1 working day, due 1 Dec 2026" in routing["what_the_record_shows"]
    assert args["rows"][2]["what_the_record_shows"].endswith("The due date cannot be told.")
    assert len(args["rows"]) == 4 and args["proposal"] == "for the case officer, two rules match"


def test_cct_no_rule_that_matches_names_no_team_and_no_due_date(client):
    *_, args, saved, reply = cct_run(client, "REQ-6103")
    routing = args["rows"][1]
    assert routing["mark"] == "rules silent" and routing["source"] == "REQ-6103"
    assert routing["what_the_record_shows"] == ("No routing rule matches this request. No routing rule matches, so the "
                                                "service level and the due date cannot be told.")
    assert args["proposal"] == "for the team leader, no rule matches"


def test_cct_a_request_at_17_00_exactly_counts_from_that_day(client):
    *_, args, saved, reply = cct_run(client, "REQ-6104")
    clock = args["rows"][2]
    assert clock["what_the_record_shows"].startswith("Received 27 Nov 2026 at 17:00. A request at 17:00 exactly is not after 17:00")
    assert clock["what_the_record_shows"].endswith("Due 4 Dec 2026.") and clock["mark"] == "recorded"


def test_cct_a_duplicate_comes_before_one_route(client):
    *_, args, saved, reply = cct_run(client, "REQ-6105")
    assert [r["mark"] for r in args["rows"]] == ["met", "met", "recorded", "worth a look"]
    assert args["rows"][3]["source"] == "REQ-6112" and args["proposal"] == "for the case officer, a duplicate of an open request"


def test_cct_a_missing_attribute_sends_the_request_back(client):
    *_, args, saved, reply = cct_run(client, "REQ-6106")
    assert args["rows"][0]["mark"] == "missing"
    assert args["rows"][0]["what_the_record_shows"].startswith("Required attributes missing: times heard; noise source")
    assert args["proposal"] == "back to the resident for missing details"


def test_cct_a_request_that_arrives_by_the_event_is_triaged(client):
    """The arrival service-request adds a request from a template. The run triages it with one route."""
    made = client.post("/admin/simulate/service-request", headers=H).json()
    *_, args, saved, reply = cct_run(client, made["item_id"])
    assert args["proposal"] == "for the case officer, one route"
    assert any(r["mark"] == "worth a look" for r in args["rows"])


@pytest.mark.parametrize("message, fault", [("Triage the request about the bin.", "It names none."),
                                            ("Compare REQ-6101 with REQ-6102.", "It names REQ-6101, REQ-6102.")])
def test_cct_a_message_without_one_request_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(CCT).find_request_id(message)
    assert fault in str(stop.value)


def test_cct_the_same_id_in_the_message_and_the_form_is_one_id():
    assert step(CCT).find_request_id("Triage service request REQ-6101. REQ-6101") == "REQ-6101"


def test_cct_a_request_the_system_does_not_hold_ends_at_the_read(client):
    """The test of REQ-6199: the Tool step's read fails with the system's own words and the run ends before any save."""
    answer = client.get("/cases/requests/REQ-6199/triage", headers=H)
    assert answer.status_code == 404 and "No service request with id REQ-6199" in answer.text
    assert "nothing was saved" in answer.text


def test_cct_another_request_than_the_one_asked_for_stops(client):
    with pytest.raises(SystemExit) as stop:
        step(CCT).checked_read(read(client, "/cases/requests/REQ-6101/triage"), "REQ-6102")
    assert "The message names REQ-6102 and the request that was read is REQ-6101." in str(stop.value)


def test_cct_a_read_that_lacks_a_part_stops(client):
    case = read(client, "/cases/requests/REQ-6101/triage")
    del case["added_by_the_authority"]["routing_rules_matched"]
    with pytest.raises(SystemExit) as stop:
        step(CCT).checked_read(case, "REQ-6101")
    assert "lacks routing_rules_matched" in str(stop.value) and str(stop.value).endswith("Nothing was prepared or saved.")


def test_cct_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(CCT)
    case, args, saved, _ = cct_run(client, "REQ-6101")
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
def test_cct_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, request_id):
    s = step(CCT)
    message = "Triage service request %s." % request_id
    files = code_files_of(CCT)
    found = run(pasted(files["1"], "", {"trigger.request_id": request_id}, as_json))
    assert found == request_id
    assert run(pasted(files["1"], message, {}, as_json)) == request_id
    case = read(client, "/cases/requests/%s/triage" % request_id)
    args = json.loads(run(pasted(files["2"], message, {"get_request_triage": case, "find_the_request": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, request_id))
    saved = save(client, "/cases/requests/%s/triages" % request_id, args, "request_id")
    reply = run(pasted(files["3"], message, {"get_request_triage": case, "save_request_triage": saved}, as_json))
    assert reply == s.render_reply(case, saved)
