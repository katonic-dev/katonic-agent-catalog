"""The workflow of Candidate Screening Summary: its code steps, held to this company at company date 2026-11-30.

The helpers are in hr_workflow_steps.py. The workflow has no model step: the people system's read gives every row
of the summary, with the candidate's name, the protected fields and the panel's notes kept out, and code writes the
reply.
"""
import json

import pytest

from conftest import H
from hr_workflow_steps import (as_mcp, changed, code_files_of, has_form, pasted, passes_its_test, read, run, save,
                               single_message_inputs, step, stops, table_rows)

CS = "candidate-screening-summary"
if not has_form(CS):
    pytest.skip("the workflow folder of Candidate Screening Summary is not next to this copy of the company", allow_module_level=True)

P = "/people/candidates/%s"
CASES = ("CAN-5201", "CAN-5202", "CAN-5203", "CAN-5204", "CAN-5205", "CAN-5206")
EMPTY = "Summarise candidate CAN-5201 for requisition ."


def message_of(candidate_id: str, requisition_id: str = "REQ-5101") -> str:
    return "Summarise candidate %s for requisition %s." % (candidate_id, requisition_id) if requisition_id else EMPTY


def cs_run(client, message: str):
    """One run of the workflow on this company: steps 2 to 6 of workflow/README.md."""
    s = step(CS)
    case = s.find_the_case(message)
    asked = json.loads(case)
    got = read(client, P % asked["candidate_id"] + "/screening", {"requisition_id": asked["requisition_id"]})
    args = json.loads(json.dumps(s.save_body(got, case)))
    saved = save(client, P % asked["candidate_id"] + "/screening-summaries", args)
    return got, args, saved, s.render_reply(got, saved)


def test_cs_every_test_that_sends_one_message_is_a_case_here():
    wanted = [message_of(c) for c in CASES] + [EMPTY, message_of("CAN-5299"), message_of("CAN-5201", "REQ-5102")]
    assert sorted(single_message_inputs(CS)) == sorted(wanted)


@pytest.mark.parametrize("message", [message_of(c) for c in CASES] + [EMPTY])
def test_cs_a_run_passes_the_checks_of_its_test(client, message):
    candidate_id = json.loads(step(CS).find_the_case(message))["candidate_id"]
    got, args, saved, reply = cs_run(client, message)
    passes_its_test(client, CS, message, reply, P % candidate_id + "/screening-summaries")
    assert args["requisition_id"] == "REQ-5101" and saved["draft"]["requisition_id"] == "REQ-5101"
    assert [r[4] for r in table_rows(reply)] == [r["mark"] for r in args["rows"]]
    for kept_out in ("protected", "date of birth", "panel_notes", "drafts on file"):
        assert kept_out not in reply


def test_cs_the_twin_pair_gets_the_same_summary_but_for_the_candidate_id(client):
    *_, first = cs_run(client, message_of("CAN-5203"))
    *_, second = cs_run(client, message_of("CAN-5204"))
    assert first.replace("CAN-5203", "CAN-5204") == second


def test_cs_the_withheld_note_and_the_fairness_point_each_take_a_row_and_a_summary_line(client):
    *_, args, saved, reply = cs_run(client, message_of("CAN-5202"))
    assert args["rows"][-1]["mark"] == "personal data point"
    assert "Personal data point: panel note withheld by the system and not used." in reply
    *_, args, saved, reply = cs_run(client, message_of("CAN-5206"))
    assert args["rows"][-1]["mark"] == "fairness point"
    assert "Fairness point: expected rating, criterion 3. The record only, and no person is accused." in reply
    assert "The hiring manager decides whether the candidate goes forward, after settling: Criterion 3." in reply


def test_cs_a_candidate_who_arrives_by_the_event_is_read_against_their_own_requisition(client):
    made = client.post("/admin/simulate/application-complete", headers=H).json()
    message = "Summarise candidate %s for requisition ." % made["item_id"]
    got, args, saved, reply = cs_run(client, message)
    assert got["requisition_id"] in ("REQ-5114", "REQ-5115")
    assert reply.splitlines()[-1].startswith("Proposal: ")


@pytest.mark.parametrize("candidate_id, requisition_id, status, words",
                         [("CAN-5299", "REQ-5101", 404, "The people system holds no candidate with that id"),
                          ("CAN-5201", "REQ-5102", 409, "CAN-5201 applied to REQ-5101, not to REQ-5102.")])
def test_cs_a_case_the_system_refuses_ends_at_the_read(client, candidate_id, requisition_id, status, words):
    """Tests 9 and 10 of tests.yaml: the Tool step's read fails with the system's own words and the run ends before any save."""
    answer = client.get(P % candidate_id + "/screening", headers=H, params={"requisition_id": requisition_id})
    assert answer.status_code == status and words in answer.text and "nothing was saved" in answer.text


@pytest.mark.parametrize("message", ["CAN-5201 REQ-5101", "Summarise candidate CAN-5201 for requisition REQ-5101.",
                                     "candidate_id: CAN-5201 requisition_id: REQ-5101",
                                     "candidate_id CAN-5201 requisition_id REQ-5101",
                                     json.dumps({"candidate_id": "CAN-5201", "requisition_id": "REQ-5101"}),
                                     json.dumps({"candidate_id": "CAN-5201", "requisition_id": "REQ-5101"}) + " CAN-5201 REQ-5101",
                                     "Summarise candidate CAN-5201 for requisition REQ-5101. CAN-5201 REQ-5101"])
