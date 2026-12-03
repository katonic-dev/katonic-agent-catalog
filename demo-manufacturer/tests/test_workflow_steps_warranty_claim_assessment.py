"""The workflow of Warranty Claim Assessment: its code steps, held to this company at company date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the QMS's read
of the warranty claim with its check gives every row with its standing and sentence, and code writes the check.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

AGENT = "warranty-claim-assessment"
if AGENT not in FORMS:
    pytest.skip("the workflow folder of Warranty Claim Assessment is not next to this copy of the company", allow_module_level=True)

CASES = ('WCL-9101', 'WCL-9102', 'WCL-9103', 'WCL-9104', 'WCL-9105')


def message(value: str) -> str:
    return 'Assess warranty claim %s.' % value


def case_path(value: str) -> str:
    return "/qms/warranty-claims/%s/check" % value


def drafts_path(value: str) -> str:
    return "/qms/warranty-claims/%s/assessments" % value


def one_run(client, sent: str):
    """One run of the workflow on this company: steps 2 to 6 of workflow/README.md."""
    s = step(AGENT)
    asked = s.find_claim(sent)
    case = s.checked_read(read(client, case_path(asked)), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, drafts_path(args["claim_id"]), args, "claim_id")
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
    assert holds and record_holds(client, holds[0], drafts_path(holds[0]["with"]["claim_id"])) == []
    after = read(client, case_path(value))
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in case.items() if k != "drafts_on_file"}
    assert sum(after["drafts_on_file"].values()) == sum(case["drafts_on_file"].values()) + 1


@pytest.mark.parametrize("value, count", [("WCL-9101", 4), ("WCL-9102", 4), ("WCL-9103", 4), ("WCL-9104", 4), ("WCL-9105", 4)])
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
    test = the_test(AGENT, message("WCL-9199"))
    assert step(AGENT).find_claim(message("WCL-9199")) == "WCL-9199"
    answer = client.get(case_path("WCL-9199"), headers=H)
    assert answer.status_code == 404
    assert failures(answer.json()["detail"], test["checks"]) == [], answer.text
    assert "nothing was saved" in answer.json()["detail"]


@pytest.mark.parametrize("sent", ['WCL-9101', 'Assess warranty claim WCL-9101.', 'claim_id: WCL-9101', 'claim_id: WCL-9101 WCL-9101', 'claim_id WCL-9101', '{"claim_id": "WCL-9101"}', '{"claim_id": "WCL-9101"} WCL-9101', 'Assess warranty claim WCL-9101.\nclaim_id: WCL-9101'])
def test_the_value_is_found_in_every_shape_the_platform_sends(sent):
    assert step(AGENT).find_claim(sent) == "WCL-9101"


@pytest.mark.parametrize("sent, fault", [
    ('Assess warranty claim WCL-9101 and WCL-9102.', "it names WCL-9101 and WCL-9102."),
    ("Assess the warranty claim.", "The message names no"),
    ('{"claim_id": ""}', "The message names no"),
    ("", "The message names no"),
])
def test_a_message_without_one_value_stops_first(sent, fault):
    assert fault in stopped(step(AGENT).find_claim, sent)


def test_another_record_than_the_one_asked_for_stops(client):
    said = stopped(step(AGENT).checked_read, read(client, case_path("WCL-9101")), "WCL-9102")
    assert "The message names WCL-9102 and the warranty claim that was read is WCL-9101." in said


def test_a_read_that_does_not_agree_with_itself_stops(client):
    s = step(AGENT)

    def changed_read(value="WCL-9101"):
        return json.loads(json.dumps(read(client, case_path(value))))

    def rows(case):
        return case["added_by_the_company"]["check_rows"]

    def restand(case, n, standing):
        rows(case)[n]["standing"] = standing
        case["added_by_the_company"]["standing_by_row"][rows(case)[n]["item"]] = standing

    changed = changed_read()
    rows(changed)[0]["standing"] = "approved"
    assert 'has the standing "approved"' in stopped(s.checked_read, changed, "WCL-9101")
    changed = changed_read()
    del rows(changed)[0]
    assert "the standing of each row is not the standing the read gives by row" in stopped(s.checked_read, changed, "WCL-9101")
    changed = changed_read()
    del changed["added_by_the_company"]["headline"]
    assert "lacks headline" in stopped(s.checked_read, changed, "WCL-9101")
    changed = changed_read()
    rows(changed)[0]["rule"] = "XX-9"
    assert "turns on XX-9" in stopped(s.checked_read, changed, "WCL-9101")
    changed = changed_read()
    changed["added_by_the_company"]["proposal_the_rules_give"] = 'for the warranty administrator, out of warranty'
    assert "the marks of the rows give the proposal" in stopped(s.checked_read, changed, "WCL-9101")
    changed = changed_read("WCL-9102")
    restand(changed, 0, "in warranty")
    assert "the warranty is in warranty and its facts give out of warranty" in stopped(s.checked_read, changed, "WCL-9102")
    changed = changed_read("WCL-9101")
    restand(changed, 1, "late")
    assert "the claim is late and its facts give in time" in stopped(s.checked_read, changed, "WCL-9101")
    changed = changed_read("WCL-9104")
    restand(changed, 3, "none")
    assert "the non-conformances is none and its facts give linked" in stopped(s.checked_read, changed, "WCL-9104")
    changed = changed_read("WCL-9105")
    restand(changed, 2, "recorded")
    assert "the commissioning is recorded and its facts give cannot tell" in stopped(s.checked_read, changed, "WCL-9105")


def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(AGENT)
    case, args, saved, _ = one_run(client, message("WCL-9101"))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = 'for the warranty administrator, out of warranty'
    assert "does not hold the check that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the check of WCL-9101 was saved" in stopped(s.render_reply, case, {"applied": False, "message": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("sent", [message("WCL-9102"), message("WCL-9105"), '{"claim_id": "WCL-9103"} WCL-9103'])
def test_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, sent):
    s = step(AGENT)
    files = code_files_of(AGENT)
    found = run(pasted(files["1"], sent, {}, as_json))
    assert found == s.find_claim(sent)
    case = read(client, case_path(found))
    args = json.loads(run(pasted(files["2"], sent, {"get_warranty_assessment": case, "find_the_claim": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, drafts_path(args["claim_id"]), args, "claim_id")
    reply = run(pasted(files["3"], sent, {"get_warranty_assessment": case, "save_warranty_assessment": saved}, as_json))
    assert reply == s.render_reply(case, saved)


def test_a_record_that_arrives_is_checked_from_the_arrivals_message(client):
    for _ in range(2):
        made = client.post("/admin/simulate/warranty-claim-received", headers=H).json()
        assert made["item_id"] in made["message"]
        case, args, saved, reply = one_run(client, made["message"])
        assert case["id"] == made["item_id"] and reply.splitlines()[-1].startswith("Proposal: ")
