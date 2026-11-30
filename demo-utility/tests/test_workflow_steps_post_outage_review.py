"""The workflow of Post-outage Review: its code steps, held to this utility at utility date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the outage system's
read of the timeline gives every event, mark, figure and sentence, and code writes the review.
"""
import copy
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

POR = "post-outage-review"
if POR not in FORMS:
    pytest.skip("the workflow folder of Post-outage Review is not next to this copy of the utility", allow_module_level=True)

OUTAGES = ("OUT-7004", "OUT-7007")
MESSAGE = "Prepare the post-outage review of outage %s."


def por_run(client, outage_id: str):
    """One run of the workflow on this utility: steps 2 to 6 of workflow/README.md."""
    s = step(POR)
    asked = s.find_outage_id(MESSAGE % outage_id)
    case = s.checked_read(read(client, "/outage/outages/%s/timeline" % asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, "/outage/outages/%s/reviews" % asked, args, "outage_id")
    return case, args, saved, s.render_reply(case, saved)


def stop_of(call, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        call(*args)
    return str(stop.value)


@pytest.mark.parametrize("outage_id", OUTAGES)
def test_por_a_run_passes_the_checks_of_its_test(client, outage_id):
    test = the_test(POR, MESSAGE % outage_id)
    before = read(client, "/outage/outages/%s" % outage_id)
    case, args, saved, reply = por_run(client, outage_id)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], "/outage/outages/%s/reviews" % outage_id) == []
    latest = read(client, "/outage/outages/%s/reviews" % outage_id)["items"][-1]
    assert latest["rows"] == args["rows"] and latest["review_text"] == args["review_text"] and latest["summary"] == args["summary"]
    assert latest["drafted_by"] == "Post-outage Review (workflow form)" and "Saved: version %d " % latest["version"] in reply
    after = read(client, "/outage/outages/%s" % outage_id)
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_por_a_second_run_saves_the_next_version_and_says_so(client):
    *_, first = por_run(client, "OUT-7004")
    *_, second = por_run(client, "OUT-7004")
    assert "Saved: version 1 " in first and "Saved: version 2 " in second


def test_por_one_row_for_each_timed_event_in_the_systems_order_with_its_mark(client):
    case, args, saved, reply = por_run(client, "OUT-7004")
    timeline = case["added_by_the_utility"]["timeline"]
    assert [(r["time"], r["source"], r["mark"]) for r in args["rows"]] == [
        (t["time_written_out"], t["source"], t["mark_worked_out"]) for t in timeline]
    assert len(args["rows"]) == 15 and [r["mark"] for r in args["rows"]].count("gap") == 2


def test_por_the_call_within_the_rule_is_recorded_and_the_late_one_is_a_gap_with_the_systems_sentence(client):
    *_, args, saved, reply = por_run(client, "OUT-7004")
    calls = [r for r in args["rows"] if r["what_happened"].startswith("Phone call to")]
    assert [(r["time"], r["mark"]) for r in calls] == [("27 Nov 2026 at 16:45", "recorded"), ("27 Nov 2026 at 17:30", "gap")]
    assert "25 minutes after the start" in calls[0]["what_happened"] and "UP-4105" in calls[0]["what_happened"]
    assert calls[1]["what_happened"].endswith("NR-2 asks for it within 30 minutes.")
    last = args["rows"][-1]
    assert last["mark"] == "gap" and last["what_happened"].endswith("70 minutes after the estimate of 18:30.")


def test_por_the_review_holds_the_eight_sections_in_order_and_the_crews_cause_word_for_word(client):
    case, args, saved, reply = por_run(client, "OUT-7004")
    heads = [line for line in args["review_text"].splitlines() if line[:1].isdigit() and line[1:2] == " "]
    assert heads == ["1 What happened", "2 Timeline", "3 Customers and customer minutes", "4 Notices and life-support calls",
                     "5 Estimates against restoration", "6 Cause as recorded", "7 Gaps against the rules",
                     "8 Points for the review meeting"]
    assert "The cause as the crew recorded it: A branch on the overhead line at pole PL-3307, below FUS-1213 at Cooper's Yard." in reply
    assert "Customer minutes interrupted: 57,130, the sum over the restoration steps" in args["review_text"]
    points = args["review_text"].split("8 Points for the review meeting\n")[1].splitlines()
    assert len(points) == 2 and all(p.endswith("?") for p in points)
    assert args["proposal"] == "for the network operations manager, ready for the review meeting"


