"""Complaint Response Drafting, the workflow form, held to this company's support system.

../customer-service/agents/complaint-response-drafting/workflow/ holds step.py, the logic of the Code steps. These tests
load it, read each complaint from this service at company date 2026-11-30 through the operations the Tool steps call,
play the model's part with right answers, with answers code refuses and with an answer that is well formed and wrong, and
hold the steps to the right answers of SCENARIOS.md and to the agent's own tests.yaml.

This form is the customer service pack's one hold: only a saved response ready to approve reaches the Approve step, and
the step after it calls send_complaint_response with the body the gate builds. The tests call that change as the
workflow's send step would, after a person's approval, and hold the company's refusals. What every form of the
resolutions desk is held to is in resolutions_desk_workflow.py.

The module is skipped when the agent folder is not next to this copy of the company.
"""
import copy
import json
import re

import pytest

import resolutions_desk_workflow as w
from company_demo import events

AGENT = "complaint-response-drafting"
w.skip_unless_written(AGENT)
K = w.KINDS[AGENT]


def send(client, case: str, body: dict):
    return client.post(w.P + "/complaints/%s/send" % case, headers=w.H, json=body)


def refused(client, case: str, answer: dict) -> str:
    s = w.step(AGENT)
    return w.stops(s.save_body, w.read(client, K["get"] % case), answer, case)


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
def test_a_right_read_and_a_right_answer_lead_to_the_draft_and_the_reply_of_scenarios(client, case):
    reply = w.check_a_right_read(client, AGENT, case)
    response = reply.split("\nFinal response\n\n")[1].split("\n")[0]
    assert response.startswith("Final response to your complaint %s, received on " % case)
    assert "within 6 months of the date of our final response" in response and response.endswith("Customer service, Tarnwell Group.")


def test_a_goodwill_credit_of_exactly_the_handlers_limit_is_within_and_goes_to_the_handler(client):
    """The rule that must not fire: CM-5 at exactly USD 250.00 stays with the complaints handler."""
    reply = w.check_a_right_read(client, AGENT, "CMP-4701")
    assert "A goodwill credit of USD 250.00 asked; exactly the handler's USD 250.00, within. | CM-5 | within |" in reply
    assert "A goodwill credit of USD 250.00, as you asked, is offered with this response." in reply
    assert "drafted for EMP-3382 to approve" in reply


def test_the_referral_wording_is_kb31s_word_for_word(client):
    s = w.step(AGENT)
    got = w.read(client, K["get"] % "CMP-4702")
    response = s.check_answer(got, w.answer_for(AGENT, "CMP-4702"), "CMP-4702")
    assert got["added_by_the_company"]["referral_wording"] in response
    assert "Meridia Trade Disputes Service" in response and "JOB-" not in response


def test_the_question_gives_the_points_and_the_records_held_and_not_held(client):
    s = w.step(AGENT)
    question = s.prepare(w.read(client, K["get"] % "CMP-4703"), "CMP-4703")
    assert question["points_raised"] == [{"number": 1, "the_point_as_raised": "The engineer did not arrive for the booked visit, twice",
                                          "records_held": ["TKT-4153"], "records_not_held": ["JOB-7731"]}]
    assert "USD" not in json.dumps(question) and "Garrard" not in json.dumps(question), "the model is not given the remedy or the handler"
    assert "subcontractor" in s.prepare(w.read(client, K["get"] % "CMP-4706"), "CMP-4706")["about"]


@pytest.mark.parametrize("change, words", [
    (lambda a: a.update(points=a["points"][:2]), "it gives 2 sentences for 3 points raised"),
    (lambda a: a.update(complaint_id="CMP-4702"), "it names complaint CMP-4702"),
    (lambda a: a["points"].__setitem__(0, "ORD-4561 reached you 4 days late; a goodwill credit of USD 250.00 follows."), "an amount of money"),
    (lambda a: a["points"].__setitem__(0, "ORD-4561 reached you 9 days after the date we promised."), "a figure the records do not give (9)"),
    (lambda a: a["points"].__setitem__(1, "Philomena Garrard has looked at the pallets left outside your gate."), "names a member of staff"),
    (lambda a: a["points"].__setitem__(1, "The pallets were left outside the gate through the driver's carelessness."), "words a final response may not hold"),
    (lambda a: a["points"].__setitem__(2, "Nobody called you back, and we accept fault for that."), "words a final response may not hold"),
    (lambda a: a["points"].__setitem__(2, "Nobody called you back on 3 Dec 2026 as promised."), "a date or a time the records do not give"),
    (lambda a: a["points"].__setitem__(2, "Nobody called you back as promised.\nWe are sorry."), "is not one line"),
    (lambda a: a["points"].__setitem__(0, ""), "is empty"),
    (lambda a: a["points"].__setitem__(0, "Your order [ORD-4561] was late."), "a bracket"),
], ids=["a point left out", "another complaint", "money", "a figure", "staff", "blame", "fault", "a date", "two lines", "empty", "a bracket"])
def test_an_answer_that_breaks_a_rule_of_the_response_is_refused_and_nothing_is_saved(client, change, words):
    answer = w.answer_for(AGENT, "CMP-4701")
    change(answer)
    said = refused(client, "CMP-4701", answer)
    assert said.startswith("The model's answer was not accepted: ") and words in said, said
    assert said.endswith(w.step(AGENT).NOTHING)
    assert w.drafts_of(client, AGENT, "CMP-4701") == []


