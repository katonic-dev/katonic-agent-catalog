"""The workflow of Prior Authorisation Check, held to this organisation at organisation date 2026-11-30.

There is no model step: the revenue system measures every payer rule PR-1 to PR-9 in one read of the request, and code
writes every row, the summary and the proposal. These tests run the steps of
../healthcare/agents/prior-authorisation-check/workflow/step.py against the organisation's real answers, through the
same operations the workflow's Tool steps call, and hold each reply to the checks of the agent's tests.yaml. The
general tests of every workflow folder are in test_workflow_steps.py.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import code_step, failures, pasted, read, run, save, step, table_rows, the_test

PAC = "prior-authorisation-check"
REQUESTS = ("PA-8101", "PA-8102", "PA-8103", "PA-8104", "PA-8105", "PA-8106", "PA-8115")


def message(request_id: str) -> str:
    return "Check prior authorisation %s." % request_id


def pac_run(client, request_id: str):
    """One run of the workflow on this organisation: find the request, read it, build the check, save, write the reply."""
    s = step(PAC)
    asked = s.find_request_id(message(request_id))
    check = read(client, "/revenue/authorisation-requests/%s/check" % asked)
    body = s.save_body(check, asked)
    saved = save(client, "/revenue/authorisation-requests/%s/checks" % asked, body, ("request_id",))
    return check, body, saved, s.render_reply(check, saved)


@pytest.mark.parametrize("request_id", REQUESTS)
def test_pac_each_reply_passes_the_checks_of_its_test(client, request_id):
    request = read(client, "/revenue/authorisation-requests/%s" % request_id)
    check, body, saved, reply = pac_run(client, request_id)
    assert failures(reply, the_test(PAC, message(request_id))["checks"]) == [], reply
    drafts = read(client, "/revenue/authorisation-requests/%s/checks" % request_id)["items"]
    assert drafts[-1]["version"] == saved["draft"]["version"] and drafts[-1]["rows"] == body["rows"]
    assert drafts[-1]["proposal"] == body["proposal"] and drafts[-1]["summary"]
    after = read(client, "/revenue/authorisation-requests/%s" % request_id)
    assert (after["status"], after["sent_on"], after["payer_replies"]) == (request["status"], request["sent_on"],
                                                                           request["payer_replies"])


@pytest.mark.parametrize("request_id", REQUESTS)
def test_pac_one_row_for_each_measure_in_order_with_the_systems_sentence_and_standing(client, request_id):
    check, body, saved, reply = pac_run(client, request_id)
    rows = table_rows(reply)
    measures = check["added_by_the_organisation"]["rule_measures"]
    assert [r[0] for r in rows] == [str(n) for n in range(1, len(measures) + 1)]
    assert [r[3] for r in rows] == [m["rule"] if m["rule"].startswith("PR-") else "-" for m in measures]
    assert [r[5] for r in rows] == [m["standing"] for m in measures]
    assert all(" ".join(m["sentence"].split()) in r[2] for r, m in zip(rows, measures))
    assert [r[4] for r in rows] == [m["source"] for m in measures]
    assert body["proposal"] == check["added_by_the_organisation"]["proposal_the_rules_give"]
    summary = reply.split("\n\n")[0].splitlines()
    assert summary[0] == "Summary" and len(summary) - 1 <= 6 and summary[-1].startswith("Saved: version ")


def test_pac_the_documents_row_names_each_document_with_its_kind_and_state(client):
    check, body, saved, reply = pac_run(client, "PA-8101")
    pr4 = next(r for r in table_rows(reply) if r[3] == "PR-4")
    assert pr4[2].endswith("The documents asked: referral, administrative, complete; specialist assessment, clinical, "
                           "complete; imaging report, clinical, complete; consent to share records, from the patient, complete.")
    check, body, saved, reply = pac_run(client, "PA-8102")
    pr4 = next(r for r in table_rows(reply) if r[3] == "PR-4")
    assert "physiotherapy assessment, clinical, incomplete" in pr4[2] and pr4[5] == "incomplete"


def test_pac_a_pended_request_stays_open_in_the_row_and_in_the_summary(client):
    check, body, saved, reply = pac_run(client, "PA-8102")
    summary = reply.split("\n\n")[0]
    assert "PR-9 pended: ORG-501 pended PA-8102 on 26 Nov 2026 and asked for: \"signed physiotherapy assessment needed\"." in summary
    assert "The request stays open and is not refused." in summary


def test_pac_a_flagged_patient_is_named_in_a_row_of_his_own_and_in_the_summary(client):
    check, body, saved, reply = pac_run(client, "PA-8104")
    flag_row = table_rows(reply)[-1]
    assert flag_row[1:2] == ["Vulnerable patient"] and flag_row[3:] == ["-", "PAT-1153", "recorded"]
    assert "a learning disability; a named carer attends appointments" in flag_row[2]
    summary = reply.split("\n\n")[0]
    assert "PAT-1153 Matthias Orle carries the register's vulnerability flag" in summary
    assert "no coverage, the patient pays for themselves" in summary.splitlines()[1]


def test_pac_two_records_that_disagree_are_both_shown_and_neither_chosen(client):
    check, body, saved, reply = pac_run(client, "PA-8105")
    pr5 = next(r for r in table_rows(reply) if r[3] == "PR-5")
    assert pr5[2] == "REF-6194 gives HX-PE420 gastroscopy; PA-8105 gives HX-PE425 colonoscopy. Both stand; neither is chosen."
    assert "which procedure the request is for" in reply.split("\n\n")[0]


def m(rule, standing):
    return {"rule": rule, "standing": standing}


@pytest.mark.parametrize("standings, proposal", [
    ([m("PR-2", "rules silent"), m("PR-5", "disagree")], "for the authorisation officer, the rules are silent"),
    ([m("PR-5", "disagree"), m("PR-3", "satisfied")], "for the authorisation officer, the records disagree"),
    ([m("PR-8", "recorded"), m("PR-1", "does not apply")], "for the authorisation officer, not needed"),
    ([m("PR-2", "not needed"), m("PR-9", "pended")], "for the authorisation officer, not needed"),
    ([m("PR-6", "met"), m("PR-3", "satisfied"), m("PR-1", "not met")], "for the authorisation officer, not needed"),
    ([m("PR-1", "not met")], "back to the clinic for documents"),
    ([m("PR-4", "missing")], "back to the clinic for documents"),
    ([m("PR-7", "not met")], "back to the clinic for documents"),
    ([m("PR-9", "pended")], "back to the clinic for documents"),
    ([m("PR-2", "needed"), m("register flag", "recorded"), m("PR-3", "not met")], "for the authorisation officer, ready to send"),
])
def test_pac_the_proposal_is_the_first_of_the_list_that_holds(standings, proposal):
    every = [m(r, "met") for r in ("PR-1", "PR-4", "PR-5", "PR-7")] + [m(r, "does not apply") for r in ("PR-6", "PR-8", "PR-9")]
    assert step(PAC).proposal_for(every + standings) == proposal


@pytest.mark.parametrize("text, fault", [("Check the prior authorisation.", "It names none."),
                                         ("Compare PA-8101 with PA-8102.", "It names PA-8101, PA-8102.")])
def test_pac_a_message_without_one_request_id_stops_first(text, fault):
    with pytest.raises(SystemExit) as stop:
        step(PAC).find_request_id(text)
    assert fault in str(stop.value) and "Nothing was checked or saved." in str(stop.value)


def test_pac_a_request_the_system_does_not_hold_ends_at_the_read(client):
    """The test of PA-8199: the Tool step's read fails with the system's own words and the run ends before any save.
    Those words pass the checks of the test's reply."""
    answer = client.get("/revenue/authorisation-requests/PA-8199/check", headers=H)
    assert answer.status_code == 404 and "nothing was saved" in answer.text
    assert failures(answer.json()["detail"], the_test(PAC, message("PA-8199"))["checks"]) == [], answer.text