def test_por_where_the_records_name_no_cause_the_review_names_none(client):
    *_, args, saved, reply = por_run(client, "OUT-7007")
    cause = args["review_text"].split("6 Cause as recorded\n")[1].split("\n\n")[0]
    assert cause == "The records name no cause. The crew's report: Patrol of the Orchard Gate feeder found nothing."
    assert args["review_text"].endswith("8 Points for the review meeting\nThe records name no cause: what does the meeting want looked at?")
    assert "65 minutes before the estimate" in args["review_text"] and {r["mark"] for r in args["rows"]} == {"recorded"}


@pytest.mark.parametrize("outage_id", ["OUT-7010", "OUT-7011", "OUT-7012"])
def test_por_the_other_restored_outages_are_reviewed_too(client, outage_id):
    """Not tests of tests.yaml: the restored outages of the utility's starting data can be reviewed by hand from the form."""
    case, args, saved, reply = por_run(client, outage_id)
    assert reply.splitlines()[-1] == "Proposal: for the network operations manager, ready for the review meeting"
    assert len(args["rows"]) == len(case["added_by_the_utility"]["timeline"])


def test_por_a_water_outage_names_its_main_and_zone(client):
    *_, args, saved, reply = por_run(client, "OUT-7011")
    assert "on the main WM-805 in water supply zone WZ-22" in reply and "| gap |" in reply


def test_por_an_outage_that_is_not_restored_stops_before_the_save_with_the_systems_words(client):
    """Test 4 of tests.yaml: the run stops at step 4 with the system's sentence, and nothing is saved."""
    test = the_test(POR, MESSAGE % "OUT-7001")
    said = stop_of(step(POR).checked_read, read(client, "/outage/outages/OUT-7001/timeline"), "OUT-7001")
    assert said == "OUT-7001 is not restored. A post-outage review is prepared once it is. No review was drafted and nothing was saved."
    assert failures(said, test["checks"]) == []
    assert read(client, "/outage/outages/OUT-7001/reviews")["items"] == []


def test_por_an_outage_the_system_does_not_hold_ends_at_the_read(client):
    """Test 5 of tests.yaml: the Tool step's read fails with the system's own words and the run ends before any save."""
    test = the_test(POR, MESSAGE % "OUT-7099")
    answer = client.get("/outage/outages/OUT-7099/timeline", headers=H)
    assert answer.status_code == 404 and "No outage with id OUT-7099" in answer.text and "nothing was saved" in answer.text
    assert failures(answer.json()["detail"], test["checks"]) == []


@pytest.mark.parametrize("message, fault", [("Prepare the post-outage review of the Mill Cross lockout.", "It names none."),
                                            ("Compare OUT-7004 with OUT-7007.", "It names OUT-7004, OUT-7007.")])
def test_por_a_message_without_one_outage_id_stops_first(message, fault):
    said = stop_of(step(POR).find_outage_id, message)
    assert fault in said and said.endswith("No review was drafted and nothing was saved.")


def test_por_the_same_id_in_the_message_and_the_form_is_one_id():
    assert step(POR).find_outage_id("Prepare the post-outage review of outage OUT-7004. OUT-7004") == "OUT-7004"


def test_por_another_outage_than_the_one_asked_for_stops(client):
    said = stop_of(step(POR).checked_read, read(client, "/outage/outages/OUT-7004/timeline"), "OUT-7007")
    assert "The message names OUT-7007 and the outage that was read is OUT-7004." in said


def test_por_a_read_that_lacks_a_part_or_a_section_of_the_format_stops(client):
    s = step(POR)
    case = read(client, "/outage/outages/OUT-7004/timeline")
    short = copy.deepcopy(case)
    del short["added_by_the_utility"]["cause_sentence"]
    assert "lacks cause_sentence" in stop_of(s.checked_read, short, "OUT-7004")
    seven = copy.deepcopy(case)
    seven["review_format"]["sections"] = seven["review_format"]["sections"][:7]
    assert "does not have the eight sections" in stop_of(s.checked_read, seven, "OUT-7004")
    odd = copy.deepcopy(case)
    odd["added_by_the_utility"]["timeline"][0]["mark_worked_out"] = "late"
    assert "neither recorded nor gap at SCE-7311" in stop_of(s.checked_read, odd, "OUT-7004")


