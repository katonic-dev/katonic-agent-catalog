"""The workflow of Vessel Call Readiness: its code steps, held to this operator at operator date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the terminal system's
read gives every measure, standing and sentence, and code writes the check.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

VCR = "vessel-call-readiness"
if VCR not in FORMS:
    pytest.skip("the workflow folder of Vessel Call Readiness is not next to this copy of the operator", allow_module_level=True)

CASES = ['VC-5101', 'VC-5102', 'VC-5103', 'VC-5104', 'VC-5105']
MESSAGE = "Check readiness for vessel call %s."
READ = "/terminal/vessel-calls/%s/readiness"
SAVES = "/terminal/vessel-calls/%s/readiness-checks"
RECORD = "/terminal/vessel-calls/%s"


def vcr_run(client, asked_for: str):
    """One run of the workflow on this operator: steps 2 to 6 of workflow/README.md."""
    s = step(VCR)
    asked = s.find_call_id(MESSAGE % asked_for)
    case = s.checked_read(read(client, READ % asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, SAVES % asked, args, "call_id")
    return case, args, saved, s.render_reply(case, saved)


def stopped(function, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        function(*args)
    return str(stop.value)


@pytest.mark.parametrize("asked_for", CASES)
def test_vcr_a_run_passes_the_checks_of_its_test(client, asked_for):
    test = the_test(VCR, MESSAGE % asked_for)
    before = read(client, RECORD % asked_for)
    case, args, saved, reply = vcr_run(client, asked_for)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], SAVES % asked_for) == []
    after = read(client, RECORD % asked_for)
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_vcr_every_row_is_a_measure_of_the_system_word_for_word(client):
    case, args, saved, reply = vcr_run(client, CASES[0])
    measures = case["added_by_the_operator"]["rule_measures"]
    assert [tuple(r.values()) for r in args["rows"]] == [(m["item"] if m["standing"] == "safety point" else m["rule"], m["sentence"], m["source"], m["standing"]) for m in measures]
    assert saved["draft"]["drafted_by"] == "Vessel Call Readiness (workflow form)"


def test_vcr_a_record_the_system_does_not_hold_ends_at_the_read(client):
    """The Tool step's read fails with the system's own words and the run ends before any save. Where a builder hands
    the answer on, the next Code step stops with the same words."""
    answer = client.get(READ % "VC-5199", headers=H)
    assert answer.status_code == 404 and "VC-5199" in answer.text
    said = stopped(step(VCR).checked_read, answer.json(), "VC-5199")
    assert "VC-5199" in said and "nothing was saved" in said and "Proposal:" not in said
    test = the_test(VCR, MESSAGE % "VC-5199")
    assert failures(said, [c for c in test["checks"] if c["check"] in ("says", "does_not_say")]) == []


@pytest.mark.parametrize("message", [
    "VC-5101", MESSAGE % "VC-5101", "call_id: VC-5101", "call_id VC-5101",
    json.dumps({"call_id": "VC-5101"}), json.dumps({"call_id": "VC-5101"}) + " VC-5101",
    MESSAGE % "VC-5101" + " VC-5101", "VC-5101".lower()],
    ids=["bare", "sentence", "field colon", "field space", "form JSON", "form JSON and field", "message and field", "lower case"])
def test_vcr_the_first_step_reads_the_id_in_every_shape(message):
    assert step(VCR).find_call_id(message) == "VC-5101"


@pytest.mark.parametrize("message, fault", [("Check the call of the Corvane Ardent.", "It names none."),
                                            ("Compare VC-5101 with VC-5102.", "It names VC-5101, VC-5102."),
                                            ("", "It names none.")])
def test_vcr_a_message_without_one_id_stops_first(message, fault):
    assert fault in stopped(step(VCR).find_call_id, message)


def test_vcr_another_record_than_the_one_asked_for_stops(client):
    said = stopped(step(VCR).checked_read, read(client, READ % "VC-5101"), "VC-5102")
    assert "The message names VC-5102 and the call that was read is VC-5101." in said


def test_vcr_a_read_that_disagrees_with_itself_stops(client):
    case = read(client, READ % "VC-5101")
    case["added_by_the_operator"]["proposal_the_rules_give"] = "for the harbour master's office, a rule not met"
    assert "and its marks give" in stopped(step(VCR).checked_read, case, "VC-5101")
    case = read(client, READ % "VC-5101")
    case["added_by_the_operator"]["rule_measures"][0]["standing"] = "probably fine"
    assert "a measure the check cannot be written from" in stopped(step(VCR).checked_read, case, "VC-5101")


def test_vcr_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(VCR)
    case, args, saved, _ = vcr_run(client, "VC-5101")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the harbour master's office, a rule not met"
    assert "does not hold the check that was built" in stopped(s.render_reply, case, changed)
    assert "was saved: refused." in stopped(s.render_reply, case, {"applied": False, "detail": "refused"})
    assert s.render_reply(case, {"text": json.dumps(saved)}).startswith("Summary"), "an envelope round the answer"


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("asked_for", ['VC-5101', 'VC-5104'])
def test_vcr_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, asked_for):
    s = step(VCR)
    message = MESSAGE % asked_for
    files = code_files_of(VCR)
    found = run(pasted(files["1"], "", {"trigger.call_id": asked_for}, as_json))
    assert found == s.find_call_id(asked_for)
    assert run(pasted(files["1"], message, {}, as_json)) == found
    assert run(pasted(files["1"], json.dumps({"call_id": asked_for}), {"trigger.call_id": asked_for}, as_json)) == found
    case = read(client, READ % found)
    args = json.loads(run(pasted(files["2"], message, {"get_vessel_call_readiness": case, "find_the_call": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, SAVES % found, args, "call_id")
    reply = run(pasted(files["3"], message, {"get_vessel_call_readiness": case, "save_vessel_call_readiness": saved}, as_json))
    assert reply == s.render_reply(case, saved)


def test_vcr_the_nine_rules_come_first_then_each_container_of_the_manifest(client):
    *_, args, saved, reply = vcr_run(client, "VC-5101")
    assert [r["rule"] for r in args["rows"]] == ["BR-%d" % n for n in range(1, 10)] + ["ILVU 400501 1", "ILVU 400512 0", "ILVU 400523 8"]
    assert [r["mark"] for r in args["rows"]][9:] == ["safety point"] * 3
    assert "Dangerous goods on the manifest: ILVU 400501 1 (K1), declaration DGD-5210" in reply
    assert "Every rule is met or does not apply." in reply


def test_vcr_a_container_with_no_declaration_is_named_with_none_held(client):
    *_, args, saved, reply = vcr_run(client, "VC-5103")
    assert "ILVU 400567 0 (K2), declaration none held" in reply
    assert [r["rule"] for r in args["rows"] if r["mark"] == "not met"] == ["BR-5", "BR-6", "BR-8"]
    assert args["proposal"] == "back to the shipping line for documents"


def test_vcr_two_draughts_are_both_shown_and_settled_first(client):
    *_, args, saved, reply = vcr_run(client, "VC-5104")
    assert "To settle first: BR-3, disagree." in reply


def test_vcr_a_vessel_with_no_previous_port_is_rules_silent(client):
    *_, args, saved, reply = vcr_run(client, "VC-5105")
    assert "no previous port" in reply and "Dangerous goods" not in reply
    assert [r["rule"] for r in args["rows"] if r["mark"] == "rules silent"] == ["BR-7"]


def test_vcr_a_call_that_arrives_by_the_event_is_checked(client):
    """Not a test of tests.yaml: the first call that arrives, VC-5170, meets every rule."""
    made = client.post("/admin/simulate/pre-arrival-notice", headers=H).json()
    *_, args, saved, reply = vcr_run(client, made["item_id"])
    assert args["proposal"] == "for the harbour master's office, every rule met"


def test_vcr_a_read_without_the_nine_rules_in_order_stops(client):
    case = read(client, READ % "VC-5101")
    case["added_by_the_operator"]["rule_measures"].pop(2)
    assert "does not give the rules BR-1 to BR-9 in order" in stopped(step(VCR).checked_read, case, "VC-5101")
