"""The workflow of Information Request Review: its code steps, held to this authority at the authority's date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the system's read
gives every finding, and code writes the review.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import (FORMS, code_files_of, failures, form_shapes, one_authority, pasted, read, record_holds, run,
                                 save, step, table_faults, the_test)

IR = "information-request-review"
if IR not in FORMS:
    pytest.skip("the workflow folder of Information Request Review is not next to this copy of the authority", allow_module_level=True)

CASES = ("FOI-6301", "FOI-6302", "FOI-6303", "FOI-6304", "FOI-6305", "FOI-6306")
UNCHANGED_SKIP = ('drafts_on_file',)


@pytest.fixture(scope="module")
def authority():
    return one_authority()


def ir_run(client, case_id: str):
    """One run of the workflow on this authority: steps 2 to 6 of workflow/README.md."""
    s = step(IR)
    asked = s.find_request_id('Review information request %s.' % case_id)
    case = s.checked_read(read(client, '/cases/information-requests/%s/review' % asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, '/cases/information-requests/%s/reviews' % asked, args, 'information_request_id')
    return case, args, saved, s.render_reply(case, saved)


@pytest.mark.parametrize("case_id", CASES)
def test_ir_a_run_passes_the_checks_of_its_test(authority, case_id):
    test = the_test(IR, 'Review information request %s.' % case_id)
    before = read(authority, '/cases/information-requests/%s' % case_id)
    case, args, saved, reply = ir_run(authority, case_id)
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(authority, holds[0], '/cases/information-requests/%s/reviews' % case_id) == []
    after = read(authority, '/cases/information-requests/%s' % case_id)
    assert {k: v for k, v in after.items() if k not in UNCHANGED_SKIP} == {k: v for k, v in before.items() if k not in UNCHANGED_SKIP}


def test_ir_the_rows_are_in_the_order_of_the_instructions(authority):
    *_, args, saved, reply = ir_run(authority, "FOI-6302")
    points = [r["record_or_point"] for r in args["rows"]]
    assert points[:3] == ["Deadline", "Hours", "Vulnerable resident"] and args["rows"][2]["source"] == "RES-3172"
    assert args["proposal"] == "for the information officer, refuse"


def test_ir_not_held_is_one_row_and_never_a_refusal(authority):
    *_, args, saved, reply = ir_run(authority, "FOI-6303")
    assert [r["mark"] for r in args["rows"]] == ["recorded", "does not apply", "not held"]
    assert args["rows"][-1]["exemption_or_rule"] == "IR-4" and args["proposal"] == "for the information officer, not held"


def test_ir_the_requests_own_words_are_not_restated(authority):
    for case_id in ("FOI-6301", "FOI-6304"):
        case, args, saved, reply = ir_run(authority, case_id)
        assert case["text"] not in reply and case["text"][:40] not in reply


def test_ir_an_extension_is_given_as_the_officers_choice(authority):
    *_, args, saved, reply = ir_run(authority, "FOI-6301")
    assert args["rows"][0]["exemption_or_rule"] == "IR-1 to IR-3; IR-2" and "may extend it once, to 13 Jan 2027" in reply


def test_ir_a_case_that_arrives_by_the_event_is_handled(client):
    """The arrival information-request adds a new case. The run reads it, saves the draft and writes the reply."""
    made = client.post("/admin/simulate/information-request", headers=H).json()
    *_, args, saved, reply = ir_run(client, made["item_id"])
    assert saved["applied"] is True and reply.splitlines()[-1].startswith("Proposal: ")
    assert table_faults(reply) == [], reply


@pytest.mark.parametrize("message, field", form_shapes('request_id', 'FOI-6301', 'Review information request %s.' % 'FOI-6301'))
def test_ir_the_first_step_reads_the_id_in_every_shape_the_platform_sends(message, field):
    assert step(IR).find_request_id("%s %s" % (message, field)) == 'FOI-6301'
    assert run(pasted(code_files_of(IR)["1"], message, {"trigger.request_id": field})) == 'FOI-6301'


@pytest.mark.parametrize("message, fault", [("Look at the one from yesterday.", "It names none."),
                                            ("Compare FOI-6301 with FOI-6302.", "It names FOI-6301, FOI-6302.")])
def test_ir_a_message_without_one_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(IR).find_request_id(message)
    assert fault in str(stop.value)


def test_ir_a_case_the_system_does_not_hold_ends_at_the_read(authority):
    """The test of tests.yaml with FOI-6399: the Tool step's read fails with the system's own words and the run ends
    before any save."""
    answer = authority.get('/cases/information-requests/%s/review' % 'FOI-6399', headers=H)
    assert answer.status_code == 404 and 'No information request with id FOI-6399' in answer.text and "nothing was saved" in answer.text


def test_ir_another_case_than_the_one_asked_for_stops(authority):
    with pytest.raises(SystemExit) as stop:
        step(IR).checked_read(read(authority, '/cases/information-requests/%s/review' % 'FOI-6301'), 'FOI-6302')
    assert "The message names FOI-6302 and the" in str(stop.value) and "read is FOI-6301." in str(stop.value)


def test_ir_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(authority):
    s = step(IR)
    case, args, saved, _ = ir_run(authority, 'FOI-6301')
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = 'for the information officer, release'
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, changed)
    assert "does not hold the review that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, {"applied": False, "message": "refused"})
    assert "did not say that the review of FOI-6301 was saved" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("case_id", ['FOI-6301', 'FOI-6302'])
def test_ir_the_code_steps_as_pasted_give_what_step_py_gives(authority, as_json, case_id):
    s = step(IR)
    message = 'Review information request %s.' % case_id
    files = code_files_of(IR)
    found = run(pasted(files["1"], "", {"trigger.request_id": case_id}, as_json))
    assert found == case_id
    case = read(authority, '/cases/information-requests/%s/review' % case_id)
    args = json.loads(run(pasted(files["2"], message, {'get_information_request_review': case, 'find_the_request': found}, as_json)))
    assert args == s.save_body(s.checked_read(case, case_id))
    saved = save(authority, '/cases/information-requests/%s/reviews' % case_id, args, 'information_request_id')
    reply = run(pasted(files["3"], message, {'get_information_request_review': case, 'save_information_request_review': saved}, as_json))
    assert reply == s.render_reply(case, saved)