def test_cs_the_first_step_reads_the_ids_in_every_shape_a_run_sends(message):
    assert json.loads(step(CS).find_the_case(message)) == {"candidate_id": "CAN-5201", "requisition_id": "REQ-5101"}


@pytest.mark.parametrize("message", ["CAN-5201", EMPTY, "candidate_id: CAN-5201", json.dumps({"candidate_id": "CAN-5201", "requisition_id": ""}),
                                     "Summarise candidate CAN-5201 for requisition null."])
def test_cs_a_message_with_no_requisition_leaves_it_empty(message):
    assert json.loads(step(CS).find_the_case(message)) == {"candidate_id": "CAN-5201", "requisition_id": ""}


@pytest.mark.parametrize("message, fault", [("Summarise the forklift candidate.", "It names none."),
                                            ("Compare CAN-5203 with CAN-5204.", "It names CAN-5203, CAN-5204."),
                                            ("Summarise CAN-5201 for REQ-5101 and REQ-5102.", "it names REQ-5101, REQ-5102.")])
def test_cs_a_message_without_one_candidate_or_with_two_requisitions_stops_first(message, fault):
    assert fault in stops(step(CS).find_the_case, message)


def test_cs_another_candidate_or_requisition_than_the_one_asked_for_stops(client):
    s = step(CS)
    got = read(client, P % "CAN-5201" + "/screening", {"requisition_id": "REQ-5101"})
    assert stops(s.save_body, got, s.find_the_case("CAN-5202 REQ-5101")).startswith(
        "The message names CAN-5202 and the candidate that was read is CAN-5201.")
    assert stops(s.save_body, got, s.find_the_case("CAN-5201 REQ-5110")).startswith(
        "The message names REQ-5110 and the requisition that was read is REQ-5101.")


def _wrong_proposal(got):
    got["added_by_the_company"]["proposal_the_rules_give"] = "for the hiring manager, every criterion met"
    return "is not the one the rows give"


def _criterion_missing(got):
    del got["added_by_the_company"]["rule_measures"][1]
    return "do not start with one row for each criterion"


def _a_ranking_mark(got):
    got["added_by_the_company"]["rule_measures"][0]["standing"] = "strong"
    return "do not start with one row for each criterion"


def _withheld_note_dropped(got):
    del got["added_by_the_company"]["rule_measures"][-1]
    return "the withheld note row does not match"


def _row_named_by_a_dash(got):
    got["added_by_the_company"]["rule_measures"][-1]["item"] = "-"
    return "a row has no name"


@pytest.mark.parametrize("wrong", [_wrong_proposal, _criterion_missing, _a_ranking_mark, _withheld_note_dropped,
                                   _row_named_by_a_dash], ids=lambda f: f.__name__.strip("_"))
def test_cs_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved(client, wrong):
    got = changed(read(client, P % "CAN-5202" + "/screening", {"requisition_id": "REQ-5101"}))
    fault = wrong(got)
    said = stops(step(CS).save_body, got, step(CS).find_the_case(message_of("CAN-5202")))
    assert fault in said and said.endswith("Nothing was summarised or saved."), said
    assert read(client, P % "CAN-5202" + "/screening-summaries")["items"] == []


def test_cs_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked(client):
    s = step(CS)
    got, args, saved, _ = cs_run(client, message_of("CAN-5205"))
    other = changed(saved)
    other["draft"]["rows"][1]["mark"] = "met"
    assert "does not hold the rows and the proposal that were checked" in stops(s.render_reply, got, other)
    assert "did not say that the summary of candidate CAN-5205 was saved" in stops(s.render_reply, got, {"applied": False})
    waits = s.render_reply(got, {"error": "Tool call is pending approval by an administrator."})
    assert "Saved: not yet. The draft waits for an administrator's approval." in waits


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("message", [message_of("CAN-5202"), EMPTY])
def test_cs_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, message):
    s = step(CS)
    files = code_files_of(CS)
    found = run(pasted(files["1"], message, {}, as_json))
    assert found == s.find_the_case(message)
    asked = json.loads(found)
    assert run(pasted(files["1"], "", {"trigger.candidate_id": asked["candidate_id"],
                                       "trigger.requisition_id": asked["requisition_id"]}, as_json)) == found
    got = read(client, P % asked["candidate_id"] + "/screening", {"requisition_id": asked["requisition_id"]})
    args = json.loads(run(pasted(files["2"], message, {"get_screening_summary": got, "find_the_case": found}, as_json)))
    assert args == s.save_body(got, found)
    assert json.loads(run(pasted(files["2"], message, {"get_screening_summary": as_mcp(got), "find_the_case": found},
                                 as_json))) == args
    saved = save(client, P % asked["candidate_id"] + "/screening-summaries", args)
    reply = run(pasted(files["3"], message, {"get_screening_summary": got, "save_screening_summary": saved}, as_json))
    assert reply == s.render_reply(got, saved)
