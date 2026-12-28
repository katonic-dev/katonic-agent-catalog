"""The workflow of Rota Gap Review: its code steps, held to this organisation at organisation date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the inpatient system's
read of a rota week gives every ward and grade with its standing and sentence, and code writes the review.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

RG = "rota-gap-review"
if RG not in FORMS:
    pytest.skip("the workflow folder of Rota Gap Review is not next to this copy of the organisation", allow_module_level=True)

WEEKS = {"7 Dec 2026": ("2026-12-07", {}, "for the staffing manager, every shift filled"),
         "14 Dec 2026": ("2026-12-14", {1: "unfilled", 4: "unfilled"}, "for the staffing manager, unfilled shifts to cover"),
         "21 Dec 2026": ("2026-12-21", {5: "unfilled"}, "for the staffing manager, unfilled shifts to cover"),
         "28 Dec 2026": ("2026-12-28", {11: "cannot tell", 12: "cannot tell"}, "for the staffing manager, a rota to settle first")}


def message(day: str) -> str:
    return "Review the rota for the week of %s." % day


def case_path(week: str) -> str:
    return "/inpatient/rota-weeks/%s/gap-review" % week


def drafts_path(week: str) -> str:
    return "/inpatient/rota-weeks/%s/gap-reviews" % week


def rg_run(client, sent: str):
    s = step(RG)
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
def test_rg_a_run_passes_the_checks_of_its_test(client, day):
    week, open_rows, proposal = WEEKS[day]
    test = the_test(RG, message(day))
    case, args, saved, reply = rg_run(client, message(day))
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and holds[0]["with"]["week"] == week and record_holds(client, holds[0], drafts_path(week)) == []
    rows = rows_of(reply)
    assert len(rows) == 12 and [int(r[0]) for r in rows] == list(range(1, 13))
    assert {int(r[0]): r[4] for r in rows if r[4] != "filled"} == open_rows
    assert args["proposal"] == proposal and reply.splitlines()[-1] == "Proposal: " + proposal
    assert saved["draft"]["rows"] == args["rows"] and all(len(r) == 5 for r in rows)


def test_rg_the_summary_names_each_gap_and_who_decides(client):
    *_, args, saved, reply = rg_run(client, message("14 Dec 2026"))
    lines = args["summary"].splitlines()
    assert lines[0] == ("The rota of the week of 14 Dec 2026 to 20 Dec 2026: 6 wards at 2 grades, 3 shifts a day; published "
                        "for every ward.")
    assert "the early of 15 Dec 2026: 5 needed, 4 on it; 1 short" in lines[1] and "the night of 17 Dec 2026" in lines[1]
    assert lines[2] == "The staffing manager decides how each unfilled shift is covered."
    *_, args, saved, reply = rg_run(client, message("7 Dec 2026"))
    assert args["summary"].splitlines()[1:] == ["Every shift of the week is filled at every ward and grade, by the system's "
                                                "measure.", "The staffing manager signs off the rota."]


def test_rg_a_week_with_no_rota_ends_at_the_read(client):
    test = the_test(RG, message("4 Jan 2027"))
    answer = client.get(case_path("2027-01-04"), headers=H)
    assert answer.status_code == 404
    assert failures(answer.json()["detail"], test["checks"]) == [], answer.text


@pytest.mark.parametrize("sent", [
    "14 Dec 2026", "2026-12-14", "2026-12-17", message("14 Dec 2026"), "week: 2026-12-14", "week 14 Dec 2026",
    '{"week": "2026-12-14"}', '{"week": "2026-12-14"} 2026-12-14', "the week of 14 December 2026",
    message("14 Dec 2026") + "\nweek: 2026-12-14",
], ids=["long", "iso", "midweek", "sentence", "field colon", "field space", "form JSON", "form JSON and field",
        "month in full", "message and field"])
def test_rg_the_week_is_found_in_every_shape_the_platform_sends(sent):
    assert step(RG).find_week(sent) == "2026-12-14"


@pytest.mark.parametrize("sent, fault", [
    ("Review 14 Dec 2026 and 21 Dec 2026.", "it names the weeks of 2026-12-14 and 2026-12-21."),
    ("Review next week.", "The message names no week."),
    ('{"week": ""}', "The message names no week."),
])
def test_rg_a_message_without_one_week_stops_first(sent, fault):
    assert fault in stopped(step(RG).find_week, sent)


def test_rg_a_read_that_does_not_agree_with_itself_stops(client):
    s = step(RG)

    def changed_read(week):
        return json.loads(json.dumps(read(client, case_path(week))))

    def set_standing(case, n, standing):
        row = case["added_by_the_organisation"]["rows"][n]
        row["standing"] = standing
        case["added_by_the_organisation"]["standing_by_item"][row["item"]] = standing

    assert "The message names the week of 2026-12-07 and the week that was read is 2026-12-14." in stopped(
        s.checked_read, read(client, case_path("2026-12-14")), "2026-12-07")
    changed = changed_read("2026-12-14")
    set_standing(changed, 0, "filled")
    assert "is filled and its facts give unfilled" in stopped(s.checked_read, changed, "2026-12-14")
    changed = changed_read("2026-12-28")
    set_standing(changed, 10, "filled")
    assert "is filled and its facts give cannot tell" in stopped(s.checked_read, changed, "2026-12-28")
    changed = changed_read("2026-12-21")
    changed["added_by_the_organisation"]["rows"][4]["facts"]["gaps"][0]["counted"] = 3
    assert "gives 1 short on the night of 2026-12-22" in stopped(s.checked_read, changed, "2026-12-21")
    changed = changed_read("2026-12-14")
    rows = changed["added_by_the_organisation"]["rows"]
    rows[0], rows[1] = rows[1], rows[0]
    assert "the rows are not each ward at each grade" in stopped(s.checked_read, changed, "2026-12-14")
    changed = changed_read("2026-12-07")
    set_standing(changed, 0, "short")
    assert 'has the standing "short"' in stopped(s.checked_read, changed, "2026-12-07")


def test_rg_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(RG)
    case, args, saved, _ = rg_run(client, message("14 Dec 2026"))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the staffing manager, every shift filled"
    assert "does not hold the review that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the rota gap review of the week of 2026-12-14 was saved" in stopped(s.render_reply, case, {"applied": False})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("sent", [message("14 Dec 2026"), message("28 Dec 2026")])
def test_rg_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, sent):
    s = step(RG)
    files = code_files_of(RG)
    found = run(pasted(files["1"], sent, {}, as_json))
    assert found == s.find_week(sent)
    case = read(client, case_path(found))
    args = json.loads(run(pasted(files["2"], sent, {"get_rota_gap_review": case, "find_the_week": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, drafts_path(found), args, "week")
    reply = run(pasted(files["3"], sent, {"get_rota_gap_review": case, "save_rota_gap_review": saved}, as_json))
    assert reply == s.render_reply(case, saved)


def test_rg_a_week_whose_gaps_the_staffing_manager_covered_reads_every_shift_filled(client):
    for ward, day, shift, grade in (("WRD-31", "2026-12-15", "early", "registered nurse"),
                                    ("WRD-32", "2026-12-17", "night", "healthcare assistant")):
        r = client.post("/inpatient/rota-weeks/2026-12-14/cover", headers=H, json={
            "covered_by": "STF-9908", "ward_id": ward, "date": day, "shift": shift, "grade": grade, "number": 1, "source": "bank"})
        assert r.status_code == 200, r.text
    _, args, _, reply = rg_run(client, message("14 Dec 2026"))
    assert args["proposal"] == "for the staffing manager, every shift filled"
    assert "The early of 15 Dec 2026 is filled with 1 bank or agency registered nurse" in reply
