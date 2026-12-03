"""The workflow of Tender Evaluation Support: its code steps, held to this authority at the authority's date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the system's read
gives every finding, and code writes the evaluation summary.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import (FORMS, code_files_of, failures, form_shapes, one_authority, pasted, read, record_holds, run,
                                 save, step, table_faults, the_test)

TE = "tender-evaluation-support"
if TE not in FORMS:
    pytest.skip("the workflow folder of Tender Evaluation Support is not next to this copy of the authority", allow_module_level=True)

CASES = ("TND-9101", "TND-9102", "TND-9103", "TND-9104", "TND-9105")
UNCHANGED_SKIP = ('drafts_on_file',)


@pytest.fixture(scope="module")
def authority():
    return one_authority()


def te_run(client, case_id: str):
    """One run of the workflow on this authority: steps 2 to 6 of workflow/README.md."""
    s = step(TE)
    asked = s.find_tender_id('Prepare the evaluation summary of tender %s.' % case_id)
    case = s.checked_read(read(client, '/procurement/tenders/%s/evaluation' % asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, '/procurement/tenders/%s/evaluation-summaries' % asked, args, 'tender_id')
    return case, args, saved, s.render_reply(case, saved)


@pytest.mark.parametrize("case_id", CASES)
def test_te_a_run_passes_the_checks_of_its_test(authority, case_id):
    test = the_test(TE, 'Prepare the evaluation summary of tender %s.' % case_id)
    before = read(authority, '/procurement/tenders/%s' % case_id)
    case, args, saved, reply = te_run(authority, case_id)
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(authority, holds[0], '/procurement/tenders/%s/evaluation-summaries' % case_id) == []
    after = read(authority, '/procurement/tenders/%s' % case_id)
    assert {k: v for k, v in after.items() if k not in UNCHANGED_SKIP} == {k: v for k, v in before.items() if k not in UNCHANGED_SKIP}


def test_te_every_finding_is_a_row_lot_by_lot_with_the_systems_standing(authority):
    case, args, saved, reply = te_run(authority, "TND-9101")
    found = [f for lot in case["added_by_the_authority"]["lots"] for f in lot["findings"]]
    assert [(r["mark"], r["what_the_records_show"]) for r in args["rows"]] == [(f["standing"], f["sentence"]) for f in found]
    assert args["rows"][0]["check"] == "TE-5 spread of marks" and args["rows"][-1]["lot_and_bid"] == "LOT-9101-2 BID-9208"


def test_te_no_line_names_a_winner(authority):
    for case_id in ("TND-9101", "TND-9102", "TND-9104"):
        *_, args, saved, reply = te_run(authority, case_id)
        assert "No winner is named." in reply and "the winner is" not in reply.lower() and "recommend" not in reply.lower()


def test_te_a_variant_where_the_tender_is_silent_keeps_the_systems_words_for_its_check(authority):
    *_, args, saved, reply = te_run(authority, "TND-9104")
    row = [r for r in args["rows"] if r["mark"] == "rules silent"][0]
    assert row["check"] == "variant bid" and row["worked_out"] == "-"


def test_te_a_case_that_arrives_by_the_event_is_handled(client):
    """The arrival evaluation-marks-in adds a new case. The run reads it, saves the draft and writes the reply."""
    made = client.post("/admin/simulate/evaluation-marks-in", headers=H).json()
    *_, args, saved, reply = te_run(client, made["item_id"])
    assert saved["applied"] is True and reply.splitlines()[-1].startswith("Proposal: ")
    assert table_faults(reply) == [], reply


@pytest.mark.parametrize("message, field", form_shapes('tender_id', 'TND-9101', 'Prepare the evaluation summary of tender %s.' % 'TND-9101'))
def test_te_the_first_step_reads_the_id_in_every_shape_the_platform_sends(message, field):
    assert step(TE).find_tender_id("%s %s" % (message, field)) == 'TND-9101'
    assert run(pasted(code_files_of(TE)["1"], message, {"trigger.tender_id": field})) == 'TND-9101'


@pytest.mark.parametrize("message, fault", [("Look at the one from yesterday.", "It names none."),
                                            ("Compare TND-9101 with TND-9102.", "It names TND-9101, TND-9102.")])
def test_te_a_message_without_one_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(TE).find_tender_id(message)
    assert fault in str(stop.value)


def test_te_a_case_the_system_does_not_hold_ends_at_the_read(authority):
    """The test of tests.yaml with TND-9199: the Tool step's read fails with the system's own words and the run ends
    before any save."""
    answer = authority.get('/procurement/tenders/%s/evaluation' % 'TND-9199', headers=H)
    assert answer.status_code == 404 and 'No tender with id TND-9199' in answer.text and "nothing was saved" in answer.text


def test_te_another_case_than_the_one_asked_for_stops(authority):
    with pytest.raises(SystemExit) as stop:
        step(TE).checked_read(read(authority, '/procurement/tenders/%s/evaluation' % 'TND-9101'), 'TND-9102')
    assert "The message names TND-9102 and the" in str(stop.value) and "read is TND-9101." in str(stop.value)


def test_te_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(authority):
    s = step(TE)
    case, args, saved, _ = te_run(authority, 'TND-9101')
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = 'for the evaluation committee, the ranking as worked out, no flag'
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, changed)
    assert "does not hold the evaluation summary that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, {"applied": False, "message": "refused"})
    assert "did not say that the evaluation summary of TND-9101 was saved" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("case_id", ['TND-9101', 'TND-9102'])
def test_te_the_code_steps_as_pasted_give_what_step_py_gives(authority, as_json, case_id):
    s = step(TE)
    message = 'Prepare the evaluation summary of tender %s.' % case_id
    files = code_files_of(TE)
    found = run(pasted(files["1"], "", {"trigger.tender_id": case_id}, as_json))
    assert found == case_id
    case = read(authority, '/procurement/tenders/%s/evaluation' % case_id)
    args = json.loads(run(pasted(files["2"], message, {'get_tender_evaluation': case, 'find_the_tender': found}, as_json)))
    assert args == s.save_body(s.checked_read(case, case_id))
    saved = save(authority, '/procurement/tenders/%s/evaluation-summaries' % case_id, args, 'tender_id')
    reply = run(pasted(files["3"], message, {'get_tender_evaluation': case, 'save_evaluation_summary': saved}, as_json))
    assert reply == s.render_reply(case, saved)
