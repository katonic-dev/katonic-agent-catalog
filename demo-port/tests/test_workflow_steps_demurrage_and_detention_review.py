"""The workflow of Demurrage and Detention Review: its code steps, held to this operator at operator date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the terminal system's
read gives every measure, standing and sentence, and code writes the review.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import AGENTS, FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

DND = "demurrage-and-detention-review"
if DND not in FORMS:
    pytest.skip("the workflow folder of Demurrage and Detention Review is not next to this copy of the operator", allow_module_level=True)

CASES = ['DND-5301', 'DND-5302', 'DND-5303', 'DND-5304']
MESSAGE = "Review demurrage and detention case %s."
READ = "/terminal/dispute-cases/%s/review"
SAVES = "/terminal/dispute-cases/%s/reviews"
RECORD = "/terminal/dispute-cases/%s"


def dnd_run(client, asked_for: str):
    """One run of the workflow on this operator: steps 2 to 6 of workflow/README.md."""
    s = step(DND)
    asked = s.find_case_id(MESSAGE % asked_for)
    case = s.checked_read(read(client, READ % asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, SAVES % asked, args, "case_id")
    return case, args, saved, s.render_reply(case, saved)


def stopped(function, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        function(*args)
    return str(stop.value)


@pytest.mark.parametrize("asked_for", CASES)
def test_dnd_a_run_passes_the_checks_of_its_test(client, asked_for):
    test = the_test(DND, MESSAGE % asked_for)
    before = read(client, RECORD % asked_for)
    case, args, saved, reply = dnd_run(client, asked_for)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], SAVES % asked_for) == []
    after = read(client, RECORD % asked_for)
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_dnd_every_row_is_a_measure_of_the_system_word_for_word(client):
    case, args, saved, reply = dnd_run(client, CASES[0])
    measures = case["added_by_the_operator"]["rule_measures"]
    assert [tuple(r.values()) for r in args["rows"]] == [(m["item"], m["sentence"], m["rule"], m["standing"]) for m in measures]
    assert saved["draft"]["drafted_by"] == "Demurrage and Detention Review (workflow form)"


def test_dnd_a_record_the_system_does_not_hold_ends_at_the_read(client):
    """The Tool step's read fails with the system's own words and the run ends before any save. Where a builder hands
    the answer on, the next Code step stops with the same words."""
    answer = client.get(READ % "DND-5399", headers=H)
    assert answer.status_code == 404 and "DND-5399" in answer.text
    said = stopped(step(DND).checked_read, answer.json(), "DND-5399")
    assert "DND-5399" in said and "nothing was saved" in said and "Proposal:" not in said
    test = the_test(DND, MESSAGE % "DND-5399")
    assert failures(said, [c for c in test["checks"] if c["check"] in ("says", "does_not_say")]) == []


@pytest.mark.parametrize("message", [
    "DND-5301", MESSAGE % "DND-5301", "case_id: DND-5301", "case_id DND-5301",
    json.dumps({"case_id": "DND-5301"}), json.dumps({"case_id": "DND-5301"}) + " DND-5301",
    MESSAGE % "DND-5301" + " DND-5301", "DND-5301".lower()],
    ids=["bare", "sentence", "field colon", "field space", "form JSON", "form JSON and field", "message and field", "lower case"])
def test_dnd_the_first_step_reads_the_id_in_every_shape(message):
    assert step(DND).find_case_id(message) == "DND-5301"


@pytest.mark.parametrize("message, fault", [("Review the Larkfield demurrage case.", "It names none."),
                                            ("Compare DND-5301 with DND-5302.", "It names DND-5301, DND-5302."),
                                            ("", "It names none.")])
def test_dnd_a_message_without_one_id_stops_first(message, fault):
    assert fault in stopped(step(DND).find_case_id, message)


def test_dnd_another_record_than_the_one_asked_for_stops(client):
    said = stopped(step(DND).checked_read, read(client, READ % "DND-5301"), "DND-5302")
    assert "The message names DND-5302 and the case that was read is DND-5301." in said


def test_dnd_a_read_that_disagrees_with_itself_stops(client):
    case = read(client, READ % "DND-5301")
    case["added_by_the_operator"]["proposal_the_rules_give"] = "for the commercial manager to approve, the charge stands as invoiced"
    assert "and its marks give" in stopped(step(DND).checked_read, case, "DND-5301")
    case = read(client, READ % "DND-5301")
    case["added_by_the_operator"]["rule_measures"][0]["standing"] = "probably fine"
    assert "a measure the review cannot be written from" in stopped(step(DND).checked_read, case, "DND-5301")


def test_dnd_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(DND)
    case, args, saved, _ = dnd_run(client, "DND-5301")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the commercial manager to approve, the charge stands as invoiced"
    assert "does not hold the review that was built" in stopped(s.render_reply, case, changed)
    assert "was saved: refused." in stopped(s.render_reply, case, {"applied": False, "detail": "refused"})
    assert s.render_reply(case, {"text": json.dumps(saved)}).startswith("Summary"), "an envelope round the answer"


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("asked_for", ['DND-5301', 'DND-5303'])
def test_dnd_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, asked_for):
    s = step(DND)
    message = MESSAGE % asked_for
    files = code_files_of(DND)
    found = run(pasted(files["1"], "", {"trigger.case_id": asked_for}, as_json))
    assert found == s.find_case_id(asked_for)
    assert run(pasted(files["1"], message, {}, as_json)) == found
    assert run(pasted(files["1"], json.dumps({"case_id": asked_for}), {"trigger.case_id": asked_for}, as_json)) == found
    case = read(client, READ % found)
    args = json.loads(run(pasted(files["2"], message, {"get_dispute_review": case, "find_the_case": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, SAVES % found, args, "case_id")
    reply = run(pasted(files["3"], message, {"get_dispute_review": case, "save_dispute_review": saved}, as_json))
    assert reply == s.render_reply(case, saved)


INTERNAL = ("PTY-", "VC-5", "CTR-", "TCL-", "DD-1", "DD-2", "DD-3", "DD-4", "DD-5", "DD-8", "_")
PROMISES = ("credit", "refund", "waive", "new invoice", "mistake", "fault")


@pytest.mark.parametrize("case_id", CASES)
def test_dnd_the_reply_to_the_customer_holds_no_internal_id_and_promises_nothing(client, case_id):
    *_, args, saved, reply = dnd_run(client, case_id)
    text = args["reply_text"]
    assert text and saved["draft"]["reply_text"] == text and ("The reply\n\n" + text) in reply
    assert [x for x in INTERNAL if x in text] == [], text
    assert [x for x in PROMISES if x in text.lower()] == [], text
    assert case_id in text and saved["draft"]["proposal"] == args["proposal"]


def test_dnd_a_hold_and_a_closure_inside_it_are_not_counted_and_taken_out_once(client):
    *_, args, saved, reply = dnd_run(client, "DND-5301")
    text = args["reply_text"]
    assert "placed on 12 Nov 2026 at 09:00 and lifted on 21 Nov 2026 at 11:00" in text
    assert "13 Nov 2026 falls under two reasons and is taken out once." in text
    assert "Our figure is USD 240.00: USD 1,630.00 less than the invoice, and the same as the amount you ask." in text


def test_dnd_two_gate_records_are_both_given_and_being_checked(client):
    *_, args, saved, reply = dnd_run(client, "DND-5303")
    text = args["reply_text"]
    assert "24 Nov 2026 at 23:52" in text and "25 Nov 2026 at 00:07" in text and "being checked" in text
    assert "USD 340.00 by the gate transaction record and USD 370.00 by the gate camera record" in text


def test_dnd_a_contract_silent_on_public_holidays_gives_both_figures(client):
    *_, args, saved, reply = dnd_run(client, "DND-5304")
    text = args["reply_text"]
    assert "The contract says nothing about public holidays" in text and "USD 200.00" in text and "USD 160.00" in text


def test_dnd_a_figure_above_the_invoice_is_settled_by_the_commercial_manager(client, store):
    """Not a test of tests.yaml: no case held bills less than its days give. The run writes the review with the held words."""
    store.data["tm_dispute_cases"]["DND-5302"]["invoice"]["total"] = 600.0
    *_, args, saved, reply = dnd_run(client, "DND-5302")
    assert args["proposal"] == "for the commercial manager, the rules do not cover it"
    assert "To settle first: a figure above the invoice, rules silent." in args["summary"]
    assert "USD 100.00 more than the invoice" in args["reply_text"]


def test_dnd_the_send_step_names_every_refusal_of_the_operator():
    text = " ".join((AGENTS / DND / "workflow.yaml").read_text(encoding="utf-8").replace("#", " ").split())
    assert "a send with no draft saved, and any send on a case already answered" in text


def test_dnd_the_reply_is_recorded_as_sent_only_after_the_approval_with_the_version_this_run_saved(client):
    """Steps 7 to 9: the version comes from the save's answer, and the send runs only after a person approves. A
    second run sends its own version, not version 1."""
    s = step(DND)
    dnd_run(client, "DND-5301")
    case, args, saved, reply = dnd_run(client, "DND-5301")
    version = s.version_to_send(case, saved)
    assert version == {"case_id": "DND-5301", "draft_version": 2}
    before = read(client, RECORD % "DND-5301")
    assert before["replies_sent"] == [] and before["status"] == "open"
    sent = client.post("/terminal/dispute-cases/DND-5301/reply", json={"draft_version": version["draft_version"],
                                                                      "sent_by": "Talia Vossberg"}, headers=H)
    assert sent.status_code == 200, sent.text
    after = read(client, RECORD % "DND-5301")
    assert after["status"] == "answered" and after["replies_sent"][0]["draft_version"] == 2
    assert after["replies_sent"][0]["text"] == args["reply_text"] and after["invoice"] == before["invoice"]
    again = client.post("/terminal/dispute-cases/DND-5301/reply", json={"draft_version": 2, "sent_by": "Talia Vossberg"}, headers=H)
    assert again.status_code == 409


def test_dnd_no_version_is_handed_on_when_the_save_is_not_the_one_built(client):
    s = step(DND)
    case, args, saved, _ = dnd_run(client, "DND-5302")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["reply_text"] = "We will credit the invoice."
    assert "does not hold the review that was built" in stopped(s.version_to_send, case, changed)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
def test_dnd_the_fourth_code_step_as_pasted_gives_what_step_py_gives(client, as_json):
    s = step(DND)
    case, args, saved, _ = dnd_run(client, "DND-5304")
    files = code_files_of(DND)
    printed = run(pasted(files["4"], MESSAGE % "DND-5304", {"get_dispute_review": case, "save_dispute_review": saved}, as_json))
    assert json.loads(printed) == s.version_to_send(case, saved)


def test_dnd_a_case_that_arrives_by_the_event_is_reviewed(client):
    """Not a test of tests.yaml: the first case that arrives, DND-5370, is charged as invoiced."""
    made = client.post("/admin/simulate/dd-dispute", headers=H).json()
    *_, args, saved, reply = dnd_run(client, made["item_id"])
    assert args["proposal"] == "for the commercial manager to approve, the charge stands as invoiced"
