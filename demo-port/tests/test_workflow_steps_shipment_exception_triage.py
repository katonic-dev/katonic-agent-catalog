"""The workflow of Shipment Exception Triage: its code steps, held to this operator at operator date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the freight system's
read gives every measure, standing and sentence, and code writes the triage.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

SE = "shipment-exception-triage"
if SE not in FORMS:
    pytest.skip("the workflow folder of Shipment Exception Triage is not next to this copy of the operator", allow_module_level=True)

SHIPMENTS = ("SHP-7101", "SHP-7102", "SHP-7103", "SHP-7104", "SHP-7105")
MESSAGE = "Triage shipment exception on %s."


def se_run(client, shipment_id: str):
    """One run of the workflow on this operator: steps 2 to 6 of workflow/README.md."""
    s = step(SE)
    asked = s.find_shipment_id(MESSAGE % shipment_id)
    case = s.checked_read(read(client, "/freight/shipments/%s/exception-triage" % asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, "/freight/shipments/%s/exception-triages" % asked, args, "shipment_id")
    return case, args, saved, s.render_reply(case, saved)


def stopped(function, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        function(*args)
    return str(stop.value)


@pytest.mark.parametrize("shipment_id", SHIPMENTS)
def test_se_a_run_passes_the_checks_of_its_test(client, shipment_id):
    test = the_test(SE, MESSAGE % shipment_id)
    before = read(client, "/freight/shipments/%s" % shipment_id)
    case, args, saved, reply = se_run(client, shipment_id)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], "/freight/shipments/%s/exception-triages" % shipment_id) == []
    after = read(client, "/freight/shipments/%s" % shipment_id)
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_se_every_row_is_a_measure_of_the_system_word_for_word(client):
    case, args, saved, reply = se_run(client, "SHP-7102")
    measures = case["added_by_the_operator"]["rule_measures"]
    assert [(r["point"], r["what_the_records_show"], r["rule"], r["mark"]) for r in args["rows"]] == [
        (m["item"], m["sentence"], m["rule"], m["standing"]) for m in measures]
    assert len(args["rows"]) == 7 and saved["draft"]["drafted_by"] == "Shipment Exception Triage (workflow form)"


def test_se_dangerous_goods_stand_in_a_row_of_their_own_and_in_the_summary(client):
    *_, args, saved, reply = se_run(client, "SHP-7102")
    row = [r for r in args["rows"] if r["mark"] == "safety point"]
    assert len(row) == 1 and row[0]["point"] == "dangerous goods" and "DGD-5227" in row[0]["what_the_records_show"]
    assert "Dangerous goods on board: ILVU 400377 0, class K4, corrosive substances, the terminal's declaration DGD-5227." in reply


def test_se_an_estimate_never_makes_the_shipment_late(client):
    *_, args, saved, reply = se_run(client, "SHP-7101")
    row = [r for r in args["rows"] if r["point"] == "hours late"][0]
    assert row["mark"] == "not late" and "counts no hour" in row["what_the_records_show"]
    assert len(args["rows"]) == 6 and "Dangerous goods" not in reply


def test_se_two_records_that_disagree_are_both_shown_and_settled_first(client):
    *_, args, saved, reply = se_run(client, "SHP-7104")
    assert [r["point"] for r in args["rows"] if r["mark"] == "disagree"] == ["hours late", "contract promise"]
    assert "To settle first: hours late, disagree; contract promise, disagree." in reply
    assert args["proposal"] == "for the operations controller, the records disagree"


def test_se_a_hold_the_rules_do_not_name_is_rules_silent(client):
    *_, args, saved, reply = se_run(client, "SHP-7105")
    assert [r["point"] for r in args["rows"] if r["mark"] == "rules silent"] == ["who holds it"]
    assert args["proposal"] == "for the operations controller, the rules do not cover it"


def test_se_a_shipment_that_arrives_by_the_event_is_triaged(client):
    """Not a test of tests.yaml: the arrival's shipment, SHP-7170, is damaged and goes to the claims team."""
    made = client.post("/admin/simulate/shipment-exception", headers=H).json()
    *_, args, saved, reply = se_run(client, made["item_id"])
    assert args["proposal"] == "for the claims team, a claim to open" and reply.endswith("Proposal: " + args["proposal"])


