"""Outside Counsel Invoice Review, the workflow form, held to this company's legal system.

../legal/agents/outside-counsel-invoice-review/workflow/ holds step.py, the logic of the Code steps. These tests load it,
read each law firm invoice from this service at company date 2026-11-30 through the operations the Tool steps call, and
hold the steps to the right answers of SCENARIOS.md and to the agent's own tests.yaml. The form has no model step, so the
read plays the part a model would: a wrong answer is a wrong read of the system, made from a copy of a real read, and a
read that is wrong but hangs together passes, which is the limit of the form.

This form holds the legal pack's one approval: only a saved review that proposes to approve reaches the Approve step,
and the step after it calls record_invoice_approval with the body the gate builds. The tests call that change as the
workflow's record step would, after the responsible lawyer's approval, and hold the company's refusals. What every form
of the matters desk is held to is in matters_desk_workflow.py.

The module is skipped when the agent folder is not next to this copy of the company.
"""
import copy
import json
import re

import pytest

import matters_desk_workflow as w
from company_demo import events
from conftest import H

AGENT = "outside-counsel-invoice-review"
w.skip_unless_written(AGENT)
K = w.KINDS[AGENT]
APPROVED_AGAIN = re.compile(r"^OCI-\d{4} was approved for payment on \d{1,2} [A-Z][a-z]{2} \d{4} by EMP-3442\. Nothing was recorded\.$")


def run_to_the_gate(client, case: str):
    """Steps 2 to 6: find, read, check, save and write the reply; the gate's answer or its stop text is the caller's."""
    s = w.step(AGENT)
    got = w.read(client, K["get"] % s.find_invoice_id(K["ask"] % case))
    saved = w.post(client, K["save"] % case, s.save_body(got, case))
    return s, got, saved


def record(client, case: str, body: dict):
    return client.post(w.P + "/counsel-invoice-reviews/%s/approval" % case, headers=H, json=body)


def test_the_step_file_uses_the_standard_library_only():
    w.check_the_standard_library_only(AGENT)


def test_every_code_step_holds_the_functions_of_the_step_file_unchanged():
    w.check_every_code_step_holds_the_step_file(AGENT)


def test_a_code_step_takes_a_tool_steps_output_whole():
    w.check_a_code_step_takes_a_tool_steps_output_whole(AGENT)


def test_the_readme_names_every_code_step_and_keeps_no_record_of_our_own_runs():
    w.check_the_readme(AGENT)


def test_the_proposals_here_are_the_ones_scenarios_gives():
    w.check_the_proposals_are_the_ones_scenarios_gives(AGENT)


@pytest.mark.parametrize("case", list(K["cases"]))
def test_a_right_read_leads_to_the_draft_and_the_reply_of_scenarios(client, case):
    w.check_a_right_read(client, AGENT, case)


def test_exactly_eight_hours_and_exactly_usd_500_are_within(client):
    """The rules that must not fire: OCI-4601's 8.0 hours in a day and its court fee of USD 500.00 are within."""
    reply = w.check_a_right_read(client, AGENT, "OCI-4601")
    assert "| Daily hours | The most one timekeeper bills in a day is 8.0 h (10 Nov 2026), exactly the limit; within 8.0. | BG-2 | within |" in reply
    assert "| Expenses | Court fee USD 500.00, exactly USD 500.00, no approval needed. | BG-4 | within |" in reply
    assert "over the daily limit" not in reply and "needs approval" not in reply


