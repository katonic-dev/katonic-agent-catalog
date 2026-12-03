"""The workflow of Handover Note Preparation: its code steps, held to this company at company date 2026-11-30.

The helpers are in service_workflow_steps.py. The workflow has no model step: the system's read gives every row with its
standing and sentence, and code writes the draft.
"""
import copy
import json

import pytest

from service_workflow_steps import (check_every_code_step_holds_the_step_file, check_the_workflow_readme, code_files_of,
                                    failures, one_message_tests, pasted, read, record_holds, refused, run, save, shapes,
                                    skip_unless, step, stopped, the_test)

HN = "handover-note-preparation"
skip_unless(HN)

RIGHT = ['HND-4961', 'HND-4962', 'HND-4963', 'HND-4964', 'HND-4965']
MESSAGE = 'Prepare the handover note for %s.'


def path(ident: str) -> str:
    return "/support/handovers/%s/note" % ident


def drafts(ident: str) -> str:
    return "/support/handovers/%s/notes" % ident


def hn_run(client, message: str):
    """One run of the workflow on this company: steps 2 to 6 of workflow/README.md."""
    s = step(HN)
    ident = s.find_handover(message)
    case = s.checked_read(read(client, path(ident)), ident)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, drafts(ident), args, ("handover_id",))
    return case, args, saved, s.render_reply(case, saved)


@pytest.mark.parametrize("ident", RIGHT)
def test_hn_a_run_passes_the_checks_of_its_test(client, ident):
    message = MESSAGE % ident
    test = the_test(HN, message)
    before = read(client, path(ident))
    case, args, saved, reply = hn_run(client, message)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], drafts(ident)) == []
    after = read(client, path(ident))
    assert after["added_by_the_company"] == before["added_by_the_company"]
    assert sorted(r["item"] for r in args["rows"]) == sorted(i["id"] for i in case["items"])


def test_hn_every_test_a_workflow_can_run_is_run_here():
    sent = {t["input"] for t in one_message_tests(HN)}
    assert sent == {MESSAGE % g for g in RIGHT + ["HND-4999"]}


def test_hn_a_handover_the_system_does_not_hold_ends_at_the_read(client):
    status, said = refused(client, path(step(HN).find_handover(MESSAGE % "HND-4999")))
    assert status == 404 and "HND-4999" in said
    assert failures(said, the_test(HN, MESSAGE % "HND-4999")["checks"]) == []


def test_hn_the_handover_time_and_waiting_edges(client):
    rows = {r["item"]: r for r in read(client, path("HND-4962"))["added_by_the_company"]["rule_measures"]}
    assert rows["HNI-4911"]["standing"] == "overdue" and rows["HNI-4912"]["standing"] == "open"
    rows = {r["item"]: r for r in read(client, path("HND-4965"))["added_by_the_company"]["rule_measures"]}
    assert rows["HNI-4941"]["standing"] == "waiting on customer"
    assert [r["item"] for r in read(client, path("HND-4964"))["added_by_the_company"]["rule_measures"]] == ["HNI-4932", "HNI-4931"]


@pytest.mark.parametrize("message", shapes("handover", "HND-4963", MESSAGE % "HND-4963") + ["handover: hnd-4963"])
def test_hn_the_first_step_reads_every_shape_of_the_input(message):
    assert step(HN).find_handover(message) == "HND-4963"


@pytest.mark.parametrize("message, fault", [("Prepare the handover note for Bryony.", "It names none."),
                                            ("Compare HND-4961 with HND-4962.", "It names HND-4961, HND-4962.")])
def test_hn_a_message_without_one_handover_stops_first(message, fault):
    assert fault in stopped(step(HN).find_handover, message)


@pytest.mark.parametrize("change, fault", [
    (lambda c: c.update(id="HND-4962"), "The message names HND-4963 and the record that was read is HND-4962."),
    (lambda c: c["added_by_the_company"].pop("head_sentence"), "lacks head_sentence"),
    (lambda c: c.pop("handover_at"), "lacks handover_at"),
    (lambda c: c["added_by_the_company"]["rule_measures"][1].update(standing="late"), "without a standing in the system's words"),
    (lambda c: c["added_by_the_company"].update(proposal_the_rules_give="for the adviser taking over, nothing left open"), "and its rows give"),
])
def test_hn_a_read_that_does_not_hang_together_stops_before_the_save(client, change, fault):
    case = copy.deepcopy(read(client, path("HND-4963")))
    change(case)
    assert fault in stopped(step(HN).checked_read, case, "HND-4963")


def test_hn_a_well_formed_wrong_read_is_not_caught():
    """The limit of a form with no second opinion: a read whose marks are wrong and agree with each other and with its
    proposal hangs together, and code passes it."""
    s = step(HN)
    case = {"id": "HND-4962", "from_employee": "EMP-3386", "to_employee": "EMP-3387", "handover_at": "2026-11-26T17:00", "items": [],
            "added_by_the_company": {"head_sentence": "A handover.", "proposal_the_rules_give": "for the adviser taking over, nothing left open",
                                     "rule_measures": [{"item": "HNI-4911", "rule": "HN-2", "standing": "done", "sentence": "Resolved."}]}}
    assert s.save_body(s.checked_read(case, "HND-4962"))["proposal"] == "for the adviser taking over, nothing left open"


def test_hn_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(HN)
    case, args, saved, _ = hn_run(client, MESSAGE % "HND-4962")
    changed = copy.deepcopy(saved)
    changed["draft"]["proposal"] = "for the adviser taking over, nothing left open"
    assert "does not hold the" in stopped(s.render_reply, case, changed)
    assert "was saved. No reply was written." in stopped(s.render_reply, case, {"applied": False, "message": "refused"})


def test_hn_the_code_files_hold_the_step_file_and_the_readme_names_them():
    check_every_code_step_holds_the_step_file(HN)
    check_the_workflow_readme(HN)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("ident", ["HND-4962", "HND-4964"])
def test_hn_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, ident):
    s = step(HN)
    message = MESSAGE % ident
    files = code_files_of(HN)
    assert run(pasted(files["1"], "", {"trigger.handover": ident}, as_json)) == ident
    found = run(pasted(files["1"], message, {"trigger.handover": ident}, as_json))
    assert found == ident
    case = read(client, path(ident))
    args = json.loads(run(pasted(files["2"], message, {"get_handover_note": case, "find_the_handover": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, ident))
    saved = save(client, drafts(ident), args, ("handover_id",))
    reply = run(pasted(files["3"], message, {"get_handover_note": case,
                                              "save_handover_note": saved}, as_json))
    assert reply == s.render_reply(case, saved)