def test_se_a_shipment_with_no_exception_stops_before_the_save(client):
    """Test 8 of tests.yaml: the system's sentence, and nothing is saved."""
    said = stopped(step(SE).checked_read, read(client, "/freight/shipments/SHP-7150/exception-triage"), "SHP-7150")
    assert said == "No exception is raised on SHP-7150: there is nothing to triage. Nothing was triaged or saved."
    test = the_test(SE, MESSAGE % "SHP-7150")
    assert failures(said, [c for c in test["checks"] if c["check"] in ("says", "does_not_say")]) == []
    assert read(client, "/freight/shipments/SHP-7150/exception-triages")["items"] == []


def test_se_a_shipment_the_system_does_not_hold_ends_at_the_read(client):
    """Test 7 of tests.yaml: the Tool step's read fails with the system's own words and the run ends before any save.
    Where a builder hands the answer on, the next Code step stops with the same words."""
    answer = client.get("/freight/shipments/SHP-7199/exception-triage", headers=H)
    assert answer.status_code == 404 and "No shipment with id SHP-7199" in answer.text
    said = stopped(step(SE).checked_read, answer.json(), "SHP-7199")
    assert "SHP-7199" in said and "nothing was saved" in said and "Proposal:" not in said


@pytest.mark.parametrize("message", [
    "SHP-7101", "Triage shipment exception on SHP-7101.", "shipment_id: SHP-7101", "shipment_id SHP-7101",
    json.dumps({"shipment_id": "SHP-7101"}), json.dumps({"shipment_id": "SHP-7101"}) + " SHP-7101",
    "Triage shipment exception on SHP-7101. SHP-7101", "shp-7101"],
    ids=["bare", "sentence", "field colon", "field space", "form JSON", "form JSON and field", "message and field", "lower case"])
def test_se_the_first_step_reads_the_id_in_every_shape(message):
    assert step(SE).find_shipment_id(message) == "SHP-7101"


@pytest.mark.parametrize("message, fault", [("Triage the late shipment for Brackwater.", "It names none."),
                                            ("Compare SHP-7101 with SHP-7102.", "It names SHP-7101, SHP-7102."),
                                            ("", "It names none.")])
def test_se_a_message_without_one_shipment_id_stops_first(message, fault):
    assert fault in stopped(step(SE).find_shipment_id, message)


def test_se_another_shipment_than_the_one_asked_for_stops(client):
    said = stopped(step(SE).checked_read, read(client, "/freight/shipments/SHP-7101/exception-triage"), "SHP-7102")
    assert "The message names SHP-7102 and the shipment that was read is SHP-7101." in said


def test_se_a_read_that_disagrees_with_itself_stops(client):
    case = read(client, "/freight/shipments/SHP-7104/exception-triage")
    case["added_by_the_operator"]["proposal_the_rules_give"] = "for the claims team, a claim to open"
    assert "its marks give for the operations controller, the records disagree" in stopped(step(SE).checked_read, case, "SHP-7104")
    case = read(client, "/freight/shipments/SHP-7101/exception-triage")
    case["added_by_the_operator"]["rule_measures"][0]["standing"] = "probably late"
    assert "a measure the triage cannot be written from" in stopped(step(SE).checked_read, case, "SHP-7101")


def test_se_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(SE)
    case, args, saved, _ = se_run(client, "SHP-7101")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["rows"][2]["mark"] = "late"
    assert "does not hold the triage that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the triage of SHP-7101 was saved: refused." in stopped(s.render_reply, case, {"applied": False, "detail": "refused"})
    assert s.render_reply(case, {"text": json.dumps(saved)}).startswith("Summary"), "an envelope round the answer"


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("shipment_id", ["SHP-7102", "SHP-7104"])
def test_se_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, shipment_id):
    s = step(SE)
    message = MESSAGE % shipment_id
    files = code_files_of(SE)
    found = run(pasted(files["1"], "", {"trigger.shipment_id": shipment_id}, as_json))
    assert found == shipment_id
    assert run(pasted(files["1"], message, {}, as_json)) == shipment_id
    assert run(pasted(files["1"], json.dumps({"shipment_id": shipment_id}), {"trigger.shipment_id": shipment_id}, as_json)) == shipment_id
    case = read(client, "/freight/shipments/%s/exception-triage" % shipment_id)
    args = json.loads(run(pasted(files["2"], message, {"get_shipment_exception_triage": case, "find_the_shipment": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, shipment_id))
    saved = save(client, "/freight/shipments/%s/exception-triages" % shipment_id, args, "shipment_id")
    reply = run(pasted(files["3"], message, {"get_shipment_exception_triage": case, "save_exception_triage": saved}, as_json))
    assert reply == s.render_reply(case, saved)
