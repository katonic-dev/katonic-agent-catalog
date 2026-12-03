"""The workflow of Collections Prioritisation: its code steps, held to this company at company date 2026-11-30.

The helpers are in finance_workflow_steps.py. The workflow has no model step: the receivables system's read gives every row
with its standing and sentence, and code writes the list.
"""
import copy
import json

import pytest

from conftest import H
from finance_workflow_steps import (code_files_of, failures, one_message_tests, pasted, record_holds, run, shapes,
                                    skip_unless, step, stopped, the_test)

CP = "collections-prioritisation"
skip_unless(CP)
RIGHT = ['Prepare the collections list for Tarnwell Distribution (ENT-2) for 30 Nov 2026.', 'Prepare the collections list for all three entities for today.', 'Prepare the collections list for Tarnwell Services (ENT-3) for 30 Nov 2026.', 'Prepare the collections list for Tarnwell Manufacturing (ENT-1) for 30 Nov 2026.', 'Prepare the collections list for Tarnwell Distribution (ENT-2) for 23 Nov 2026.']
REFUSED = [('Prepare the collections list for ENT-4 for 30 Nov 2026.', 404, 'No entity with id ENT-4.')]
STOPPED = [('Prepare the collections list for all three entities for 7 Dec 2026.', '7 Dec 2026 is ahead.')]


def read_path(asked):
    return "/receivables/collections", {"entity_id": asked["entity_id"], "list_date": asked["list_date"]}


def save_path(args):
    return "/receivables/collections/drafts", {}, ()


def list_of(given):
    return "/receivables/collections/drafts", dict(given)


def get(client, asked):
    path, params = read_path(asked)
    return client.get(path, headers=H, params={k: v for k, v in params.items() if v not in (None, "")})


def cp_read(client, asked):
    answer = get(client, asked)
    assert answer.status_code == 200, answer.text
    assert len(answer.text) < 30000, len(answer.text)
    return answer.json()


def cp_save(client, args):
    path, params, in_path = save_path(args)
    answer = client.post(path, headers=H, params=params, json={k: v for k, v in args.items() if k not in in_path})
    assert answer.status_code == 200, answer.text
    return answer.json()


