"""The workflow of Probation Review Preparation: its code steps, held to this company at company date 2026-11-30.

The helpers are in hr_workflow_steps.py. The workflow has no model step: the people system's read gives every row of
the check with its proposed action, and code writes the reply. A run whose message names no case, as the clock's does,
checks the first case the list of cases due gives.
"""
import json

import pytest

from hr_workflow_steps import (as_mcp, changed, code_files_of, has_form, pasted, passes_its_test, read, run, save,
                               shapes_of, single_message_inputs, step, stops, table_rows)

PR = "probation-review-preparation"
if not has_form(PR):
    pytest.skip("the workflow folder of Probation Review Preparation is not next to this copy of the company", allow_module_level=True)

P = "/people/probation-reviews/%s"
CASES = ("PRB-5701", "PRB-5702", "PRB-5703", "PRB-5704", "PRB-5705")
EMPTY = "Prepare probation review ."


def pr_run(client, message: str):
    """One run of the workflow on this company: steps 2 to 8 of workflow/README.md."""
    s = step(PR)
    named = s.find_review_id(message)
    due = read(client, "/people/probation-reviews", {"on_date": ""})
    case = s.choose_review(named, due)
    got = read(client, P % case + "/prep")
    args = json.loads(json.dumps(s.save_body(got, case, due, named)))
    saved = save(client, P % case + "/preps", args)
    return case, got, args, saved, s.render_reply(got, saved, due, named)


def outcome_of(client, review_id: str) -> list:
    got = read(client, P % review_id + "/prep")
    return [got["outcome"], got["extension"], got["meeting"]]


def test_pr_every_test_that_sends_one_message_is_a_case_here():
    wanted = ["Prepare probation review %s." % c for c in CASES + ("PRB-5799",)] + [EMPTY]
    assert sorted(single_message_inputs(PR)) == sorted(wanted)


@pytest.mark.parametrize("message", ["Prepare probation review %s." % c for c in CASES] + [EMPTY])
def test_pr_a_run_passes_the_checks_of_its_test(client, message):
    s = step(PR)
    named = s.find_review_id(message) or "PRB-5703"
    before = outcome_of(client, named)
    case, got, args, saved, reply = pr_run(client, message)
    assert case == named
    passes_its_test(client, PR, message, reply, P % case + "/preps")
    assert outcome_of(client, case) == before
    assert [r[4] for r in table_rows(reply)] == [r["mark"] for r in args["rows"]]


def test_pr_a_run_with_no_case_names_the_list_and_the_cases_not_checked(client):
    *_, reply = pr_run(client, EMPTY)
    assert "The first review it lists, PRB-5703, is prepared; not prepared in this run: PRB-5701, PRB-5705, PRB-5702." in reply
    *_, named = pr_run(client, "Prepare probation review PRB-5703.")
    assert "not prepared in this run" not in named


def test_pr_the_summary_gives_the_review_and_each_point(client):
    *_, args, saved, reply = pr_run(client, "Prepare probation review PRB-5702.")
    assert args["rows"][-1]["mark"] == "fairness point"
    assert "Fairness point: Check-in of 14 Oct 2026" in reply
    assert "The record only; every rating stands as recorded." in reply
    *_, reply = pr_run(client, "Prepare probation review PRB-5703.")
    assert " by the register; " in reply.splitlines()[1]


def test_pr_an_empty_list_ends_the_run_with_the_systems_sentence(client):
    due = read(client, "/people/probation-reviews", {"on_date": "2027-06-01"})
    assert due["items"] == []
    said = stops(step(PR).choose_review, "", due)
    assert said == "%s Nothing was prepared or saved." % due["sentence"]


def test_pr_a_case_the_system_does_not_hold_ends_at_the_read(client):
    """Test 8 of tests.yaml: the Tool step's read fails with the system's own words and the run ends before any save."""
    answer = client.get(P % "PRB-5799" + "/prep", headers={"X-API-Key": "test-key-123"})
    assert answer.status_code == 404
    assert "PRB-5799" in answer.text and "PRB-5799" in answer.text


