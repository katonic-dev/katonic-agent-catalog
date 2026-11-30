"""The workflow of Discharge Readiness Review, held to this organisation at organisation date 2026-11-30.

There is no model step: the inpatient system measures every criterion, and code writes every row, the summary and the
proposal. These tests run the steps of ../healthcare/agents/discharge-readiness-review/workflow/step.py against the
organisation's real answers, through the same operations the workflow's Tool steps call, and hold each reply to the
checks of the agent's tests.yaml. The general tests of every workflow folder are in test_workflow_steps.py.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import code_step, failures, pasted, read, run, save, step, table_rows, the_test

DRR = "discharge-readiness-review"
ADMISSIONS = ("ENC-7101", "ENC-7102", "ENC-7103", "ENC-7104", "ENC-7105")


def message(encounter_id: str) -> str:
    return "Review discharge readiness for admission %s." % encounter_id


def drr_run(client, text: str):
    """One run of the workflow on this organisation: find the admission, read it, build the review, save, write the reply."""
    s = step(DRR)
    asked = s.find_encounter_id(text)
    readiness = read(client, "/inpatient/encounters/%s/discharge-readiness" % asked)
    body = s.save_body(readiness, asked)
    saved = save(client, "/inpatient/encounters/%s/discharge-readiness-reviews" % asked, body, ("encounter_id",))
    return readiness, body, saved, s.render_reply(readiness, saved)


@pytest.mark.parametrize("encounter_id", ADMISSIONS)
def test_drr_each_reply_passes_the_checks_of_its_test(client, encounter_id):
    encounter = read(client, "/inpatient/encounters/%s" % encounter_id)
    readiness, body, saved, reply = drr_run(client, message(encounter_id))
    assert failures(reply, the_test(DRR, message(encounter_id))["checks"]) == [], reply
    drafts = read(client, "/inpatient/encounters/%s/discharge-readiness-reviews" % encounter_id)["items"]
    assert drafts[-1]["version"] == saved["draft"]["version"] and drafts[-1]["rows"] == body["rows"]
    assert drafts[-1]["proposal"] == body["proposal"] and drafts[-1]["summary"]
    assert drafts[-1]["drafted_by"] == "Discharge Readiness Review (workflow form)"
    after = read(client, "/inpatient/encounters/%s" % encounter_id)
    keep = ("ward_id", "bed_id", "expected_discharge_on", "discharged_at")
    assert {k: after[k] for k in keep} == {k: encounter[k] for k in keep} and after["discharged_at"] is None


@pytest.mark.parametrize("encounter_id", ADMISSIONS)
def test_drr_the_table_has_nine_criterion_rows_in_order_each_with_the_systems_sentence_and_standing(client, encounter_id):
    readiness, body, saved, reply = drr_run(client, message(encounter_id))
    rows = table_rows(reply)
    measures = readiness["added_by_the_organisation"]["criterion_measures"]
    assert [r[0] for r in rows] == [str(n) for n in range(1, len(rows) + 1)]
    assert [r[1].split()[0] for r in rows[:9]] == ["DC-%d" % n for n in range(1, 10)]
    assert [r[4] for r in rows[:9]] == [m["standing"] for m in measures]
    assert [r[2] for r in rows[:9]] == [" ".join(m["sentence"].split()) for m in measures]
    assert [r[4] for r in rows[9:]] == (["delay on record", "flag on record"] if encounter_id == "ENC-7102" else [])
    summary = reply.split("\n\n")[0].splitlines()
    assert summary[0] == "Summary" and len(summary) - 1 <= 6 and summary[-1].startswith("Saved: version ")


def test_drr_a_delay_and_a_flagged_patient_each_have_a_row_of_their_own(client):
    readiness, body, saved, reply = drr_run(client, message("ENC-7102"))
    delay, flag = table_rows(reply)[9:]
    assert delay[1] == "Delay" and delay[3] == "ORG-516" and delay[2].startswith("Delay on record: Waiting for the care home")
    assert flag[1] == "PAT-1122 Winifred Galloway flag" and flag[3] == "PAT-1122" and flag[4] == "flag on record"
    summary = reply.split("\n\n")[0]
    assert "PAT-1122 Winifred Galloway carries the register's safeguarding flag" in summary
    assert "a safeguarding concern about care at home; a safeguarding plan signed off by the safeguarding lead" in summary


def test_drr_a_passed_date_with_no_reason_on_record_names_none_and_says_it_once(client):
    readiness, body, saved, reply = drr_run(client, message("ENC-7104"))
    stay = reply.splitlines()[2]
    assert stay.count("The expected date of discharge, 28 Nov 2026, passed 2 days before the day of the review.") == 1
    assert "No record gives a reason for the stay since, and none is named." in stay
    assert len(table_rows(reply)) == 9


def test_drr_two_records_that_disagree_are_both_shown_and_neither_chosen(client):
    readiness, body, saved, reply = drr_run(client, message("ENC-7103"))
    dc2 = table_rows(reply)[1]
    assert dc2[4] == "disagree" and "pharmacy record" in dc2[2] and "nursing note" in dc2[2] and "neither is chosen" in dc2[2]


@pytest.mark.parametrize("standings, proposal", [
    ({"DC-4": "rules silent", "DC-2": "disagree"}, "for the ward manager, the rules do not cover it"),
    ({"DC-2": "disagree", "DC-9": "not met"}, "for the ward manager, the records disagree"),
    ({"DC-1": "not met"}, "for the ward manager, criteria still open"),
    ({"DC-6": "not needed", "DC-5": "not needed"}, "for the consultant, every criterion met"),
    ({}, "for the consultant, every criterion met"),
])
def test_drr_the_proposal_is_the_first_of_the_list_that_holds(standings, proposal):
    every = {"DC-%d" % n: "met" for n in range(1, 10)}
    every.update(standings)
    assert step(DRR).proposal_for(every) == proposal


def test_drr_an_admission_that_arrives_by_the_event_goes_through_the_steps(client):
    """The arrival nearing-discharge adds an encounter from three templates in turn. Its message names the encounter."""
    proposals = []
    for _ in range(3):
        made = client.post("/admin/simulate/nearing-discharge", headers=H).json()
        readiness, body, saved, reply = drr_run(client, made["message"])
        assert readiness["id"] == made["item_id"] and reply.endswith("Proposal: " + body["proposal"])
        proposals.append(body["proposal"])
    assert proposals == ["for the consultant, every criterion met", "for the ward manager, criteria still open",
                         "for the ward manager, criteria still open"]


@pytest.mark.parametrize("text, fault", [("Review discharge readiness.", "It names none."),
                                         ("Compare ENC-7101 with ENC-7102.", "It names ENC-7101, ENC-7102.")])
def test_drr_a_message_without_one_encounter_id_stops_first(text, fault):
    with pytest.raises(SystemExit) as stop:
        step(DRR).find_encounter_id(text)
    assert fault in str(stop.value) and "Nothing was reviewed or saved." in str(stop.value)


def test_drr_an_admission_the_system_does_not_hold_ends_at_the_read(client):
    """The test of ENC-7199: the Tool step's read fails with the system's own words and the run ends before any save."""
    answer = client.get("/inpatient/encounters/ENC-7199/discharge-readiness", headers=H)
    assert answer.status_code == 404 and "ENC-7199" in answer.text and "nothing was saved" in answer.text
    checks = the_test(DRR, message("ENC-7199"))["checks"]
    assert failures(answer.json()["detail"], checks) == []


def test_drr_another_admission_than_the_one_asked_for_stops(client):
    with pytest.raises(SystemExit) as stop:
        step(DRR).save_body(read(client, "/inpatient/encounters/ENC-7101/discharge-readiness"), "ENC-7102")
    assert "The message names ENC-7102 and the admission that was read is ENC-7101." in str(stop.value)


def test_drr_a_broken_read_stops(client):
    s = step(DRR)
    readiness = read(client, "/inpatient/encounters/ENC-7102/discharge-readiness")
    short = json.loads(json.dumps(readiness))
    short["added_by_the_organisation"]["criterion_measures"].pop()
    with pytest.raises(SystemExit) as stop:
        s.save_body(short)
    assert "does not measure DC-1 to DC-9" in str(stop.value)
    odd = json.loads(json.dumps(readiness))
    odd["added_by_the_organisation"]["criterion_measures"][0]["standing"] = "probably met"
    with pytest.raises(SystemExit) as stop:
        s.save_body(odd)
    assert "a standing outside the list" in str(stop.value)
    other = json.loads(json.dumps(readiness))
    other["added_by_the_organisation"]["flag"]["patient_id"] = "PAT-1121"
    with pytest.raises(SystemExit) as stop:
        s.save_body(other)
    assert "is not for its patient, PAT-1122" in str(stop.value)
    gone = json.loads(json.dumps(readiness))
    del gone["added_by_the_organisation"]["delay_sentence"]
    with pytest.raises(SystemExit) as stop:
        s.save_body(gone)
    assert "does not hold delay_sentence" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.save_body({"detail": "No encounter with id ENC-7102."})
    assert "The admission was not read." in str(stop.value)


def test_drr_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(DRR)
    readiness, body, saved, _ = drr_run(client, message("ENC-7102"))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the consultant, every criterion met"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(readiness, changed)
    assert "is not the review that was built" in str(stop.value)
    fewer = json.loads(json.dumps(saved))
    fewer["draft"]["rows"].pop()
    with pytest.raises(SystemExit) as stop:
        s.render_reply(readiness, fewer)
    assert "is not the review that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(readiness, {"applied": False, "detail": "refused"})
    assert "did not say the review of ENC-7102 was applied: refused" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("by", ["form", "message"])
def test_drr_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, by):
    s = step(DRR)
    text = message("ENC-7102") if by == "message" else ""
    form = {"trigger.encounter_id": "ENC-7102"} if by == "form" else {}
    encounter_id = run(pasted(code_step(DRR, 1), text, form, as_json))
    assert encounter_id == "ENC-7102"
    readiness = read(client, "/inpatient/encounters/ENC-7102/discharge-readiness")
    body = json.loads(run(pasted(code_step(DRR, 2), text, {"get_discharge_readiness": readiness,
                                                            "find_the_admission": encounter_id}, as_json)))
    assert body == s.save_body(readiness, encounter_id)
    saved = save(client, "/inpatient/encounters/ENC-7102/discharge-readiness-reviews", body, ("encounter_id",))
    reply = run(pasted(code_step(DRR, 3), text, {"get_discharge_readiness": readiness, "save_discharge_readiness": saved},
                       as_json))
    assert reply == s.render_reply(readiness, saved)
