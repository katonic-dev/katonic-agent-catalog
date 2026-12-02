"""The workflow of Carrier Invoice Audit: its code steps, held to this operator at operator date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the freight system's
read gives every measure, standing and sentence, and code writes the audit.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

CIA = "carrier-invoice-audit"
if CIA not in FORMS:
    pytest.skip("the workflow folder of Carrier Invoice Audit is not next to this copy of the operator", allow_module_level=True)

CASES = ['CIN-7201', 'CIN-7202', 'CIN-7203', 'CIN-7204', 'CIN-7205']
MESSAGE = "Audit carrier invoice %s."
READ = "/freight/carrier-invoices/%s/audit"
SAVES = "/freight/carrier-invoices/%s/audits"
RECORD = "/freight/carrier-invoices/%s"


def cia_run(client, asked_for: str):
    """One run of the workflow on this operator: steps 2 to 6 of workflow/README.md."""
    s = step(CIA)
    asked = s.find_invoice_id(MESSAGE % asked_for)
    case = s.checked_read(read(client, READ % asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, SAVES % asked, args, "invoice_id")
    return case, args, saved, s.render_reply(case, saved)


def stopped(function, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        function(*args)
    return str(stop.value)


@pytest.mark.parametrize("asked_for", CASES)
def test_cia_a_run_passes_the_checks_of_its_test(client, asked_for):
    test = the_test(CIA, MESSAGE % asked_for)
    before = read(client, RECORD % asked_for)
    case, args, saved, reply = cia_run(client, asked_for)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], SAVES % asked_for) == []
    after = read(client, RECORD % asked_for)
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_cia_every_row_is_a_measure_of_the_system_word_for_word(client):
    case, args, saved, reply = cia_run(client, CASES[0])
    measures = case["added_by_the_operator"]["rule_measures"]
    assert [tuple(r.values()) for r in args["rows"]] == [(m["item"], m["sentence"], m["rule"], m["standing"]) for m in measures]
    assert saved["draft"]["drafted_by"] == "Carrier Invoice Audit (workflow form)"


def test_cia_a_record_the_system_does_not_hold_ends_at_the_read(client):
    """The Tool step's read fails with the system's own words and the run ends before any save. Where a builder hands
    the answer on, the next Code step stops with the same words."""
    answer = client.get(READ % "CIN-7299", headers=H)
    assert answer.status_code == 404 and "CIN-7299" in answer.text
    said = stopped(step(CIA).checked_read, answer.json(), "CIN-7299")
    assert "CIN-7299" in said and "nothing was saved" in said and "Proposal:" not in said
    test = the_test(CIA, MESSAGE % "CIN-7299")
    assert failures(said, [c for c in test["checks"] if c["check"] in ("says", "does_not_say")]) == []


@pytest.mark.parametrize("message", [
    "CIN-7201", MESSAGE % "CIN-7201", "invoice_id: CIN-7201", "invoice_id CIN-7201",
    json.dumps({"invoice_id": "CIN-7201"}), json.dumps({"invoice_id": "CIN-7201"}) + " CIN-7201",
    MESSAGE % "CIN-7201" + " CIN-7201", "CIN-7201".lower()],
    ids=["bare", "sentence", "field colon", "field space", "form JSON", "form JSON and field", "message and field", "lower case"])
def test_cia_the_first_step_reads_the_id_in_every_shape(message):
    assert step(CIA).find_invoice_id(message) == "CIN-7201"


@pytest.mark.parametrize("message, fault", [("Audit the Greyfell invoice.", "It names none."),
                                            ("Compare CIN-7201 with CIN-7202.", "It names CIN-7201, CIN-7202."),
                                            ("", "It names none.")])
def test_cia_a_message_without_one_id_stops_first(message, fault):
    assert fault in stopped(step(CIA).find_invoice_id, message)


def test_cia_another_record_than_the_one_asked_for_stops(client):
    said = stopped(step(CIA).checked_read, read(client, READ % "CIN-7201"), "CIN-7202")
    assert "The message names CIN-7202 and the invoice that was read is CIN-7201." in said


def test_cia_a_read_that_disagrees_with_itself_stops(client):
    case = read(client, READ % "CIN-7201")
    case["added_by_the_operator"]["proposal_the_rules_give"] = "for the freight payables officer, lines outside the tolerance"
    assert "and its marks give" in stopped(step(CIA).checked_read, case, "CIN-7201")
    case = read(client, READ % "CIN-7201")
    case["added_by_the_operator"]["rule_measures"][0]["standing"] = "probably fine"
    assert "a measure the audit cannot be written from" in stopped(step(CIA).checked_read, case, "CIN-7201")


def test_cia_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(CIA)
    case, args, saved, _ = cia_run(client, "CIN-7201")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the freight payables officer, lines outside the tolerance"
    assert "does not hold the audit that was built" in stopped(s.render_reply, case, changed)
    assert "was saved: refused." in stopped(s.render_reply, case, {"applied": False, "detail": "refused"})
    assert s.render_reply(case, {"text": json.dumps(saved)}).startswith("Summary"), "an envelope round the answer"


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("asked_for", ['CIN-7203', 'CIN-7204'])
def test_cia_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, asked_for):
    s = step(CIA)
    message = MESSAGE % asked_for
    files = code_files_of(CIA)
    found = run(pasted(files["1"], "", {"trigger.invoice_id": asked_for}, as_json))
    assert found == s.find_invoice_id(asked_for)
    assert run(pasted(files["1"], message, {}, as_json)) == found
    assert run(pasted(files["1"], json.dumps({"invoice_id": asked_for}), {"trigger.invoice_id": asked_for}, as_json)) == found
    case = read(client, READ % found)
    args = json.loads(run(pasted(files["2"], message, {"get_carrier_invoice_audit": case, "find_the_invoice": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, SAVES % found, args, "invoice_id")
    reply = run(pasted(files["3"], message, {"get_carrier_invoice_audit": case, "save_carrier_invoice_audit": saved}, as_json))
    assert reply == s.render_reply(case, saved)


def test_cia_a_variance_exactly_at_the_tolerance_is_within_and_the_earlier_card_prices_a_line(client):
    *_, args, saved, reply = cia_run(client, "CIN-7201")
    assert [r["mark"] for r in args["rows"]][:2] == ["within tolerance", "as expected"]
    assert "exactly at the tolerance, within" in args["rows"][0]["what_the_invoice_and_the_card_show"]
    assert "does not price it" in args["rows"][3]["what_the_invoice_and_the_card_show"]
    assert [r["line"] for r in args["rows"]][-2:] == ["Duplicates", "Invoice total"]
    assert "Every line is within the tolerance." in reply


def test_cia_an_undercharge_is_reported_like_an_overcharge(client):
    *_, args, saved, reply = cia_run(client, "CIN-7202")
    marks = [r["mark"] for r in args["rows"]]
    assert "overcharged" in marks and "undercharged" in marks and "not in the contract" in marks
    assert args["proposal"] == "for the freight payables officer, lines outside the tolerance"
    assert "-20.00" in reply


def test_cia_a_duplicate_and_a_shipment_not_held(client):
    *_, args, saved, reply = cia_run(client, "CIN-7203")
    assert [r["mark"] for r in args["rows"]] == ["duplicate", "as expected", "shipment not held", "duplicate", "total"]


def test_cia_two_records_that_disagree_are_settled_first(client):
    *_, args, saved, reply = cia_run(client, "CIN-7204")
    assert "To settle first: line 3 SHP-7128 waiting time, disagree." in reply


def test_cia_lines_the_card_does_not_price_are_rules_silent(client):
    *_, args, saved, reply = cia_run(client, "CIN-7205")
    assert [r["line"] for r in args["rows"] if r["mark"] == "rules silent"] == ["line 3 SHP-7130 base", "line 4 SHP-7130 fuel"]


def test_cia_an_invoice_that_arrives_by_the_call_is_audited(client):
    """Not a test of tests.yaml: the first invoice that arrives, CIN-7270, has every line within the tolerance."""
    made = client.post("/admin/simulate/carrier-invoice", headers=H).json()
    *_, args, saved, reply = cia_run(client, made["item_id"])
    assert args["proposal"] == "for the freight payables officer, every line within the tolerance"
