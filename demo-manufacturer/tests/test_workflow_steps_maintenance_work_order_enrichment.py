"""The workflow of Maintenance Work Order Enrichment: its code steps, held to this company at company date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the CMMS's read
of the maintenance work order with its check gives every row with its standing and sentence, and code writes the check.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

AGENT = "maintenance-work-order-enrichment"
if AGENT not in FORMS:
    pytest.skip("the workflow folder of Maintenance Work Order Enrichment is not next to this copy of the company", allow_module_level=True)

CASES = ('MWO-5101', 'MWO-5102', 'MWO-5103', 'MWO-5104', 'MWO-5105')


def message(value: str) -> str:
    return 'Prepare the job pack for maintenance work order %s.' % value


def case_path(value: str) -> str:
    return "/cmms/work-orders/%s/check" % value


def drafts_path(value: str) -> str:
    return "/cmms/work-orders/%s/job-packs" % value


def one_run(client, sent: str):
    """One run of the workflow on this company: steps 2 to 6 of workflow/README.md."""
    s = step(AGENT)
    asked = s.find_work_order(sent)
    case = s.checked_read(read(client, case_path(asked)), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, drafts_path(args["work_order_id"]), args, "work_order_id")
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
    assert holds and record_holds(client, holds[0], drafts_path(holds[0]["with"]["work_order_id"])) == []
    after = read(client, case_path(value))
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in case.items() if k != "drafts_on_file"}
    assert sum(after["drafts_on_file"].values()) == sum(case["drafts_on_file"].values()) + 1


@pytest.mark.parametrize("value, count", [("MWO-5101", 5), ("MWO-5102", 5), ("MWO-5103", 6), ("MWO-5104", 5), ("MWO-5105", 5)])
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
    test = the_test(AGENT, message("MWO-5199"))
    assert step(AGENT).find_work_order(message("MWO-5199")) == "MWO-5199"
    answer = client.get(case_path("MWO-5199"), headers=H)
    assert answer.status_code == 404
    assert failures(answer.json()["detail"], test["checks"]) == [], answer.text
    assert "nothing was saved" in answer.json()["detail"]


@pytest.mark.parametrize("sent", ['MWO-5101', 'Prepare the job pack for maintenance work order MWO-5101.', 'work_order_id: MWO-5101', 'work_order_id: MWO-5101 MWO-5101', 'work_order_id MWO-5101', '{"work_order_id": "MWO-5101"}', '{"work_order_id": "MWO-5101"} MWO-5101', 'Prepare the job pack for maintenance work order MWO-5101.\nwork_order_id: MWO-5101'])
def test_the_value_is_found_in_every_shape_the_platform_sends(sent):
    assert step(AGENT).find_work_order(sent) == "MWO-5101"


@pytest.mark.parametrize("sent, fault", [
    ('Prepare the job pack for maintenance work order MWO-5101 and MWO-5102.', "it names MWO-5101 and MWO-5102."),
    ("Prepare the job pack for the maintenance work order.", "The message names no"),
    ('{"work_order_id": ""}', "The message names no"),
    ("", "The message names no"),
])
def test_a_message_without_one_value_stops_first(sent, fault):
    assert fault in stopped(step(AGENT).find_work_order, sent)


def test_another_record_than_the_one_asked_for_stops(client):
    said = stopped(step(AGENT).checked_read, read(client, case_path("MWO-5101")), "MWO-5102")
    assert "The message names MWO-5102 and the maintenance work order that was read is MWO-5101." in said


def test_a_read_that_does_not_agree_with_itself_stops(client):
    s = step(AGENT)

    def changed_read(value="MWO-5101"):
        return json.loads(json.dumps(read(client, case_path(value))))

    def rows(case):
        return case["added_by_the_company"]["check_rows"]

    def restand(case, n, standing):
        rows(case)[n]["standing"] = standing
        case["added_by_the_company"]["standing_by_row"][rows(case)[n]["item"]] = standing

    changed = changed_read()
    rows(changed)[0]["standing"] = "approved"
    assert 'has the standing "approved"' in stopped(s.checked_read, changed, "MWO-5101")
    changed = changed_read()
    del rows(changed)[0]
    assert "the standing of each row is not the standing the read gives by row" in stopped(s.checked_read, changed, "MWO-5101")
    changed = changed_read()
    del changed["added_by_the_company"]["headline"]
    assert "lacks headline" in stopped(s.checked_read, changed, "MWO-5101")
    changed = changed_read()
    rows(changed)[0]["rule"] = "XX-9"
    assert "turns on XX-9" in stopped(s.checked_read, changed, "MWO-5101")
    changed = changed_read()
    changed["added_by_the_company"]["proposal_the_rules_give"] = 'for the maintenance planner, not ready to schedule'
    assert "the marks of the rows give the proposal" in stopped(s.checked_read, changed, "MWO-5101")
    changed = changed_read("MWO-5102")
    restand(changed, [r["item"] for r in rows(changed)].index("part SPR-5203"), "in stock")
    assert "the part SPR-5203 is in stock and its facts give short" in stopped(s.checked_read, changed, "MWO-5102")
    changed = changed_read("MWO-5103")
    restand(changed, [r["item"] for r in rows(changed)].index("permit hot work permit"), "issued")
    assert "the permit hot work permit is issued and its facts give not issued" in stopped(s.checked_read, changed, "MWO-5103")
    changed = changed_read("MWO-5104")
    restand(changed, 1, "no repeat")
    assert "the history is no repeat and its facts give repeat" in stopped(s.checked_read, changed, "MWO-5104")
    changed = changed_read("MWO-5105")
    restand(changed, len(rows(changed)) - 1, "recorded")
    assert "the isolation is recorded and its facts give cannot tell" in stopped(s.checked_read, changed, "MWO-5105")


def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(AGENT)
    case, args, saved, _ = one_run(client, message("MWO-5101"))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = 'for the maintenance planner, not ready to schedule'
    assert "does not hold the check that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the check of MWO-5101 was saved" in stopped(s.render_reply, case, {"applied": False, "message": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("sent", [message("MWO-5102"), message("MWO-5105"), '{"work_order_id": "MWO-5103"} MWO-5103'])
def test_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, sent):
    s = step(AGENT)
    files = code_files_of(AGENT)
    found = run(pasted(files["1"], sent, {}, as_json))
    assert found == s.find_work_order(sent)
    case = read(client, case_path(found))
    args = json.loads(run(pasted(files["2"], sent, {"get_job_pack": case, "find_the_work_order": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, drafts_path(args["work_order_id"]), args, "work_order_id")
    reply = run(pasted(files["3"], sent, {"get_job_pack": case, "save_job_pack": saved}, as_json))
    assert reply == s.render_reply(case, saved)


def test_a_record_that_arrives_is_checked_from_the_arrivals_message(client):
    for _ in range(2):
        made = client.post("/admin/simulate/maintenance-work-order-raised", headers=H).json()
        assert made["item_id"] in made["message"]
        case, args, saved, reply = one_run(client, made["message"])
        assert case["id"] == made["item_id"] and reply.splitlines()[-1].startswith("Proposal: ")