def test_a_record_the_system_does_not_hold_may_not_be_named(client):
    answer = w.answer_for(AGENT, "CMP-4703")
    answer["points"][0] = "The engineer did not arrive for the booked visit, twice, as job JOB-7731 shows."
    assert "names an id it may not name (JOB-7731)" in refused(client, "CMP-4703", answer)


def test_an_answer_that_is_not_one_json_object_is_refused(client):
    for answer in ("I could not write it.", {"text": "no json here"}, {"points": "one sentence"}):
        assert "is not one JSON object with a list named points" in refused(client, "CMP-4701", answer)
    text = json.dumps(w.answer_for(AGENT, "CMP-4701"))
    s = w.step(AGENT)
    got = w.read(client, K["get"] % "CMP-4701")
    assert s.save_body(got, "Here it is: " + text, "CMP-4701") == s.save_body(got, {"result": text}, "CMP-4701")


def test_code_cannot_tell_a_wrong_answer_from_a_right_one(client):
    """The limit of the form, held here on purpose. An answer that says ORD-4561 arrived on the date promised is well
    formed, holds only the records' ids and figures, and passes: the response is saved and reaches the Approve step.
    SCENARIOS.md and the complaint say it arrived 4 days after the date promised. The complaints handler reads the response
    at the Approve step; nothing in code catches it."""
    s = w.step(AGENT)
    wrong = w.answer_for(AGENT, "CMP-4701")
    wrong["points"][0] = "ORD-4561 reached you on the date we promised."
    got, body, saved, reply = w.run_case(client, AGENT, "CMP-4701", wrong)
    assert "ORD-4561 reached you on the date we promised." in body["response"]
    assert s.approval_body(got, wrong, saved) == {"sent_by": "EMP-3382", "version": 1}
    assert "ORD-4561 arrived 4 days after the date promised" in w.scenario_row("CMP-4701")


def test_only_a_response_ready_to_approve_reaches_the_approval_and_send_complaint_response_takes_the_body(client, store):
    s = w.step(AGENT)
    got, body, saved, reply = w.run_case(client, AGENT, "CMP-4701")
    gate = s.approval_body(got, w.answer_for(AGENT, "CMP-4701"), saved)
    assert gate == {"sent_by": "EMP-3382", "version": 1}
    # before a person approves, the company records no response as sent
    assert not store.data["su_complaints"]["CMP-4701"].get("response_sent")
    # a name that is not the approver the draft names is refused, and nothing is recorded
    wrong = send(client, "CMP-4701", dict(gate, sent_by="EMP-3043"))
    assert wrong.status_code == 409 and wrong.json()["detail"] == ("The complaints handler named on the complaint, EMP-3382, "
                                                                   "approves the response to CMP-4701. Nothing was sent.")
    # the step after the handler's approval
    done = send(client, "CMP-4701", gate)
    assert done.status_code == 200, done.text
    sent = done.json()["response_sent"]
    assert done.json()["applied"] is True and done.json()["kind"] == "change"
    assert sent["sent_by"] == "EMP-3382" and sent["draft_version"] == 1 and sent["sent_on"] == "2026-11-30"
    assert sent["response"] == body["response"]
    assert w.read(client, K["get"] % "CMP-4701")["state"] == "response sent"
    again = send(client, "CMP-4701", gate)
    assert again.status_code == 409 and again.json()["detail"] == "The final response to CMP-4701 was sent on 30 Nov 2026. Nothing was sent."


def test_a_remedy_above_the_limit_goes_to_the_customer_service_lead_and_an_overdue_response_to_the_handler(client):
    s = w.step(AGENT)
    got, _, saved, _ = w.run_case(client, AGENT, "CMP-4703")
    gate = s.approval_body(got, w.answer_for(AGENT, "CMP-4703"), saved)
    assert gate == {"sent_by": "EMP-3043", "version": 1}
    assert send(client, "CMP-4703", dict(gate, sent_by="EMP-3382")).status_code == 409
    assert send(client, "CMP-4703", gate).json()["response_sent"]["sent_by"] == "EMP-3043"
    got, _, saved, _ = w.run_case(client, AGENT, "CMP-4702")
    gate = s.approval_body(got, w.answer_for(AGENT, "CMP-4702"), saved)
    assert gate == {"sent_by": "EMP-3382", "version": 1} and send(client, "CMP-4702", gate).status_code == 200


