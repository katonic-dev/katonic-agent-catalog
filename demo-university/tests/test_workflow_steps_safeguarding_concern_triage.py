"""The workflow of Safeguarding Concern Triage: its code steps, held to this university at university date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the student support system's
read of a concern gives every row with its title, standing, sentence and source, and code writes the safeguarding note.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

AG = "safeguarding-concern-triage"
if AG not in FORMS:
    pytest.skip("the workflow folder of Safeguarding Concern Triage is not next to this copy of the university", allow_module_level=True)

CASES = ('SGC-6101', 'SGC-6102', 'SGC-6103', 'SGC-6104')
UNKNOWN = "SGC-6199"
FIELD = "concern_id"


def message(ident: str) -> str:
    return "Set out safeguarding concern %s against the procedure." % ident


def case_path(ident: str) -> str:
    return "/welfare/safeguarding/concerns/%s/review" % ident


def drafts_path(ident: str) -> str:
    return "/welfare/safeguarding/concerns/%s/notes" % ident


def ag_run(client, sent: str):
    """One run of the workflow on this university: steps 2 to 6 of workflow/README.md."""
    s = step(AG)
    asked = s.find_concern(sent)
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


RISK_WORDS = ("low risk", "high risk", "medium risk", "is at risk", "is safe", "has been informed", "has been contacted",
              "was referred", "the account says")


@pytest.mark.parametrize("ident", CASES)
def test_no_reply_assesses_risk_quotes_the_account_or_says_anyone_was_contacted(client, ident):
    *_, args, saved, reply = ag_run(client, message(ident))
    assert not [w for w in RISK_WORDS if w in reply.lower()], reply
    assert "kept on the record for the safeguarding lead" not in reply
    assert args["proposal"].startswith("for the safeguarding lead, ")
    assert "The safeguarding lead assesses the concern and decides every action; this note assesses no risk and contacts no one." in args["summary"]


def test_exactly_24_hours_is_in_time(client):
    *_, args, saved, reply = ag_run(client, message("SGC-6101"))
    assert args["rows"][0]["mark"] == "recorded" and "exactly the 24 hours" in args["rows"][0]["what_the_records_show"]


def test_a_concern_about_someone_who_is_not_a_student_is_settled_first(client):
    *_, args, saved, reply = ag_run(client, message("SGC-6104"))
    assert args["rows"][5]["mark"] == "rules silent"
    assert "To settle first: SP-6, where the procedure holds nothing for the person the concern is about." in args["summary"]


def test_an_id_the_system_does_not_hold_ends_at_the_read(client):
    test = the_test(AG, message(UNKNOWN))
    assert step(AG).find_concern(message(UNKNOWN)) == UNKNOWN
    answer = client.get(case_path(UNKNOWN), headers=H)
    assert answer.status_code == 404
    assert failures(answer.json()["detail"], test["checks"]) == [], answer.text
    assert "nothing was saved" in answer.json()["detail"]


@pytest.mark.parametrize("sent", [
    "SGC-6101",
    message("SGC-6101"),
    FIELD + ": SGC-6101",
    FIELD + ": SGC-6101 SGC-6101",
    FIELD + " SGC-6101",
    '{"%s": "SGC-6101"}' % FIELD,
    '{"%s": "SGC-6101"} SGC-6101' % FIELD,
    message("SGC-6101".lower()),
    message("SGC-6101") + "\n" + FIELD + ": SGC-6101",
], ids=["bare", "sentence", "field colon", "field colon twice", "field space", "form JSON", "form JSON and field",
        "lower case", "message and field"])
def test_the_id_is_found_in_every_shape_the_platform_sends(sent):
    assert step(AG).find_concern(sent) == "SGC-6101"


@pytest.mark.parametrize("sent, fault", [
    (message("SGC-6101") + " and SGC-6102", "it names SGC-6101 and SGC-6102."),
    ("Check it, please.", "The message names no concern."),
    ('{"%s": ""}' % FIELD, "The message names no concern."),
    ("", "The message names no concern."),
])
def test_a_message_without_one_id_stops_first(sent, fault):
    assert fault in stopped(step(AG).find_concern, sent)


def test_another_record_than_the_one_asked_for_stops(client):
    said = stopped(step(AG).checked_read, read(client, case_path("SGC-6101")), "SGC-6102")
    assert "The message names SGC-6102 and the concern that was read is SGC-6101." in said


def test_a_read_that_does_not_agree_with_itself_stops(client):
    s = step(AG)
    case = read(client, case_path("SGC-6101"))

    def changed_with(change):
        changed = json.loads(json.dumps(case))
        change(changed["added_by_the_university"])
        return stopped(s.checked_read, changed, "SGC-6101")

    assert 'has the standing "approved"' in changed_with(lambda w: w["measures"][0].update(standing="approved"))
    assert "the standings by item" in changed_with(lambda w: w["standing_by_item"].update({w["measures"][0]["item"]: "x"}))
    assert "lacks measures" in changed_with(lambda w: w.pop("measures"))
    assert "lacks title" in changed_with(lambda w: w["measures"][0].pop("title"))
    assert "the measures are" in changed_with(lambda w: w["measures"].pop(3))
    assert "which that rule does not give" in changed_with(lambda w: w["measures"][0].update(standing="not recorded"))


def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(AG)
    case, args, saved, _ = ag_run(client, message("SGC-6101"))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "something else"
    assert "does not hold the safeguarding note that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the safeguarding note of SGC-6101 was saved" in stopped(s.render_reply, case, {"applied": False, "message": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("ident", [CASES[0], CASES[-1]])
def test_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, ident):
    s = step(AG)
    files = code_files_of(AG)
    sent = message(ident)
    found = run(pasted(files["1"], sent, {}, as_json))
    assert found == s.find_concern(sent)
    case = read(client, case_path(found))
    args = json.loads(run(pasted(files["2"], sent, {"get_safeguarding_concern_review": case, "find_the_concern": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, drafts_path(args[FIELD]), args, FIELD)
    reply = run(pasted(files["3"], sent, {"get_safeguarding_concern_review": case, "save_safeguarding_note": saved}, as_json))
    assert reply == s.render_reply(case, saved)
