"""The workflow of Citizen Correspondence Reply: its code steps, held to this authority at the authority's date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the system's read
gives every finding, and code writes the draft reply.
"""
import json
import re

import pytest

from conftest import H
from test_workflow_steps import (FORMS, code_files_of, failures, form_shapes, one_authority, pasted, read, record_holds, run,
                                 save, step, table_faults, the_test)

CR = "citizen-correspondence-reply"
if CR not in FORMS:
    pytest.skip("the workflow folder of Citizen Correspondence Reply is not next to this copy of the authority", allow_module_level=True)

CASES = ("REQ-6121", "REQ-6122", "REQ-6123", "REQ-6124", "REQ-6125")
UNCHANGED_SKIP = ('drafts_on_file',)


@pytest.fixture(scope="module")
def authority():
    return one_authority()


def cr_run(client, case_id: str):
    """One run of the workflow on this authority: steps 2 to 6 of workflow/README.md."""
    s = step(CR)
    asked = s.find_request_id('Draft the reply to service request %s.' % case_id)
    case = s.checked_read(read(client, '/cases/requests/%s/reply-case' % asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, '/cases/requests/%s/reply-drafts' % asked, args, 'request_id')
    return case, args, saved, s.render_reply(case, saved)


@pytest.mark.parametrize("case_id", CASES)
def test_cr_a_run_passes_the_checks_of_its_test(authority, case_id):
    test = the_test(CR, 'Draft the reply to service request %s.' % case_id)
    before = read(authority, '/cases/requests/%s' % case_id)
    case, args, saved, reply = cr_run(authority, case_id)
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(authority, holds[0], '/cases/requests/%s/reply-drafts' % case_id) == []
    after = read(authority, '/cases/requests/%s' % case_id)
    assert {k: v for k, v in after.items() if k not in UNCHANGED_SKIP} == {k: v for k, v in before.items() if k not in UNCHANGED_SKIP}


import re


def test_cr_the_reply_to_the_resident_holds_no_internal_code_and_no_flag(authority):
    for case_id in CASES:
        case, args, saved, reply = cr_run(authority, case_id)
        text = args["reply_text"]
        codes = set(re.findall(r"\b[A-Z]{2,4}-\d+\b", text)) - {case_id, "SG-21", "SG-22", "SG-23"}
        assert not codes, (case_id, codes)
        assert "vulnerab" not in text.lower() and case["resident"]["name"] not in text
        assert reply.split("\nThe reply\n")[1].startswith(text)


def test_cr_a_visit_not_carried_out_is_apologised_for_and_given_no_reason(authority):
    *_, args, saved, reply = cr_run(authority, "REQ-6122")
    assert "did not take place. We are sorry. Our record gives no reason for this." in args["reply_text"]
    assert "you may ask for stage 2 by 28 Dec 2026 (SG-22)" in args["reply_text"]
    assert [r["mark"] for r in args["rows"] if r["what_the_reply_must_hold"] == "A reason the record does not give"] == ["not in the record"]


def test_cr_a_large_print_reply_starts_with_its_format_line(authority):
    *_, args, saved, reply = cr_run(authority, "REQ-6125")
    assert args["reply_text"].splitlines()[0] == "Format: large print" and args["reply_format"] == "large print"


def test_cr_after_an_approval_the_send_records_the_version_saved_by_the_approver(authority):
    """Steps 7 to 9: the version comes from the save's answer, and the send runs only after a person approves."""
    s = step(CR)
    case, args, saved, reply = cr_run(authority, "REQ-6121")
    send = s.send_arguments(case, saved)
    assert send == {"request_id": "REQ-6121", "draft_version": saved["draft"]["version"]}
    drafts = read(authority, "/cases/requests/REQ-6121/reply-drafts")["items"]
    assert not any(d.get("sent") or d.get("sent_by") for d in drafts if d["version"] == send["draft_version"])
    answer = authority.post("/cases/requests/REQ-6121/reply-drafts/send", headers=H,
                            json={"draft_version": send["draft_version"], "sent_by": "Ines Calloway"})
    assert answer.status_code == 200, answer.text
    assert read(authority, "/cases/requests/REQ-6121")["status"] == case["request"]["status"]


def test_cr_a_case_that_arrives_by_the_event_is_handled(client):
    """The arrival case-ready-for-reply adds a new case. The run reads it, saves the draft and writes the reply."""
    made = client.post("/admin/simulate/case-ready-for-reply", headers=H).json()
    *_, args, saved, reply = cr_run(client, made["item_id"])
    assert saved["applied"] is True and reply.splitlines()[-1].startswith("Proposal: ")
    assert table_faults(reply) == [], reply


@pytest.mark.parametrize("message, field", form_shapes('request_id', 'REQ-6121', 'Draft the reply to service request %s.' % 'REQ-6121'))
def test_cr_the_first_step_reads_the_id_in_every_shape_the_platform_sends(message, field):
    assert step(CR).find_request_id("%s %s" % (message, field)) == 'REQ-6121'
    assert run(pasted(code_files_of(CR)["1"], message, {"trigger.request_id": field})) == 'REQ-6121'


@pytest.mark.parametrize("message, fault", [("Look at the one from yesterday.", "It names none."),
                                            ("Compare REQ-6121 with REQ-6122.", "It names REQ-6121, REQ-6122.")])
def test_cr_a_message_without_one_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(CR).find_request_id(message)
    assert fault in str(stop.value)


def test_cr_a_case_the_system_does_not_hold_ends_at_the_read(authority):
    """The test of tests.yaml with REQ-6199: the Tool step's read fails with the system's own words and the run ends
    before any save."""
    answer = authority.get('/cases/requests/%s/reply-case' % 'REQ-6199', headers=H)
    assert answer.status_code == 404 and 'No service request with id REQ-6199' in answer.text and "nothing was saved" in answer.text


def test_cr_another_case_than_the_one_asked_for_stops(authority):
    with pytest.raises(SystemExit) as stop:
        step(CR).checked_read(read(authority, '/cases/requests/%s/reply-case' % 'REQ-6121'), 'REQ-6122')
    assert "The message names REQ-6122 and the" in str(stop.value) and "read is REQ-6121." in str(stop.value)


def test_cr_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(authority):
    s = step(CR)
    case, args, saved, _ = cr_run(authority, 'REQ-6121')
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = 'for the team leader, the accounts differ'
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, changed)
    assert "does not hold the draft reply that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, {"applied": False, "message": "refused"})
    assert "did not say that the draft reply of REQ-6121 was saved" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("case_id", ['REQ-6121', 'REQ-6122'])
def test_cr_the_code_steps_as_pasted_give_what_step_py_gives(authority, as_json, case_id):
    s = step(CR)
    message = 'Draft the reply to service request %s.' % case_id
    files = code_files_of(CR)
    found = run(pasted(files["1"], "", {"trigger.request_id": case_id}, as_json))
    assert found == case_id
    case = read(authority, '/cases/requests/%s/reply-case' % case_id)
    args = json.loads(run(pasted(files["2"], message, {'get_reply_case': case, 'find_the_request': found}, as_json)))
    assert args == s.save_body(s.checked_read(case, case_id))
    saved = save(authority, '/cases/requests/%s/reply-drafts' % case_id, args, 'request_id')
    reply = run(pasted(files["3"], message, {'get_reply_case': case, 'save_case_reply': saved}, as_json))
    assert reply == s.render_reply(case, saved)
