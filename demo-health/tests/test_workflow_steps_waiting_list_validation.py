"""The workflow of Waiting List Validation, held to this organisation at organisation date 2026-11-30.

There is no model step: the access system measures every open entry of a service's waiting list in one read, and code
writes every row, the summary and the proposal. These tests run the steps of
../healthcare/agents/waiting-list-validation/workflow/step.py against the organisation's real answers, through the same
operations the workflow's Tool steps call, and hold each reply to the checks of the agent's tests.yaml. The general
tests of every workflow folder are in test_workflow_steps.py.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import code_step, failures, pasted, read, run, save, step, table_rows, the_test

WLV = "waiting-list-validation"
SERVICES = ("orthopaedics", "cardiology")


def message(service: str) -> str:
    return "Validate the waiting list for the %s service." % service


def wlv_run(client, service: str):
    """One run of the workflow on this organisation: find the service, read its list, build the validation, save,
    write the reply."""
    s = step(WLV)
    asked = s.find_service(message(service))
    listed = read(client, "/access/waiting-lists/%s" % asked)
    body = s.save_body(listed, asked)
    saved = save(client, "/access/waiting-lists/%s/validations" % asked, body, ("service",))
    return listed, body, saved, s.render_reply(listed, saved)


def entries(client) -> dict:
    return {e["id"]: e for e in client.app.state.ctx.store.data["ac_waiting_list_entries"].values()}


@pytest.mark.parametrize("service", SERVICES)
def test_wlv_each_reply_passes_the_checks_of_its_test(client, service):
    before = json.loads(json.dumps(entries(client)))
    listed, body, saved, reply = wlv_run(client, service)
    assert failures(reply, the_test(WLV, message(service))["checks"]) == [], reply
    drafts = read(client, "/access/waiting-lists/%s/validations" % service)["items"]
    assert drafts[-1]["version"] == saved["draft"]["version"] and drafts[-1]["rows"] == body["rows"]
    assert drafts[-1]["proposal"] == body["proposal"] and drafts[-1]["summary"] and drafts[-1]["entry_id"] is None
    assert entries(client) == before, "an entry was changed"


@pytest.mark.parametrize("service", SERVICES)
def test_wlv_one_row_for_each_entry_in_order_with_the_systems_figures_and_action(client, service):
    listed, body, saved, reply = wlv_run(client, service)
    rows = [r for r in table_rows(reply) if r[6] != "flag on record"]
    assert [r[1].split()[0] for r in rows] == [e["id"] for e in listed["items"]]
    assert [r[6] for r in rows] == [e["added_by_the_organisation"]["action_the_rules_give"] for e in listed["items"]]
    assert [r[0] for r in table_rows(reply)] == [str(n) for n in range(1, len(table_rows(reply)) + 1)]
    for r, e in zip(rows, listed["items"]):
        added = e["added_by_the_organisation"]
        for key in ("clock_start_sentence", "last_activity_sentence", "restart_sentence", "pause_sentence",
                    "hospital_cancellation_sentence"):
            if added.get(key):
                assert added[key] in r[5], (e["id"], key)
    summary = reply.split("\n\n")[0].splitlines()
    assert summary[0] == "Summary" and len(summary) - 1 <= 6 and summary[-1].startswith("Saved: version ")
    assert listed["sentence"] in summary[1]


def test_wlv_the_orthopaedics_rows_hold_each_rule_as_the_system_gives_it(client):
    listed, body, saved, reply = wlv_run(client, "orthopaedics")
    rows = {r[1].split()[0]: r for r in table_rows(reply)}
    assert len(table_rows(reply)) == 10
    assert rows["WLE-6301"][2:5] == ["21 Sep 2026", "10", "8"]
    assert "The breach date is 30 Nov 2026, the day of the read: not breached." in rows["WLE-6302"][5]
    assert rows["WLE-6303"][4] == "breached, -2" and "neither pauses nor restarts the clock" in rows["WLE-6303"][5]
    assert rows["WLE-6304"][5].startswith("160 calendar days, 50 days paused, 110 days counted.")
    assert "no breach date while it is open. 110 days counted, 16 remain" in rows["WLE-6304"][5]
    assert rows["WLE-6308"][2:5] == ["1 Oct 2026 by WLE-6308; 17 Sep 2026 by REF-6127", "8 by WLE-6308; 10 by REF-6127",
                                     "9 by WLE-6308; 7 by REF-6127"]
    assert "breach date 4 Feb 2027" in rows["WLE-6308"][5] and "breach date 21 Jan 2027" in rows["WLE-6308"][5]
    assert rows["WLE-6309"][3:5] == ["10 if the pause counts; 14 if not", "8 if the pause counts; 3 if not"]
    assert "no breach date while the pause is open" in rows["WLE-6309"][5] and "breach date 26 Dec 2026" in rows["WLE-6309"][5]


def test_wlv_a_flagged_patient_has_a_row_of_his_own_right_after_his_entry_and_a_line_in_the_summary(client):
    listed, body, saved, reply = wlv_run(client, "orthopaedics")
    rows = table_rows(reply)
    at = [r[1].split()[0] for r in rows].index("WLE-6305")
    assert rows[at + 1][1] == "PAT-1114 Ruben Fairweather (WLE-6305)" and rows[at + 1][2:5] == ["-", "-", "-"]
    assert rows[at + 1][6] == "flag on record" and rows[at][6] == "for the clinician to decide on a restart"
    assert "a learning disability; letters in easy read and a phone call to his carer" in rows[at + 1][5]
    summary = reply.split("\n\n")[0]
    assert "PAT-1114 Ruben Fairweather (WLE-6305) carries the register's vulnerability flag" in summary
    assert "The flag changes no action and no proposal." in summary


def test_wlv_records_that_disagree_are_both_shown_and_neither_chosen(client):
    listed, body, saved, reply = wlv_run(client, "orthopaedics")
    summary = reply.split("\n\n")[0]
    assert "WLE-6308, the clock start: 1 Oct 2026 by WLE-6308 and 17 Sep 2026 by REF-6127" in summary
    assert "Both stand; neither is chosen." in reply


@pytest.mark.parametrize("actions, proposal", [
    (["no action", "rules silent"], "for the waiting list coordinator, a record to settle first"),
    (["records disagree", "breached, for the service manager"], "for the waiting list coordinator, a record to settle first"),
    (["breached, for the service manager", "for the clinician to decide on a restart", "send a validation letter",
      "paused, no breach while paused", "book before the breach date", "no action"],
     "for the waiting list coordinator, every entry has an action"),
])
def test_wlv_the_proposal_follows_the_actions(actions, proposal):
    assert step(WLV).proposal_for(actions) == proposal


@pytest.mark.parametrize("text, service", [
    ("Validate the waiting list for the orthopaedics service.", "orthopaedics"),
    ("validate the waiting list for the Breast Clinic service", "breast clinic"),
    ("  cardiology", "cardiology"),
    ("Validate the waiting list for the cardiology service. cardiology", "cardiology"),
])
def test_wlv_the_service_is_found_by_its_pattern(text, service):
    assert step(WLV).find_service(text) == service


@pytest.mark.parametrize("text, fault", [
    ("Validate the waiting list.", "It names none."),
    ("Validate the waiting list for the orthopaedics service. cardiology", "It names cardiology, orthopaedics."),
    ("Validate waiting list entry WLE-6305.", "names the waiting list entry WLE-6305 and not a service"),
])
def test_wlv_a_message_without_one_service_stops_first(text, fault):
    with pytest.raises(SystemExit) as stop:
        step(WLV).find_service(text)
    assert fault in str(stop.value) and "Nothing was validated or saved." in str(stop.value)


def test_wlv_a_service_the_table_does_not_hold_ends_at_the_read(client):
    """The test of neurosurgery: the Tool step's read fails with the system's own words, and the run ends before any
    save. Those words pass the checks of the test's reply."""
    asked = step(WLV).find_service(message("neurosurgery"))
    answer = client.get("/access/waiting-lists/%s" % asked, headers=H)
    assert answer.status_code == 404
    assert failures(answer.json()["detail"], the_test(WLV, message("neurosurgery"))["checks"]) == [], answer.text
    assert "nothing was saved" in answer.text


