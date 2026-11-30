"""The workflow of Credentialing and Privileges Check, held to this organisation at organisation date 2026-11-30.

There is no model step: the quality system measures every requirement against the privileges rules, and code writes
every row, the summary and the proposal. These tests run the steps of
../healthcare/agents/credentialing-and-privileges-check/workflow/step.py against the organisation's real answers,
through the same operations the workflow's Tool steps call, and hold each reply to the checks of the agent's tests.yaml.
The general tests of every workflow folder are in test_workflow_steps.py.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import code_step, failures, pasted, read, run, save, step, table_rows, the_test

CPC = "credentialing-and-privileges-check"
FILES = ("CRD-9301", "CRD-9302", "CRD-9303", "CRD-9304", "CRD-9305")
ROWS = {"CRD-9301": 11, "CRD-9302": 10, "CRD-9303": 10, "CRD-9304": 10, "CRD-9305": 10}


def message(file_id: str) -> str:
    return "Check credentialing file %s." % file_id


def cpc_run(client, file_id: str, text: str = None):
    """One run of the workflow on this organisation: find the file, read it, build the check, save, write the reply."""
    s = step(CPC)
    asked = s.find_file_id(message(file_id) if text is None else text)
    file = read(client, "/quality/credentialing-files/%s/check" % asked)
    body = s.save_body(file, asked)
    saved = save(client, "/quality/credentialing-files/%s/checks" % asked, body, ("file_id",))
    return file, body, saved, s.render_reply(file, saved)


def broken(file: dict) -> dict:
    return json.loads(json.dumps(file))


@pytest.mark.parametrize("file_id", FILES)
def test_cpc_each_reply_passes_the_checks_of_its_test(client, file_id):
    before = read(client, "/quality/credentialing-files/%s" % file_id)
    register = read(client, "/quality/privileges")
    file, body, saved, reply = cpc_run(client, file_id)
    assert failures(reply, the_test(CPC, message(file_id))["checks"]) == [], reply
    drafts = read(client, "/quality/credentialing-files/%s/checks" % file_id)["items"]
    assert drafts[-1]["version"] == saved["draft"]["version"] and drafts[-1]["rows"] == body["rows"]
    assert drafts[-1]["proposal"] == body["proposal"] and drafts[-1]["summary"] == body["summary"]
    assert drafts[-1]["drafted_by"] == "Credentialing and Privileges Check (workflow form)"
    after = read(client, "/quality/credentialing-files/%s" % file_id)
    assert (after["state"], after["decided_on"]) == (before["state"], before["decided_on"])
    assert read(client, "/quality/privileges") == register


@pytest.mark.parametrize("file_id", FILES)
def test_cpc_the_table_has_one_row_for_each_measure_in_order_with_the_systems_sentence_and_standing(client, file_id):
    file, body, saved, reply = cpc_run(client, file_id)
    measures = file["added_by_the_organisation"]["requirement_measures"]
    rows = table_rows(reply)
    assert len(rows) == ROWS[file_id] == len(measures)
    assert [r[0] for r in rows] == [str(n) for n in range(1, len(rows) + 1)]
    assert [r[1] for r in rows] == [m["item"] for m in measures]
    assert [r[2] for r in rows] == [" ".join(m["sentence"].split()) for m in measures]
    assert [(r[3], r[4], r[5]) for r in rows] == [(m["rule"], m["source"], m["standing"]) for m in measures]
    assert rows[0][5] == "recorded" and all(r[5] != "recorded" for r in rows[1:])
    summary = reply.split("\n\n")[0].splitlines()
    assert summary[0] == "Summary" and len(summary) - 1 <= 6 and summary[-1].startswith("Saved: version ")
    assert reply.splitlines()[-1] == "Proposal: " + file["added_by_the_organisation"]["proposal_the_rules_give"]


def test_cpc_a_qualification_is_recorded_as_held_and_is_not_a_privilege(client):
    file, body, saved, reply = cpc_run(client, "CRD-9301")
    rows = table_rows(reply)
    qualification = [r for r in rows if r[3] == "CP-6"]
    assert len(qualification) == 1 and qualification[0][1] == "a certificate in endoscopic ultrasound"
    assert qualification[0][5] == "not a privilege" and "no privilege was asked or granted for it" in qualification[0][2]
    assert "endoscopic ultrasound" not in rows[0][2]
    assert "Renewal of gastroscopy (HX-PE420), granted to 31 Dec 2026 in the privileges register; colonoscopy " \
           "(HX-PE425), granted to 31 Dec 2026 in the privileges register." in reply.splitlines()[1]


def test_cpc_two_records_that_disagree_are_both_shown_and_neither_chosen(client):
    file, body, saved, reply = cpc_run(client, "CRD-9304")
    disagree = [r for r in table_rows(reply) if r[5] == "disagree"]
    assert len(disagree) == 1 and disagree[0][3] == "CP-1"
    assert "expires 18 Jun 2027 by the file's copy of the certificate" in disagree[0][2]
    assert "expires 20 Dec 2026 by the check of the Council's register" in disagree[0][2]
    assert "neither is chosen" in reply.splitlines()[2]


def test_cpc_items_within_90_days_are_named_with_their_dates_and_change_no_proposal(client):
    file, body, saved, reply = cpc_run(client, "CRD-9302")
    assert "Within the 90 days to 28 Feb 2027: registration, expiring 13 Feb 2027." in reply.splitlines()[3]
    file, body, saved, reply = cpc_run(client, "CRD-9303")
    assert "Within the 90 days to 28 Feb 2027: resuscitation training, expiring 30 Nov 2026." in reply.splitlines()[3]
    assert body["proposal"] == "back to the practitioner, documents to send"


@pytest.mark.parametrize("iso, words", [("2026-11-22", "22 Nov 2026"), ("2027-01-04", "4 Jan 2027"),
                                        ("2026-12-31", "31 Dec 2026"), ("", "not recorded"), ("soon", "soon")])
def test_cpc_the_received_day_is_written_as_the_systems_sentences_write_a_date(iso, words):
    assert step(CPC).written(iso) == words


@pytest.mark.parametrize("standings, proposal", [
    ({"CP-1": "rules silent", "CP-2": "disagree"}, "for the medical staffing officer, the rules are silent"),
    ({"CP-1": "disagree", "CP-5": "not met"}, "for the medical staffing officer, the records disagree"),
    ({"CP-7": "not met", "CP-2": "not met"}, "for the credentials committee, a requirement not met"),
    ({"CP-8": "missing", "CP-1": "within 90 days"}, "back to the practitioner, documents to send"),
    ({"CP-3": "within 90 days", "CP-6": "not a privilege", "CP-7": "does not apply"},
     "for the credentials committee, every requirement met"),
])
def test_cpc_the_proposal_is_the_first_of_the_list_that_holds(standings, proposal):
    every = {"-": "recorded", "CP-1": "met", "CP-2": "met", "CP-3": "met", "CP-5": "met", "CP-6": "does not apply",
             "CP-7": "met", "CP-8": "met"}
    every.update(standings)
    assert step(CPC).proposal_for([{"rule": r, "standing": s} for r, s in every.items()]) == proposal


@pytest.mark.parametrize("text, fault", [("Check the credentialing file.", "It names none."),
                                         ("Compare CRD-9301 with CRD-9302.", "It names CRD-9301, CRD-9302.")])
def test_cpc_a_message_without_one_file_id_stops_first(text, fault):
    with pytest.raises(SystemExit) as stop:
        step(CPC).find_file_id(text)
    assert fault in str(stop.value)


def test_cpc_a_file_the_system_does_not_hold_ends_at_the_read(client):
    """The test of CRD-9399: the Tool step's read fails with the system's own words and the run ends before any save."""
    answer = client.get("/quality/credentialing-files/CRD-9399/check", headers=H)
    assert answer.status_code == 404 and "CRD-9399" in answer.text and "nothing was saved" in answer.text
    assert client.get("/quality/credentialing-files/CRD-9399/checks", headers=H).status_code == 404


def test_cpc_another_file_than_the_one_asked_for_stops(client):
    with pytest.raises(SystemExit) as stop:
        step(CPC).save_body(read(client, "/quality/credentialing-files/CRD-9301/check"), "CRD-9302")
    assert "The message names CRD-9302 and the credentialing file that was read is CRD-9301." in str(stop.value)


def test_cpc_a_broken_read_stops_before_the_save(client):
    s = step(CPC)
    file = read(client, "/quality/credentialing-files/CRD-9301/check")
    faults = []
    odd = broken(file)
    odd["added_by_the_organisation"]["requirement_measures"][2]["standing"] = "probably met"
    faults.append((odd, "a standing outside the list"))
    short = broken(file)
    short["added_by_the_organisation"]["requirement_measures"].pop()
    faults.append((short, "does not give the requirements in the rules' order"))
    one_privilege = broken(file)
    one_privilege["added_by_the_organisation"]["requirement_measures"].pop(7)
    faults.append((one_privilege, "does not give one row of case numbers for HX-PE425"))
    shuffled = broken(file)
    measures = shuffled["added_by_the_organisation"]["requirement_measures"]
    measures[1], measures[2] = measures[2], measures[1]
    faults.append((shuffled, "does not give the requirements in the rules' order"))
    within = broken(file)
    within["added_by_the_organisation"]["within_90_days"] = [{"item": "indemnity"}]
    faults.append((within, "within 90 days and the rows marked so do not agree"))
    proposal = broken(file)
    proposal["added_by_the_organisation"]["proposal_the_rules_give"] = "back to the practitioner, documents to send"
    faults.append((proposal, "do not give the proposal the system gives"))
    someone = broken(file)
    someone["added_by_the_organisation"]["practitioner"]["id"] = "PRC-242"
    faults.append((someone, "is not the one the register gives"))
    lacking = broken(file)
    del lacking["added_by_the_organisation"]["requirement_measures"]
    faults.append((lacking, "does not hold requirement_measures"))
    for bad, fault in faults:
        with pytest.raises(SystemExit) as stop:
            s.save_body(bad, "CRD-9301")
        assert fault in str(stop.value) and "Nothing was checked or saved." in str(stop.value)


def test_cpc_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(CPC)
    file, body, saved, _ = cpc_run(client, "CRD-9302")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the credentials committee, every requirement met"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(file, changed)
    assert "is not the check that was built" in str(stop.value)
    changed = json.loads(json.dumps(saved))
    changed["draft"]["rows"][6]["mark"] = "met"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(file, changed)
    assert "is not the check that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(file, {"applied": False, "detail": "refused"})
    assert "did not say the check of CRD-9302 was applied: refused" in str(stop.value)


def test_cpc_an_arrival_starts_a_run_with_its_own_message(client):
    """The organisation's arrival privileges-request adds a file and carries a message that names it. The four
    templates each run through every step and end with the proposal for the credentials committee, every requirement
    met, as workflow.yaml says."""
    for expected in ("CRD-9370", "CRD-9371", "CRD-9372", "CRD-9373"):
        answer = client.post("/admin/simulate/privileges-request", headers=H)
        assert answer.status_code == 200, answer.text
        arrival = answer.json()
        asked = run(pasted(code_step(CPC, 1), arrival["message"], {"trigger.file_id": arrival["item_id"]}))
        assert asked == arrival["item_id"] == expected
        file, body, saved, reply = cpc_run(client, asked, text=asked)
        assert body["proposal"] == "for the credentials committee, every requirement met"
        assert saved["applied"] is True and reply.splitlines()[-1] == "Proposal: " + body["proposal"]


@pytest.mark.parametrize("file_id", ["CRD-9302", "CRD-9304"])
@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("by", ["form", "message"])
def test_cpc_the_code_steps_as_pasted_give_what_step_py_gives(client, file_id, as_json, by):
    s = step(CPC)
    text = message(file_id) if by == "message" else ""
    form = {"trigger.file_id": file_id} if by == "form" else {}
    asked = run(pasted(code_step(CPC, 1), text, form, as_json))
    assert asked == file_id
    file = read(client, "/quality/credentialing-files/%s/check" % file_id)
    body = json.loads(run(pasted(code_step(CPC, 2), text, {"get_credentialing_check": file, "find_the_file": asked}, as_json)))
    assert body == s.save_body(file, asked)
    saved = save(client, "/quality/credentialing-files/%s/checks" % file_id, body, ("file_id",))
    reply = run(pasted(code_step(CPC, 3), text, {"get_credentialing_check": file, "save_credentialing_check": saved}, as_json))
    assert reply == s.render_reply(file, saved)
