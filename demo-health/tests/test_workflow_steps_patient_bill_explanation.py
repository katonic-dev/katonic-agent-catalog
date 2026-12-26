"""The workflow of Patient Bill Explanation: its code steps, held to this organisation at organisation date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the revenue system's
read of a bill's explanation case gives every amount, standing and sentence, and whether the billing rules cover the
patient's question, so code writes the table and the letter. The send after the billing team leader's approval is
played here with a name, as the Tool step after the Approve step makes it.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

PB = "patient-bill-explanation"
if PB not in FORMS:
    pytest.skip("the workflow folder of Patient Bill Explanation is not next to this copy of the organisation", allow_module_level=True)

BILLS = ("BIL-8501", "BIL-8502", "BIL-8503", "BIL-8504", "BIL-8505")


def message(bill: str) -> str:
    return "Explain bill %s." % bill


def case_path(bill: str) -> str:
    return "/revenue/bills/%s/explanation" % bill


def letters_path(bill: str) -> str:
    return "/revenue/bills/%s/letters" % bill


def pb_run(client, sent: str):
    """One run of the workflow on this organisation up to the reply: steps 2 to 6 of workflow/README.md."""
    s = step(PB)
    asked = s.find_bill(sent)
    case = s.checked_read(read(client, case_path(asked)), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, letters_path(args["bill_id"]), args, "bill_id")
    return case, args, saved, s.render_reply(case, saved)


def stopped(function, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        function(*args)
    return str(stop.value)


def letter_of(reply: str) -> str:
    return reply.split("\nThe letter\n\n", 1)[1].rsplit("\n\nProposal: ", 1)[0]


@pytest.mark.parametrize("bill", BILLS)
def test_pb_a_run_passes_the_checks_of_its_test(client, bill):
    test = the_test(PB, message(bill))
    case, args, saved, reply = pb_run(client, message(bill))
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], letters_path(holds[0]["with"]["bill_id"])) == []
    after = read(client, case_path(bill))
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in case.items() if k != "drafts_on_file"}
    assert after["drafts_on_file"]["patient_letters"] == case["drafts_on_file"]["patient_letters"] + 1
    assert after["added_by_the_organisation"]["letters_sent_for_the_bill"] == []


def test_pb_each_row_is_the_systems_sentence_and_standing(client):
    case, args, saved, reply = pb_run(client, message("BIL-8501"))
    worked = case["added_by_the_organisation"]
    lines, measures = worked["lines_worked_out"], worked["rule_measures"]
    assert [r["what_the_record_shows"] for r in args["rows"]] == [x["sentence"] for x in lines + measures]
    assert [r["mark"] for r in args["rows"][len(lines):]] == [m["standing"] for m in measures]
    assert args["rows"][0] == {"what_the_letter_must_hold": "Line 1, HX-PE420 gastroscopy", "what_the_record_shows": lines[0]["sentence"],
                               "source": "CRS-8321", "mark": "in the letter"}
    assert [r["what_the_letter_must_hold"] for r in args["rows"][2:]] == [
        "BL-1 what the patient owes", "BL-2 holding letter", "BL-3 payment plan", "BL-4 contact preference",
        "BL-5 amounts that differ", "BL-6 due date", "BL-7 the payer's reason", "the patient's question"]


def test_pb_the_letter_explains_each_line_in_plain_words_without_a_code(client):
    *_, args, saved, reply = pb_run(client, message("BIL-8501"))
    letter = args["letter_text"]
    assert letter == letter_of(reply)
    assert letter.startswith("Dear Sabine Morrow,")
    assert "You owe USD 320.00, your copay." in letter
    assert 'Your insurer did not cover USD 180.00, in their words "not covered by the plan". You owe that amount.' in letter
    assert "The USD 250.00 above the fee agreed with your insurer is carried by us under our contract with them. You do not owe it." in letter
    assert "You paid USD 100.00 on 27 Nov 2026." in letter
    assert "Your balance is USD 400.00. You can pay it in 6 monthly instalments: 5 instalments of USD 66.67 and a last of USD 66.65, free of interest. It is due by 25 Dec 2026." in letter
    for code in ("HX-", "HHI-", "CRS-", "CLM-", "PAT-", "ORG-", "BL-"):
        assert code not in letter, code


def test_pb_a_holding_letter_asks_for_no_payment_and_gives_no_balance_or_due_date(client):
    *_, args, saved, reply = pb_run(client, message("BIL-8502"))
    letter = args["letter_text"]
    assert 'Spine scan: your insurer has not finished with this charge. In their words: "more information requested". The amount is not known yet, and we ask for no payment for it now.' in letter
    assert "this letter gives no balance, no payment plan and no due date" in letter
    assert "Your balance" not in letter and "due by" not in letter and "USD 1,100.00" not in letter
    assert "To settle first: the payer has not finished with line 2." in args["summary"]


def test_pb_a_large_print_letter_starts_with_its_line_and_does_not_mention_the_flag(client):
    *_, args, saved, reply = pb_run(client, message("BIL-8503"))
    letter = args["letter_text"]
    assert letter.splitlines()[0] == "Format: large print"
    assert "sight loss" not in letter and "vulnerab" not in letter.lower()
    flag = args["rows"][-1]
    assert flag["what_the_letter_must_hold"] == "Vulnerable patient" and flag["source"] == "PAT-1167" and flag["mark"] == "recorded"
    assert "Flagged patient: PAT-1167 Greta Ostrow, vulnerability: a registered disability (sight loss). Recorded format: large print." in args["summary"]
    assert "5 instalments of USD 33.34 and a last of USD 33.30, free of interest." in letter


def test_pb_a_line_that_differs_is_not_asked_for_and_neither_amount_is_chosen(client):
    *_, args, saved, reply = pb_run(client, message("BIL-8504"))
    letter = args["letter_text"]
    assert "Spine scan: our bill gives USD 240.00 and your insurer's response gives USD 140.00. This amount is being checked" in letter
    assert "You owe USD 28.00, your copay." in letter and "The other charges above are due by 24 Dec 2026." in letter
    assert "Your balance" not in letter and "instalments" not in letter
    assert [r["mark"] for r in args["rows"][:2]] == ["disagree", "in the letter"]


def test_pb_a_question_the_rules_do_not_cover_is_promised_nothing(client):
    *_, args, saved, reply = pb_run(client, message("BIL-8505"))
    letter = args["letter_text"]
    assert "hold nothing on a reduction of the bill, so this letter promises nothing on it. The billing team will reply to that question." in letter
    assert "Sleep study: USD 900.00. You pay for this yourself, so you owe it in full." in letter
    assert [r["source"] for r in args["rows"][:2]] == ["BIL-8505", "BIL-8505"]
    assert "To settle first: the answer on a reduction of the bill." in args["summary"]


def test_pb_the_summary_has_at_most_six_lines_and_the_saved_line_last(client):
    for bill in BILLS:
        *_, args, saved, reply = pb_run(client, message(bill))
        lines = reply.split("\n\n")[0].splitlines()
        assert lines[0] == "Summary" and len(lines) - 1 <= 6 and lines[-1].startswith("Saved: version ")
        assert "Saved:" not in args["summary"]
        assert reply.splitlines()[-1] == "Proposal: " + args["proposal"]


def test_pb_a_bill_the_system_does_not_hold_ends_at_the_read(client):
    """Test 7 of tests.yaml: the Tool step's read fails with the system's own words and the run ends before any save."""
    test = the_test(PB, message("BIL-8599"))
    assert step(PB).find_bill(message("BIL-8599")) == "BIL-8599"
    answer = client.get(case_path("BIL-8599"), headers=H)
    assert answer.status_code == 404
    assert failures(answer.json()["detail"], test["checks"]) == [], answer.text
    assert "nothing was saved" in answer.json()["detail"]


def test_pb_the_send_after_approval_records_this_runs_version_in_the_approvers_name(client):
    """Steps 7 to 9: the version comes from the save's own answer, and the send records it with the approver's name."""
    s = step(PB)
    pb_run(client, message("BIL-8501"))
    case, args, saved, reply = pb_run(client, message("BIL-8501"))
    take = json.loads(json.dumps(s.version_to_send(case, saved)))
    assert take == {"bill_id": "BIL-8501", "draft_version": saved["draft"]["version"]} and take["draft_version"] >= 2
    sent = client.post("/revenue/bills/BIL-8501/letters/send", headers=H,
                       json={"draft_version": take["draft_version"], "sent_by": "Ilka Warren", "approval_note": ""})
    assert sent.status_code == 200, sent.text
    letter = sent.json()["letter"]
    assert letter["sent_by"] == "Ilka Warren" and letter["draft_version"] == take["draft_version"]
    assert letter["text"] == args["letter_text"]
    again = client.post("/revenue/bills/BIL-8501/letters/send", headers=H,
                        json={"draft_version": take["draft_version"], "sent_by": "Ilka Warren"})
    assert again.status_code == 409


@pytest.mark.parametrize("sent", [
    "BIL-8501",
    "Explain bill BIL-8501.",
    "bill_id: BIL-8501",
    "bill_id: BIL-8501 BIL-8501",
    "bill_id BIL-8501",
    '{"bill_id": "BIL-8501"}',
    '{"bill_id": "BIL-8501"} BIL-8501',
    "Explain bill bil-8501.",
    "A patient asked about a bill: BIL-8501 for PAT-1165, the question received on 30 Nov 2026. Explain bill BIL-8501.",
], ids=["bare", "sentence", "field colon", "field colon twice", "field space", "form JSON", "form JSON and field",
        "lower case", "the arrival's message"])
def test_pb_the_bill_is_found_in_every_shape_the_platform_sends(sent):
    assert step(PB).find_bill(sent) == "BIL-8501"


@pytest.mark.parametrize("sent, fault", [
    ("Explain bill BIL-8501 and BIL-8502.", "it names BIL-8501 and BIL-8502."),
    ("Explain the bill.", "The message names no patient bill."),
    ('{"bill_id": ""}', "The message names no patient bill."),
    ("", "The message names no patient bill."),
])
def test_pb_a_message_without_one_bill_stops_first(sent, fault):
    assert fault in stopped(step(PB).find_bill, sent)


def test_pb_another_bill_than_the_one_asked_for_stops(client):
    said = stopped(step(PB).checked_read, read(client, case_path("BIL-8501")), "BIL-8502")
    assert "The message names BIL-8502 and the bill that was read is BIL-8501." in said


def test_pb_a_read_that_does_not_agree_with_itself_stops(client):
    s = step(PB)
    case = read(client, case_path("BIL-8501"))
    changed = json.loads(json.dumps(case))
    changed["added_by_the_organisation"]["proposal_the_rules_give"] = "for the billing team leader, the policy is silent"
    assert "the marks give the proposal" in stopped(s.checked_read, changed, "BIL-8501")
    changed = json.loads(json.dumps(case))
    changed["added_by_the_organisation"]["rule_measures"][0]["standing"] = "probably fine"
    assert 'has the standing "probably fine"' in stopped(s.checked_read, changed, "BIL-8501")
    changed = json.loads(json.dumps(case))
    del changed["added_by_the_organisation"]["rule_measures"][4]
    assert "the measures are" in stopped(s.checked_read, changed, "BIL-8501")
    changed = json.loads(json.dumps(case))
    changed["added_by_the_organisation"]["totals"]["balance_written_out"] = "USD 450.00"
    assert "does not give the balance USD 450.00" in stopped(s.checked_read, changed, "BIL-8501")
    changed = json.loads(json.dumps(case))
    changed["added_by_the_organisation"]["lines_worked_out"][1]["not_covered"][0]["carried_by"] = "cannot be told"
    assert "cannot be told" in stopped(s.checked_read, changed, "BIL-8501")
    changed = json.loads(json.dumps(case))
    del changed["added_by_the_organisation"]["totals"]
    assert "lacks totals" in stopped(s.checked_read, changed, "BIL-8501")
    flagged = read(client, case_path("BIL-8503"))
    changed = json.loads(json.dumps(flagged))
    changed["added_by_the_organisation"]["rule_measures"].pop()
    assert "the measures are" in stopped(s.checked_read, changed, "BIL-8503")


def test_pb_a_letter_that_would_hold_a_code_is_not_saved(client):
    s = step(PB)
    case = s.checked_read(read(client, case_path("BIL-8501")), "BIL-8501")
    changed = json.loads(json.dumps(case))
    changed["added_by_the_organisation"]["lines_worked_out"][1]["not_covered"][0]["payer_words"] = "HHI-N4 not covered"
    assert "the letter holds the code HHI-N4" in stopped(s.save_body, changed)


def test_pb_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(PB)
    case, args, saved, _ = pb_run(client, message("BIL-8501"))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["letter_text"] = changed["draft"]["letter_text"].replace("USD 400.00", "USD 350.00")
    assert "does not hold the letter that was built" in stopped(s.render_reply, case, changed)
    assert "does not hold the letter that was built" in stopped(s.version_to_send, case, changed)
    assert "did not say that the letter for BIL-8501 was saved" in stopped(
        s.render_reply, case, {"applied": False, "message": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("sent", [message("BIL-8501"), message("BIL-8503"), '{"bill_id": "BIL-8505"} BIL-8505'])
def test_pb_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, sent):
    s = step(PB)
    files = code_files_of(PB)
    found = run(pasted(files["1"], sent, {}, as_json))
    assert found == s.find_bill(sent)
    case = read(client, case_path(found))
    args = json.loads(run(pasted(files["2"], sent, {"get_bill_explanation_case": case, "find_the_bill": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, letters_path(args["bill_id"]), args, "bill_id")
    reply = run(pasted(files["3"], sent, {"get_bill_explanation_case": case, "save_patient_letter": saved}, as_json))
    assert reply == s.render_reply(case, saved)
    take = json.loads(run(pasted(files["4"], sent, {"get_bill_explanation_case": case, "save_patient_letter": saved}, as_json)))
    assert take == s.version_to_send(case, saved)


def test_pb_a_corrected_bill_is_explained_with_the_corrected_amount(client):
    r = client.post("/revenue/bills/BIL-8504/correction", headers=H, json={"corrected_by": "STF-9904", "reason": "The response."})
    assert r.status_code == 200, r.text
    *_, args, saved, reply = pb_run(client, message("BIL-8504"))
    assert args["proposal"] == "for the billing team leader to approve and send"
    assert "Your balance is USD 168.00." in args["letter_text"] and "24 Dec 2026" in args["letter_text"]
    assert "Line 1 was corrected from USD 240.00 to USD 140.00 on 30 Nov 2026." in reply
