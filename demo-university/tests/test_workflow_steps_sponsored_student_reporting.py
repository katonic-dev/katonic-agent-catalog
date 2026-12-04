"""The workflow of Sponsored Student Reporting Duty List: its code steps, held to this university at university date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the records system's read
of a reporting review gives every row with its title, standing, sentence and source, and code writes the sponsor reporting list.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

AG = "sponsored-student-reporting"
if AG not in FORMS:
    pytest.skip("the workflow folder of Sponsored Student Reporting Duty List is not next to this copy of the university", allow_module_level=True)

CASES = ('SPS-7001', 'SPS-7002', 'SPS-7003', 'SPS-7004', 'SPS-7005')
UNKNOWN = "SPS-7099"
FIELD = "review_id"
# The standing of every row of each case, as SCENARIOS.md gives it.
EXPECTED = {
    "SPS-7001": {
        "SPE-7011": "report due",
        "SPE-7012": "overdue",
        "SPE-7013": "not reportable"
    },
    "SPS-7002": {
        "SPE-7021": "reported",
        "SPE-7022": "cannot tell"
    },
    "SPS-7003": {
        "SPE-7031": "report due"
    },
    "SPS-7004": {
        "SPE-7041": "reported late"
    },
    "SPS-7005": {
        "SPE-7051": "not reportable"
    }
}


def message(ident: str) -> str:
    return 'List the reporting duties of review %s.' % ident


def case_path(ident: str) -> str:
    return "/records/sponsorship/reviews/%s/review" % ident


def drafts_path(ident: str) -> str:
    return "/records/sponsorship/reviews/%s/lists" % ident


def ag_run(client, sent: str):
    """One run of the workflow on this university: steps 2 to 6 of workflow/README.md."""
    s = step(AG)
    asked = s.find_review(sent)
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
    assert step(AG).find_review(message(UNKNOWN)) == UNKNOWN
    answer = client.get(case_path(UNKNOWN), headers=H)
    assert answer.status_code == 404
    assert failures(answer.json()["detail"], test["checks"]) == [], answer.text
    assert "nothing was saved" in answer.json()["detail"]


@pytest.mark.parametrize("sent", [
    "SPS-7001",
    message("SPS-7001"),
    FIELD + ": SPS-7001",
    FIELD + ": SPS-7001 SPS-7001",
    FIELD + " SPS-7001",
    '{"%s": "SPS-7001"}' % FIELD,
    '{"%s": "SPS-7001"} SPS-7001' % FIELD,
    message("SPS-7001".lower()),
    message("SPS-7001") + "\n" + FIELD + ": SPS-7001",
], ids=["bare", "sentence", "field colon", "field colon twice", "field space", "form JSON", "form JSON and field",
        "lower case", "message and field"])
def test_the_id_is_found_in_every_shape_the_platform_sends(sent):
    assert step(AG).find_review(sent) == "SPS-7001"


@pytest.mark.parametrize("sent, fault", [
    (message("SPS-7001") + " and SPS-7002", "it names SPS-7001 and SPS-7002."),
    ("Check it, please.", "The message names no reporting review."),
    ('{"%s": ""}' % FIELD, "The message names no reporting review."),
    ("", "The message names no reporting review."),
])
def test_a_message_without_one_id_stops_first(sent, fault):
    assert fault in stopped(step(AG).find_review, sent)


def test_another_record_than_the_one_asked_for_stops(client):
    said = stopped(step(AG).checked_read, read(client, case_path("SPS-7001")), "SPS-7002")
    assert "The message names SPS-7002 and the reporting review that was read is SPS-7001." in said


def test_a_read_that_does_not_agree_with_itself_stops(client):
    s = step(AG)
    case = read(client, case_path("SPS-7001"))

    def changed_with(change):
        changed = json.loads(json.dumps(case))
        change(changed["added_by_the_university"])
        return stopped(s.checked_read, changed, "SPS-7001")

    assert 'has the standing "approved"' in changed_with(lambda w: w["measures"][0].update(standing="approved"))
    assert "the standings by item" in changed_with(lambda w: w["standing_by_item"].update({w["measures"][0]["item"]: "x"}))
    assert "lacks measures" in changed_with(lambda w: w.pop("measures"))
    assert "lacks title" in changed_with(lambda w: w["measures"][0].pop("title"))
    twice = changed_with(lambda w: w["measures"].append(dict(w["measures"][0])))
    assert "one item twice" in twice or "the measures are" in twice


def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(AG)
    case, args, saved, _ = ag_run(client, message("SPS-7001"))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "something else"
    assert "does not hold the sponsor reporting list that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the sponsor reporting list of SPS-7001 was saved" in stopped(s.render_reply, case, {"applied": False, "message": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("ident", [CASES[0], CASES[-1]])
def test_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, ident):
    s = step(AG)
    files = code_files_of(AG)
    sent = message(ident)
    found = run(pasted(files["1"], sent, {}, as_json))
    assert found == s.find_review(sent)
    case = read(client, case_path(found))
    args = json.loads(run(pasted(files["2"], sent, {"get_sponsor_reporting_review": case, "find_the_review": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, drafts_path(args[FIELD]), args, FIELD)
    reply = run(pasted(files["3"], sent, {"get_sponsor_reporting_review": case, "save_sponsor_reporting_list": saved}, as_json))
    assert reply == s.render_reply(case, saved)