def test_every_other_complaint_stops_at_the_gate_with_its_reply_and_the_company_sends_nothing(client):
    s = w.step(AGENT)
    none_saved = send(client, "CMP-4704", {"sent_by": "EMP-3382"})
    assert none_saved.status_code == 409 and none_saved.json()["detail"] == "No complaint response is saved for CMP-4704. Nothing was sent."
    for case in ("CMP-4704", "CMP-4705", "CMP-4706"):
        got, _, saved, reply = w.run_case(client, AGENT, case)
        said = w.stops(s.approval_body, got, w.answer_for(AGENT, case), saved)
        assert said == reply and "Saved: version 1" in said and "is not for approval until settled" in said
        no = send(client, case, {"sent_by": "EMP-3382"})
        assert no.status_code == 409 and "it is settled before a response is approved" in no.json()["detail"], case
    # a save held for an administrator's approval does not reach the Approve step
    got = w.read(client, K["get"] % "CMP-4701")
    held = {"message": "A request is pending for an administrator's approval."}
    assert "Saved: not yet." in w.stops(s.approval_body, got, w.answer_for(AGENT, "CMP-4701"), held)


def test_a_complaint_the_system_does_not_hold_fails_the_read_and_a_bad_message_stops_first(client):
    w.check_not_held_and_a_bad_message(client, AGENT)


def test_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved(client):
    w.check_a_read_that_does_not_hang_together(client, AGENT)
    s = w.step(AGENT)
    got = w.read(client, K["get"] % "CMP-4701")
    bad = copy.deepcopy(got)
    bad["points"] = bad["points"][:2]
    assert "the rows are not the acknowledgement" in w.stops(s.prepare, bad, "CMP-4701")
    bad = copy.deepcopy(got)
    bad["added_by_the_company"]["referral_wording"] = ""
    assert "no referral wording" in w.stops(s.prepare, bad, "CMP-4701")
    bad = copy.deepcopy(w.read(client, K["get"] % "CMP-4702"))
    bad["added_by_the_company"]["proposal_the_rules_give"] = K["cases"]["CMP-4701"]
    assert "is not the one the marks give" in w.stops(s.prepare, bad, "CMP-4702"), "an overdue response is not ready on time"


def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked_and_a_held_save_says_so(client):
    w.check_no_reply_when_the_saved_draft_is_not_the_one_checked(client, AGENT)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
def test_the_code_step_texts_run_end_to_end_and_print_what_the_step_file_gives(client, as_json):
    s = w.step(AGENT)
    values = w.check_the_code_step_texts_end_to_end(client, AGENT, as_json)
    gate = (w.workflow(AGENT) / K["steps"][4]).read_text(encoding="utf-8")
    body = json.loads(w.run(w.pasted(gate, "", values, as_json)))
    assert body == s.approval_body(values["get_complaint_response"], values[K["model"]], values["save_complaint_response"])
    assert send(client, "CMP-4701", body).status_code == 200


def test_the_workflow_file_is_in_the_newer_form_and_puts_the_send_behind_an_approval():
    flow = w.check_the_workflow_file(AGENT, events.KINDS)
    assert [s["kind"] for s in flow["steps"]] == ["approval", "tool"]
    approval, send_step = flow["steps"]
    assert "complaints handler" in approval["who_may_approve"] and "customer service lead" in approval["who_may_approve"]
    assert approval["shows"] and approval["if_declined"] and approval["runs_only_when"]
    assert send_step["tool"] == "send_complaint_response" and set(send_step["inputs"]) == {"complaint_id", "sent_by", "version"}
    agent = w.yaml.safe_load((w.AGENTS / AGENT / "agent.yaml").read_text(encoding="utf-8"))
    # the agent never holds the change: it is the workflow's step after the approval
    assert all(c["tool"] != "send_complaint_response" for c in agent["changes"])
    assert all("send_complaint_response" not in need.get("operations", []) for need in agent["needs"])


def test_the_readme_puts_the_send_behind_an_approve_step_and_gives_the_prompt():
    readme = (w.workflow(AGENT) / "README.md").read_text(encoding="utf-8")
    rows = re.findall(r"^\|\s*(\d+)\s*\|([^|]*)\|\s*(\w+)\s*\|", readme, re.M)
    kinds = [kind for _, _, kind in rows]
    assert kinds.count("Approve") == 1 and kinds.count("LLM") == 1 and kinds.index("LLM") < kinds.index("Approve")
    after = [row for row in rows if int(row[0]) > int(rows[kinds.index("Approve")][0])]
    assert after[0][2] == "Tool" and "`send_complaint_response`" in readme.split("| %s |" % after[0][0])[1].splitlines()[0]
    prompt = readme.split("```text\n")[1].split("```")[0]
    for words in ("points", "complaint_id", "one sentence", "JSON"):
        assert words in prompt, words
