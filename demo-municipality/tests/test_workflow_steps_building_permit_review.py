"""The workflow of Building Permit Review: its code steps, held to this authority at authority date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the licensing system's
read of a building permit application gives every rule measured, and code writes the review.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

BPR = "building-permit-review"
if BPR not in FORMS:
    pytest.skip("the workflow folder of Building Permit Review is not next to this copy of the authority", allow_module_level=True)

APPLICATIONS = ("BPA-5301", "BPA-5302", "BPA-5303", "BPA-5304", "BPA-5305")
READ = "/licensing/building-permit-applications/%s"
SAVED = "/licensing/building-permit-applications/%s/reviews"


def bpr_run(client, application_id: str):
    """One run of the workflow on this authority: steps 2 to 6 of workflow/README.md."""
    s = step(BPR)
    asked = s.find_application_id("Review building permit application %s." % application_id)
    case = s.checked_read(read(client, READ % asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, SAVED % asked, args, "application_id")
    return case, args, saved, s.render_reply(case, saved)


def held(application):
    """The application as it stands, without the count of drafts on file."""
    return {k: v for k, v in application.items() if k != "drafts_on_file"}


@pytest.mark.parametrize("application_id", APPLICATIONS)
def test_bpr_a_run_passes_the_checks_of_its_test(client, application_id):
    test = the_test(BPR, "Review building permit application %s." % application_id)
    before = read(client, READ % application_id)
    case, args, saved, reply = bpr_run(client, application_id)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], SAVED % application_id) == []
    after = read(client, READ % application_id)
    assert held(after) == held(before) and after["status"] == "awaiting review"


def test_bpr_the_reply_has_the_shape_the_desk_reads(client):
    *_, reply = bpr_run(client, "BPA-5301")
    lines = reply.splitlines()
    assert lines[0] == "Summary"
    saved_at = next(i for i, line in enumerate(lines) if line.startswith("Saved: version"))
    assert 2 <= saved_at <= 6, "at most six lines under the heading, the last of them the Saved line"
    assert lines[saved_at + 1] == "" and lines[saved_at + 2] == "Draft building permit review. For the building control officer. Not issued."
    assert lines[-2] == "" and lines[-1].startswith("Proposal: ")
    table = [line for line in lines if line.startswith("|")]
    assert table[0] == "| # | Rule | What the drawings show | Worked out | Source | Mark |"
    assert all(line.count("|") == 7 for line in table)


def test_bpr_a_vulnerable_objector_has_a_row_of_their_own_right_after_br_9(client):
    *_, args, saved, reply = bpr_run(client, "BPA-5301")
    assert [r["rule"].split()[0] for r in args["rows"]] == ["BR-%d" % n for n in range(1, 10)] + ["Objector"]
    row = args["rows"][-1]
    assert row == {"rule": "Objector with a vulnerability flag",
                   "what_the_drawings_show": "objection received 12 Nov 2026: Loss of light to her ground-floor flat at 7 "
                                             "Tannery Yard. The east side path narrowed to 0.8 m.",
                   "worked_out": "RES-3131 Ilse Marrow, an objector, has the registry's vulnerability flag: a registered disability.",
                   "source": "RES-3131", "mark": "vulnerable resident"}
    assert args["proposal"] == "back to the applicant, the drawings do not meet the rules"
    assert "RES-3131 Ilse Marrow, an objector, has the registry's vulnerability flag: a registered disability." in args["summary"]


def test_bpr_two_heights_on_either_side_of_the_heritage_limit_are_both_given(client):
    *_, args, saved, reply = bpr_run(client, "BPA-5303")
    rules = [r["rule"] for r in args["rows"]]
    assert "BR-8 materials, Heritage materials and height" in rules and "BR-8 height, Heritage materials and height" in rules
    height = next(r for r in args["rows"] if r["rule"].startswith("BR-8 height"))
    assert height["mark"] == "disagree" and height["what_the_drawings_show"] == "height 13.1 m by the drawings; height 11.8 m by the application form"
    assert height["worked_out"].endswith("Neither figure is chosen.")
    assert args["proposal"] == "for the building control officer, the records disagree"


def test_bpr_a_site_without_premises_names_the_site_and_guesses_no_zone(client):
    *_, args, saved, reply = bpr_run(client, "BPA-5304")
    assert all(r["what_the_drawings_show"].startswith("site Berth 4, Old Harbour quay; ") for r in args["rows"])
    assert [r["mark"] for r in args["rows"]].count("rules silent") == 6
    assert args["rows"][0]["what_the_drawings_show"] == "site Berth 4, Old Harbour quay; no plot area given; footprint after the work 140 square metres"
    assert args["proposal"] == "for the building control officer, the rules do not cover it"


def test_bpr_figures_exactly_on_a_limit_are_met(client):
    *_, args, saved, reply = bpr_run(client, "BPA-5305")
    assert args["rows"][0]["mark"] == "met" and "exactly on the industrial limit of 75%" in args["rows"][0]["worked_out"]
    assert args["rows"][0]["what_the_drawings_show"] == "plot area 1,200 square metres; footprint after the work 900 square metres (640 existing, 260 new)"


def test_bpr_an_application_that_arrives_by_the_event_is_reviewed(client):
    """The arrival building-permit-application adds an application from a template; its comment period has ended."""
    made = client.post("/admin/simulate/building-permit-application", headers=H).json()
    *_, args, saved, reply = bpr_run(client, made["item_id"])
    assert args["rows"][8]["rule"].startswith("BR-9") and args["rows"][8]["mark"] == "met"
    assert reply.splitlines()[-1].startswith("Proposal: ")


@pytest.mark.parametrize("message, fault", [("Review the building permit application.", "It names none."),
                                            ("Compare BPA-5301 with BPA-5302.", "It names BPA-5301, BPA-5302.")])
def test_bpr_a_message_without_one_application_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(BPR).find_application_id(message)
    assert fault in str(stop.value)


def test_bpr_an_application_the_system_does_not_hold_ends_at_the_read(client):
    """The test of BPA-5399: the Tool step's read fails with the system's own words and the run ends before any save."""
    answer = client.get(READ % "BPA-5399", headers=H)
    assert answer.status_code == 404 and "No building permit application with id BPA-5399" in answer.text
    assert "nothing was saved" in answer.text


def test_bpr_another_application_than_the_one_asked_for_stops(client):
    with pytest.raises(SystemExit) as stop:
        step(BPR).checked_read(read(client, READ % "BPA-5301"), "BPA-5302")
    assert "The message names BPA-5302 and the application that was read is BPA-5301." in str(stop.value)


def test_bpr_a_read_that_lacks_a_part_stops(client):
    case = read(client, READ % "BPA-5301")
    del case["added_by_the_authority"]["rule_measures"]
    with pytest.raises(SystemExit) as stop:
        step(BPR).checked_read(case, "BPA-5301")
    assert "lacks rule_measures" in str(stop.value) and str(stop.value).endswith("Nothing was prepared or saved.")


def test_bpr_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(BPR)
    case, args, saved, _ = bpr_run(client, "BPA-5301")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the building control officer to decide, every rule met"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, changed)
    assert "does not hold the review that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, {"applied": False, "message": "refused"})
    assert "did not say that the review of BPA-5301 was saved" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("application_id", ["BPA-5301", "BPA-5303"])
def test_bpr_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, application_id):
    s = step(BPR)
    message = "Review building permit application %s." % application_id
    files = code_files_of(BPR)
    found = run(pasted(files["1"], "", {"trigger.application_id": application_id}, as_json))
    assert found == application_id
    assert run(pasted(files["1"], message, {}, as_json)) == application_id
    case = read(client, READ % application_id)
    args = json.loads(run(pasted(files["2"], message, {"get_building_permit_review": case, "find_the_application": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, application_id))
    saved = save(client, SAVED % application_id, args, "application_id")
    reply = run(pasted(files["3"], message, {"get_building_permit_review": case, "save_building_permit_review": saved}, as_json))
    assert reply == s.render_reply(case, saved)
