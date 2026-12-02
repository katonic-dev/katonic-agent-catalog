"""The workflow of Shipment Document Discrepancy Review: its code steps, held to this operator at operator date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the customs system's
read gives every measure, standing and sentence, and code writes the review.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

SDR = "shipment-document-discrepancy-review"
if SDR not in FORMS:
    pytest.skip("the workflow folder of Shipment Document Discrepancy Review is not next to this copy of the operator", allow_module_level=True)

CASES = ['DOC-6201', 'DOC-6202', 'DOC-6203', 'DOC-6204']
MESSAGE = "Review document set %s."
READ = "/customs/document-sets/%s/review"
SAVES = "/customs/document-sets/%s/reviews"
RECORD = "/customs/document-sets/%s"


def sdr_run(client, asked_for: str):
    """One run of the workflow on this operator: steps 2 to 6 of workflow/README.md."""
    s = step(SDR)
    asked = s.find_set_id(MESSAGE % asked_for)
    case = s.checked_read(read(client, READ % asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, SAVES % asked, args, "set_id")
    return case, args, saved, s.render_reply(case, saved)


def stopped(function, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        function(*args)
    return str(stop.value)


@pytest.mark.parametrize("asked_for", CASES)
def test_sdr_a_run_passes_the_checks_of_its_test(client, asked_for):
    test = the_test(SDR, MESSAGE % asked_for)
    before = read(client, RECORD % asked_for)
    case, args, saved, reply = sdr_run(client, asked_for)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], SAVES % asked_for) == []
    after = read(client, RECORD % asked_for)
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_sdr_every_row_is_a_measure_of_the_system_word_for_word(client):
    case, args, saved, reply = sdr_run(client, CASES[0])
    measures = case["added_by_the_operator"]["rule_measures"]
    assert [tuple(r.values()) for r in args["rows"]] == [(m["item"], step(SDR).values_as_printed(m), m["rule"], m["standing"]) for m in measures]
    assert saved["draft"]["drafted_by"] == "Shipment Document Discrepancy Review (workflow form)"


def test_sdr_a_record_the_system_does_not_hold_ends_at_the_read(client):
    """The Tool step's read fails with the system's own words and the run ends before any save. Where a builder hands
    the answer on, the next Code step stops with the same words."""
    answer = client.get(READ % "DOC-6299", headers=H)
    assert answer.status_code == 404 and "DOC-6299" in answer.text
    said = stopped(step(SDR).checked_read, answer.json(), "DOC-6299")
    assert "DOC-6299" in said and "nothing was saved" in said and "Proposal:" not in said
    test = the_test(SDR, MESSAGE % "DOC-6299")
    assert failures(said, [c for c in test["checks"] if c["check"] in ("says", "does_not_say")]) == []


@pytest.mark.parametrize("message", [
    "DOC-6201", MESSAGE % "DOC-6201", "set_id: DOC-6201", "set_id DOC-6201",
    json.dumps({"set_id": "DOC-6201"}), json.dumps({"set_id": "DOC-6201"}) + " DOC-6201",
    MESSAGE % "DOC-6201" + " DOC-6201", "DOC-6201".lower()],
    ids=["bare", "sentence", "field colon", "field space", "form JSON", "form JSON and field", "message and field", "lower case"])
def test_sdr_the_first_step_reads_the_id_in_every_shape(message):
    assert step(SDR).find_set_id(message) == "DOC-6201"


@pytest.mark.parametrize("message, fault", [("Review the documents for the steel sinks.", "It names none."),
                                            ("Compare DOC-6201 with DOC-6202.", "It names DOC-6201, DOC-6202."),
                                            ("", "It names none.")])
def test_sdr_a_message_without_one_id_stops_first(message, fault):
    assert fault in stopped(step(SDR).find_set_id, message)


def test_sdr_another_record_than_the_one_asked_for_stops(client):
    said = stopped(step(SDR).checked_read, read(client, READ % "DOC-6201"), "DOC-6202")
    assert "The message names DOC-6202 and the set that was read is DOC-6201." in said


def test_sdr_a_read_that_disagrees_with_itself_stops(client):
    case = read(client, READ % "DOC-6201")
    case["added_by_the_operator"]["proposal_the_rules_give"] = "back to the shipper, discrepancies to correct"
    assert "and its marks give" in stopped(step(SDR).checked_read, case, "DOC-6201")
    case = read(client, READ % "DOC-6201")
    case["added_by_the_operator"]["rule_measures"][0]["standing"] = "probably fine"
    assert "a measure the review cannot be written from" in stopped(step(SDR).checked_read, case, "DOC-6201")


def test_sdr_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(SDR)
    case, args, saved, _ = sdr_run(client, "DOC-6201")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "back to the shipper, discrepancies to correct"
    assert "does not hold the review that was built" in stopped(s.render_reply, case, changed)
    assert "was saved: refused." in stopped(s.render_reply, case, {"applied": False, "detail": "refused"})
    assert s.render_reply(case, {"text": json.dumps(saved)}).startswith("Summary"), "an envelope round the answer"


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("asked_for", ['DOC-6202', 'DOC-6204'])
def test_sdr_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, asked_for):
    s = step(SDR)
    message = MESSAGE % asked_for
    files = code_files_of(SDR)
    found = run(pasted(files["1"], "", {"trigger.set_id": asked_for}, as_json))
    assert found == s.find_set_id(asked_for)
    assert run(pasted(files["1"], message, {}, as_json)) == found
    assert run(pasted(files["1"], json.dumps({"set_id": asked_for}), {"trigger.set_id": asked_for}, as_json)) == found
    case = read(client, READ % found)
    args = json.loads(run(pasted(files["2"], message, {"get_document_set_review": case, "find_the_set": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, SAVES % found, args, "set_id")
    reply = run(pasted(files["3"], message, {"get_document_set_review": case, "save_document_review": saved}, as_json))
    assert reply == s.render_reply(case, saved)


def test_sdr_each_row_gives_the_values_as_printed_then_the_systems_sentence(client):
    *_, args, saved, reply = sdr_run(client, "DOC-6202")
    row = [r for r in args["rows"] if r["field"] == "package count"][0]
    assert row["values_as_printed"].startswith("invoice 560; packing list 560; issued bill SRS-B-44231 556; Package count:")
    assert [r["mark"] for r in args["rows"]] == ["agree", "blank", "discrepancy", "discrepancy", "check digit fails", "agree", "agree"]
    assert "the issued bill SRS-B-44231 of Saltreach Shipping (PTY-1102)" in reply


def test_sdr_a_set_with_no_issued_transport_document_waits_for_it(client):
    *_, args, saved, reply = sdr_run(client, "DOC-6203")
    assert "no issued transport document is held; held: the draft bill TCL-D-72011 of Teskar Container Line (PTY-1104)" in reply
    assert [r["mark"] for r in args["rows"]][-2:] == ["note", "note"]
    assert args["proposal"] == "for the documentation officer, wait for the issued transport document"


def test_sdr_a_field_the_rules_do_not_compare_is_rules_silent_and_settled_first(client):
    *_, args, saved, reply = sdr_run(client, "DOC-6204")
    assert args["rows"][-1]["field"] == "seal on ILVU 620156 4" and args["rows"][-1]["rule"] == "-"
    assert "To settle first: seal on ILVU 620156 4, rules silent." in reply


def test_sdr_a_clean_set_agrees(client):
    *_, args, saved, reply = sdr_run(client, "DOC-6201")
    assert "Every field agrees." in reply and {r["mark"] for r in args["rows"]} == {"agree"}


def test_sdr_a_set_that_arrives_by_the_call_is_reviewed(client):
    """Not a test of tests.yaml: the first set that arrives, DOC-6280, agrees on every field."""
    made = client.post("/admin/simulate/document-set-complete", headers=H).json()
    *_, args, saved, reply = sdr_run(client, made["item_id"])
    assert args["proposal"] == "for the documentation officer, the set agrees"
