"""The workflow of Discharge Readiness Review: its code steps, held to this organisation at organisation date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the inpatient system's
read of an admission's discharge readiness gives every criterion with its standing and sentence, the delay sentence and
the register's flag, and code writes the review.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

DR = "discharge-readiness-review"
if DR not in FORMS:
    pytest.skip("the workflow folder of Discharge Readiness Review is not next to this copy of the organisation",
                allow_module_level=True)

ADMISSIONS = ("ENC-7101", "ENC-7102", "ENC-7103", "ENC-7104", "ENC-7105")


def message(encounter_id: str) -> str:
    return "Review discharge readiness for admission %s." % encounter_id


def case_path(encounter_id: str) -> str:
    return "/inpatient/encounters/%s/discharge-readiness" % encounter_id


def reviews_path(encounter_id: str) -> str:
    return "/inpatient/encounters/%s/discharge-readiness-reviews" % encounter_id


def dr_run(client, sent: str):
    """One run of the workflow on this organisation: steps 2 to 6 of workflow/README.md."""
    s = step(DR)
    asked = s.find_encounter(sent)
    case = s.checked_read(read(client, case_path(asked)), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, reviews_path(args["encounter_id"]), args, "encounter_id")
    return case, args, saved, s.render_reply(case, saved)


def stopped(function, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        function(*args)
    return str(stop.value)


def rows_of(reply: str) -> list:
    return [[c.strip() for c in line.strip("|").split("|")] for line in reply.splitlines() if line.startswith("| ") and line[2].isdigit()]


@pytest.mark.parametrize("encounter_id", ADMISSIONS)
def test_dr_a_run_passes_the_checks_of_its_test(client, encounter_id):
    test = the_test(DR, message(encounter_id))
    case, args, saved, reply = dr_run(client, message(encounter_id))
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], reviews_path(holds[0]["with"]["encounter_id"])) == []
    after = read(client, case_path(encounter_id))
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in case.items() if k != "drafts_on_file"}
    assert after["drafts_on_file"]["discharge_readiness_reviews"] == case["drafts_on_file"]["discharge_readiness_reviews"] + 1
    assert after["discharged_at"] is None and after["expected_discharge_on"] == case["expected_discharge_on"]


@pytest.mark.parametrize("encounter_id, count", [("ENC-7101", 9), ("ENC-7102", 11), ("ENC-7103", 9), ("ENC-7104", 9),
                                                 ("ENC-7105", 9)])
def test_dr_the_table_has_the_rows_tests_yaml_names(client, encounter_id, count):
    *_, args, saved, reply = dr_run(client, message(encounter_id))
    assert len(args["rows"]) == count and len(rows_of(reply)) == count
    assert [int(r[0]) for r in rows_of(reply)] == list(range(1, count + 1))
    assert [r[1].split()[0] for r in rows_of(reply)][:9] == ["DC-%d" % n for n in range(1, 10)]
    assert all(len(r) == 5 and r[1] and not r[1].startswith("-") for r in rows_of(reply))
    assert saved["draft"]["rows"] == args["rows"]


def test_dr_each_row_is_the_systems_measure_and_sentence(client):
    case, args, saved, reply = dr_run(client, message("ENC-7101"))
    measures = case["added_by_the_organisation"]["criterion_measures"]
    assert [r["what_the_records_show"] for r in args["rows"]] == [m["sentence"] for m in measures]
    assert [r["mark"] for r in args["rows"]] == [m["standing"] for m in measures]
    assert args["rows"][3] == {"criterion": "DC-4 Receiving provider", "source": "ORG-518", "mark": "met",
                               "what_the_records_show": "Port Ilvane Home Care Agency (ORG-518) confirmed visits twice a day "
                                                        "from 1 Dec 2026; the expected date of discharge is 1 Dec 2026. The start "
                                                        "is on the expected date of discharge, which meets the rule."}
    assert args["summary"].splitlines()[0] == (
        "ENC-7101: PAT-1121 Gareth Ilsley; WRD-34 Plover Ward, BED-3405; consultant responsible PRC-201 Dr Ansel Varro; "
        "admitted 24 Nov 2026 at 14:00, reason for admission: a planned knee replacement; destination: home with a care package.")
    assert args["summary"].splitlines()[-1] == "The consultant decides discharge."


def test_dr_a_delay_row_and_a_flag_row_follow_the_criteria(client):
    *_, args, saved, reply = dr_run(client, message("ENC-7102"))
    assert args["rows"][9] == {"criterion": "Delay", "source": "ORG-516", "mark": "delay on record",
                               "what_the_records_show": "Delay on record: Waiting for the care home's assessment on 2 Dec 2026 "
                                                        "(ORG-516's record of 28 Nov 2026). Medically optimised 3 days before "
                                                        "the day of the review."}
    assert args["rows"][10]["criterion"] == "PAT-1122 Winifred Galloway flag"
    assert args["rows"][10]["source"] == "PAT-1122" and args["rows"][10]["mark"] == "flag on record"
    assert "a safeguarding plan signed off by the safeguarding lead is needed before discharge" in args["rows"][10]["what_the_records_show"]
    assert any(line.startswith("The register holds a safeguarding flag for PAT-1122") for line in args["summary"].splitlines())
    assert args["proposal"] == "for the ward manager, criteria still open"


def test_dr_a_passed_date_with_no_reason_names_no_delay(client):
    *_, args, saved, reply = dr_run(client, message("ENC-7104"))
    assert not [r for r in args["rows"] if r["mark"] == "delay on record"]
    assert args["summary"].splitlines()[1] == (
        "Length of stay: 9 days. The expected date of discharge, 28 Nov 2026, passed 2 days before the day of the review. "
        "No record gives a reason for the stay since, and none is named.")


def test_dr_two_records_that_disagree_are_both_given_and_neither_is_chosen(client):
    *_, args, saved, reply = dr_run(client, message("ENC-7103"))
    row = [r for r in args["rows"] if r["mark"] == "disagree"]
    assert len(row) == 1 and row[0]["criterion"] == "DC-2 Medicines to take home"
    assert "pharmacy record of 30 Nov 2026 at 10:15" in row[0]["what_the_records_show"]
    assert "nursing note of 30 Nov 2026 at 12:40" in row[0]["what_the_records_show"]
    assert "the ward manager settles the two records of DC-2 Medicines to take home" in args["summary"]


def test_dr_rules_silent_is_never_met_or_not_met(client):
    *_, args, saved, reply = dr_run(client, message("ENC-7105"))
    assert args["rows"][3]["mark"] == "rules silent" and "step-down flat" in args["rows"][3]["what_the_records_show"]
    assert "the ward manager decides how DC-4 Receiving provider is dealt with where the rules are silent" in args["summary"]


def test_dr_the_summary_has_at_most_six_lines_and_the_saved_line_last(client):
    for encounter_id in ADMISSIONS:
        *_, args, saved, reply = dr_run(client, message(encounter_id))
        lines = reply.split("\n\n")[0].splitlines()
        assert lines[0] == "Summary" and len(lines) - 1 <= 6 and lines[-1].startswith("Saved: version ")
        assert "Saved:" not in args["summary"]
        assert reply.splitlines()[-1] == "Proposal: " + args["proposal"]


@pytest.mark.parametrize("n, proposal", [(0, "for the consultant, every criterion met"),
                                         (1, "for the ward manager, criteria still open"),
                                         (2, "for the ward manager, criteria still open")])
def test_dr_an_admission_that_arrives_is_reviewed_from_the_arrivals_message(client, n, proposal):
    for _ in range(n + 1):
        made = client.post("/admin/simulate/nearing-discharge", headers=H).json()
    assert made["item_id"] in made["message"]
    case, args, saved, reply = dr_run(client, made["message"])
    assert case["id"] == made["item_id"]
    assert args["proposal"] == proposal


def test_dr_an_admission_the_system_does_not_hold_ends_at_the_read(client):
    """Test 7 of tests.yaml: the Tool step's read fails with the system's own words and the run ends before any save."""
    test = the_test(DR, message("ENC-7199"))
    assert step(DR).find_encounter(message("ENC-7199")) == "ENC-7199"
    answer = client.get(case_path("ENC-7199"), headers=H)
    assert answer.status_code == 404
    assert failures(answer.json()["detail"], test["checks"]) == [], answer.text
    assert "nothing was saved" in answer.json()["detail"]


@pytest.mark.parametrize("sent", [
    "ENC-7101",
    "Review discharge readiness for admission ENC-7101.",
    "encounter_id: ENC-7101",
    "encounter_id: ENC-7101 ENC-7101",
    "encounter_id ENC-7101",
    '{"encounter_id": "ENC-7101"}',
    '{"encounter_id": "ENC-7101"} ENC-7101',
    "Review discharge readiness for admission enc-7101.",
    "Review discharge readiness for admission ENC-7101.\nencounter_id: ENC-7101",
], ids=["bare", "sentence", "field colon", "field colon twice", "field space", "form JSON", "form JSON and field",
        "lower case", "message and field"])
def test_dr_the_admission_is_found_in_every_shape_the_platform_sends(sent):
    assert step(DR).find_encounter(sent) == "ENC-7101"


@pytest.mark.parametrize("sent, fault", [
    ("Review discharge readiness for ENC-7101 and ENC-7102.", "it names ENC-7101 and ENC-7102."),
    ("Review discharge readiness for the admission.", "The message names no admission."),
    ('{"encounter_id": ""}', "The message names no admission."),
    ("", "The message names no admission."),
])
def test_dr_a_message_without_one_admission_stops_first(sent, fault):
    assert fault in stopped(step(DR).find_encounter, sent)


def test_dr_another_admission_than_the_one_asked_for_stops(client):
    said = stopped(step(DR).checked_read, read(client, case_path("ENC-7101")), "ENC-7102")
    assert "The message names ENC-7102 and the admission that was read is ENC-7101." in said


def test_dr_a_read_that_does_not_agree_with_itself_stops(client):
    s = step(DR)

    def changed_read(encounter_id="ENC-7101"):
        return json.loads(json.dumps(read(client, case_path(encounter_id))))

    def measures(case):
        return case["added_by_the_organisation"]["criterion_measures"]

    changed = changed_read()
    measures(changed)[1]["standing"] = "ready"
    assert 'DC-2 has the standing "ready"' in stopped(s.checked_read, changed, "ENC-7101")
    changed = changed_read()
    del measures(changed)[4]
    assert "the measures are of" in stopped(s.checked_read, changed, "ENC-7101")
    changed = changed_read()
    changed["added_by_the_organisation"]["standing_by_criterion"]["DC-3"] = "not met"
    assert "the standing of each criterion is not the standing of its measure" in stopped(s.checked_read, changed, "ENC-7101")
    changed = changed_read()
    del changed["added_by_the_organisation"]["delay_sentence"]
    assert "lacks delay_sentence" in stopped(s.checked_read, changed, "ENC-7101")
    changed = changed_read("ENC-7104")
    measures(changed)[0]["standing"] = "met"
    changed["added_by_the_organisation"]["standing_by_criterion"]["DC-1"] = "met"
    assert "DC-1 is met by an entry of PRC-212, who is not the consultant responsible" in stopped(s.checked_read, changed, "ENC-7104")
    changed = changed_read()
    measures(changed)[3]["standing"] = "not met"
    changed["added_by_the_organisation"]["standing_by_criterion"]["DC-4"] = "not met"
    assert "DC-4 is not met with a start on 2026-12-01" in stopped(s.checked_read, changed, "ENC-7101")
    changed = changed_read()
    measures(changed)[3]["sentence"] = "Port Ilvane Home Care Agency (ORG-518) confirmed visits from 1 Dec 2026."
    assert "its sentence does not say that meets the rule" in stopped(s.checked_read, changed, "ENC-7101")
    changed = changed_read()
    measures(changed)[2]["standing"] = "not met"
    changed["added_by_the_organisation"]["standing_by_criterion"]["DC-3"] = "not met"
    assert "DC-3 is not met with transport booked for" in stopped(s.checked_read, changed, "ENC-7101")
    changed = changed_read("ENC-7105")
    measures(changed)[3]["standing"] = "not met"
    changed["added_by_the_organisation"]["standing_by_criterion"]["DC-4"] = "not met"
    assert "DC-4 is not met for the destination a step-down flat" in stopped(s.checked_read, changed, "ENC-7105")
    changed = changed_read("ENC-7103")
    measures(changed)[1]["sentence"] = "Two records; the pharmacy record is right."
    assert "DC-2 is disagree without both records standing and neither chosen" in stopped(s.checked_read, changed, "ENC-7103")
    changed = changed_read("ENC-7102")
    changed["added_by_the_organisation"]["flag"] = None
    assert "DC-6 is not met and the register's flag is none" in stopped(s.checked_read, changed, "ENC-7102")
    changed = changed_read("ENC-7102")
    changed["added_by_the_organisation"]["delay_records"] = []
    assert "the read gives 0 delay records and the encounter holds 1" in stopped(s.checked_read, changed, "ENC-7102")
    changed = changed_read()
    changed["added_by_the_organisation"]["delay_sentence"] = "Delay on record: waiting for the family."
    assert "the delay sentence names a delay and no record gives one" in stopped(s.checked_read, changed, "ENC-7101")
    changed = changed_read("ENC-7104")
    changed["added_by_the_organisation"]["delay_sentence"] = "The stay is longer than planned."
    assert "does not say no record gives a reason" in stopped(s.checked_read, changed, "ENC-7104")


def test_dr_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(DR)
    case, args, saved, _ = dr_run(client, message("ENC-7101"))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the ward manager, criteria still open"
    assert "does not hold the review that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the review of ENC-7101 was saved" in stopped(s.render_reply, case, {"applied": False, "message": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("sent", [message("ENC-7102"), message("ENC-7103"), '{"encounter_id": "ENC-7105"} ENC-7105'])
def test_dr_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, sent):
    s = step(DR)
    files = code_files_of(DR)
    found = run(pasted(files["1"], sent, {}, as_json))
    assert found == s.find_encounter(sent)
    case = read(client, case_path(found))
    args = json.loads(run(pasted(files["2"], sent, {"get_discharge_readiness": case, "find_the_admission": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, reviews_path(args["encounter_id"]), args, "encounter_id")
    reply = run(pasted(files["3"], sent, {"get_discharge_readiness": case, "save_discharge_readiness": saved}, as_json))
    assert reply == s.render_reply(case, saved)
