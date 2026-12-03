"""The workflow of Capacity Huddle Summary: its code steps, held to this organisation at organisation date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the inpatient system's
read of a day's snapshot gives every figure, standing and sentence, and code writes the summary.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

CH = "capacity-huddle-summary"
if CH not in FORMS:
    pytest.skip("the workflow folder of Capacity Huddle Summary is not next to this copy of the organisation", allow_module_level=True)

DAYS = ("30 Nov 2026", "29 Nov 2026", "28 Nov 2026", "27 Nov 2026")
ISO = {"30 Nov 2026": "2026-11-30", "29 Nov 2026": "2026-11-29", "28 Nov 2026": "2026-11-28", "27 Nov 2026": "2026-11-27"}


def message(day: str) -> str:
    return "Prepare the capacity huddle summary for %s." % day


def ch_run(client, sent: str):
    """One run of the workflow on this organisation: steps 2 to 6 of workflow/README.md."""
    s = step(CH)
    asked = s.find_day(sent)
    snapshot = s.checked_read(read(client, "/inpatient/capacity-snapshots/%s" % asked), asked)
    args = json.loads(json.dumps(s.save_body(snapshot)))
    saved = save(client, "/inpatient/capacity-snapshots/%s/huddle-summaries" % args["snapshot_date"], args, "snapshot_date")
    return snapshot, args, saved, s.render_reply(snapshot, saved)


def stopped(function, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        function(*args)
    return str(stop.value)


@pytest.mark.parametrize("sent", [message(d) for d in DAYS] + [message("")], ids=list(DAYS) + ["no day"])
def test_ch_a_run_passes_the_checks_of_its_test(client, sent):
    test = the_test(CH, sent.replace("for .", "for ."))
    snapshot, args, saved, reply = ch_run(client, sent)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], "/inpatient/capacity-snapshots/%s/huddle-summaries"
                                  % holds[0]["with"]["snapshot_date"]) == []
    after = read(client, "/inpatient/capacity-snapshots/%s" % snapshot["date"])
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in snapshot.items() if k != "drafts_on_file"}


def test_ch_the_flagged_delayed_patient_has_a_row_of_its_own_right_after_the_ward(client):
    *_, args, saved, reply = ch_run(client, message("30 Nov 2026"))
    wards = [r["ward"] for r in args["rows"]]
    assert wards[1] == "WRD-32 Heron Ward" and wards[2] == "PAT-1122 Winifred Galloway flag (ENC-7102, WRD-32)"
    flag = args["rows"][2]
    assert flag["mark"] == "flag on record" and flag["beds_and_occupancy"] == "-" and flag["today"] == "-"
    assert "a safeguarding concern about care at home" in flag["delayed_medically_optimised"]
    assert [r["mark"] for r in args["rows"]] == ["level 2", "level 3", "flag on record", "level 1", "level 2", "rules silent", "disagree"]


def test_ch_a_ward_on_zero_beds_free_and_a_ward_on_a_threshold_keep_the_systems_level(client):
    *_, args, saved, reply = ch_run(client, message("30 Nov 2026"))
    heron, plover = args["rows"][1], args["rows"][4]
    assert "0 beds free by evening, which is not below zero" in heron["beds_and_occupancy"] and heron["mark"] == "level 3"
    assert "0 beds free by evening" in heron["today"] and "1 discharge expected (ENC-7102)" in heron["today"]
    assert "85.0%" in plover["beds_and_occupancy"] and plover["mark"] == "level 2"


def test_ch_two_records_that_disagree_are_both_shown_and_neither_is_chosen(client):
    *_, args, saved, reply = ch_run(client, message("30 Nov 2026"))
    curlew = args["rows"][-1]
    assert curlew["mark"] == "disagree" and "BED-3617 and BED-3618 closed by the bed board for infection control" in curlew["beds_and_occupancy"]
    assert "By the infection prevention record: 18 open, 77.8%" in curlew["beds_and_occupancy"] and "neither is chosen" in curlew["beds_and_occupancy"]
    assert "To settle first: WRD-36 Curlew Ward, the bed board against the infection prevention record." in args["summary"]


def test_ch_an_encounter_not_counted_as_delayed_is_never_listed_as_delayed(client):
    *_, args, saved, reply = ch_run(client, message("28 Nov 2026"))
    kestrel = args["rows"][0]
    assert "ENC-7130 was medically optimised on 28 Nov 2026, the day of the snapshot: not delayed." in kestrel["delayed_medically_optimised"]
    assert "ENC-7130, PAT-1130" not in reply
    assert "BED-3126, BED-3127 and BED-3128 closed by the bed board for a ceiling repair" in kestrel["beds_and_occupancy"]


def test_ch_a_day_with_no_flag_has_no_flag_row_and_no_flag_line(client):
    *_, args, saved, reply = ch_run(client, message("27 Nov 2026"))
    assert len(args["rows"]) == 6 and "Flagged" not in args["summary"] and "No ward is above level 2." in args["summary"]


def test_ch_the_summary_has_at_most_six_lines_and_the_saved_line_last(client):
    *_, args, saved, reply = ch_run(client, message("30 Nov 2026"))
    lines = reply.split("\n\n")[0].splitlines()
    assert lines[0] == "Summary" and len(lines) - 1 <= 6 and lines[-1].startswith("Saved: version ")
    assert lines[1] == "The snapshot read is CAP-2026-11-30, for 30 Nov 2026, taken at 07:00."


def test_ch_a_day_the_system_holds_no_snapshot_for_ends_at_the_read(client):
    """Test 6 of tests.yaml: the Tool step's read fails with the system's own words and the run ends before any save."""
    test = the_test(CH, message("1 Dec 2026"))
    assert step(CH).find_day(message("1 Dec 2026")) == "2026-12-01"
    answer = client.get("/inpatient/capacity-snapshots/2026-12-01", headers=H)
    assert answer.status_code == 404
    assert failures(answer.json()["detail"], test["checks"]) == [], answer.text


def test_ch_a_day_in_words_the_system_cannot_read_stops_before_any_read():
    """Test 8 of tests.yaml: the first Code step stops with the two sentences, and nothing is read or saved."""
    test = the_test(CH, message("next week"))
    said = stopped(step(CH).find_day, message("next week"))
    assert said == ("The inpatient system reads a day written as day, short month and year, for example 3 Feb 2027, and the "
                    "message gives next week. Nothing was saved.")
    assert failures(said, test["checks"]) == []


@pytest.mark.parametrize("sent, day", [
    ("29 Nov 2026", "2026-11-29"),
    ("Prepare the capacity huddle summary for 29 Nov 2026.", "2026-11-29"),
    ("day: 29 Nov 2026", "2026-11-29"),
    ("day: 29 Nov 2026 29 Nov 2026", "2026-11-29"),
    ("day 29 Nov 2026", "2026-11-29"),
    ('{"day": "29 Nov 2026"}', "2026-11-29"),
    ('{"day": "29 Nov 2026"} 29 Nov 2026', "2026-11-29"),
    ("Prepare the capacity huddle summary for 2026-11-29.", "2026-11-29"),
    ("Prepare the capacity huddle summary for 29 November 2026.", "2026-11-29"),
    ("Prepare the capacity huddle summary for CAP-2026-11-29.", "2026-11-29"),
    ("Prepare the capacity huddle summary for .", "today"),
    ("Prepare the capacity huddle summary for today.", "today"),
    ("", "today"),
    ("today", "today"),
    ("day: ", "today"),
    ('{"day": ""}', "today"),
    ('{"day": null}', "today"),
], ids=["bare", "sentence", "field colon", "field colon twice", "field space", "form JSON", "form JSON and field",
        "ISO", "long month", "snapshot id", "empty place", "today", "empty", "today alone", "empty field", "empty JSON", "null JSON"])
def test_ch_the_day_is_found_in_every_shape_the_platform_sends(sent, day):
    assert step(CH).find_day(sent) == day


@pytest.mark.parametrize("sent, fault", [
    ("Prepare the capacity huddle summary for 29 Nov 2026 and 30 Nov 2026.", "it names 2026-11-29 and 2026-11-30"),
    ("Prepare the capacity huddle summary for tomorrow.", "the message gives tomorrow."),
    ('{"day": "next week"}', "the message gives next week."),
    ("Prepare the capacity huddle summary for 3 Fob 2027.", "the message gives 3 Fob 2027."),
])
def test_ch_a_message_without_one_readable_day_stops_first(sent, fault):
    assert fault in stopped(step(CH).find_day, sent)


def test_ch_another_day_than_the_one_asked_for_stops(client):
    said = stopped(step(CH).checked_read, read(client, "/inpatient/capacity-snapshots/2026-11-30"), "2026-11-29")
    assert "The message names 2026-11-29 and the snapshot that was read is CAP-2026-11-30." in said


def test_ch_a_read_that_does_not_agree_with_itself_stops(client):
    s = step(CH)
    snapshot = read(client, "/inpatient/capacity-snapshots/2026-11-30")
    changed = json.loads(json.dumps(snapshot))
    changed["added_by_the_organisation"]["proposal_the_rules_give"] = "for the site manager, no ward above level 2"
    assert "the standings of the wards give the proposal" in stopped(s.checked_read, changed, "2026-11-30")
    changed = json.loads(json.dumps(snapshot))
    changed["wards"][0]["added_by_the_organisation"]["standing"] = "level 5"
    assert 'has the standing "level 5"' in stopped(s.checked_read, changed, "2026-11-30")
    changed = json.loads(json.dumps(snapshot))
    del changed["wards"][2]["added_by_the_organisation"]["sentence"]
    assert "WRD-33 lacks sentence" in stopped(s.checked_read, changed, "2026-11-30")


def test_ch_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(CH)
    snapshot, args, saved, _ = ch_run(client, message("30 Nov 2026"))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the site manager, no ward above level 2"
    assert "does not hold the summary that was built" in stopped(s.render_reply, snapshot, changed)
    assert "did not say that the huddle summary of CAP-2026-11-30 was saved" in stopped(
        s.render_reply, snapshot, {"applied": False, "message": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("sent", [message("30 Nov 2026"), message(""), '{"day": "29 Nov 2026"} 29 Nov 2026'])
def test_ch_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, sent):
    s = step(CH)
    files = code_files_of(CH)
    found = run(pasted(files["1"], sent, {}, as_json))
    assert found == s.find_day(sent)
    snapshot = read(client, "/inpatient/capacity-snapshots/%s" % found)
    args = json.loads(run(pasted(files["2"], sent, {"get_capacity_snapshot": snapshot, "find_the_day": found}, as_json)))
    assert args == s.save_body(s.checked_read(snapshot, found))
    saved = save(client, "/inpatient/capacity-snapshots/%s/huddle-summaries" % args["snapshot_date"], args, "snapshot_date")
    reply = run(pasted(files["3"], sent, {"get_capacity_snapshot": snapshot, "save_capacity_huddle_summary": saved}, as_json))
    assert reply == s.render_reply(snapshot, saved)
