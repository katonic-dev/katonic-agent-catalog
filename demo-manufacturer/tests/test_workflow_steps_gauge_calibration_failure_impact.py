"""The workflow of Gauge Calibration Failure Impact: its code steps, held to this company at company date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the QMS's read
of the calibration with its check gives every row with its standing and sentence, and code writes the check.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

AGENT = "gauge-calibration-failure-impact"
if AGENT not in FORMS:
    pytest.skip("the workflow folder of Gauge Calibration Failure Impact is not next to this copy of the company", allow_module_level=True)

CASES = ('GCR-7401', 'GCR-7402', 'GCR-7403', 'GCR-7404', 'GCR-7405', 'GCR-7406',)


def message(value: str) -> str:
    return "Trace the impact of calibration %s." % value


def case_path(value: str) -> str:
    return "/qms/calibrations/%s/check" % value


def drafts_path(value: str) -> str:
    return "/qms/calibrations/%s/gauge-impacts" % value


def one_run(client, sent: str):
    """One run of the workflow on this company: steps 2 to 6 of workflow/README.md."""
    s = step(AGENT)
    asked = s.find_calibration(sent)
    case = s.checked_read(read(client, case_path(asked)), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, drafts_path(args["calibration_id"]), args, "calibration_id")
    return case, args, saved, s.render_reply(case, saved)


def stopped(function, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        function(*args)
    return str(stop.value)


def rows_of(reply: str) -> list:
    return [[c.strip() for c in line.strip("|").split("|")] for line in reply.splitlines() if line.startswith("| ") and line[2].isdigit()]


@pytest.mark.parametrize("value", CASES)
def test_a_run_passes_the_checks_of_its_test(client, value):
    test = the_test(AGENT, message(value))
    case, args, saved, reply = one_run(client, message(value))
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], drafts_path(holds[0]["with"]["calibration_id"])) == []
    after = read(client, case_path(value))
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in case.items() if k != "drafts_on_file"}
    assert sum(after["drafts_on_file"].values()) == sum(case["drafts_on_file"].values()) + 1


@pytest.mark.parametrize("value, count", [("GCR-7401", 7), ("GCR-7402", 4), ("GCR-7403", 3), ("GCR-7404", 2), ("GCR-7405", 4), ("GCR-7406", 4)])
def test_the_table_has_one_row_for_each_row_of_the_read(client, value, count):
    case, args, saved, reply = one_run(client, message(value))
    assert len(args["rows"]) == count and len(rows_of(reply)) == count
    assert [int(r[0]) for r in rows_of(reply)] == list(range(1, count + 1))
    assert all(len(r) == 6 and r[1] and not r[2].startswith("-") for r in rows_of(reply))
    assert [r["what_the_records_show"] for r in args["rows"]] == [x["sentence"] for x in case["added_by_the_company"]["check_rows"]]
    assert saved["draft"]["rows"] == args["rows"]


def test_the_summary_has_four_lines_and_the_saved_line_last(client):
    for value in CASES:
        case, args, saved, reply = one_run(client, message(value))
        lines = reply.split("\n\n")[0].splitlines()
        assert lines[0] == "Summary" and len(lines) == 5 and lines[-1].startswith("Saved: version ")
        assert lines[1] == case["added_by_the_company"]["headline"] and lines[3] == case["added_by_the_company"]["decides"]
        assert "Saved:" not in args["summary"] and reply.splitlines()[-1] == "Proposal: " + args["proposal"]


def test_a_value_the_system_does_not_hold_ends_at_the_read(client):
    test = the_test(AGENT, message("GCR-7499"))
    assert step(AGENT).find_calibration(message("GCR-7499")) == "GCR-7499"
    answer = client.get(case_path("GCR-7499"), headers=H)
    assert answer.status_code == 404
    assert failures(answer.json()["detail"], test["checks"]) == [], answer.text
    assert "nothing was saved" in answer.json()["detail"]


@pytest.mark.parametrize("sent", ["GCR-7401", "Trace the impact of calibration GCR-7401.", "calibration_id: GCR-7401", "calibration_id: GCR-7401 GCR-7401", "calibration_id GCR-7401", "{\"calibration_id\": \"GCR-7401\"}", "{\"calibration_id\": \"GCR-7401\"} GCR-7401", "Trace the impact of calibration GCR-7401.\ncalibration_id: GCR-7401"])
def test_the_value_is_found_in_every_shape_the_platform_sends(sent):
    assert step(AGENT).find_calibration(sent) == "GCR-7401"


@pytest.mark.parametrize("sent, fault", [
    ("Trace the impact of calibration GCR-7401 and GCR-7402.", "it names GCR-7401 and GCR-7402."),
    ("Trace the impact of the failed calibration.", "The message names no"),
    ("{\"calibration_id\": \"\"}", "The message names no"),
    ("", "The message names no"),
])
def test_a_message_without_one_value_stops_first(sent, fault):
    assert fault in stopped(step(AGENT).find_calibration, sent)


def test_another_record_than_the_one_asked_for_stops(client):
    said = stopped(step(AGENT).checked_read, read(client, case_path("GCR-7401")), "GCR-7402")
    assert "The message names GCR-7402 and the calibration that was read is GCR-7401." in said


def test_a_read_that_does_not_agree_with_itself_stops(client):
    s = step(AGENT)

    def changed_read(value="GCR-7401"):
        return json.loads(json.dumps(read(client, case_path(value))))

    def rows(case):
        return case["added_by_the_company"]["check_rows"]

    def restand(case, n, standing):
        rows(case)[n]["standing"] = standing
        case["added_by_the_company"]["standing_by_row"][rows(case)[n]["item"]] = standing

    changed = changed_read()
    rows(changed)[0]["standing"] = "approved"
    assert 'has the standing "approved"' in stopped(s.checked_read, changed, "GCR-7401")
    changed = changed_read()
    del rows(changed)[0]
    assert "the standing of each row is not the standing the read gives by row" in stopped(s.checked_read, changed, "GCR-7401")
    changed = changed_read()
    del changed["added_by_the_company"]["headline"]
    assert "lacks headline" in stopped(s.checked_read, changed, "GCR-7401")
    changed = changed_read()
    rows(changed)[0]["rule"] = "XX-9"
    assert "turns on XX-9" in stopped(s.checked_read, changed, "GCR-7401")
    changed = changed_read()
    changed["added_by_the_company"]["proposal_the_rules_give"] = "for the quality engineer, cannot tell: records missing"
    assert "the marks of the rows give the proposal" in stopped(s.checked_read, changed, "GCR-7401")
    changed = changed_read("GCR-7401")
    restand(changed, [r["item"] for r in rows(changed)].index("lot LOT-7411"), "in stock")
    assert "the lot LOT-7411 is in stock and its facts give shipped" in stopped(s.checked_read, changed, "GCR-7401")
    changed = changed_read("GCR-7405")
    restand(changed, [r["item"] for r in rows(changed)].index("lot LOT-7451"), "shipped")
    assert "the lot LOT-7451 is shipped and its facts give partly shipped" in stopped(s.checked_read, changed, "GCR-7405")
    changed = changed_read("GCR-7401")
    restand(changed, [r["item"] for r in rows(changed)].index("inspection INS-7413"), "passed")
    assert "the inspection INS-7413 is passed and its facts give rejected" in stopped(s.checked_read, changed, "GCR-7401")
    changed = changed_read("GCR-7404")
    restand(changed, [r["item"] for r in rows(changed)].index("last good calibration"), "recorded")
    assert "the last good calibration is recorded and its facts give cannot tell" in stopped(s.checked_read, changed, "GCR-7404")


def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(AGENT)
    case, args, saved, _ = one_run(client, message("GCR-7401"))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the quality engineer, cannot tell: records missing"
    assert "does not hold the check that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the check of GCR-7401 was saved" in stopped(s.render_reply, case, {"applied": False, "message": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("sent", ["Trace the impact of calibration GCR-7402.", "Trace the impact of calibration GCR-7403.", "{\"calibration_id\": \"GCR-7406\"} GCR-7406"])
def test_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, sent):
    s = step(AGENT)
    files = code_files_of(AGENT)
    found = run(pasted(files["1"], sent, {}, as_json))
    assert found == s.find_calibration(sent)
    case = read(client, case_path(found))
    args = json.loads(run(pasted(files["2"], sent, {"get_gauge_impact": case, "find_the_calibration": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, drafts_path(args["calibration_id"]), args, "calibration_id")
    reply = run(pasted(files["3"], sent, {"get_gauge_impact": case, "save_gauge_impact": saved}, as_json))
    assert reply == s.render_reply(case, saved)


def test_a_record_that_arrives_is_checked_from_the_arrivals_message(client):
    for _ in range(2):
        made = client.post("/admin/simulate/gauge-calibration-failed", headers=H).json()
        assert made["item_id"] in made["message"]
        case, args, saved, reply = one_run(client, made["message"])
        assert case["id"] == made["item_id"] and reply.splitlines()[-1].startswith("Proposal: ")