def test_pac_another_request_than_the_one_asked_for_stops(client):
    with pytest.raises(SystemExit) as stop:
        step(PAC).save_body(read(client, "/revenue/authorisation-requests/PA-8101/check"), "PA-8102")
    assert "The message names PA-8102 and the request that was read is PA-8101." in str(stop.value)


def test_pac_a_broken_read_stops(client):
    s = step(PAC)
    check = read(client, "/revenue/authorisation-requests/PA-8104/check")
    short = json.loads(json.dumps(check))
    short["added_by_the_organisation"]["rule_measures"] = [x for x in short["added_by_the_organisation"]["rule_measures"]
                                                           if x["rule"] != "PR-7"]
    with pytest.raises(SystemExit) as stop:
        s.save_body(short)
    assert "does not measure each of PR-1 to PR-9" in str(stop.value)
    odd = json.loads(json.dumps(check))
    odd["added_by_the_organisation"]["rule_measures"][0]["standing"] = "probably met"
    with pytest.raises(SystemExit) as stop:
        s.save_body(odd)
    assert "a standing outside the list" in str(stop.value)
    no_flag = json.loads(json.dumps(check))
    no_flag["added_by_the_organisation"]["rule_measures"].pop()
    with pytest.raises(SystemExit) as stop:
        s.save_body(no_flag)
    assert "the measure of the flag do not agree" in str(stop.value)
    wrong = json.loads(json.dumps(check))
    wrong["added_by_the_organisation"]["proposal_the_rules_give"] = "for the authorisation officer, ready to send"
    with pytest.raises(SystemExit) as stop:
        s.save_body(wrong)
    assert "does not follow the standings it gives" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.save_body({"detail": "something went wrong"})
    assert "The prior authorisation request was not read." in str(stop.value)


