"""The workflow of Work Order Enrichment: its code steps, held to this utility at utility date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the assets system's
read of a work order gives every point with its standing and sentence, and code writes the summary.
"""
import copy
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

WOE = "work-order-enrichment"
if WOE not in FORMS:
    pytest.skip("the workflow folder of Work Order Enrichment is not next to this copy of the utility", allow_module_level=True)

WORK_ORDERS = ("WO-9001", "WO-9002", "WO-9003", "WO-9004", "WO-9005")
MESSAGE = "Prepare the summary of work order %s."


def woe_run(client, work_order_id: str):
    """One run of the workflow on this utility: steps 2 to 6 of workflow/README.md."""
    s = step(WOE)
    asked = s.find_work_order_id(MESSAGE % work_order_id)
    case = s.checked_read(read(client, "/assets/work-orders/%s" % asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, "/assets/work-orders/%s/summaries" % asked, args, "work_order_id")
    return case, args, saved, s.render_reply(case, saved)


def stop_of(call, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        call(*args)
    return str(stop.value)


@pytest.mark.parametrize("work_order_id", WORK_ORDERS)
def test_woe_a_run_passes_the_checks_of_its_test(client, work_order_id):
    test = the_test(WOE, MESSAGE % work_order_id)
    before = read(client, "/assets/work-orders/%s" % work_order_id)
    case, args, saved, reply = woe_run(client, work_order_id)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], "/assets/work-orders/%s/summaries" % work_order_id) == []
    latest = read(client, "/assets/work-orders/%s/summaries" % work_order_id)["items"][-1]
    assert latest["rows"] == args["rows"] and latest["summary"] == args["summary"]
    assert latest["drafted_by"] == "Work Order Enrichment (workflow form)" and "Saved: version %d " % latest["version"] in reply
    after = read(client, "/assets/work-orders/%s" % work_order_id)
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_woe_one_row_for_each_point_in_the_systems_order_with_its_standing(client):
    for work_order_id in WORK_ORDERS:
        case, args, *_ = woe_run(client, work_order_id)
        points = case["added_by_the_utility"]["points_worked_out"]
        assert [(r["number"], r["mark"]) for r in args["rows"]] == [(n, p["standing"]) for n, p in enumerate(points, start=1)]
        assert all(p["sentence"] in r["what_the_record_shows"] for r, p in zip(args["rows"], points))


def test_woe_the_pole_gives_its_register_record_and_the_earlier_work_its_crews_notes(client):
    *_, args, saved, reply = woe_run(client, "WO-9001")
    asset, earlier = args["rows"][0], args["rows"][-1]
    assert "Record: wood, 11 m, installed 1987, at Cooper's Yard; the register's note: Condition poor at the inspection of 9 Jun 2026" \
        in asset["what_the_record_shows"] and asset["source"] == "PL-3307; WO-9001"
    assert earlier["finding"] == "Earlier work orders" and earlier["source"] == "WO-9011; WO-9012"
    assert "WO-9011: Cross-arm weathered at the east end" in earlier["what_the_record_shows"]
    assert "Regrowth expected" in earlier["what_the_record_shows"]


def test_woe_the_cause_of_the_outage_it_came_from_is_never_the_reason_for_the_work(client):
    *_, args, saved, reply = woe_run(client, "WO-9001")
    assert "WO-9001 was raised from OUT-7004" in reply
    assert "branch on the overhead line" not in reply.lower()


def test_woe_a_short_material_gives_the_stock_at_each_depot_and_counts_none_for_the_crews_depot(client):
    *_, args, saved, reply = woe_run(client, "WO-9003")
    row = [r for r in args["rows"] if r["finding"] == "Materials"][0]
    assert row["mark"] == "not met" and row["source"] == "MAT-14"
    assert "short by 1. Stock of MAT-14 at each depot: Port Ilvane 0, Marlow Reach 0, Tallowby 0; stock at another depot is not " \
           "counted for the Marlow Reach depot." in row["what_the_record_shows"]


def test_woe_a_crew_that_lacks_a_skill_names_it(client):
    *_, args, saved, reply = woe_run(client, "WO-9002")
    row = [r for r in args["rows"] if r["finding"] == "Crew skills"][0]
    assert row["mark"] == "not met" and row["source"] == "CRW-22"
    assert row["what_the_record_shows"].endswith("Skills the crew lacks: transformer fitting.")
    assert [r["source"] for r in args["rows"] if r["finding"] == "Switching plan"] == ["SWP-8002"]


