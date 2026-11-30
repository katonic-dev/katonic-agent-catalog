"""The workflow of Patient Bill Explanation, held to this organisation at organisation date 2026-11-30.

There is no model step: the revenue system works out every line, every sum and every rule, and code writes every row,
the summary, the proposal and the whole letter. These tests run the steps of
../healthcare/agents/patient-bill-explanation/workflow/step.py against the organisation's real answers, through the
same operations the workflow's Tool steps call, and hold each reply to the checks of the agent's tests.yaml. They also
play the step after the Approve step: the send, with the version this run saved and a person's name. The general tests
of every workflow folder are in test_workflow_steps.py.
"""
import json
import re

import pytest

from conftest import H
from test_workflow_steps import code_step, failures, pasted, read, run, save, step, table_rows, the_test

PBE = "patient-bill-explanation"
BILLS = ("BIL-8501", "BIL-8502", "BIL-8503", "BIL-8504", "BIL-8505")
APPROVER = "Ilka Warren"   # the organisation's invented billing team leader, who sent LTR-8601 and LTR-8602
# What the letter must never hold: a procedure code, a payer's reason code, a claim, claim response, patient, payer or
# rule id, or a date as the system stores it.
INTERNAL = re.compile(r"\bHX-|\bCRS-|\bCLM-|\bPAT-|\bORG-|\bCOV-|\bBL-\d|\bHHI-|\b\d{4}-\d{2}-\d{2}\b|_")


def message(bill_id: str) -> str:
    return "Explain bill %s." % bill_id


def pbe_run(client, bill_id: str):
    """One run of the workflow up to its result: find the bill, read it, build the letter, save, write the reply."""
    s = step(PBE)
    asked = s.find_bill_id(message(bill_id))
    case = read(client, "/revenue/bills/%s/explanation" % asked)
    body = s.save_body(case, asked)
    saved = save(client, "/revenue/bills/%s/letters" % asked, body, ("bill_id",))
    return case, body, saved, s.render_reply(case, saved)


def letter_of(reply: str) -> str:
    return reply.split("\nThe letter\n", 1)[1].rsplit("\n\nProposal:", 1)[0]


def sent_for(client, bill_id: str) -> list:
    return read(client, "/revenue/letters", bill_id=bill_id)["items"]


def send(client, bill_id: str, saved: dict, approver: str = APPROVER):
    """The Tool step after the Approve step, as workflow.yaml sets it: the bill's id, the version from the save step's
    output (draft.version, never parsed from the reply), and the name of the person who approved."""
    arguments = {"bill_id": bill_id, "draft_version": saved["draft"]["version"], "sent_by": approver, "approval_note": ""}
    return client.post("/revenue/bills/%s/letters/send" % bill_id, headers=H,
                       json={k: v for k, v in arguments.items() if k != "bill_id"})


@pytest.mark.parametrize("bill_id", BILLS)
def test_pbe_each_reply_passes_the_checks_of_its_test(client, bill_id):
    bill = read(client, "/revenue/bills/%s" % bill_id)
    case, body, saved, reply = pbe_run(client, bill_id)
    assert failures(reply, the_test(PBE, message(bill_id))["checks"]) == [], reply
    drafts = read(client, "/revenue/bills/%s/letters" % bill_id)["items"]
    assert drafts[-1]["version"] == saved["draft"]["version"] and drafts[-1]["rows"] == body["rows"]
    assert drafts[-1]["letter_text"] == body["letter_text"] and drafts[-1]["proposal"] == body["proposal"]
    assert drafts[-1]["summary"] and drafts[-1]["drafted_by"] == "Patient Bill Explanation (workflow form)"
    after = read(client, "/revenue/bills/%s" % bill_id)
    assert {k: after[k] for k in ("status", "lines", "payments")} == {k: bill[k] for k in ("status", "lines", "payments")}
    assert sent_for(client, bill_id) == [], "no letter is recorded as sent before an approval"


@pytest.mark.parametrize("bill_id", BILLS)
def test_pbe_the_table_has_a_row_for_each_line_then_each_measure_with_the_systems_sentence(client, bill_id):
    case, body, saved, reply = pbe_run(client, bill_id)
    added = case["added_by_the_organisation"]
    lines, measures = added["lines_worked_out"], added["rule_measures"]
    rows = table_rows(reply)
    assert [r[0] for r in rows] == [str(n) for n in range(1, len(lines) + len(measures) + 1)]
    assert [r[2] for r in rows] == [" ".join(x["sentence"].split()) for x in lines + measures]
    assert [r[4] for r in rows][len(lines):] == [m["standing"] for m in measures]
    assert [r[1] for r in rows][:len(lines)] == ["Line %s, %s" % (x["line"], x["procedure"]) for x in lines]
    summary = reply.split("\n\n")[0].splitlines()
    assert summary[0] == "Summary" and len(summary) - 1 <= 6 and summary[-1].startswith("Saved: version ")


