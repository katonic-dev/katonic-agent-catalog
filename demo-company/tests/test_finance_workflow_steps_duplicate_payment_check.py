"""The workflow of Duplicate Payment Check: its code steps, held to this company at company date 2026-11-30.

The helpers are in finance_workflow_steps.py. The workflow has no model step: the system's read gives every row with its
standing and sentence, and code writes the draft.
"""
import copy
import json

import pytest

from finance_workflow_steps import (code_files_of, failures, one_message_tests, pasted, read, record_holds, refused, run,
                                    save, shapes, skip_unless, step, stopped, the_test)

DP = "duplicate-payment-check"
skip_unless(DP)

P = "/payables/payment-items/%s"
RIGHT = ("PYI-6301", "PYI-6311", "PYI-6321", "PYI-6331", "PYI-6341")
MESSAGE = "Check invoice %s for duplicate payments."


def dp_run(client, message: str):
    """One run of the workflow on this company: steps 2 to 6 of workflow/README.md."""
    s = step(DP)
    asked = s.find_item_id(message)
    case = s.checked_read(read(client, P % asked + "/duplicate-check"), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, P % asked + "/duplicate-checks", args, ("item_id",))
    return case, args, saved, s.render_reply(case, saved)


@pytest.mark.parametrize("ident", RIGHT)
def test_dp_a_run_passes_the_checks_of_its_test(client, ident):
    message = MESSAGE % ident
    test = the_test(DP, message)
    before = read(client, P % ident + "/duplicate-check")
    case, args, saved, reply = dp_run(client, message)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], P % ident + "/duplicate-checks") == []
    after = read(client, P % ident + "/duplicate-check")
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    assert all(list(r.values())[0] and not list(r.values())[0].startswith("-") for r in args["rows"])


def test_dp_every_test_a_workflow_can_run_is_run_here():
    sent = {t["input"] for t in one_message_tests(DP)}
    assert sent == {MESSAGE % i for i in RIGHT + ("PYI-6399",)}


def test_dp_an_id_the_system_does_not_hold_ends_at_the_read(client):
    """The Tool step's read fails with the system's own words, and the run ends before any save."""
    status, said = refused(client, P % "PYI-6399" + "/duplicate-check")
    assert status == 404 and "PYI-6399" in said
    assert failures(said, the_test(DP, MESSAGE % "PYI-6399")["checks"]) == []


@pytest.mark.parametrize("message", shapes("item_id", "PYI-6311", MESSAGE % "PYI-6311"))
def test_dp_the_first_step_reads_every_shape_of_the_input(message):
    assert step(DP).find_item_id(message) == "PYI-6311"


@pytest.mark.parametrize("message, fault", [("Check the one from last week.", "It names none."),
                                            ("Compare PYI-6311 with PYI-6331.", "It names PYI-6311, PYI-6331.")])
def test_dp_a_message_without_one_id_stops_first(message, fault):
    assert fault in stopped(step(DP).find_item_id, message)


@pytest.mark.parametrize("change, fault", [
    (lambda c: c.update(id="PYI-6331"), "The message names PYI-6311 and the record that was read is PYI-6331."),
    (lambda c: c["added_by_the_company"].pop("rule_measures"), "lacks rule_measures"),
    (lambda c: c["added_by_the_company"]["rule_measures"][0].update(standing="fine"), "without a standing in the system's words"),
    (lambda c: c["added_by_the_company"].update(proposal_the_rules_give="something else"), "and its rows give"),
])
def test_dp_a_read_that_does_not_hang_together_stops_before_the_save(client, change, fault):
    case = copy.deepcopy(read(client, P % "PYI-6311" + "/duplicate-check"))
    change(case)
    assert fault in stopped(step(DP).checked_read, case, "PYI-6311")


def test_dp_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(DP)
    case, args, saved, _ = dp_run(client, MESSAGE % "PYI-6311")
    changed = copy.deepcopy(saved)
    changed["draft"]["rows"] = changed["draft"]["rows"][:-1]
    assert "does not hold the" in stopped(s.render_reply, case, changed)
    assert "was saved. No reply was written." in stopped(s.render_reply, case, {"applied": False, "message": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("ident", ["PYI-6311", "PYI-6331"])
def test_dp_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, ident):
    s = step(DP)
    message = MESSAGE % ident
    files = code_files_of(DP)
    assert run(pasted(files["1"], "", {"trigger.item_id": ident}, as_json)) == ident
    found = run(pasted(files["1"], message, {"trigger.item_id": ident}, as_json))
    assert found == ident
    case = read(client, P % ident + "/duplicate-check")
    args = json.loads(run(pasted(files["2"], message, {"get_duplicate_payment_check": case, "find_the_item": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, ident))
    saved = save(client, P % ident + "/duplicate-checks", args, ("item_id",))
    reply = run(pasted(files["3"], message, {"get_duplicate_payment_check": case, "save_duplicate_payment_check": saved}, as_json))
    assert reply == s.render_reply(case, saved)
