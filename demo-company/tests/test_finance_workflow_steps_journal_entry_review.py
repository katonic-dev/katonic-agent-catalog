"""The workflow of Journal Entry Review: its code steps, held to this company at company date 2026-11-30.

The helpers are in finance_workflow_steps.py. The workflow has no model step: the ledger's read gives every row
with its standing and sentence, and code writes the review.
"""
import copy
import json

import pytest

from conftest import H
from finance_workflow_steps import (code_files_of, failures, one_message_tests, pasted, read, record_holds, refused, run,
                                    save, shapes, skip_unless, step, stopped, the_test)

JR = "journal-entry-review"
skip_unless(JR)

P = "/ledger/journals/%s"
RIGHT = ("JE-8101", "JE-8102", "JE-8103", "JE-8104", "JE-8105", "JE-8106")
MESSAGE = "Review journal entry %s."


def jr_run(client, message: str):
    """One run of the workflow on this company: steps 2 to 6 of workflow/README.md."""
    s = step(JR)
    asked = s.find_journal_id(message)
    case = s.checked_read(read(client, P % asked + "/review"), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, P % asked + "/reviews", args, ("journal_id",))
    return case, args, saved, s.render_reply(case, saved)


@pytest.mark.parametrize("ident", RIGHT)
def test_jr_a_run_passes_the_checks_of_its_test(client, ident):
    message = MESSAGE % ident
    test = the_test(JR, message)
    before = read(client, P % ident + "/review")
    case, args, saved, reply = jr_run(client, message)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], P % ident + "/reviews") == []
    after = read(client, P % ident + "/review")
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    assert all(r["check"] and not r["check"].startswith("-") for r in args["rows"])


def test_jr_every_test_a_workflow_can_run_is_run_here():
    sent = {t["input"] for t in one_message_tests(JR)}
    assert sent == {MESSAGE % i for i in RIGHT + ("JE-8199",)}


def test_jr_an_id_the_system_does_not_hold_ends_at_the_read(client):
    """The Tool step's read fails with the system's own words, and the run ends before any save."""
    status, said = refused(client, P % "JE-8199" + "/review")
    assert status == 404 and "JE-8199" in said
    assert failures(said, the_test(JR, MESSAGE % "JE-8199")["checks"]) == []


@pytest.mark.parametrize("message", shapes("journal_id", "JE-8101", MESSAGE % "JE-8101"))
def test_jr_the_first_step_reads_every_shape_of_the_input(message):
    assert step(JR).find_journal_id(message) == "JE-8101"


@pytest.mark.parametrize("message, fault", [("Review the depreciation journal for November.", "It names none."),
                                            ("Compare JE-8101 with JE-8102.", "It names JE-8101, JE-8102.")])
def test_jr_a_message_without_one_id_stops_first(message, fault):
    assert fault in stopped(step(JR).find_journal_id, message)


def test_jr_the_arrival_starts_a_run_from_its_item_id(client):
    made = client.post("/admin/simulate/manual-journal", headers=H).json()
    *_, args, saved, reply = jr_run(client, made["item_id"])
    assert saved["applied"] is True and reply.splitlines()[-1].startswith("Proposal: ")


@pytest.mark.parametrize("change, fault", [
    (lambda c: c.update(id="JE-8102"), "The message names JE-8101 and the journal that was read is JE-8102."),
    (lambda c: c["added_by_the_company"].pop("rule_measures"), "lacks rule_measures"),
    (lambda c: c["added_by_the_company"]["rule_measures"][0].update(standing="fine"), "without a standing in the system's words"),
    (lambda c: c["added_by_the_company"].update(proposal_the_rules_give="for the finance controller, flags to weigh"), "and its rows give"),
    (lambda c: c["added_by_the_company"]["rule_measures"].reverse(), "not the nine checks in the system's order"),
])
def test_jr_a_read_that_does_not_hang_together_stops_before_the_save(client, change, fault):
    case = copy.deepcopy(read(client, P % "JE-8101" + "/review"))
    change(case)
    assert fault in stopped(step(JR).checked_read, case, "JE-8101")


def test_jr_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(JR)
    case, args, saved, _ = jr_run(client, MESSAGE % "JE-8101")
    changed = copy.deepcopy(saved)
    changed["draft"]["rows"] = changed["draft"]["rows"][:-1]
    assert "does not hold the review that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the review of JE-8101 was saved" in stopped(s.render_reply, case, {"applied": False, "message": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("ident", ["JE-8103", "JE-8106"])
def test_jr_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, ident):
    s = step(JR)
    message = MESSAGE % ident
    files = code_files_of(JR)
    assert run(pasted(files["1"], "", {"trigger.journal_id": ident}, as_json)) == ident
    found = run(pasted(files["1"], message, {"trigger.journal_id": ident}, as_json))
    assert found == ident
    case = read(client, P % ident + "/review")
    args = json.loads(run(pasted(files["2"], message, {"get_journal_review": case, "find_the_journal": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, ident))
    saved = save(client, P % ident + "/reviews", args, ("journal_id",))
    reply = run(pasted(files["3"], message, {"get_journal_review": case, "save_journal_review": saved}, as_json))
    assert reply == s.render_reply(case, saved)
