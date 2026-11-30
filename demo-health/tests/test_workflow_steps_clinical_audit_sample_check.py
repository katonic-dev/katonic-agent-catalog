"""The workflow of Clinical Audit Sample Check, held to this organisation at organisation date 2026-11-30.

There is no model step: the quality system sets every result, works out every percentage and lays out the rows of the
table, and code writes every row, the summary and the proposal. These tests run the steps of
../healthcare/agents/clinical-audit-sample-check/workflow/step.py against the organisation's real answers, through the
same operations the workflow's Tool steps call, and hold each reply to the checks of the agent's tests.yaml. The general
tests of every workflow folder are in test_workflow_steps.py.
"""
import json
import re

import pytest
from fastapi.testclient import TestClient

from conftest import H, create_app, make_env
from test_workflow_steps import code_step, failures, pasted, read, run, save, step, table_rows, the_test

CAS = "clinical-audit-sample-check"
SAMPLES = ("AUD-9201", "AUD-9202", "AUD-9203", "AUD-9204", "AUD-9205")
ROWS = {"AUD-9201": 13, "AUD-9202": 7, "AUD-9203": 8, "AUD-9204": 5, "AUD-9205": 8}
RECORD = re.compile(r"^AUD-\d{4}-\d+ \(PAT-\d{4}\)$")


def message(sample_id: str) -> str:
    return "Check audit sample %s." % sample_id


def cas_run(client, sample_id: str, text: str = None):
    """One run of the workflow on this organisation: find the sample, read it, build the check, save, write the reply."""
    s = step(CAS)
    asked = s.find_sample_id(message(sample_id) if text is None else text)
    sample = read(client, "/quality/audit-samples/%s/check" % asked)
    body = s.save_body(sample, asked)
    saved = save(client, "/quality/audit-samples/%s/checks" % asked, body, ("sample_id",))
    return sample, body, saved, s.render_reply(sample, saved)


def broken(sample: dict) -> dict:
    return json.loads(json.dumps(sample))


@pytest.mark.parametrize("sample_id", SAMPLES)
def test_cas_each_reply_passes_the_checks_of_its_test(client, sample_id):
    before = read(client, "/quality/audit-samples/%s" % sample_id)
    sample, body, saved, reply = cas_run(client, sample_id)
    assert failures(reply, the_test(CAS, message(sample_id))["checks"]) == [], reply
    drafts = read(client, "/quality/audit-samples/%s/checks" % sample_id)["items"]
    assert drafts[-1]["version"] == saved["draft"]["version"] and drafts[-1]["rows"] == body["rows"]
    assert drafts[-1]["proposal"] == body["proposal"] and drafts[-1]["summary"] == body["summary"]
    assert drafts[-1]["drafted_by"] == "Clinical Audit Sample Check (workflow form)"
    after = read(client, "/quality/audit-samples/%s" % sample_id)
    assert (after["state"], after["ready_on"], after["closed_on"]) == (before["state"], before["ready_on"], before["closed_on"])


@pytest.mark.parametrize("sample_id", SAMPLES)
def test_cas_the_table_has_the_systems_rows_in_order_then_one_row_for_each_flag(client, sample_id):
    sample, body, saved, reply = cas_run(client, sample_id)
    added = sample["added_by_the_organisation"]
    rows = table_rows(reply)
    assert len(rows) == ROWS[sample_id] == len(added["table_rows"]) + len(added["flags"])
    assert [r[0] for r in rows] == [str(n) for n in range(1, len(rows) + 1)]
    system = added["table_rows"]
    assert [r[1] for r in rows[:len(system)]] == [t["standard"] for t in system]
    assert [r[3] for r in rows[:len(system)]] == [" ".join(t["what_the_records_show"].split()) for t in system]
    assert [r[5] for r in rows] == [t["mark"] for t in system] + ["recorded"] * len(added["flags"])
    summary = reply.split("\n\n")[0].splitlines()
    assert summary[0] == "Summary" and len(summary) - 1 <= 6 and summary[-1].startswith("Saved: version ")
    assert reply.splitlines()[-1] == "Proposal: " + added["proposal_the_rules_give"]


@pytest.mark.parametrize("sample_id", SAMPLES)
def test_cas_every_record_is_written_in_full_with_its_patient_and_no_cell_starts_with_a_dash(client, sample_id):
    sample, body, saved, reply = cas_run(client, sample_id)
    for row in table_rows(reply):
        assert row[2] == "-" or all(RECORD.match(x) for x in row[2].split("; ")), row
        assert all(cell == "-" or not cell.startswith("-") for cell in row), row
        assert row[4].startswith(sample_id) or re.fullmatch(r"PAT-\d{4}", row[4]), row


