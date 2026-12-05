"""The workflow of Inspection Readiness Check: its code steps, held to this company at company date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the QMS's read
of the inspection lot with its check gives every row with its standing and sentence, and code writes the check.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

AGENT = "inspection-readiness-check"
if AGENT not in FORMS:
    pytest.skip("the workflow folder of Inspection Readiness Check is not next to this copy of the company", allow_module_level=True)

CASES = ('ILT-7601', 'ILT-7602', 'ILT-7603', 'ILT-7604', 'ILT-7605', 'ILT-7606',)


def message(value: str) -> str:
    return "Check whether inspection lot %s is ready." % value


def case_path(value: str) -> str:
    return "/qms/inspection-lots/%s/check" % value


def drafts_path(value: str) -> str:
    return "/qms/inspection-lots/%s/readiness-checks" % value


def one_run(client, sent: str):
    """One run of the workflow on this company: steps 2 to 6 of workflow/README.md."""
    s = step(AGENT)
    asked = s.find_inspection_lot(sent)
    case = s.checked_read(read(client, case_path(asked)), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, drafts_path(args["inspection_lot_id"]), args, "inspection_lot_id")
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
    assert holds and record_holds(client, holds[0], drafts_path(holds[0]["with"]["inspection_lot_id"])) == []
    after = read(client, case_path(value))
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in case.items() if k != "drafts_on_file"}
    assert sum(after["drafts_on_file"].values()) == sum(case["drafts_on_file"].values()) + 1


@pytest.mark.parametrize("value, count", [("ILT-7601", 6), ("ILT-7602", 6), ("ILT-7603", 4), ("ILT-7604", 4), ("ILT-7605", 2), ("ILT-7606", 4)])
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
    test = the_test(AGENT, message("ILT-7699"))
    assert step(AGENT).find_inspection_lot(message("ILT-7699")) == "ILT-7699"
    answer = client.get(case_path("ILT-7699"), headers=H)
    assert answer.status_code == 404
    assert failures(answer.json()["detail"], test["checks"]) == [], answer.text
    assert "nothing was saved" in answer.json()["detail"]


@pytest.mark.parametrize("sent", ["ILT-7601", "Check whether inspection lot ILT-7601 is ready.", "inspection_lot_id: ILT-7601", "inspection_lot_id: ILT-7601 ILT-7601", "inspection_lot_id ILT-7601", "{\"inspection_lot_id\": \"ILT-7601\"}", "{\"inspection_lot_id\": \"ILT-7601\"} ILT-7601", "Check whether inspection lot ILT-7601 is ready.\ninspection_lot_id: ILT-7601"])
def test_the_value_is_found_in_every_shape_the_platform_sends(sent):
    assert step(AGENT).find_inspection_lot(sent) == "ILT-7601"


@pytest.mark.parametrize("sent, fault", [
    ("Check whether inspection lot ILT-7601 and ILT-7602 is ready.", "it names ILT-7601 and ILT-7602."),
    ("Check whether the new inspection lot is ready.", "The message names no"),
    ("{\"inspection_lot_id\": \"\"}", "The message names no"),
    ("", "The message names no"),
])
def test_a_message_without_one_value_stops_first(sent, fault):
    assert fault in stopped(step(AGENT).find_inspection_lot, sent)


def test_another_record_than_the_one_asked_for_stops(client):
    said = stopped(step(AGENT).checked_read, read(client, case_path("ILT-7601")), "ILT-7602")
    assert "The message names ILT-7602 and the inspection lot that was read is ILT-7601." in said


def test_a_read_that_does_not_agree_with_itself_stops(client):
    s = step(AGENT)

    def changed_read(value="ILT-7601"):
        return json.loads(json.dumps(read(client, case_path(value))))

    def rows(case):
        return case["added_by_the_company"]["check_rows"]

    def restand(case, n, standing):
        rows(case)[n]["standing"] = standing
        case["added_by_the_company"]["standing_by_row"][rows(case)[n]["item"]] = standing

    changed = changed_read()
    rows(changed)[0]["standing"] = "approved"
    assert 'has the standing "approved"' in stopped(s.checked_read, changed, "ILT-7601")
    changed = changed_read()
    del rows(changed)[0]
    assert "the standing of each row is not the standing the read gives by row" in stopped(s.checked_read, changed, "ILT-7601")
    changed = changed_read()
    del changed["added_by_the_company"]["headline"]
    assert "lacks headline" in stopped(s.checked_read, changed, "ILT-7601")
    changed = changed_read()
    rows(changed)[0]["rule"] = "XX-9"
    assert "turns on XX-9" in stopped(s.checked_read, changed, "ILT-7601")
    changed = changed_read()
    changed["added_by_the_company"]["proposal_the_rules_give"] = "for the quality engineer, not ready: items to clear before the inspection"
    assert "the marks of the rows give the proposal" in stopped(s.checked_read, changed, "ILT-7601")
    changed = changed_read("ILT-7602")
    restand(changed, [r["item"] for r in rows(changed)].index("gauge GAU-324"), "ready")
    assert "the gauge GAU-324 is ready and its facts give not ready" in stopped(s.checked_read, changed, "ILT-7602")
    changed = changed_read("ILT-7602")
    restand(changed, [r["item"] for r in rows(changed)].index("gauge GAU-323"), "not ready")
    assert "the gauge GAU-323 is not ready and its facts give ready" in stopped(s.checked_read, changed, "ILT-7602")
    changed = changed_read("ILT-7603")
    restand(changed, [r["item"] for r in rows(changed)].index("specification SPC-8215"), "ready")
    assert "the specification SPC-8215 is ready and its facts give not ready" in stopped(s.checked_read, changed, "ILT-7603")
    changed = changed_read("ILT-7604")
    restand(changed, [r["item"] for r in rows(changed)].index("inspector"), "ready")
    assert "the inspector is ready and its facts give not ready" in stopped(s.checked_read, changed, "ILT-7604")


def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(AGENT)
    case, args, saved, _ = one_run(client, message("ILT-7601"))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the quality engineer, not ready: items to clear before the inspection"
    assert "does not hold the check that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the check of ILT-7601 was saved" in stopped(s.render_reply, case, {"applied": False, "message": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("sent", ["Check whether inspection lot ILT-7602 is ready.", "Check whether inspection lot ILT-7603 is ready.", "{\"inspection_lot_id\": \"ILT-7606\"} ILT-7606"])
def test_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, sent):
    s = step(AGENT)
    files = code_files_of(AGENT)
    found = run(pasted(files["1"], sent, {}, as_json))
    assert found == s.find_inspection_lot(sent)
    case = read(client, case_path(found))
    args = json.loads(run(pasted(files["2"], sent, {"get_inspection_readiness": case, "find_the_lot": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, drafts_path(args["inspection_lot_id"]), args, "inspection_lot_id")
    reply = run(pasted(files["3"], sent, {"get_inspection_readiness": case, "save_inspection_readiness": saved}, as_json))
    assert reply == s.render_reply(case, saved)


def test_a_record_that_arrives_is_checked_from_the_arrivals_message(client):
    for _ in range(2):
        made = client.post("/admin/simulate/inspection-lot-created", headers=H).json()
        assert made["item_id"] in made["message"]
        case, args, saved, reply = one_run(client, made["message"])
        assert case["id"] == made["item_id"] and reply.splitlines()[-1].startswith("Proposal: ")
