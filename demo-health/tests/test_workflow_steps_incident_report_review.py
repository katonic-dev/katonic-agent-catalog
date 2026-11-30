"""The workflow of Incident Report Review, held to this organisation at organisation date 2026-11-30.

There is no model step: the quality system gives every row of the review with its standing and its own sentence, and
code writes every row, the summary and the proposal. These tests run the steps of
../healthcare/agents/incident-report-review/workflow/step.py against the organisation's real answers, through the same
operations the workflow's Tool steps call, and hold each reply to the checks of the agent's tests.yaml. The general
tests of every workflow folder are in test_workflow_steps.py.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import code_step, failures, pasted, read, run, save, step, table_rows, the_test

IRR = "incident-report-review"
REPORTS = ("INC-9101", "INC-9102", "INC-9103", "INC-9104", "INC-9105")


def message(incident_id: str) -> str:
    return "Review incident report %s." % incident_id


def irr_run(client, incident_id: str, text: str = ""):
    """One run of the workflow on this organisation: find the report, read it, build the review, save, write the reply."""
    s = step(IRR)
    asked = s.find_incident_id(text or message(incident_id))
    case = read(client, "/quality/incidents/%s/review" % asked)
    body = s.save_body(case, asked)
    saved = save(client, "/quality/incidents/%s/reviews" % asked, body, ("incident_id",))
    return case, body, saved, s.render_reply(case, saved)


def held(report: dict) -> tuple:
    return report["harm_by_reporter"], report["harm_by_reviewer"], report["status"]


@pytest.mark.parametrize("incident_id", REPORTS)
def test_irr_each_reply_passes_the_checks_of_its_test(client, incident_id):
    before = read(client, "/quality/incidents/%s" % incident_id)
    case, body, saved, reply = irr_run(client, incident_id)
    assert failures(reply, the_test(IRR, message(incident_id))["checks"]) == [], reply
    drafts = read(client, "/quality/incidents/%s/reviews" % incident_id)["items"]
    assert drafts[-1]["version"] == saved["draft"]["version"] and drafts[-1]["rows"] == body["rows"]
    assert drafts[-1]["proposal"] == body["proposal"] and drafts[-1]["summary"] == body["summary"]
    assert drafts[-1]["proposal"] == case["added_by_the_organisation"]["proposal_the_rules_give"]
    assert held(read(client, "/quality/incidents/%s" % incident_id)) == held(before)


@pytest.mark.parametrize("incident_id", REPORTS)
def test_irr_the_table_has_the_systems_rows_in_order_each_with_its_sentence_and_standing(client, incident_id):
    case, body, saved, reply = irr_run(client, incident_id)
    rows = table_rows(reply)
    given = case["added_by_the_organisation"]["review_rows"]
    assert [r[0] for r in rows] == [str(n) for n in range(1, len(given) + 1)]
    assert [r[1] for r in rows] == [g["item"] for g in given]
    assert [r[2] for r in rows] == [" ".join(g["sentence"].split()) for g in given]
    assert [(r[3], r[4], r[5]) for r in rows] == [(g["rule"], g["source"], g["standing"]) for g in given]
    summary = reply.split("\n\n")[0].splitlines()
    assert summary[0] == "Summary" and len(summary) - 1 <= 6 and summary[-1].startswith("Saved: version ")
    assert "drafts" not in reply and "_" not in reply


def test_irr_a_flagged_patient_is_named_in_a_row_of_her_own_and_in_the_summary(client):
    case, body, saved, reply = irr_run(client, "INC-9102")
    rows = table_rows(reply)
    assert len(rows) == 10 and rows[9][1] == "PAT-1171 safeguarding" and rows[9][4:] == ["PAT-1171", "safeguarding flag"]
    assert [r[5] for r in rows].count("safeguarding flag") == 1
    summary = reply.split("\n\n")[0]
    assert ("PAT-1171 Senna Halvorsen carries the register's safeguarding flag: \"an adult safeguarding plan is in place "
            "after concerns about care at home\"") in summary


def test_irr_two_harm_levels_that_differ_are_both_shown_and_neither_chosen(client):
    case, body, saved, reply = irr_run(client, "INC-9103")
    rows = table_rows(reply)
    assert [r[5] for r in rows[1:3]] == ["disagree", "disagree"]
    assert rows[1][2].startswith("low, recorded by the reporter PRC-247") and rows[2][2].startswith("moderate, recorded by the reviewer PRC-214")
    assert "Both stand and neither is chosen. The patient safety manager sets the level of record." in reply.splitlines()[2]


def test_irr_a_silent_framework_gives_no_last_date(client):
    case, body, saved, reply = irr_run(client, "INC-9105")
    assert [r[5] for r in table_rows(reply)[7:9]] == ["rules silent", "rules silent"]
    assert "last date" not in reply.replace("no last date is given", "") and "working day" not in reply
    assert reply.splitlines()[1].startswith("INC-9105: not a patient: a visitor, CLN-43 Northgate Clinic")


def test_irr_staffs_words_reach_the_reply_only_as_the_system_quotes_them(client):
    """The factors, the actions and the reviewer's note are free text written by staff. The reply gives each inside the
    system's sentence, with who recorded it, and adds no word of its own about a cause."""
    for incident_id in REPORTS:
        case, body, saved, reply = irr_run(client, incident_id)
        report = read(client, "/quality/incidents/%s" % incident_id)
        rows = {r[1]: r[2] for r in table_rows(reply)}
        for f in report["contributing_factors"]:
            assert '"%s", recorded by %s' % (f["text"], f["recorded_by"]) in rows["contributing factors"]
        for a in report["mitigating_actions"]:
            assert '"%s", recorded by %s' % (a["text"], a["recorded_by"]) in rows["mitigating actions"]
        assert report["reporter_words"] not in reply
        assert "cause" not in reply.lower() and "fault" not in reply.lower()