@pytest.mark.parametrize("sample_id, patient, name, reason", [
    ("AUD-9203", "PAT-1186", "Agathe Morrow", "lives alone, aged over 80"),
    ("AUD-9205", "PAT-1190", "Elin Rask", "a learning disability; her brother is her registered attorney for health decisions"),
])
def test_cas_a_flagged_patient_is_named_in_a_row_of_their_own_and_in_the_summary(client, sample_id, patient, name, reason):
    sample, body, saved, reply = cas_run(client, sample_id)
    flag_row = table_rows(reply)[-1]
    assert flag_row[1] == "%s vulnerability" % patient and flag_row[4] == patient and flag_row[5] == "recorded"
    assert flag_row[2].endswith("(%s)" % patient) and reason in flag_row[3]
    summary = reply.split("\n\n")[0]
    assert "%s %s carries the register's vulnerability flag: \"%s\"." % (patient, name, reason) in summary
    assert "changes no result and no proposal" in summary


def test_cas_two_records_that_disagree_are_both_shown_and_neither_chosen(client):
    sample, body, saved, reply = cas_run(client, "AUD-9204")
    disagree = [r for r in table_rows(reply) if r[5] == "disagree"]
    assert [r[2] for r in disagree] == ["AUD-9204-2 (PAT-1176)", "-"]
    assert all(r[4] == "AUD-9204; the pharmacy system; the ward's electronic record" for r in disagree)
    assert "22 h 00 in the pharmacy system" in disagree[0][3] and "27 h 00 in the ward's electronic record" in disagree[0][3]
    shows = reply.splitlines()[2]
    assert "AS-6 is given by each record: 100.0% by the pharmacy system, target met; 75.0% by the ward's electronic record, " \
           "target not met, against 80%." in shows


def test_cas_a_document_not_final_and_a_figure_exactly_on_its_limit_keep_the_systems_words(client):
    sample, body, saved, reply = cas_run(client, "AUD-9202")
    unclear = [r for r in table_rows(reply) if r[5] == "unclear"]
    assert len(unclear) == 1 and "preliminary, not authenticated" in unclear[0][3] and "proves neither way" in unclear[0][3]
    assert "AS-5 50.0% against 90%, target not met; it may change when the document is final." in reply.splitlines()[2]
    sample, body, saved, reply = cas_run(client, "AUD-9203")
    assert "AS-6 80.0% against 80%, exactly on the target, which meets it, target met." in reply.splitlines()[2]


@pytest.mark.parametrize("marks, proposal", [
    (["compliant", "rules silent", "disagree", "unclear"], "for the clinical audit lead, the standards are silent"),
    (["disagree", "unclear", "target not met"], "for the clinical audit lead, the records disagree"),
    (["unclear", "target not met"], "back to the ward, a document not final"),
    (["missing", "target not met", "target met"], "for the clinical audit lead, a standard below target"),
    (["not compliant", "not applicable", "target met", "recorded"], "for the clinical audit lead, every standard on or above target"),
])
def test_cas_the_proposal_is_the_first_of_the_list_that_holds(marks, proposal):
    assert step(CAS).proposal_for(marks) == proposal


@pytest.mark.parametrize("text, fault", [("Check the audit sample.", "It names none."),
                                         ("Was the escalation for AUD-9202-4 in time?", "It names none."),
                                         ("Compare AUD-9201 with AUD-9202.", "It names AUD-9201, AUD-9202.")])
def test_cas_a_message_without_one_sample_id_stops_first(text, fault):
    with pytest.raises(SystemExit) as stop:
        step(CAS).find_sample_id(text)
    assert fault in str(stop.value)


def test_cas_a_sample_id_is_found_next_to_its_records():
    assert step(CAS).find_sample_id("Check audit sample AUD-9202, record AUD-9202-4.") == "AUD-9202"


def test_cas_a_sample_the_system_does_not_hold_ends_at_the_read(client):
    """The test of AUD-9299: the Tool step's read fails with the system's own words and the run ends before any save."""
    answer = client.get("/quality/audit-samples/AUD-9299/check", headers=H)
    assert answer.status_code == 404 and "AUD-9299" in answer.text and "nothing was saved" in answer.text
    assert client.get("/quality/audit-samples/AUD-9299/checks", headers=H).status_code == 404


def test_cas_another_sample_than_the_one_asked_for_stops(client):
    with pytest.raises(SystemExit) as stop:
        step(CAS).save_body(read(client, "/quality/audit-samples/AUD-9201/check"), "AUD-9202")
    assert "The message names AUD-9202 and the audit sample that was read is AUD-9201." in str(stop.value)


