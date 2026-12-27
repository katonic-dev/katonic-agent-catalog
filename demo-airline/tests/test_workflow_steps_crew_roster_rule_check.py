"""The workflow of Crew Roster Rule Check: its code steps, held to this company at company date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the crew system's
read gives every row with its standing, sentence and source, and code writes the roster rule check.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test, workflow

AGENT = "crew-roster-rule-check"
if AGENT not in FORMS:
    pytest.skip("the workflow folder of Crew Roster Rule Check is not next to this copy of the company", allow_module_level=True)

CASES = ('2027-01', '2026-12', '2027-02')


def message(value: str) -> str:
    return 'Check the draft roster for %s.' % value


def case_path(value: str) -> str:
    return '/crew/roster-months/%s/rule-check' % value


def drafts_path(value: str) -> str:
    return '/crew/roster-months/%s/rule-checks' % value


def roster_run(client, sent: str):
    """One run of the workflow on this company: steps 2 to 6 of workflow/README.md."""
    s = step(AGENT)
    asked = s.find_month(sent)
    case = s.checked_read(read(client, case_path(asked)), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, drafts_path(args["month"]), args, "month")
    return case, args, saved, s.render_reply(case, saved)


def stopped(function, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        function(*args)
    return str(stop.value)


def rows_of(reply: str) -> list:
    return [[c.strip() for c in line.strip("|").split("|")] for line in reply.splitlines() if line.startswith("| ") and line[2].isdigit()]


@pytest.mark.parametrize("value", CASES)
def test_roster_a_run_passes_the_checks_of_its_test(client, value):
    test = the_test(AGENT, message(value))
    case, args, saved, reply = roster_run(client, message(value))
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], drafts_path(holds[0]["with"]["month"])) == []
    after = read(client, case_path(value))
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in case.items() if k != "drafts_on_file"}
    assert sum(after["drafts_on_file"].values()) == sum(case["drafts_on_file"].values()) + 1


@pytest.mark.parametrize("value", CASES)
def test_roster_each_row_is_the_systems_sentence_and_standing(client, value):
    case, args, saved, reply = roster_run(client, message(value))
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


def test_roster_the_reply_on_a_published_roster_agrees_with_its_headline(client):
    """The Saved line speaks of the check and not of the roster, so it is true of a published roster too."""
    s = step(AGENT)
    _, before, _, _ = roster_run(client, message("2027-01"))
    body = {"draft_version": 1, "published_by": "Maren Oakhurst"}
    assert client.post("/crew/roster-months/2027-01/publication", json=body, headers=H).status_code == 200
    _, args, _, reply = roster_run(client, message("2027-01"))
    assert args["rows"] == before["rows"] and args["proposal"] == before["proposal"]
    assert "The crew planning manager decides what is changed on the roster and when it is published" in reply
    assert "published by Maren Oakhurst on 30 Nov 2026" in reply.splitlines()[1]
    assert "Saved: version 2 as a draft roster rule check. This check changes and publishes nothing." in reply.splitlines()
    assert "unpublished" not in reply and "not yet published" not in reply
    assert s.SAVED in (workflow(AGENT).parent / "instructions.md").read_text(encoding="utf-8")


def test_roster_a_month_the_system_does_not_hold_ends_at_the_read(client):
    test = the_test(AGENT, message('2027-06'))
    assert step(AGENT).find_month(message('2027-06')) == '2027-06'
    answer = client.get(case_path('2027-06'), headers=H)
    assert answer.status_code == 404
    assert failures(answer.json()["detail"], test["checks"]) == [], answer.text
    assert "nothing was saved" in answer.json()["detail"].lower()


@pytest.mark.parametrize("sent", ['2027-01', 'Check the draft roster for 2027-01.', 'month: 2027-01', 'month 2027-01', '{"month": "2027-01"}', 'Check the draft roster for Jan 2027.', 'Check the draft roster for January 2027.\nmonth: 2027-01'])
def test_roster_the_month_is_found_in_every_shape_the_platform_sends(sent):
    assert step(AGENT).find_month(sent) == '2027-01'


@pytest.mark.parametrize("sent, fault", [('Check the draft roster for 2027-01 and 2027-02.', 'must name one month')])
def test_roster_a_message_without_one_month_stops_first(sent, fault):
    assert fault in stopped(step(AGENT).find_month, sent)


def test_roster_another_month_than_the_one_asked_for_stops(client):
    said = stopped(step(AGENT).checked_read, read(client, case_path(CASES[0])), CASES[1])
    assert "The message names %s and the read is of %s." % (CASES[1], CASES[0]) in said


def test_roster_a_read_that_does_not_agree_with_itself_stops(client):
    s = step(AGENT)
    case = read(client, case_path(CASES[0]))

    def changed_with(change):
        changed = json.loads(json.dumps(case))
        change(changed["added_by_the_system"])
        return stopped(s.checked_read, changed, CASES[0])

    assert 'has the standing "approved"' in changed_with(lambda w: w["rows"][0].update(standing="approved"))
    assert "the standings by item" in changed_with(lambda w: w["standing_by_item"].update({w["rows"][0]["item"]: "cannot tell" if w["rows"][0]["standing"] != "cannot tell" else 'within limits'}))
    assert "an item is given twice" in changed_with(lambda w: w["rows"].append(dict(w["rows"][0])))
    assert "it holds no row" in changed_with(lambda w: w.update(rows=[], standing_by_item={}))
    assert "lacks rows" in changed_with(lambda w: w.pop("rows"))
    assert 'does not agree with its planned duties' in changed_with(lambda w: w["rows"][0]["facts"].update(longest_duty_minutes=800))


def test_roster_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(AGENT)
    case, args, saved, _ = roster_run(client, message(CASES[0]))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = 'for the crew planning manager, planned duties over a limit to change' if args["proposal"] != 'for the crew planning manager, planned duties over a limit to change' else 'for the crew planning manager, every crew member within limits'
    assert "does not hold the roster rule check that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the roster rule check of %s was saved" % CASES[0] in stopped(s.render_reply, case, {"applied": False, "detail": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("sent", [message(CASES[0]), message(CASES[1]), '{"month": "%s"} %s' % (CASES[2], CASES[2])])
def test_roster_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, sent):
    s = step(AGENT)
    files = code_files_of(AGENT)
    found = run(pasted(files["1"], sent, {}, as_json))
    assert found == s.find_month(sent)
    case = read(client, case_path(found))
    args = json.loads(run(pasted(files["2"], sent, {"get_roster_rule_check": case, "find_month": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, drafts_path(args["month"]), args, "month")
    reply = run(pasted(files["3"], sent, {"get_roster_rule_check": case, "save_roster_rule_check": saved}, as_json))
    assert reply == s.render_reply(case, saved)


def test_roster_an_empty_field_reads_the_month_after(client):
    s = step(AGENT)
    assert s.find_month(message("")) == "next"
    case = s.checked_read(read(client, case_path("next")), "next")
    assert case["id"] == "2026-12"
    assert s.save_body(case)["month"] == "2026-12"
