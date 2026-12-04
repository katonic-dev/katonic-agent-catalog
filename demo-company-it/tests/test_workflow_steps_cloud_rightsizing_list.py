"""The workflow of Cloud Rightsizing List: its code steps, held to the company's IT systems at company date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the cloud system's
read of a rightsizing scan gives every row with its title, standing, sentence and source, and code writes the rightsizing list.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

AG = "cloud-rightsizing-list"
if AG not in FORMS:
    pytest.skip("the workflow folder of Cloud Rightsizing List is not next to this copy of the company's IT systems", allow_module_level=True)

CASES = ('RSZ-8601', 'RSZ-8602', 'RSZ-8603', 'RSZ-8604')
UNKNOWN = "RSZ-8699"
FIELD = "rightsizing_scan_id"
# (case, row, mark, words): the row a case is for, with the standing and the words of the system's sentence it must give.
ROWS = (('RSZ-8601', 0, 'shut down', 'exactly 5%, which counts as idle'), ('RSZ-8601', 1, 'shut down', 'It carries no owner tag'), ('RSZ-8601', 2, 'resize', 'At 6% it is not idle'), ('RSZ-8601', 3, 'no change', 'more than 40'), ('RSZ-8602', 0, 'resize', 'exactly 40 included'), ('RSZ-8602', 1, 'no change', 'more than 40'), ('RSZ-8602', 2, 'resize', 'On db-4x32, the size below'), ('RSZ-8603', 0, 'no change', 'fewer than 14: it is not measured'), ('RSZ-8603', 1, 'no change', 'more than 40'), ('RSZ-8604', 0, 'shut down', 'exactly 14 days, which is enough to measure it'), ('RSZ-8604', 1, 'rules silent', 'the price list holds no size below'), ('RSZ-8604', 2, 'no change', 'more than 40'))


def message(ident: str) -> str:
    return 'List the resources of rightsizing scan %s.' % ident


def case_path(ident: str) -> str:
    return "/cloud/rightsizing-scans/%s/review" % ident


def drafts_path(ident: str) -> str:
    return "/cloud/rightsizing-scans/%s/lists" % ident


def ag_run(client, sent: str):
    """One run of the workflow on the company: steps 2 to 6 of workflow/README.md."""
    s = step(AG)
    asked = s.find_rightsizing_scan(sent)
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
    measures = case["added_by_the_company"]["measures"]
    assert [r["item"] for r in args["rows"]] == ["%s %s" % (m["item"], m["title"]) for m in measures]
    assert [r["mark"] for r in args["rows"]] == [m["standing"] for m in measures]
    assert [r["what_the_records_show"] for r in args["rows"]] == [" ".join(m["sentence"].split()) for m in measures]
    table = rows_of(reply)
    assert len(table) == len(measures) and all(len(r) == 5 and not r[1].startswith("-") and not r[2].startswith("-") for r in table)
    assert [r[0] for r in table] == [str(n) for n in range(1, len(measures) + 1)]
    lines = reply.split("\n\n")[0].splitlines()
    assert lines[0] == "Summary" and len(lines) - 1 <= 5 and lines[-1].startswith("Saved: version ")
    assert "Saved:" not in args["summary"] and reply.splitlines()[-1] == "Proposal: " + args["proposal"]


@pytest.mark.parametrize("ident, row, mark, words", ROWS)
def test_the_row_each_case_is_for(client, ident, row, mark, words):
    *_, args, saved, reply = ag_run(client, message(ident))
    assert args["rows"][row]["mark"] == mark and words in args["rows"][row]["what_the_records_show"], args["rows"][row]


@pytest.mark.parametrize("ident", CASES)
def test_a_mark_to_settle_is_named_first_in_the_summary(client, ident):
    s = step(AG)
    case, args, saved, reply = ag_run(client, message(ident))
    for m in case["added_by_the_company"]["measures"]:
        if m["standing"] in s.SETTLE:
            assert "%s, %s" % (m["item"], s.SETTLE[m["standing"]]) in args["summary"]
    assert ("To settle first:" in args["summary"]) is any(m["standing"] in s.SETTLE for m in case["added_by_the_company"]["measures"])


def test_an_id_the_system_does_not_hold_ends_at_the_read(client):
    test = the_test(AG, message(UNKNOWN))
    assert step(AG).find_rightsizing_scan(message(UNKNOWN)) == UNKNOWN
    answer = client.get(case_path(UNKNOWN), headers=H)
    assert answer.status_code == 404
    assert failures(answer.json()["detail"], test["checks"]) == [], answer.text
    assert "nothing was saved" in answer.json()["detail"]


@pytest.mark.parametrize("sent", [
    CASES[0],
    message(CASES[0]),
    FIELD + ": " + CASES[0],
    FIELD + ": " + CASES[0] + " " + CASES[0],
    FIELD + " " + CASES[0],
    '{"%s": "%s"}' % (FIELD, CASES[0]),
    '{"%s": "%s"} %s' % (FIELD, CASES[0], CASES[0]),
    message(CASES[0].lower()),
    message(CASES[0]) + "\n" + FIELD + ": " + CASES[0],
], ids=["bare", "sentence", "field colon", "field colon twice", "field space", "form JSON", "form JSON and field",
        "lower case", "message and field"])
def test_the_id_is_found_in_every_shape_the_platform_sends(sent):
    assert step(AG).find_rightsizing_scan(sent) == CASES[0]


def test_the_id_is_found_in_the_message_of_an_arrival(client):
    arrived = client.post("/admin/simulate/rightsizing-scan", headers=H).json()
    assert step(AG).find_rightsizing_scan(arrived["message"]) == arrived["item_id"]


@pytest.mark.parametrize("sent, fault", [
    (message(CASES[0]) + " and " + CASES[1], "it names %s and %s." % (CASES[0], CASES[1])),
    ("Check it, please.", "The message names no rightsizing scan."),
    ('{"%s": ""}' % FIELD, "The message names no rightsizing scan."),
    ("", "The message names no rightsizing scan."),
])
def test_a_message_without_one_id_stops_first(sent, fault):
    assert fault in stopped(step(AG).find_rightsizing_scan, sent)


def test_another_record_than_the_one_asked_for_stops(client):
    said = stopped(step(AG).checked_read, read(client, case_path(CASES[0])), CASES[1])
    assert "The message names %s and the rightsizing scan that was read is %s." % (CASES[1], CASES[0]) in said


def test_a_read_that_does_not_agree_with_itself_stops(client):
    s = step(AG)
    case = read(client, case_path(CASES[0]))

    def changed_with(change):
        changed = json.loads(json.dumps(case))
        change(changed["added_by_the_company"])
        return stopped(s.checked_read, changed, CASES[0])

    measures = case["added_by_the_company"]["measures"]
    assert 'has the standing "approved"' in changed_with(lambda w: w["measures"][0].update(standing="approved"))
    assert "the standings by item" in changed_with(lambda w: w["standing_by_item"].update({w["measures"][0]["item"]: "x"}))
    assert "lacks measures" in changed_with(lambda w: w.pop("measures"))
    assert "lacks title" in changed_with(lambda w: w["measures"][0].pop("title"))
    if s.RULES:
        assert "the measures are" in changed_with(lambda w: w["measures"].pop(-1))
    refused = [(n, mark) for n, m in enumerate(measures) if m["item"] in s.ALLOWED for mark in s.MARKS
               if mark not in s.ALLOWED[m["item"]]]
    if refused:
        n, mark = refused[0]
        assert "which that resource does not give" in changed_with(lambda w: w["measures"][n].update(standing=mark))


def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(AG)
    case, args, saved, _ = ag_run(client, message(CASES[0]))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "something else"
    assert "does not hold the rightsizing list that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the rightsizing list of %s was saved" % CASES[0] in stopped(s.render_reply, case, {"applied": False, "message": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("ident", [CASES[0], CASES[-1]])
def test_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, ident):
    s = step(AG)
    files = code_files_of(AG)
    sent = message(ident)
    found = run(pasted(files["1"], sent, {}, as_json))
    assert found == s.find_rightsizing_scan(sent)
    case = read(client, case_path(found))
    args = json.loads(run(pasted(files["2"], sent, {"get_rightsizing_scan_review": case, "find_the_rightsizing_scan": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, drafts_path(args[FIELD]), args, FIELD)
    reply = run(pasted(files["3"], sent, {"get_rightsizing_scan_review": case, "save_rightsizing_list": saved}, as_json))
    assert reply == s.render_reply(case, saved)
