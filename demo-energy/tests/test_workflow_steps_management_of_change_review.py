"""The workflow of Management of Change Review: its code steps, held to this company at company date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the operations system's
case read gives every measure with its standing and sentence and the proposal the rules give, and code writes the draft.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

AGENT = "management-of-change-review"
if AGENT not in FORMS:
    pytest.skip("the workflow folder of Management of Change Review is not next to this copy of the company", allow_module_level=True)

CASES = ('MOC-3101', 'MOC-3102', 'MOC-3103', 'MOC-3104', 'MOC-3105')
NOT_HELD = "MOC-3199"
FIND = "find_change"


def message(ident: str) -> str:
    return "Review change %s." % ident


def case_path(ident: str) -> str:
    return "/operations/changes/%s/review" % ident


def drafts_path(ident: str) -> str:
    return "/operations/changes/%s/review/drafts" % ident


def one_run(client, sent: str):
    """One run of the workflow on this company: steps 2 to 6 of workflow/README.md."""
    s = step(AGENT)
    asked = getattr(s, FIND)(sent)
    case = s.checked_read(read(client, case_path(asked)), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, drafts_path(args["change_id"]), args, "change_id")
    return case, args, saved, s.render_reply(case, saved)


def stopped(function, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        function(*args)
    return str(stop.value)


def rows_of(reply: str) -> list:
    return [[c.strip() for c in line.strip("|").split("|")] for line in reply.splitlines() if line.startswith("| ") and line[2].isdigit()]


@pytest.mark.parametrize("ident", CASES)
def test_a_run_passes_the_checks_of_its_test(client, ident):
    test = the_test(AGENT, message(ident))
    case, args, saved, reply = one_run(client, message(ident))
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], drafts_path(ident)) == []
    after = read(client, case_path(ident))
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in case.items() if k != "drafts_on_file"}
    assert list(after["drafts_on_file"].values())[0] == list(case["drafts_on_file"].values())[0] + 1


@pytest.mark.parametrize("ident", CASES)
def test_each_row_is_the_systems_item_sentence_and_standing(client, ident):
    case, args, saved, reply = one_run(client, message(ident))
    measures = case["added_by_the_company"]["rule_measures"]
    assert [(r["rule"], r["mark"], r["check"], r["what_the_records_show"]) for r in args["rows"]] == \
        [(m["rule"], m["standing"], m["item"], m["sentence"]) for m in measures]
    assert len(rows_of(reply)) == len(measures) and all(len(r) == 6 and not r[2].startswith("-") for r in rows_of(reply))


@pytest.mark.parametrize("ident", CASES)
def test_the_summary_is_short_and_the_last_line_names_who_decides(client, ident):
    case, args, saved, reply = one_run(client, message(ident))
    lines = reply.split("\n\n")[0].splitlines()
    assert lines[0] == "Summary" and len(lines) - 1 <= 4 and lines[-1].startswith("Saved: version ")
    assert lines[1] == case["added_by_the_company"]["headline"]
    assert "Saved:" not in args["summary"]
    assert reply.splitlines()[-1] == "Proposal: " + args["proposal"] and "the change authority" in args["proposal"]


def test_a_change_request_the_system_does_not_hold_ends_at_the_read(client):
    test = the_test(AGENT, message(NOT_HELD))
    assert getattr(step(AGENT), FIND)(message(NOT_HELD)) == NOT_HELD
    answer = client.get(case_path(NOT_HELD), headers=H)
    assert answer.status_code == 404
    assert failures(answer.json()["detail"], test["checks"]) == [], answer.text
    assert "nothing was saved" in answer.json()["detail"]


@pytest.mark.parametrize("sent", ['MOC-3101', 'Review change MOC-3101.', 'change_id: MOC-3101', 'change_id: MOC-3101 MOC-3101', 'change_id MOC-3101', '{"change_id": "MOC-3101"}', '{"change_id": "MOC-3101"} MOC-3101', 'Review change moc-3101.', 'Review change MOC-3101.\nchange_id: MOC-3101', 'A change was raised: MOC-3101, temporary clamp on the production header. Review change MOC-3101.'])
def test_the_input_is_found_in_every_shape_the_platform_sends(sent):
    assert getattr(step(AGENT), FIND)(sent) == "MOC-3101"


@pytest.mark.parametrize("sent, fault", [
    ("Review change MOC-3101 and MOC-3102.", "it names MOC-3101 and MOC-3102."),
    ("Review the change.", "The message names no change request."),
    ('{"change_id": ""}', "The message names no change request."),
    ("", "The message names no change request."),
])
def test_a_message_without_one_change_request_stops_first(sent, fault):
    assert fault in stopped(getattr(step(AGENT), FIND), sent)


def test_another_record_than_the_one_asked_for_stops(client):
    said = stopped(step(AGENT).checked_read, read(client, case_path(CASES[0])), CASES[1])
    assert "The message names %s and the change request that was read is %s." % (CASES[1], CASES[0]) in said


def test_a_read_that_does_not_agree_with_itself_stops(client):
    s = step(AGENT)
    case = read(client, case_path(CASES[0]))
    changed = json.loads(json.dumps(case))
    changed["added_by_the_company"]["proposal_the_rules_give"] = "for the change authority, the procedure is silent" if case["added_by_the_company"]["proposal_the_rules_give"] != "for the change authority, the procedure is silent" else "for the change authority, ready for decision"
    assert "the marks give the proposal" in stopped(s.checked_read, changed, CASES[0])
    changed = json.loads(json.dumps(case))
    changed["added_by_the_company"]["rule_measures"][0]["standing"] = "approved"
    assert 'has the standing "approved"' in stopped(s.checked_read, changed, CASES[0])
    changed = json.loads(json.dumps(case))
    changed["added_by_the_company"]["rule_measures"][0]["rule"] = "XX-9"
    assert 'has the rule "XX-9"' in stopped(s.checked_read, changed, CASES[0])
    changed = json.loads(json.dumps(case))
    del changed["added_by_the_company"]["rule_measures"]
    assert "lacks rule_measures" in stopped(s.checked_read, changed, CASES[0])


def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(AGENT)
    case, args, saved, _ = one_run(client, message(CASES[0]))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "something else"
    assert "does not hold the change review that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the change review of %s was saved" % CASES[0] in stopped(s.render_reply, case, {"applied": False, "message": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("ident", CASES[:2])
def test_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, ident):
    s = step(AGENT)
    files = code_files_of(AGENT)
    sent = message(ident)
    found = run(pasted(files["1"], sent, {}, as_json))
    assert found == getattr(s, FIND)(sent)
    case = read(client, case_path(found))
    args = json.loads(run(pasted(files["2"], sent, {"get_change_review_case": case, "find_the_change": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, drafts_path(found), args, "change_id")
    reply = run(pasted(files["3"], sent, {"get_change_review_case": case, "save_change_review": saved}, as_json))
    assert reply == s.render_reply(case, saved)


@pytest.mark.parametrize("n, proposal", [(0, 'for the change authority, items missing before decision'), (1, 'for the change authority, items missing before decision')])
def test_an_arrival_is_checked_from_the_arrivals_message(client, n, proposal):
    for _ in range(n + 1):
        made = client.post("/admin/simulate/change-raised", headers=H).json()
    assert made["item_id"] in made["message"]
    case, args, saved, reply = one_run(client, made["message"])
    assert case["id"] == made["item_id"] and args["proposal"] == proposal
