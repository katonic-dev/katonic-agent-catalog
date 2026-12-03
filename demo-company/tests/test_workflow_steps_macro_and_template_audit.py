"""The workflow of Macro and Template Audit: its code steps, held to this company at company date 2026-11-30.

The helpers are in service_workflow_steps.py. The workflow has no model step: the system's read gives every row with its
standing and sentence, and code writes the draft.
"""
import copy
import json

import pytest

from service_workflow_steps import (check_every_code_step_holds_the_step_file, check_the_workflow_readme, code_files_of,
                                    failures, one_message_tests, pasted, read, record_holds, refused, run, save, shapes,
                                    skip_unless, step, stopped, the_test)

TA = "macro-and-template-audit"
skip_unless(TA)

RIGHT = ['TPS-4951', 'TPS-4952', 'TPS-4953', 'TPS-4954', 'TPS-4955']
MESSAGE = 'Audit the template set %s.'


def path(ident: str) -> str:
    return "/support/template-sets/%s/audit" % ident


def drafts(ident: str) -> str:
    return "/support/template-sets/%s/audits" % ident


def ta_run(client, message: str):
    """One run of the workflow on this company: steps 2 to 6 of workflow/README.md."""
    s = step(TA)
    ident = s.find_set(message)
    case = s.checked_read(read(client, path(ident)), ident)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, drafts(ident), args, ("set_id",))
    return case, args, saved, s.render_reply(case, saved)


@pytest.mark.parametrize("ident", RIGHT)
def test_ta_a_run_passes_the_checks_of_its_test(client, ident):
    message = MESSAGE % ident
    test = the_test(TA, message)
    before = read(client, path(ident))
    case, args, saved, reply = ta_run(client, message)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], drafts(ident)) == []
    after = read(client, path(ident))
    assert after["added_by_the_company"] == before["added_by_the_company"]
    assert [r["template"] for r in args["rows"]] == [t["id"] for t in case["templates"]]


def test_ta_every_test_a_workflow_can_run_is_run_here():
    sent = {t["input"] for t in one_message_tests(TA)}
    assert sent == {MESSAGE % g for g in RIGHT + ["TPS-4999"]}


def test_ta_a_set_the_system_does_not_hold_ends_at_the_read(client):
    status, said = refused(client, path(step(TA).find_set(MESSAGE % "TPS-4999")))
    assert status == 404 and "TPS-4999" in said
    assert failures(said, the_test(TA, MESSAGE % "TPS-4999")["checks"]) == []


def test_ta_the_value_and_the_review_edges(client):
    rows = {r["item"]: r for r in read(client, path("TPS-4952"))["added_by_the_company"]["rule_measures"]}
    assert rows["TPL-4911"]["standing"] == "current" and rows["TPL-4912"]["standing"] == "review due"
    rows = {r["item"]: r for r in read(client, path("TPS-4954"))["added_by_the_company"]["rule_measures"]}
    assert rows["TPL-4932"]["standing"] == "current" and "changed on" in rows["TPL-4932"]["sentence"]


@pytest.mark.parametrize("message", shapes("set", "TPS-4953", MESSAGE % "TPS-4953") + ["set: tps-4953"])
def test_ta_the_first_step_reads_every_shape_of_the_input(message):
    assert step(TA).find_set(message) == "TPS-4953"


@pytest.mark.parametrize("message, fault", [("Audit the refund replies.", "It names none."),
                                            ("Compare TPS-4951 with TPS-4952.", "It names TPS-4951, TPS-4952.")])
def test_ta_a_message_without_one_set_stops_first(message, fault):
    assert fault in stopped(step(TA).find_set, message)


@pytest.mark.parametrize("change, fault", [
    (lambda c: c.update(id="TPS-4952"), "The message names TPS-4953 and the record that was read is TPS-4952."),
    (lambda c: c["added_by_the_company"].pop("head_sentence"), "lacks head_sentence"),
    (lambda c: c.pop("templates"), "lacks templates"),
    (lambda c: c["added_by_the_company"]["rule_measures"][1].update(standing="stale"), "without a standing in the system's words"),
    (lambda c: c["added_by_the_company"].update(proposal_the_rules_give="for the service quality lead, every template current"), "and its rows give"),
])
def test_ta_a_read_that_does_not_hang_together_stops_before_the_save(client, change, fault):
    case = copy.deepcopy(read(client, path("TPS-4953")))
    change(case)
    assert fault in stopped(step(TA).checked_read, case, "TPS-4953")


def test_ta_a_well_formed_wrong_read_is_not_caught():
    """The limit of a form with no second opinion: a read whose marks are wrong and agree with each other and with its
    proposal hangs together, and code passes it."""
    s = step(TA)
    case = {"id": "TPS-4951", "name": "Refund replies", "templates": [], "added_by_the_company": {
        "head_sentence": "A set.", "proposal_the_rules_give": "for the service quality lead, every template current",
        "rule_measures": [{"item": "TPL-4901", "rule": "TPA-1", "standing": "current", "sentence": "Quotes 30 days."}]}}
    assert s.save_body(s.checked_read(case, "TPS-4951"))["proposal"] == "for the service quality lead, every template current"


def test_ta_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(TA)
    case, args, saved, _ = ta_run(client, MESSAGE % "TPS-4951")
    changed = copy.deepcopy(saved)
    changed["draft"]["proposal"] = "for the service quality lead, every template current"
    assert "does not hold the" in stopped(s.render_reply, case, changed)
    assert "was saved. No reply was written." in stopped(s.render_reply, case, {"applied": False, "message": "refused"})


def test_ta_the_code_files_hold_the_step_file_and_the_readme_names_them():
    check_every_code_step_holds_the_step_file(TA)
    check_the_workflow_readme(TA)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("ident", ["TPS-4952", "TPS-4955"])
def test_ta_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, ident):
    s = step(TA)
    message = MESSAGE % ident
    files = code_files_of(TA)
    assert run(pasted(files["1"], "", {"trigger.set": ident}, as_json)) == ident
    found = run(pasted(files["1"], message, {"trigger.set": ident}, as_json))
    assert found == ident
    case = read(client, path(ident))
    args = json.loads(run(pasted(files["2"], message, {"get_macro_and_template_audit": case, "find_the_set": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, ident))
    saved = save(client, drafts(ident), args, ("set_id",))
    reply = run(pasted(files["3"], message, {"get_macro_and_template_audit": case,
                                              "save_macro_and_template_audit": saved}, as_json))
    assert reply == s.render_reply(case, saved)
