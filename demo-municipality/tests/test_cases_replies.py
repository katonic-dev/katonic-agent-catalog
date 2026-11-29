"""The cases system, part 2: the reply case, the draft reply and its sending by the team leader. Every right answer of
scenarios/cases-replies.md proved against the service, and every refusal."""
import copy
from pathlib import Path

from conftest import H

CASES = ["REQ-6121", "REQ-6122", "REQ-6123", "REQ-6124", "REQ-6125", "REQ-6199"]
SCEN = Path(__file__).resolve().parent.parent / "scenarios" / "cases-replies.md"


def get(client, path, status=200):
    r = client.get(f"/cases{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/cases{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def case(client, rid):
    return get(client, f"/requests/{rid}/reply-case")


def added(client, rid):
    return case(client, rid)["added_by_the_authority"]


def body(mark="in the reply", proposal="for the team leader to approve and send", **extra):
    return {"rows": [{"what_the_reply_must_hold": "the reference", "what_the_record_shows": "REQ-6121", "mark": mark}],
            "reply_text": "Reference REQ-6121. We emptied your bin on 27 Nov 2026 at 11:20.", "proposal": proposal, **extra}


def test_req_6121_a_closed_case_with_no_complaint_stage(client):
    a = added(client, "REQ-6121")
    assert a["what_was_done"] == ["Bin emptied on 27 Nov 2026 at 11:20 by the collections crew, inside the due date of "
                                  "30 Nov 2026."]
    assert a["case_closed"] is True and a["next_step"] is None
    assert a["next_step_sentence"] == "Nothing further is to be done: the case is closed and no next step is booked."
    assert a["complaint_stage"] is None
    assert a["complaint_stage_sentence"] == "Not a complaint: the reply carries no stage and no stage 2 date."
    assert [s["id"] for s in a["guide_sections_that_apply"]] == ["SG-21", "SG-1", "SG-2", "SG-31", "SG-32", "SG-33", "SG-34",
                                                                 "SG-35"]
    assert a["reply_due_written_out"] == "30 Nov 2026" and a["format_line"] is None
    assert a["format_sentence"] == "No contact preference is recorded for the resident."


def test_req_6122_the_visit_not_carried_out_gives_no_reason_and_stage_2_by_28_dec(client):
    c = case(client, "REQ-6122")
    a = c["added_by_the_authority"]
    assert c["complaint"]["stage"] == 1 and c["complaint"]["request_complained_of"] == "REQ-6131"
    [missed] = a["records_without_reason"]
    assert missed["sentence"] == ("The record of 13 Nov 2026 at 08:30 (REQ-6131) says visit not carried out, for the visit "
                                  "of 12 Nov 2026 from 18:00 to 20:00, and gives no reason.")
    assert a["next_step"]["written_out"] == "3 Dec 2026 from 18:00 to 20:00"
    assert a["reply_due_written_out"] == "30 Nov 2026"
    assert a["complaint_stage"]["last_date_written_out"] == "28 Dec 2026"
    assert "counted from the day of this read, 30 Nov 2026" in a["complaint_stage"]["sentence"]
    assert [w["request_id"] for w in c["work_records"]] == ["REQ-6131"] * 3
    assert c["history"][1]["reply_id"] == "RPL-6201" and "stage 1" in c["history"][1]["reply_text"]
    assert [s["id"] for s in a["guide_sections_that_apply"]][:3] == ["SG-21", "SG-22", "SG-23"]


def test_req_6123_the_team_record_and_the_resident_account_differ(client):
    c = case(client, "REQ-6123")
    a = c["added_by_the_authority"]
    assert a["accounts_differ"] == [
        "The team's record and the resident's account differ: the work record says waste cleared on 25 Nov 2026 at 14:10 by "
        "Street Cleansing, photo held; the resident's message of 26 Nov 2026 at 16:45 says \"the waste is still there\", "
        "photo attached."]
    assert a["next_step"]["written_out"] == "1 Dec 2026 from 09:00 to 12:00" and a["case_closed"] is False
    message = next(h for h in c["history"] if h["kind"] == "resident's message")
    assert message["media_url"].endswith(".jpg") and message["at_written_out"] == "26 Nov 2026 at 16:45"
    assert c["request"]["status_notes"] == "Reopened after the resident's report."


def test_req_6124_nothing_done_yet_a_holding_reply(client):
    a = added(client, "REQ-6124")
    assert a["nothing_done_recorded"] is True and a["what_was_done"] == []
    assert a["work_sentence"] == "No work done is recorded on the request."
    assert a["next_step_sentence"] == "No next step is booked. The request is due by 7 Dec 2026."
    assert a["case_closed"] is False and "SG-34" in a["case_sentence"]


def test_req_6125_large_print_and_the_resident_named(client):
    c = case(client, "REQ-6125")
    a = c["added_by_the_authority"]
    assert a["format_line"] == "Format: large print" and c["contact_preference"]["id"] == "CPF-3187"
    assert a["vulnerability_sentence"] == ("The registry flags RES-3187 Signe Calder as vulnerable: a registered disability "
                                           "(sight loss).")
    assert a["what_was_done"] == ["Bin emptied on 26 Nov 2026 at 09:40 by the assisted collections crew, inside the due "
                                  "date of 26 Nov 2026."]
    assert "SG-3" in [s["id"] for s in a["guide_sections_that_apply"]]


def test_the_contact_preference_and_the_replies_sent(client):
    assert get(client, "/residents/RES-3187/contact-preference")["preference"]["format"] == "large print"
    none = get(client, "/residents/RES-3191/contact-preference")
    assert none["preference"] is None and none["sentence"] == "No contact preference is recorded for RES-3191."
    assert get(client, "/residents/RES-3199/contact-preference", 404)["applied"] is False
    assert get(client, "/replies/RPL-6203")["request_id"] == "REQ-6126"
    assert "RPL-6221" in get(client, "/replies/RPL-6221", 404)["detail"]


def test_a_draft_reply_changes_nothing_takes_an_id_from_6221_and_keeps_versions(client, store):
    before = copy.deepcopy(case(client, "REQ-6121"))
    replies = copy.deepcopy(store.data["cs_replies"])
    first = post(client, "/requests/REQ-6121/reply-drafts", body())
    assert first["kind"] == "draft" and first["draft"]["reply_id"] == "RPL-6221" and first["draft"]["version"] == 1
    second = post(client, "/requests/REQ-6121/reply-drafts", body("not yet"))
    assert second["draft"]["reply_id"] == "RPL-6222" and second["draft"]["version"] == 2
    after = case(client, "REQ-6121")
    assert after["drafts_on_file"] == {"request_triages": 0, "case_replies": 2} and "reply_drafts" not in after["request"]
    assert {**after, "drafts_on_file": before["drafts_on_file"]} == before
    assert store.data["cs_replies"] == replies
    listed = get(client, "/requests/REQ-6121/reply-drafts")
    assert [(v["reply_id"], v["sent"]) for v in listed["items"]] == [("RPL-6221", False), ("RPL-6222", False)]


def test_the_send_needs_a_saved_draft_and_a_name(client):
    refused = post(client, "/requests/REQ-6121/reply-drafts/send", {"sent_by": "Ines Calloway"}, 409)
    assert refused["detail"] == "No draft reply is saved for this request. Nothing was sent." and refused["applied"] is False
    post(client, "/requests/REQ-6121/reply-drafts", body())
    assert post(client, "/requests/REQ-6121/reply-drafts/send", {}, 422)["applied"] is False
    assert post(client, "/requests/REQ-6121/reply-drafts/send", {"sent_by": "  "}, 422)["applied"] is False
    assert post(client, "/requests/REQ-6121/reply-drafts/send", {"sent_by": "Ines", "draft_version": 3}, 409)["applied"] is False


def test_the_team_leader_sends_the_reply_and_the_case_is_not_closed(client):
    post(client, "/requests/REQ-6124/reply-drafts", body("not yet", "for the team leader, a holding reply; the full reply waits"))
    sent = post(client, "/requests/REQ-6124/reply-drafts/send", {"sent_by": "Odessa Fray"})
    assert sent["kind"] == "change" and sent["sent"]["id"] == "RPL-6221" and sent["sent"]["sent_by"] == "Odessa Fray"
    assert sent["sent"]["sent_at"].startswith("2026-11-30")
    rep = get(client, "/replies/RPL-6221")
    assert rep["request_id"] == "REQ-6124" and rep["text"].startswith("Reference REQ-6121")
    c = case(client, "REQ-6124")
    assert c["request"]["status"] == "open" and c["history"][-1]["reply_id"] == "RPL-6221"
    again = post(client, "/requests/REQ-6124/reply-drafts/send", {"sent_by": "Odessa Fray"}, 409)
    assert "already sent" in again["detail"]
    assert get(client, "/requests/REQ-6124/reply-drafts")["items"][0]["sent"] is True
    nxt = post(client, "/requests/REQ-6123/reply-drafts", body())
    assert nxt["draft"]["reply_id"] == "RPL-6222"


def test_a_draft_reply_takes_the_words_an_agent_writes_and_refuses_others(client):
    saved = post(client, "/requests/REQ-6123/reply-drafts",
                 body("Disagree", "Proposal: for the team leader, the accounts differ."))["draft"]
    assert saved["proposal"] == "for the team leader, the accounts differ" and saved["rows"][0]["mark"] == "disagree"
    assert post(client, "/requests/REQ-6123/reply-drafts", body("met"), 422)["applied"] is False
    assert post(client, "/requests/REQ-6123/reply-drafts", body(proposal="send it now"), 422)["applied"] is False
    assert post(client, "/requests/REQ-6123/reply-drafts", {**body(), "reply_text": ""}, 422)["applied"] is False


def test_reset_puts_back_the_replies_a_send_added(client, store):
    from datetime import date

    from municipality_demo.seed import build_all
    post(client, "/requests/REQ-6125/reply-drafts", body())
    post(client, "/requests/REQ-6125/reply-drafts/send", {"sent_by": "Ines Calloway"})
    put_back = client.post("/admin/reset/cases", headers=H).json()["put_back"]
    assert put_back == ["cs_replies", "cs_requests"]
    assert store.data == build_all(date(2026, 11, 30))
    assert post(client, "/requests/REQ-6125/reply-drafts", body())["draft"]["reply_id"] == "RPL-6221"


def test_every_case_of_the_area_file_is_in_the_scenarios_file():
    text = SCEN.read_text(encoding="utf-8")
    assert text.startswith("### Replies")
    for cid in CASES + ["REQ-6126", "REQ-6131", "RPL-6201", "RPL-6202", "RPL-6203", "RPL-6221", "SG-33"]:
        assert cid in text, cid
    for figure in ("28 Dec 2026", "3 Dec 2026 from 18:00 to 20:00", "Format: large print", "No draft reply is saved for this "
                   "request. Nothing was sent.", "12 Nov 2026", "| # |"):
        assert figure in text, figure
