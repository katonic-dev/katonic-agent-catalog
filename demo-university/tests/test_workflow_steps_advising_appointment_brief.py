"""The workflow of Advising Appointment Brief: its code steps, held to this university at university date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the records system's read
of a advising appointment gives every row with its title, standing, sentence and source, and code writes the advising appointment brief.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

AG = "advising-appointment-brief"
if AG not in FORMS:
    pytest.skip("the workflow folder of Advising Appointment Brief is not next to this copy of the university", allow_module_level=True)

CASES = ('ADA-7901', 'ADA-7902', 'ADA-7903', 'ADA-7904', 'ADA-7905')
UNKNOWN = "ADA-7999"
FIELD = "appointment_id"
# The standing of every row of each case, as SCENARIOS.md gives it.
EXPECTED = {
    "ADA-7901": {
        "ADB-1": "on track",
        "ADB-2": "deadlines due",
        "ADB-3": "no hold",
        "ADB-4": "requests open"
    },
    "ADA-7902": {
        "ADB-1": "credits short",
        "ADB-2": "deadlines due",
        "ADB-3": "hold",
        "ADB-4": "requests open"
    },
    "ADA-7903": {
        "ADB-1": "on track",
        "ADB-2": "none due",
        "ADB-3": "no hold",
        "ADB-4": "none open"
    },
    "ADA-7904": {
        "ADB-1": "cannot tell",
        "ADB-2": "deadlines due",
        "ADB-3": "hold",
        "ADB-4": "requests open"
    },
    "ADA-7905": {
        "ADB-1": "on track",
        "ADB-2": "deadlines due",
        "ADB-3": "no hold",
        "ADB-4": "requests open"
    }
}


def message(ident: str) -> str:
    return 'Prepare the brief for advising appointment %s.' % ident


def case_path(ident: str) -> str:
    return "/records/advising/%s/review" % ident


def drafts_path(ident: str) -> str:
    return "/records/advising/%s/briefs" % ident


def ag_run(client, sent: str):
    """One run of the workflow on this university: steps 2 to 6 of workflow/README.md."""
    s = step(AG)
    asked = s.find_appointment(sent)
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
    assert {m["item"]: m["standing"] for m in measures} == EXPECTED[ident]
    assert [r["item"] for r in args["rows"]] == [" ".join(("%s %s" % (m["item"], m["title"])).split()) for m in measures]
    assert [r["mark"] for r in args["rows"]] == [m["standing"] for m in measures]
    assert [r["what_the_records_show"] for r in args["rows"]] == [" ".join(m["sentence"].split()) for m in measures]
    table = rows_of(reply)
    assert len(table) == len(measures) and all(len(r) == 5 and not r[1].startswith("-") and not r[2].startswith("-") for r in table)
    assert [r[0] for r in table] == [str(n) for n in range(1, len(measures) + 1)]
    lines = reply.split("\n\n")[0].splitlines()
    assert lines[0] == "Summary" and len(lines) - 1 <= 5 and lines[-1].startswith("Saved: version ")
    assert "Saved:" not in args["summary"] and reply.splitlines()[-1] == "Proposal: " + args["proposal"]


def test_an_id_the_system_does_not_hold_ends_at_the_read(client):
    test = the_test(AG, message(UNKNOWN))
    assert step(AG).find_appointment(message(UNKNOWN)) == UNKNOWN
    answer = client.get(case_path(UNKNOWN), headers=H)
    assert answer.status_code == 404
    assert failures(answer.json()["detail"], test["checks"]) == [], answer.text
    assert "nothing was saved" in answer.json()["detail"]


@pytest.mark.parametrize("sent", [
    "ADA-7901",
    message("ADA-7901"),
    FIELD + ": ADA-7901",
    FIELD + ": ADA-7901 ADA-7901",
    FIELD + " ADA-7901",
    '{"%s": "ADA-7901"}' % FIELD,
    '{"%s": "ADA-7901"} ADA-7901' % FIELD,
    message("ADA-7901".lower()),
    message("ADA-7901") + "\n" + FIELD + ": ADA-7901",
], ids=["bare", "sentence", "field colon", "field colon twice", "field space", "form JSON", "form JSON and field",
        "lower case", "message and field"])
def test_the_id_is_found_in_every_shape_the_platform_sends(sent):
    assert step(AG).find_appointment(sent) == "ADA-7901"


@pytest.mark.parametrize("sent, fault", [
    (message("ADA-7901") + " and ADA-7902", "it names ADA-7901 and ADA-7902."),
    ("Check it, please.", "The message names no advising appointment."),
    ('{"%s": ""}' % FIELD, "The message names no advising appointment."),
    ("", "The message names no advising appointment."),
])
def test_a_message_without_one_id_stops_first(sent, fault):
    assert fault in stopped(step(AG).find_appointment, sent)


def test_another_record_than_the_one_asked_for_stops(client):
    said = stopped(step(AG).checked_read, read(client, case_path("ADA-7901")), "ADA-7902")
    assert "The message names ADA-7902 and the advising appointment that was read is ADA-7901." in said


def test_a_read_that_does_not_agree_with_itself_stops(client):
    s = step(AG)
    case = read(client, case_path("ADA-7901"))

    def changed_with(change):
        changed = json.loads(json.dumps(case))
        change(changed["added_by_the_university"])
        return stopped(s.checked_read, changed, "ADA-7901")

    assert 'has the standing "approved"' in changed_with(lambda w: w["measures"][0].update(standing="approved"))
    assert "the standings by item" in changed_with(lambda w: w["standing_by_item"].update({w["measures"][0]["item"]: "x"}))
    assert "lacks measures" in changed_with(lambda w: w.pop("measures"))
    assert "lacks title" in changed_with(lambda w: w["measures"][0].pop("title"))
    twice = changed_with(lambda w: w["measures"].append(dict(w["measures"][0])))
    assert "one item twice" in twice or "the measures are" in twice


def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(AG)
    case, args, saved, _ = ag_run(client, message("ADA-7901"))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "something else"
    assert "does not hold the advising appointment brief that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the advising appointment brief of ADA-7901 was saved" in stopped(s.render_reply, case, {"applied": False, "message": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("ident", [CASES[0], CASES[-1]])
def test_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, ident):
    s = step(AG)
    files = code_files_of(AG)
    sent = message(ident)
    found = run(pasted(files["1"], sent, {}, as_json))
    assert found == s.find_appointment(sent)
    case = read(client, case_path(found))
    args = json.loads(run(pasted(files["2"], sent, {"get_advising_review": case, "find_the_appointment": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, drafts_path(args[FIELD]), args, FIELD)
    reply = run(pasted(files["3"], sent, {"get_advising_review": case, "save_advising_brief": saved}, as_json))
    assert reply == s.render_reply(case, saved)