def test_only_a_review_that_proposes_to_approve_reaches_the_approval_and_record_invoice_approval_takes_the_body(client, store):
    amounts = {"OCI-4601": 8950.0, "OCI-4602": 9450.0}
    for case, amount in amounts.items():
        # with no review saved the company refuses, and records nothing
        early = record(client, case, {"approved_by": "EMP-3442"})
        assert early.status_code == 409 and early.json()["detail"] == "No review is saved on %s. Nothing was recorded." % case
        s, got, saved = run_to_the_gate(client, case)
        body = s.approval_body(got, saved)
        assert body == {"approved_by": "EMP-3442"}
        # before the responsible lawyer approves, the invoice stays received
        assert store.data["lg_counsel_invoices"][case]["state"] == "received"
        # a person who is not the matter's responsible lawyer is refused, and nothing is recorded
        wrong = record(client, case, {"approved_by": "EMP-3441"})
        matter = got["matter_id"]
        assert wrong.status_code == 409 and wrong.json()["detail"] == \
            "EMP-3441 is not the responsible lawyer of %s (EMP-3442). Nothing was recorded." % matter
        # the step after the responsible lawyer's approval
        done = record(client, case, body)
        assert done.status_code == 200, done.text
        assert done.json()["applied"] is True and done.json()["kind"] == "change"
        approval = done.json()["approval"]
        assert approval["approved_by"] == "EMP-3442" and approval["amount"] == amount
        assert done.json()["message"].startswith("%s is recorded as approved for payment of USD %s by EMP-3442 Henrietta Quarrendon"
                                                 % (case, "{:,.2f}".format(amount)))
        assert "Finance pays it; nothing was paid here." in done.json()["message"]
        again = record(client, case, body)
        assert again.status_code == 409 and APPROVED_AGAIN.match(again.json()["detail"]), again.text
        # a review is no longer read on an approved invoice
        assert w.read_status(client, K["get"] % case).status_code == 409


def test_every_other_invoice_stops_at_the_gate_with_its_reply_and_the_company_records_nothing(client):
    for case in ("OCI-4603", "OCI-4604", "OCI-4605", "OCI-4606"):
        s, got, saved = run_to_the_gate(client, case)
        said = w.stops(s.approval_body, got, saved)
        assert said == s.render_reply(got, saved) and "Nothing goes to the approval step" in said and "Saved: version 1" in said
        no = record(client, case, {"approved_by": "EMP-3442"})
        proposal = K["cases"][case].split(", ", 1)[1]
        assert no.status_code == 409 and no.json()["detail"] == (
            "The latest review of %s proposes %s. Only an invoice the review proposes to approve is recorded. Nothing was "
            "recorded." % (case, proposal)), case
    # a latest review that does not propose to approve: OCI-4601 saved again as above the cap is refused too
    s, got, saved = run_to_the_gate(client, "OCI-4601")
    w.post(client, K["save"] % "OCI-4601", dict(s.save_body(got, "OCI-4601"), proposal=K["cases"]["OCI-4603"]))
    latest = record(client, "OCI-4601", {"approved_by": "EMP-3442"})
    assert latest.status_code == 409 and "proposes above the agreed cap" in latest.json()["detail"]
    # a save held for an administrator's approval does not reach the Approve step
    assert "Saved: not yet." in w.stops(s.approval_body, got, {"message": "A request is pending for an administrator's approval."})


def test_the_set_replies_and_an_invoice_not_held_fail_the_read_and_nothing_is_saved(client):
    w.check_the_set_replies_and_not_held(client, AGENT)
    refused = record(client, "OCI-4611", {"approved_by": "EMP-3440"})
    assert refused.status_code == 409 and refused.json()["detail"] == \
        "OCI-4611 was approved for payment on 15 Oct 2026 by EMP-3440. Nothing was recorded."
    assert record(client, "OCI-4699", {"approved_by": "EMP-3442"}).status_code == 404


def test_a_bad_message_stops_before_the_read(client):
    w.check_a_bad_message(client, AGENT)
    s = w.step(AGENT)
    assert s.find_invoice_id("Invoice OCI-4670 from Harcastle Pryde on MAT-4401 arrived for review.") == "OCI-4670"


