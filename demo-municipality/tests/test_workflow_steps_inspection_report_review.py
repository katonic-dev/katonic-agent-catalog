"""The workflow of Inspection Report Review: its code steps, held to this authority at authority date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the licensing system's
read of an inspection report gives every finding's item, severity, earlier findings, repeat and follow-up, and code
writes the follow-up.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

IRR = "inspection-report-review"
if IRR not in FORMS:
    pytest.skip("the workflow folder of Inspection Report Review is not next to this copy of the authority", allow_module_level=True)

REPORTS = ("INR-5401", "INR-5402", "INR-5403")


def irr_run(client, report_id: str):
    """One run of the workflow on this authority: steps 2 to 6 of workflow/README.md."""
    s = step(IRR)
    asked = s.find_report_id("Review inspection report %s." % report_id)
    report = s.checked_read(read(client, "/licensing/inspection-reports/%s" % asked), asked)
    args = json.loads(json.dumps(s.save_body(report)))
    saved = save(client, "/licensing/inspection-reports/%s/follow-ups" % asked, args, "report_id")
    return report, args, saved, s.render_reply(report, saved)


def held(report):
    """The report as it stands, without the count of drafts on file."""
    return {k: v for k, v in report.items() if k != "drafts_on_file"}


@pytest.mark.parametrize("report_id", REPORTS)
def test_irr_a_run_passes_the_checks_of_its_test(client, report_id):
    test = the_test(IRR, "Review inspection report %s." % report_id)
    before = read(client, "/licensing/inspection-reports/%s" % report_id)
    report, args, saved, reply = irr_run(client, report_id)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], "/licensing/inspection-reports/%s/follow-ups" % report_id) == []
    assert held(read(client, "/licensing/inspection-reports/%s" % report_id)) == held(before)


def test_irr_the_reply_has_the_shape_the_desk_reads(client):
    *_, reply = irr_run(client, "INR-5401")
    lines = reply.splitlines()
    assert lines[0] == "Summary"
    saved_at = next(i for i, line in enumerate(lines) if line.startswith("Saved: version"))
    assert 2 <= saved_at <= 6, "at most six lines under the heading, the last of them the Saved line"
    assert lines[saved_at + 1] == "" and lines[saved_at + 2] == "Draft inspection follow-up. For the environmental health manager. Not issued."
    assert lines[-2] == "" and lines[-1].startswith("Proposal: ")
    table = [line for line in lines if line.startswith("|")]
    assert table[0] == "| # | Finding | What the report shows | Standard item and severity | Earlier findings here | Proposed follow-up |"
    assert all(line.count("|") == 7 for line in table) and len(table) == 2 + 5


def test_irr_one_row_for_each_finding_in_the_reports_order_with_the_systems_follow_up(client):
    report, args, *_ = irr_run(client, "INR-5401")
    assert [r["finding"] for r in args["rows"]] == [f["id"] for f in report["findings"]]
    assert [r["proposed_follow_up"] for r in args["rows"]] == [
        "for the environmental health manager to consider a notice", "advice letter", "records disagree", "standard silent",
        "no action"]
    assert args["proposal"] == "for the environmental health manager, a finding to settle first"


def test_irr_two_readings_that_disagree_are_each_given_after_their_record(client):
    *_, args, saved, reply = irr_run(client, "INR-5401")
    row = args["rows"][2]
    assert row["standard_item_and_severity"] == "IS-4; no severity is applied"
    assert "The inspector's note gives 58.0 °C; the probe log PL-5401-3 at 10:35 gives 66.0 °C." in row["what_the_report_shows"]
    assert "neither is chosen and no severity is applied" in row["what_the_report_shows"]


def test_irr_a_finding_no_item_covers_has_a_hyphen_and_no_follow_up(client):
    *_, args, saved, reply = irr_run(client, "INR-5401")
    row = args["rows"][3]
    assert row["standard_item_and_severity"] == "-" and row["earlier_findings_here"] == "-"
    assert row["proposed_follow_up"] == "standard silent"


def test_irr_an_earlier_finding_one_day_before_the_window_makes_no_repeat(client):
    *_, args, saved, reply = irr_run(client, "INR-5402")
    row = args["rows"][2]
    assert row["earlier_findings_here"] == ("FND-5592 in INR-5482 on 26 Nov 2024, before the window; the window starts on "
                                            "27 Nov 2024; not a repeat")
    assert row["proposed_follow_up"] == "advice letter"
    assert args["proposal"] == "for the building control officer, every finding has a follow-up"


def test_irr_a_reading_exactly_on_the_limit_meets_the_item(client):
    *_, args, saved, reply = irr_run(client, "INR-5403")
    row = args["rows"][2]
    assert row["standard_item_and_severity"] == "IS-3; the reading meets the item" and row["proposed_follow_up"] == "no action"
    assert "exactly on the limit" in row["what_the_report_shows"] and "is above the limit" not in reply


def test_irr_put_right_during_the_inspection_is_said_once(client):
    *_, args, saved, reply = irr_run(client, "INR-5401")
    assert args["rows"][4]["what_the_report_shows"].count("Put right during the inspection") == 1


@pytest.mark.parametrize("message, fault", [("Review the report filed yesterday.", "It names none."),
                                            ("Compare INR-5401 with INR-5402.", "It names INR-5401, INR-5402.")])
def test_irr_a_message_without_one_report_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(IRR).find_report_id(message)
    assert fault in str(stop.value)


def test_irr_the_same_id_in_the_message_and_the_form_is_one_id():
    assert step(IRR).find_report_id("Review inspection report INR-5401. INR-5401") == "INR-5401"


def test_irr_a_report_the_system_does_not_hold_ends_at_the_read(client):
    """The test of INR-5499: the Tool step's read fails with the system's own words and the run ends before any save."""
    answer = client.get("/licensing/inspection-reports/INR-5499", headers=H)
    assert answer.status_code == 404 and "No inspection report with id INR-5499" in answer.text
    assert "nothing was saved" in answer.text


def test_irr_the_clocks_list_gives_the_three_reports_of_the_working_day_before(client):
    """The clock starts one run for each report the list read with no date gives: on 30 Nov 2026, those of 27 Nov 2026."""
    listed = read(client, "/licensing/inspection-reports")
    assert [r["id"] for r in listed["items"]] == list(REPORTS) and "27 Nov 2026" in listed["sentence"]


def test_irr_another_report_than_the_one_asked_for_stops(client):
    with pytest.raises(SystemExit) as stop:
        step(IRR).checked_read(read(client, "/licensing/inspection-reports/INR-5401"), "INR-5402")
    assert "The message names INR-5402 and the report that was read is INR-5401." in str(stop.value)


def test_irr_a_read_whose_measures_do_not_match_its_findings_stops(client):
    report = read(client, "/licensing/inspection-reports/INR-5401")
    del report["added_by_the_authority"]["finding_measures"][2]
    with pytest.raises(SystemExit) as stop:
        step(IRR).checked_read(report, "INR-5401")
    assert "do not match one for one" in str(stop.value) and str(stop.value).endswith("Nothing was prepared or saved.")


def test_irr_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(IRR)
    report, args, saved, _ = irr_run(client, "INR-5401")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the environmental health manager, every finding has a follow-up"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(report, changed)
    assert "does not hold the follow-up that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(report, {"applied": False, "message": "refused"})
    assert "did not say that the follow-up of INR-5401 was saved" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("report_id", ["INR-5401", "INR-5402"])
def test_irr_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, report_id):
    s = step(IRR)
    message = "Review inspection report %s." % report_id
    files = code_files_of(IRR)
    found = run(pasted(files["1"], "", {"trigger.report_id": report_id}, as_json))
    assert found == report_id
    assert run(pasted(files["1"], message, {}, as_json)) == report_id
    report = read(client, "/licensing/inspection-reports/%s" % report_id)
    args = json.loads(run(pasted(files["2"], message, {"get_inspection_report_review": report, "find_the_report": found}, as_json)))
    assert args == s.save_body(s.checked_read(report, report_id))
    saved = save(client, "/licensing/inspection-reports/%s/follow-ups" % report_id, args, "report_id")
    reply = run(pasted(files["3"], message, {"get_inspection_report_review": report, "save_inspection_follow_up": saved}, as_json))
    assert reply == s.render_reply(report, saved)
