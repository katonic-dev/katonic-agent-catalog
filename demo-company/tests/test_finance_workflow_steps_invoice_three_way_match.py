"""The workflow of Invoice Three-Way Match: its code steps, held to this company at company date 2026-11-30.

The helpers are in finance_workflow_steps.py. The workflow has no model step: the payables system's read gives every row
with its standing and sentence, and code writes the match.
"""
import copy
import json

import pytest

from conftest import H
from finance_workflow_steps import (code_files_of, failures, one_message_tests, pasted, read, record_holds, refused, run,
                                    save, shapes, skip_unless, step, stopped, the_test)

IM = "invoice-three-way-match"
skip_unless(IM)

P = "/payables/invoices/%s"
RIGHT = ("INV-7301", "INV-7302", "INV-7303", "INV-7304", "INV-7305", "INV-7306")
MESSAGE = "Match vendor invoice %s."


def im_run(client, message: str):
    """One run of the workflow on this company: steps 2 to 6 of workflow/README.md."""
    s = step(IM)
    asked = s.find_invoice_id(message)
    case = s.checked_read(read(client, P % asked + "/match"), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, P % asked + "/matches", args, ("invoice_id",))
    return case, args, saved, s.render_reply(case, saved)


@pytest.mark.parametrize("ident", RIGHT)
def test_im_a_run_passes_the_checks_of_its_test(client, ident):
    message = MESSAGE % ident
    test = the_test(IM, message)
    before = read(client, P % ident + "/match")
    case, args, saved, reply = im_run(client, message)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], P % ident + "/matches") == []
    after = read(client, P % ident + "/match")
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    assert all(r["line_or_check"] and not r["line_or_check"].startswith("-") for r in args["rows"])


def test_im_every_test_a_workflow_can_run_is_run_here():
    sent = {t["input"] for t in one_message_tests(IM)}
    assert sent == {MESSAGE % i for i in RIGHT + ("INV-7399",)}


def test_im_an_id_the_system_does_not_hold_ends_at_the_read(client):
    """The Tool step's read fails with the system's own words, and the run ends before any save."""
    status, said = refused(client, P % "INV-7399" + "/match")
    assert status == 404 and "INV-7399" in said
    assert failures(said, the_test(IM, MESSAGE % "INV-7399")["checks"]) == []


@pytest.mark.parametrize("message", shapes("invoice_id", "INV-7301", MESSAGE % "INV-7301"))
def test_im_the_first_step_reads_every_shape_of_the_input(message):
    assert step(IM).find_invoice_id(message) == "INV-7301"


@pytest.mark.parametrize("message, fault", [("Match the invoice from Hesketh Pipe and Fitting.", "It names none."),
                                            ("Compare INV-7301 with INV-7302.", "It names INV-7301, INV-7302.")])
def test_im_a_message_without_one_id_stops_first(message, fault):
    assert fault in stopped(step(IM).find_invoice_id, message)


def test_im_the_arrival_starts_a_run_from_its_item_id(client):
    made = client.post("/admin/simulate/vendor-invoice", headers=H).json()
    *_, args, saved, reply = im_run(client, made["item_id"])
    assert saved["applied"] is True and reply.splitlines()[-1].startswith("Proposal: ")


@pytest.mark.parametrize("change, fault", [
    (lambda c: c.update(id="INV-7302"), "The message names INV-7301 and the invoice that was read is INV-7302."),
    (lambda c: c["added_by_the_company"].pop("rule_measures"), "lacks rule_measures"),
    (lambda c: c["added_by_the_company"]["rule_measures"][0].update(standing="fine"), "without a standing in the system's words"),
    (lambda c: c["added_by_the_company"].update(proposal_the_rules_give="for the accounts payable officer, a control point first"), "and its rows give"),
    (lambda c: c["added_by_the_company"]["rule_measures"].pop(2), "with no row on the tax"),
])
def test_im_a_read_that_does_not_hang_together_stops_before_the_save(client, change, fault):
    case = copy.deepcopy(read(client, P % "INV-7301" + "/match"))
    change(case)
    assert fault in stopped(step(IM).checked_read, case, "INV-7301")


def test_im_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(IM)
    case, args, saved, _ = im_run(client, MESSAGE % "INV-7301")
    changed = copy.deepcopy(saved)
    changed["draft"]["rows"] = changed["draft"]["rows"][:-1]
    assert "does not hold the match that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the match of INV-7301 was saved" in stopped(s.render_reply, case, {"applied": False, "message": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("ident", ["INV-7303", "INV-7304"])
def test_im_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, ident):
    s = step(IM)
    message = MESSAGE % ident
    files = code_files_of(IM)
    assert run(pasted(files["1"], "", {"trigger.invoice_id": ident}, as_json)) == ident
    found = run(pasted(files["1"], message, {"trigger.invoice_id": ident}, as_json))
    assert found == ident
    case = read(client, P % ident + "/match")
    args = json.loads(run(pasted(files["2"], message, {"get_invoice_match": case, "find_the_invoice": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, ident))
    saved = save(client, P % ident + "/matches", args, ("invoice_id",))
    reply = run(pasted(files["3"], message, {"get_invoice_match": case, "save_invoice_match": saved}, as_json))
    assert reply == s.render_reply(case, saved)
