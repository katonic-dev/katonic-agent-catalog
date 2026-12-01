"""The workflow of Customer Outage Notification: its code steps, held to this utility at utility date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the outage system's
read of the notice case gives every row, mark and notice text, and code writes the reply. After the reply, the
duty manager approves and a Tool step records the notices as sent with the version a Code step takes from the save.
"""
import copy
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

CON = "customer-outage-notification"
if CON not in FORMS:
    pytest.skip("the workflow folder of Customer Outage Notification is not next to this copy of the utility", allow_module_level=True)

OUTAGES = ("OUT-7001", "OUT-7005", "OUT-7006", "OUT-7008", "OUT-7003")
NOTHING = "No notice was drafted and nothing was saved."


def message(outage_id: str) -> str:
    return "Prepare the customer notices for outage %s." % outage_id


def case_of(client, outage_id: str) -> dict:
    return read(client, "/outage/outages/%s/notice-case" % outage_id)


def con_run(client, outage_id: str):
    """One run of the workflow on this utility up to the approval: steps 2 to 7 of workflow/README.md."""
    s = step(CON)
    asked = s.find_outage_id(message(outage_id))
    case = s.checked_read(case_of(client, asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, "/outage/outages/%s/notices" % asked, args, "outage_id")
    return case, args, saved, s.render_reply(case, saved)


def sets_sent(client, outage_id: str) -> list:
    return read(client, "/outage/outages/%s/notices" % outage_id)["notice_sets_sent"]


@pytest.mark.parametrize("outage_id", OUTAGES)
def test_con_a_run_passes_the_checks_of_its_test(client, outage_id):
    test = the_test(CON, message(outage_id))
    before = read(client, "/outage/outages/%s" % outage_id)
    case, args, saved, reply = con_run(client, outage_id)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], "/outage/outages/%s/notices" % outage_id) == []
    after = read(client, "/outage/outages/%s" % outage_id)
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    assert sets_sent(client, outage_id) == []


@pytest.mark.parametrize("outage_id", OUTAGES)
def test_con_the_save_holds_the_system_rows_and_texts_in_its_order(client, outage_id):
    case, args, saved, reply = con_run(client, outage_id)
    rows = case["added_by_the_utility"]["rows"]
    latest = read(client, "/outage/outages/%s/notices" % outage_id)["items"][-1]
    assert latest["rows"] == args["rows"] and latest["drafted_by"] == "Customer Outage Notification (workflow form)"
    assert [r["who_is_told"] for r in args["rows"]] == [r["who_is_told"] for r in rows]
    assert [r["mark"] for r in args["rows"]] == [r["standing"] for r in rows]
    for built, given in zip(args["rows"], rows):
        if built["notice_text"]:
            assert built["notice_text"] == given["template_text_with_the_values"] and built["template_id"] == given["template_id"]
            assert built["notice_text"] in reply
        else:
            assert built["template_id"] is None
    assert "Saved:" not in latest["summary"] and len(latest["summary"].splitlines()) == 5


def test_con_each_life_support_customer_has_a_row_and_a_call_of_its_own(client):
    *_, args, saved, reply = con_run(client, "OUT-7001")
    calls = [r for r in args["rows"] if r["template_id"] == "TPL-U4"]
    assert [r["who_is_told"] for r in calls] == ["UP-4105 31 Kiln Street, Marlow Reach", "UP-4117 19 Cooper's Yard, Marlow Reach"]
    assert "120 minutes" in reply and "We expect supply back by 09:30" not in reply


def test_con_a_missed_term_still_drafts_every_notice_and_moves_no_work(client):
    *_, args, saved, reply = con_run(client, "OUT-7005")
    assert [r["mark"] for r in args["rows"]] == ["term missed"] * 3 and all(r["notice_text"] for r in args["rows"])
    assert "past it by 3 days" in reply and "the duty manager decides what follows" in reply


