"""The workflow of Medication Reconciliation Check: its code steps, held to this organisation at organisation date
2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the inpatient system's
read of a reconciliation gives every medicine with its standing and sentence, and code writes the check.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

MR = "medication-reconciliation-check"
if MR not in FORMS:
    pytest.skip("the workflow folder of Medication Reconciliation Check is not next to this copy of the organisation",
                allow_module_level=True)

CASES = {"MRC-5101": (["Halprenol", "Tessalin", "Duravent inhaler", "Clorvane"], "for the pharmacist, no difference to resolve"),
         "MRC-5102": (["Mivotrane", "Halprenol"], "for the pharmacist, differences to resolve"),
         "MRC-5103": (["Ostrevan", "Duravent inhaler"], "for the pharmacist, differences to resolve"),
         "MRC-5104": (["Corvalex", "Halprenol"], "for the pharmacist, a medicine the records cannot settle")}


def message(rid: str) -> str:
    return "Check the medicines reconciliation %s." % rid


def case_path(rid: str) -> str:
    return "/inpatient/medicines-reconciliations/%s/check" % rid


def drafts_path(rid: str) -> str:
    return "/inpatient/medicines-reconciliations/%s/reconciliation-checks" % rid


def mr_run(client, sent: str):
    s = step(MR)
    asked = s.find_reconciliation(sent)
    case = s.checked_read(read(client, case_path(asked)), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, drafts_path(args["reconciliation_id"]), args, "reconciliation_id")
    return case, args, saved, s.render_reply(case, saved)


def stopped(function, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        function(*args)
    return str(stop.value)


def rows_of(reply: str) -> list:
    return [[c.strip() for c in line.strip("|").split("|")] for line in reply.splitlines() if line.startswith("| ") and line[2].isdigit()]


@pytest.mark.parametrize("rid", sorted(CASES))
def test_mr_a_run_passes_the_checks_of_its_test(client, rid):
    test = the_test(MR, message(rid))
    case, args, saved, reply = mr_run(client, message(rid))
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], drafts_path(rid)) == []
    after = read(client, case_path(rid))
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in case.items() if k != "drafts_on_file"}
    assert after["drafts_on_file"]["medicines_reconciliation_checks"] == case["drafts_on_file"]["medicines_reconciliation_checks"] + 1


@pytest.mark.parametrize("rid", sorted(CASES))
def test_mr_one_row_for_each_medicine_and_the_proposal_of_its_marks(client, rid):
    names, proposal = CASES[rid]
    case, args, saved, reply = mr_run(client, message(rid))
    assert [r[1] for r in rows_of(reply)] == names and [r["item"] for r in args["rows"]] == names
    assert all(len(r) == 5 and not r[1].startswith("-") for r in rows_of(reply))
    assert args["proposal"] == proposal and reply.splitlines()[-1] == "Proposal: " + proposal
    assert saved["draft"]["rows"] == args["rows"]
    summary = reply.split("\n\n")[0].splitlines()
    assert summary[0] == "Summary" and summary[-1].startswith("Saved: version ") and len(summary) == 5


def test_mr_a_prescribers_reason_is_quoted_whole(client):
    *_, args, saved, reply = mr_run(client, message("MRC-5101"))
    assert args["rows"][1]["what_the_records_show"].endswith('with the reason: "Held while the kidney tests are raised."')
    assert args["summary"].splitlines()[1:] == ["Every medicine is the same or explained, by the system's measure.",
                                                "The pharmacist signs off the reconciliation."]


def test_mr_a_difference_is_named_in_the_summary_whole(client):
    *_, args, saved, reply = mr_run(client, message("MRC-5103"))
    assert args["summary"].splitlines()[1] == (
        "Ostrevan, difference: On the admission list (the patient's practice record): Ostrevan 2.5 mg once a day. On the "
        "chart: Ostrevan 5 mg once a day. No reason for the change is recorded.")


def test_mr_a_reconciliation_the_system_does_not_hold_ends_at_the_read(client):
    test = the_test(MR, message("MRC-5199"))
    answer = client.get(case_path("MRC-5199"), headers=H)
    assert answer.status_code == 404
    assert failures(answer.json()["detail"], test["checks"]) == [], answer.text
    assert "nothing was saved" in answer.json()["detail"]


@pytest.mark.parametrize("sent", [
    "MRC-5101", "Check the medicines reconciliation MRC-5101.", "reconciliation_id: MRC-5101",
    "reconciliation_id: MRC-5101 MRC-5101", "reconciliation_id MRC-5101", '{"reconciliation_id": "MRC-5101"}',
    '{"reconciliation_id": "MRC-5101"} MRC-5101', "Check the medicines reconciliation mrc-5101.",
    "Check the medicines reconciliation MRC-5101.\nreconciliation_id: MRC-5101",
], ids=["bare", "sentence", "field colon", "field colon twice", "field space", "form JSON", "form JSON and field",
        "lower case", "message and field"])
def test_mr_the_reconciliation_is_found_in_every_shape_the_platform_sends(sent):
    assert step(MR).find_reconciliation(sent) == "MRC-5101"


@pytest.mark.parametrize("sent, fault", [
    ("Check MRC-5101 and MRC-5102.", "it names MRC-5101 and MRC-5102."),
    ("Check the medicines.", "The message names no medicines reconciliation."),
    ('{"reconciliation_id": ""}', "The message names no medicines reconciliation."),
])
def test_mr_a_message_without_one_reconciliation_stops_first(sent, fault):
    assert fault in stopped(step(MR).find_reconciliation, sent)


def test_mr_a_read_that_does_not_agree_with_itself_stops(client):
    s = step(MR)

    def changed_read(rid):
        return json.loads(json.dumps(read(client, case_path(rid))))

    def set_standing(case, n, standing):
        row = case["added_by_the_organisation"]["rows"][n]
        row["standing"] = standing
        case["added_by_the_organisation"]["standing_by_item"][row["item"]] = standing

    assert "The message names MRC-5102 and the reconciliation that was read is MRC-5101." in stopped(
        s.checked_read, read(client, case_path("MRC-5101")), "MRC-5102")
    changed = changed_read("MRC-5101")
    set_standing(changed, 0, "fine")
    assert 'Halprenol has the standing "fine"' in stopped(s.checked_read, changed, "MRC-5101")
    changed = changed_read("MRC-5102")
    set_standing(changed, 0, "explained")
    assert "Mivotrane is explained and its records give difference" in stopped(s.checked_read, changed, "MRC-5102")
    changed = changed_read("MRC-5104")
    set_standing(changed, 0, "difference")
    assert "Corvalex is difference and its records give cannot tell" in stopped(s.checked_read, changed, "MRC-5104")
    changed = changed_read("MRC-5101")
    changed["added_by_the_organisation"]["rows"][1]["sentence"] = "Tessalin was stopped."
    assert "does not give the prescriber's reason whole" in stopped(s.checked_read, changed, "MRC-5101")
    changed = changed_read("MRC-5101")
    del changed["added_by_the_organisation"]["rows"][3]
    del changed["added_by_the_organisation"]["standing_by_item"]["Clorvane"]
    assert "the rows are Halprenol, Tessalin, Duravent inhaler and the reconciliation holds" in stopped(s.checked_read, changed, "MRC-5101")
    changed = changed_read("MRC-5101")
    changed["added_by_the_organisation"]["standing_by_item"]["Halprenol"] = "difference"
    assert "the standing of each medicine is not the standing of its row" in stopped(s.checked_read, changed, "MRC-5101")


def test_mr_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(MR)
    case, args, saved, _ = mr_run(client, message("MRC-5101"))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the pharmacist, differences to resolve"
    assert "does not hold the check that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the reconciliation check of MRC-5101 was saved" in stopped(s.render_reply, case, {"applied": False})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("sent", [message("MRC-5102"), message("MRC-5104"), '{"reconciliation_id": "MRC-5101"} MRC-5101'])
def test_mr_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, sent):
    s = step(MR)
    files = code_files_of(MR)
    found = run(pasted(files["1"], sent, {}, as_json))
    assert found == s.find_reconciliation(sent)
    case = read(client, case_path(found))
    args = json.loads(run(pasted(files["2"], sent, {"get_medicines_reconciliation_check": case,
                                                    "find_the_reconciliation": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, drafts_path(found), args, "reconciliation_id")
    reply = run(pasted(files["3"], sent, {"get_medicines_reconciliation_check": case,
                                          "save_medicines_reconciliation_check": saved}, as_json))
    assert reply == s.render_reply(case, saved)
