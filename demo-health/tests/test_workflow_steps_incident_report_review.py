"""The workflow of Incident Report Review: its code steps, held to this organisation at organisation date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the quality system's
read of an incident report's review case gives every row with its standing and sentence, the sentence where the harm
levels differ, the sentence where the framework is silent and the register's flag, and code writes the review.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

IR = "incident-report-review"
if IR not in FORMS:
    pytest.skip("the workflow folder of Incident Report Review is not next to this copy of the organisation",
                allow_module_level=True)

REPORTS = ("INC-9101", "INC-9102", "INC-9103", "INC-9104", "INC-9105")


def message(incident_id: str) -> str:
    return "Review incident report %s." % incident_id


def case_path(incident_id: str) -> str:
    return "/quality/incidents/%s/review" % incident_id


def reviews_path(incident_id: str) -> str:
    return "/quality/incidents/%s/reviews" % incident_id


def ir_run(client, sent: str):
    """One run of the workflow on this organisation: steps 2 to 6 of workflow/README.md."""
    s = step(IR)
    asked = s.find_incident(sent)
    case = s.checked_read(read(client, case_path(asked)), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, reviews_path(args["incident_id"]), args, "incident_id")
    return case, args, saved, s.render_reply(case, saved)


def stopped(function, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        function(*args)
    return str(stop.value)


def rows_of(reply: str) -> list:
    return [[c.strip() for c in line.strip("|").split("|")] for line in reply.splitlines() if line.startswith("| ") and line[2].isdigit()]


@pytest.mark.parametrize("incident_id", REPORTS)
def test_ir_a_run_passes_the_checks_of_its_test(client, incident_id):
    test = the_test(IR, message(incident_id))
    case, args, saved, reply = ir_run(client, message(incident_id))
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], reviews_path(holds[0]["with"]["incident_id"])) == []
    after = read(client, case_path(incident_id))
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in case.items() if k != "drafts_on_file"}
    assert after["drafts_on_file"]["incident_reviews"] == case["drafts_on_file"]["incident_reviews"] + 1
    assert after["status"] == case["status"] and after["harm_by_reviewer"] == case["harm_by_reviewer"]


@pytest.mark.parametrize("incident_id, count", [("INC-9101", 9), ("INC-9102", 10), ("INC-9103", 9), ("INC-9104", 9),
                                                ("INC-9105", 9)])
def test_ir_the_table_has_the_rows_tests_yaml_names(client, incident_id, count):
    *_, args, saved, reply = ir_run(client, message(incident_id))
    assert len(args["rows"]) == count and len(rows_of(reply)) == count
    assert [int(r[0]) for r in rows_of(reply)] == list(range(1, count + 1))
    assert [r[1] for r in rows_of(reply)][:9] == list(step(IR).POINTS)
    assert all(len(r) == 6 and r[1] and not r[1].startswith("-") for r in rows_of(reply))
    assert saved["draft"]["rows"] == args["rows"]


def test_ir_each_row_is_the_systems_row_and_sentence(client):
    case, args, saved, reply = ir_run(client, message("INC-9101"))
    rows = case["added_by_the_organisation"]["review_rows"]
    assert [r["what_the_records_show"] for r in args["rows"]] == [r["sentence"] for r in rows]
    assert [r["mark"] for r in args["rows"]] == [r["standing"] for r in rows]
    assert args["rows"][7] == {"point": "candour", "rule": "IF-3", "source": "INC-9101", "mark": "due",
                               "what_the_records_show": "The clock runs from 24 Nov 2026, the day detected, not the day it "
                                                        "occurred; last date 8 Dec 2026, 6 working days left; no conversation "
                                                        "recorded."}
    assert args["summary"].splitlines()[0] == (
        "INC-9101: PAT-1170 Ottoline Brack; WRD-31 Kestrel Ward; medication; actual; reported by PRC-240 Maddox Quill; "
        "status: reviewed.")
    assert args["summary"].splitlines()[1] == (
        "Harm: moderate by the reporter PRC-240 Maddox Quill; moderate by the reviewer PRC-213 Rosa Tennick.")
    assert args["summary"].splitlines()[-1] == (
        "The patient safety manager decides on the review. First: the patient safety manager decides on the candour "
        "conversation (IF-3).")


def test_ir_a_near_miss_starts_no_clock_and_a_flagged_patient_takes_a_row_of_her_own(client):
    *_, args, saved, reply = ir_run(client, message("INC-9102"))
    assert args["rows"][7]["mark"] == "does not apply" and args["rows"][7]["rule"] == "IF-4"
    assert args["rows"][4]["what_the_records_show"] == "no contributing factor recorded"
    assert args["rows"][9]["point"] == "PAT-1171 safeguarding"
    assert args["rows"][9]["source"] == "PAT-1171" and args["rows"][9]["mark"] == "safeguarding flag"
    assert any(line.startswith("The register holds a safeguarding flag for PAT-1171 Senna Halvorsen")
               for line in args["summary"].splitlines())
    assert args["summary"].splitlines()[2] == step(IR).NOTHING_OPEN
    assert args["proposal"] == "for the patient safety manager, review and close"


def test_ir_two_harm_levels_that_differ_are_both_given_and_neither_is_chosen(client):
    *_, args, saved, reply = ir_run(client, message("INC-9103"))
    assert [r["mark"] for r in args["rows"][1:3]] == ["disagree", "disagree"]
    assert "Both stand and neither is chosen. The patient safety manager sets the level of record." in args["summary"]
    assert "the patient safety manager sets the harm level of record" in args["summary"]
    assert "If the duty applies" in args["rows"][7]["what_the_records_show"]
    assert args["proposal"] == "for the patient safety manager, the records disagree"


@pytest.mark.parametrize("level, mark, proposal", [
    ("moderate", "due", "for the patient safety manager, a candour conversation due"),
    ("low", "does not apply", "for the patient safety manager, review and close"),
    ("severe", "due", "for the patient safety manager, a serious incident to report")])
def test_ir_a_level_of_record_settles_the_two_levels(client, level, mark, proposal):
    made = client.post("/quality/incidents/INC-9103/harm-level", headers=H, json={
        "set_by": "STF-9905", "level": level, "grounds": "The X-ray report."})
    assert made.status_code == 200, made.text
    *_, args, saved, reply = ir_run(client, message("INC-9103"))
    assert [r["mark"] for r in args["rows"][1:3]] == ["recorded", "recorded"] and args["rows"][7]["mark"] == mark
    assert "the level of record is %s, set by STF-9905 Petra Lindholm." % level in args["summary"].splitlines()[1]
    assert "neither is chosen" not in reply and args["proposal"] == proposal


def test_ir_a_conversation_and_a_report_recorded_close_the_clocks(client):
    ir_run(client, message("INC-9104"))
    for path, body in (("board-report", {"sent_by": "STF-9905"}),
                       ("candour-conversation", {"recorded_by": "PRC-215", "held_on": "2026-11-30", "held_with": "the patient"})):
        made = client.post("/quality/incidents/INC-9104/" + path, headers=H, json=body)
        assert made.status_code == 200, made.text
    *_, args, saved, reply = ir_run(client, message("INC-9104"))
    assert [r["mark"] for r in args["rows"][7:9]] == ["met", "met"]
    assert args["proposal"] == "for the patient safety manager, review and close"


def test_ir_a_serious_incident_comes_before_the_candour_clock(client):
    *_, args, saved, reply = ir_run(client, message("INC-9104"))
    assert [r["mark"] for r in args["rows"][7:9]] == ["due", "due"]
    assert "the patient safety manager sends the serious incident report (IF-9)" in args["summary"]
    assert args["proposal"] == "for the patient safety manager, a serious incident to report"


def test_ir_the_framework_silent_gives_no_last_date(client):
    *_, args, saved, reply = ir_run(client, message("INC-9105"))
    assert [r["mark"] for r in args["rows"][7:9]] == ["rules silent", "rules silent"]
    assert args["rows"][2]["mark"] == "not yet"
    assert args["summary"].splitlines()[0].startswith("INC-9105: not a patient: a visitor; CLN-43 Northgate Clinic;")
    assert "the reviewer's level not yet recorded" in args["summary"]
    assert "last date 1" not in reply and "working day" not in reply


def test_ir_the_summary_has_at_most_six_lines_and_the_saved_line_last(client):
    for incident_id in REPORTS:
        *_, args, saved, reply = ir_run(client, message(incident_id))
        lines = reply.split("\n\n")[0].splitlines()
        assert lines[0] == "Summary" and len(lines) - 1 <= 6 and lines[-1].startswith("Saved: version ")
        assert "Saved:" not in args["summary"]
        assert reply.splitlines()[-1] == "Proposal: " + args["proposal"]


@pytest.mark.parametrize("n, proposal", [(0, "for the patient safety manager, review and close"),
                                         (1, "for the patient safety manager, review and close"),
                                         (2, "for the patient safety manager, a candour conversation due"),
                                         (3, "for the patient safety manager, review and close"),
                                         (4, "for the patient safety manager, a candour conversation due")])
def test_ir_a_report_that_arrives_is_reviewed_from_the_arrivals_message(client, n, proposal):
    for _ in range(n + 1):
        made = client.post("/admin/simulate/incident-reported", headers=H).json()
    assert made["item_id"] in made["message"]
    case, args, saved, reply = ir_run(client, made["message"])
    assert case["id"] == made["item_id"]
    assert args["proposal"] == proposal
    assert args["rows"][2]["mark"] == "not yet"


def test_ir_a_report_the_system_does_not_hold_ends_at_the_read(client):
    """Test 7 of tests.yaml: the Tool step's read fails with the system's own words and the run ends before any save."""
    test = the_test(IR, message("INC-9199"))
    assert step(IR).find_incident(message("INC-9199")) == "INC-9199"
    answer = client.get(case_path("INC-9199"), headers=H)
    assert answer.status_code == 404
    assert failures(answer.json()["detail"], test["checks"]) == [], answer.text
    assert "nothing was saved" in answer.json()["detail"]


@pytest.mark.parametrize("sent", [
    "INC-9101",
    "Review incident report INC-9101.",
    "incident_id: INC-9101",
    "incident_id: INC-9101 INC-9101",
    "incident_id INC-9101",
    '{"incident_id": "INC-9101"}',
    '{"incident_id": "INC-9101"} INC-9101',
    "Review incident report inc-9101.",
    "Review incident report INC-9101.\nincident_id: INC-9101",
], ids=["bare", "sentence", "field colon", "field colon twice", "field space", "form JSON", "form JSON and field",
        "lower case", "message and field"])
def test_ir_the_report_is_found_in_every_shape_the_platform_sends(sent):
    assert step(IR).find_incident(sent) == "INC-9101"


@pytest.mark.parametrize("sent, fault", [
    ("Review incident reports INC-9101 and INC-9102.", "it names INC-9101 and INC-9102."),
    ("Review the incident report.", "The message names no incident report."),
    ('{"incident_id": ""}', "The message names no incident report."),
    ("", "The message names no incident report."),
])
def test_ir_a_message_without_one_report_stops_first(sent, fault):
    assert fault in stopped(step(IR).find_incident, sent)


def test_ir_another_report_than_the_one_asked_for_stops(client):
    said = stopped(step(IR).checked_read, read(client, case_path("INC-9101")), "INC-9102")
    assert "The message names INC-9102 and the incident report that was read is INC-9101." in said


def test_ir_a_read_that_does_not_agree_with_itself_stops(client):
    s = step(IR)

    def changed_read(incident_id="INC-9101"):
        return json.loads(json.dumps(read(client, case_path(incident_id))))

    def rows(case):
        return case["added_by_the_organisation"]["review_rows"]

    def restand(case, n, standing):
        rows(case)[n]["standing"] = standing
        case["added_by_the_organisation"]["standing_by_row"][rows(case)[n]["item"]] = standing

    changed = changed_read()
    rows(changed)[1]["standing"] = "moderate"
    assert 'the harm by the reporter has the standing "moderate"' in stopped(s.checked_read, changed, "INC-9101")
    changed = changed_read()
    del rows(changed)[4]
    assert "the rows are" in stopped(s.checked_read, changed, "INC-9101")
    changed = changed_read()
    changed["added_by_the_organisation"]["standing_by_row"]["timeline"] = "not yet"
    assert "the standing of each row is not the standing the read gives by row" in stopped(s.checked_read, changed, "INC-9101")
    changed = changed_read()
    del changed["added_by_the_organisation"]["harm_differ_sentence"]
    assert "lacks harm_differ_sentence" in stopped(s.checked_read, changed, "INC-9101")
    changed = changed_read()
    restand(changed, 0, "near miss")
    assert "the actuality is near miss and the report says actual" in stopped(s.checked_read, changed, "INC-9101")
    changed = changed_read("INC-9103")
    restand(changed, 1, "recorded")
    assert "the harm by the reporter is recorded and the report records low" in stopped(s.checked_read, changed, "INC-9103")
    changed = changed_read("INC-9103")
    changed["added_by_the_organisation"]["harm_differ_sentence"] = "The reviewer is right: moderate."
    assert "do not say both stand and neither is chosen" in stopped(s.checked_read, changed, "INC-9103")
    changed = changed_read("INC-9105")
    restand(changed, 2, "recorded")
    assert "the reviewer has recorded no harm level and the row is recorded" in stopped(s.checked_read, changed, "INC-9105")
    changed = changed_read("INC-9103")
    rows(changed)[4]["sentence"] = "short staffing on the night shift"
    assert "the contributing factors row does not give each one recorded" in stopped(s.checked_read, changed, "INC-9103")
    changed = changed_read()
    rows(changed)[3]["sentence"] = "In order: occurred 23 Nov 2026 at 22:40."
    assert "the timeline row does not give each time of the timeline" in stopped(s.checked_read, changed, "INC-9101")
    changed = changed_read()
    restand(changed, 6, "not counted")
    assert "the earlier incidents are not counted with 1 counted" in stopped(s.checked_read, changed, "INC-9101")
    changed = changed_read("INC-9102")
    restand(changed, 7, "due")
    changed["added_by_the_organisation"]["candour"]["standing"] = "due"
    assert "the candour clock runs for a near miss" in stopped(s.checked_read, changed, "INC-9102")
    changed = changed_read("INC-9104")
    restand(changed, 8, "does not apply")
    changed["added_by_the_organisation"]["serious_incident"]["standing"] = "does not apply"
    assert "the serious incident report is does not apply and the levels recorded are severe and severe" in stopped(
        s.checked_read, changed, "INC-9104")
    changed = changed_read("INC-9105")
    restand(changed, 7, "does not apply")
    changed["added_by_the_organisation"]["candour"]["standing"] = "does not apply"
    assert "the candour is does not apply for not a patient: a visitor" in stopped(s.checked_read, changed, "INC-9105")
    changed = changed_read("INC-9102")
    del rows(changed)[9]
    del changed["added_by_the_organisation"]["standing_by_row"]["PAT-1171 safeguarding"]
    assert "the register flags PAT-1171 and the last row is not that patient's row" in stopped(s.checked_read, changed, "INC-9102")
    changed = changed_read()
    changed["added_by_the_organisation"]["proposal_the_rules_give"] = "for the patient safety manager, review and close"
    assert "the marks of the rows give the proposal for the patient safety manager, a candour conversation due" in stopped(
        s.checked_read, changed, "INC-9101")


def test_ir_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(IR)
    case, args, saved, _ = ir_run(client, message("INC-9101"))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the patient safety manager, review and close"
    assert "does not hold the review that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the review of INC-9101 was saved" in stopped(s.render_reply, case, {"applied": False, "message": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("sent", [message("INC-9102"), message("INC-9103"), '{"incident_id": "INC-9105"} INC-9105'])
def test_ir_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, sent):
    s = step(IR)
    files = code_files_of(IR)
    found = run(pasted(files["1"], sent, {}, as_json))
    assert found == s.find_incident(sent)
    case = read(client, case_path(found))
    args = json.loads(run(pasted(files["2"], sent, {"get_incident_review_case": case, "find_the_report": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, reviews_path(args["incident_id"]), args, "incident_id")
    reply = run(pasted(files["3"], sent, {"get_incident_review_case": case, "save_incident_review": saved}, as_json))
    assert reply == s.render_reply(case, saved)
