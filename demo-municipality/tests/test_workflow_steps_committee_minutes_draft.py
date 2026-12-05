"""The workflow of Committee Minutes Draft: its code steps, held to this authority at the authority's date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has one model step, which reads the
officer's notes for each item's discussion, the declarations of interest and any decision. No model runs here: the tests
play the model's part with the right answer for each meeting and with wrong answers, which code must refuse before
anything is saved.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import (FORMS, code_files_of, failures, form_shapes, one_authority, pasted, read, record_holds, run,
                                 save, step, table_faults, the_test)

CM = "committee-minutes-draft"
if CM not in FORMS:
    pytest.skip("the workflow folder of Committee Minutes Draft is not next to this copy of the authority",
                allow_module_level=True)

MESSAGE = "Draft the minutes of meeting %s."


def d(item, kind, quote):
    return {"item": item, "kind": kind, "quote": quote}


# The right reading of each meeting's notes.
RIGHT = {
    "MTG-4601": [d(1, "discussion", "Item 1: no changes were asked for"),
                 d(2, "discussion", "Item 2: Councillor Blume asked why the account came in under the contract sum"),
                 d(2, "discussion", "The procurement officer said two rates were not used because the kerbs were sound"),
                 d(3, "discussion", "Item 3: Councillor Marsh asked whether the new shelters would have seating"),
                 d(3, "discussion", "Officers confirmed each shelter has a bench and lighting"),
                 d(3, "discussion", "Councillor Carrow said the money would be better spent on the Saltmarsh route")],
    "MTG-4602": [d(2, "interest", "Councillor Dale declared an interest in item 2 as a trustee of the youth club and left "
                                  "the room for that item"),
                 d(1, "discussion", "Item 1: the grants manager said every recipient is an organisation"),
                 d(1, "discussion", "Councillor Moor asked how the panel scored late applications"),
                 d(1, "discussion", "The grants manager said none were accepted"),
                 d(2, "discussion", "Item 2: members asked about the repairs"),
                 d(2, "discussion", "The grants manager said the landlord pays for the roof")],
    "MTG-4603": [d(1, "discussion", "Item 1: the building control officer said the works start after the committee of"),
                 d(2, "discussion", "Item 2: Councillor Vane asked which species would be planted"),
                 d(2, "discussion", "Officers said a list would follow"),
                 d(3, "discussion", "Item 3: members said the appraisal needed a fuller consultation"),
                 d(3, "decision", "Members agreed to defer item 3 to the January meeting")],
    "MTG-4604": [d(1, "discussion", "Item 1: no questions"),
                 d(2, "discussion", "Item 2: Councillor Brand asked whether electric vans had been costed"),
                 d(2, "discussion", "The procurement manager said they were in the appendix"),
                 d(2, "discussion", "Councillor Blume said the vote should wait for the forward plan period to run")],
    "MTG-4605": [],
}


def answer(which, **change):
    return {"meeting_id": which, "sentences": json.loads(json.dumps(RIGHT[which])), **change}


@pytest.fixture(scope="module")
def authority():
    return one_authority()


def cm_run(client, mid: str, given=None):
    """One run of the workflow on this authority: steps 2 to 8 of workflow/README.md, with the model's part played."""
    s = step(CM)
    asked = s.find_meeting_id(MESSAGE % mid)
    case = s.checked_read(read(client, "/council/meetings/%s" % asked), asked)
    checked = s.check_answer(case, given if given is not None else answer(asked))
    args = json.loads(json.dumps(s.save_body(case, checked)))
    saved = save(client, "/council/meetings/%s/drafts" % asked, args, "meeting_id")
    return case, checked, args, saved, s.render_reply(case, checked, saved)