def test_con_a_fault_at_one_premises_drafts_no_notice(client):
    *_, args, saved, reply = con_run(client, "OUT-7003")
    assert args["rows"] == [{"who_is_told": "UP-4115 40 Orchard Gate, Tallowby", "how": "a call from the customer care team",
                             "rule_id": "NR-6", "last_time_to_send": "-", "mark": "no notice needed", "template_id": None, "notice_text": ""}]
    assert "The notices\nNo notice is drafted: the rules ask for none." in reply


def test_con_an_outage_that_arrives_by_the_event_saves_a_draft_with_no_notice(client):
    made = client.post("/admin/simulate/outage", headers=H).json()
    case, args, saved, reply = con_run(client, made["item_id"])
    assert args["proposal"] == "for the duty manager, no area notice is needed"
    assert step(CON).version_to_send(case, saved)["notice_count"] == 0


@pytest.mark.parametrize("outage_id, said", [
    ("OUT-7002", "No device is named on OUT-7002, so who is off supply cannot be told. No row can be drafted until the control room names the device."),
    ("OUT-7004", "OUT-7004 is restored: supply was back on 27 Nov 2026 at 19:40. No notice is due now.")])
def test_con_no_row_stops_before_the_save_with_the_system_sentence(client, outage_id, said):
    with pytest.raises(SystemExit) as stop:
        step(CON).checked_read(case_of(client, outage_id), outage_id)
    assert str(stop.value) == "%s %s" % (said, NOTHING)
    test = the_test(CON, message(outage_id))
    assert failures(str(stop.value), test["checks"]) == []
    assert read(client, "/outage/outages/%s/notices" % outage_id)["items"] == []


def test_con_an_outage_the_system_does_not_hold_ends_at_the_read(client):
    answer = client.get("/outage/outages/OUT-7099/notice-case", headers=H)
    assert answer.status_code == 404 and "No outage with id OUT-7099" in answer.text and "nothing was saved" in answer.text


@pytest.mark.parametrize("text, fault", [("Prepare the notices for the Kiln Street outage.", "It names none."),
                                         ("Prepare notices for OUT-7001 and OUT-7006.", "It names OUT-7001, OUT-7006.")])
def test_con_a_message_without_one_outage_id_stops_first(text, fault):
    with pytest.raises(SystemExit) as stop:
        step(CON).find_outage_id(text)
    assert fault in str(stop.value)


def test_con_the_same_id_in_the_message_and_the_form_is_one_id():
    assert step(CON).find_outage_id(message("OUT-7001") + " OUT-7001") == "OUT-7001"


def _row(case, n=0):
    return case["added_by_the_utility"]["rows"][n]


BROKEN = [
    ("another outage than the one asked for", "OUT-7001", "OUT-7006", lambda c: None,
     "The message names OUT-7006 and the outage that was read is OUT-7001."),
    ("a part of the read missing", "OUT-7001", "OUT-7001", lambda c: c.pop("notice_templates"), "lacks notice_templates"),
    ("a standing outside the marks", "OUT-7001", "OUT-7001", lambda c: _row(c).update(standing="urgent"),
     "which is not one of the five marks"),
    ("a text that is not its template filled", "OUT-7001", "OUT-7001",
     lambda c: _row(c).update(template_text_with_the_values=_row(c)["template_text_with_the_values"].replace("safe", "well")),
     "is not its template TPL-U4 filled with its values"),
    ("a gap with no value", "OUT-7001", "OUT-7001", lambda c: _row(c)["template_values"].pop("time_line"), "gives no value for time_line"),
    ("a notice with no template", "OUT-7008", "OUT-7008", lambda c: _row(c).update(template_id=None), "names no template of the read"),
    ("a row with no notice that names a template", "OUT-7003", "OUT-7003", lambda c: _row(c).update(template_id="TPL-U1"),
     "still names a template or a text"),
    ("a life-support customer with no row", "OUT-7001", "OUT-7001", lambda c: c["added_by_the_utility"]["rows"].pop(1),
     "UP-4117 is registered for life support and has no row of its own"),
    ("an earlier estimate", "OUT-7001", "OUT-7001", lambda c: c["estimates"].pop(), "which is not the estimate held now"),
    ("a time supply is back with no estimate held", "OUT-7001", "OUT-7001", lambda c: c["estimates"].clear(),
     "gives a time supply is back, and no estimate is held"),
    ("a water call with no bottled water point", "OUT-7006", "OUT-7006", lambda c: c.update(water_point="Mill Lane depot"),
     "does not give the bottled water point"),
]