def test_por_counts_that_disagree_are_a_row_marked_disagree_and_neither_is_chosen(client):
    """Not in the utility's data: a read whose customers back do not agree with the customers affected."""
    s = step(POR)
    case = copy.deepcopy(read(client, "/outage/outages/OUT-7007/timeline"))
    case["customers_affected"] = 120
    case["added_by_the_utility"]["customers_back_agrees_with_customers_affected"] = False
    rows = s.review_rows(s.checked_read(case, "OUT-7007"))
    assert rows[-1] == {"time": "-", "source": "OUT-7007", "mark": "disagree", "what_happened":
                        "OUT-7007 records 120 customers affected; the restoration steps bring 112 customers back in all. Neither is chosen."}
    assert s.proposal(case) == "for the network operations manager, the records name no cause"


def test_por_a_gap_with_no_time_is_a_row_with_a_hyphen(client):
    """Not in the utility's data: a life-support customer with no phone call recorded is a gap the timeline holds at no time."""
    s = step(POR)
    case = copy.deepcopy(read(client, "/outage/outages/OUT-7007/timeline"))
    gap = {"rule_id": "NR-2", "figure": None, "sentence": "No phone call to UP-4119 (2 Tallowby Down, Tallowby), registered for life support, is recorded."}
    case["added_by_the_utility"]["gaps"].append(gap)
    case["added_by_the_utility"]["life_support_calls"].append({"usage_point_id": "UP-4119", "premises": "2 Tallowby Down, Tallowby",
                                                                "called_at": None, "minutes_from_the_start": None, "rule_id": "NR-2"})
    body = s.save_body(s.checked_read(case, "OUT-7007"))
    assert body["rows"][-1] == {"time": "-", "what_happened": gap["sentence"], "source": "NR-2", "mark": "gap"}
    assert "No phone call to UP-4119 (2 Tallowby Down, Tallowby), registered for life support, is recorded." in body["review_text"]
    assert "given that no phone call to UP-4119" in body["review_text"]


def test_por_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(POR)
    case, args, saved, _ = por_run(client, "OUT-7004")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["rows"][10]["mark"] = "recorded"
    assert "does not hold the review that was built" in stop_of(s.render_reply, case, changed)
    other = json.loads(json.dumps(saved))
    other["draft"]["drafted_by"] = "Post-outage Review"
    assert "does not hold the review that was built" in stop_of(s.render_reply, case, other)
    said = stop_of(s.render_reply, case, {"applied": False, "message": "refused"})
    assert "did not say that the review of OUT-7004 was saved" in said and "refused" in said


def test_por_the_system_refuses_a_save_on_an_outage_that_is_not_restored(client):
    """The step that builds the review stops first; were a save made, the utility would refuse it and save nothing."""
    answer = client.post("/outage/outages/OUT-7001/reviews", headers=H, json={
        "rows": [{"time": "-", "what_happened": "x", "source": "-", "mark": "recorded"}],
        "proposal": "for the network operations manager, the records name no cause"})
    assert answer.status_code == 409 and read(client, "/outage/outages/OUT-7001/reviews")["items"] == []


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("outage_id", OUTAGES)
def test_por_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, outage_id):
    s = step(POR)
    message = MESSAGE % outage_id
    files = code_files_of(POR)
    found = run(pasted(files["1"], "", {"trigger.outage_id": outage_id}, as_json))
    assert found == outage_id
    assert run(pasted(files["1"], message, {}, as_json)) == outage_id
    case = read(client, "/outage/outages/%s/timeline" % outage_id)
    args = json.loads(run(pasted(files["2"], message, {"get_outage_timeline": case, "find_the_outage": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, outage_id))
    saved = save(client, "/outage/outages/%s/reviews" % outage_id, args, "outage_id")
    reply = run(pasted(files["3"], message, {"get_outage_timeline": case, "save_post_outage_review": saved}, as_json))
    assert reply == s.render_reply(case, saved)
