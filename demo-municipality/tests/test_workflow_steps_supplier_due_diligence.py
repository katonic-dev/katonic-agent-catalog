"""The workflow of Supplier Due Diligence: its code steps, held to this authority at authority date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the procurement
system's read of a supplier checked for a tender gives every rule's measure, and code writes the check.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

SDD = "supplier-due-diligence"
if SDD not in FORMS:
    pytest.skip("the workflow folder of Supplier Due Diligence is not next to this copy of the authority", allow_module_level=True)

CASES = (("BUS-2108", "TND-9101"), ("BUS-2154", "TND-9101"), ("BUS-2156", "TND-9101"), ("BUS-2155", "TND-9101"),
         ("BUS-2158", "TND-9101"), ("BUS-2159", "TND-9104"))


def message_for(supplier_id, tender_id):
    return "Check supplier %s for tender %s." % (supplier_id, tender_id)


def sdd_run(client, supplier_id: str, tender_id: str):
    """One run of the workflow on this authority: steps 2 to 6 of workflow/README.md."""
    s = step(SDD)
    asked = s.find_ids(message_for(supplier_id, tender_id))
    path = "/procurement/suppliers/%s/due-diligence?tender_id=%s" % (asked["supplier_id"], asked["tender_id"])
    case = s.checked_read(read(client, path), json.dumps(asked))
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, "/procurement/suppliers/%s/due-diligence-checks" % args["supplier_id"], args, "supplier_id")
    return case, args, saved, s.render_reply(case, saved)


def held(client, supplier_id, tender_id):
    """The supplier's bids on the tender and its debarment entries, as they stand."""
    case = read(client, "/procurement/suppliers/%s/due-diligence?tender_id=%s" % (supplier_id, tender_id))
    return case["bids_on_the_tender"], case["debarment_entries"]


@pytest.mark.parametrize("supplier_id, tender_id", CASES)
def test_sdd_a_run_passes_the_checks_of_its_test(client, supplier_id, tender_id):
    test = the_test(SDD, message_for(supplier_id, tender_id))
    before = held(client, supplier_id, tender_id)
    case, args, saved, reply = sdd_run(client, supplier_id, tender_id)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    path = "/procurement/suppliers/%s/due-diligence-checks?tender_id=%s" % (supplier_id, tender_id)
    assert holds and record_holds(client, holds[0], path) == []
    assert held(client, supplier_id, tender_id) == before


def test_sdd_the_reply_has_the_shape_the_desk_reads(client):
    *_, reply = sdd_run(client, "BUS-2108", "TND-9101")
    lines = reply.splitlines()
    assert lines[0] == "Summary"
    saved_at = next(i for i, line in enumerate(lines) if line.startswith("Saved: version"))
    assert 2 <= saved_at <= 6, "at most six lines under the heading, the last of them the Saved line"
    assert lines[saved_at + 1] == "" and lines[saved_at + 2] == "Draft supplier check. For the procurement officer. Not issued."
    assert lines[-2] == "" and lines[-1].startswith("Proposal: ")
    table = [line for line in lines if line.startswith("|")]
    assert table[0] == "| # | Check | What the records show | Source | Mark |"
    assert all(line.count("|") == 6 for line in table)
    assert len(table) == 2 + 7, "one row for each rule, SD-1 to SD-7"


def test_sdd_a_declared_interest_matched_by_identifier_names_the_staff_member(client):
    *_, args, saved, reply = sdd_run(client, "BUS-2108", "TND-9101")
    assert [r["check"] for r in args["rows"]] == ["SD-1 Debarment", "SD-2 Tax clearance", "SD-3 Insurance", "SD-4 Money owed",
                                                  "SD-5 Terminations", "SD-6 Late milestones", "SD-7 Declared interests"]
    assert args["rows"][0]["mark"] == "recorded" and args["rows"][6]["mark"] == "declared interest"
    assert args["rows"][3]["source"] == "-"
    assert "DEC-455: STF-417 Teodor Linn sits on the evaluation committee of TND-9101." in args["summary"]
    assert args["proposal"] == "for the procurement officer, a declared interest to manage"


def test_sdd_a_name_that_is_not_a_match_names_no_conflict(client):
    *_, args, saved, reply = sdd_run(client, "BUS-2154", "TND-9101")
    assert args["rows"][6]["mark"] == "not a match" and args["rows"][6]["source"] == "DEC-456"
    assert "DEC-456" not in args["summary"], "a declaration that is not a match is not named in the summary"
    assert args["proposal"] == "for the procurement officer, nothing found"


def test_sdd_a_rule_met_with_no_source_has_a_hyphen(client):
    *_, args, saved, reply = sdd_run(client, "BUS-2156", "TND-9101")
    assert args["rows"][6]["source"] == "-" and args["rows"][6]["mark"] == "met"
    assert args["rows"][0]["mark"] == "not met" and args["proposal"] == "for the procurement manager, an active debarment entry"