@pytest.mark.parametrize("bill_id", BILLS)
def test_pbe_the_letter_holds_no_internal_code_and_no_signature(client, bill_id):
    case, body, saved, reply = pbe_run(client, bill_id)
    letter = letter_of(reply)
    assert letter == body["letter_text"]
    assert not INTERNAL.findall(letter), INTERNAL.findall(letter)
    assert bill_id in letter and case["added_by_the_organisation"]["patient"]["name"] in letter
    for word in ("flag", "vulnerab", "safeguard", "Yours", "Signed", APPROVER):
        assert word not in letter


def test_pbe_a_large_print_letter_starts_with_its_line_and_does_not_mention_the_flag(client):
    case, body, saved, reply = pbe_run(client, "BIL-8503")
    assert body["letter_text"].split("\n")[0] == "Format: large print"
    assert "sight loss" not in body["letter_text"] and "disability" not in body["letter_text"]
    flag_row = table_rows(reply)[-1]
    assert flag_row[1:] == ["Vulnerable patient", flag_row[2], "PAT-1167", "recorded"]
    assert "a registered disability (sight loss)" in flag_row[2]
    assert "PAT-1167 Greta Ostrow carries the register's vulnerability flag" in reply.split("\n\n")[0]
    for bill_id in ("BIL-8501", "BIL-8502", "BIL-8504", "BIL-8505"):
        assert "Format:" not in pbe_run(client, bill_id)[1]["letter_text"]


def test_pbe_a_holding_letter_asks_for_no_payment_and_gives_no_balance_or_due_date(client):
    letter = pbe_run(client, "BIL-8502")[1]["letter_text"]
    assert "\"more information requested\"" in letter and "we ask for no payment for this line" in letter
    assert "USD 108.00" in letter and "due date is" not in letter and "balance to pay" not in letter
    assert "instalments" not in letter


def test_pbe_a_line_that_differs_is_not_asked_for_and_neither_amount_is_chosen(client):
    letter = pbe_run(client, "BIL-8504")[1]["letter_text"]
    scan = [p for p in letter.split("\n\n") if p.startswith("Line 1,")][0]
    assert "being checked" in scan and "USD 240.00" not in scan and "USD 140.00" not in scan
    assert "The due date for line 2 is 24 Dec 2026." in letter and "balance to pay" not in letter


def test_pbe_a_question_the_rules_do_not_cover_gets_no_promise(client):
    letter = pbe_run(client, "BIL-8505")[1]["letter_text"]
    assert "You also asked about a reduction of the bill." in letter and "will reply to that question" in letter
    assert "reduce" not in letter.replace("Can the bill be reduced?", "")


@pytest.mark.parametrize("standings, proposal", [
    ({"BL-2": "not yet", "BL-5": "disagree", "question": "rules silent"}, "for the billing team leader, a holding letter; the full letter waits"),
    ({"BL-5": "disagree", "question": "rules silent"}, "for the billing team leader, the amounts disagree"),
    ({"question": "rules silent", "register flag": "recorded"}, "for the billing team leader, the policy is silent"),
    ({"BL-2": "does not apply", "register flag": "recorded"}, "for the billing team leader to approve and send"),
])
def test_pbe_the_proposal_is_the_first_of_the_list_that_holds(standings, proposal):
    every = {"BL-%d" % n: "in the letter" for n in range(1, 8)}
    every.update({"question": "recorded", **standings})
    assert step(PBE).proposal_for(every) == proposal


@pytest.mark.parametrize("text, fault", [("Explain the bill.", "It names none."),
                                         ("Compare BIL-8501 with BIL-8502.", "It names BIL-8501, BIL-8502.")])
def test_pbe_a_message_without_one_bill_id_stops_first(text, fault):
    with pytest.raises(SystemExit) as stop:
        step(PBE).find_bill_id(text)
    assert fault in str(stop.value) and "No letter was drafted and nothing was saved." in str(stop.value)


def test_pbe_a_bill_the_system_does_not_hold_ends_at_the_read(client):
    """The test of BIL-8599: the Tool step's read fails with the system's own words, and the run ends before any save,
    so it reaches no approval and nothing is sent."""
    answer = client.get("/revenue/bills/BIL-8599/explanation", headers=H)
    assert answer.status_code == 404 and "BIL-8599" in answer.text and "nothing was saved" in answer.text
    assert read(client, "/revenue/letters", bill_id="BIL-8599")["items"] == []


def test_pbe_another_bill_than_the_one_asked_for_stops(client):
    with pytest.raises(SystemExit) as stop:
        step(PBE).save_body(read(client, "/revenue/bills/BIL-8501/explanation"), "BIL-8502")
    assert "The message names BIL-8502 and the bill that was read is BIL-8501." in str(stop.value)


