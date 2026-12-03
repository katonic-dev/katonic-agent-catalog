"""The workflow of Vegetation Work Prioritisation: its code steps, held to this utility at utility date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the assets system's read
of a vegetation patrol gives every span measured, its rule, its standing and its rank, and code writes the cutting list.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

VG = "vegetation-work-prioritisation"
if VG not in FORMS:
    pytest.skip("the workflow folder of Vegetation Work Prioritisation is not next to this copy of the utility", allow_module_level=True)

PATROLS = ("VGP-2101", "VGP-2102", "VGP-2103", "VGP-2104")
MESSAGE = "Prioritise the vegetation work of patrol %s."


def vg_run(client, patrol_id: str, case=None):
    """One run of the workflow on this utility: steps 2 to 6 of workflow/README.md."""
    s = step(VG)
    asked = s.find_patrol_id(MESSAGE % patrol_id)
    case = s.checked_read(case or read(client, "/assets/vegetation-patrols/%s" % asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, "/assets/vegetation-patrols/%s/cutting-lists" % asked, args, "patrol_id")
    return case, args, saved, s.render_reply(case, saved)


@pytest.mark.parametrize("patrol_id", PATROLS)
def test_vg_a_run_passes_the_checks_of_its_test(client, patrol_id):
    test = the_test(VG, MESSAGE % patrol_id)
    before = read(client, "/assets/vegetation-patrols/%s" % patrol_id)
    case, args, saved, reply = vg_run(client, patrol_id)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], "/assets/vegetation-patrols/%s/cutting-lists" % patrol_id) == []
    after = read(client, "/assets/vegetation-patrols/%s" % patrol_id)
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


@pytest.mark.parametrize("patrol_id, order", [
    ("VGP-2101", [("1", "SPN-1312", "priority 3"), ("2", "SPN-1313", "priority 3"), ("-", "SPN-1311", "no cut needed"), ("-", "SPN-1314", "no cut needed")]),
    ("VGP-2102", [("1", "SPN-1111", "priority 1"), ("2", "SPN-1112", "priority 1"), ("3", "SPN-1113", "priority 2"), ("-", "SPN-1114", "no cut needed")]),
    ("VGP-2103", [("1", "SPN-1211", "priority 1"), ("2", "SPN-1212", "priority 2"), ("3", "SPN-1213", "priority 2"), ("4", "SPN-1214", "priority 3")]),
    ("VGP-2104", [("1", "SPN-1221", "priority 2"), ("-", "SPN-1223", "no cut needed"), ("-", "SPN-1222", "cannot be told")])])
def test_vg_the_save_holds_one_row_for_each_span_in_the_cutting_order(client, patrol_id, order):
    case, args, saved, reply = vg_run(client, patrol_id)
    rows = saved["draft"]["rows"]
    assert [(r["rank"], r["span_id"], r["mark"]) for r in rows] == order
    assert saved["draft"]["drafted_by"] == "Vegetation Work Prioritisation (workflow form)"
    assert saved["draft"]["summary"] == args["summary"] and len(args["summary"].splitlines()) == 5
    table = [line for line in reply.splitlines() if line.startswith("| ") and not line.startswith("| Rank")]
    assert len(table) == len(order) and all(not line.split("|")[2].strip().startswith("-") for line in table)


def test_vg_a_fault_before_the_24_months_is_named_and_lifts_nothing(client):
    *_, args, saved, reply = vg_run(client, "VGP-2103")
    row = args["rows"][2]
    assert row["span_id"] == "SPN-1213" and row["rule"] == "VG-3" and row["source"] == "VGP-2103; VFT-3103"
    assert "Not counted, before the 24 months: VFT-3103 on 31 May 2024." in row["what_the_records_show"]


@pytest.mark.parametrize("message", ["VGP-2104", "Please rank VGP-2104 for cutting.", "patrol_id: VGP-2104", "patrol_id VGP-2104",
                                     '{"patrol_id": "VGP-2104"}', "Prioritise the vegetation work of patrol VGP-2104. VGP-2104"])
def test_vg_the_first_step_reads_the_id_in_every_shape(message):
    assert step(VG).find_patrol_id(message) == "VGP-2104"


@pytest.mark.parametrize("message, fault", [("Rank the Tanner Row spans.", "It names none."),
                                            ("Compare VGP-2101 with VGP-2102.", "It names VGP-2101, VGP-2102.")])
def test_vg_a_message_without_one_patrol_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(VG).find_patrol_id(message)
    assert fault in str(stop.value) and "Nothing was ranked or saved." in str(stop.value)


def test_vg_a_patrol_the_system_does_not_hold_ends_at_the_read(client):
    answer = client.get("/assets/vegetation-patrols/VGP-2199", headers=H)
    assert answer.status_code == 404 and "No vegetation patrol with id VGP-2199" in answer.text and "nothing was saved" in answer.text


def test_vg_another_patrol_than_the_one_asked_for_stops(client):
    with pytest.raises(SystemExit) as stop:
        step(VG).checked_read(read(client, "/assets/vegetation-patrols/VGP-2101"), "VGP-2102")
    assert "The message names VGP-2102 and the patrol that was read is VGP-2101." in str(stop.value)


def test_vg_a_read_whose_ranks_do_not_agree_stops(client):
    case = read(client, "/assets/vegetation-patrols/VGP-2103")
    case["added_by_the_utility"]["span_measures"][1]["rank"] = 3
    with pytest.raises(SystemExit) as stop:
        step(VG).checked_read(case, "VGP-2103")
    assert "in the order 1, 2, 3" in str(stop.value)
    case = read(client, "/assets/vegetation-patrols/VGP-2103")
    case["added_by_the_utility"]["span_measures"].pop()
    with pytest.raises(SystemExit) as stop:
        step(VG).checked_read(case, "VGP-2103")
    assert "one measure for each span" in str(stop.value)


def test_vg_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(VG)
    case, args, saved, _ = vg_run(client, "VGP-2102")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["rows"][0]["mark"] = "priority 2"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, changed)
    assert "does not hold the list that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, {"applied": False, "message": "refused"})
    assert "did not say that the cutting list of VGP-2102 was saved" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("patrol_id", ["VGP-2103", "VGP-2104"])
def test_vg_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, patrol_id):
    s = step(VG)
    message = MESSAGE % patrol_id
    files = code_files_of(VG)
    found = run(pasted(files["1"], "", {"trigger.patrol_id": patrol_id}, as_json))
    assert found == patrol_id
    assert run(pasted(files["1"], message, {}, as_json)) == patrol_id
    case = read(client, "/assets/vegetation-patrols/%s" % patrol_id)
    args = json.loads(run(pasted(files["2"], message, {"get_vegetation_patrol": case, "find_the_patrol": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, patrol_id))
    saved = save(client, "/assets/vegetation-patrols/%s/cutting-lists" % patrol_id, args, "patrol_id")
    reply = run(pasted(files["3"], message, {"get_vegetation_patrol": case, "save_cutting_list": saved}, as_json))
    assert reply == s.render_reply(case, saved)