@pytest.mark.parametrize("mid", sorted(RIGHT))
def test_cm_a_run_passes_the_checks_of_its_test(authority, mid):
    test = the_test(CM, MESSAGE % mid)
    before = read(authority, "/council/meetings/%s" % mid)
    case, checked, args, saved, reply = cm_run(authority, mid)
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(authority, holds[0], "/council/meetings/%s/drafts" % mid) == []
    after = read(authority, "/council/meetings/%s" % mid)
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_cm_every_resolution_is_the_clerks_and_a_decision_in_the_notes_shows_only_where_none_is_recorded(authority):
    *_, args, saved, reply = cm_run(authority, "MTG-4603")
    assert [r["standing"] for r in args["rows"]] == ["recorded", "none declared", "as recorded", "as recorded",
                                                     "not recorded"]
    assert args["rows"][3]["what_the_records_show"].endswith(
        "Resolved: That the planting of 30 street trees on Cinder Lane be approved (carried unanimously).")
    assert args["rows"][4]["what_the_records_show"] == (
        'Discussed: "Item 3: members said the appraisal needed a fuller consultation." The notes say: "Members agreed to '
        'defer item 3 to the January meeting." No resolution was recorded for this item.')


def test_cm_the_question_gives_the_agenda_and_the_notes_and_not_the_resolutions(authority):
    s = step(CM)
    q = s.question(s.checked_read(read(authority, "/council/meetings/MTG-4601"), "MTG-4601"))
    assert [x["number"] for x in q["items"]] == [1, 2, 3]
    assert "Councillor Petra Vane" in q["members_present"]
    assert "approved" not in json.dumps(q["items"]) and "carried" not in json.dumps(q)


def test_cm_a_quote_in_part_or_with_an_end_mark_is_no_fault(authority):
    given = answer("MTG-4602", meeting_id="MTG-4602.")
    given["sentences"][0]["quote"] = "Councillor Dale declared an interest in item 2"
    given["sentences"][5]["quote"] = "The grants manager said the landlord pays for the roof."
    *_, args, saved, reply = cm_run(authority, "MTG-4602", given)
    assert args["rows"][1]["what_the_records_show"] == (
        'Declared: "Before the first item, Councillor Dale declared an interest in item 2 as a trustee of the youth club '
        'and left the room for that item." (item 2)')


def _plus(which, *more):
    return json.loads(json.dumps(RIGHT[which])) + [dict(x) for x in more]


@pytest.mark.parametrize("mid, wrong, fault", [
    ("MTG-4601", answer("MTG-4601", sentences=_plus("MTG-4601", d(4, "discussion", "Item 1: no changes were asked for"))),
     "item 4 is not on the agenda of MTG-4601"),
    ("MTG-4601", answer("MTG-4601", sentences=_plus("MTG-4601", d(2, "summary", "Item 1: no changes were asked for"))),
     "a sentence of item 2 is of the kind summary"),
    ("MTG-4601", answer("MTG-4601", sentences=_plus("MTG-4601", d(3, "discussion", "Councillor Carrow voted against"))),
     "a sentence given to item 3 is not in the officer's notes"),
    ("MTG-4601", answer("MTG-4601", sentences=_plus("MTG-4601", d(3, "discussion", "Officers confirmed each shelter"))),
     "a sentence of the notes is given twice"),
    ("MTG-4601", answer("MTG-4601", sentences=[d(2, "discussion", "Item 3: Councillor Marsh asked whether the new "
                                                                  "shelters would have seating")]),
     "a sentence that starts Item 3 is given to item 2"),
    ("MTG-4602", answer("MTG-4602", sentences=_plus("MTG-4602")[:4] + [d(2, "interest", "Item 2: members asked about "
                                                                                         "the repairs")]),
     "a sentence given as a declaration of interest does not declare one"),
    ("MTG-4602", answer("MTG-4602", sentences=_plus("MTG-4602")[1:]),
     "a sentence of the notes declares an interest and is not marked as one"),
    ("MTG-4601", answer("MTG-4601", meeting_id="MTG-4602"), "the answer is for MTG-4602, not MTG-4601"),
])
def test_cm_a_wrong_answer_is_refused_before_the_save(authority, mid, wrong, fault):
    case = read(authority, "/council/meetings/%s" % mid)
    before = read(authority, "/council/meetings/%s/drafts" % mid)["count"]
    with pytest.raises(SystemExit) as stop:
        step(CM).check_answer(case, wrong)
    assert fault in str(stop.value) and "nothing was saved" in str(stop.value)
    assert read(authority, "/council/meetings/%s/drafts" % mid)["count"] == before


