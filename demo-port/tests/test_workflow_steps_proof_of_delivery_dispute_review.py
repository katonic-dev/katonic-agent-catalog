"""The workflow of Proof of Delivery Dispute Review: its code steps, held to this operator at operator date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the freight system's
read gives every measure, standing and sentence, and code writes the review.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

POD = "proof-of-delivery-dispute-review"
if POD not in FORMS:
    pytest.skip("the workflow folder of Proof of Delivery Dispute Review is not next to this copy of the operator", allow_module_level=True)

CASES = ['POD-7301', 'POD-7302', 'POD-7303', 'POD-7304', 'POD-7305']
MESSAGE = "Review proof of delivery dispute %s."
READ = "/freight/delivery-disputes/%s/review"
SAVES = "/freight/delivery-disputes/%s/reviews"
RECORD = "/freight/delivery-disputes/%s"


def pod_run(client, asked_for: str):
    """One run of the workflow on this operator: steps 2 to 6 of workflow/README.md."""
    s = step(POD)
    asked = s.find_dispute_id(MESSAGE % asked_for)
    case = s.checked_read(read(client, READ % asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, SAVES % asked, args, "dispute_id")
    return case, args, saved, s.render_reply(case, saved)


def stopped(function, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        function(*args)
    return str(stop.value)


@pytest.mark.parametrize("asked_for", CASES)
def test_pod_a_run_passes_the_checks_of_its_test(client, asked_for):
    test = the_test(POD, MESSAGE % asked_for)
    before = read(client, RECORD % asked_for)
    case, args, saved, reply = pod_run(client, asked_for)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], SAVES % asked_for) == []
    after = read(client, RECORD % asked_for)
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_pod_every_row_is_a_measure_of_the_system_word_for_word(client):
    case, args, saved, reply = pod_run(client, CASES[0])
    measures = case["added_by_the_operator"]["rule_measures"]
    assert [tuple(r.values()) for r in args["rows"]] == [(m["item"], m["sentence"], m["rule"], m["standing"]) for m in measures]
    assert saved["draft"]["drafted_by"] == "Proof of Delivery Dispute Review (workflow form)"


def test_pod_a_record_the_system_does_not_hold_ends_at_the_read(client):
    """The Tool step's read fails with the system's own words and the run ends before any save. Where a builder hands
    the answer on, the next Code step stops with the same words."""
    answer = client.get(READ % "POD-7399", headers=H)
    assert answer.status_code == 404 and "POD-7399" in answer.text
    said = stopped(step(POD).checked_read, answer.json(), "POD-7399")
    assert "POD-7399" in said and "nothing was saved" in said and "Proposal:" not in said
    test = the_test(POD, MESSAGE % "POD-7399")
    assert failures(said, [c for c in test["checks"] if c["check"] in ("says", "does_not_say")]) == []


@pytest.mark.parametrize("message", [
    "POD-7301", MESSAGE % "POD-7301", "dispute_id: POD-7301", "dispute_id POD-7301",
    json.dumps({"dispute_id": "POD-7301"}), json.dumps({"dispute_id": "POD-7301"}) + " POD-7301",
    MESSAGE % "POD-7301" + " POD-7301", "POD-7301".lower()],
    ids=["bare", "sentence", "field colon", "field space", "form JSON", "form JSON and field", "message and field", "lower case"])
def test_pod_the_first_step_reads_the_id_in_every_shape(message):
    assert step(POD).find_dispute_id(message) == "POD-7301"


@pytest.mark.parametrize("message, fault", [("Review the dispute about the timber.", "It names none."),
                                            ("Compare POD-7301 with POD-7302.", "It names POD-7301, POD-7302."),
                                            ("", "It names none.")])
def test_pod_a_message_without_one_id_stops_first(message, fault):
    assert fault in stopped(step(POD).find_dispute_id, message)


def test_pod_another_record_than_the_one_asked_for_stops(client):
    said = stopped(step(POD).checked_read, read(client, READ % "POD-7301"), "POD-7302")
    assert "The message names POD-7302 and the dispute that was read is POD-7301." in said


def test_pod_a_read_that_disagrees_with_itself_stops(client):
    case = read(client, READ % "POD-7301")
    case["added_by_the_operator"]["proposal_the_rules_give"] = "for the customer service team leader, a disputed fact no"
    assert "and its marks give" in stopped(step(POD).checked_read, case, "POD-7301")
    case = read(client, READ % "POD-7301")
    case["added_by_the_operator"]["rule_measures"][0]["standing"] = "probably fine"
    assert "a measure the review cannot be written from" in stopped(step(POD).checked_read, case, "POD-7301")


def test_pod_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(POD)
    case, args, saved, _ = pod_run(client, "POD-7301")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the customer service team leader, a disputed fact no"
    assert "does not hold the review that was built" in stopped(s.render_reply, case, changed)
    assert "was saved: refused." in stopped(s.render_reply, case, {"applied": False, "detail": "refused"})
    assert s.render_reply(case, {"text": json.dumps(saved)}).startswith("Summary"), "an envelope round the answer"


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("asked_for", ['POD-7301', 'POD-7304'])
def test_pod_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, asked_for):
    s = step(POD)
    message = MESSAGE % asked_for
    files = code_files_of(POD)
    found = run(pasted(files["1"], "", {"trigger.dispute_id": asked_for}, as_json))
    assert found == s.find_dispute_id(asked_for)
    assert run(pasted(files["1"], message, {}, as_json)) == found
    assert run(pasted(files["1"], json.dumps({"dispute_id": asked_for}), {"trigger.dispute_id": asked_for}, as_json)) == found
    case = read(client, READ % found)
    args = json.loads(run(pasted(files["2"], message, {"get_delivery_dispute_review": case, "find_the_dispute": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, SAVES % found, args, "dispute_id")
    reply = run(pasted(files["3"], message, {"get_delivery_dispute_review": case, "save_delivery_dispute_review": saved}, as_json))
    assert reply == s.render_reply(case, saved)


def test_pod_the_customers_statement_is_recorded_and_no_signature_is_judged(client):
    *_, args, saved, reply = pod_run(client, "POD-7301")
    assert [r["mark"] for r in args["rows"]] == ["yes", "yes", "recorded"]
    assert args["rows"][-1]["rule"] == "PD-7" and "\"nobody of ours signed for it\"" in args["rows"][-1]["what_the_records_show"]
    assert "the account \"the delivery never reached us; nobody of ours signed for it\"" in reply
    assert "recorded as the customer's account; no signature is judged" in reply


def test_pod_each_disputed_fact_has_its_answer_and_no_other_fact_a_row(client):
    *_, args, saved, reply = pod_run(client, "POD-7302")
    assert [(r["disputed_fact"], r["mark"]) for r in args["rows"]] == [("complete", "no"), ("undamaged", "yes")]
    assert "Complete: no. Undamaged: yes." in reply and "no signature is judged" not in reply


def test_pod_two_records_that_disagree_are_both_shown_and_settled_first(client):
    *_, args, saved, reply = pod_run(client, "POD-7304")
    assert "To settle first: on time, disagree." in reply and "neither is chosen" in reply


def test_pod_a_customer_with_no_list_is_rules_silent(client):
    *_, args, saved, reply = pod_run(client, "POD-7305")
    assert [r["mark"] for r in args["rows"]] == ["rules silent", "recorded"]


def test_pod_a_dispute_that_arrives_by_the_event_is_reviewed(client):
    """Not a test of tests.yaml: the first dispute that arrives, POD-7370, ends with a disputed fact no."""
    made = client.post("/admin/simulate/pod-dispute", headers=H).json()
    *_, args, saved, reply = pod_run(client, made["item_id"])
    assert args["proposal"] == "for the customer service team leader, a disputed fact no"


def test_pod_a_read_that_answers_a_fact_not_disputed_stops(client):
    case = read(client, READ % "POD-7302")
    case["disputed_facts"] = ["complete"]
    assert "does not answer each fact the customer disputes" in stopped(step(POD).checked_read, case, "POD-7302")
    case = read(client, READ % "POD-7301")
    case["statement_on_the_signature"] = None
    assert "statement about the signature" in stopped(step(POD).checked_read, case, "POD-7301")
