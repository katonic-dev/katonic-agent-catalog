"""The workflow of Outage Triage: its code steps, held to this utility at utility date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the outage system's
read gives every finding, and code writes the triage.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

OT = "outage-triage"
if OT not in FORMS:
    pytest.skip("the workflow folder of Outage Triage is not next to this copy of the utility", allow_module_level=True)

OUTAGES = ("OUT-7001", "OUT-7002", "OUT-7003")


def ot_run(client, outage_id: str):
    """One run of the workflow on this utility: steps 2 to 6 of workflow/README.md."""
    s = step(OT)
    asked = s.find_outage_id("Triage outage %s." % outage_id)
    case = s.checked_read(read(client, "/outage/outages/%s/triage" % asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, "/outage/outages/%s/triages" % asked, args, "outage_id")
    return case, args, saved, s.render_reply(case, saved)


@pytest.mark.parametrize("outage_id", OUTAGES)
def test_ot_a_run_passes_the_checks_of_its_test(client, outage_id):
    test = the_test(OT, "Triage outage %s." % outage_id)
    before = read(client, "/outage/outages/%s" % outage_id)
    case, args, saved, reply = ot_run(client, outage_id)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], "/outage/outages/%s/triages" % outage_id) == []
    after = read(client, "/outage/outages/%s" % outage_id)
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_ot_every_life_support_customer_has_a_row_of_its_own_with_its_calls(client):
    *_, args, saved, reply = ot_run(client, "OUT-7001")
    rows = [r for r in args["rows"] if r["finding"] == "Registered for life support"]
    assert [r["source"] for r in rows] == ["UP-4105; CALL-7102; CALL-7108", "UP-4117; CALL-7109"]
    assert "behind TX-622" in rows[0]["what_the_record_shows"] and "07:24 (CALL-7108)" in rows[0]["what_the_record_shows"]


def test_ot_the_transformers_not_counted_are_never_added_to_the_count(client):
    case, args, saved, reply = ot_run(client, "OUT-7001")
    assert "412 customers" in reply and "500" not in reply
    row = [r for r in args["rows"] if r["finding"] == "On the same feeder, not counted"][0]
    assert row["mark"] == "checked" and row["source"] == "TX-624"


def test_ot_a_call_and_a_meter_that_disagree_are_both_stated_and_neither_is_chosen(client):
    *_, args, saved, reply = ot_run(client, "OUT-7002")
    rows = [r for r in args["rows"] if r["mark"] == "disagree"]
    assert len(rows) == 1 and rows[0]["source"] == "CALL-7111; MEV-5505"
    assert "neither is chosen" in rows[0]["what_the_record_shows"]
    assert args["likely_devices"] == ["TX-631"]


def test_ot_a_single_premises_names_no_likely_device_and_no_customer_off_supply(client):
    *_, args, saved, reply = ot_run(client, "OUT-7003")
    assert args["likely_devices"] == [] and args["proposal"] == "for the control room, a single premises"
    assert [r["mark"] for r in args["rows"]] == ["checked", "disagree", "checked", "nothing found"]


def test_ot_a_water_outage_names_the_priority_customer_and_does_not_look_for_device_events(client):
    """Not a test of tests.yaml: the water outage OUT-7006 can be triaged by hand from the form."""
    *_, args, saved, reply = ot_run(client, "OUT-7006")
    assert [r["finding"] for r in args["rows"]] == ["Calls in water supply zone WZ-21", "Priority customer",
                                                     "Meters with no event", "Device events not looked for"]
    assert args["rows"][-1]["mark"] == "not checked" and args["likely_devices"] == ["WM-804"]


def test_ot_an_outage_that_arrives_by_the_event_reads_as_a_single_premises(client):
    """The arrival outage comes from one call at one premises. The run reads it as a single premises."""
    made = client.post("/admin/simulate/outage", headers=H).json()
    *_, args, saved, reply = ot_run(client, made["item_id"])
    assert args["proposal"] == "for the control room, a single premises" and args["likely_devices"] == []


def test_ot_an_outage_with_no_call_stops_before_the_save(client):
    s = step(OT)
    with pytest.raises(SystemExit) as stop:
        s.checked_read(read(client, "/outage/outages/OUT-7005/triage"), "OUT-7005")
    assert "No call is recorded on OUT-7005." in str(stop.value) and "Nothing was prepared or saved." in str(stop.value)
    assert read(client, "/outage/outages/OUT-7005/triages")["items"] == []


@pytest.mark.parametrize("message, fault", [("Triage the outage on Kiln Street.", "It names none."),
                                            ("Compare OUT-7001 with OUT-7002.", "It names OUT-7001, OUT-7002.")])
def test_ot_a_message_without_one_outage_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(OT).find_outage_id(message)
    assert fault in str(stop.value)


def test_ot_the_same_id_in_the_message_and_the_form_is_one_id():
    assert step(OT).find_outage_id("Triage outage OUT-7001. OUT-7001") == "OUT-7001"


def test_ot_an_outage_the_system_does_not_hold_ends_at_the_read(client):
    """Test 5 of tests.yaml: the Tool step's read fails with the system's own words and the run ends before any save."""
    answer = client.get("/outage/outages/OUT-7099/triage", headers=H)
    assert answer.status_code == 404 and "No outage with id OUT-7099" in answer.text and "nothing was saved" in answer.text


def test_ot_another_outage_than_the_one_asked_for_stops(client):
    with pytest.raises(SystemExit) as stop:
        step(OT).checked_read(read(client, "/outage/outages/OUT-7001/triage"), "OUT-7002")
    assert "The message names OUT-7002 and the outage that was read is OUT-7001." in str(stop.value)


def test_ot_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(OT)
    case, args, saved, _ = ot_run(client, "OUT-7001")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["likely_devices"] = []
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, changed)
    assert "does not hold the triage that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, {"applied": False, "message": "refused"})
    assert "did not say that the triage of OUT-7001 was saved" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("outage_id", ["OUT-7001", "OUT-7002"])
def test_ot_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, outage_id):
    s = step(OT)
    message = "Triage outage %s." % outage_id
    files = code_files_of(OT)
    found = run(pasted(files["1"], "", {"trigger.outage_id": outage_id}, as_json))
    assert found == outage_id
    assert run(pasted(files["1"], message, {}, as_json)) == outage_id
    case = read(client, "/outage/outages/%s/triage" % outage_id)
    args = json.loads(run(pasted(files["2"], message, {"get_outage_triage": case, "find_the_outage": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, outage_id))
    saved = save(client, "/outage/outages/%s/triages" % outage_id, args, "outage_id")
    reply = run(pasted(files["3"], message, {"get_outage_triage": case, "save_outage_triage": saved}, as_json))
    assert reply == s.render_reply(case, saved)
