"""The workflow of Admission Application Check: its code steps, held to this university at university date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the admissions system's
read of an application gives every row with its title, standing, sentence and source, and code writes the application check.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

AG = "admission-application-check"
if AG not in FORMS:
    pytest.skip("the workflow folder of Admission Application Check is not next to this copy of the university", allow_module_level=True)

CASES = ('APP-5101', 'APP-5102', 'APP-5103', 'APP-5104', 'APP-5105')
UNKNOWN = "APP-5199"
FIELD = "application_id"


def message(ident: str) -> str:
    return "Check application %s." % ident


def case_path(ident: str) -> str:
    return "/admissions/applications/%s/check" % ident


def drafts_path(ident: str) -> str:
    return "/admissions/applications/%s/checks" % ident


def ag_run(client, sent: str):
    """One run of the workflow on this university: steps 2 to 6 of workflow/README.md."""
    s = step(AG)
    asked = s.find_application(sent)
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


def test_a_figure_exactly_on_its_limit_is_met(client):
    *_, args, saved, reply = ag_run(client, message("APP-5101"))
    assert args["rows"][1]["mark"] == "met" and "exactly on the minimum of 70" in args["rows"][1]["what_the_records_show"]
    *_, args, saved, reply = ag_run(client, message("APP-5105"))
    assert args["rows"][4]["mark"] == "met" and "exactly on the limit" in args["rows"][4]["what_the_records_show"]
    assert args["rows"][5]["mark"] == "not met"


def test_a_qualification_the_table_does_not_list_is_rules_silent_and_settled_first(client):
    *_, args, saved, reply = ag_run(client, message("APP-5104"))
    assert args["rows"][0]["mark"] == "rules silent"
    assert "To settle first: ER-1, where the entry requirements hold nothing for the case." in args["summary"]
    assert "points out of 100" not in args["rows"][0]["what_the_records_show"]


def test_missing_items_are_never_not_met(client):
    *_, args, saved, reply = ag_run(client, message("APP-5103"))
    assert [r["mark"] for r in args["rows"]][2:4] == ["missing", "missing"]
    assert args["proposal"] == "for the admissions officer, ask the applicant for what is missing"


@pytest.mark.parametrize("n, proposal", [(0, "for the admissions tutor, every requirement met"),
                                         (1, "for the admissions officer, ask the applicant for what is missing")])
def test_an_application_that_arrives_is_checked_from_the_arrivals_message(client, n, proposal):
    for _ in range(n + 1):
        made = client.post("/admin/simulate/application-received", headers=H).json()
    assert made["item_id"] in made["message"]
    case, args, saved, reply = ag_run(client, made["message"])
    assert case["id"] == made["item_id"] and args["proposal"] == proposal


def test_an_id_the_system_does_not_hold_ends_at_the_read(client):
    test = the_test(AG, message(UNKNOWN))
    assert step(AG).find_application(message(UNKNOWN)) == UNKNOWN
    answer = client.get(case_path(UNKNOWN), headers=H)
    assert answer.status_code == 404
    assert failures(answer.json()["detail"], test["checks"]) == [], answer.text
    assert "nothing was saved" in answer.json()["detail"]


@pytest.mark.parametrize("sent", [
    "APP-5101",
    message("APP-5101"),
    FIELD + ": APP-5101",
    FIELD + ": APP-5101 APP-5101",
    FIELD + " APP-5101",
    '{"%s": "APP-5101"}' % FIELD,
    '{"%s": "APP-5101"} APP-5101' % FIELD,
    message("APP-5101".lower()),
    message("APP-5101") + "\n" + FIELD + ": APP-5101",
], ids=["bare", "sentence", "field colon", "field colon twice", "field space", "form JSON", "form JSON and field",
        "lower case", "message and field"])
def test_the_id_is_found_in_every_shape_the_platform_sends(sent):
    assert step(AG).find_application(sent) == "APP-5101"


@pytest.mark.parametrize("sent, fault", [
    (message("APP-5101") + " and APP-5102", "it names APP-5101 and APP-5102."),
    ("Check it, please.", "The message names no application."),
    ('{"%s": ""}' % FIELD, "The message names no application."),
    ("", "The message names no application."),
])
def test_a_message_without_one_id_stops_first(sent, fault):
    assert fault in stopped(step(AG).find_application, sent)


def test_another_record_than_the_one_asked_for_stops(client):
    said = stopped(step(AG).checked_read, read(client, case_path("APP-5101")), "APP-5102")
    assert "The message names APP-5102 and the application that was read is APP-5101." in said


def test_a_read_that_does_not_agree_with_itself_stops(client):
    s = step(AG)
    case = read(client, case_path("APP-5101"))

    def changed_with(change):
        changed = json.loads(json.dumps(case))
        change(changed["added_by_the_university"])
        return stopped(s.checked_read, changed, "APP-5101")

    assert 'has the standing "approved"' in changed_with(lambda w: w["measures"][0].update(standing="approved"))
    assert "the standings by item" in changed_with(lambda w: w["standing_by_item"].update({w["measures"][0]["item"]: "x"}))
    assert "lacks measures" in changed_with(lambda w: w.pop("measures"))
    assert "lacks title" in changed_with(lambda w: w["measures"][0].pop("title"))
    assert "the measures are" in changed_with(lambda w: w["measures"].pop(3))
    assert "which that rule does not give" in changed_with(lambda w: w["measures"][3].update(standing="not met"))


def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(AG)
    case, args, saved, _ = ag_run(client, message("APP-5101"))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "something else"
    assert "does not hold the application check that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the application check of APP-5101 was saved" in stopped(s.render_reply, case, {"applied": False, "message": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("ident", [CASES[0], CASES[-1]])
def test_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, ident):
    s = step(AG)
    files = code_files_of(AG)
    sent = message(ident)
    found = run(pasted(files["1"], sent, {}, as_json))
    assert found == s.find_application(sent)
    case = read(client, case_path(found))
    args = json.loads(run(pasted(files["2"], sent, {"get_application_check": case, "find_the_application": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, drafts_path(args[FIELD]), args, FIELD)
    reply = run(pasted(files["3"], sent, {"get_application_check": case, "save_application_check": saved}, as_json))
    assert reply == s.render_reply(case, saved)
