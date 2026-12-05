"""The workflow of Records Retention Check: its code steps, held to this authority at the authority's date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the records system's read
gives what is due for each file, and code writes the check.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import (FORMS, code_files_of, failures, form_shapes, one_authority, pasted, read, record_holds, run,
                                 save, step, table_faults, the_test)

RR = "records-retention-check"
if RR not in FORMS:
    pytest.skip("the workflow folder of Records Retention Check is not next to this copy of the authority",
                allow_module_level=True)

SERIES = ("FSR-4601", "FSR-4602", "FSR-4603", "FSR-4604", "FSR-4605")


@pytest.fixture(scope="module")
def authority():
    return one_authority()


def rr_run(client, series_id: str):
    """One run of the workflow on this authority: steps 2 to 6 of workflow/README.md."""
    s = step(RR)
    asked = s.find_series_id("Check the retention of file series %s." % series_id)
    case = s.checked_read(read(client, "/records/series/%s/retention-check" % asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, "/records/series/%s/retention-checks" % asked, args, "series_id")
    return case, args, saved, s.render_reply(case, saved)


@pytest.mark.parametrize("series_id", SERIES)
def test_rr_a_run_passes_the_checks_of_its_test(authority, series_id):
    test = the_test(RR, "Check the retention of file series %s." % series_id)
    before = read(authority, "/records/series/%s" % series_id)
    case, args, saved, reply = rr_run(authority, series_id)
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(authority, holds[0], "/records/series/%s/retention-checks" % series_id) == []
    after = read(authority, "/records/series/%s" % series_id)
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


@pytest.mark.parametrize("series_id", SERIES)
def test_rr_the_series_then_each_file_with_the_systems_standing(authority, series_id):
    case, args, saved, reply = rr_run(authority, series_id)
    worked = case["added_by_the_authority"]
    assert args["rows"][0]["file"] == "The series" and args["rows"][0]["mark"] == "recorded"
    assert [(r["file"].split()[0], r["mark"]) for r in args["rows"][1:]] == [(m["file"], m["standing"]) for m in worked["file_measures"]]


def test_rr_a_file_on_hold_is_never_due_for_disposal(authority):
    *_, args, saved, reply = rr_run(authority, "FSR-4603")
    held = [r for r in args["rows"] if r["file"].startswith("RCF-4632")][0]
    assert held["mark"] == "on hold" and "a claim against the contractor that is not settled" in held["what_the_schedule_says"]


def test_rr_a_file_named_in_an_open_request_or_enquiry_is_on_hold(authority):
    *_, args, saved, reply = rr_run(authority, "FSR-4605")
    marks = {r["file"].split()[0]: r for r in args["rows"][1:]}
    assert [marks[k]["mark"] for k in ("RCF-4651", "RCF-4652", "RCF-4653")] == ["on hold", "on hold", "due for disposal"]
    assert "FOI-6306" in marks["RCF-4651"]["what_the_schedule_says"] and "OEQ-8102" in marks["RCF-4652"]["what_the_schedule_says"]
    assert args["proposal"] == "for the records manager, files are due for disposal"


@pytest.mark.parametrize("message, field", form_shapes("series_id", "FSR-4601", "Check the retention of file series FSR-4601."))
def test_rr_the_first_step_reads_the_id_in_every_shape_the_platform_sends(message, field):
    assert step(RR).find_series_id("%s %s" % (message, field)) == "FSR-4601"
    assert run(pasted(code_files_of(RR)["1"], message, {"trigger.series_id": field})) == "FSR-4601"


@pytest.mark.parametrize("message, fault", [("Check the complaint files.", "It names none."),
                                            ("Compare FSR-4601 with FSR-4602.", "It names FSR-4601, FSR-4602.")])
def test_rr_a_message_without_one_series_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(RR).find_series_id(message)
    assert fault in str(stop.value)


def test_rr_a_series_the_system_does_not_hold_ends_at_the_read(authority):
    answer = authority.get("/records/series/FSR-4699/retention-check", headers=H)
    assert answer.status_code == 404 and "FSR-4699" in answer.text and "nothing was saved" in answer.text


def test_rr_another_series_than_the_one_asked_for_stops(authority):
    with pytest.raises(SystemExit) as stop:
        step(RR).checked_read(read(authority, "/records/series/FSR-4601/retention-check"), "FSR-4602")
    assert "The message names FSR-4602 and the series that was read is FSR-4601." in str(stop.value)


def test_rr_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(authority):
    s = step(RR)
    case, args, saved, _ = rr_run(authority, "FSR-4601")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the records manager, files are due for disposal"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, changed)
    assert "does not hold the check that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, {"applied": False, "message": "refused"})
    assert "did not say that the check of FSR-4601 was saved" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("series_id", ["FSR-4601", "FSR-4602"])
def test_rr_the_code_steps_as_pasted_give_what_step_py_gives(authority, as_json, series_id):
    s = step(RR)
    message = "Check the retention of file series %s." % series_id
    files = code_files_of(RR)
    found = run(pasted(files["1"], "", {"trigger.series_id": series_id}, as_json))
    assert found == series_id
    case = read(authority, "/records/series/%s/retention-check" % series_id)
    args = json.loads(run(pasted(files["2"], message, {"get_retention_check": case, "find_the_series": found},
                                 as_json)))
    assert args == s.save_body(s.checked_read(case, series_id))
    saved = save(authority, "/records/series/%s/retention-checks" % series_id, args, "series_id")
    reply = run(pasted(files["3"], message, {"get_retention_check": case, "save_retention_check": saved},
                       as_json))
    assert reply == s.render_reply(case, saved)
