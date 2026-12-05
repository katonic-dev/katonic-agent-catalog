"""The workflow of Public Contract Notice Draft: its code steps, held to this authority at the authority's date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the system's read
gives every part of the notice draft, and code writes it.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import (FORMS, code_files_of, failures, form_shapes, one_authority, pasted, read, record_holds, run,
                                 save, step, table_faults, the_test)

PCN = "public-contract-notice-draft"
if PCN not in FORMS:
    pytest.skip("the workflow folder of Public Contract Notice Draft is not next to this copy of the authority", allow_module_level=True)

CASES = ('AWD-9401', 'AWD-9402', 'AWD-9403', 'AWD-9404')
MESSAGE = "Draft the contract notice for %s."
READ = "/procurement/awards/%s"
SAVES = "/procurement/awards/%s/drafts"


@pytest.fixture(scope="module")
def authority():
    return one_authority()


def pcn_run(client, case_id: str):
    """One run of the workflow on this authority: steps 2 to 6 of workflow/README.md."""
    s = step(PCN)
    asked = s.find_id(MESSAGE % case_id)
    case = s.checked_read(read(client, READ % asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, SAVES % asked, args, "award_id")
    return case, args, saved, s.render_reply(case, saved)


@pytest.mark.parametrize("case_id", CASES)
def test_pcn_a_run_passes_the_checks_of_its_test(authority, case_id):
    test = the_test(PCN, MESSAGE % case_id)
    before = read(authority, READ % case_id)
    case, args, saved, reply = pcn_run(authority, case_id)
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(authority, holds[0], SAVES % case_id) == []
    after = read(authority, READ % case_id)
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_pcn_each_part_is_a_row_with_the_systems_standing(authority):
    for case_id in CASES:
        case, args, saved, reply = pcn_run(authority, case_id)
        parts = case["added_by_the_authority"]["parts"]
        assert [r["standing"] for r in args["rows"]] == [p["standing"] for p in parts]
        assert all(p["sentence"].rstrip(".") in r["what_the_records_show"] for r, p in zip(args["rows"], parts))


@pytest.mark.parametrize("message, field", form_shapes("award_id", "AWD-9401", MESSAGE % "AWD-9401"))
def test_pcn_the_first_step_reads_the_id_in_every_shape_the_platform_sends(message, field):
    assert step(PCN).find_id("%s %s" % (message, field)) == "AWD-9401"
    assert run(pasted(code_files_of(PCN)["1"], message, {"trigger.award_id": field})) == "AWD-9401"


@pytest.mark.parametrize("message, fault", [("Draft the notice for the latest award.", "It names none."), ("Compare AWD-9401 with AWD-9402.", "It names AWD-9401, AWD-9402.")])
def test_pcn_a_message_without_one_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(PCN).find_id(message)
    assert fault in str(stop.value)


def test_pcn_a_case_the_system_does_not_hold_ends_at_the_read(authority):
    answer = authority.get(READ % "AWD-9499", headers=H)
    assert answer.status_code == 404 and "AWD-9499" in answer.text and "nothing was saved" in answer.text


def test_pcn_another_case_than_the_one_asked_for_stops(authority):
    with pytest.raises(SystemExit) as stop:
        step(PCN).checked_read(read(authority, READ % CASES[0]), CASES[1])
    assert "The message names %s and the" % CASES[1] in str(stop.value) and "read is %s." % CASES[0] in str(stop.value)


def test_pcn_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(authority):
    s = step(PCN)
    case, args, saved, _ = pcn_run(authority, CASES[0])
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "something else"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, changed)
    assert "does not hold the notice draft that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, {"applied": False, "message": "refused"})
    assert "did not say that the notice draft of %s was saved" % CASES[0] in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("case_id", CASES[:2])
def test_pcn_the_code_steps_as_pasted_give_what_step_py_gives(authority, as_json, case_id):
    s = step(PCN)
    files = code_files_of(PCN)
    found = run(pasted(files["1"], "", {"trigger.award_id": case_id}, as_json))
    assert found == case_id
    case = read(authority, READ % case_id)
    args = json.loads(run(pasted(files["2"], MESSAGE % case_id, {"get_contract_notice_fields": case, "find_the_award": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, case_id))
    saved = save(authority, SAVES % case_id, args, "award_id")
    reply = run(pasted(files["3"], MESSAGE % case_id, {"get_contract_notice_fields": case, "save_contract_notice_draft": saved}, as_json))
    assert reply == s.render_reply(case, saved)
