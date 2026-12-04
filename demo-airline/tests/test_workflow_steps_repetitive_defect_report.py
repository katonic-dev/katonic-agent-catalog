"""The workflow of Repetitive Defect Report: its code steps, held to this company at company date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the engineering system's
read gives every row with its standing, sentence and source, and code writes the repetitive defect report.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

AGENT = "repetitive-defect-report"
if AGENT not in FORMS:
    pytest.skip("the workflow folder of Repetitive Defect Report is not next to this copy of the company", allow_module_level=True)

CASES = ('ACF-301', 'ACF-302', 'ACF-303', 'ACF-304')


def message(value: str) -> str:
    return 'Report the repetitive defects on aircraft %s.' % value


def case_path(value: str) -> str:
    return '/engineering/aircraft/%s/repetitive-defects' % value


def drafts_path(value: str) -> str:
    return '/engineering/aircraft/%s/repetitive-defect-reports' % value


def repeats_run(client, sent: str):
    """One run of the workflow on this company: steps 2 to 6 of workflow/README.md."""
    s = step(AGENT)
    asked = s.find_aircraft(sent)
    case = s.checked_read(read(client, case_path(asked)), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, drafts_path(args["aircraft_id"]), args, "aircraft_id")
    return case, args, saved, s.render_reply(case, saved)


def stopped(function, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        function(*args)
    return str(stop.value)


def rows_of(reply: str) -> list:
    return [[c.strip() for c in line.strip("|").split("|")] for line in reply.splitlines() if line.startswith("| ") and line[2].isdigit()]


@pytest.mark.parametrize("value", CASES)
def test_repeats_a_run_passes_the_checks_of_its_test(client, value):
    test = the_test(AGENT, message(value))
    case, args, saved, reply = repeats_run(client, message(value))
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], drafts_path(holds[0]["with"]["aircraft_id"])) == []
    after = read(client, case_path(value))
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in case.items() if k != "drafts_on_file"}
    assert sum(after["drafts_on_file"].values()) == sum(case["drafts_on_file"].values()) + 1


@pytest.mark.parametrize("value", CASES)
def test_repeats_each_row_is_the_systems_sentence_and_standing(client, value):
    case, args, saved, reply = repeats_run(client, message(value))
    rows = case["added_by_the_system"]["rows"]
    assert [r["item"] for r in args["rows"]] == [r["item"] for r in rows]
    assert [r["mark"] for r in args["rows"]] == [r["standing"] for r in rows]
    assert [r["what_the_records_show"] for r in args["rows"]] == [r["sentence"] for r in rows]
    table = rows_of(reply)
    assert len(table) == len(rows) and all(len(r) == 5 and not r[1].startswith("-") for r in table)
    assert [r[0] for r in table] == [str(n) for n in range(1, len(rows) + 1)]
    lines = reply.split("\n\n")[0].splitlines()
    assert lines[0] == "Summary" and len(lines) - 1 <= 5 and lines[-1].startswith("Saved: version ")
    assert "Saved:" not in args["summary"] and reply.splitlines()[-1] == "Proposal: " + args["proposal"]


def test_repeats_a_aircraft_the_system_does_not_hold_ends_at_the_read(client):
    test = the_test(AGENT, message('ACF-399'))
    assert step(AGENT).find_aircraft(message('ACF-399')) == 'ACF-399'
    answer = client.get(case_path('ACF-399'), headers=H)
    assert answer.status_code == 404
    assert failures(answer.json()["detail"], test["checks"]) == [], answer.text
    assert "nothing was saved" in answer.json()["detail"].lower()


@pytest.mark.parametrize("sent", ['ACF-302', 'Report the repetitive defects on aircraft ACF-302.', 'aircraft_id: ACF-302', 'aircraft_id ACF-302', '{"aircraft_id": "ACF-302"}', 'Report the repetitive defects on aircraft ACF-302.\naircraft_id: acf-302'])
def test_repeats_the_aircraft_is_found_in_every_shape_the_platform_sends(sent):
    assert step(AGENT).find_aircraft(sent) == 'ACF-302'


@pytest.mark.parametrize("sent, fault", [('Report the repetitive defects on aircraft Fulmar.', 'names no aircraft'), ('Report the repetitive defects on ACF-301 and ACF-302.', 'must name one aircraft')])
def test_repeats_a_message_without_one_aircraft_stops_first(sent, fault):
    assert fault in stopped(step(AGENT).find_aircraft, sent)


def test_repeats_another_aircraft_than_the_one_asked_for_stops(client):
    said = stopped(step(AGENT).checked_read, read(client, case_path(CASES[0])), CASES[1])
    assert "The message names %s and the read is of %s." % (CASES[1], CASES[0]) in said


def test_repeats_a_read_that_does_not_agree_with_itself_stops(client):
    s = step(AGENT)
    case = read(client, case_path(CASES[0]))

    def changed_with(change):
        changed = json.loads(json.dumps(case))
        change(changed["added_by_the_system"])
        return stopped(s.checked_read, changed, CASES[0])

    assert 'has the standing "approved"' in changed_with(lambda w: w["rows"][0].update(standing="approved"))
    assert "the standings by item" in changed_with(lambda w: w["standing_by_item"].update({w["rows"][0]["item"]: "cannot tell" if w["rows"][0]["standing"] != "cannot tell" else 'repetitive'}))
    assert "an item is given twice" in changed_with(lambda w: w["rows"].append(dict(w["rows"][0])))
    assert "it holds no row" in changed_with(lambda w: w.update(rows=[], standing_by_item={}))
    assert "lacks rows" in changed_with(lambda w: w.pop("rows"))
    assert 'does not agree with its span' in changed_with(lambda w: w["rows"][0]["facts"].update(tightest_days=3))


def test_repeats_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(AGENT)
    case, args, saved, _ = repeats_run(client, message(CASES[0]))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = 'for the reliability engineer, repetitive defects to review' if args["proposal"] != 'for the reliability engineer, repetitive defects to review' else 'for the reliability engineer, no repetitive defect'
    assert "does not hold the repetitive defect report that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the repetitive defect report of %s was saved" % CASES[0] in stopped(s.render_reply, case, {"applied": False, "detail": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("sent", [message(CASES[0]), message(CASES[1]), '{"aircraft_id": "%s"} %s' % (CASES[2], CASES[2])])
def test_repeats_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, sent):
    s = step(AGENT)
    files = code_files_of(AGENT)
    found = run(pasted(files["1"], sent, {}, as_json))
    assert found == s.find_aircraft(sent)
    case = read(client, case_path(found))
    args = json.loads(run(pasted(files["2"], sent, {"get_repetitive_defect_report": case, "find_aircraft": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, drafts_path(args["aircraft_id"]), args, "aircraft_id")
    reply = run(pasted(files["3"], sent, {"get_repetitive_defect_report": case, "save_repetitive_defect_report": saved}, as_json))
    assert reply == s.render_reply(case, saved)