@pytest.mark.parametrize("name, outage_id, asked, spoil, fault", BROKEN, ids=[b[0] for b in BROKEN])
def test_con_a_read_that_cannot_be_written_from_stops_before_the_save(client, name, outage_id, asked, spoil, fault):
    case = copy.deepcopy(case_of(client, outage_id))
    spoil(case)
    with pytest.raises(SystemExit) as stop:
        step(CON).checked_read(case, asked)
    assert fault in str(stop.value) and NOTHING in str(stop.value)
    assert read(client, "/outage/outages/%s/notices" % outage_id)["items"] == []


def test_con_no_reply_and_no_version_when_the_saved_draft_is_not_the_one_built(client):
    s = step(CON)
    case, args, saved, _ = con_run(client, "OUT-7001")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["rows"][2]["notice_text"] = changed["draft"]["rows"][2]["notice_text"].replace("11:30", "09:30")
    refused = {"applied": False, "message": "refused"}
    for give in (s.render_reply, s.version_to_send):
        with pytest.raises(SystemExit) as stop:
            give(case, changed)
        assert "are not the notices that were built" in str(stop.value)
        with pytest.raises(SystemExit) as stop:
            give(case, refused)
        assert "did not say that the notices of OUT-7001 were saved" in str(stop.value)


def test_con_the_version_step_gives_this_run_version_and_the_send_records_it(client):
    """Steps 7 and 9: the version the save gave, then the send the duty manager's approval leads to, with a name."""
    s = step(CON)
    con_run(client, "OUT-7001")
    case, args, saved, _ = con_run(client, "OUT-7001")
    given = s.version_to_send(case, saved)
    assert given == {"outage_id": "OUT-7001", "draft_version": 2, "notice_count": 3}
    assert sets_sent(client, "OUT-7001") == []
    sent = client.post("/outage/outages/OUT-7001/notices/send", json={"draft_version": given["draft_version"], "sent_by": "A. Duty Manager"},
                       headers=H).json()
    assert sent["applied"] is True and sent["sent"]["draft_version"] == 2 and sent["sent"]["notice_count"] == 3
    assert [x["sent_by"] for x in sets_sent(client, "OUT-7001")] == ["A. Duty Manager"]
    assert client.post("/outage/outages/OUT-7001/notices/send", json={"draft_version": 2}, headers=H).status_code == 422


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("outage_id", ["OUT-7001", "OUT-7003", "OUT-7006"])
def test_con_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, outage_id):
    s = step(CON)
    text = message(outage_id)
    files = code_files_of(CON)
    found = run(pasted(files["1"], "", {"trigger.outage_id": outage_id}, as_json))
    assert found == outage_id
    assert run(pasted(files["1"], text, {}, as_json)) == outage_id
    case = case_of(client, outage_id)
    args = json.loads(run(pasted(files["2"], text, {"get_outage_notice_case": case, "find_the_outage": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, outage_id))
    saved = save(client, "/outage/outages/%s/notices" % outage_id, args, "outage_id")
    values = {"get_outage_notice_case": case, "save_outage_notices": saved}
    assert run(pasted(files["3"], text, values, as_json)) == s.render_reply(case, saved)
    assert json.loads(run(pasted(files["4"], text, values, as_json))) == s.version_to_send(case, saved)


def test_con_code_step_2_as_pasted_stops_on_a_restored_outage(client):
    with pytest.raises(SystemExit) as stop:
        run(pasted(code_files_of(CON)["2"], message("OUT-7004"),
                   {"get_outage_notice_case": case_of(client, "OUT-7004"), "find_the_outage": "OUT-7004"}))
    assert "OUT-7004 is restored" in str(stop.value)
