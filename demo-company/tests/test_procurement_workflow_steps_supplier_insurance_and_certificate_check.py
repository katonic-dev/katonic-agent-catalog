"""The workflow of Supplier Insurance and Certificate Check: its code steps, held to this company at company date
2026-11-30.

The helpers are in procurement_workflow_steps.py. The workflow has no model step: the procurement system's read gives
every row with its standing and sentence, and code writes the check.
"""
import copy
import json

import pytest

from procurement_workflow_steps import (code_files_of, failures, one_message_tests, pasted, read, record_holds, refused,
                                        run, save, shapes, skip_unless, step, stopped, the_test)

SC = "supplier-insurance-and-certificate-check"
skip_unless(SC)

P = "/procurement/certificate-checks/%s"
LIST = "/procurement/certificate-checks"
RIGHT = ("VEN-510", "VEN-538", "VEN-530", "VEN-529", "VEN-531")
MESSAGE = "Check the insurance and certificates of supplier %s."


def sc_run(client, message: str):
    """One run of the workflow on this company: steps 2 to 6 of workflow/README.md."""
    s = step(SC)
    asked = s.find_vendor_id(message)
    case = s.checked_read(read(client, P % asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, P % asked, args, ("vendor_id",))
    return case, args, saved, s.render_reply(case, saved)


@pytest.mark.parametrize("ident", RIGHT)
def test_sc_a_run_passes_the_checks_of_its_test(client, ident):
    message = MESSAGE % ident
    test = the_test(SC, message)
    case, args, saved, reply = sc_run(client, message)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], LIST, holds[0]["with"]) == []
    assert all(r["certificate"] and not r["certificate"].startswith("-") for r in args["rows"])
    assert "_" not in reply, "a field name in the reply"


def test_sc_every_test_a_workflow_can_run_is_run_here():
    sent = {t["input"] for t in one_message_tests(SC)}
    assert sent == {MESSAGE % i for i in RIGHT + ("VEN-599",)}


def test_sc_an_id_the_register_does_not_hold_ends_at_the_read(client):
    status, said = refused(client, P % "VEN-599")
    assert status == 404 and "VEN-599" in said
    assert failures(said, the_test(SC, MESSAGE % "VEN-599")["checks"]) == []


def test_sc_a_supplier_with_no_supply_kind_ends_at_the_read_with_the_systems_sentence(client):
    status, said = refused(client, P % "VEN-501")
    assert status == 409 and said.startswith("No supply kind is recorded for VEN-501")


@pytest.mark.parametrize("message", shapes("vendor_id", "VEN-510", MESSAGE % "VEN-510"))
def test_sc_the_first_step_reads_every_shape_of_the_input(message):
    assert step(SC).find_vendor_id(message) == "VEN-510"


@pytest.mark.parametrize("message, fault", [("Check Upwell's insurance.", "It names none."),
                                            ("Compare VEN-510 with VEN-538.", "It names VEN-510, VEN-538.")])
def test_sc_a_message_without_one_id_stops_first(message, fault):
    assert fault in stopped(step(SC).find_vendor_id, message)


@pytest.mark.parametrize("change, fault", [
    (lambda c: c["vendor"].update(id="VEN-538"), "The message names VEN-510 and the supplier that was read is VEN-538."),
    (lambda c: c["added_by_the_company"].pop("rule_measures"), "lacks rule_measures"),
    (lambda c: c["added_by_the_company"]["rule_measures"][0].update(standing="fine"), "without a standing in the system's words"),
    (lambda c: c["added_by_the_company"].update(proposal_the_rules_give="for the supplier onboarding officer, the records cannot tell"), "and its rows give"),
    (lambda c: c["added_by_the_company"]["rule_measures"].pop(1), "which are not one for each kind goods delivered needs"),
    (lambda c: c["added_by_the_company"]["rule_measures"].reverse(), "which are not one for each kind goods delivered needs"),
])
def test_sc_a_read_that_does_not_hang_together_stops_before_the_save(client, change, fault):
    case = copy.deepcopy(read(client, P % "VEN-510"))
    change(case)
    said = stopped(step(SC).checked_read, case, "VEN-510")
    assert fault in said and said.endswith(step(SC).NOTHING)
    assert read(client, LIST, {"vendor_id": "VEN-510"})["items"] == []


def test_sc_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(SC)
    case, args, saved, _ = sc_run(client, MESSAGE % "VEN-530")
    changed = copy.deepcopy(saved)
    changed["draft"]["proposal"] = "for the supplier onboarding officer, every certificate in date"
    assert "does not hold the check that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the certificate check of VEN-530 was saved" in stopped(s.render_reply, case, {"applied": False})


def test_sc_code_cannot_tell_a_wrong_read_from_a_right_one(client):
    """The limit of the form, held here on purpose. A read that calls VEN-538's expired insurance valid, with the
    proposal changed to match, hangs together, so it passes. SCENARIOS.md says the insurance expired on 20 Nov 2026."""
    s = step(SC)
    wrong = copy.deepcopy(read(client, P % "VEN-538"))
    for m in wrong["added_by_the_company"]["rule_measures"]:
        m["standing"] = "valid"
    wrong["added_by_the_company"]["proposal_the_rules_give"] = "for the supplier onboarding officer, every certificate in date"
    assert s.save_body(s.checked_read(wrong, "VEN-538"))["proposal"] == "for the supplier onboarding officer, every certificate in date"


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("ident", ["VEN-510", "VEN-531"])
def test_sc_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, ident):
    s = step(SC)
    message = MESSAGE % ident
    files = code_files_of(SC)
    assert run(pasted(files["1"], "", {"trigger.vendor_id": ident}, as_json)) == ident
    found = run(pasted(files["1"], message, {"trigger.vendor_id": ident}, as_json))
    assert found == ident
    case = read(client, P % ident)
    args = json.loads(run(pasted(files["2"], message, {"get_certificate_check": case, "find_the_supplier": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, ident))
    saved = save(client, P % ident, args, ("vendor_id",))
    reply = run(pasted(files["3"], message, {"get_certificate_check": case, "save_certificate_check": saved}, as_json))
    assert reply == s.render_reply(case, saved)
