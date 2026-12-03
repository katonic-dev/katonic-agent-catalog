"""The workflow of Clinical Audit Sample Check: its code steps, held to this organisation at organisation date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the quality system's
read of an audit sample's check gives every result, percentage, standing and sentence, and code writes the check.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

CA = "clinical-audit-sample-check"
if CA not in FORMS:
    pytest.skip("the workflow folder of Clinical Audit Sample Check is not next to this copy of the organisation", allow_module_level=True)

SAMPLES = ("AUD-9201", "AUD-9202", "AUD-9203", "AUD-9204", "AUD-9205")


def message(sample: str) -> str:
    return "Check audit sample %s." % sample


def case_path(sample: str) -> str:
    return "/quality/audit-samples/%s/check" % sample


def checks_path(sample: str) -> str:
    return "/quality/audit-samples/%s/checks" % sample


def ca_run(client, sent: str):
    """One run of the workflow on this organisation: steps 2 to 6 of workflow/README.md."""
    s = step(CA)
    asked = s.find_sample(sent)
    case = s.checked_read(read(client, case_path(asked)), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, checks_path(args["sample_id"]), args, "sample_id")
    return case, args, saved, s.render_reply(case, saved)


def stopped(function, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        function(*args)
    return str(stop.value)


def rows_of(reply: str) -> list:
    return [[c.strip() for c in line.strip("|").split("|")] for line in reply.splitlines() if line.startswith("| ") and line[2].isdigit()]


@pytest.mark.parametrize("sample", SAMPLES)
def test_ca_a_run_passes_the_checks_of_its_test(client, sample):
    test = the_test(CA, message(sample))
    case, args, saved, reply = ca_run(client, message(sample))
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], checks_path(holds[0]["with"]["sample_id"])) == []
    after = read(client, case_path(sample))
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in case.items() if k != "drafts_on_file"}
    assert after["drafts_on_file"]["audit_checks"] == case["drafts_on_file"]["audit_checks"] + 1


@pytest.mark.parametrize("sample, count", [("AUD-9201", 13), ("AUD-9202", 7), ("AUD-9203", 8), ("AUD-9204", 5), ("AUD-9205", 8)])
def test_ca_the_table_has_the_rows_tests_yaml_names(client, sample, count):
    *_, args, saved, reply = ca_run(client, message(sample))
    assert len(args["rows"]) == count and len(rows_of(reply)) == count
    assert [int(r[0]) for r in rows_of(reply)] == list(range(1, count + 1))
    assert all(len(r) == 6 and r[1] and not r[1].startswith("-") for r in rows_of(reply))


def test_ca_each_row_is_the_systems_row_and_sentence(client):
    case, args, saved, reply = ca_run(client, message("AUD-9201"))
    table = case["added_by_the_organisation"]["table_rows"]
    assert [r["what_the_records_show"] for r in args["rows"]] == [t["what_the_records_show"] for t in table]
    assert [r["mark"] for r in args["rows"]] == [t["mark"] for t in table]
    assert args["rows"][1] == {"standard": "AS-1", "records": "AUD-9201-3 (PAT-1176)", "source": "AUD-9201", "mark": "missing",
                               "what_the_records_show": "AUD-9201-3 (PAT-1176): no consent form is held for the hernia repair on 23 Oct 2026."}
    assert args["rows"][3]["records"] == "-" and args["rows"][3]["mark"] == "target not met"
    assert "AS-1 80.0% against 95%, target not met; AS-2 60.0% against 95%, target not met; AS-3 80.0% against 95%, target not met." in args["summary"]


def test_ca_an_unclear_result_says_the_percentage_may_change(client):
    *_, args, saved, reply = ca_run(client, message("AUD-9202"))
    unclear = [r for r in args["rows"] if r["mark"] == "unclear"]
    assert len(unclear) == 1 and unclear[0]["records"] == "AUD-9202-4 (PAT-1183)"
    assert "preliminary, not authenticated" in unclear[0]["what_the_records_show"]
    assert "AS-5 unclear for AUD-9202-4 (PAT-1183), the only document not final, so the percentage may change." in args["summary"]
    assert "the ward finishes the document that is not final for AUD-9202-4 (PAT-1183) on AS-5" in args["summary"]


def test_ca_a_flagged_patient_has_a_row_of_their_own_and_a_summary_line(client):
    *_, args, saved, reply = ca_run(client, message("AUD-9203"))
    flag = args["rows"][-1]
    assert flag["standard"] == "PAT-1186 vulnerability" and flag["records"] == "AUD-9203-2 (PAT-1186)"
    assert flag["source"] == "PAT-1186" and flag["mark"] == "recorded" and "lives alone, aged over 80" in flag["what_the_records_show"]
    assert "Flagged patient: PAT-1186 Agathe Morrow, vulnerability: lives alone, aged over 80." in args["summary"]
    assert args["proposal"] == "for the clinical audit lead, every standard on or above target"


def test_ca_two_records_that_disagree_are_both_sources_and_neither_is_chosen(client):
    *_, args, saved, reply = ca_run(client, message("AUD-9204"))
    disagree = [r for r in args["rows"] if r["mark"] == "disagree"]
    assert len(disagree) == 2
    assert all(r["source"] == "AUD-9204; the pharmacy system; the ward's electronic record" for r in disagree)
    assert ("AS-6 by each record: 100.0% by the pharmacy system, target met; 75.0% by the ward's electronic record, target not "
            "met, against 80%") in args["summary"]


def test_ca_rules_silent_says_the_percentage_cannot_be_told(client):
    *_, args, saved, reply = ca_run(client, message("AUD-9205"))
    assert [r["mark"] for r in args["rows"]][4:] == ["compliant", "rules silent", "rules silent", "recorded"]
    assert "AS-3's percentage cannot be told" in args["summary"]
    assert "Flagged patient: PAT-1190 Elin Rask, vulnerability:" in args["summary"]


def test_ca_the_summary_has_at_most_six_lines_and_the_saved_line_last(client):
    for sample in SAMPLES:
        *_, args, saved, reply = ca_run(client, message(sample))
        lines = reply.split("\n\n")[0].splitlines()
        assert lines[0] == "Summary" and len(lines) - 1 <= 6 and lines[-1].startswith("Saved: version ")
        assert "Saved:" not in args["summary"]
        assert reply.splitlines()[-1] == "Proposal: " + args["proposal"]


@pytest.mark.parametrize("sample", ["AUD-9211", "AUD-9212"])
def test_ca_a_sample_in_another_state_is_checked_and_its_state_given(client, sample):
    *_, args, saved, reply = ca_run(client, message(sample))
    case = read(client, case_path(sample))
    assert case["state"] in args["summary"].splitlines()[0]


def test_ca_a_sample_the_system_does_not_hold_ends_at_the_read(client):
    """Test 7 of tests.yaml: the Tool step's read fails with the system's own words and the run ends before any save."""
    test = the_test(CA, message("AUD-9299"))
    assert step(CA).find_sample(message("AUD-9299")) == "AUD-9299"
    answer = client.get(case_path("AUD-9299"), headers=H)
    assert answer.status_code == 404
    assert failures(answer.json()["detail"], test["checks"]) == [], answer.text
    assert "nothing was saved" in answer.json()["detail"]


@pytest.mark.parametrize("sent", [
    "AUD-9201",
    "Check audit sample AUD-9201.",
    "sample_id: AUD-9201",
    "sample_id: AUD-9201 AUD-9201",
    "sample_id AUD-9201",
    '{"sample_id": "AUD-9201"}',
    '{"sample_id": "AUD-9201"} AUD-9201',
    "Check audit sample aud-9201.",
    "Check audit sample AUD-9201; AUD-9201-3 has no form.",
], ids=["bare", "sentence", "field colon", "field colon twice", "field space", "form JSON", "form JSON and field",
        "lower case", "a sampled record beside it"])
def test_ca_the_sample_is_found_in_every_shape_the_platform_sends(sent):
    assert step(CA).find_sample(sent) == "AUD-9201"


@pytest.mark.parametrize("sent, fault", [
    ("Check audit samples AUD-9201 and AUD-9202.", "it names AUD-9201 and AUD-9202."),
    ("Check the audit sample.", "The message names no audit sample."),
    ("Check AUD-9201-3.", "The message names no audit sample."),
    ('{"sample_id": ""}', "The message names no audit sample."),
    ("", "The message names no audit sample."),
])
def test_ca_a_message_without_one_sample_stops_first(sent, fault):
    assert fault in stopped(step(CA).find_sample, sent)


def test_ca_another_sample_than_the_one_asked_for_stops(client):
    said = stopped(step(CA).checked_read, read(client, case_path("AUD-9201")), "AUD-9202")
    assert "The message names AUD-9202 and the audit sample that was read is AUD-9201." in said


def test_ca_a_read_that_does_not_agree_with_itself_stops(client):
    s = step(CA)
    case = read(client, case_path("AUD-9201"))
    changed = json.loads(json.dumps(case))
    changed["added_by_the_organisation"]["proposal_the_rules_give"] = "for the clinical audit lead, every standard on or above target"
    assert "the marks of the rows give the proposal" in stopped(s.checked_read, changed, "AUD-9201")
    changed = json.loads(json.dumps(case))
    changed["added_by_the_organisation"]["results"][0]["result"] = "passed"
    assert 'has the result "passed"' in stopped(s.checked_read, changed, "AUD-9201")
    changed = json.loads(json.dumps(case))
    del changed["added_by_the_organisation"]["table_rows"][1]
    assert "the rows of the table are not" in stopped(s.checked_read, changed, "AUD-9201")
    changed = json.loads(json.dumps(case))
    changed["added_by_the_organisation"]["standards"][0]["percentage"] = 85.0
    assert "AS-1's sentence does not give its percentage" in stopped(s.checked_read, changed, "AUD-9201")
    changed = json.loads(json.dumps(case))
    changed["added_by_the_organisation"]["standards"][0]["standing"] = "target met"
    assert "AS-1 is target met" in stopped(s.checked_read, changed, "AUD-9201")
    changed = json.loads(json.dumps(case))
    del changed["added_by_the_organisation"]["flags"]
    assert "lacks flags" in stopped(s.checked_read, changed, "AUD-9201")
    flagged = read(client, case_path("AUD-9203"))
    changed = json.loads(json.dumps(flagged))
    changed["added_by_the_organisation"]["flags"] = []
    assert "the register flags PAT-1186 vulnerability" in stopped(s.checked_read, changed, "AUD-9203")
    changed = json.loads(json.dumps(flagged))
    changed["added_by_the_organisation"]["flags"][0]["sentence"] = "The register holds a flag."
    assert "the flag row of PAT-1186 is not the register's flag" in stopped(s.checked_read, changed, "AUD-9203")
    unclear = read(client, case_path("AUD-9202"))
    changed = json.loads(json.dumps(unclear))
    changed["added_by_the_organisation"]["standards"][1]["sentence"] = changed["added_by_the_organisation"]["standards"][1]["sentence"].split(" An unclear")[0]
    assert "does not say the percentage may change" in stopped(s.checked_read, changed, "AUD-9202")


def test_ca_a_percentage_pasted_without_its_decimal_is_read_the_same(client):
    """A builder that pastes JSON may write 80.0 as 80: the numbers are compared as numbers and the words come from the
    system's sentences, so the check is the same."""
    s = step(CA)
    case = read(client, case_path("AUD-9203"))
    changed = json.loads(json.dumps(case))
    for st in changed["added_by_the_organisation"]["standards"]:
        st["percentage"] = int(st["percentage"])
    assert s.save_body(s.checked_read(changed, "AUD-9203")) == s.save_body(s.checked_read(case, "AUD-9203"))


def test_ca_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(CA)
    case, args, saved, _ = ca_run(client, message("AUD-9201"))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the clinical audit lead, every standard on or above target"
    assert "does not hold the check that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the check of AUD-9201 was saved" in stopped(s.render_reply, case, {"applied": False, "message": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("sent", [message("AUD-9202"), message("AUD-9204"), '{"sample_id": "AUD-9205"} AUD-9205'])
def test_ca_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, sent):
    s = step(CA)
    files = code_files_of(CA)
    found = run(pasted(files["1"], sent, {}, as_json))
    assert found == s.find_sample(sent)
    case = read(client, case_path(found))
    args = json.loads(run(pasted(files["2"], sent, {"get_audit_sample_check": case, "find_the_sample": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, checks_path(args["sample_id"]), args, "sample_id")
    reply = run(pasted(files["3"], sent, {"get_audit_sample_check": case, "save_audit_check": saved}, as_json))
    assert reply == s.render_reply(case, saved)
