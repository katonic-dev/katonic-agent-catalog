"""The workflow of Credentialing and Privileges Check: its code steps, held to this organisation at organisation date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the quality system's
read of a credentialing file's check gives every measure with its standing and sentence, and code writes the check.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

CP = "credentialing-and-privileges-check"
if CP not in FORMS:
    pytest.skip("the workflow folder of Credentialing and Privileges Check is not next to this copy of the organisation",
                allow_module_level=True)

FILES = ("CRD-9301", "CRD-9302", "CRD-9303", "CRD-9304", "CRD-9305")


def message(file_id: str) -> str:
    return "Check credentialing file %s." % file_id


def case_path(file_id: str) -> str:
    return "/quality/credentialing-files/%s/check" % file_id


def checks_path(file_id: str) -> str:
    return "/quality/credentialing-files/%s/checks" % file_id


def cp_run(client, sent: str):
    """One run of the workflow on this organisation: steps 2 to 6 of workflow/README.md."""
    s = step(CP)
    asked = s.find_file(sent)
    case = s.checked_read(read(client, case_path(asked)), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, checks_path(args["file_id"]), args, "file_id")
    return case, args, saved, s.render_reply(case, saved)


def stopped(function, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        function(*args)
    return str(stop.value)


def rows_of(reply: str) -> list:
    return [[c.strip() for c in line.strip("|").split("|")] for line in reply.splitlines() if line.startswith("| ") and line[2].isdigit()]


@pytest.mark.parametrize("file_id", FILES)
def test_cp_a_run_passes_the_checks_of_its_test(client, file_id):
    test = the_test(CP, message(file_id))
    case, args, saved, reply = cp_run(client, message(file_id))
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], checks_path(holds[0]["with"]["file_id"])) == []
    after = read(client, case_path(file_id))
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in case.items() if k != "drafts_on_file"}
    assert after["drafts_on_file"]["credentialing_checks"] == case["drafts_on_file"]["credentialing_checks"] + 1


@pytest.mark.parametrize("file_id, count", [("CRD-9301", 11), ("CRD-9302", 10), ("CRD-9303", 10), ("CRD-9304", 10), ("CRD-9305", 10)])
def test_cp_the_table_has_the_rows_tests_yaml_names(client, file_id, count):
    *_, args, saved, reply = cp_run(client, message(file_id))
    assert len(args["rows"]) == count and len(rows_of(reply)) == count
    assert [int(r[0]) for r in rows_of(reply)] == list(range(1, count + 1))
    assert all(len(r) == 6 and r[1] and not r[1].startswith("-") for r in rows_of(reply))
    assert saved["draft"]["rows"] == args["rows"]


def test_cp_each_row_is_the_systems_measure_and_sentence(client):
    case, args, saved, reply = cp_run(client, message("CRD-9301"))
    measures = case["added_by_the_organisation"]["requirement_measures"]
    assert [r["what_the_file_shows"] for r in args["rows"]] == [m["sentence"] for m in measures]
    assert [r["mark"] for r in args["rows"]] == [m["standing"] for m in measures]
    assert args["rows"][0] == {"requirement": "the privileges asked", "rule": "-", "source": "CRD-9301", "mark": "recorded",
                               "what_the_file_shows": "Renewal of gastroscopy (HX-PE420), granted to 31 Dec 2026 in the privileges "
                                                      "register; colonoscopy (HX-PE425), granted to 31 Dec 2026 in the privileges register."}
    assert args["rows"][8]["mark"] == "not a privilege" and args["rows"][8]["rule"] == "CP-6"
    assert args["summary"].splitlines()[0] == ("CRD-9301: PRC-241 Dr Oona Fairlie, consultant, gastroenterology; renewal of "
                                               "gastroscopy (HX-PE420) and colonoscopy (HX-PE425); received 21 Nov 2026; state: open.")


def test_cp_an_item_within_90_days_has_a_summary_line_and_does_not_count(client):
    *_, args, saved, reply = cp_run(client, message("CRD-9303"))
    assert ("Within 90 days, to 28 Feb 2027: resuscitation training, expiring 30 Nov 2026. The mark does not count against "
            "the request.") in args["summary"]
    assert "the medical staffing officer asks the practitioner for the documents to send for the indemnity (CP-2)" in args["summary"]
    assert args["proposal"] == "back to the practitioner, documents to send"
    *_, args, saved, reply = cp_run(client, message("CRD-9302"))
    assert "Within 90 days, to 28 Feb 2027: registration, expiring 13 Feb 2027." in args["summary"]
    assert args["proposal"] == "for the credentials committee, a requirement not met"


def test_cp_two_records_that_disagree_are_both_given_and_neither_is_chosen(client):
    *_, args, saved, reply = cp_run(client, message("CRD-9304"))
    row = [r for r in args["rows"] if r["mark"] == "disagree"]
    assert len(row) == 1 and row[0]["rule"] == "CP-1"
    assert "18 Jun 2027 by the file's copy of the certificate" in row[0]["what_the_file_shows"]
    assert "20 Dec 2026 by the check of the Council's register" in row[0]["what_the_file_shows"]
    assert "the medical staffing officer settles the two records of the registration (CP-1)" in args["summary"]


def test_cp_rules_silent_is_never_met_or_not_met(client):
    *_, args, saved, reply = cp_run(client, message("CRD-9305"))
    assert args["rows"][1]["mark"] == "rules silent" and "Calvara Medical Board" in args["rows"][1]["what_the_file_shows"]
    assert args["rows"][8] == {"requirement": "supervised period", "rule": "CP-7", "source": "the privileges register", "mark": "met",
                               "what_the_file_shows": "A supervised period of 6 months under PRC-206 Dr Liesl Drummond, who holds "
                                                      "gastroscopy (HX-PE420) to 4 Jan 2028 in the privileges register today."}


def test_cp_the_summary_has_at_most_six_lines_and_the_saved_line_last(client):
    for file_id in FILES:
        *_, args, saved, reply = cp_run(client, message(file_id))
        lines = reply.split("\n\n")[0].splitlines()
        assert lines[0] == "Summary" and len(lines) - 1 <= 6 and lines[-1].startswith("Saved: version ")
        assert "Saved:" not in args["summary"]
        assert reply.splitlines()[-1] == "Proposal: " + args["proposal"]


def test_cp_a_decided_file_is_checked_and_its_state_given(client):
    *_, args, saved, reply = cp_run(client, message("CRD-9311"))
    assert "state: decided by the credentials committee." in args["summary"].splitlines()[0]


def test_cp_a_file_the_chair_has_decided_ends_the_run_with_nothing_saved(client):
    for file_id, sent, how in (("CRD-9301", {"decision": "grant", "last_day": "2029-11-30"}, "granted to 30 Nov 2029"),
                               ("CRD-9302", {"decision": "decline", "reason": "Three cases short."}, "declined")):
        r = client.post("/quality/credentialing-files/%s/decision" % file_id, headers=H, json={"decided_by": "STF-9906", **sent})
        assert r.status_code == 200, r.text
        assert stopped(step(CP).checked_read, read(client, case_path(file_id)), file_id) == (
            "%s is decided: %s, by STF-9906 Soren Valcke, chair of the credentials committee, on 30 Nov 2026. Nothing is left to "
            "propose. Nothing was saved." % (file_id, how))


def test_cp_a_file_that_arrives_is_checked_from_the_arrivals_message(client):
    """The arrival's message names the file twice, in its own words and in the message the tests send."""
    made = client.post("/admin/simulate/privileges-request", headers=H).json()
    assert made["message"].count(made["item_id"]) == 2
    case, args, saved, reply = cp_run(client, made["message"])
    assert case["id"] == made["item_id"]
    assert args["proposal"] == "for the credentials committee, every requirement met"