def test_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved(client):
    w.check_a_read_that_does_not_hang_together(client, AGENT)
    s = w.step(AGENT)
    got = w.read(client, K["get"] % "OCI-4602")
    unreduced = copy.deepcopy(got)
    unreduced["added_by_the_company"]["rule_measures"][-1].update(standing="as invoiced")
    assert "is marked as invoiced and the rows hold a reduction" in w.stops(s.save_body, unreduced, "OCI-4602")
    other_amount = copy.deepcopy(got)
    other_amount["added_by_the_company"]["amount_the_rules_give"] = 10810.0
    assert "the amount the rules give, USD 10,810.00, is not the figure its row gives" in w.stops(s.save_body, other_amount, "OCI-4602")
    got = w.read(client, K["get"] % "OCI-4605")
    one_way = copy.deepcopy(got)
    one_way["added_by_the_company"]["amount_the_rules_give"] = 6200.0
    assert "do not agree on whether the records differ" in w.stops(s.save_body, one_way, "OCI-4605")
    got = w.read(client, K["get"] % "OCI-4606")
    no_fee = copy.deepcopy(got)
    no_fee["added_by_the_company"]["rule_measures"][7] = {"item": "Outside the guidelines", "rule": "BG-8", "standing": "nothing found",
                                                          "sentence": "No charge outside the entries and expenses.", "source": "the invoice"}
    no_fee["added_by_the_company"]["proposal_the_rules_give"] = "for the responsible lawyer, approve as invoiced"
    assert "the charges the invoice holds outside its entries and expenses" in w.stops(s.save_body, no_fee, "OCI-4606")
    for case in ("OCI-4602", "OCI-4605", "OCI-4606"):
        assert w.read(client, K["save"] % case)["items"] == []


def test_code_cannot_tell_a_wrong_read_from_a_right_one_and_the_company_records_its_own_figure(client):
    """The limit of the form, held here on purpose. A read of OCI-4601 whose amount the rules give is USD 8,450.00 in its row
    and in its figure is well formed and hangs together, so it passes the check and the gate. SCENARIOS.md gives USD
    8,950.00. The company works the amount out again at the record step and records its own figure, so nothing wrong is
    recorded."""
    s = w.step(AGENT)
    got = w.read(client, K["get"] % "OCI-4601")
    wrong = copy.deepcopy(got)
    wrong["added_by_the_company"]["amount_the_rules_give"] = 8450.0
    wrong["added_by_the_company"]["rule_measures"][-1]["sentence"] = "USD 8,450.00, as invoiced."
    saved = w.post(client, K["save"] % "OCI-4601", s.save_body(wrong, "OCI-4601"))
    assert "The amount the rules give, USD 8,450.00, waits for the responsible lawyer" in s.render_reply(wrong, saved)
    body = s.approval_body(wrong, saved)
    assert "Amount the rules give: as invoiced. USD 8,950.00, as invoiced." in w.scenario_row("OCI-4601")
    done = record(client, "OCI-4601", body)
    assert done.status_code == 200 and done.json()["approval"]["amount"] == 8950.0


def test_a_wrong_lawyer_that_hangs_together_passes_the_gate_and_the_company_refuses_it(client):
    """A read whose responsible lawyer is commercial counsel throughout passes the gate, which builds a body in his name.
    SCENARIOS.md says disputes counsel is the responsible lawyer. The company checks the person again at the record step and
    refuses, so nothing is recorded."""
    s = w.step(AGENT)
    got = w.read(client, K["get"] % "OCI-4602")
    wrong = copy.deepcopy(got)
    wrong.update(responsible_lawyer_id="EMP-3441", responsible_lawyer="EMP-3441 Casimir Leathley, senior legal counsel, commercial")
    saved = w.post(client, K["save"] % "OCI-4602", s.save_body(wrong, "OCI-4602"))
    body = s.approval_body(wrong, saved)
    assert body == {"approved_by": "EMP-3441"}
    refused = record(client, "OCI-4602", body)
    assert refused.status_code == 409 and refused.json()["detail"] == \
        "EMP-3441 is not the responsible lawyer of MAT-4402 (EMP-3442). Nothing was recorded."
    mismatched = dict(wrong, responsible_lawyer=got["responsible_lawyer"])
    assert w.stops(s.approval_body, mismatched, saved).startswith("Summary\n"), "a lawyer id the read's own name does not carry stops"