def cp_run(client, message: str):
    """One run of the workflow on this company: steps 2 to 6 of workflow/README.md."""
    s = step(CP)
    asked = s.find_entity_and_day(message)
    case = s.checked_read(cp_read(client, asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = cp_save(client, args)
    return case, args, saved, s.render_reply(case, saved)


@pytest.mark.parametrize("message", RIGHT)
def test_cp_a_run_passes_the_checks_of_its_test(client, message):
    test = the_test(CP, message)
    case, args, saved, reply = cp_run(client, message)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    if holds:
        assert record_holds(client, holds[0], *list_of(holds[0].get("with", {}))) == []
    assert all(list(r.values())[0] and not list(r.values())[0].startswith("-") for r in args["rows"])


def test_cp_every_test_a_workflow_can_run_is_run_here():
    sent = {t["input"] for t in one_message_tests(CP)}
    assert sent == set(RIGHT) | {m for m, *_ in REFUSED} | {m for m, _ in STOPPED}


@pytest.mark.parametrize("message, status, words", REFUSED)
def test_cp_a_read_the_system_refuses_ends_the_run_with_its_own_words(client, message, status, words):
    """The Tool step's read fails with the system's own words, and the run ends before any save."""
    answer = get(client, step(CP).find_entity_and_day(message))
    assert answer.status_code == status and words in answer.json()["detail"]
    assert failures(answer.json()["detail"], the_test(CP, message)["checks"]) == []


@pytest.mark.parametrize("message, words", STOPPED)
def test_cp_a_read_with_nothing_to_write_stops_with_the_systems_sentence(client, message, words):
    s = step(CP)
    asked = s.find_entity_and_day(message)
    said = stopped(s.checked_read, cp_read(client, asked), asked)
    assert words in said and failures(said, the_test(CP, message)["checks"]) == []


@pytest.mark.parametrize("message", shapes(*('entity', 'Tarnwell Distribution (ENT-2)', 'Prepare the collections list for Tarnwell Distribution (ENT-2) for today.')))
def test_cp_the_first_step_reads_every_shape_of_the_input(message):
    assert step(CP).find_entity_and_day(message) == {'entity_id': 'ENT-2', 'list_date': 'today'}


@pytest.mark.parametrize("message, fault", [('Prepare the collections list for ENT-1 and ENT-2 for today.', 'it names ENT-1, ENT-2'), ('Prepare the collections list for ENT-2 for 23 Nov 2026 and 30 Nov 2026.', 'it names 2026-11-23, 2026-11-30')])
def test_cp_a_message_that_does_not_name_one_input_stops_first(message, fault):
    assert fault in stopped(step(CP).find_entity_and_day, message)


@pytest.mark.parametrize("change, fault", [
    (lambda c: c["added_by_the_company"].pop("rule_measures"), "lacks rule_measures"),
    (lambda c: c["added_by_the_company"]["rule_measures"][0].update(standing="fine"), "without a standing in the system's words"),
    (lambda c: c["added_by_the_company"].update(proposal_the_rules_give='for the credit controller, no letter is due'), "and its rows give"),
])
def test_cp_a_read_that_does_not_hang_together_stops_before_the_save(client, change, fault):
    s = step(CP)
    asked = s.find_entity_and_day('Prepare the collections list for Tarnwell Distribution (ENT-2) for 30 Nov 2026.')
    case = copy.deepcopy(cp_read(client, asked))
    change(case)
    assert fault in stopped(s.checked_read, case, asked)


def test_cp_a_read_of_another_than_the_one_asked_for_stops(client):
    s = step(CP)
    case = cp_read(client, s.find_entity_and_day('Prepare the collections list for Tarnwell Distribution (ENT-2) for 30 Nov 2026.'))
    assert "The message names" in stopped(s.checked_read, case, s.find_entity_and_day('Prepare the collections list for Tarnwell Services (ENT-3) for 30 Nov 2026.'))


def test_cp_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(CP)
    case, args, saved, _ = cp_run(client, 'Prepare the collections list for Tarnwell Distribution (ENT-2) for 30 Nov 2026.')
    changed = copy.deepcopy(saved)
    changed["draft"]["rows"] = changed["draft"]["rows"][:-1]
    assert "does not hold the list that was built" in stopped(s.render_reply, case, changed)
    assert "was saved. No reply was written." in stopped(s.render_reply, case, {"applied": False, "message": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("message", ['Prepare the collections list for Tarnwell Distribution (ENT-2) for 30 Nov 2026.', 'Prepare the collections list for all three entities for today.'])
def test_cp_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, message):
    s = step(CP)
    files = code_files_of(CP)
    asked = s.find_entity_and_day(message)
    printed = run(pasted(files["1"], message, {}, as_json))
    assert printed == (json.dumps(asked) if isinstance(asked, dict) else asked)
    form = {'Prepare the collections list for Tarnwell Distribution (ENT-2) for 30 Nov 2026.': {'trigger.entity': 'Tarnwell Distribution (ENT-2)', 'trigger.list_date': '30 Nov 2026'}, 'Prepare the collections list for all three entities for today.': {'trigger.entity': 'all three entities', 'trigger.list_date': 'today'}}[message]
    assert run(pasted(files["1"], "", form, as_json)) == printed
    case = cp_read(client, asked)
    args = json.loads(run(pasted(files["2"], message, {"get_collections_list": case, "find_the_entity_and_day": printed}, as_json)))
    assert args == s.save_body(s.checked_read(case, asked))
    saved = cp_save(client, args)
    reply = run(pasted(files["3"], message, {"get_collections_list": case, "save_collections_list": saved}, as_json))
    assert reply == s.render_reply(case, saved)


M = "Prepare the collections list for %s for %s."


def test_cp_the_gate_lets_a_saved_list_with_a_letter_go_on_and_the_send_records_it_in_the_approvers_name(client):
    s = step(CP)
    case, args, saved, reply = cp_run(client, M % ("Tarnwell Distribution (ENT-2)", "30 Nov 2026"))
    body = s.send_body(case, saved)
    assert body == {"list_date": "2026-11-30", "entity_id": "ENT-2", "draft_version": saved["draft"]["version"]}
    files = code_files_of(CP)
    assert json.loads(run(pasted(files["4"], "", {"get_collections_list": case, "save_collections_list": saved}))) == body
    sent = client.post("/receivables/collections/send-letter", headers=H, json=dict(body, sent_by="Halla Prothero"))
    assert sent.status_code == 200, sent.text
    letter = sent.json()["letter"]
    assert letter["customer_id"] == "CUS-602" and letter["sent_by"] == "Halla Prothero" and letter["text"] == args["letter"]


@pytest.mark.parametrize("message", [M % ("Tarnwell Services (ENT-3)", "30 Nov 2026"), M % ("Tarnwell Distribution (ENT-2)", "23 Nov 2026")])
def test_cp_the_gate_stops_a_list_with_no_letter_with_the_reply_itself(client, message):
    s = step(CP)
    case, args, saved, reply = cp_run(client, message)
    assert args["letter"] == "" and stopped(s.send_body, case, saved) == reply


def test_cp_the_letter_holds_only_the_systems_figures_and_threatens_nothing(client):
    *_, args, saved, reply = cp_run(client, M % ("Tarnwell Distribution (ENT-2)", "30 Nov 2026"))
    letter = args["letter"]
    for words in ("Tarnwell Distribution, Ferry Row", "To Corrin Building Supplies (CUS-602)", "Final notice", "DUN-9201", "DUN-9202",
                  "SI-9103, due 26 Sep 2026: USD 22,000.00", "Total now due: USD 36,550.00", "7 Dec 2026", "Credit controller, Tarnwell Distribution"):
        assert words in letter, words
    for words in ("DN-", "score", "legal", "waive", "extend", "EMP-", "CUS-620"):
        assert words not in letter, words