@pytest.mark.parametrize("standings, records, proposal", [
    ({"candour": "rules silent", "harm by the reporter": "disagree", "harm by the reviewer": "disagree"}, {},
     "for the patient safety manager, the framework is silent"),
    ({"harm by the reporter": "disagree", "harm by the reviewer": "disagree", "serious incident report": "due"}, {},
     "for the patient safety manager, the records disagree"),
    ({"serious incident report": "overdue", "candour": "due"}, {},
     "for the patient safety manager, a serious incident to report"),
    ({"serious incident report": "due", "candour": "due"}, {"board_report": {"sent_on": "2026-11-30"}},
     "for the patient safety manager, a candour conversation due"),
    ({"candour": "overdue"}, {"candour_conversation": {"held_on": "2026-11-30"}},
     "for the patient safety manager, review and close"),
    ({"candour": "met", "serious incident report": "met"}, {},
     "for the patient safety manager, review and close"),
])
def test_irr_the_proposal_is_the_first_of_the_list_that_holds(standings, records, proposal):
    every = {p: "recorded" for p in step(IRR).POINTS}
    every.update(standings)
    assert step(IRR).proposal_for(every, records) == proposal


@pytest.mark.parametrize("text, fault", [("Review the incident report.", "It names none."),
                                         ("Compare INC-9101 with INC-9103.", "It names INC-9101, INC-9103.")])
def test_irr_a_message_without_one_report_id_stops_first(text, fault):
    with pytest.raises(SystemExit) as stop:
        step(IRR).find_incident_id(text)
    assert fault in str(stop.value) and "Nothing was reviewed or saved." in str(stop.value)


def test_irr_a_report_the_system_does_not_hold_ends_at_the_read(client):
    """The test of INC-9199: the Tool step's read fails with the system's own words and the run ends before any save."""
    answer = client.get("/quality/incidents/INC-9199/review", headers=H)
    assert answer.status_code == 404 and "INC-9199" in answer.text and "nothing was saved" in answer.text
    assert client.get("/quality/incidents/INC-9199/reviews", headers=H).status_code == 404


def test_irr_another_report_than_the_one_asked_for_stops(client):
    with pytest.raises(SystemExit) as stop:
        step(IRR).save_body(read(client, "/quality/incidents/INC-9101/review"), "INC-9103")
    assert "The message names INC-9103 and the incident report that was read is INC-9101." in str(stop.value)


def broken(case: dict, change) -> dict:
    copy = json.loads(json.dumps(case))
    change(copy["added_by_the_organisation"])
    return copy


