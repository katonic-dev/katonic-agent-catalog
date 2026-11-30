"""The workflow of Citizen Correspondence Reply: its code steps, held to this authority at authority date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the case system's
read of a case for a reply gives every sentence, date and section, and code writes the rows and the reply to the
resident. After the reply, an Approve step holds the send for the team leader; the send takes the version from the
Code step "Take the version".
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

CCR = "citizen-correspondence-reply"
if CCR not in FORMS:
    pytest.skip("the workflow folder of Citizen Correspondence Reply is not next to this copy of the authority",
                allow_module_level=True)

REQUESTS = ("REQ-6121", "REQ-6122", "REQ-6123", "REQ-6124", "REQ-6125")


def ccr_run(client, request_id: str):
    """One run of the workflow on this authority up to the Approve step: steps 2 to 7 of workflow/README.md."""
    s = step(CCR)
    asked = s.find_request_id("Draft the reply to service request %s." % request_id)
    case = s.checked_read(read(client, "/cases/requests/%s/reply-case" % asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, "/cases/requests/%s/reply-drafts" % asked, args, "request_id")
    return case, args, saved, s.render_reply(case, saved)


def held(request):
    """The request as it stands, without the count of drafts on file."""
    return {k: v for k, v in request.items() if k != "drafts_on_file"}


def drafts(client, request_id):
    return read(client, "/cases/requests/%s/reply-drafts" % request_id)["items"]


@pytest.mark.parametrize("request_id", REQUESTS)
def test_ccr_a_run_passes_the_checks_of_its_test_and_sends_nothing(client, request_id):
    test = the_test(CCR, "Draft the reply to service request %s." % request_id)
    before = read(client, "/cases/requests/%s" % request_id)
    case, args, saved, reply = ccr_run(client, request_id)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], "/cases/requests/%s/reply-drafts" % request_id) == []
    assert drafts(client, request_id)[-1]["sent"] is False
    after = read(client, "/cases/requests/%s" % request_id)
    assert held(after) == held(before)


def test_ccr_the_reply_has_the_shape_the_desk_reads(client):
    *_, reply = ccr_run(client, "REQ-6125")
    lines = reply.splitlines()
    assert lines[0] == "Summary"
    saved_at = next(i for i, line in enumerate(lines) if line.startswith("Saved: version"))
    assert 2 <= saved_at <= 6, "at most six lines under the heading, the last of them the Saved line"
    assert lines[saved_at + 1] == "" and lines[saved_at + 2] == "Draft case reply. For the team leader. Not issued."
    table = [line for line in lines if line.startswith("|")]
    assert table[0] == "| # | What the reply must hold | What the record shows | Source | Mark |"
    assert all(line.count("|") == 6 for line in table)
    at = lines.index("The reply")
    assert lines[at + 1] == "Format: large print" and lines[-2] == "" and lines[-1].startswith("Proposal: ")


@pytest.mark.parametrize("request_id, proposal", [("REQ-6121", "for the team leader to approve and send"),
                                                  ("REQ-6122", "for the team leader to approve and send"),
                                                  ("REQ-6123", "for the team leader, the accounts differ"),
                                                  ("REQ-6124", "for the team leader, a holding reply; the full reply waits")])
def test_ccr_the_proposal_is_the_first_of_the_list_that_holds(client, request_id, proposal):
    *_, args, saved, reply = ccr_run(client, request_id)
    assert args["proposal"] == proposal


def test_ccr_the_reply_to_the_resident_holds_no_internal_code_and_no_name_of_staff(client):
    for request_id in REQUESTS:
        *_, args, saved, reply = ccr_run(client, request_id)
        text = args["reply_text"]
        assert request_id in text
        for code in ("RES-", "PRM-", "RPL-", "CPF-", "RR-", "REQ-6131", "MISSED-BIN", "COMPLAINT", "Ines Calloway"):
            assert code not in text, (request_id, code)


def test_ccr_a_missed_visit_is_apologised_for_and_given_no_reason(client):
    *_, args, saved, reply = ccr_run(client, "REQ-6122")
    text = args["reply_text"]
    assert "The visit booked for 12 Nov 2026 from 18:00 to 20:00 did not take place. We are sorry." in text
    assert "because" not in text and "reason" not in text
    assert "Your complaint is at stage 1." in text and "by 28 Dec 2026 (SG-22)" in text
    row = next(r for r in args["rows"] if r["mark"] == "not in the record")
    assert row["source"] == "REQ-6131" and row["what_the_record_shows"].endswith("and gives no reason.")


def test_ccr_where_the_accounts_differ_both_are_set_out_and_neither_is_chosen(client):
    *_, args, saved, reply = ccr_run(client, "REQ-6123")
    text = args["reply_text"]
    assert "Our record shows: waste cleared on 25 Nov 2026 at 14:10 by Street Cleansing" in text
    assert 'You told us on 26 Nov 2026 at 16:45: "the waste is still there"' in text
    assert "wrong" not in text and "right" not in text
    row = next(r for r in args["rows"] if r["mark"] == "disagree")
    assert row["source"] == "REQ-6123; SG-35"


def test_ccr_a_holding_reply_is_short_and_says_the_work_is_not_finished(client):
    *_, args, saved, reply = ccr_run(client, "REQ-6124")
    assert args["rows"][1]["mark"] == "not yet"
    assert args["reply_text"] == ("Reference REQ-6124, street light fault, received 28 Nov 2026 at 13:00. This is our reply to "
                                  "your request. Your request is with Highways, street lighting. The work is due by 7 Dec 2026. "
                                  "The work on your request is not finished. If you are not happy with a service, tell us "
                                  "within 12 months of the problem (SG-21).")


def test_ccr_a_recorded_format_is_followed_and_the_flag_is_not_in_the_reply(client):
    *_, args, saved, reply = ccr_run(client, "REQ-6125")
    assert args["reply_format"] == "large print" and args["reply_text"].startswith("Format: large print\n")
    assert "vulnerable" not in args["reply_text"] and "disability" not in args["reply_text"]
    assert args["rows"][-1] == {"what_the_reply_must_hold": "Vulnerable resident", "source": "RES-3187", "mark": "recorded",
                                "what_the_record_shows": "The registry flags RES-3187 Signe Calder as vulnerable: a registered disability (sight loss)."}


def test_ccr_the_send_after_approval_takes_this_runs_version_and_the_approvers_name(client):
    """Steps 7 to 9: the version step gives the version this run saved, and the send that the Approve step lets through
    records that version as sent in the approver's name. A second run gives version 2."""
    s = step(CCR)
    ccr_run(client, "REQ-6121")
    case, args, saved, reply = ccr_run(client, "REQ-6121")
    taken = json.loads(json.dumps(s.version_to_send(case, saved)))
    assert taken["draft_version"] == 2 and taken["reply_id"] == saved["draft"]["reply_id"]
    assert all(d["sent"] is False for d in drafts(client, "REQ-6121")), "nothing is sent before the approval"
    sent = client.post("/cases/requests/REQ-6121/reply-drafts/send", headers=H,
                       json={"draft_version": taken["draft_version"], "sent_by": "A team leader"})
    assert sent.status_code == 200 and sent.json()["sent"]["sent_by"] == "A team leader"
    assert [d["sent"] for d in drafts(client, "REQ-6121")] == [False, True]
    again = client.post("/cases/requests/REQ-6121/reply-drafts/send", headers=H,
                        json={"draft_version": taken["draft_version"], "sent_by": "A team leader"})
    assert again.status_code == 409


