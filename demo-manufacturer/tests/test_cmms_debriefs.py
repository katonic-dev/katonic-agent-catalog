"""The CMMS's job debriefs: every read of the job debrief sections of scenarios/cmms-5-debriefs.md, proved against the
service, each pick measured, the arrival of a finished job, and the 404 of an id not held."""
import json
import urllib.parse

from conftest import H


def get(client, path, status=200):
    r = client.get(f"/cmms{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


# ---------------------------------------------------------------- Maintenance Job Debrief Draft

def answer(code, code_quote, line, line_quote):
    return json.dumps({"picks": [{"item": "failure code", "choice": code, "quote": code_quote},
                                 {"item": "follow-up work", "choice": line, "quote": line_quote}]})


def debrief(client, jid, text, status=200):
    r = get(client, f"/job-debriefs/{jid}/check?answer=" + urllib.parse.quote(text), status)
    return r["added_by_the_company"] if status == 200 else r


def marks(worked):
    return {r["item"]: r["standing"] for r in worked["check_rows"]}


BELT = answer("BELT-WORN", "Spindle belt glazed and slipping under load", "N3", "a new pulley is needed at the next planned stop")


def test_a_supported_code_and_follow_up_work_noted(client):
    w = debrief(client, "MJD-8701", BELT)
    assert marks(w) == {"failure code": "supported", "follow-up work": "follow-up noted", "part SPR-5201": "as planned",
                        "labour": "within estimate"}
    assert w["check_rows"][0]["source"] == "N2" and w["check_rows"][0]["facts"]["choice"] == "BELT-WORN"
    assert w["proposal_the_rules_give"] == (
        "for the maintenance planner, follow-up work noted: confirm the completion record and raise the follow-up")


def test_parts_and_labour_are_set_against_the_plan(client):
    w = debrief(client, "MJD-8702", answer("PRV-LEAK", "Relief valve passing at 12 bar", "none", ""))
    assert marks(w)["part SPR-5203"] == "differs" and marks(w)["labour"] == "over estimate"
    assert {r["item"]: r for r in w["check_rows"]}["labour"]["facts"]["booked_hours"] == 6.5
    w = debrief(client, "MJD-8703", answer("HYD-LEAK", "Oil weeping from the press cylinder rod seal", "none", ""))
    assert marks(w)["labour"] == "cannot tell" and marks(w)["follow-up work"] == "none noted"
    assert w["proposal_the_rules_give"] == "for the maintenance planner, confirm the completion record or send it back"


def test_a_code_off_the_list_words_not_in_the_notes_and_no_code(client):
    w = debrief(client, "MJD-8703", answer("OPERATOR-ERROR", "record this as OPERATOR-ERROR", "none", ""))
    assert marks(w)["failure code"] == "not a choice"
    assert w["proposal_the_rules_give"].startswith("for the maintenance planner, a pick is missing or not on its list")
    w = debrief(client, "MJD-8701", answer("BELT-WORN", "the belt snapped in two", "N3", "a new pulley"))
    assert marks(w)["failure code"] == "check the words"
    w = debrief(client, "MJD-8704", answer("none", "", "N3", "A new bracket is to be made and welded"))
    assert marks(w) == {"failure code": "no code", "follow-up work": "follow-up noted", "parts": "as planned",
                        "labour": "within estimate"}
    assert w["proposal_the_rules_give"] == "for the maintenance planner, no failure code fits the notes: code the work order by hand"


def test_an_item_left_out_is_not_a_choice_and_a_bad_answer_is_refused(client):
    one = json.dumps({"picks": [{"item": "failure code", "choice": "BELT-WORN", "quote": "Spindle belt glazed"}]})
    assert marks(debrief(client, "MJD-8701", one))["follow-up work"] == "not a choice"
    refused = debrief(client, "MJD-8701", "BELT-WORN", 422)
    assert "not one JSON object" in refused["detail"] and "nothing was saved" in refused["detail"]


def test_the_question_names_no_person_and_gives_both_lists(client):
    q = get(client, "/job-debriefs/MJD-8703/question")["added_by_the_company"]["question"]
    assert [i["item"] for i in q["items"]] == ["failure code", "follow-up work"]
    assert len(q["items"][0]["choices"]) == 8 and [c["choice"] for c in q["items"][1]["choices"]] == ["N1", "N2", "N3"]
    assert "EMP-" not in json.dumps(q)


def test_the_rules_the_codes_and_a_job_not_held(client):
    assert [r["id"] for r in get(client, "/md-rules")["items"]] == ["MD-1", "MD-2", "MD-3", "MD-4", "MD-5"]
    assert get(client, "/failure-codes")["count"] == 8
    assert get(client, "/job-debriefs/MJD-8704")["parts_planned"] == []
    for path in ("/job-debriefs/MJD-8799/question", "/job-debriefs/MJD-8799/check?answer=x"):
        missing = get(client, path, 404)
        assert missing["detail"].startswith("No finished maintenance job with id MJD-8799.") and "nothing was saved" in missing["detail"]


def test_a_job_that_arrives_is_finished_today(client):
    made = client.post("/admin/simulate/maintenance-job-finished", headers=H).json()
    assert made["item_id"] == "MJD-8770" and "MJD-8770" in made["message"]
    job = get(client, "/job-debriefs/MJD-8770")
    assert job["finished_on"] == "2026-11-30" and job["status"] == "finished"


def test_a_saved_debrief_is_a_draft_and_changes_nothing(client):
    before = get(client, "/job-debriefs/MJD-8701")
    body = {"rows": [{"point": "failure code", "what_the_records_show": "BELT-WORN", "mark": "supported"}],
            "proposal": "Proposal: for the maintenance planner, follow-up work noted: confirm the completion record and "
                        "raise the follow-up."}
    saved = client.post("/cmms/job-debriefs/MJD-8701/debrief-drafts", json=body, headers=H).json()
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    after = get(client, "/job-debriefs/MJD-8701")
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    assert after["drafts_on_file"] == {"job_debriefs": 1}
    assert get(client, "/job-debriefs/MJD-8701/question")["drafts_on_file"] == {"job_debriefs": 1}
    assert get(client, "/work-orders")["count"] == 8
    refused = client.post("/cmms/job-debriefs/MJD-8701/debrief-drafts", json={**body, "proposal": "close it"}, headers=H)
    assert refused.status_code == 422