def test_pbe_a_read_with_a_measure_missing_a_standing_outside_the_list_or_another_proposal_stops(client):
    s = step(PBE)
    case = read(client, "/revenue/bills/BIL-8503/explanation")
    for change, said in [
        (lambda a: a["rule_measures"].pop(), "does not measure BL-1 to BL-7 and the question in order"),
        (lambda a: a["rule_measures"].pop(2), "does not measure BL-1 to BL-7 and the question in order"),
        (lambda a: a["rule_measures"][0].update(standing="probably owed"), "a standing outside the list"),
        (lambda a: a["lines_worked_out"].pop(), "does not work out each bill line in order"),
        (lambda a: a.update(proposal_the_rules_give="for the billing team leader, the amounts disagree"),
         "the system gives \"for the billing team leader, the amounts disagree\""),
        (lambda a: a["lines_worked_out"][0].update(differ=True), "do not agree on whether an amount differs"),
        (lambda a: a.pop("totals"), "does not hold totals"),
    ]:
        odd = json.loads(json.dumps(case))
        change(odd["added_by_the_organisation"])
        with pytest.raises(SystemExit) as stop:
            s.save_body(odd)
        assert said in str(stop.value) and "nothing was saved" in str(stop.value)


def test_pbe_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(PBE)
    case, body, saved, _ = pbe_run(client, "BIL-8501")
    for field, value in (("proposal", "for the billing team leader, the policy is silent"), ("letter_text", "Dear patient."),
                         ("rows", body["rows"][:-1])):
        changed = json.loads(json.dumps(saved))
        changed["draft"][field] = value
        with pytest.raises(SystemExit) as stop:
            s.render_reply(case, changed)
        assert "is not the letter that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, {"applied": False, "detail": "refused"})
    assert "did not say the letter for BIL-8501 was applied: refused" in str(stop.value)


@pytest.mark.parametrize("bill_id", BILLS)
def test_pbe_the_send_after_an_approval_records_the_letter_of_this_run_as_sent(client, bill_id):
    """The step after the Approve step: called with the version this run saved and a person's name, it records the
    letter as sent from that draft, and nothing is recorded as sent before it. An earlier draft on file does not
    change which version is sent, and the same version cannot be sent twice."""
    pbe_run(client, bill_id)                       # an earlier run: version 1 is on file
    case, body, saved, reply = pbe_run(client, bill_id)
    assert saved["draft"]["version"] == 2 and "Saved: version 2 of the letter" in reply
    assert sent_for(client, bill_id) == []
    bill = read(client, "/revenue/bills/%s" % bill_id)
    answer = send(client, bill_id, saved)
    assert answer.status_code == 200, answer.text
    letter = answer.json()["letter"]
    goes_to = case["added_by_the_organisation"]["letter_goes_to"]
    assert letter["sent_by"] == APPROVER and letter["draft_version"] == 2
    assert letter["draft_letter_id"] == saved["draft"]["letter_id"] and letter["text"] == body["letter_text"]
    assert (letter["to"], letter["format"]) == (goes_to["to"], goes_to["format"])
    assert [x["id"] for x in sent_for(client, bill_id)] == [letter["id"]]
    after = read(client, "/revenue/bills/%s" % bill_id)
    assert {k: after[k] for k in ("lines", "payments")} == {k: bill[k] for k in ("lines", "payments")}
    again = send(client, bill_id, saved)
    assert again.status_code == 409 and "already recorded as sent" in again.text
    nameless = send(client, bill_id, {"draft": {"version": 1}}, approver=" ")
    assert nameless.status_code == 422


def test_pbe_the_bills_the_arrival_adds_are_written_and_saved(client):
    for _ in range(3):
        made = client.post("/admin/simulate/bill-question", headers=H).json()
        bill_id = made["item_id"]
        assert bill_id in made["message"]
        case, body, saved, reply = pbe_run(client, bill_id)
        assert saved["applied"] is True and reply.splitlines()[-1] == "Proposal: " + body["proposal"]
        assert not INTERNAL.findall(body["letter_text"]) and sent_for(client, bill_id) == []


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("by", ["form", "message"])
def test_pbe_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, by):
    s = step(PBE)
    text = message("BIL-8503") if by == "message" else ""
    form = {"trigger.bill_id": "BIL-8503"} if by == "form" else {}
    bill_id = run(pasted(code_step(PBE, 1), text, form, as_json))
    assert bill_id == "BIL-8503"
    case = read(client, "/revenue/bills/BIL-8503/explanation")
    body = json.loads(run(pasted(code_step(PBE, 2), text, {"get_bill_explanation_case": case, "find_the_bill": bill_id}, as_json)))
    assert body == s.save_body(case, bill_id)
    saved = save(client, "/revenue/bills/BIL-8503/letters", body, ("bill_id",))
    reply = run(pasted(code_step(PBE, 3), text, {"get_bill_explanation_case": case, "save_patient_letter": saved}, as_json))
    assert reply == s.render_reply(case, saved)
