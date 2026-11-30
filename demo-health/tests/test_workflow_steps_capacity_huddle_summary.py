"""The workflow of Capacity Huddle Summary, held to this organisation at organisation date 2026-11-30.

There is no model step: the inpatient system measures every ward, and code writes every row, the summary and the
proposal. These tests run the steps of ../healthcare/agents/capacity-huddle-summary/workflow/step.py against the
organisation's real answers, through the same operations the workflow's Tool steps call, and hold each reply to the
checks of the agent's tests.yaml. The general tests of every workflow folder are in test_workflow_steps.py.

The day is a field the clock leaves empty. Step 2 then hands on the word today, and the inpatient system reads the
organisation's day and names it.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import code_step, failures, pasted, read, run, save, step, table_rows, the_test

CHS = "capacity-huddle-summary"
DAYS = ("30 Nov 2026", "29 Nov 2026", "28 Nov 2026", "27 Nov 2026", "")
ISO = {"30 Nov 2026": "2026-11-30", "29 Nov 2026": "2026-11-29", "28 Nov 2026": "2026-11-28", "27 Nov 2026": "2026-11-27",
       "": "2026-11-30"}


def message(day: str) -> str:
    return "Prepare the capacity huddle summary for %s." % day


def chs_run(client, text: str):
    """One run of the workflow on this organisation: find the day, read it, build the summary, save, write the reply."""
    s = step(CHS)
    asked = s.find_day(text)
    snapshot = read(client, "/inpatient/capacity-snapshots/%s" % asked)
    body = s.save_body(snapshot, asked)
    saved = save(client, "/inpatient/capacity-snapshots/%s/huddle-summaries" % body["snapshot_date"], body,
                 ("snapshot_date",))
    return asked, snapshot, body, saved, s.render_reply(snapshot, saved, asked)


@pytest.mark.parametrize("day", DAYS, ids=lambda d: d or "no day")
def test_chs_each_reply_passes_the_checks_of_its_test(client, day):
    before = read(client, "/inpatient/capacity-snapshots/%s" % ISO[day])
    asked, snapshot, body, saved, reply = chs_run(client, message(day))
    assert asked == (ISO[day] if day else "today") and body["snapshot_date"] == ISO[day]
    assert failures(reply, the_test(CHS, message(day))["checks"]) == [], reply
    drafts = read(client, "/inpatient/capacity-snapshots/%s/huddle-summaries" % ISO[day])["items"]
    assert drafts[-1]["version"] == saved["draft"]["version"] and drafts[-1]["rows"] == body["rows"]
    assert drafts[-1]["proposal"] == body["proposal"] and drafts[-1]["summary"] == body["summary"]
    assert drafts[-1]["drafted_by"] == "Capacity Huddle Summary (workflow form)"
    after = read(client, "/inpatient/capacity-snapshots/%s" % ISO[day])
    assert after["wards"] == before["wards"] and after["added_by_the_organisation"] == before["added_by_the_organisation"]


@pytest.mark.parametrize("day", DAYS, ids=lambda d: d or "no day")
def test_chs_the_table_has_one_row_for_each_ward_in_order_and_a_flag_row_after_heron_ward(client, day):
    asked, snapshot, body, saved, reply = chs_run(client, message(day))
    rows = table_rows(reply)
    wards = snapshot["wards"]
    flagged = day != "27 Nov 2026"
    plain = [r for r in rows if r[5] != "flag on record"]
    assert [r[0] for r in rows] == [str(n) for n in range(1, len(rows) + 1)]
    assert [r[1] for r in plain] == ["%s %s" % (w["ward_id"], w["ward_name"]) for w in wards]
    assert [r[5] for r in plain] == [w["added_by_the_organisation"]["standing"] for w in wards]
    assert all(" ".join(w["added_by_the_organisation"]["sentence"].split()) in r[2] for r, w in zip(plain, wards))
    flags = [n for n, r in enumerate(rows) if r[5] == "flag on record"]
    assert flags == ([2] if flagged else [])
    if flagged:
        assert rows[1][1] == "WRD-32 Heron Ward" and rows[2][1] == "PAT-1122 Winifred Galloway flag (ENC-7102, WRD-32)"
        assert rows[2][2] == rows[2][3] == "-" and "safeguarding plan signed off by the safeguarding lead" in rows[2][4]
    summary = reply.split("\n\n")[0].splitlines()
    assert summary[0] == "Summary" and len(summary) - 1 <= 6 and summary[-1].startswith("Saved: version ")


def test_chs_a_ward_whose_records_disagree_shows_both_and_chooses_neither(client):
    asked, snapshot, body, saved, reply = chs_run(client, message("30 Nov 2026"))
    curlew = table_rows(reply)[-1]
    assert curlew[1] == "WRD-36 Curlew Ward" and curlew[5] == "disagree"
    assert curlew[2].startswith("18 beds, BED-3617 and BED-3618 closed by the bed board for infection control, 16 open, 14 occupied, 87.5%;")
    assert "By the infection prevention record: 18 open, 77.8%, 4 free by evening, level 1." in curlew[2]
    assert "the record to settle first: WRD-36 Curlew Ward, the bed board against the infection prevention record" in reply


def test_chs_a_ward_short_of_beds_by_evening_and_a_repair_closure(client):
    reply = chs_run(client, message("29 Nov 2026"))[-1]
    kestrel = table_rows(reply)[0]
    assert kestrel[5] == "level 4" and "Level 4: 2 beds short by evening, below zero; occupancy 96.4%." in kestrel[2]
    assert kestrel[3] == "1 discharge expected; 4 admissions expected (1 planned, 3 emergency); -2 beds free by evening"
    reply = chs_run(client, message("28 Nov 2026"))[-1]
    kestrel = table_rows(reply)[0]
    assert kestrel[2].startswith("28 beds, BED-3126, BED-3127 and BED-3128 closed by the bed board for a ceiling repair, "
                                 "25 open, 23 occupied, 92.0%;") and kestrel[5] == "level 3"


def test_chs_the_first_line_is_the_systems_sentence_on_the_snapshot_read(client):
    first = chs_run(client, message(""))[-1].splitlines()[1]
    assert first == "The snapshot read is CAP-2026-11-30, for 30 Nov 2026, taken at 07:00. 108 of 130 beds occupied across the site."
    first = chs_run(client, message("30 Nov 2026"))[-1].splitlines()[1]
    assert first == "The snapshot read is CAP-2026-11-30, for 30 Nov 2026, taken at 07:00. 108 of 130 beds occupied across the site."


@pytest.mark.parametrize("standings, proposal", [
    (["level 2", "disagree", "level 4"], "for the site manager, a record to settle first"),
    (["level 1", "level 4", "rules silent"], "for the site manager, a ward at level 3 or 4"),
    (["level 3", "level 2"], "for the site manager, a ward at level 3 or 4"),
    (["level 2", "level 1", "rules silent"], "for the site manager, no ward above level 2"),
    (["level 1"], "for the site manager, no ward above level 2"),
])
def test_chs_the_proposal_is_the_first_of_the_list_that_holds(standings, proposal):
    assert step(CHS).proposal_for(standings) == proposal


@pytest.mark.parametrize("text, day", [
    ("Prepare the capacity huddle summary for 30 Nov 2026.", "2026-11-30"),
    ("Prepare the capacity huddle summary for 1 Dec 2026.", "2026-12-01"),
    ("Prepare the capacity huddle summary for 29 November 2026.", "2026-11-29"),
    ("Prepare the capacity huddle summary for 2026-11-28.", "2026-11-28"),
    ("Prepare the capacity huddle summary for CAP-2026-11-27.", "2026-11-27"),
    ("Prepare the capacity huddle summary for .", "today"),
    ("Prepare the capacity huddle summary for today.", "today"),
    ("Prepare the capacity huddle summary for 30 Nov 2026. 30 Nov 2026", "2026-11-30"),
    (" 29 Nov 2026", "2026-11-29"),
    (" ", "today"),
    ("", "today"),
    (" today", "today"),
    ("Prepare the capacity huddle summary for null.", "today"),
    (" None", "today"),
])
def test_chs_the_day_is_found_in_each_wording_and_an_empty_day_is_today(text, day):
    assert step(CHS).find_day(text) == day


@pytest.mark.parametrize("text, fault", [
    ("Prepare the capacity huddle summary for 30 Nov 2026. 29 Nov 2026", "It names 29 Nov 2026, 30 Nov 2026."),
    ("Prepare the capacity huddle summary for 31 Nov 2026.", "\"31 Nov 2026\" is not a day of the calendar."),
    ("Prepare the capacity huddle summary for tomorrow.", "the message gives \"tomorrow\"."),
])
def test_chs_a_message_without_one_readable_day_stops_first(text, fault):
    with pytest.raises(SystemExit) as stop:
        step(CHS).find_day(text)
    assert fault in str(stop.value) and "Nothing was summarised or saved." in str(stop.value)


def test_chs_a_day_in_words_the_system_cannot_read_stops_before_any_read(client):
    """The test of next week: step 2 stops with the sentence the instructions ask for, and nothing is read or saved."""
    text = message("next week")
    with pytest.raises(SystemExit) as stop:
        step(CHS).find_day(text)
    assert failures(str(stop.value), the_test(CHS, text)["checks"]) == []
    assert "short month and year, for example 3 Feb 2027" in str(stop.value)
    assert read(client, "/inpatient/capacity-snapshots/2026-11-30/huddle-summaries")["items"] == []


def test_chs_a_day_the_system_holds_no_snapshot_for_ends_at_the_read(client):
    """The test of 1 Dec 2026: the Tool step's read fails with the system's own words and the run ends before any save."""
    asked = step(CHS).find_day(message("1 Dec 2026"))
    answer = client.get("/inpatient/capacity-snapshots/%s" % asked, headers=H)
    assert answer.status_code == 404 and "CAP-2026-12-01" in answer.text and "nothing was saved" in answer.text
    assert failures(answer.json()["detail"], the_test(CHS, message("1 Dec 2026"))["checks"]) == []


def test_chs_another_day_than_the_one_asked_for_stops(client):
    with pytest.raises(SystemExit) as stop:
        step(CHS).save_body(read(client, "/inpatient/capacity-snapshots/2026-11-30"), "2026-11-29")
    assert "The message asks for 29 Nov 2026 and the snapshot that was read is CAP-2026-11-30." in str(stop.value)
    body = step(CHS).save_body(read(client, "/inpatient/capacity-snapshots/today"), "today")
    assert body["snapshot_date"] == "2026-11-30"


def test_chs_a_read_that_is_not_a_snapshot_stops(client):
    """An empty day in the read's path is the operation that lists the snapshots, and is not a day's read."""
    listing = read(client, "/inpatient/capacity-snapshots")
    with pytest.raises(SystemExit) as stop:
        step(CHS).save_body(listing, "today")
    assert "The capacity snapshot was not read." in str(stop.value)


def test_chs_a_broken_read_stops(client):
    s = step(CHS)
    snapshot = read(client, "/inpatient/capacity-snapshots/2026-11-30")

    def broken(change, fault):
        bad = json.loads(json.dumps(snapshot))
        change(bad)
        with pytest.raises(SystemExit) as stop:
            s.save_body(bad, "2026-11-30")
        assert fault in str(stop.value), str(stop.value)

    broken(lambda b: b["wards"][0]["added_by_the_organisation"].update(standing="probably level 2"),
           "a standing outside the list")
    broken(lambda b: b["wards"][4]["added_by_the_organisation"].update(standing="level 1"),
           "does not agree with the ward and its closure records")
    broken(lambda b: b["wards"].append(b["wards"][0]), "does not give each ward once")
    broken(lambda b: b["wards"][1]["added_by_the_organisation"]["delayed_patients"].pop(0),
           "is not for a delayed patient of the ward")
    broken(lambda b: b["added_by_the_organisation"].update(proposal_the_rules_give="for the site manager, no ward above level 2"),
           "do not agree with its wards")
    broken(lambda b: b["wards"][2].pop("closure_records"), "does not hold closure_records of WRD-33")


def test_chs_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(CHS)
    asked, snapshot, body, saved, _ = chs_run(client, message("30 Nov 2026"))
    for field, value in (("proposal", "for the site manager, no ward above level 2"), ("summary", "another summary")):
        changed = json.loads(json.dumps(saved))
        changed["draft"][field] = value
        with pytest.raises(SystemExit) as stop:
            s.render_reply(snapshot, changed, asked)
        assert "is not the huddle summary of CAP-2026-11-30 that was built" in str(stop.value)
    fewer = json.loads(json.dumps(saved))
    fewer["draft"]["rows"].pop()
    with pytest.raises(SystemExit) as stop:
        s.render_reply(snapshot, fewer, asked)
    assert "is not the huddle summary of CAP-2026-11-30 that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(snapshot, {"applied": False, "detail": "refused"}, asked)
    assert "did not say the huddle summary of CAP-2026-11-30 was applied: refused" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("by, text, form, asked", [
    ("form", "", {"trigger.day": "30 Nov 2026"}, "2026-11-30"),
    ("message", message("30 Nov 2026"), {}, "2026-11-30"),
    ("clock, both empty", "", {}, "today"),
])
def test_chs_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, by, text, form, asked):
    s = step(CHS)
    day = run(pasted(code_step(CHS, 1), text, form, as_json))
    assert day == asked
    snapshot = read(client, "/inpatient/capacity-snapshots/%s" % day)
    body = json.loads(run(pasted(code_step(CHS, 2), text, {"get_capacity_snapshot": snapshot, "find_the_day": day},
                                 as_json)))
    assert body == s.save_body(snapshot, day)
    saved = save(client, "/inpatient/capacity-snapshots/%s/huddle-summaries" % body["snapshot_date"], body,
                 ("snapshot_date",))
    reply = run(pasted(code_step(CHS, 3), text, {"get_capacity_snapshot": snapshot, "save_capacity_huddle_summary": saved,
                                                 "find_the_day": day}, as_json))
    assert reply == s.render_reply(snapshot, saved, day)
