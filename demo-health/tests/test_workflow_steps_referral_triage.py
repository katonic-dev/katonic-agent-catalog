"""The workflow of Referral Triage, held to this organisation at organisation date 2026-11-30.

There is no model step: the access system measures every criterion, and code writes every row, the summary and the
proposal. These tests run the steps of ../healthcare/agents/referral-triage/workflow/step.py against the
organisation's real answers, through the same operations the workflow's Tool steps call, and hold each reply to the
checks of the agent's tests.yaml. The general tests of every workflow folder are in test_workflow_steps.py.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import code_step, failures, pasted, read, run, save, step, table_rows, the_test

RT = "referral-triage"
REFERRALS = ("REF-6101", "REF-6102", "REF-6103", "REF-6104", "REF-6105", "REF-6106")


def message(referral_id: str) -> str:
    return "Triage referral %s." % referral_id


def rt_run(client, referral_id: str):
    """One run of the workflow on this organisation: find the referral, read it, build the triage, save, write the reply."""
    s = step(RT)
    asked = s.find_referral_id(message(referral_id))
    triage = read(client, "/access/referrals/%s/triage" % asked)
    body = s.save_body(triage, asked)
    saved = save(client, "/access/referrals/%s/triages" % asked, body, ("referral_id",))
    return triage, body, saved, s.render_reply(triage, saved)


@pytest.mark.parametrize("referral_id", REFERRALS)
def test_rt_each_reply_passes_the_checks_of_its_test(client, referral_id):
    referral = read(client, "/access/referrals/%s" % referral_id)
    triage, body, saved, reply = rt_run(client, referral_id)
    assert failures(reply, the_test(RT, message(referral_id))["checks"]) == [], reply
    drafts = read(client, "/access/referrals/%s/triages" % referral_id)["items"]
    assert drafts[-1]["version"] == saved["draft"]["version"] and drafts[-1]["rows"] == body["rows"]
    assert drafts[-1]["proposal"] == body["proposal"] and drafts[-1]["summary"]
    after = read(client, "/access/referrals/%s" % referral_id)
    assert (after["status"], after["urgency_on_the_form"]) == (referral["status"], referral["urgency_on_the_form"])


@pytest.mark.parametrize("referral_id", REFERRALS)
def test_rt_the_table_has_nine_rows_in_order_each_with_the_systems_sentence_and_standing(client, referral_id):
    triage, body, saved, reply = rt_run(client, referral_id)
    rows = table_rows(reply)
    measures = triage["added_by_the_organisation"]["criterion_measures"]
    assert [r[0] for r in rows] == [str(n) for n in range(1, 10)]
    assert [r[1].split()[0] for r in rows] == ["RC-%d" % n for n in range(1, 10)]
    assert [r[4] for r in rows] == [m["standing"] for m in measures]
    assert [r[2] for r in rows] == [" ".join(m["sentence"].split()) for m in measures]
    summary = reply.split("\n\n")[0].splitlines()
    assert summary[0] == "Summary" and len(summary) - 1 <= 6 and summary[-1].startswith("Saved: version ")


def test_rt_a_flagged_patient_is_named_in_the_row_and_in_the_summary(client):
    triage, body, saved, reply = rt_run(client, "REF-6104")
    flag_row = table_rows(reply)[8]
    assert flag_row[3] == "PAT-1105" and flag_row[4] == "flag on record"
    summary = reply.split("\n\n")[0]
    assert "PAT-1105 Callum Reddaway carries the register's safeguarding flag" in summary
    assert "a child protection plan is in place; the named social worker is told of every appointment" in summary


def test_rt_two_records_that_disagree_are_both_shown_and_neither_chosen(client):
    triage, body, saved, reply = rt_run(client, "REF-6105")
    first = reply.splitlines()[1]
    assert "urgent on the referral form and routine in the referral letter" in first


def test_rt_a_referral_from_inside_the_organisation_names_where_it_was_sent_from(client):
    triage, body, saved, reply = rt_run(client, "REF-6106")
    assert "from PRC-229 Dr Elodie Fenn, sent from the cardiology clinic of Halverne General Hospital" in reply.splitlines()[1]


@pytest.mark.parametrize("standings, proposal", [
    ({"RC-3": "rules silent", "RC-5": "disagree"}, "for the referral coordinator, the rules do not cover it"),
    ({"RC-5": "disagree", "RC-6": "not met"}, "for the referral coordinator, the records disagree"),
    ({"RC-6": "not met", "RC-4": "not met"}, "for the referral coordinator, a two week booking is due"),
    ({"RC-4": "not met", "RC-5": "not met"}, "back to the referrer for information"),
    ({"RC-4": "not met", "RC-8": "not met"}, "for the referral coordinator, a criterion not met"),
    ({"RC-6": "does not apply", "RC-9": "flag on record"}, "for the clinician to grade, every criterion met"),
])
def test_rt_the_proposal_is_the_first_of_the_list_that_holds(standings, proposal):
    every = {"RC-%d" % n: "met" for n in range(1, 10)}
    every.update(standings)
    assert step(RT).proposal_for(every) == proposal


@pytest.mark.parametrize("text, fault", [("Triage the referral.", "It names none."),
                                         ("Compare REF-6101 with REF-6102.", "It names REF-6101, REF-6102.")])
def test_rt_a_message_without_one_referral_id_stops_first(text, fault):
    with pytest.raises(SystemExit) as stop:
        step(RT).find_referral_id(text)
    assert fault in str(stop.value)


def test_rt_a_referral_the_system_does_not_hold_ends_at_the_read(client):
    """The test of REF-6199: the Tool step's read fails with the system's own words and the run ends before any save."""
    answer = client.get("/access/referrals/REF-6199/triage", headers=H)
    assert answer.status_code == 404 and "REF-6199" in answer.text and "nothing was saved" in answer.text


def test_rt_another_referral_than_the_one_asked_for_stops(client):
    with pytest.raises(SystemExit) as stop:
        step(RT).save_body(read(client, "/access/referrals/REF-6101/triage"), "REF-6102")
    assert "The message names REF-6102 and the referral that was read is REF-6101." in str(stop.value)


def test_rt_a_read_with_a_criterion_missing_or_a_standing_outside_the_list_stops(client):
    s = step(RT)
    triage = read(client, "/access/referrals/REF-6101/triage")
    short = json.loads(json.dumps(triage))
    short["added_by_the_organisation"]["criterion_measures"].pop()
    with pytest.raises(SystemExit) as stop:
        s.save_body(short)
    assert "does not measure RC-1 to RC-9" in str(stop.value)
    odd = json.loads(json.dumps(triage))
    odd["added_by_the_organisation"]["criterion_measures"][0]["standing"] = "probably met"
    with pytest.raises(SystemExit) as stop:
        s.save_body(odd)
    assert "a standing outside the list" in str(stop.value)


def test_rt_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(RT)
    triage, body, saved, _ = rt_run(client, "REF-6101")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "back to the referrer for information"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(triage, changed)
    assert "is not the triage that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(triage, {"applied": False, "detail": "refused"})
    assert "did not say the triage of REF-6101 was applied: refused" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("by", ["form", "message"])
def test_rt_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, by):
    s = step(RT)
    text = message("REF-6104") if by == "message" else ""
    form = {"trigger.referral_id": "REF-6104"} if by == "form" else {}
    referral_id = run(pasted(code_step(RT, 1), text, form, as_json))
    assert referral_id == "REF-6104"
    triage = read(client, "/access/referrals/REF-6104/triage")
    body = json.loads(run(pasted(code_step(RT, 2), text, {"get_referral_triage": triage, "find_the_referral": referral_id}, as_json)))
    assert body == s.save_body(triage, referral_id)
    saved = save(client, "/access/referrals/REF-6104/triages", body, ("referral_id",))
    reply = run(pasted(code_step(RT, 3), text, {"get_referral_triage": triage, "save_referral_triage": saved}, as_json))
    assert reply == s.render_reply(triage, saved)