def test_cm_a_declaration_must_name_a_member_present(authority):
    case = read(authority, "/council/meetings/MTG-4603")
    case = json.loads(json.dumps(case))
    case["notes"] += " Councillor Dale declared an interest in item 2 by email."
    wrong = answer("MTG-4603", sentences=_plus("MTG-4603", d(2, "interest", "Councillor Dale declared an interest in item "
                                                                            "2 by email")))
    with pytest.raises(SystemExit) as stop:
        step(CM).check_answer(case, wrong)
    assert "a declaration of interest names no member present at MTG-4603" in str(stop.value)


def test_cm_an_answer_that_is_not_json_is_refused(authority):
    with pytest.raises(SystemExit) as stop:
        step(CM).check_answer(read(authority, "/council/meetings/MTG-4605"), "No notes.")
    assert "not one JSON object" in str(stop.value)


@pytest.mark.parametrize("message, field", form_shapes("meeting_id", "MTG-4601", MESSAGE % "MTG-4601"))
def test_cm_the_first_step_reads_the_id_in_every_shape_the_platform_sends(message, field):
    assert step(CM).find_meeting_id("%s %s" % (message, field)) == "MTG-4601"
    assert run(pasted(code_files_of(CM)["1"], message, {"trigger.meeting_id": field})) == "MTG-4601"


@pytest.mark.parametrize("message, fault", [("Draft the minutes of last week's meeting.", "It names none."),
                                            ("Compare MTG-4601 with MTG-4605.", "It names MTG-4601, MTG-4605.")])
def test_cm_a_message_without_one_meeting_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(CM).find_meeting_id(message)
    assert fault in str(stop.value)


def test_cm_a_meeting_the_system_does_not_hold_ends_at_the_read(authority):
    got = authority.get("/council/meetings/MTG-4699", headers=H)
    assert got.status_code == 404 and "MTG-4699" in got.text and "nothing was saved" in got.text


def test_cm_another_meeting_than_the_one_asked_for_stops(authority):
    with pytest.raises(SystemExit) as stop:
        step(CM).checked_read(read(authority, "/council/meetings/MTG-4601"), "MTG-4602")
    assert "The message names MTG-4602 and the meeting that was read is MTG-4601." in str(stop.value)


def test_cm_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(authority):
    s = step(CM)
    case, checked, args, saved, _ = cm_run(authority, "MTG-4605")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the committee clerk, the minutes are ready to check before they go to the chair"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, checked, changed)
    assert "does not hold the minutes that were built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, checked, {"applied": False, "message": "refused"})
    assert "did not say that the minutes draft of MTG-4605 was saved" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("mid", ["MTG-4602", "MTG-4605"])
def test_cm_the_code_steps_as_pasted_give_what_step_py_gives(authority, as_json, mid):
    s = step(CM)
    message = MESSAGE % mid
    files = code_files_of(CM)
    found = run(pasted(files["1"], "", {"trigger.meeting_id": mid}, as_json))
    assert found == mid
    case = read(authority, "/council/meetings/%s" % mid)
    q = json.loads(run(pasted(files["2"], message, {"get_meeting_for_minutes": case, "find_the_meeting": found}, as_json)))
    assert q == s.question(s.checked_read(case, mid))
    given = answer(mid)
    args = json.loads(run(pasted(files["3"], message, {"get_meeting_for_minutes": case, "read_the_notes": given}, as_json)))
    assert args == s.save_body(case, s.check_answer(case, given))
    saved = save(authority, "/council/meetings/%s/drafts" % mid, args, "meeting_id")
    reply = run(pasted(files["4"], message, {"get_meeting_for_minutes": case, "read_the_notes": given,
                                             "save_minutes_draft": saved}, as_json))
    assert reply == s.render_reply(case, s.check_answer(case, given), saved)