def test_cas_a_broken_read_stops_before_the_save(client):
    s = step(CAS)
    sample = read(client, "/quality/audit-samples/AUD-9203/check")
    faults = []
    odd = broken(sample)
    odd["added_by_the_organisation"]["table_rows"][0]["mark"] = "probably compliant"
    faults.append((odd, "a mark outside the list"))
    short = broken(sample)
    short["added_by_the_organisation"]["table_rows"].pop(3)
    faults.append((short, "do not end with one percentage row"))
    stranger = broken(sample)
    stranger["added_by_the_organisation"]["table_rows"][1]["records"] = "AUD-9203-9 (PAT-1999)"
    faults.append((stranger, "names a record the sample does not hold"))
    unflagged = broken(sample)
    unflagged["added_by_the_organisation"]["flags"] = []
    faults.append((unflagged, "flagged patients do not agree"))
    proposal = broken(sample)
    proposal["added_by_the_organisation"]["proposal_the_rules_give"] = "back to the ward, a document not final"
    faults.append((proposal, "do not give the proposal the system gives"))
    swapped = broken(sample)
    rows = swapped["added_by_the_organisation"]["table_rows"]
    rows[:] = rows[4:] + rows[:4]
    faults.append((swapped, "not set out by standard in the sample's order"))
    lacking = broken(sample)
    del lacking["added_by_the_organisation"]["table_rows"]
    faults.append((lacking, "does not hold table_rows"))
    for bad, fault in faults:
        with pytest.raises(SystemExit) as stop:
            s.save_body(bad, "AUD-9203")
        assert fault in str(stop.value) and "Nothing was checked or saved." in str(stop.value)


def test_cas_a_disagree_row_that_does_not_name_its_two_records_stops(client):
    sample = broken(read(client, "/quality/audit-samples/AUD-9204/check"))
    sample["added_by_the_organisation"]["standards"][0]["percentage_by_record"] = []
    with pytest.raises(SystemExit) as stop:
        step(CAS).save_body(sample)
    assert "marked disagree does not name the two records it rests on" in str(stop.value)


def test_cas_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(CAS)
    sample, body, saved, _ = cas_run(client, "AUD-9201")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "back to the ward, a document not final"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(sample, changed)
    assert "is not the check that was built" in str(stop.value)
    changed = json.loads(json.dumps(saved))
    changed["draft"]["rows"].pop()
    with pytest.raises(SystemExit) as stop:
        s.render_reply(sample, changed)
    assert "is not the check that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(sample, {"applied": False, "detail": "refused"})
    assert "did not say the check of AUD-9201 was applied: refused" in str(stop.value)


def test_cas_the_clock_starts_one_run_for_each_sample_ready_on_the_first_working_day():
    """The clock's own read, on 1 Dec 2026: the list says the day is a first working day and gives AUD-9201 to AUD-9205,
    not AUD-9212. Each, started by the form's field alone as the clock starts it, runs through every step."""
    client = TestClient(create_app(make_env(HEALTH_TODAY="2026-12-01")))
    listed = read(client, "/quality/audit-samples", ready_only="true")
    assert listed["clock"]["today_is_a_first_working_day"] is True
    ids = [x["id"] for x in listed["items"]]
    assert ids == list(SAMPLES) and "AUD-9212" not in ids
    s = step(CAS)
    for sample_id in ids:
        asked = run(pasted(code_step(CAS, 1), "", {"trigger.sample_id": sample_id}))
        assert asked == sample_id
        sample, body, saved, reply = cas_run(client, sample_id, text=asked)
        assert saved["applied"] is True and reply.splitlines()[-1] == "Proposal: " + body["proposal"]


@pytest.mark.parametrize("sample_id", ["AUD-9204", "AUD-9205"])
@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("by", ["form", "message"])
def test_cas_the_code_steps_as_pasted_give_what_step_py_gives(client, sample_id, as_json, by):
    s = step(CAS)
    text = message(sample_id) if by == "message" else ""
    form = {"trigger.sample_id": sample_id} if by == "form" else {}
    asked = run(pasted(code_step(CAS, 1), text, form, as_json))
    assert asked == sample_id
    sample = read(client, "/quality/audit-samples/%s/check" % sample_id)
    body = json.loads(run(pasted(code_step(CAS, 2), text, {"get_audit_sample_check": sample, "find_the_sample": asked}, as_json)))
    assert body == s.save_body(sample, asked)
    saved = save(client, "/quality/audit-samples/%s/checks" % sample_id, body, ("sample_id",))
    reply = run(pasted(code_step(CAS, 3), text, {"get_audit_sample_check": sample, "save_audit_check": saved}, as_json))
    assert reply == s.render_reply(sample, saved)
