"""The workflow of Goods Receipt Discrepancy Review: its code steps, held to this company at company date 2026-11-30.

The helpers are in procurement_workflow_steps.py. The workflow has no model step: the procurement system's read gives
every row with its standing and sentence, and code writes the review.
"""
import copy
import json

import pytest

from procurement_workflow_steps import (code_files_of, failures, one_message_tests, pasted, read, record_holds, refused,
                                        run, save, shapes, skip_unless, step, stopped, the_test)

GR = "goods-receipt-discrepancy-review"
skip_unless(GR)

P = "/procurement/receipt-discrepancy-reviews/%s"
RIGHT = ("GRN-8901", "GRN-8902", "GRN-8903", "GRN-8904", "GRN-8905")
MESSAGE = "Review goods receipt %s against its order."


def gr_run(client, message: str):
    """One run of the workflow on this company: steps 2 to 6 of workflow/README.md."""
    s = step(GR)
    asked = s.find_receipt_id(message)
    case = s.checked_read(read(client, P % asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, P % asked + "/reviews", args, ("receipt_id",))
    return case, args, saved, s.render_reply(case, saved)


@pytest.mark.parametrize("ident", RIGHT)
def test_gr_a_run_passes_the_checks_of_its_test(client, ident):
    message = MESSAGE % ident
    test = the_test(GR, message)
    before = read(client, P % ident)
    case, args, saved, reply = gr_run(client, message)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], P % ident + "/reviews") == []
    after = read(client, P % ident)
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    assert all(r["order_line"] and not r["order_line"].startswith("-") for r in args["rows"])
    assert "_" not in reply, "a field name in the reply"


def test_gr_every_test_a_workflow_can_run_is_run_here():
    sent = {t["input"] for t in one_message_tests(GR)}
    assert sent == {MESSAGE % i for i in RIGHT + ("GRN-8999",)}


def test_gr_an_id_the_system_does_not_hold_ends_at_the_read(client):
    """The Tool step's read fails with the system's own words, and the run ends before any save."""
    status, said = refused(client, P % "GRN-8999")
    assert status == 404 and "GRN-8999" in said
    assert failures(said, the_test(GR, MESSAGE % "GRN-8999")["checks"]) == []


@pytest.mark.parametrize("message", shapes("receipt_id", "GRN-8901", MESSAGE % "GRN-8901"))
def test_gr_the_first_step_reads_every_shape_of_the_input(message):
    assert step(GR).find_receipt_id(message) == "GRN-8901"


@pytest.mark.parametrize("message, fault", [("Review the receipt from Harrowgate.", "It names none."),
                                            ("Compare GRN-8901 with GRN-8902.", "It names GRN-8901, GRN-8902.")])
def test_gr_a_message_without_one_id_stops_first(message, fault):
    assert fault in stopped(step(GR).find_receipt_id, message)


@pytest.mark.parametrize("change, fault", [
    (lambda c: c.update(id="GRN-8902"), "The message names GRN-8901 and the receipt that was read is GRN-8902."),
    (lambda c: c["added_by_the_company"].pop("rule_measures"), "lacks rule_measures"),
    (lambda c: c["added_by_the_company"]["rule_measures"][0].update(standing="fine"), "without a standing in the system's words"),
    (lambda c: c["added_by_the_company"].update(proposal_the_rules_give="for the buyer, the receipt cannot tell"), "and its rows give"),
    (lambda c: c["added_by_the_company"]["rule_measures"].pop(1), "which are not one for each line of PO-7146"),
    (lambda c: c["added_by_the_company"]["rule_measures"].reverse(), "which are not one for each line of PO-7146"),
])
def test_gr_a_read_that_does_not_hang_together_stops_before_the_save(client, change, fault):
    case = copy.deepcopy(read(client, P % "GRN-8901"))
    change(case)
    said = stopped(step(GR).checked_read, case, "GRN-8901")
    assert fault in said and said.endswith(step(GR).NOTHING)
    assert read(client, P % "GRN-8901" + "/reviews")["items"] == []


def test_gr_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(GR)
    case, args, saved, _ = gr_run(client, MESSAGE % "GRN-8902")
    changed = copy.deepcopy(saved)
    changed["draft"]["rows"] = changed["draft"]["rows"][:-1]
    assert "does not hold the review that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the review of GRN-8902 was saved" in stopped(s.render_reply, case, {"applied": False, "message": "refused"})


def test_gr_code_cannot_tell_a_wrong_read_from_a_right_one(client):
    """The limit of the form, held here on purpose. A read that calls GRN-8902's short line matched, with the proposal
    changed to match, hangs together, so it passes. SCENARIOS.md says the line is 1 short."""
    s = step(GR)
    wrong = copy.deepcopy(read(client, P % "GRN-8902"))
    for m in wrong["added_by_the_company"]["rule_measures"]:
        m["standing"] = "matched"
    wrong["added_by_the_company"]["proposal_the_rules_give"] = "for the buyer, the receipt matches the order"
    assert s.save_body(s.checked_read(wrong, "GRN-8902"))["proposal"] == "for the buyer, the receipt matches the order"


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("ident", ["GRN-8901", "GRN-8904"])
def test_gr_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, ident):
    s = step(GR)
    message = MESSAGE % ident
    files = code_files_of(GR)
    assert run(pasted(files["1"], "", {"trigger.receipt_id": ident}, as_json)) == ident
    found = run(pasted(files["1"], message, {"trigger.receipt_id": ident}, as_json))
    assert found == ident
    case = read(client, P % ident)
    args = json.loads(run(pasted(files["2"], message, {"get_receipt_discrepancy_review": case, "find_the_receipt": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, ident))
    saved = save(client, P % ident + "/reviews", args, ("receipt_id",))
    reply = run(pasted(files["3"], message, {"get_receipt_discrepancy_review": case, "save_receipt_discrepancy_review": saved}, as_json))
    assert reply == s.render_reply(case, saved)