def test_ccr_a_case_that_arrives_by_the_event_is_drafted_to_approve_and_send(client):
    made = client.post("/admin/simulate/case-ready-for-reply", headers=H).json()
    *_, args, saved, reply = ccr_run(client, made["item_id"])
    assert args["proposal"] == "for the team leader to approve and send"


@pytest.mark.parametrize("message, fault", [("Draft the reply to the resident.", "It names none."),
                                            ("Compare REQ-6121 with REQ-6122.", "It names REQ-6121, REQ-6122.")])
def test_ccr_a_message_without_one_request_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(CCR).find_request_id(message)
    assert fault in str(stop.value)


def test_ccr_a_request_the_system_does_not_hold_ends_at_the_read(client):
    """The test of REQ-6199: the Tool step's read fails with the system's own words and the run ends before any save."""
    answer = client.get("/cases/requests/REQ-6199/reply-case", headers=H)
    assert answer.status_code == 404 and "REQ-6199" in answer.text


def test_ccr_another_request_than_the_one_asked_for_stops(client):
    with pytest.raises(SystemExit) as stop:
        step(CCR).checked_read(read(client, "/cases/requests/REQ-6121/reply-case"), "REQ-6122")
    assert "The message names REQ-6122 and the request that was read is REQ-6121." in str(stop.value)


def test_ccr_a_read_without_the_section_on_how_to_complain_stops(client):
    case = read(client, "/cases/requests/REQ-6121/reply-case")
    case["added_by_the_authority"]["guide_sections_that_apply"] = [
        g for g in case["added_by_the_authority"]["guide_sections_that_apply"] if g["id"] != "SG-21"]
    with pytest.raises(SystemExit) as stop:
        step(CCR).checked_read(case, "REQ-6121")
    assert "how to complain" in str(stop.value) and str(stop.value).endswith("Nothing was prepared, saved or sent.")


def test_ccr_no_reply_and_no_version_when_the_saved_draft_is_not_the_one_built(client):
    s = step(CCR)
    case, args, saved, _ = ccr_run(client, "REQ-6121")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["reply_text"] = "Your bin was emptied."
    for function in (s.render_reply, s.version_to_send):
        with pytest.raises(SystemExit) as stop:
            function(case, changed)
        assert "does not hold the reply that was built" in str(stop.value)
        with pytest.raises(SystemExit) as stop:
            function(case, {"applied": False, "message": "refused"})
        assert "did not say that the draft reply of REQ-6121 was saved" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("request_id", ["REQ-6122", "REQ-6125"])
def test_ccr_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, request_id):
    s = step(CCR)
    message = "Draft the reply to service request %s." % request_id
    files = code_files_of(CCR)
    found = run(pasted(files["1"], "", {"trigger.request_id": request_id}, as_json))
    assert found == request_id
    assert run(pasted(files["1"], message, {}, as_json)) == request_id
    case = read(client, "/cases/requests/%s/reply-case" % request_id)
    args = json.loads(run(pasted(files["2"], message, {"get_reply_case": case, "find_the_request": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, request_id))
    saved = save(client, "/cases/requests/%s/reply-drafts" % request_id, args, "request_id")
    values = {"get_reply_case": case, "save_case_reply": saved}
    assert run(pasted(files["3"], message, values, as_json)) == s.render_reply(case, saved)
    assert json.loads(run(pasted(files["4"], message, values, as_json))) == s.version_to_send(case, saved)
