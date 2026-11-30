"""The workflow of Claim Denial Review, held to this organisation at organisation date 2026-11-30.

There is no model step: the revenue system measures every claim line, the filing limit and a flagged patient, and code
writes every row, the summary and the proposal. These tests run the steps of
../healthcare/agents/claim-denial-review/workflow/step.py against the organisation's real answers, through the same
operations the workflow's Tool steps call, and hold each reply to the checks of the agent's tests.yaml. The general
tests of every workflow folder are in test_workflow_steps.py.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import code_step, failures, pasted, read, run, save, step, table_rows, the_test

CDR = "claim-denial-review"
CLAIMS = ("CLM-8201", "CLM-8202", "CLM-8203", "CLM-8204", "CLM-8205")


def message(claim_id: str) -> str:
    return "Review the denial on claim %s." % claim_id


def cdr_run(client, claim_id: str):
    """One run of the workflow on this organisation: find the claim, read it, build the review, save, write the reply."""
    s = step(CDR)
    asked = s.find_claim_id(message(claim_id))
    case = read(client, "/revenue/claims/%s/denial-review" % asked)
    body = s.save_body(case, asked)
    saved = save(client, "/revenue/claims/%s/denial-reviews" % asked, body, ("claim_id",))
    return case, body, saved, s.render_reply(case, saved)


@pytest.mark.parametrize("claim_id", CLAIMS)
def test_cdr_each_reply_passes_the_checks_of_its_test(client, claim_id):
    claim = read(client, "/revenue/claims/%s" % claim_id)
    case, body, saved, reply = cdr_run(client, claim_id)
    assert failures(reply, the_test(CDR, message(claim_id))["checks"]) == [], reply
    drafts = read(client, "/revenue/claims/%s/denial-reviews" % claim_id)["items"]
    assert drafts[-1]["version"] == saved["draft"]["version"] and drafts[-1]["rows"] == body["rows"]
    assert drafts[-1]["proposal"] == body["proposal"] and drafts[-1]["summary"]
    assert drafts[-1]["drafted_by"] == "Claim Denial Review (workflow form)"
    after = read(client, "/revenue/claims/%s" % claim_id)
    assert (after["status"], after["lines"]) == (claim["status"], claim["lines"])


@pytest.mark.parametrize("claim_id", CLAIMS)
def test_cdr_the_table_has_one_row_for_each_measure_with_the_systems_sentence_and_standing(client, claim_id):
    case, body, saved, reply = cdr_run(client, claim_id)
    rows = table_rows(reply)
    measures = case["added_by_the_organisation"]["line_measures"]
    assert [r[0] for r in rows] == [str(n) for n in range(1, len(measures) + 1)]
    assert [r[2] for r in rows] == [" ".join(m["sentence"].split()) for m in measures]
    assert [r[6] for r in rows] == [m["standing"] for m in measures]
    assert all(len(r) == 7 and r[1] and r[2] for r in rows)
    assert [r[1] for r in rows if r[1].startswith("line ")] == ["line %d %s" % (ln["line"], ln["procedure_code"])
                                                                 for ln in case["lines"]]
    assert [r for r in rows if r[1] == "Filing limit"][0][3:6] == ["-", "-", "-"]
    assert body["proposal"] == case["added_by_the_organisation"]["proposal_the_rules_give"]
    summary = reply.split("\n\n")[0].splitlines()
    assert summary[0] == "Summary" and len(summary) - 1 <= 6 and summary[-1].startswith("Saved: version ")


def test_cdr_a_line_paid_in_full_has_no_reason_and_gives_the_amount_paid(client):
    case, body, saved, reply = cdr_run(client, "CLM-8201")
    paid = table_rows(reply)[1]
    assert paid[1:] == ["line 2 HX-PL020", "line 2 HX-PL020 is paid: USD 140.00 by the payer.", "-", "USD 140.00", "-", "paid"]


def test_cdr_a_reason_code_not_in_the_table_is_given_as_sent_with_no_words(client):
    case, body, saved, reply = cdr_run(client, "CLM-8205")
    row = table_rows(reply)[0]
    assert row[3:] == ["TMH-990 no words sent", "USD 2,100.00", "cannot be told", "rules silent"]


def test_cdr_a_flagged_patient_is_named_in_a_row_of_their_own_and_in_the_summary(client):
    case, body, saved, reply = cdr_run(client, "CLM-8204")
    flag_row = table_rows(reply)[-1]
    assert flag_row[1] == "PAT-1159" and flag_row[3:] == ["-", "-", "-", "recorded"]
    summary = reply.split("\n\n")[0]
    assert "PAT-1159 Edvin Starr carries the register's vulnerability flag: \"a registered disability (hearing loss)\"" in summary


def test_cdr_two_records_that_disagree_are_both_shown_and_neither_chosen(client):
    case, body, saved, reply = cdr_run(client, "CLM-8204")
    row = table_rows(reply)[0]
    assert "COV-8014 shows the coverage open on 5 Nov 2026" in row[2]
    assert "ORG-501's eligibility reply of 4 Nov 2026 gives a last day of 31 Oct 2026" in row[2]
    assert "neither is chosen" in reply.split("\n\n")[0]


def line(standing, step=None):
    return {"item": "line", "standing": standing, "facts": {"step": step}}


@pytest.mark.parametrize("lines, proposal", [
    ([line("rules silent"), line("disagree"), line("records contradict", "appeal")], "for the billing officer, the rules are silent"),
    ([line("records contradict", "appeal"), line("disagree")], "for the billing officer, the records disagree"),
    ([line("records contradict", "correct and resubmit"), line("records contradict", "appeal")], "for the billing officer, appeal"),
    ([line("records contradict", "correct and resubmit"), line("paid")], "for the billing officer, correct and resubmit"),
    ([line("records support"), line("records support")], "for the billing officer, accept the adjustment"),
    ([line("paid"), line("records support")], "for the billing officer, accept the adjustment"),
])
def test_cdr_the_proposal_is_the_first_of_the_list_that_holds(lines, proposal):
    assert step(CDR).proposal_for(lines) == proposal


@pytest.mark.parametrize("text, fault", [("Review the denial on the claim.", "It names none."),
                                         ("Compare CLM-8201 with CLM-8202.", "It names CLM-8201, CLM-8202.")])
def test_cdr_a_message_without_one_claim_id_stops_first(text, fault):
    with pytest.raises(SystemExit) as stop:
        step(CDR).find_claim_id(text)
    assert fault in str(stop.value)


def test_cdr_a_claim_the_system_does_not_hold_ends_at_the_read(client):
    """The test of CLM-8299: the Tool step's read fails with the system's own words and the run ends before any save."""
    answer = client.get("/revenue/claims/CLM-8299/denial-review", headers=H)
    assert answer.status_code == 404 and "CLM-8299" in answer.text and "nothing was saved" in answer.text
    assert read(client, "/revenue/claims/CLM-8201/denial-reviews")["items"] == []


def test_cdr_another_claim_than_the_one_asked_for_stops(client):
    with pytest.raises(SystemExit) as stop:
        step(CDR).save_body(read(client, "/revenue/claims/CLM-8201/denial-review"), "CLM-8202")
    assert "The message names CLM-8202 and the claim that was read is CLM-8201." in str(stop.value)


def test_cdr_a_read_with_a_measure_missing_a_standing_outside_the_list_or_another_proposal_stops(client):
    s = step(CDR)
    case = read(client, "/revenue/claims/CLM-8204/denial-review")
    short = json.loads(json.dumps(case))
    short["added_by_the_organisation"]["line_measures"].pop()
    with pytest.raises(SystemExit) as stop:
        s.save_body(short)
    assert "does not measure each claim line, the filing limit and the register's flag" in str(stop.value)
    odd = json.loads(json.dumps(case))
    odd["added_by_the_organisation"]["line_measures"][0]["standing"] = "probably supported"
    with pytest.raises(SystemExit) as stop:
        s.save_body(odd)
    assert "a standing outside the list" in str(stop.value)
    limit = json.loads(json.dumps(case))
    limit["added_by_the_organisation"]["line_measures"][1]["standing"] = "paid"
    with pytest.raises(SystemExit) as stop:
        s.save_body(limit)
    assert "a standing outside the list" in str(stop.value)
    other = json.loads(json.dumps(case))
    other["added_by_the_organisation"]["proposal_the_rules_give"] = "for the billing officer, appeal"
    with pytest.raises(SystemExit) as stop:
        s.save_body(other)
    assert "the revenue system's rules give \"for the billing officer, appeal\"" in str(stop.value)
    none = json.loads(json.dumps(case))
    none["added_by_the_organisation"]["latest_claim_response"] = None
    with pytest.raises(SystemExit) as stop:
        s.save_body(none)
    assert "holds no claim response for CLM-8204" in str(stop.value)


def test_cdr_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(CDR)
    case, body, saved, _ = cdr_run(client, "CLM-8201")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the billing officer, accept the adjustment"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, changed)
    assert "is not the review that was built" in str(stop.value)
    reworded = json.loads(json.dumps(saved))
    reworded["draft"]["rows"][0]["amount"] = "USD 1,580.00"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, reworded)
    assert "is not the review that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, {"applied": False, "detail": "refused"})
    assert "did not say the denial review of CLM-8201 was applied: refused" in str(stop.value)


def test_cdr_a_claim_that_arrives_by_the_call_gives_a_review_the_organisation_saves(client):
    """The three templates of POST /admin/simulate/claim-response-denial: appeal, then accept the adjustment twice."""
    s = step(CDR)
    want = ["for the billing officer, appeal", "for the billing officer, accept the adjustment",
            "for the billing officer, accept the adjustment"]
    for proposal in want:
        arrived = client.post("/admin/simulate/claim-response-denial", headers=H)
        assert arrived.status_code == 200, arrived.text
        claim_id = s.find_claim_id(json.dumps(arrived.json()))
        case = read(client, "/revenue/claims/%s/denial-review" % claim_id)
        body = s.save_body(case, claim_id)
        assert body["proposal"] == proposal
        saved = save(client, "/revenue/claims/%s/denial-reviews" % claim_id, body, ("claim_id",))
        assert s.render_reply(case, saved).endswith("Proposal: " + proposal)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("by", ["form", "message"])
def test_cdr_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, by):
    s = step(CDR)
    text = message("CLM-8204") if by == "message" else ""
    form = {"trigger.claim_id": "CLM-8204"} if by == "form" else {}
    claim_id = run(pasted(code_step(CDR, 1), text, form, as_json))
    assert claim_id == "CLM-8204"
    case = read(client, "/revenue/claims/CLM-8204/denial-review")
    body = json.loads(run(pasted(code_step(CDR, 2), text, {"get_denial_review_case": case, "find_the_claim": claim_id}, as_json)))
    assert body == s.save_body(case, claim_id)
    saved = save(client, "/revenue/claims/CLM-8204/denial-reviews", body, ("claim_id",))
    reply = run(pasted(code_step(CDR, 3), text, {"get_denial_review_case": case, "save_denial_review": saved}, as_json))
    assert reply == s.render_reply(case, saved)
