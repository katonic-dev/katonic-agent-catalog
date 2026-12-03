"""The workflow of Offer Letter Check: its code steps, held to this company at company date 2026-11-30.

The helpers are in hr_workflow_steps.py. The workflow has no model step: the people system's read gives every row of
the check and every figure of the covering note, and code writes the note and the reply. The one change, recording
the letter as sent, runs only after the HR business partner approves, with the arguments the last Code step gives.
"""
import json

import pytest

from conftest import H
from hr_workflow_steps import (as_mcp, changed, code_files_of, has_form, pasted, passes_its_test, read, run, save,
                               shapes_of, single_message_inputs, step, stops, table_rows)

OL = "offer-letter-check"
if not has_form(OL):
    pytest.skip("the workflow folder of Offer Letter Check is not next to this copy of the company", allow_module_level=True)

P = "/people/offers/%s"
CASES = ("OFR-5301", "OFR-5302", "OFR-5303", "OFR-5304", "OFR-5305")


def held(client, offer_id: str) -> dict:
    """The offer as the people system holds it, from the list of offers."""
    found = [x for x in read(client, "/people/offers")["items"] if x["id"] == offer_id]
    assert len(found) == 1, offer_id
    return {k: v for k, v in found[0].items() if k != "drafts_on_file"}


def ol_run(client, offer_id: str):
    """One run of the workflow on this company up to the approval: steps 2 to 7 of workflow/README.md."""
    s = step(OL)
    asked = s.find_offer_id("Check offer %s." % offer_id)
    got = read(client, P % asked + "/check")
    args = json.loads(json.dumps(s.save_body(got, asked)))
    saved = save(client, P % asked + "/checks", args)
    return got, args, saved, s.render_reply(got, saved)


def test_ol_every_test_that_sends_one_message_is_a_case_here():
    assert sorted(single_message_inputs(OL)) == sorted(["Check offer %s." % c for c in CASES + ("OFR-5399",)])


@pytest.mark.parametrize("offer_id", CASES)
def test_ol_a_run_passes_the_checks_of_its_test_and_sends_nothing(client, offer_id):
    before = held(client, offer_id)
    got, args, saved, reply = ol_run(client, offer_id)
    passes_its_test(client, OL, "Check offer %s." % offer_id, reply, P % offer_id + "/checks")
    after = held(client, offer_id)
    assert after["state"] == "ready to send" and after == before
    assert [r[4] for r in table_rows(reply)] == [r["mark"] for r in args["rows"]]
    assert read(client, P % offer_id + "/checks")["items"][-1]["letter"] == args["letter"]


def test_ol_the_covering_note_holds_the_systems_figures_and_nothing_else(client):
    *_, args, saved, reply = ol_run(client, "OFR-5301")
    assert args["letter"] == ("Dear Isolde Penhallow,\nWe are pleased to offer you the position of service planner at Tarnwell "
                              "Services.\nYour start date is 29 Dec 2026. Your yearly salary is USD 46,000.\nThe offer letter "
                              "and the contract are attached. Please accept the offer by 7 Dec 2026.\nThe HR team, Tarnwell Services")
    *_, args, saved, reply = ol_run(client, "OFR-5305")
    assert "USD 19,800 for 3 days a week, worked out from a full-time yearly salary of USD 33,000." in args["letter"]
    for kept_out in ("OFR-", "CAN-", "REQ-", "EMP-", "POS-", "OF-", "band", "%", "score"):
        assert kept_out not in args["letter"]


def test_ol_the_control_point_takes_a_row_and_a_summary_line(client):
    *_, args, saved, reply = ol_run(client, "OFR-5302")
    assert [r["mark"] for r in args["rows"]][-1] == "control point" and len(args["rows"]) == 9
    assert "Control point: approver and drafter, as the offer shows it. It names the record only, and no person is accused." in reply


def test_ol_after_the_approval_the_send_records_the_letter_of_this_run(client):
    s = step(OL)
    got, args, saved, reply = ol_run(client, "OFR-5301")
    got2, args2, saved2, reply2 = ol_run(client, "OFR-5301")
    sending = s.send_arguments(got2, saved2)
    assert sending == {"offer_id": "OFR-5301", "draft_version": 2, "sent_by": "Dorian Elsdon"}
    sent = client.post("/people/offers/send-letter", headers=H, json=sending)
    assert sent.status_code == 200, sent.text
    offer = held(client, "OFR-5301")
    assert offer["state"] == "awaiting response" and offer["sent_by"] == "Dorian Elsdon"
    assert offer["letter_sent"] == {"text": args2["letter"], "from_check_version": 2}
    assert offer["salary_paid"] == got["salary_paid"]
    again = client.post("/people/offers/send-letter", headers=H, json=sending)
    assert again.status_code == 409 and "not ready to send. Nothing was sent." in again.text


