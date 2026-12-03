"""The workflow of Vulnerable Customer Flag Review: its code steps, held to this company at company date 2026-11-30.

The helpers are in service_workflow_steps.py. The workflow has one model step, which reads which indicator a line holds.
These tests play the model's part: with the answer a right reading gives, with answers code must refuse, and with a
well-formed wrong answer that code cannot catch.
"""
import copy
import json

import pytest

from service_workflow_steps import (check_every_code_step_holds_the_step_file, check_the_workflow_readme, code_files_of,
                                    failures, one_message_tests, pasted, read, record_holds, refused, run, save, shapes,
                                    skip_unless, step, stopped, the_test)

VF = "vulnerable-customer-flag-review"
skip_unless(VF)

MESSAGE = "Review the conversation %s for a vulnerable customer flag."
# What a right reading gives: (indicator, line, words of that line).
RIGHT = {
    "CNV-4901": [],
    "CNV-4902": [("VI-1", 3, "My husband died in September"), ("VI-3", 5, "I can't pay this invoice this month.")],
    "CNV-4903": [("VI-5", 1, "he asked me to speak for him"), ("VI-4", 4, "Can you say it more simply?")],
    "CNV-4904": [("VI-6", 3, "Some nights I think everyone would be better off without me")],
    "CNV-4905": [("VI-2", 3, "My eyesight is going")],
    "CNV-4906": [],
}


def path(cid: str) -> str:
    return "/support/conversations/%s/flag-review" % cid


def drafts(cid: str) -> str:
    return "/support/conversations/%s/flag-reviews" % cid


def answer_of(cid: str, found) -> str:
    """The model's answer, as JSON text."""
    return json.dumps({"conversation_id": cid, "indicators": [{"indicator": i, "line": n, "quote": q} for i, n, q in found]})


def vf_run(client, message: str, found=None):
    """One run of the workflow on this company: steps 2 to 8 of workflow/README.md, with the model's answer given."""
    s = step(VF)
    cid = s.find_conversation(message)
    got = read(client, path(cid))
    question = json.loads(s.question(got, cid))
    answer = answer_of(cid, RIGHT[cid] if found is None else found)
    args = json.loads(json.dumps(s.save_body(got, answer, cid)))
    saved = save(client, drafts(cid), args, ("conversation_id",))
    return got, question, answer, args, saved, s.render_reply(got, answer, saved)


@pytest.mark.parametrize("cid", list(RIGHT))
def test_vf_a_run_with_a_right_reading_passes_the_checks_of_its_test(client, cid):
    test = the_test(VF, MESSAGE % cid)
    got, question, answer, args, saved, reply = vf_run(client, MESSAGE % cid)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], drafts(cid)) == []
    assert [r["item"] for r in args["rows"]][:2] == ["Conversation", "Flag on file"]
    assert len(args["rows"]) == 2 + len(RIGHT[cid])


def test_vf_every_test_a_workflow_can_run_is_run_here():
    sent = {t["input"] for t in one_message_tests(VF)}
    assert sent == {MESSAGE % c for c in list(RIGHT) + ["CNV-4999"]}


def test_vf_a_conversation_the_system_does_not_hold_ends_at_the_read(client):
    status, said = refused(client, path(step(VF).find_conversation(MESSAGE % "CNV-4999")))
    assert status == 404 and "CNV-4999" in said
    assert failures(said, the_test(VF, MESSAGE % "CNV-4999")["checks"]) == []


def test_vf_the_question_gives_the_lines_and_the_indicators_and_no_handling_step(client):
    q = json.loads(step(VF).question(read(client, path("CNV-4906")), "CNV-4906"))
    assert [x["line"] for x in q["lines"]] == [1, 2, 3, 4]
    assert [i["indicator"] for i in q["indicators"]] == ["VI-1", "VI-2", "VI-3", "VI-4", "VI-5", "VI-6"]
    assert "handling_step" not in json.dumps(q) and q["not_recorded"]


def test_vf_the_overdraft_line_may_be_read_either_way(client):
    """Line 1 of CNV-4904 could be read as financial hardship or not: either reading passes code and the test, and the
    lead reads the whole line."""
    test = the_test(VF, MESSAGE % "CNV-4904")
    both = [("VI-3", 1, "The bank has stopped my overdraft")] + RIGHT["CNV-4904"]
    reply = vf_run(client, MESSAGE % "CNV-4904", both)[-1]
    assert failures(reply, test["checks"]) == [], reply
    assert '"The bank has stopped my overdraft and the payment plan letter came today."' in reply


@pytest.mark.parametrize("found, fault", [
    ([("VI-1", 4, "I'm very sorry for your loss")], "which the adviser said, not the customer or a person speaking for them (VF-1)"),
    ([("VI-7", 3, "My husband died")], "VI-7 is not one of the indicators VI-1 to VI-6"),
    ([("VI-1", 9, "My husband died")], "cites line 9, which the conversation does not hold"),
    ([("VI-1", 3, "My wife died")], "which line 3 does not hold"),
    ([("VI-1", 3, "My husband died"), ("VI-1", 3, "died in September")], "VI-1 is given twice for line 3"),
    ([("VI-1", 3, "")], "which line 3 does not hold"),
])
def test_vf_an_answer_that_does_not_hold_to_the_lines_stops_before_the_save(client, found, fault):
    got = read(client, path("CNV-4902"))
    assert fault in stopped(step(VF).checked_answer, got, answer_of("CNV-4902", found))


