"""The workflow of Grant Application Screening: its code steps, held to this authority at authority date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the grants system's
read of an application for screening gives every finding, and code writes the screening.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

GAS = "grant-application-screening"
if GAS not in FORMS:
    pytest.skip("the workflow folder of Grant Application Screening is not next to this copy of the authority", allow_module_level=True)

APPLICATIONS = ("GAP-8101", "GAP-8102", "GAP-8103", "GAP-8104", "GAP-8105")
OWNERS = ("Ada Penrose", "Lotte Ferrier", "Arlo Whitcombe", "Bettany Coyle", "Daria Venn")


def gas_run(client, application_id: str):
    """One run of the workflow on this authority: steps 2 to 6 of workflow/README.md."""
    s = step(GAS)
    asked = s.find_application_id("Screen grant application %s." % application_id)
    case = s.checked_read(read(client, "/grants/applications/%s/screening" % asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, "/grants/applications/%s/screenings" % asked, args, "application_id")
    return case, args, saved, s.render_reply(case, saved)


@pytest.mark.parametrize("application_id", APPLICATIONS)
def test_gas_a_run_passes_the_checks_of_its_test(client, application_id):
    test = the_test(GAS, "Screen grant application %s." % application_id)
    before = read(client, "/grants/applications/%s" % application_id)
    case, args, saved, reply = gas_run(client, application_id)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], "/grants/applications/%s/screenings" % application_id) == []
    after = read(client, "/grants/applications/%s" % application_id)
    assert after["status"] == before["status"] == "submitted" and after["amount_awarded_usd"] is None
    assert not any(name in reply for name in OWNERS), "an owner of the applicant is named"


def test_gas_the_reply_has_the_shape_the_desk_reads(client):
    *_, reply = gas_run(client, "GAP-8101")
    lines = reply.splitlines()
    assert lines[0] == "Summary"
    saved_at = next(i for i, line in enumerate(lines) if line.startswith("Saved: version"))
    assert 2 <= saved_at <= 6, "at most six lines under the heading, the last of them the Saved line"
    assert lines[saved_at + 1] == "" and lines[saved_at + 2] == "Draft grant screening. For the grants panel secretary. Not issued."
    assert lines[-2] == "" and lines[-1].startswith("Proposal: ")
    table = [line for line in lines if line.startswith("|")]
    assert table[0] == "| # | Criterion | What the application shows | Source | Mark |"
    assert all(line.count("|") == 6 for line in table)
    assert len(table) == 2 + 11, "two amount rows, GC-1 to GC-8 and one GC-9 row"


def test_gas_the_rows_are_the_two_amounts_then_each_criterion_in_order(client):
    *_, args, saved, reply = gas_run(client, "GAP-8101")
    assert [r["criterion"] for r in args["rows"]] == [
        "Amount applied for", "Amount awarded", "GC-1 Legal form", "GC-2 Project sites", "GC-3 Amount and cap",
        "GC-4 Match funding", "GC-5 Budget", "GC-6 Planned dates", "GC-7 Grant reports", "GC-8 Money owed",
        "GC-9 Declared interests"]
    assert args["rows"][1]["what_the_application_shows"] == "Amount awarded: none; the grants panel decides"
    assert [r["mark"] for r in args["rows"][:2]] == ["recorded", "recorded"]


def test_gas_a_declared_interest_on_the_panel_has_a_row_of_its_own_and_changes_no_proposal(client):
    *_, args, saved, reply = gas_run(client, "GAP-8101")
    gc9 = args["rows"][-1]
    assert gc9["source"] == "DEC-451" and gc9["mark"] == "keep off the panel"
    assert gc9["what_the_application_shows"] == (
        "DEC-451: STF-413 Corvin Ashby declared on 3 Feb 2026 an interest, a trustee; it names BUS-2111. STF-413 sits on "
        "the panel of GRD-84: keep off the panel for this application. This criterion never counts against the applicant: "
        "it changes who decides.")
    assert args["proposal"] == "for the grants panel, every criterion met"
    assert "STF-413 Corvin Ashby, keep off the panel (DEC-451); GC-9 never counts against the applicant." in args["summary"]


def test_gas_a_declared_interest_off_the_panel_is_recorded(client):
    *_, args, saved, reply = gas_run(client, "GAP-8102")
    assert args["rows"][-1]["source"] == "DEC-452" and args["rows"][-1]["mark"] == "recorded"
    assert args["proposal"] == "for the grants panel, a criterion not met"


def test_gas_with_no_declaration_gc9_is_one_row_marked_met(client):
    *_, args, saved, reply = gas_run(client, "GAP-8103")
    gc9 = args["rows"][-1]
    assert gc9["mark"] == "met" and gc9["source"] == "BUS-2151"
    assert gc9["what_the_application_shows"] == "No interest declaration names BUS-2151, its owner of record or a beneficial owner."
    assert args["proposal"] == "back to the applicant, the budget does not add up"


def test_gas_records_that_disagree_are_both_given_and_neither_is_chosen(client):
    *_, args, saved, reply = gas_run(client, "GAP-8104")
    gc6 = args["rows"][7]
    assert gc6["mark"] == "disagree" and gc6["what_the_application_shows"].endswith("neither is chosen.")
    assert args["proposal"] == "for the grants panel secretary, the records disagree"


def test_gas_rules_silent_comes_first(client):
    *_, args, saved, reply = gas_run(client, "GAP-8105")
    assert args["rows"][2]["mark"] == "rules silent"
    assert args["proposal"] == "for the grants manager, the criteria do not cover it"


def test_gas_the_proposal_takes_the_first_that_holds(client):
    s = step(GAS)
    case = read(client, "/grants/applications/GAP-8103/screening")
    measures = case["added_by_the_authority"]["criterion_measures"]
    assert s.proposal(case) == s.BUDGET
    measures[6]["standing"] = "not met"           # GC-7 too: no longer GC-5 alone
    assert s.proposal(case) == s.NOT_MET
    measures[5]["standing"] = "disagree"
    assert s.proposal(case) == s.DISAGREE
    measures[0]["standing"] = "rules silent"
    assert s.proposal(case) == s.SILENT
    measures[8]["standing"] = "not met"           # GC-9 never changes the proposal
    assert s.proposal(case) == s.SILENT


@pytest.mark.parametrize("message, fault", [("Screen the community garden application.", "It names none."),
                                            ("Compare GAP-8101 with GAP-8102.", "It names GAP-8101, GAP-8102.")])
def test_gas_a_message_without_one_application_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(GAS).find_application_id(message)
    assert fault in str(stop.value)


def test_gas_the_same_id_in_the_message_and_the_form_is_one_id():
    assert step(GAS).find_application_id("Screen grant application GAP-8101. GAP-8101") == "GAP-8101"


def test_gas_an_application_the_system_does_not_hold_ends_at_the_read(client):
    """The test of GAP-8199: the Tool step's read fails with the system's own words and the run ends before any save."""
    answer = client.get("/grants/applications/GAP-8199/screening", headers=H)
    assert answer.status_code == 404 and "No grant application with id GAP-8199" in answer.text
    assert "nothing was saved" in answer.text


def test_gas_another_application_than_the_one_asked_for_stops(client):
    with pytest.raises(SystemExit) as stop:
        step(GAS).checked_read(read(client, "/grants/applications/GAP-8101/screening"), "GAP-8102")
    assert "The message names GAP-8102 and the application that was read is GAP-8101." in str(stop.value)


def test_gas_a_read_that_lacks_a_part_or_a_criterion_stops(client):
    case = read(client, "/grants/applications/GAP-8101/screening")
    del case["added_by_the_authority"]["interest_declarations"]
    with pytest.raises(SystemExit) as stop:
        step(GAS).checked_read(case, "GAP-8101")
    assert "lacks interest_declarations" in str(stop.value) and str(stop.value).endswith("Nothing was prepared or saved.")
    case = read(client, "/grants/applications/GAP-8101/screening")
    del case["added_by_the_authority"]["criterion_measures"][4]
    with pytest.raises(SystemExit) as stop:
        step(GAS).checked_read(case, "GAP-8101")
    assert "not GC-1 to GC-9 in order" in str(stop.value)


def test_gas_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(GAS)
    case, args, saved, _ = gas_run(client, "GAP-8101")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the grants panel, a criterion not met"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, changed)
    assert "does not hold the screening that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, {"applied": False, "message": "refused"})
    assert "did not say that the screening of GAP-8101 was saved" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("application_id", ["GAP-8101", "GAP-8104"])
def test_gas_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, application_id):
    s = step(GAS)
    message = "Screen grant application %s." % application_id
    files = code_files_of(GAS)
    found = run(pasted(files["1"], "", {"trigger.application_id": application_id}, as_json))
    assert found == application_id
    assert run(pasted(files["1"], message, {}, as_json)) == application_id
    case = read(client, "/grants/applications/%s/screening" % application_id)
    args = json.loads(run(pasted(files["2"], message, {"get_grant_application_screening": case,
                                                       "find_the_application": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, application_id))
    saved = save(client, "/grants/applications/%s/screenings" % application_id, args, "application_id")
    reply = run(pasted(files["3"], message, {"get_grant_application_screening": case, "save_grant_screening": saved}, as_json))
    assert reply == s.render_reply(case, saved)