def test_ol_a_save_that_was_not_made_as_checked_gives_nothing_to_approve(client):
    s = step(OL)
    got, args, saved, _ = ol_run(client, "OFR-5303")
    waiting = {"error": "This tool call requires approval by an administrator."}
    assert "Saved: not yet. The draft waits for an administrator's approval." in s.render_reply(got, waiting)
    assert "there is nothing to approve. Nothing was sent." in stops(s.send_arguments, got, waiting)
    other = changed(saved)
    other["draft"]["letter"] = "Dear candidate, welcome."
    assert "does not hold the rows, the covering note and the proposal" in stops(s.send_arguments, got, other)
    assert "did not say that the check of offer OFR-5303 was saved" in stops(s.render_reply, got, {"applied": False})


def test_ol_an_offer_that_arrives_by_the_event_is_checked_and_waits_for_the_approval(client):
    made = client.post("/admin/simulate/offer-drafted", headers=H).json()
    got, args, saved, reply = ol_run(client, made["item_id"])
    assert reply.splitlines()[-1].startswith("Proposal: ") and held(client, made["item_id"])["state"] == "ready to send"


def test_ol_an_offer_the_system_does_not_hold_ends_at_the_read(client):
    """Test 7 of tests.yaml: the Tool step's read fails with the system's own words and the run ends before any save."""
    answer = client.get(P % "OFR-5399" + "/check", headers=H)
    assert answer.status_code == 404
    assert "The people system holds no offer with that id" in answer.text and "OFR-5399" in answer.text


@pytest.mark.parametrize("message", shapes_of("offer_id", "OFR-5301", "Check offer OFR-5301."))
def test_ol_the_first_step_reads_the_id_in_every_shape_a_run_sends(message):
    assert step(OL).find_offer_id(message) == "OFR-5301"


@pytest.mark.parametrize("message, fault", [("Check the offer for the planner.", "It names none."),
                                            ("Check OFR-5301 and OFR-5302.", "It names OFR-5301, OFR-5302.")])
def test_ol_a_message_without_one_offer_id_stops_first(message, fault):
    assert fault in stops(step(OL).find_offer_id, message)


def test_ol_another_offer_than_the_one_asked_for_stops(client):
    said = stops(step(OL).save_body, read(client, P % "OFR-5301" + "/check"), "OFR-5302")
    assert said.startswith("The message names OFR-5302 and the offer that was read is OFR-5301.")


def _wrong_proposal(got):
    got["added_by_the_company"]["proposal_the_rules_give"] = "back to the recruiter to correct the offer"
    return "is not the one the rows give"


def _unknown_mark(got):
    got["added_by_the_company"]["rule_measures"][1]["standing"] = "over the band"
    return 'has the standing "over the band"'


def _rule_missing(got):
    del got["added_by_the_company"]["rule_measures"][3]
    return "do not start with OF-1"


def _control_point_dropped(got):
    del got["added_by_the_company"]["rule_measures"][-1]
    return "the control point row does not match"


def _letter_without_a_name(got):
    got["added_by_the_company"]["letter"]["candidate_name"] = ""
    return "the figures of the covering note are not all given"


@pytest.mark.parametrize("wrong", [_wrong_proposal, _unknown_mark, _rule_missing, _control_point_dropped,
                                   _letter_without_a_name], ids=lambda f: f.__name__.strip("_"))
def test_ol_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved(client, wrong):
    got = changed(read(client, P % "OFR-5302" + "/check"))
    fault = wrong(got)
    said = stops(step(OL).save_body, got, "OFR-5302")
    assert fault in said and said.endswith("Nothing was checked, drafted or saved."), said
    assert read(client, P % "OFR-5302" + "/checks")["items"] == []


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("offer_id", ["OFR-5302", "OFR-5305"])
def test_ol_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, offer_id):
    s = step(OL)
    message = "Check offer %s." % offer_id
    files = code_files_of(OL)
    assert run(pasted(files["1"], message, {}, as_json)) == offer_id
    found = run(pasted(files["1"], "", {"trigger.offer_id": offer_id}, as_json))
    assert found == offer_id
    got = read(client, P % offer_id + "/check")
    args = json.loads(run(pasted(files["2"], message, {"get_offer_check": got, "find_the_offer": found}, as_json)))
    assert args == s.save_body(got, offer_id)
    assert json.loads(run(pasted(files["2"], message, {"get_offer_check": as_mcp(got), "find_the_offer": found}, as_json))) == args
    saved = save(client, P % offer_id + "/checks", args)
    reply = run(pasted(files["3"], message, {"get_offer_check": got, "save_offer_check": saved}, as_json))
    assert reply == s.render_reply(got, saved)
    sending = json.loads(run(pasted(files["4"], message, {"get_offer_check": got, "save_offer_check": as_mcp(saved)}, as_json)))
    assert sending == s.send_arguments(got, saved)
