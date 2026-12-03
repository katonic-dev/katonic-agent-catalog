"""The workflow of Vendor Bank Change Check: its code steps, held to this company at company date 2026-11-30.

The helpers are in finance_workflow_steps.py. The workflow has no model step: the payables system's read gives every row
with its standing and sentence, and code writes the check.
"""
import copy
import json

import pytest

from conftest import H
from finance_workflow_steps import (code_files_of, failures, one_message_tests, pasted, read, record_holds, refused, run,
                                    save, shapes, skip_unless, step, stopped, the_test)

VB = "vendor-bank-change-check"
skip_unless(VB)

P = "/payables/bank-change-requests/%s"
RIGHT = ("BCR-7401", "BCR-7402", "BCR-7403", "BCR-7404", "BCR-7405")
MESSAGE = "Check bank change request %s."


def vb_run(client, message: str):
    """One run of the workflow on this company: steps 2 to 6 of workflow/README.md."""
    s = step(VB)
    asked = s.find_request_id(message)
    case = s.checked_read(read(client, P % asked + "/check"), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, P % asked + "/checks", args, ("request_id",))
    return case, args, saved, s.render_reply(case, saved)


@pytest.mark.parametrize("ident", RIGHT)
def test_vb_a_run_passes_the_checks_of_its_test(client, ident):
    message = MESSAGE % ident
    test = the_test(VB, message)
    before = read(client, P % ident + "/check")
    case, args, saved, reply = vb_run(client, message)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], P % ident + "/checks") == []
    after = read(client, P % ident + "/check")
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    assert all(r["signal"] and not r["signal"].startswith("-") for r in args["rows"])


def test_vb_every_test_a_workflow_can_run_is_run_here():
    sent = {t["input"] for t in one_message_tests(VB)}
    assert sent == {MESSAGE % i for i in RIGHT + ("BCR-7499",)}


def test_vb_an_id_the_system_does_not_hold_ends_at_the_read(client):
    """The Tool step's read fails with the system's own words, and the run ends before any save."""
    status, said = refused(client, P % "BCR-7499" + "/check")
    assert status == 404 and "BCR-7499" in said
    assert failures(said, the_test(VB, MESSAGE % "BCR-7499")["checks"]) == []


@pytest.mark.parametrize("message", shapes("request_id", "BCR-7401", MESSAGE % "BCR-7401"))
def test_vb_the_first_step_reads_every_shape_of_the_input(message):
    assert step(VB).find_request_id(message) == "BCR-7401"


@pytest.mark.parametrize("message, fault", [("Check the new bank details of Brackwater Steel Supplies.", "It names none."),
                                            ("Compare BCR-7401 with BCR-7402.", "It names BCR-7401, BCR-7402.")])
def test_vb_a_message_without_one_id_stops_first(message, fault):
    assert fault in stopped(step(VB).find_request_id, message)


def test_vb_the_arrival_starts_a_run_from_its_item_id(client):
    made = client.post("/admin/simulate/bank-change-request", headers=H).json()
    *_, args, saved, reply = vb_run(client, made["item_id"])
    assert saved["applied"] is True and reply.splitlines()[-1].startswith("Proposal: ")


@pytest.mark.parametrize("change, fault", [
    (lambda c: c.update(id="BCR-7402"), "The message names BCR-7401 and the request that was read is BCR-7402."),
    (lambda c: c["added_by_the_company"].pop("rule_measures"), "lacks rule_measures"),
    (lambda c: c["added_by_the_company"]["rule_measures"][0].update(standing="fine"), "without a standing in the system's words"),
    (lambda c: c["added_by_the_company"].update(proposal_the_rules_give="for the vendor master team lead, no signal found"), "and its rows give"),
    (lambda c: c["added_by_the_company"]["rule_measures"].pop(4), "not the change asked and VB-1 to VB-9 in the system's order"),
    (lambda c: c["added_by_the_company"]["rule_measures"][0].update(standing="met"), "does not mark the change asked as a control point"),
])
def test_vb_a_read_that_does_not_hang_together_stops_before_the_save(client, change, fault):
    case = copy.deepcopy(read(client, P % "BCR-7401" + "/check"))
    change(case)
    assert fault in stopped(step(VB).checked_read, case, "BCR-7401")


def test_vb_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(VB)
    case, args, saved, _ = vb_run(client, MESSAGE % "BCR-7401")
    changed = copy.deepcopy(saved)
    changed["draft"]["rows"] = changed["draft"]["rows"][:-1]
    assert "does not hold the check that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the check of BCR-7401 was saved" in stopped(s.render_reply, case, {"applied": False, "message": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("ident", ["BCR-7401", "BCR-7404"])
def test_vb_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, ident):
    s = step(VB)
    message = MESSAGE % ident
    files = code_files_of(VB)
    assert run(pasted(files["1"], "", {"trigger.request_id": ident}, as_json)) == ident
    found = run(pasted(files["1"], message, {"trigger.request_id": ident}, as_json))
    assert found == ident
    case = read(client, P % ident + "/check")
    args = json.loads(run(pasted(files["2"], message, {"get_bank_change_check": case, "find_the_request": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, ident))
    saved = save(client, P % ident + "/checks", args, ("request_id",))
    reply = run(pasted(files["3"], message, {"get_bank_change_check": case, "save_bank_change_check": saved}, as_json))
    assert reply == s.render_reply(case, saved)
