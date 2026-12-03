"""The workflow of Contract Award Recommendation: its code steps, held to this company at company date 2026-11-30.

The helpers are in procurement_workflow_steps.py. The workflow has no model step: the procurement system's read gives
every row with its standing and sentence, and code writes the award paper.
"""
import copy
import json

import pytest

from procurement_workflow_steps import (code_files_of, failures, one_message_tests, pasted, read, record_holds, refused,
                                        run, save, shapes, skip_unless, step, stopped, the_test)

AW = "contract-award-recommendation"
skip_unless(AW)

P = "/procurement/award-recommendations/%s"
LIST = "/procurement/award-recommendations/%s/papers"
RIGHT = ("TEV-9201", "TEV-9202", "TEV-9203", "TEV-9204")
MESSAGE = "Draft the award paper for evaluation %s."


def aw_run(client, message: str):
    """One run of the workflow on this company: steps 2 to 6 of workflow/README.md."""
    s = step(AW)
    asked = s.find_evaluation_id(message)
    case = s.checked_read(read(client, P % asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, LIST % asked, args, ("evaluation_id",))
    return case, args, saved, s.render_reply(case, saved)


@pytest.mark.parametrize("ident", RIGHT)
def test_aw_a_run_passes_the_checks_of_its_test(client, ident):
    message = MESSAGE % ident
    test = the_test(AW, message)
    case, args, saved, reply = aw_run(client, message)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], LIST % ident) == []
    assert all(r["bidder"] and not r["bidder"].startswith("-") for r in args["rows"])
    assert "_" not in reply, "a field name in the reply"


def test_aw_every_test_a_workflow_can_run_is_run_here():
    sent = {t["input"] for t in one_message_tests(AW)}
    assert sent == {MESSAGE % i for i in RIGHT + ("TEV-9299",)}


def test_aw_an_id_the_system_does_not_hold_ends_at_the_read(client):
    status, said = refused(client, P % "TEV-9299")
    assert status == 404 and "TEV-9299" in said
    assert failures(said, the_test(AW, MESSAGE % "TEV-9299")["checks"]) == []


@pytest.mark.parametrize("message", shapes("evaluation_id", "TEV-9201", MESSAGE % "TEV-9201"))
def test_aw_the_first_step_reads_every_shape_of_the_input(message):
    assert step(AW).find_evaluation_id(message) == "TEV-9201"


@pytest.mark.parametrize("message, fault", [("Draft the award paper for the cartons.", "It names none."),
                                            ("Compare TEV-9201 with TEV-9202.", "It names TEV-9201, TEV-9202.")])
def test_aw_a_message_without_one_id_stops_first(message, fault):
    assert fault in stopped(step(AW).find_evaluation_id, message)


@pytest.mark.parametrize("change, fault", [
    (lambda c: c.update(id="TEV-9202"), "The message names TEV-9201 and the evaluation that was read is TEV-9202."),
    (lambda c: c["added_by_the_company"].pop("approver_sentence"), "lacks approver_sentence"),
    (lambda c: c["added_by_the_company"]["rule_measures"][0].update(standing="fine"), "not one for each bidder in rank order"),
    (lambda c: c["added_by_the_company"].update(proposal_the_rules_give="for the approver, a control point first"), "and its rows give"),
    (lambda c: c["added_by_the_company"]["rule_measures"].pop(1), "not one for each bidder in rank order"),
    (lambda c: c["added_by_the_company"]["rule_measures"].reverse(), "not one for each bidder in rank order"),
    (lambda c: c["added_by_the_company"]["rule_measures"][1].update(standing="recommended"), "and its rows mark VEN-507, VEN-565 recommended"),
    (lambda c: c["added_by_the_company"].update(recommended_vendor_id="VEN-565"), "recommends VEN-565"),
])
def test_aw_a_read_that_does_not_hang_together_stops_before_the_save(client, change, fault):
    case = copy.deepcopy(read(client, P % "TEV-9201"))
    change(case)
    said = stopped(step(AW).checked_read, case, "TEV-9201")
    assert fault in said and said.endswith(step(AW).NOTHING)
    assert read(client, LIST % "TEV-9201")["items"] == []


def test_aw_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(AW)
    case, args, saved, _ = aw_run(client, MESSAGE % "TEV-9203")
    changed = copy.deepcopy(saved)
    changed["draft"]["proposal"] = "for the approver, award to the highest-ranked bidder"
    assert "does not hold the paper that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the award paper of TEV-9203 was saved" in stopped(s.render_reply, case, {"applied": False})


def test_aw_code_cannot_tell_a_wrong_read_from_a_right_one(client):
    """The limit of the form, held here on purpose. A read that calls TEV-9202's failed bidder recommended, with the
    recommendation and the proposal changed to match, hangs together, so it passes. SCENARIOS.md says it failed."""
    s = step(AW)
    wrong = copy.deepcopy(read(client, P % "TEV-9202"))
    rows = wrong["added_by_the_company"]["rule_measures"]
    rows[0]["standing"], rows[1]["standing"] = "recommended", "ranked"
    wrong["added_by_the_company"].update(recommended_vendor_id="VEN-567", proposal_the_rules_give="for the approver, award to the highest-ranked bidder")
    assert s.save_body(s.checked_read(wrong, "TEV-9202"))["proposal"] == "for the approver, award to the highest-ranked bidder"


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("ident", ["TEV-9201", "TEV-9203"])
def test_aw_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, ident):
    s = step(AW)
    message = MESSAGE % ident
    files = code_files_of(AW)
    assert run(pasted(files["1"], "", {"trigger.evaluation_id": ident}, as_json)) == ident
    found = run(pasted(files["1"], message, {"trigger.evaluation_id": ident}, as_json))
    assert found == ident
    case = read(client, P % ident)
    args = json.loads(run(pasted(files["2"], message, {"get_award_recommendation": case, "find_the_evaluation": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, ident))
    saved = save(client, LIST % ident, args, ("evaluation_id",))
    reply = run(pasted(files["3"], message, {"get_award_recommendation": case, "save_award_paper": saved}, as_json))
    assert reply == s.render_reply(case, saved)
