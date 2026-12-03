"""The workflow of Driver Hours and Vehicle Check: its code steps, held to this operator at operator date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the freight system's
read gives every measure, standing and sentence, and code writes the check. The day is named by its date or by a duty
record's id, so the first step reads both in every shape the platform sends them, and a message with neither asks for
today. The read asks for parts=measures, which keeps it short.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, run, step, the_test

DHV = "driver-hours-and-vehicle-check"
if DHV not in FORMS:
    pytest.skip("the workflow folder of Driver Hours and Vehicle Check is not next to this copy of the operator", allow_module_level=True)

MESSAGE = "Check driver hours and vehicles for %s."
CASES = ("30 Nov 2026", "29 Nov 2026", "28 Nov 2026", "27 Nov 2026", "", "DTY-7403")


def read_day(client, check_date: str, parts: str = "measures") -> dict:
    answer = client.get("/freight/driver-checks", params={"check_date": check_date, "parts": parts}, headers=H)
    assert answer.status_code == 200, answer.text
    return answer.json()


def save_day(client, args: dict) -> dict:
    answer = client.post("/freight/driver-checks", params={"check_date": args["check_date"]},
                         json={k: v for k, v in args.items() if k != "check_date"}, headers=H)
    assert answer.status_code == 200, answer.text
    return answer.json()


def saved_on(client, check_date: str) -> list:
    return client.get("/freight/driver-checks/saved", params={"check_date": check_date}, headers=H).json()["items"]


def dhv_run(client, message: str):
    """One run of the workflow on this operator: steps 2 to 6 of workflow/README.md."""
    s = step(DHV)
    asked = s.find_check_day(message)
    day = s.checked_read(read_day(client, asked), asked)
    args = json.loads(json.dumps(s.save_body(day)))
    saved = save_day(client, args)
    return day, args, saved, s.render_reply(day, saved)


def stopped(function, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        function(*args)
    return str(stop.value)


@pytest.mark.parametrize("value", CASES)
def test_dhv_a_run_passes_the_checks_of_its_test(client, value):
    test = the_test(DHV, MESSAGE % value)
    day, args, saved, reply = dhv_run(client, MESSAGE % value)
    assert failures(reply, test["checks"]) == [], reply
    latest = saved_on(client, args["check_date"])[-1]
    for c in [c for c in test["checks"] if c["check"] == "record_holds"]:
        assert all(latest.get(k) == v for k, v in (c.get("latest") or {}).items())
        assert all(latest.get(k) for k in c.get("filled") or [])


def test_dhv_the_read_of_measures_stays_short_and_gives_what_the_whole_read_gives(client):
    whole, short = read_day(client, "2026-11-30", "whole"), read_day(client, "2026-11-30")
    assert len(json.dumps(short)) < 30000 < len(json.dumps(whole))
    assert {k: v for k, v in whole["added_by_the_operator"].items() if k != "duty_records_worked_out"} == short["added_by_the_operator"]


def test_dhv_every_row_is_a_measure_of_the_system_word_for_word(client):
    day, args, saved, reply = dhv_run(client, MESSAGE % "30 Nov 2026")
    assert [tuple(r.values()) for r in args["rows"]] == [(m["item"], m["sentence"], m["rule"], m["standing"])
                                                        for m in day["added_by_the_operator"]["rule_measures"]]
    assert len(args["rows"]) == 22 and saved["draft"]["drafted_by"] == "Driver Hours and Vehicle Check (workflow form)"


def test_dhv_each_safety_point_not_met_is_named_to_act_on_first_and_a_gap_is_a_question(client):
    *_, args, saved, reply = dhv_run(client, MESSAGE % "30 Nov 2026")
    assert "To act on first: DRV-604 Dagny Rourke, safety point not met; VEH-705, safety point not met;" in reply
    assert "DRV-606 Fenna Quarles (FL-4; FL-3), question:" in reply
    assert "Dangerous goods: load SHP-7141, safety point:" in reply


def test_dhv_a_clean_day_says_every_rule_is_met(client):
    *_, args, saved, reply = dhv_run(client, MESSAGE % "29 Nov 2026")
    assert "Every rule is met." in reply and args["proposal"] == "for the fleet manager, nothing to act on"


def test_dhv_a_duty_record_reads_and_saves_its_whole_day(client):
    *_, args, saved, reply = dhv_run(client, MESSAGE % "DTY-7403")
    assert args["check_date"] == "2026-11-30" and len(args["rows"]) == 22 and saved["date"] == "2026-11-30"


@pytest.mark.parametrize("value", ["1 Dec 2026", "DTY-7499"])
def test_dhv_a_day_or_a_duty_record_the_system_does_not_hold_ends_at_the_read(client, value):
    s = step(DHV)
    asked = s.find_check_day(MESSAGE % value)
    answer = client.get("/freight/driver-checks", params={"check_date": asked, "parts": "measures"}, headers=H)
    assert answer.status_code == 404
    said = stopped(s.checked_read, answer.json(), asked)
    test = the_test(DHV, MESSAGE % value)
    assert failures(said, [c for c in test["checks"] if c["check"] in ("says", "does_not_say")]) == [], said


@pytest.mark.parametrize("message, value", [
    ("30 Nov 2026", "2026-11-30"), (MESSAGE % "29 Nov 2026", "2026-11-29"), ("check_day: 28 Nov 2026", "2026-11-28"),
    ("check_day 28 Nov 2026", "2026-11-28"), (json.dumps({"check_day": "27 Nov 2026"}), "2026-11-27"),
    (json.dumps({"check_day": "27 Nov 2026"}) + " 27 Nov 2026", "2026-11-27"), ("2026-11-30", "2026-11-30"),
    ("30 November 2026", "2026-11-30"), ("DTY-7403", "DTY-7403"), (MESSAGE % "DTY-7403", "DTY-7403"),
    ("check_day: DTY-7403", "DTY-7403"), (json.dumps({"check_day": "DTY-7403"}) + " DTY-7403", "DTY-7403"),
    ("dty-7403", "DTY-7403"), (MESSAGE % "", "today"), ("", "today"), ("check_day: ", "today"),
    (json.dumps({"check_day": ""}), "today"), ("today", "today"), (MESSAGE % "null", "today")],
    ids=["bare", "sentence", "field colon", "field space", "form JSON", "form JSON and field", "ISO", "month in full",
         "duty bare", "duty sentence", "duty field colon", "duty form JSON and field", "duty lower case",
         "empty in the sentence", "empty", "empty field colon", "empty form JSON", "the word today", "null for an empty field"])
def test_dhv_the_first_step_reads_the_day_in_every_shape(message, value):
    assert step(DHV).find_check_day(message) == value


@pytest.mark.parametrize("message, fault", [
    ("Compare 30 Nov 2026 with 29 Nov 2026.", "must name one day or one duty record"),
    ("Check DTY-7403 on 30 Nov 2026.", "must name one day or one duty record"),
    ("Check driver hours and vehicles for 31 Feb 2026.", "no day of the calendar"),
    ("Check driver hours and vehicles for tomorrow.", "cannot be read"),
    ("Check driver hours and vehicles for 30/11/2026.", "cannot be read")])
def test_dhv_a_message_without_one_readable_day_stops_first(message, fault):
    assert fault in stopped(step(DHV).find_check_day, message)


def test_dhv_another_day_than_the_one_asked_for_stops(client):
    said = stopped(step(DHV).checked_read, read_day(client, "2026-11-30"), "2026-11-29")
    assert "The message names 2026-11-29 and the day that was read is 2026-11-30." in said
    assert "DTY-7415" in stopped(step(DHV).checked_read, read_day(client, "2026-11-30"), "DTY-7415")


def test_dhv_a_read_that_disagrees_with_itself_stops(client):
    day = read_day(client, "2026-11-29")
    day["added_by_the_operator"]["proposal_the_rules_give"] = "for the fleet manager, a safety point first"
    assert "and its marks give" in stopped(step(DHV).checked_read, day, "2026-11-29")
    day = read_day(client, "2026-11-29")
    day["added_by_the_operator"]["rule_measures"][0]["standing"] = "probably fine"
    assert "a measure the check cannot be written from" in stopped(step(DHV).checked_read, day, "2026-11-29")


def test_dhv_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(DHV)
    day, args, saved, _ = dhv_run(client, MESSAGE % "28 Nov 2026")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the fleet manager, nothing to act on"
    assert "does not hold the check that was built" in stopped(s.render_reply, day, changed)
    assert "was saved: refused." in stopped(s.render_reply, day, {"applied": False, "detail": "refused"})
    assert s.render_reply(day, {"text": json.dumps(saved)}).startswith("Summary"), "an envelope round the answer"


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("value", ["30 Nov 2026", "", "DTY-7403"])
def test_dhv_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, value):
    s = step(DHV)
    message = MESSAGE % value
    files = code_files_of(DHV)
    found = run(pasted(files["1"], "", {"trigger.check_day": value}, as_json))
    assert found == s.find_check_day(value)
    assert run(pasted(files["1"], message, {}, as_json)) == found
    assert run(pasted(files["1"], json.dumps({"check_day": value}), {"trigger.check_day": value}, as_json)) == found
    day = read_day(client, found)
    args = json.loads(run(pasted(files["2"], message, {"get_driver_and_vehicle_check": day, "find_the_day": found}, as_json)))
    assert args == s.save_body(s.checked_read(day, found))
    saved = save_day(client, args)
    reply = run(pasted(files["3"], message, {"get_driver_and_vehicle_check": day, "save_driver_and_vehicle_check": saved}, as_json))
    assert reply == s.render_reply(day, saved)