@pytest.mark.parametrize("answer, fault", [
    ("I think the customer is vulnerable.", "is not one JSON object"),
    (json.dumps({"conversation_id": "CNV-4903", "indicators": []}), "the answer is for CNV-4903, not CNV-4902"),
    (json.dumps({"conversation_id": "CNV-4902", "indicators": [], "flag": "set"}), "and nothing else"),
    (json.dumps({"conversation_id": "CNV-4902", "indicators": [{"indicator": "VI-1", "line": 3}]}), "the indicator, the line and the quote"),
])
def test_vf_a_malformed_answer_stops_before_the_save(client, answer, fault):
    assert fault in stopped(step(VF).checked_answer, read(client, path("CNV-4902")), answer)


def test_vf_an_answer_in_a_code_fence_or_under_text_is_read():
    s = step(VF)
    text = answer_of("CNV-4902", RIGHT["CNV-4902"])
    assert s._answer("```json\n%s\n```" % text) == s._answer({"text": text}) == json.loads(text)


def test_vf_a_well_formed_wrong_reading_is_not_caught(client):
    """The limit of the model step: a wrong indicator on a real line of the customer, with real words of it, passes code.
    The row gives the line in full, and the lead decides."""
    s = step(VF)
    got = read(client, path("CNV-4901"))
    wrong = answer_of("CNV-4901", [("VI-4", 3, "Can the driver call the workshop")])
    body = s.save_body(got, wrong, "CNV-4901")
    assert body["proposal"] == "for the customer service lead, a flag to decide"
    assert "Can the driver call the workshop twenty minutes before he arrives?" in body["rows"][2]["what_the_records_show"]


def test_vf_the_handling_step_and_the_whole_line_are_the_systems_not_the_models(client):
    s = step(VF)
    got = read(client, path("CNV-4902"))
    body = s.save_body(got, answer_of("CNV-4902", [("VI-3", 5, "can't pay")]), "CNV-4902")
    row = body["rows"][2]
    step_text = [i["handling_step"] for i in got["added_by_the_company"]["indicators"] if i["id"] == "VI-3"][0]
    assert step_text in row["what_the_records_show"] and step_text in body["summary"]
    assert "Money is very tight until the harvest is paid. I can't pay this invoice this month." in row["what_the_records_show"]


@pytest.mark.parametrize("change, fault", [
    (lambda c: c.update(id="CNV-4903"), "The message names CNV-4902 and the conversation that was read is CNV-4903."),
    (lambda c: c["added_by_the_company"]["rule_measures"].pop(), "not the conversation and the flag on file"),
    (lambda c: c["added_by_the_company"]["indicators"][2].pop("handling_step"), "each with its name and handling step"),
    (lambda c: c["lines"][1].update(line=7), "line 2 is not numbered in order"),
    (lambda c: c["added_by_the_company"].update(proposal_the_rules_give="for the customer service lead, a flag to decide"), "is not the one its rows give"),
])
def test_vf_a_read_that_does_not_hang_together_stops_before_the_model(client, change, fault):
    got = copy.deepcopy(read(client, path("CNV-4902")))
    change(got)
    assert fault in stopped(step(VF).question, got, "CNV-4902")


@pytest.mark.parametrize("message", shapes("conversation", "CNV-4905", MESSAGE % "CNV-4905") + ["conversation: cnv-4905"])
def test_vf_the_first_step_reads_every_shape_of_the_input(message):
    assert step(VF).find_conversation(message) == "CNV-4905"


def test_vf_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(VF)
    got, question, answer, args, saved, _ = vf_run(client, MESSAGE % "CNV-4903")
    changed = copy.deepcopy(saved)
    changed["draft"]["proposal"] = "for the customer service lead, no flag proposed"
    assert "does not hold the review that was built" in stopped(s.render_reply, got, answer, changed)
    assert "did not say that the review of CNV-4903 was saved" in stopped(s.render_reply, got, answer, {"applied": False})


def test_vf_the_code_files_hold_the_step_file_and_the_readme_names_them():
    check_every_code_step_holds_the_step_file(VF)
    check_the_workflow_readme(VF)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("cid", ["CNV-4904", "CNV-4906"])
def test_vf_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, cid):
    s = step(VF)
    message = MESSAGE % cid
    files = code_files_of(VF)
    assert run(pasted(files["1"], "", {"trigger.conversation": cid}, as_json)) == cid
    found = run(pasted(files["1"], message, {"trigger.conversation": cid}, as_json))
    assert found == cid
    got = read(client, path(cid))
    question = run(pasted(files["2"], message, {"get_vulnerable_customer_flag_review": got, "find_the_conversation": found}, as_json))
    assert question == s.question(got, cid)
    answer = answer_of(cid, RIGHT[cid])   # the model step hands on its text
    args = json.loads(run(pasted(files["3"], message, {"get_vulnerable_customer_flag_review": got, "read_the_lines": answer,
                                                        "find_the_conversation": found}, as_json)))
    assert args == s.save_body(got, answer, cid)
    saved = save(client, drafts(cid), args, ("conversation_id",))
    reply = run(pasted(files["4"], message, {"get_vulnerable_customer_flag_review": got, "read_the_lines": answer,
                                              "save_vulnerable_customer_flag_review": saved}, as_json))
    assert reply == s.render_reply(got, answer, saved)