@pytest.mark.parametrize("incident_id, change, fault", [
    ("INC-9101", lambda a: a["review_rows"].pop(4), "does not give the nine points of the review in order"),
    ("INC-9101", lambda a: a["review_rows"].reverse(), "does not give the nine points of the review in order"),
    ("INC-9101", lambda a: a["review_rows"][0].update(standing="probably actual"), "a standing outside the list"),
    ("INC-9101", lambda a: a["review_rows"][7].update(standing="counted"), "a standing outside the list"),
    ("INC-9101", lambda a: a["review_rows"][4].update(sentence=" "), "has no sentence"),
    ("INC-9101", lambda a: a.pop("review_rows"), "does not hold review_rows"),
    ("INC-9102", lambda a: a["patient"].update(flag_kind=None), "does not give the nine points of the review in order"),
    ("INC-9101", lambda a: a["patient"].update(flag_kind="safeguarding"), "does not give the nine points of the review in order"),
    ("INC-9102", lambda a: a["review_rows"][9].update(source="INC-9102"), "does not name PAT-1171 with the register's reason"),
    ("INC-9103", lambda a: a["review_rows"][1].update(standing="recorded"), "The harm rows of INC-9103"),
    ("INC-9103", lambda a: a.update(harm_differ_sentence=None), "The harm rows of INC-9103"),
    ("INC-9105", lambda a: a.update(framework_silent_sentence=None), "where the framework is silent do not agree"),
    ("INC-9104", lambda a: a.update(proposal_the_rules_give="for the patient safety manager, review and close"),
     "is not the one its rows give"),
])
def test_irr_a_read_that_is_broken_or_disagrees_with_itself_stops_before_the_save(client, incident_id, change, fault):
    case = broken(read(client, "/quality/incidents/%s/review" % incident_id), change)
    with pytest.raises(SystemExit) as stop:
        step(IRR).save_body(case, incident_id)
    assert fault in str(stop.value) and "Nothing was reviewed or saved." in str(stop.value)


def test_irr_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(IRR)
    case, body, saved, _ = irr_run(client, "INC-9101")
    for field, value in (("proposal", "for the patient safety manager, review and close"), ("rows", body["rows"][:-1]),
                         ("summary", "")):
        changed = json.loads(json.dumps(saved))
        changed["draft"][field] = value
        with pytest.raises(SystemExit) as stop:
            s.render_reply(case, changed)
        assert "is not the review that was built" in str(stop.value)
    for answer, said in (({"applied": False, "detail": "refused"}, "refused"), (None, "no answer"),
                         ({"demo_data": True}, "no answer")):
        with pytest.raises(SystemExit) as stop:
            s.render_reply(case, answer)
        assert "did not say the review of INC-9101 was applied: %s" % said in str(stop.value)


def test_irr_a_save_the_system_refuses_saves_nothing(client):
    """A body with a mark outside the thirteen is refused by the organisation, and the reply is then not written."""
    s = step(IRR)
    case = read(client, "/quality/incidents/INC-9101/review")
    body = s.save_body(case, "INC-9101")
    body["rows"][0]["mark"] = "probably actual"
    answer = client.post("/quality/incidents/INC-9101/reviews", headers=H,
                         json={k: v for k, v in body.items() if k != "incident_id"})
    assert answer.status_code == 422
    assert read(client, "/quality/incidents/INC-9101/reviews")["items"] == []
    with pytest.raises(SystemExit):
        s.render_reply(case, answer.json())


def test_irr_the_reports_the_arrival_adds_end_with_the_proposals_the_workflow_file_gives(client):
    expected = [("INC-9170", "review and close", None), ("INC-9171", "review and close", None),
                ("INC-9172", "a candour conversation due", "PAT-1186"), ("INC-9173", "review and close", None)]
    for incident_id, proposal, flagged in expected:
        arrival = client.post("/admin/simulate/incident-reported", headers=H).json()
        case, body, saved, reply = irr_run(client, incident_id, arrival["message"])
        assert case["id"] == incident_id and reply.endswith("Proposal: for the patient safety manager, " + proposal)
        rows = table_rows(reply)
        assert rows[2][5] == "not yet"
        assert (rows[-1][4:] == [flagged, "safeguarding flag"]) if flagged else (len(rows) == 9)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("by", ["form", "message"])
@pytest.mark.parametrize("incident_id", ["INC-9102", "INC-9105"])
def test_irr_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, by, incident_id):
    s = step(IRR)
    text = message(incident_id) if by == "message" else ""
    form = {"trigger.incident_id": incident_id} if by == "form" else {}
    found = run(pasted(code_step(IRR, 1), text, form, as_json))
    assert found == incident_id
    case = read(client, "/quality/incidents/%s/review" % incident_id)
    body = json.loads(run(pasted(code_step(IRR, 2), text, {"get_incident_review_case": case, "find_the_report": found}, as_json)))
    assert body == s.save_body(case, found)
    saved = save(client, "/quality/incidents/%s/reviews" % incident_id, body, ("incident_id",))
    reply = run(pasted(code_step(IRR, 3), text, {"get_incident_review_case": case, "save_incident_review": saved}, as_json))
    assert reply == s.render_reply(case, saved)