def test_wlv_a_service_with_no_open_entry_stops_before_the_save_with_the_systems_sentence(client):
    """The test of dermatology: the read answers with an empty list and the system's sentence; step 4 stops with that
    sentence and that nothing was saved."""
    s = step(WLV)
    asked = s.find_service(message("dermatology"))
    listed = read(client, "/access/waiting-lists/%s" % asked)
    with pytest.raises(SystemExit) as stop:
        s.save_body(listed, asked)
    said = str(stop.value)
    assert said == "The dermatology service has no open waiting list entry. Nothing was validated or saved."
    assert failures(said, the_test(WLV, message("dermatology"))["checks"]) == []
    assert read(client, "/access/waiting-lists/dermatology/validations")["items"] == []


def test_wlv_another_service_than_the_one_asked_for_stops(client):
    with pytest.raises(SystemExit) as stop:
        step(WLV).save_body(read(client, "/access/waiting-lists/cardiology"), "orthopaedics")
    assert "The message names the orthopaedics service and the waiting list that was read is the cardiology service." in str(stop.value)


def test_wlv_a_broken_read_stops(client):
    s = step(WLV)
    listed = read(client, "/access/waiting-lists/orthopaedics")
    odd = json.loads(json.dumps(listed))
    odd["items"][0]["added_by_the_organisation"]["action_the_rules_give"] = "probably fine"
    with pytest.raises(SystemExit) as stop:
        s.save_body(odd)
    assert "is not one of the waiting list rules' actions" in str(stop.value)
    short = json.loads(json.dumps(listed))
    del short["items"][7]["added_by_the_organisation"]["figures_by_record"]
    with pytest.raises(SystemExit) as stop:
        s.save_body(short)
    assert "WLE-6308 disagree and the read does not give the figures by each" in str(stop.value)
    twice = json.loads(json.dumps(listed))
    twice["items"].append(twice["items"][0])
    with pytest.raises(SystemExit) as stop:
        s.save_body(twice)
    assert "gives an entry twice" in str(stop.value)
    wrong = json.loads(json.dumps(listed))
    wrong["proposal_the_rules_give"] = "for the waiting list coordinator, every entry has an action"
    with pytest.raises(SystemExit) as stop:
        s.save_body(wrong)
    assert "does not follow the actions it gives" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.save_body({"detail": "something went wrong"})
    assert "The waiting list was not read." in str(stop.value)


def test_wlv_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(WLV)
    listed, body, saved, _ = wlv_run(client, "orthopaedics")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["rows"][0]["mark"] = "book before the breach date"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(listed, changed)
    assert "is not the validation that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(listed, {"applied": False, "detail": "refused"})
    assert "did not say the validation of the orthopaedics waiting list was applied: refused" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("by", ["form", "message"])
def test_wlv_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, by):
    s = step(WLV)
    text = message("orthopaedics") if by == "message" else ""
    form = {"trigger.service": "orthopaedics"} if by == "form" else {}
    service = run(pasted(code_step(WLV, 1), text, form, as_json))
    assert service == "orthopaedics"
    listed = read(client, "/access/waiting-lists/orthopaedics")
    body = json.loads(run(pasted(code_step(WLV, 2), text, {"list_waiting_list_validation": listed,
                                                            "find_the_service": service}, as_json)))
    assert body == s.save_body(listed, service)
    saved = save(client, "/access/waiting-lists/orthopaedics/validations", body, ("service",))
    reply = run(pasted(code_step(WLV, 3), text, {"list_waiting_list_validation": listed,
                                                 "save_waiting_list_validation": saved}, as_json))
    assert reply == s.render_reply(listed, saved)