@pytest.mark.parametrize("message", shapes_of("review_id", "PRB-5701", "Prepare probation review PRB-5701."))
def test_pr_the_first_step_reads_the_id_in_every_shape_a_run_sends(message):
    assert step(PR).find_review_id(message) == "PRB-5701"


@pytest.mark.parametrize("message", [EMPTY, "", "review_id:", json.dumps({"review_id": ""}), "Prepare probation review null.",
                                     "Run today's probation preparation."])
def test_pr_a_message_that_names_no_case_asks_for_the_first_case_due(message):
    assert step(PR).find_review_id(message) == ""


def test_pr_a_message_with_two_cases_stops_first():
    assert "it names PRB-5701, PRB-5702." in stops(step(PR).find_review_id, "Check PRB-5701 and PRB-5702.")


def test_pr_another_case_than_the_one_chosen_stops(client):
    said = stops(step(PR).save_body, read(client, P % "PRB-5701" + "/prep"), "PRB-5702")
    assert said.startswith("The review to prepare is PRB-5702 and the review that was read is PRB-5701.")


def _wrong_proposal(got):
    got["added_by_the_company"]["proposal_the_rules_give"] = "for the line manager, ready for the review"
    return "is not the one the rows give"


def _an_overall_rating(got):
    got["added_by_the_company"]["rule_measures"][2]["standing"] = "partly met overall"
    return 'has the standing "partly met overall"'


def _rule_missing(got):
    del got["added_by_the_company"]["rule_measures"][3]
    return "do not start with PB-1"


def _fairness_point_that_weighs(got):
    got["added_by_the_company"]["rule_measures"][-1]["sentence"] = "The check-in of 14 Oct 2026 should be rated met."
    return "does not say that the rating stands as recorded"


def _withheld_note_without_a_note(got):
    got["added_by_the_company"]["rule_measures"].append(
        {"item": "Note on the review", "rule": "PB-6", "standing": "personal data point", "sentence": "1 note withheld."})
    return "the withheld note row does not match"


@pytest.mark.parametrize("wrong", [_wrong_proposal, _an_overall_rating, _rule_missing, _fairness_point_that_weighs, _withheld_note_without_a_note],
                         ids=lambda f: f.__name__.strip("_"))
def test_pr_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved(client, wrong):
    got = changed(read(client, P % "PRB-5702" + "/prep"))
    fault = wrong(got)
    said = stops(step(PR).save_body, got, "PRB-5702")
    assert fault in said and said.endswith("Nothing was prepared or saved."), said
    assert read(client, P % "PRB-5702" + "/preps")["items"] == []


def test_pr_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked(client):
    s = step(PR)
    case, got, args, saved, _ = pr_run(client, "Prepare probation review PRB-5704.")
    other = changed(saved)
    other["draft"]["proposal"] = "for the line manager, ready for the review"
    assert "does not hold the rows and the proposal that were checked" in stops(s.render_reply, got, other)
    assert "did not say that the preparation of review PRB-5704 was saved" in stops(s.render_reply, got, {"applied": False})
    assert "Saved: not yet." in s.render_reply(got, {"error": "awaiting approval by an administrator"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("message", ["Prepare probation review PRB-5701.", EMPTY])
def test_pr_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, message):
    s = step(PR)
    files = code_files_of(PR)
    named = run(pasted(files["1"], message, {}, as_json))
    assert named == s.find_review_id(message)
    assert run(pasted(files["1"], "", {"trigger.review_id": named}, as_json)) == named
    due = read(client, "/people/probation-reviews", {"on_date": ""})
    case = run(pasted(files["2"], message, {"list_probation_reviews_due": as_mcp(due), "find_the_review": named}, as_json))
    assert case == s.choose_review(named, due)
    got = read(client, P % case + "/prep")
    values = {"get_probation_review_prep": got, "list_probation_reviews_due": due, "find_the_review": named, "choose_the_review": case}
    args = json.loads(run(pasted(files["3"], message, values, as_json)))
    assert args == s.save_body(got, case, due, named)
    saved = save(client, P % case + "/preps", args)
    reply = run(pasted(files["4"], message, dict(values, save_probation_review_prep=saved), as_json))
    assert reply == s.render_reply(got, saved, due, named)
