"""The workflow of Late Production Order List: its code steps, held to this company at company date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the ERP's read
of the planning group with its check gives every row with its standing and sentence, and code writes the check.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

AGENT = "late-production-order-list"
if AGENT not in FORMS:
    pytest.skip("the workflow folder of Late Production Order List is not next to this copy of the company", allow_module_level=True)

CASES = ('PLG-6101', 'PLG-6102', 'PLG-6103', 'PLG-6104', 'PLG-6105',)


def message(value: str) -> str:
    return "List the late production orders of planning group %s." % value


def case_path(value: str) -> str:
    return "/erp/planning-groups/%s/late/check" % value


def drafts_path(value: str) -> str:
    return "/erp/planning-groups/%s/late/late-order-lists" % value


def one_run(client, sent: str):
    """One run of the workflow on this company: steps 2 to 6 of workflow/README.md."""
    s = step(AGENT)
    asked = s.find_group(sent)
    case = s.checked_read(read(client, case_path(asked)), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, drafts_path(args["group_id"]), args, "group_id")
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
    assert holds and record_holds(client, holds[0], drafts_path(holds[0]["with"]["group_id"])) == []
    after = read(client, case_path(value))
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in case.items() if k != "drafts_on_file"}
    assert sum(after["drafts_on_file"].values()) == sum(case["drafts_on_file"].values()) + 1


@pytest.mark.parametrize("value, count", [("PLG-6101", 2), ("PLG-6102", 1), ("PLG-6103", 2), ("PLG-6104", 1), ("PLG-6105", 1)])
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
    test = the_test(AGENT, message("PLG-6199"))
    assert step(AGENT).find_group(message("PLG-6199")) == "PLG-6199"
    answer = client.get(case_path("PLG-6199"), headers=H)
    assert answer.status_code == 404
    assert failures(answer.json()["detail"], test["checks"]) == [], answer.text
    assert "nothing was saved" in answer.json()["detail"]


@pytest.mark.parametrize("sent", ["PLG-6101", "List the late production orders of planning group PLG-6101.", "group_id: PLG-6101", "group_id: PLG-6101 PLG-6101", "group_id PLG-6101", "{\"group_id\": \"PLG-6101\"}", "{\"group_id\": \"PLG-6101\"} PLG-6101", "List the late production orders of planning group PLG-6101.\ngroup_id: PLG-6101"])
def test_the_value_is_found_in_every_shape_the_platform_sends(sent):
    assert step(AGENT).find_group(sent) == "PLG-6101"


@pytest.mark.parametrize("sent, fault", [
    ("List the late production orders of planning group PLG-6101 and PLG-6102.", "it names PLG-6101 and PLG-6102."),
    ("List the late production orders.", "The message names no"),
    ("{\"group_id\": \"\"}", "The message names no"),
    ("", "The message names no"),
])
def test_a_message_without_one_value_stops_first(sent, fault):
    assert fault in stopped(step(AGENT).find_group, sent)


def test_another_record_than_the_one_asked_for_stops(client):
    said = stopped(step(AGENT).checked_read, read(client, case_path("PLG-6101")), "PLG-6102")
    assert "The message names PLG-6102 and the planning group that was read is PLG-6101." in said


def test_a_read_that_does_not_agree_with_itself_stops(client):
    s = step(AGENT)

    def changed_read(value="PLG-6101"):
        return json.loads(json.dumps(read(client, case_path(value))))

    def rows(case):
        return case["added_by_the_company"]["check_rows"]

    def restand(case, n, standing):
        rows(case)[n]["standing"] = standing
        case["added_by_the_company"]["standing_by_row"][rows(case)[n]["item"]] = standing

    changed = changed_read()
    rows(changed)[0]["standing"] = "approved"
    assert 'has the standing "approved"' in stopped(s.checked_read, changed, "PLG-6101")
    changed = changed_read()
    del rows(changed)[0]
    assert "the standing of each row is not the standing the read gives by row" in stopped(s.checked_read, changed, "PLG-6101")
    changed = changed_read()
    del changed["added_by_the_company"]["headline"]
    assert "lacks headline" in stopped(s.checked_read, changed, "PLG-6101")
    changed = changed_read()
    rows(changed)[0]["rule"] = "XX-9"
    assert "turns on XX-9" in stopped(s.checked_read, changed, "PLG-6101")
    changed = changed_read()
    changed["added_by_the_company"]["proposal_the_rules_give"] = "for the production planner, cannot tell: records missing"
    assert "the marks of the rows give the proposal" in stopped(s.checked_read, changed, "PLG-6101")
    changed = changed_read("PLG-6101")
    restand(changed, [r["item"] for r in rows(changed)].index("order PRO-7211"), "on time")
    assert "the order PRO-7211 is on time and its facts give late" in stopped(s.checked_read, changed, "PLG-6101")
    changed = changed_read("PLG-6102")
    restand(changed, [r["item"] for r in rows(changed)].index("order PRO-7213"), "on time")
    assert "the order PRO-7213 is on time and its facts give likely late" in stopped(s.checked_read, changed, "PLG-6102")
    changed = changed_read("PLG-6103")
    restand(changed, [r["item"] for r in rows(changed)].index("order PRO-7216"), "likely late")
    assert "the order PRO-7216 is likely late and its facts give on time" in stopped(s.checked_read, changed, "PLG-6103")
    changed = changed_read("PLG-6104")
    restand(changed, [r["item"] for r in rows(changed)].index("order PRO-7217"), "on time")
    assert "the order PRO-7217 is on time and its facts give cannot tell" in stopped(s.checked_read, changed, "PLG-6104")


def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(AGENT)
    case, args, saved, _ = one_run(client, message("PLG-6101"))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the production planner, cannot tell: records missing"
    assert "does not hold the check that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the check of PLG-6101 was saved" in stopped(s.render_reply, case, {"applied": False, "message": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("sent", ["List the late production orders of planning group PLG-6102.", "List the late production orders of planning group PLG-6103.", "{\"group_id\": \"PLG-6105\"} PLG-6105"])
def test_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, sent):
    s = step(AGENT)
    files = code_files_of(AGENT)
    found = run(pasted(files["1"], sent, {}, as_json))
    assert found == s.find_group(sent)
    case = read(client, case_path(found))
    args = json.loads(run(pasted(files["2"], sent, {"get_late_order_list": case, "find_the_group": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, drafts_path(args["group_id"]), args, "group_id")
    reply = run(pasted(files["3"], sent, {"get_late_order_list": case, "save_late_order_list": saved}, as_json))
    assert reply == s.render_reply(case, saved)