def test_cp_a_file_the_system_does_not_hold_ends_at_the_read(client):
    """Test 7 of tests.yaml: the Tool step's read fails with the system's own words and the run ends before any save."""
    test = the_test(CP, message("CRD-9399"))
    assert step(CP).find_file(message("CRD-9399")) == "CRD-9399"
    answer = client.get(case_path("CRD-9399"), headers=H)
    assert answer.status_code == 404
    assert failures(answer.json()["detail"], test["checks"]) == [], answer.text
    assert "nothing was saved" in answer.json()["detail"]


@pytest.mark.parametrize("sent", [
    "CRD-9301",
    "Check credentialing file CRD-9301.",
    "file_id: CRD-9301",
    "file_id: CRD-9301 CRD-9301",
    "file_id CRD-9301",
    '{"file_id": "CRD-9301"}',
    '{"file_id": "CRD-9301"} CRD-9301',
    "Check credentialing file crd-9301.",
    "Check credentialing file CRD-9301.\nfile_id: CRD-9301",
], ids=["bare", "sentence", "field colon", "field colon twice", "field space", "form JSON", "form JSON and field",
        "lower case", "message and field"])
def test_cp_the_file_is_found_in_every_shape_the_platform_sends(sent):
    assert step(CP).find_file(sent) == "CRD-9301"