def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked_and_a_held_save_says_so(client):
    w.check_no_reply_when_the_saved_draft_is_not_the_one_checked(client, AGENT)
    s = w.step(AGENT)
    got = w.read(client, K["get"] % "OCI-4601")
    body = s.save_body(got, "OCI-4601")
    other = w.post(client, K["save"] % "OCI-4601", dict(body, rows=body["rows"][:-1]))
    assert "No reply was written." in w.stops(s.approval_body, got, other)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
def test_the_code_step_texts_run_end_to_end_and_print_what_the_step_file_gives(client, as_json):
    s = w.step(AGENT)
    values = w.check_the_code_step_texts_end_to_end(client, AGENT, as_json)
    gate = (w.workflow(AGENT) / K["steps"][3]).read_text(encoding="utf-8")
    body = json.loads(w.run(w.pasted(gate, "", values, as_json)))
    assert body == s.approval_body(values["get_counsel_invoice_review"], values["save_counsel_invoice_review"])
    assert record(client, "OCI-4601", body).status_code == 200


def test_an_invoice_that_arrives_is_approved_as_invoiced_and_a_second_holding_the_same_entry_is_a_control_point(client):
    """counsel-invoice adds the same 4.0 associate hours of 26 Nov 2026 each time, so the second invoice that arrives holds an
    entry the first already billed: a possible duplicate (BG-7). Those are the right answers for those invoices, not faults
    of the run."""
    w.check_the_arrivals(client, AGENT)
    s = w.step(AGENT)
    first, second = "OCI-4670", "OCI-4671"
    assert record(client, first, {"approved_by": "EMP-3442"}).json()["approval"]["amount"] == 1000.0
    got = w.read(client, K["get"] % second)
    row = next(r for r in got["added_by_the_company"]["rule_measures"] if r["standing"] == "control point")
    assert row["item"] == "Possible duplicate, 26 Nov 2026" and "is also billed on OCI-4670" in row["sentence"]
    saved = w.read(client, K["save"] % second)["items"][-1]
    assert "Nothing goes to the approval step" in w.stops(s.approval_body, got, {"applied": True, "draft": saved})
    assert record(client, second, {"approved_by": "EMP-3442"}).status_code == 409


def test_the_workflow_file_is_in_the_newer_form_and_puts_the_record_behind_an_approval():
    flow = w.check_the_workflow_file(AGENT, events.KINDS)
    assert [s["kind"] for s in flow["steps"]] == ["approval", "tool"]
    approval, send = flow["steps"]
    assert "responsible lawyer" in approval["who_may_approve"] and approval["shows"] and approval["if_declined"] and approval["runs_only_when"]
    assert send["tool"] == "record_invoice_approval" and set(send["inputs"]) == {"invoice_id", "approved_by"}
    agent = w.yaml.safe_load((w.AGENTS / AGENT / "agent.yaml").read_text(encoding="utf-8"))
    # the agent never holds the change: it is the workflow's step after the approval, as in every pack
    assert all(c["tool"] != "record_invoice_approval" for c in agent["changes"])
    assert all("record_invoice_approval" not in need.get("operations", []) for need in agent["needs"])


def test_the_readme_puts_the_record_behind_an_approve_step():
    readme = (w.workflow(AGENT) / "README.md").read_text(encoding="utf-8")
    rows = re.findall(r"^\|\s*(\d+)\s*\|([^|]*)\|\s*(\w+)\s*\|", readme, re.M)
    kinds = [kind for _, _, kind in rows]
    assert kinds.count("Approve") == 1 and kinds.index("Approve") < len(kinds) - 1
    after = [row for row in rows if int(row[0]) > int(rows[kinds.index("Approve")][0])]
    assert after[0][2] == "Tool" and "`record_invoice_approval`" in readme.split("| %s |" % after[0][0])[1].splitlines()[0]
