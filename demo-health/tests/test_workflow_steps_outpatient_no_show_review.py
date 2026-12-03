"""The workflow of Outpatient No-Show Review: its code steps, held to this organisation at organisation date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the access system's read
of an outpatient week gives every appointment not attended with its standing and sentence, and code writes the review.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

NS = "outpatient-no-show-review"
if NS not in FORMS:
    pytest.skip("the workflow folder of Outpatient No-Show Review is not next to this copy of the organisation",
                allow_module_level=True)

WEEKS = {"2 Nov 2026": ("2026-11-02", ["not counted", "not counted"], "for the outpatient manager, nothing to rebook"),
         "9 Nov 2026": ("2026-11-09", ["rebook", "rebook"], "for the outpatient manager, patients to rebook"),
         "16 Nov 2026": ("2026-11-16", ["discharge threshold", "rebook"],
                         "for the outpatient manager, a patient at the discharge threshold"),
         "23 Nov 2026": ("2026-11-23", ["cannot tell", "not counted"],
                         "for the outpatient manager, an appointment the records cannot settle")}


def message(day: str) -> str:
    return "Review the missed outpatient appointments for the week of %s." % day


def case_path(week: str) -> str:
    return "/access/outpatient-weeks/%s/no-show-review" % week


def drafts_path(week: str) -> str:
    return "/access/outpatient-weeks/%s/no-show-reviews" % week


def ns_run(client, sent: str):
    s = step(NS)
    asked = s.find_week(sent)
    case = s.checked_read(read(client, case_path(asked)), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, drafts_path(args["week"]), args, "week")
    return case, args, saved, s.render_reply(case, saved)


def stopped(function, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        function(*args)
    return str(stop.value)


def rows_of(reply: str) -> list:
    return [[c.strip() for c in line.strip("|").split("|")] for line in reply.splitlines() if line.startswith("| ") and line[2].isdigit()]


@pytest.mark.parametrize("day", sorted(WEEKS))
def test_ns_a_run_passes_the_checks_of_its_test(client, day):
    week, marks, proposal = WEEKS[day]
    test = the_test(NS, message(day))
    case, args, saved, reply = ns_run(client, message(day))
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and holds[0]["with"]["week"] == week and record_holds(client, holds[0], drafts_path(week)) == []
    assert [r[4] for r in rows_of(reply)] == marks and args["proposal"] == proposal
    assert reply.splitlines()[-1] == "Proposal: " + proposal and saved["draft"]["rows"] == args["rows"]
    assert all(len(r) == 5 and not r[1].startswith("-") for r in rows_of(reply))
    after = read(client, case_path(week))
    assert after["drafts_on_file"]["outpatient_no_show_reviews"] == case["drafts_on_file"]["outpatient_no_show_reviews"] + 1


def test_ns_the_summary_names_each_appointment_to_act_on_and_who_decides(client):
    *_, args, saved, reply = ns_run(client, message("16 Nov 2026"))
    lines = args["summary"].splitlines()
    assert lines[0] == "The week of 16 Nov 2026 to 22 Nov 2026: 3 outpatient appointments, 1 attended and 2 not attended."
    assert "OPA-7309" in lines[1] and "OPA-7310" in lines[1]
    assert lines[2] == ("The consultant decides whether a patient at the discharge threshold goes back to the referrer. The "
                        "booking team offers each patient to rebook a new appointment.")
    *_, args, saved, reply = ns_run(client, message("2 Nov 2026"))
    assert args["summary"].splitlines()[1:] == ["No appointment of the week counts as missed, by the system's measure.",
                                                "The outpatient manager signs off the week."]


def test_ns_a_week_with_no_clinic_ends_at_the_read(client):
    test = the_test(NS, message("4 Jan 2027"))
    assert step(NS).find_week(message("4 Jan 2027")) == "2027-01-04"
    answer = client.get(case_path("2027-01-04"), headers=H)
    assert answer.status_code == 404
    assert failures(answer.json()["detail"], test["checks"]) == [], answer.text
    assert "nothing was saved" in answer.json()["detail"]


@pytest.mark.parametrize("sent", [
    "16 Nov 2026", "2026-11-16", "2026-11-18", "Review the missed outpatient appointments for the week of 16 Nov 2026.",
    "week: 2026-11-16", "week: 2026-11-16 2026-11-16", "week 16 Nov 2026", '{"week": "2026-11-16"}',
    '{"week": "2026-11-16"} 2026-11-16', "the week of 16 November 2026", "the week of 16 nov 2026",
    "Review the missed outpatient appointments for the week of 16 Nov 2026.\nweek: 2026-11-16",
], ids=["long", "iso", "midweek", "sentence", "field colon", "field colon twice", "field space", "form JSON",
        "form JSON and field", "month in full", "lower case", "message and field"])
def test_ns_the_week_is_found_in_every_shape_the_platform_sends(sent):
    assert step(NS).find_week(sent) == "2026-11-16"


@pytest.mark.parametrize("sent, fault", [
    ("Review 16 Nov 2026 and 23 Nov 2026.", "it names the weeks of 2026-11-16 and 2026-11-23."),
    ("Review last week.", "The message names no week."),
    ('{"week": ""}', "The message names no week."),
    ("Review the week of 31 Nov 2026.", "The message names no week."),
])
def test_ns_a_message_without_one_week_stops_first(sent, fault):
    assert fault in stopped(step(NS).find_week, sent)


def test_ns_a_read_that_does_not_agree_with_itself_stops(client):
    s = step(NS)

    def changed_read(week):
        return json.loads(json.dumps(read(client, case_path(week))))

    def set_standing(case, n, standing):
        row = case["added_by_the_organisation"]["rows"][n]
        row["standing"] = standing
        case["added_by_the_organisation"]["standing_by_item"][row["item"]] = standing

    assert "The message names the week of 2026-11-09 and the week that was read is 2026-11-16." in stopped(
        s.checked_read, read(client, case_path("2026-11-16")), "2026-11-09")
    changed = changed_read("2026-11-16")
    set_standing(changed, 1, "discharge threshold")
    assert "is discharge threshold and its facts give rebook" in stopped(s.checked_read, changed, "2026-11-16")
    changed = changed_read("2026-11-02")
    set_standing(changed, 0, "rebook")
    assert "is rebook and its facts give not counted" in stopped(s.checked_read, changed, "2026-11-02")
    changed = changed_read("2026-11-23")
    set_standing(changed, 0, "rebook")
    assert "is rebook and its facts give cannot tell" in stopped(s.checked_read, changed, "2026-11-23")
    changed = changed_read("2026-11-16")
    changed["appointment_ids"] = ["OPA-7311"]
    assert "is not an appointment of the week" in stopped(s.checked_read, changed, "2026-11-16")
    changed = changed_read("2026-11-16")
    set_standing(changed, 0, "fine")
    assert 'has the standing "fine"' in stopped(s.checked_read, changed, "2026-11-16")
    changed = changed_read("2026-11-16")
    changed["added_by_the_organisation"]["rows"] = []
    assert "so there is nothing to review" in stopped(s.checked_read, changed, "2026-11-16")


def test_ns_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(NS)
    case, args, saved, _ = ns_run(client, message("9 Nov 2026"))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the outpatient manager, nothing to rebook"
    assert "does not hold the review that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the no-show review of the week of 2026-11-09 was saved" in stopped(s.render_reply, case, {"applied": False})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("sent", [message("16 Nov 2026"), message("23 Nov 2026"), '{"week": "2026-11-02"} 2026-11-02'])
def test_ns_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, sent):
    s = step(NS)
    files = code_files_of(NS)
    found = run(pasted(files["1"], sent, {}, as_json))
    assert found == s.find_week(sent)
    case = read(client, case_path(found))
    args = json.loads(run(pasted(files["2"], sent, {"get_outpatient_no_show_review": case, "find_the_week": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, drafts_path(found), args, "week")
    reply = run(pasted(files["3"], sent, {"get_outpatient_no_show_review": case, "save_outpatient_no_show_review": saved}, as_json))
    assert reply == s.render_reply(case, saved)