def test_pac_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(PAC)
    check, body, saved, _ = pac_run(client, "PA-8101")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "back to the clinic for documents"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(check, changed)
    assert "is not the check that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(check, {"applied": False, "detail": "refused"})
    assert "did not say the check of PA-8101 was applied: refused" in str(stop.value)


def test_pac_a_request_that_arrives_by_the_event_runs_through_the_steps(client):
    """The three templates of the arrival procedure-booked, each with the proposal the scenarios give it."""
    s = step(PAC)
    expected = ["for the authorisation officer, ready to send", "back to the clinic for documents",
                "for the authorisation officer, not needed"]
    for proposal in expected:
        answer = client.post("/admin/simulate/procedure-booked", headers=H)
        assert answer.status_code == 200, answer.text
        check, body, saved, reply = pac_run(client, answer.json()["item_id"])
        assert body["proposal"] == proposal and reply.splitlines()[-1] == "Proposal: " + proposal


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("by", ["form", "message"])
def test_pac_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, by):
    s = step(PAC)
    text = message("PA-8104") if by == "message" else ""
    form = {"trigger.request_id": "PA-8104"} if by == "form" else {}
    request_id = run(pasted(code_step(PAC, 1), text, form, as_json))
    assert request_id == "PA-8104"
    check = read(client, "/revenue/authorisation-requests/PA-8104/check")
    body = json.loads(run(pasted(code_step(PAC, 2), text, {"get_authorisation_check": check, "find_the_request": request_id}, as_json)))
    assert body == s.save_body(check, request_id)
    saved = save(client, "/revenue/authorisation-requests/PA-8104/checks", body, ("request_id",))
    reply = run(pasted(code_step(PAC, 3), text, {"get_authorisation_check": check, "save_authorisation_check": saved}, as_json))
    assert reply == s.render_reply(check, saved)
