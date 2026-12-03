"""The workflow of Contractor Permit to Work Check: its code steps, held to this utility at utility date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the assets system's read
of a permit request gives every check with its rule, standing and sentence, and code writes the check.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

PW = "contractor-permit-to-work-check"
if PW not in FORMS:
    pytest.skip("the workflow folder of Contractor Permit to Work Check is not next to this copy of the utility", allow_module_level=True)

REQUESTS = ("PRQ-5101", "PRQ-5102", "PRQ-5103", "PRQ-5104")
MESSAGE = "Check contractor permit request %s."


def pw_run(client, request_id: str, case=None):
    """One run of the workflow on this utility: steps 2 to 6 of workflow/README.md."""
    s = step(PW)
    asked = s.find_request_id(MESSAGE % request_id)
    case = s.checked_read(case or read(client, "/assets/permit-requests/%s" % asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, "/assets/permit-requests/%s/checks" % asked, args, "request_id")
    return case, args, saved, s.render_reply(case, saved)


@pytest.mark.parametrize("request_id", REQUESTS)
def test_pw_a_run_passes_the_checks_of_its_test(client, request_id):
    test = the_test(PW, MESSAGE % request_id)
    before = read(client, "/assets/permit-requests/%s" % request_id)
    case, args, saved, reply = pw_run(client, request_id)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], "/assets/permit-requests/%s/checks" % request_id) == []
    after = read(client, "/assets/permit-requests/%s" % request_id)
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


@pytest.mark.parametrize("request_id, rows", [
    ("PRQ-5101", [("PW-1", "in place"), ("PW-1", "in place"), ("PW-2", "in place"), ("PW-3", "in place"), ("PW-3", "in place"), ("PW-4", "in place")]),
    ("PRQ-5102", [("PW-1", "gap"), ("PW-1", "gap"), ("PW-2", "in place"), ("PW-3", "in place"), ("PW-4", "in place")]),
    ("PRQ-5103", [("PW-1", "in place"), ("PW-2", "gap"), ("PW-3", "gap"), ("PW-3", "in place"), ("PW-4", "in place")]),
    ("PRQ-5104", [("PW-1", "in place"), ("PW-2", "in place"), ("PW-3", "in place"), ("PW-3", "cannot be told"), ("PW-4", "in place")])])
def test_pw_the_save_holds_one_row_for_each_check_in_order(client, request_id, rows):
    case, args, saved, reply = pw_run(client, request_id)
    assert [(r["rule"], r["mark"]) for r in saved["draft"]["rows"]] == rows
    assert saved["draft"]["drafted_by"] == "Contractor Permit to Work Check (workflow form)"
    assert saved["draft"]["summary"] == args["summary"] and len(args["summary"].splitlines()) == 5


def test_pw_a_card_that_expires_on_the_planned_start_is_in_date(client):
    *_, args, saved, reply = pw_run(client, "PRQ-5101")
    row = args["rows"][4]
    assert row["check"] == "PW-3, CW-1103" and row["mark"] == "in place"
    assert "FA-77122, in date to 5 Dec 2026, the day of the planned start, so it is in date that day." in row["what_the_records_show"]


@pytest.mark.parametrize("message", ["PRQ-5103", "Check PRQ-5103 before the crew goes out.", "request_id: PRQ-5103",
                                     "request_id PRQ-5103", '{"request_id": "PRQ-5103"}', "Check contractor permit request PRQ-5103. PRQ-5103"])
def test_pw_the_first_step_reads_the_id_in_every_shape(message):
    assert step(PW).find_request_id(message) == "PRQ-5103"


@pytest.mark.parametrize("message, fault", [("Check the Weir Lane permit.", "It names none."),
                                            ("Compare PRQ-5101 with PRQ-5102.", "It names PRQ-5101, PRQ-5102.")])
def test_pw_a_message_without_one_request_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(PW).find_request_id(message)
    assert fault in str(stop.value) and "Nothing was checked or saved." in str(stop.value)


def test_pw_a_request_the_system_does_not_hold_ends_at_the_read(client):
    answer = client.get("/assets/permit-requests/PRQ-5199", headers=H)
    assert answer.status_code == 404 and "No permit request with id PRQ-5199" in answer.text and "nothing was saved" in answer.text


def test_pw_another_request_than_the_one_asked_for_stops(client):
    with pytest.raises(SystemExit) as stop:
        step(PW).checked_read(read(client, "/assets/permit-requests/PRQ-5101"), "PRQ-5102")
    assert "The message names PRQ-5102 and the request that was read is PRQ-5101." in str(stop.value)


def test_pw_a_read_that_lacks_a_check_stops(client):
    case = read(client, "/assets/permit-requests/PRQ-5103")
    case["added_by_the_utility"]["check_measures"].pop(2)
    with pytest.raises(SystemExit) as stop:
        step(PW).checked_read(case, "PRQ-5103")
    assert "one check for each point of isolation" in str(stop.value)


def test_pw_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(PW)
    case, args, saved, _ = pw_run(client, "PRQ-5102")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["rows"][0]["mark"] = "in place"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, changed)
    assert "does not hold the check that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, {"applied": False, "message": "refused"})
    assert "did not say that the check of PRQ-5102 was saved" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("request_id", ["PRQ-5103", "PRQ-5104"])
def test_pw_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, request_id):
    s = step(PW)
    message = MESSAGE % request_id
    files = code_files_of(PW)
    found = run(pasted(files["1"], "", {"trigger.request_id": request_id}, as_json))
    assert found == request_id
    assert run(pasted(files["1"], message, {}, as_json)) == request_id
    case = read(client, "/assets/permit-requests/%s" % request_id)
    args = json.loads(run(pasted(files["2"], message, {"get_permit_request": case, "find_the_request": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, request_id))
    saved = save(client, "/assets/permit-requests/%s/checks" % request_id, args, "request_id")
    reply = run(pasted(files["3"], message, {"get_permit_request": case, "save_permit_check": saved}, as_json))
    assert reply == s.render_reply(case, saved)
