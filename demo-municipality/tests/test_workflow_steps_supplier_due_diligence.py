"""The workflow of Supplier Due Diligence: its code steps, held to this authority at the authority's date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the system's read
gives every rule measured, and code writes the check. The case is a supplier and a tender, so step 2 finds two ids.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import (FORMS, code_files_of, failures, one_authority, pasted, read, record_holds, run, save, step,
                                 table_faults, the_test)

SD = "supplier-due-diligence"
if SD not in FORMS:
    pytest.skip("the workflow folder of Supplier Due Diligence is not next to this copy of the authority", allow_module_level=True)

CASES = (("BUS-2108", "TND-9101"), ("BUS-2154", "TND-9101"), ("BUS-2156", "TND-9101"), ("BUS-2155", "TND-9101"),
         ("BUS-2158", "TND-9101"), ("BUS-2159", "TND-9104"))
MESSAGE = "Check supplier %s for tender %s."


@pytest.fixture(scope="module")
def authority():
    return one_authority()


def the_read(client, ids):
    return read(client, "/procurement/suppliers/%s/due-diligence" % ids["supplier_id"], {"tender_id": ids["tender_id"]})


def sd_run(client, supplier_id, tender_id):
    """One run of the workflow on this authority: steps 2 to 6 of workflow/README.md."""
    s = step(SD)
    asked = s.find_case(MESSAGE % (supplier_id, tender_id))
    case = s.checked_read(the_read(client, asked), json.dumps(asked))
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, "/procurement/suppliers/%s/due-diligence-checks" % asked["supplier_id"], args, "supplier_id")
    return case, args, saved, s.render_reply(case, saved)


@pytest.mark.parametrize("supplier_id, tender_id", CASES)
def test_sd_a_run_passes_the_checks_of_its_test(authority, supplier_id, tender_id):
    test = the_test(SD, MESSAGE % (supplier_id, tender_id))
    before = read(authority, "/registry/businesses/%s" % supplier_id)
    case, args, saved, reply = sd_run(authority, supplier_id, tender_id)
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(authority, holds[0], "/procurement/suppliers/%s/due-diligence-checks" % supplier_id) == []
    assert read(authority, "/registry/businesses/%s" % supplier_id) == before


def test_sd_every_rule_is_a_row_with_the_systems_standing(authority):
    case, args, saved, reply = sd_run(authority, "BUS-2108", "TND-9101")
    measures = case["added_by_the_authority"]["rule_measures"]
    assert [(r["check"].split()[0], r["mark"]) for r in args["rows"]] == [(m["rule"], m["standing"]) for m in measures]
    assert args["tender_id"] == "TND-9101" and args["proposal"] == "for the procurement officer, a declared interest to manage"
    assert "STF-417 Teodor Linn, who sits on the evaluation committee of TND-9101" in reply


def test_sd_the_same_name_with_another_identifier_names_no_conflict(authority):
    *_, args, saved, reply = sd_run(authority, "BUS-2154", "TND-9101")
    assert args["rows"][-1]["mark"] == "not a match" and args["proposal"] == "for the procurement officer, nothing found"
    assert "conflict" not in reply.lower()


def test_sd_the_saved_check_is_for_the_tender_asked_for(authority):
    *_, args, saved, reply = sd_run(authority, "BUS-2159", "TND-9104")
    assert saved["draft"]["tender_id"] == "TND-9104"


def test_sd_a_call_that_arrives_by_the_event_is_handled(client):
    made = client.post("/admin/simulate/before-award", headers=H).json()
    ids = step(SD).find_case(made["message"])
    *_, args, saved, reply = sd_run(client, ids["supplier_id"], ids["tender_id"])
    assert saved["applied"] is True and reply.splitlines()[-1].startswith("Proposal: ")


SHAPES = [("Check supplier BUS-2108 for tender TND-9101.", "", ""), ("BUS-2108 TND-9101", "", ""), ("", "BUS-2108", "TND-9101"),
          ("supplier_id: BUS-2108 tender_id: TND-9101", "BUS-2108", "TND-9101"),
          ("supplier_id BUS-2108 tender_id TND-9101", "BUS-2108", "TND-9101"),
          (json.dumps({"supplier_id": "BUS-2108", "tender_id": "TND-9101"}), "BUS-2108", "TND-9101"),
          (json.dumps({"supplier_id": "BUS-2108", "tender_id": "TND-9101"}), "", "")]


@pytest.mark.parametrize("message, supplier, tender", SHAPES)
def test_sd_the_first_step_reads_both_ids_in_every_shape_the_platform_sends(message, supplier, tender):
    want = {"supplier_id": "BUS-2108", "tender_id": "TND-9101"}
    assert step(SD).find_case("%s %s %s" % (message, supplier, tender)) == want
    printed = run(pasted(code_files_of(SD)["1"], message, {"trigger.supplier_id": supplier, "trigger.tender_id": tender}))
    assert json.loads(printed) == want


@pytest.mark.parametrize("message, fault", [("Check the supplier for the roads tender.", "It names none."),
                                            ("Check supplier BUS-2108 for tender TND-9101 and TND-9104.", "It names TND-9101, TND-9104."),
                                            ("Check BUS-2108 and BUS-2154 for tender TND-9101.", "It names BUS-2108, BUS-2154.")])
def test_sd_a_message_without_one_supplier_and_one_tender_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(SD).find_case(message)
    assert fault in str(stop.value)


@pytest.mark.parametrize("supplier_id, tender_id, words", [("BUS-2199", "TND-9101", "No supplier with id BUS-2199"),
                                                           ("BUS-2108", "TND-9199", "No tender with id TND-9199")])
def test_sd_a_supplier_or_a_tender_the_system_does_not_hold_ends_at_the_read(authority, supplier_id, tender_id, words):
    """The two tests of tests.yaml with an id the system does not hold: the Tool step's read fails with the system's own words."""
    answer = authority.get("/procurement/suppliers/%s/due-diligence" % supplier_id, params={"tender_id": tender_id}, headers=H)
    assert answer.status_code == 404 and words in answer.text and "nothing was saved" in answer.text


def test_sd_another_supplier_or_tender_than_the_one_asked_for_stops(authority):
    case = the_read(authority, {"supplier_id": "BUS-2108", "tender_id": "TND-9101"})
    with pytest.raises(SystemExit) as stop:
        step(SD).checked_read(case, {"supplier_id": "BUS-2154", "tender_id": "TND-9101"})
    assert "The message names supplier BUS-2154 and the supplier that was read is BUS-2108." in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        step(SD).checked_read(case, {"supplier_id": "BUS-2108", "tender_id": "TND-9104"})
    assert "The message names tender TND-9104 and the tender that was read is TND-9101." in str(stop.value)


def test_sd_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(authority):
    s = step(SD)
    case, args, saved, _ = sd_run(authority, "BUS-2108", "TND-9101")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the procurement officer, nothing found"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, changed)
    assert "does not hold the supplier check that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, {"applied": False, "message": "refused"})
    assert "did not say that the supplier check of BUS-2108 was saved" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("supplier_id, tender_id", [("BUS-2108", "TND-9101"), ("BUS-2159", "TND-9104")])
def test_sd_the_code_steps_as_pasted_give_what_step_py_gives(authority, as_json, supplier_id, tender_id):
    s = step(SD)
    message = MESSAGE % (supplier_id, tender_id)
    files = code_files_of(SD)
    found = run(pasted(files["1"], "", {"trigger.supplier_id": supplier_id, "trigger.tender_id": tender_id}, as_json))
    assert json.loads(found) == {"supplier_id": supplier_id, "tender_id": tender_id}
    case = the_read(authority, json.loads(found))
    args = json.loads(run(pasted(files["2"], message, {"get_supplier_due_diligence": case, "find_the_case": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(authority, "/procurement/suppliers/%s/due-diligence-checks" % supplier_id, args, "supplier_id")
    reply = run(pasted(files["3"], message, {"get_supplier_due_diligence": case, "save_due_diligence": saved}, as_json))
    assert reply == s.render_reply(case, saved)
