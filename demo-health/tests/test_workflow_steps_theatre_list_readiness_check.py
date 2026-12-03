"""The workflow of Theatre List Readiness Check: its code steps, held to this organisation at organisation date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the inpatient system's
read of a theatre list gives every case with its standing and a sentence for each rule, and code writes the check.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

TL = "theatre-list-readiness-check"
if TL not in FORMS:
    pytest.skip("the workflow folder of Theatre List Readiness Check is not next to this copy of the organisation",
                allow_module_level=True)

LISTS = {"THL-4101": (3, "for the theatre manager, every case ready"),
         "THL-4102": (2, "for the theatre manager, a case not ready"),
         "THL-4103": (2, "for the theatre manager, a case not ready"),
         "THL-4104": (2, "for the theatre manager, a case not ready"),
         "THL-4105": (2, "for the theatre manager, a case the records cannot settle")}


def message(list_id: str) -> str:
    return "Check the readiness of theatre list %s." % list_id


def case_path(list_id: str) -> str:
    return "/inpatient/theatre-lists/%s/readiness" % list_id


def drafts_path(list_id: str) -> str:
    return "/inpatient/theatre-lists/%s/readiness-checks" % list_id


def tl_run(client, sent: str):
    """One run of the workflow on this organisation: steps 2 to 6 of workflow/README.md."""
    s = step(TL)
    asked = s.find_list(sent)
    case = s.checked_read(read(client, case_path(asked)), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, drafts_path(args["list_id"]), args, "list_id")
    return case, args, saved, s.render_reply(case, saved)


def stopped(function, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        function(*args)
    return str(stop.value)


def rows_of(reply: str) -> list:
    return [[c.strip() for c in line.strip("|").split("|")] for line in reply.splitlines() if line.startswith("| ") and line[2].isdigit()]


@pytest.mark.parametrize("list_id", sorted(LISTS))
def test_tl_a_run_passes_the_checks_of_its_test(client, list_id):
    test = the_test(TL, message(list_id))
    case, args, saved, reply = tl_run(client, message(list_id))
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], drafts_path(holds[0]["with"]["list_id"])) == []
    after = read(client, case_path(list_id))
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in case.items() if k != "drafts_on_file"}
    assert after["drafts_on_file"]["theatre_readiness_checks"] == case["drafts_on_file"]["theatre_readiness_checks"] + 1


@pytest.mark.parametrize("list_id", sorted(LISTS))
def test_tl_the_table_has_one_row_for_each_case_and_the_proposal_of_its_marks(client, list_id):
    count, proposal = LISTS[list_id]
    case, args, saved, reply = tl_run(client, message(list_id))
    assert len(args["rows"]) == count and len(rows_of(reply)) == count
    assert [int(r[0]) for r in rows_of(reply)] == list(range(1, count + 1))
    assert [r[1].split(":")[0] for r in rows_of(reply)] == ["Case %d" % n for n in range(1, count + 1)]
    assert all(len(r) == 5 and not r[1].startswith("-") for r in rows_of(reply))
    assert args["proposal"] == proposal and reply.splitlines()[-1] == "Proposal: " + proposal
    assert saved["draft"]["rows"] == args["rows"]
    assert [r["what_the_records_show"] for r in args["rows"]] == [r["sentence"] for r in case["added_by_the_organisation"]["rows"]]


def test_tl_the_summary_names_each_rule_not_met_whole(client):
    *_, args, saved, reply = tl_run(client, message("THL-4104"))
    lines = args["summary"].splitlines()
    assert lines[0] == "THL-4104: Theatre 4, afternoon list of 1 Dec 2026; lead surgeon PRC-202 Dr Maren Holt; 2 cases."
    assert lines[1].startswith("Case 1: PAT-1138 August Harker, a hip replacement, not ready: TR-3 Equipment, not met: ")
    assert "TR-1" not in lines[1] and "delivery is expected on 2 Dec 2026." in lines[1]
    assert lines[2] == "The theatre manager decides whether a case that is not ready stays on the list."
    summary = reply.split("\n\n")[0].splitlines()
    assert summary[0] == "Summary" and summary[-1].startswith("Saved: version ") and len(summary) == 5


def test_tl_a_case_whose_equipment_is_not_stated_cannot_be_told(client):
    *_, args, saved, reply = tl_run(client, message("THL-4105"))
    assert args["rows"][0]["mark"] == "cannot tell"
    assert "does not say what equipment it needs" in args["rows"][0]["what_the_records_show"]
    assert args["summary"].splitlines()[2] == "The theatre manager decides how a case the records cannot settle is dealt with."


def test_tl_a_list_the_system_does_not_hold_ends_at_the_read(client):
    test = the_test(TL, message("THL-4199"))
    assert step(TL).find_list(message("THL-4199")) == "THL-4199"
    answer = client.get(case_path("THL-4199"), headers=H)
    assert answer.status_code == 404
    assert failures(answer.json()["detail"], test["checks"]) == [], answer.text
    assert "nothing was saved" in answer.json()["detail"]


@pytest.mark.parametrize("sent", [
    "THL-4101",
    "Check the readiness of theatre list THL-4101.",
    "list_id: THL-4101",
    "list_id: THL-4101 THL-4101",
    "list_id THL-4101",
    '{"list_id": "THL-4101"}',
    '{"list_id": "THL-4101"} THL-4101',
    "Check the readiness of theatre list thl-4101.",
    "Check the readiness of theatre list THL-4101.\nlist_id: THL-4101",
], ids=["bare", "sentence", "field colon", "field colon twice", "field space", "form JSON", "form JSON and field",
        "lower case", "message and field"])
def test_tl_the_list_is_found_in_every_shape_the_platform_sends(sent):
    assert step(TL).find_list(sent) == "THL-4101"


@pytest.mark.parametrize("sent, fault", [
    ("Check THL-4101 and THL-4102.", "it names THL-4101 and THL-4102."),
    ("Check tomorrow's theatre list.", "The message names no theatre list."),
    ('{"list_id": ""}', "The message names no theatre list."),
    ("", "The message names no theatre list."),
])
def test_tl_a_message_without_one_list_stops_first(sent, fault):
    assert fault in stopped(step(TL).find_list, sent)


def test_tl_another_list_than_the_one_asked_for_stops(client):
    said = stopped(step(TL).checked_read, read(client, case_path("THL-4101")), "THL-4102")
    assert "The message names THL-4102 and the theatre list that was read is THL-4101." in said


def test_tl_a_read_that_does_not_agree_with_itself_stops(client):
    s = step(TL)

    def changed_read(list_id="THL-4101"):
        return json.loads(json.dumps(read(client, case_path(list_id))))

    def rows(case):
        return case["added_by_the_organisation"]["rows"]

    def set_standing(case, n, standing):
        rows(case)[n]["standing"] = standing
        case["added_by_the_organisation"]["standing_by_item"][rows(case)[n]["item"]] = standing

    changed = changed_read()
    rows(changed)[0]["standing"] = "fine"
    assert 'has the standing "fine"' in stopped(s.checked_read, changed, "THL-4101")
    changed = changed_read()
    del rows(changed)[2]
    del changed["added_by_the_organisation"]["standing_by_item"][[k for k in changed["added_by_the_organisation"]["standing_by_item"]][2]]
    assert "the read gives 2 rows and the list holds 3 cases" in stopped(s.checked_read, changed, "THL-4101")
    changed = changed_read()
    changed["added_by_the_organisation"]["standing_by_item"][rows(changed)[1]["item"]] = "not ready"
    assert "the standing of each case is not the standing of its row" in stopped(s.checked_read, changed, "THL-4101")
    changed = changed_read()
    del changed["added_by_the_organisation"]["heading"]
    assert "lacks heading" in stopped(s.checked_read, changed, "THL-4101")
    changed = changed_read("THL-4102")
    set_standing(changed, 1, "ready")
    assert "is ready and its rules give not ready" in stopped(s.checked_read, changed, "THL-4102")
    changed = changed_read("THL-4102")
    rows(changed)[1]["facts"]["rule_measures"][0]["standing"] = "met"
    set_standing(changed, 1, "ready")
    assert "TR-1 of Case 2: PAT-1127 Imogen Thackery, a gallbladder removal is met and the consent form is printed, not signed" \
        in stopped(s.checked_read, changed, "THL-4102")
    changed = changed_read("THL-4103")
    rows(changed)[1]["facts"]["rule_measures"][1]["standing"] = "met"
    set_standing(changed, 1, "ready")
    assert "is met with a pre-assessment 85 days before the day of the list" in stopped(s.checked_read, changed, "THL-4103")
    changed = changed_read("THL-4101")
    rows(changed)[0]["facts"]["rule_measures"][1]["standing"] = "not met"
    set_standing(changed, 0, "not ready")
    assert "is not met with a pre-assessment 84 days before the day of the list" in stopped(s.checked_read, changed, "THL-4101")
    changed = changed_read("THL-4105")
    rows(changed)[0]["facts"]["rule_measures"][2]["standing"] = "met"
    set_standing(changed, 0, "ready")
    assert "is met and the case does not say what equipment it needs" in stopped(s.checked_read, changed, "THL-4105")
    changed = changed_read("THL-4104")
    rows(changed)[0]["sentence"] = "Everything is in place."
    assert "does not hold each rule's sentence" in stopped(s.checked_read, changed, "THL-4104")


def test_tl_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(TL)
    case, args, saved, _ = tl_run(client, message("THL-4101"))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the theatre manager, a case not ready"
    assert "does not hold the check that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the readiness check of THL-4101 was saved" in stopped(s.render_reply, case, {"applied": False, "message": "refused"})


def test_tl_the_clock_finds_the_lists_of_the_next_day(client):
    found = client.get("/inpatient/theatre-lists?list_date=2026-12-01", headers=H).json()
    assert [x["id"] for x in found["items"]] == sorted(LISTS)
    assert client.get("/inpatient/theatre-lists?list_date=2026-12-02", headers=H).json()["count"] == 0


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("sent", [message("THL-4102"), message("THL-4105"), '{"list_id": "THL-4104"} THL-4104'])
def test_tl_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, sent):
    s = step(TL)
    files = code_files_of(TL)
    found = run(pasted(files["1"], sent, {}, as_json))
    assert found == s.find_list(sent)
    case = read(client, case_path(found))
    args = json.loads(run(pasted(files["2"], sent, {"get_theatre_list_readiness": case, "find_the_list": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, drafts_path(args["list_id"]), args, "list_id")
    reply = run(pasted(files["3"], sent, {"get_theatre_list_readiness": case, "save_theatre_readiness_check": saved}, as_json))
    assert reply == s.render_reply(case, saved)
