"""The workflow of Medical Device Recall Check: its code steps, held to this organisation at organisation date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the quality system's read
of a recall notice gives every device of its model with its standing and sentence, and code writes the check.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

DR = "medical-device-recall-check"
if DR not in FORMS:
    pytest.skip("the workflow folder of Medical Device Recall Check is not next to this copy of the organisation",
                allow_module_level=True)

NOTICES = {"RCL-7701": (["not affected", "not affected"], "for the medical devices officer, nothing held is affected"),
           "RCL-7702": (["affected", "affected", "affected", "not affected"],
                        "for the medical devices officer, affected devices to act on"),
           "RCL-7703": (["affected, on loan", "not affected"], "for the medical devices officer, affected devices to act on"),
           "RCL-7704": (["not affected", "cannot tell"], "for the medical devices officer, serial numbers to find first")}


def message(nid: str) -> str:
    return "Check the device recall notice %s." % nid


def case_path(nid: str) -> str:
    return "/quality/recall-notices/%s/recall-check" % nid


def drafts_path(nid: str) -> str:
    return "/quality/recall-notices/%s/recall-checks" % nid


def dr_run(client, sent: str):
    s = step(DR)
    asked = s.find_notice(sent)
    case = s.checked_read(read(client, case_path(asked)), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, drafts_path(args["notice_id"]), args, "notice_id")
    return case, args, saved, s.render_reply(case, saved)


def stopped(function, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        function(*args)
    return str(stop.value)


def rows_of(reply: str) -> list:
    return [[c.strip() for c in line.strip("|").split("|")] for line in reply.splitlines() if line.startswith("| ") and line[2].isdigit()]


@pytest.mark.parametrize("nid", sorted(NOTICES))
def test_dr_a_run_passes_the_checks_of_its_test(client, nid):
    marks, proposal = NOTICES[nid]
    test = the_test(DR, message(nid))
    case, args, saved, reply = dr_run(client, message(nid))
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and holds[0]["with"]["notice_id"] == nid and record_holds(client, holds[0], drafts_path(nid)) == []
    rows = rows_of(reply)
    assert [r[4] for r in rows] == marks and [int(r[0]) for r in rows] == list(range(1, len(marks) + 1))
    assert args["proposal"] == proposal and reply.splitlines()[-1] == "Proposal: " + proposal
    assert saved["draft"]["rows"] == args["rows"] and all(len(r) == 5 for r in rows)


def test_dr_a_notice_that_arrives_is_checked_from_the_arrivals_message(client):
    for marks, proposal in ((["not affected", "affected"], "for the medical devices officer, affected devices to act on"),
                            (["not affected", "not affected"], "for the medical devices officer, nothing held is affected"),
                            (["affected", "cannot tell"], "for the medical devices officer, affected devices to act on")):
        made = client.post("/admin/simulate/recall-notice", headers=H).json()
        case, args, saved, reply = dr_run(client, made["message"])
        assert case["id"] == made["item_id"] and [r["mark"] for r in args["rows"]] == marks and args["proposal"] == proposal


def test_dr_the_summary_names_each_affected_device_the_action_asked_and_who_decides(client):
    *_, args, saved, reply = dr_run(client, message("RCL-7703"))
    lines = args["summary"].splitlines()
    assert lines[0].startswith("Recall notice RCL-7703 from Brenmoor, issued on 28 Nov 2026 and received on 29 Nov 2026")
    assert "on loan to Port Ilvane Hospice since 2 Nov 2026, outside the hospital" in lines[1]
    assert lines[2] == ('The notice asks: "Replace the collection jar seal of each unit in the range with the seal sent by '
                        'the maker."')
    assert lines[3] == "The medical devices officer decides how each affected device on loan is got back or checked where it is."
    *_, args, saved, reply = dr_run(client, message("RCL-7701"))
    assert args["summary"].splitlines()[1] == "No device the register holds is in the notice's range, by the system's measure."
    assert args["summary"].splitlines()[3] == "The medical devices officer signs off the notice as checked."


def test_dr_a_notice_the_system_does_not_hold_ends_at_the_read(client):
    test = the_test(DR, message("RCL-7799"))
    answer = client.get(case_path("RCL-7799"), headers=H)
    assert answer.status_code == 404
    assert failures(answer.json()["detail"], test["checks"]) == [], answer.text


@pytest.mark.parametrize("sent", [
    "RCL-7702", "rcl-7702", message("RCL-7702"), "notice_id: RCL-7702", "notice_id RCL-7702", '{"notice_id": "RCL-7702"}',
    '{"notice_id": "RCL-7702"} RCL-7702', message("RCL-7702") + "\nnotice_id: RCL-7702",
], ids=["alone", "lower case", "sentence", "field colon", "field space", "form JSON", "form JSON and field", "message and field"])
def test_dr_the_notice_is_found_in_every_shape_the_platform_sends(sent):
    assert step(DR).find_notice(sent) == "RCL-7702"


@pytest.mark.parametrize("sent, fault", [
    ("Check RCL-7701 and RCL-7702.", "it names RCL-7701 and RCL-7702."),
    ("Check the latest recall notice.", "The message names no recall notice."),
    ('{"notice_id": ""}', "The message names no recall notice."),
])
def test_dr_a_message_without_one_notice_stops_first(sent, fault):
    assert fault in stopped(step(DR).find_notice, sent)


def test_dr_a_read_that_does_not_agree_with_itself_stops(client):
    s = step(DR)

    def changed_read(nid):
        return json.loads(json.dumps(read(client, case_path(nid))))

    def set_standing(case, n, standing):
        row = case["added_by_the_organisation"]["rows"][n]
        row["standing"] = standing
        case["added_by_the_organisation"]["standing_by_item"][row["item"]] = standing

    assert "The message names RCL-7701 and the recall notice that was read is RCL-7702." in stopped(
        s.checked_read, read(client, case_path("RCL-7702")), "RCL-7701")
    changed = changed_read("RCL-7702")
    set_standing(changed, 3, "affected")
    assert "is affected and its facts give not affected" in stopped(s.checked_read, changed, "RCL-7702")
    changed = changed_read("RCL-7702")
    set_standing(changed, 2, "not affected")
    assert "VM5-04250 is not affected and its facts give affected" in stopped(s.checked_read, changed, "RCL-7702")
    changed = changed_read("RCL-7703")
    set_standing(changed, 0, "affected")
    assert "is affected and its facts give affected, on loan" in stopped(s.checked_read, changed, "RCL-7703")
    changed = changed_read("RCL-7704")
    set_standing(changed, 1, "not affected")
    assert "is not affected and its facts give cannot tell" in stopped(s.checked_read, changed, "RCL-7704")
    changed = changed_read("RCL-7701")
    changed["serial_to"] = "IP3-0999"
    assert "is not one range of one model" in stopped(s.checked_read, changed, "RCL-7701")
    changed = changed_read("RCL-7701")
    set_standing(changed, 0, "recalled")
    assert 'has the standing "recalled"' in stopped(s.checked_read, changed, "RCL-7701")


def test_dr_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(DR)
    case, args, saved, _ = dr_run(client, message("RCL-7702"))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the medical devices officer, nothing held is affected"
    assert "does not hold the check that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the device recall check of RCL-7702 was saved" in stopped(s.render_reply, case, {"applied": False})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("nid", ["RCL-7702", "RCL-7704"])
def test_dr_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, nid):
    s = step(DR)
    files = code_files_of(DR)
    sent = message(nid)
    found = run(pasted(files["1"], sent, {}, as_json))
    assert found == s.find_notice(sent)
    case = read(client, case_path(found))
    args = json.loads(run(pasted(files["2"], sent, {"get_device_recall_check": case, "find_the_notice": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, drafts_path(found), args, "notice_id")
    reply = run(pasted(files["3"], sent, {"get_device_recall_check": case, "save_device_recall_check": saved}, as_json))
    assert reply == s.render_reply(case, saved)
