"""The workflow of Transfer Credit Evaluation Pack: its code steps, held to this university at university date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the admissions system's read
of a transfer credit request gives every row with its title, standing, sentence and source, and code writes the transfer credit evaluation.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

AG = "transfer-credit-evaluation"
if AG not in FORMS:
    pytest.skip("the workflow folder of Transfer Credit Evaluation Pack is not next to this copy of the university", allow_module_level=True)

CASES = ('TCR-6201', 'TCR-6202', 'TCR-6203', 'TCR-6204', 'TCR-6205')
UNKNOWN = "TCR-6299"
FIELD = "request_id"
# The standing of every row of each case, as SCENARIOS.md gives it.
EXPECTED = {
    "TCR-6201": {
        "BWC 110": "proposed match",
        "BWC 120": "proposed match",
        "BWC 130": "proposed match",
        "TCE-5": "within the limit"
    },
    "TCR-6202": {
        "TIT 201": "proposed match",
        "TIT 205": "not met",
        "TIT 220": "not in the table",
        "TCE-5": "within the limit"
    },
    "TCR-6203": {
        "TIT 201": "proposed match",
        "TIT 210": "cannot tell",
        "TCE-5": "within the limit"
    },
    "TCR-6204": {
        "BWC 110": "proposed match",
        "BWC 120": "rules silent",
        "TCE-5": "within the limit"
    },
    "TCR-6205": {
        "CVC 101": "proposed match",
        "CVC 102": "proposed match",
        "CVC 103": "proposed match",
        "CVC 104": "proposed match",
        "CVC 105": "proposed match",
        "CVC 106": "proposed match",
        "TCE-5": "over the limit"
    }
}


def message(ident: str) -> str:
    return 'Evaluate transfer credit request %s.' % ident


def case_path(ident: str) -> str:
    return "/admissions/transfer-credit/requests/%s/review" % ident


def drafts_path(ident: str) -> str:
    return "/admissions/transfer-credit/requests/%s/evaluations" % ident


def ag_run(client, sent: str):
    """One run of the workflow on this university: steps 2 to 6 of workflow/README.md."""
    s = step(AG)
    asked = s.find_transfer_request(sent)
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
    assert step(AG).find_transfer_request(message(UNKNOWN)) == UNKNOWN
    answer = client.get(case_path(UNKNOWN), headers=H)
    assert answer.status_code == 404
    assert failures(answer.json()["detail"], test["checks"]) == [], answer.text
    assert "nothing was saved" in answer.json()["detail"]


@pytest.mark.parametrize("sent", [
    "TCR-6201",
    message("TCR-6201"),
    FIELD + ": TCR-6201",
    FIELD + ": TCR-6201 TCR-6201",
    FIELD + " TCR-6201",
    '{"%s": "TCR-6201"}' % FIELD,
    '{"%s": "TCR-6201"} TCR-6201' % FIELD,
    message("TCR-6201".lower()),
    message("TCR-6201") + "\n" + FIELD + ": TCR-6201",
], ids=["bare", "sentence", "field colon", "field colon twice", "field space", "form JSON", "form JSON and field",
        "lower case", "message and field"])
def test_the_id_is_found_in_every_shape_the_platform_sends(sent):
    assert step(AG).find_transfer_request(sent) == "TCR-6201"


@pytest.mark.parametrize("sent, fault", [
    (message("TCR-6201") + " and TCR-6202", "it names TCR-6201 and TCR-6202."),
    ("Check it, please.", "The message names no transfer credit request."),
    ('{"%s": ""}' % FIELD, "The message names no transfer credit request."),
    ("", "The message names no transfer credit request."),
])
def test_a_message_without_one_id_stops_first(sent, fault):
    assert fault in stopped(step(AG).find_transfer_request, sent)


def test_another_record_than_the_one_asked_for_stops(client):
    said = stopped(step(AG).checked_read, read(client, case_path("TCR-6201")), "TCR-6202")
    assert "The message names TCR-6202 and the transfer credit request that was read is TCR-6201." in said


def test_a_read_that_does_not_agree_with_itself_stops(client):
    s = step(AG)
    case = read(client, case_path("TCR-6201"))

    def changed_with(change):
        changed = json.loads(json.dumps(case))
        change(changed["added_by_the_university"])
        return stopped(s.checked_read, changed, "TCR-6201")

    assert 'has the standing "approved"' in changed_with(lambda w: w["measures"][0].update(standing="approved"))
    assert "the standings by item" in changed_with(lambda w: w["standing_by_item"].update({w["measures"][0]["item"]: "x"}))
    assert "lacks measures" in changed_with(lambda w: w.pop("measures"))
    assert "lacks title" in changed_with(lambda w: w["measures"][0].pop("title"))
    twice = changed_with(lambda w: w["measures"].append(dict(w["measures"][0])))
    assert "one item twice" in twice or "the measures are" in twice


def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(AG)
    case, args, saved, _ = ag_run(client, message("TCR-6201"))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "something else"
    assert "does not hold the transfer credit evaluation that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the transfer credit evaluation of TCR-6201 was saved" in stopped(s.render_reply, case, {"applied": False, "message": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("ident", [CASES[0], CASES[-1]])
def test_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, ident):
    s = step(AG)
    files = code_files_of(AG)
    sent = message(ident)
    found = run(pasted(files["1"], sent, {}, as_json))
    assert found == s.find_transfer_request(sent)
    case = read(client, case_path(found))
    args = json.loads(run(pasted(files["2"], sent, {"get_transfer_credit_review": case, "find_the_request": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, drafts_path(args[FIELD]), args, FIELD)
    reply = run(pasted(files["3"], sent, {"get_transfer_credit_review": case, "save_transfer_credit_evaluation": saved}, as_json))
    assert reply == s.render_reply(case, saved)