@pytest.mark.parametrize("sent, fault", [
    ("Check credentialing files CRD-9301 and CRD-9302.", "it names CRD-9301 and CRD-9302."),
    ("Check the credentialing file.", "The message names no credentialing file."),
    ('{"file_id": ""}', "The message names no credentialing file."),
    ("", "The message names no credentialing file."),
])
def test_cp_a_message_without_one_file_stops_first(sent, fault):
    assert fault in stopped(step(CP).find_file, sent)


def test_cp_another_file_than_the_one_asked_for_stops(client):
    said = stopped(step(CP).checked_read, read(client, case_path("CRD-9301")), "CRD-9302")
    assert "The message names CRD-9302 and the credentialing file that was read is CRD-9301." in said


def test_cp_a_read_that_does_not_agree_with_itself_stops(client):
    s = step(CP)
    case = read(client, case_path("CRD-9301"))

    def changed_read(file_id=None):
        return json.loads(json.dumps(read(client, case_path(file_id)) if file_id else case))

    changed = changed_read()
    changed["added_by_the_organisation"]["proposal_the_rules_give"] = "for the credentials committee, a requirement not met"
    assert "the marks of the rows give the proposal" in stopped(s.checked_read, changed, "CRD-9301")
    changed = changed_read()
    changed["added_by_the_organisation"]["requirement_measures"][1]["standing"] = "valid"
    assert 'has the standing "valid"' in stopped(s.checked_read, changed, "CRD-9301")
    changed = changed_read()
    del changed["added_by_the_organisation"]["requirement_measures"][4]
    assert "the measures are of the rules" in stopped(s.checked_read, changed, "CRD-9301")
    changed = changed_read()
    changed["added_by_the_organisation"]["requirement_measures"][7]["standing"] = "not met"
    assert "the case numbers for HX-PE425 are not met with a difference of 0" in stopped(s.checked_read, changed, "CRD-9301")
    changed = changed_read()
    changed["added_by_the_organisation"]["requirement_measures"][2]["standing"] = "within 90 days"
    assert "the indemnity is within 90 days and its facts make it met" in stopped(s.checked_read, changed, "CRD-9301")
    changed = changed_read()
    changed["added_by_the_organisation"]["requirement_measures"][8]["standing"] = "met"
    assert "each qualification held is not recorded as not a privilege" in stopped(s.checked_read, changed, "CRD-9301")
    changed = changed_read()
    changed["added_by_the_organisation"]["grants_in_the_privileges_register"] = []
    assert "does not give what the privileges register shows for HX-PE420" in stopped(s.checked_read, changed, "CRD-9301")
    changed = changed_read()
    del changed["added_by_the_organisation"]["within_90_days"]
    assert "lacks within_90_days" in stopped(s.checked_read, changed, "CRD-9301")
    changed = changed_read("CRD-9303")
    changed["added_by_the_organisation"]["within_90_days"] = []
    assert "the items within 90 days are none" in stopped(s.checked_read, changed, "CRD-9303")
    changed = changed_read("CRD-9302")
    changed["added_by_the_organisation"]["supervisor_grants"] = []
    assert "the supervised period is met and the supervisor does not hold" in stopped(s.checked_read, changed, "CRD-9302")
    changed = changed_read("CRD-9302")
    changed["added_by_the_organisation"]["requirement_measures"][-1]["standing"] = "does not apply"
    assert "the references is does not apply for a first request" in stopped(s.checked_read, changed, "CRD-9302")
    changed = changed_read("CRD-9304")
    changed["added_by_the_organisation"]["requirement_measures"][1]["sentence"] = "Two expiry dates; the file's copy is right."
    assert "without both records standing and neither chosen" in stopped(s.checked_read, changed, "CRD-9304")


def test_cp_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(CP)
    case, args, saved, _ = cp_run(client, message("CRD-9301"))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the credentials committee, a requirement not met"
    assert "does not hold the check that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the check of CRD-9301 was saved" in stopped(s.render_reply, case, {"applied": False, "message": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("sent", [message("CRD-9302"), message("CRD-9304"), '{"file_id": "CRD-9305"} CRD-9305'])
def test_cp_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, sent):
    s = step(CP)
    files = code_files_of(CP)
    found = run(pasted(files["1"], sent, {}, as_json))
    assert found == s.find_file(sent)
    case = read(client, case_path(found))
    args = json.loads(run(pasted(files["2"], sent, {"get_credentialing_check": case, "find_the_file": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, checks_path(args["file_id"]), args, "file_id")
    reply = run(pasted(files["3"], sent, {"get_credentialing_check": case, "save_credentialing_check": saved}, as_json))
    assert reply == s.render_reply(case, saved)