def test_woe_an_asset_no_register_holds_goes_back_to_the_requester(client):
    *_, args, saved, reply = woe_run(client, "WO-9004")
    assert args["rows"][0]["mark"] == "disagree" and args["proposal"] == "back to the requester"
    assert "The work order goes back to the requester first, on the asset." in args["summary"]


def test_woe_a_work_order_that_arrives_by_the_event_has_every_point_ready(client):
    made = client.post("/admin/simulate/work-order", headers=H).json()
    *_, args, saved, reply = woe_run(client, made["item_id"])
    assert {r["mark"] for r in args["rows"]} == {"ready"} and args["proposal"] == "for the planner, ready to schedule"


def test_woe_a_work_order_the_system_does_not_hold_ends_at_the_read(client):
    """Test 7 of tests.yaml: the Tool step's read fails with the system's own words and the run ends before any save."""
    test = the_test(WOE, MESSAGE % "WO-9099")
    answer = client.get("/assets/work-orders/WO-9099", headers=H)
    assert answer.status_code == 404 and "No work order with id WO-9099" in answer.text and "nothing was saved" in answer.text
    assert failures(answer.json()["detail"], test["checks"]) == []


@pytest.mark.parametrize("message, fault", [("Prepare the summary of the cross-arm job at Cooper's Yard.", "It names none."),
                                            ("Compare WO-9001 with WO-9002.", "It names WO-9001, WO-9002.")])
def test_woe_a_message_without_one_work_order_id_stops_first(message, fault):
    said = stop_of(step(WOE).find_work_order_id, message)
    assert fault in said and said.endswith("Nothing was prepared or saved.")


def test_woe_the_same_id_in_the_message_and_the_form_is_one_id():
    assert step(WOE).find_work_order_id("Prepare the summary of work order WO-9001. WO-9001") == "WO-9001"


def test_woe_another_work_order_than_the_one_asked_for_stops(client):
    said = stop_of(step(WOE).checked_read, read(client, "/assets/work-orders/WO-9001"), "WO-9002")
    assert "The message names WO-9002 and the work order that was read is WO-9001." in said


def test_woe_a_read_that_lacks_a_part_or_gives_a_standing_outside_the_marks_stops(client):
    s = step(WOE)
    case = read(client, "/assets/work-orders/WO-9001")
    short = copy.deepcopy(case)
    del short["added_by_the_utility"]["points_worked_out"]
    assert "lacks points_worked_out" in stop_of(s.checked_read, short, "WO-9001")
    none = copy.deepcopy(case)
    none["added_by_the_utility"]["points_worked_out"] = []
    assert "gives no point worked out" in stop_of(s.checked_read, none, "WO-9001")
    odd = copy.deepcopy(case)
    odd["added_by_the_utility"]["points_worked_out"][1]["standing"] = "partly met"
    assert "not one of the five marks: crew skills." in stop_of(s.checked_read, odd, "WO-9001")


def test_woe_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(WOE)
    case, args, saved, _ = woe_run(client, "WO-9001")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the planner, ready to schedule"
    assert "does not hold the summary that was built" in stop_of(s.render_reply, case, changed)
    said = stop_of(s.render_reply, case, {"applied": False, "message": "refused"})
    assert "did not say that the summary of WO-9001 was saved" in said and "refused" in said


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("work_order_id", ["WO-9001", "WO-9003", "WO-9004"])
def test_woe_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, work_order_id):
    s = step(WOE)
    message = MESSAGE % work_order_id
    files = code_files_of(WOE)
    found = run(pasted(files["1"], "", {"trigger.work_order_id": work_order_id}, as_json))
    assert found == work_order_id
    assert run(pasted(files["1"], message, {}, as_json)) == work_order_id
    case = read(client, "/assets/work-orders/%s" % work_order_id)
    args = json.loads(run(pasted(files["2"], message, {"get_work_order": case, "find_the_work_order": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, work_order_id))
    saved = save(client, "/assets/work-orders/%s/summaries" % work_order_id, args, "work_order_id")
    reply = run(pasted(files["3"], message, {"get_work_order": case, "save_work_order_summary": saved}, as_json))
    assert reply == s.render_reply(case, saved)