def test_sdd_the_proposal_takes_the_first_that_holds(client):
    s = step(SDD)
    case = read(client, "/procurement/suppliers/BUS-2155/due-diligence?tender_id=TND-9101")
    measures = case["added_by_the_authority"]["rule_measures"]
    assert s.proposal(case) == s.A_FINDING
    measures[6]["standing"] = "declared interest"
    assert s.proposal(case) == s.DECLARED
    measures[0]["standing"] = "not met"
    assert s.proposal(case) == s.DEBARRED
    measures[5]["standing"] = "disagree"
    assert s.proposal(case) == s.DISAGREE
    measures[1]["standing"] = "rules silent"
    assert s.proposal(case) == s.SILENT
    case = read(client, "/procurement/suppliers/BUS-2108/due-diligence?tender_id=TND-9101")
    case["added_by_the_authority"]["rule_measures"][6]["standing"] = "met"
    assert s.proposal(case) == s.NOTHING_FOUND, "an expired debarment entry, recorded, changes nothing"


@pytest.mark.parametrize("message, fault", [("Check supplier BUS-2108 before the award.", "one tender by its id"),
                                            ("Check the supplier for tender TND-9101.", "one supplier by its id"),
                                            ("Check BUS-2108 and BUS-2154 for tender TND-9101.", "It names BUS-2108, BUS-2154.")])
def test_sdd_a_message_without_one_supplier_and_one_tender_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(SDD).find_ids(message)
    assert fault in str(stop.value)


def test_sdd_the_fields_and_the_message_give_the_same_ids():
    found = step(SDD).find_ids("Check supplier BUS-2108 for tender TND-9101. BUS-2108 TND-9101")
    assert found == {"supplier_id": "BUS-2108", "tender_id": "TND-9101"}
    assert step(SDD).find_ids("A call before an award: Check supplier BUS-2108 for tender TND-9101. BUS-2108 ") == found


@pytest.mark.parametrize("path, words", [
    ("/procurement/suppliers/BUS-2199/due-diligence?tender_id=TND-9101", "No supplier with id BUS-2199"),
    ("/procurement/suppliers/BUS-2108/due-diligence?tender_id=TND-9199", "No tender with id TND-9199")])
def test_sdd_a_supplier_or_a_tender_the_system_does_not_hold_ends_at_the_read(client, path, words):
    """The tests of BUS-2199 and TND-9199: the Tool step's read fails with the system's own words and the run ends
    before any save."""
    answer = client.get(path, headers=H)
    assert answer.status_code == 404 and words in answer.text and "nothing was saved" in answer.text


def test_sdd_another_supplier_or_tender_than_the_one_asked_for_stops(client):
    case = read(client, "/procurement/suppliers/BUS-2108/due-diligence?tender_id=TND-9101")
    with pytest.raises(SystemExit) as stop:
        step(SDD).checked_read(case, {"supplier_id": "BUS-2154", "tender_id": "TND-9101"})
    assert "The message names BUS-2154 and the supplier that was read is BUS-2108." in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        step(SDD).checked_read(case, json.dumps({"supplier_id": "BUS-2108", "tender_id": "TND-9104"}))
    assert "The message names TND-9104 and the tender that was read is TND-9101." in str(stop.value)


def test_sdd_a_read_that_lacks_a_part_or_a_rule_stops(client):
    case = read(client, "/procurement/suppliers/BUS-2108/due-diligence?tender_id=TND-9101")
    del case["added_by_the_authority"]["bids_sentence"]
    with pytest.raises(SystemExit) as stop:
        step(SDD).checked_read(case)
    assert "lacks bids_sentence" in str(stop.value) and str(stop.value).endswith("Nothing was prepared or saved.")
    case = read(client, "/procurement/suppliers/BUS-2108/due-diligence?tender_id=TND-9101")
    del case["added_by_the_authority"]["rule_measures"][2]
    with pytest.raises(SystemExit) as stop:
        step(SDD).checked_read(case)
    assert "not SD-1 to SD-7 in order" in str(stop.value)


def test_sdd_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(SDD)
    case, args, saved, _ = sdd_run(client, "BUS-2108", "TND-9101")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the procurement officer, nothing found"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, changed)
    assert "does not hold the check that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, {"applied": False, "message": "refused"})
    assert "did not say that the check of BUS-2108 for TND-9101 was saved" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("supplier_id, tender_id", [("BUS-2108", "TND-9101"), ("BUS-2158", "TND-9101")])
def test_sdd_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, supplier_id, tender_id):
    s = step(SDD)
    message = message_for(supplier_id, tender_id)
    files = code_files_of(SDD)
    found = run(pasted(files["1"], "", {"trigger.supplier_id": supplier_id, "trigger.tender_id": tender_id}, as_json))
    assert json.loads(found) == {"supplier_id": supplier_id, "tender_id": tender_id}
    assert run(pasted(files["1"], message, {}, as_json)) == found
    case = read(client, "/procurement/suppliers/%s/due-diligence?tender_id=%s" % (supplier_id, tender_id))
    args = json.loads(run(pasted(files["2"], message, {"get_supplier_due_diligence": case, "find_the_case": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, "/procurement/suppliers/%s/due-diligence-checks" % supplier_id, args, "supplier_id")
    reply = run(pasted(files["3"], message, {"get_supplier_due_diligence": case, "save_due_diligence": saved}, as_json))
    assert reply == s.render_reply(case, saved)
