"""The workflow of Councillor Interest Agenda Check: its code steps, held to this authority at the authority's date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the system's read
gives every part of the check draft, and code writes it.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import (FORMS, code_files_of, failures, form_shapes, one_authority, pasted, read, record_holds, run,
                                 save, step, table_faults, the_test)

CIA = "councillor-interest-agenda-check"
if CIA not in FORMS:
    pytest.skip("the workflow folder of Councillor Interest Agenda Check is not next to this copy of the authority", allow_module_level=True)

CASES = ('AGD-4701', 'AGD-4702', 'AGD-4703', 'AGD-4704')
MESSAGE = "Check the agenda %s against the register of interests."
READ = "/council/agendas/%s"
SAVES = "/council/agendas/%s/drafts"


@pytest.fixture(scope="module")
def authority():
    return one_authority()


def cia_run(client, case_id: str):
    """One run of the workflow on this authority: steps 2 to 6 of workflow/README.md."""
    s = step(CIA)
    asked = s.find_id(MESSAGE % case_id)
    case = s.checked_read(read(client, READ % asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, SAVES % asked, args, "agenda_id")
    return case, args, saved, s.render_reply(case, saved)


@pytest.mark.parametrize("case_id", CASES)
def test_cia_a_run_passes_the_checks_of_its_test(authority, case_id):
    test = the_test(CIA, MESSAGE % case_id)
    before = read(authority, READ % case_id)
    case, args, saved, reply = cia_run(authority, case_id)
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(authority, holds[0], SAVES % case_id) == []
    after = read(authority, READ % case_id)
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_cia_each_part_is_a_row_with_the_systems_standing(authority):
    for case_id in CASES:
        case, args, saved, reply = cia_run(authority, case_id)
        parts = case["added_by_the_authority"]["parts"]
        assert [r["standing"] for r in args["rows"]] == [p["standing"] for p in parts]
        assert all(p["sentence"].rstrip(".") in r["what_the_records_show"] for r, p in zip(args["rows"], parts))


@pytest.mark.parametrize("message, field", form_shapes("agenda_id", "AGD-4701", MESSAGE % "AGD-4701"))
def test_cia_the_first_step_reads_the_id_in_every_shape_the_platform_sends(message, field):
    assert step(CIA).find_id("%s %s" % (message, field)) == "AGD-4701"
    assert run(pasted(code_files_of(CIA)["1"], message, {"trigger.agenda_id": field})) == "AGD-4701"


@pytest.mark.parametrize("message, fault", [("Check the next agenda against the register.", "It names none."), ("Compare AGD-4701 with AGD-4702.", "It names AGD-4701, AGD-4702.")])
def test_cia_a_message_without_one_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(CIA).find_id(message)
    assert fault in str(stop.value)


def test_cia_a_case_the_system_does_not_hold_ends_at_the_read(authority):
    answer = authority.get(READ % "AGD-4799", headers=H)
    assert answer.status_code == 404 and "AGD-4799" in answer.text and "nothing was saved" in answer.text


def test_cia_another_case_than_the_one_asked_for_stops(authority):
    with pytest.raises(SystemExit) as stop:
        step(CIA).checked_read(read(authority, READ % CASES[0]), CASES[1])
    assert "The message names %s and the" % CASES[1] in str(stop.value) and "read is %s." % CASES[0] in str(stop.value)


def test_cia_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(authority):
    s = step(CIA)
    case, args, saved, _ = cia_run(authority, CASES[0])
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "something else"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, changed)
    assert "does not hold the check draft that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, {"applied": False, "message": "refused"})
    assert "did not say that the check draft of %s was saved" % CASES[0] in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("case_id", CASES[:2])
def test_cia_the_code_steps_as_pasted_give_what_step_py_gives(authority, as_json, case_id):
    s = step(CIA)
    files = code_files_of(CIA)
    found = run(pasted(files["1"], "", {"trigger.agenda_id": case_id}, as_json))
    assert found == case_id
    case = read(authority, READ % case_id)
    args = json.loads(run(pasted(files["2"], MESSAGE % case_id, {"get_agenda_interest_check": case, "find_the_agenda": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, case_id))
    saved = save(authority, SAVES % case_id, args, "agenda_id")
    reply = run(pasted(files["3"], MESSAGE % case_id, {"get_agenda_interest_check": case, "save_agenda_interest_check": saved}, as_json))
    assert reply == s.render_reply(case, saved)
