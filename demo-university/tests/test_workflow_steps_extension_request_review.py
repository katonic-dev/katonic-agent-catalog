"""The workflow of Assessment Extension Request Review: its code steps, held to this university at university date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the records system's
read of an extension request gives every row with its title, standing, sentence and source, and code writes the extension review.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

AG = "extension-request-review"
if AG not in FORMS:
    pytest.skip("the workflow folder of Assessment Extension Request Review is not next to this copy of the university", allow_module_level=True)

CASES = ('EXR-5401', 'EXR-5402', 'EXR-5403', 'EXR-5404', 'EXR-5405')
UNKNOWN = "EXR-5499"
FIELD = "extension_request_id"


def message(ident: str) -> str:
    return "Review extension request %s." % ident


def case_path(ident: str) -> str:
    return "/records/extensions/requests/%s/review" % ident


def drafts_path(ident: str) -> str:
    return "/records/extensions/requests/%s/reviews" % ident


def ag_run(client, sent: str):
    """One run of the workflow on this university: steps 2 to 6 of workflow/README.md."""
    s = step(AG)
    asked = s.find_extension_request(sent)
    case = s.checked_read(read(client, case_path(asked)), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, drafts_path(args[FIELD]), args, FIELD)
    return case, args, saved, s.render_reply(case, saved)


def stopped(function, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        function(*args)
    return str(stop.value)


def rows_of(reply: str) -> list:
    return [[c.strip() for c in line.strip("|").split("|")] for line in reply.splitlines() if line.startswith("| ") and line[2].isdigit()]


@pytest.mark.parametrize("ident", CASES)
def test_a_run_passes_the_checks_of_its_test(client, ident):
    test = the_test(AG, message(ident))
    case, args, saved, reply = ag_run(client, message(ident))
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], drafts_path(holds[0]["with"][FIELD])) == []
    after = read(client, case_path(ident))
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in case.items() if k != "drafts_on_file"}
    assert sum(after["drafts_on_file"].values()) == sum(case["drafts_on_file"].values()) + 1


@pytest.mark.parametrize("ident", CASES)
def test_each_row_is_the_systems_sentence_and_standing(client, ident):
    case, args, saved, reply = ag_run(client, message(ident))
    measures = case["added_by_the_university"]["measures"]
    assert [r["item"] for r in args["rows"]] == ["%s %s" % (m["item"], m["title"]) for m in measures]
    assert [r["mark"] for r in args["rows"]] == [m["standing"] for m in measures]
    assert [r["what_the_records_show"] for r in args["rows"]] == [" ".join(m["sentence"].split()) for m in measures]
    table = rows_of(reply)
    assert len(table) == len(measures) and all(len(r) == 5 and not r[1].startswith("-") and not r[2].startswith("-") for r in table)
    assert [r[0] for r in table] == [str(n) for n in range(1, len(measures) + 1)]
    lines = reply.split("\n\n")[0].splitlines()
    assert lines[0] == "Summary" and len(lines) - 1 <= 5 and lines[-1].startswith("Saved: version ")
    assert "Saved:" not in args["summary"] and reply.splitlines()[-1] == "Proposal: " + args["proposal"]


def test_the_deadline_day_and_exactly_seven_days_are_met(client):
    *_, args, saved, reply = ag_run(client, message("EXR-5401"))
    assert args["rows"][0]["mark"] == "met" and "the deadline day of ASM-71 itself" in args["rows"][0]["what_the_records_show"]
    assert args["rows"][2]["mark"] == "met" and "exactly the most of 7 days" in args["rows"][2]["what_the_records_show"]


def test_grounds_the_rules_do_not_list_are_rules_silent_and_settled_first(client):
    *_, args, saved, reply = ag_run(client, message("EXR-5405"))
    assert [r["mark"] for r in args["rows"]][3:5] == ["rules silent", "does not apply"]
    assert "To settle first: EX-4, where the extension rules hold nothing for the case." in args["summary"]


def test_missing_evidence_is_never_not_met(client):
    *_, args, saved, reply = ag_run(client, message("EXR-5403"))
    assert args["rows"][4]["mark"] == "missing" and "not met" not in [r["mark"] for r in args["rows"]]


def test_an_id_the_system_does_not_hold_ends_at_the_read(client):
    test = the_test(AG, message(UNKNOWN))
    assert step(AG).find_extension_request(message(UNKNOWN)) == UNKNOWN
    answer = client.get(case_path(UNKNOWN), headers=H)
    assert answer.status_code == 404
    assert failures(answer.json()["detail"], test["checks"]) == [], answer.text
    assert "nothing was saved" in answer.json()["detail"]


@pytest.mark.parametrize("sent", [
    "EXR-5401",
    message("EXR-5401"),
    FIELD + ": EXR-5401",
    FIELD + ": EXR-5401 EXR-5401",
    FIELD + " EXR-5401",
    '{"%s": "EXR-5401"}' % FIELD,
    '{"%s": "EXR-5401"} EXR-5401' % FIELD,
    message("EXR-5401".lower()),
    message("EXR-5401") + "\n" + FIELD + ": EXR-5401",
], ids=["bare", "sentence", "field colon", "field colon twice", "field space", "form JSON", "form JSON and field",
        "lower case", "message and field"])
def test_the_id_is_found_in_every_shape_the_platform_sends(sent):
    assert step(AG).find_extension_request(sent) == "EXR-5401"


@pytest.mark.parametrize("sent, fault", [
    (message("EXR-5401") + " and EXR-5402", "it names EXR-5401 and EXR-5402."),
    ("Check it, please.", "The message names no extension request."),
    ('{"%s": ""}' % FIELD, "The message names no extension request."),
    ("", "The message names no extension request."),
])
def test_a_message_without_one_id_stops_first(sent, fault):
    assert fault in stopped(step(AG).find_extension_request, sent)


def test_another_record_than_the_one_asked_for_stops(client):
    said = stopped(step(AG).checked_read, read(client, case_path("EXR-5401")), "EXR-5402")
    assert "The message names EXR-5402 and the extension request that was read is EXR-5401." in said


def test_a_read_that_does_not_agree_with_itself_stops(client):
    s = step(AG)
    case = read(client, case_path("EXR-5401"))

    def changed_with(change):
        changed = json.loads(json.dumps(case))
        change(changed["added_by_the_university"])
        return stopped(s.checked_read, changed, "EXR-5401")

    assert 'has the standing "approved"' in changed_with(lambda w: w["measures"][0].update(standing="approved"))
    assert "the standings by item" in changed_with(lambda w: w["standing_by_item"].update({w["measures"][0]["item"]: "x"}))
    assert "lacks measures" in changed_with(lambda w: w.pop("measures"))
    assert "lacks title" in changed_with(lambda w: w["measures"][0].pop("title"))
    assert "the measures are" in changed_with(lambda w: w["measures"].pop(3))
    assert "which that rule does not give" in changed_with(lambda w: w["measures"][3].update(standing="not met"))


def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(AG)
    case, args, saved, _ = ag_run(client, message("EXR-5401"))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "something else"
    assert "does not hold the extension review that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the extension review of EXR-5401 was saved" in stopped(s.render_reply, case, {"applied": False, "message": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("ident", [CASES[0], CASES[-1]])
def test_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, ident):
    s = step(AG)
    files = code_files_of(AG)
    sent = message(ident)
    found = run(pasted(files["1"], sent, {}, as_json))
    assert found == s.find_extension_request(sent)
    case = read(client, case_path(found))
    args = json.loads(run(pasted(files["2"], sent, {"get_extension_review": case, "find_the_extension_request": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, drafts_path(args[FIELD]), args, FIELD)
    reply = run(pasted(files["3"], sent, {"get_extension_review": case, "save_extension_review": saved}, as_json))
    assert reply == s.render_reply(case, saved)
