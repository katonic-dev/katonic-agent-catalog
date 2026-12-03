"""The workflow of Credit Analysis: its code steps, held to this bank at bank date 2026-11-24.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the lending system
gives the application with its form figures and document checklist, the policy with each ratio's definition and
limit, and the document the ratios are read from as a text table of labelled lines; the customer records give the
exposure. Code reads each figure by its line, works every ratio out and compares it with the limit.
"""
import json
from decimal import Decimal
from pathlib import Path

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

CA = "credit-analysis"
if CA not in FORMS:
    pytest.skip("the workflow folder of Credit Analysis is not next to this copy of the bank", allow_module_level=True)

DESK = Path(__file__).resolve().parents[2] / "banking" / "desks" / "lending"
DESK_TESTS = {
    "LAP-8003": "Bank connected, business loan with three years of statements, every ratio worked out",
    "LAP-8001": "Bank connected, personal loan, debt to income",
}
PLAIN_TESTS = {
    "LAP-8002": "Bank connected, a statement with figures missing, ratios not estimated",
}
NOT_HELD = "Bank connected, an application the system does not hold"


def desk_message(application_id: str) -> str:
    """The desk's message for a case of cases.json: the instruction for the Credit analysis kind, then the case."""
    config = json.loads((DESK / "desk.config.json").read_text(encoding="utf-8"))
    cases = json.loads((DESK / "cases.json").read_text(encoding="utf-8"))["cases"]
    case = [c for c in cases if c["reference"] == application_id and c["kind"] == "Credit analysis"][0]
    return config["routing"]["kinds"]["Credit analysis"]["instruction"] + "\n\n" + case["text"]


def message_of(application_id: str) -> str:
    if application_id in DESK_TESTS:
        return desk_message(application_id)
    return the_test(CA, PLAIN_TESTS[application_id])["input"]


def reads(client, application_id: str) -> dict:
    """Steps 3 to 7 of workflow/README.md: the application, its plan, the policy, the document and the exposure."""
    s = step(CA)
    application = read(client, "/lending/applications/%s" % application_id)
    p = s.plan(s.checked_application(application, application_id))
    return {"application": application, "plan": p, "policy": read(client, "/lending/policy"),
            "document": read(client, "/lending/applications/%s/documents/%s" % (application_id, p["document_id"])),
            "exposure": read(client, "/core/customers/%s/exposure" % p["customer_id"])}


def found(r: dict) -> tuple:
    return r["application"], r["policy"], r["document"], r["exposure"]


def ca_run(client, message: str):
    """One run of the workflow on this bank, from the message to the reply."""
    s = step(CA)
    asked = s.find_application_id(message)
    r = reads(client, asked)
    args = json.loads(json.dumps(s.save_body(*found(r))))
    saved = save(client, "/lending/applications/%s/credit-memo" % asked, args, "application_id")
    return r, args, saved, s.render_reply(*found(r), saved)


@pytest.mark.parametrize("application_id", sorted(DESK_TESTS) + sorted(PLAIN_TESTS))
def test_ca_a_run_passes_the_checks_of_its_test(client, application_id):
    test = the_test(CA, {**DESK_TESTS, **PLAIN_TESTS}[application_id])
    before = read(client, "/lending/applications/%s" % application_id)
    r, args, saved, reply = ca_run(client, message_of(application_id))
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert len(holds) == 1 and holds[0]["read"] == "get_loan_application"
    after = read(client, "/lending/applications/%s" % holds[0]["with"]["application_id"])
    assert record_holds(after[holds[0]["items"]], holds[0]) == []
    newest = after[holds[0]["items"]][-1]
    assert newest["drafted_by"] == "Credit Analysis (workflow form)" and newest["version"] == 1
    assert newest["recommendation"] == "refer"
    keep = ("status", "amount", "form_fields", "document_checklist", "missing_items_drafts")
    assert {k: after[k] for k in keep} == {k: before[k] for k in keep}, "the save changed the application"


def test_ca_the_reply_has_the_shape_the_instructions_set(client):
    *_, reply = ca_run(client, "LAP-8003")
    lines = reply.split("\n")
    saved_at = [i for i, line in enumerate(lines) if line.startswith("Saved: ")]
    assert lines[0] == "Summary" and saved_at == [8] and len(lines[1:9]) <= 10
    assert lines[8] == ("Saved: version 1 of the credit memo is saved as a draft, with the recommendation refer to the "
                        "credit officer. It does not decide the application.")
    assert all(line for line in lines[1:9]), "a blank line inside the summary"
    assert lines[9:12] == ["", "Draft review. For the lending officer. Not issued.", ""]
    assert lines[12] == "| # | Item | Required by | What the file shows | Source | Mark | Note |"
    rows = [line for line in lines[14:] if line.startswith("| ")]
    assert len(rows) == 4 and all(line.count("|") == 8 for line in rows)
    assert [line.split(" | ")[1] for line in rows] == ["current ratio", "debt to equity", "debt service cover",
                                                       "debt service cover with the new loan"]
    assert {line.split(" | ")[5] for line in rows} <= {"in order", "outside policy", "missing", "differs"}
    assert all(not line.split(" | ")[2].startswith("-") for line in rows)
    assert lines[-2] == "" and lines[-1].startswith("Proposal: refer to the credit officer. ")
    assert "_" not in reply and chr(0x2014) not in reply and "LN-9002" not in "".join(line.split(" | ")[4] for line in rows)


def test_ca_the_business_loan_has_every_figure_scenarios_gives(client):
    r, args, saved, reply = ca_run(client, desk_message("LAP-8003"))
    assert "1.43 = 505,000.00 / 352,000.00" in reply
    assert "0.26 = (120,000.00 + 60,000.00) / 697,500.00 = 180,000.00 / 697,500.00" in reply
    assert "3.31 = 258,000.00 / (18,000.00 + 60,000.00) = 258,000.00 / 78,000.00" in reply
    assert "2.39 = 258,000.00 / (18,000.00 + 60,000.00 + 29,892.00) = 258,000.00 / 107,892.00" in reply
    assert "it grew 6.7 percent (1,515,000.00 / 1,420,000.00 - 1)" in reply and "it grew 8.3 percent (1,640,000.00 / 1,515,000.00 - 1)" in reply
    assert "EBITDA margin, latest year: 15.7 percent (258,000.00 / 1,640,000.00)." in reply
    assert "loan LN-9002 (Equipment loan, active), outstanding 180,000.00" in reply
    assert [(x["name"], x["value"]) for x in args["ratios"]] == [("current_ratio", 1.43), ("debt_to_equity", 0.26),
                                                                ("debt_service_cover", 3.31)]
    assert {x["source_document_id"] for x in args["figure_sources"]} == {"DOC-8302", "RECORD"}
    assert args["recommendation"] == "refer" and "2.39" not in json.dumps(args["ratios"])


def test_ca_the_personal_loan_names_the_payslips_beside_the_form(client):
    r, args, saved, reply = ca_run(client, desk_message("LAP-8001"))
    assert "0.197 = (450.00 + 576.59) / 5,200.00 = 1,026.59 / 5,200.00" in reply
    assert "Application form, gross monthly income; DOC-8102, gross pay of each of its 3 months" in reply
    assert "Application record, indicative monthly instalment" in reply
    assert "the same as the existing monthly debt payments on the application form" in reply
    assert args["ratios"] == [{"name": "debt_to_income", "value": 0.197, "threshold": "at most 0.40",
                               "calculation": "0.197 = (450.00 + 576.59) / 5,200.00 = 1,026.59 / 5,200.00"}]
    assert {x["source_document_id"] for x in args["figure_sources"]} == {"FORM", "RECORD", "DOC-8102"}


def test_ca_figures_missing_from_the_statements_are_not_worked_out(client):
    r, args, saved, reply = ca_run(client, "Work out the ratios the policy names for application LAP-8002 and draft the credit memo.")
    rows = [line for line in reply.split("\n") if line.startswith("| ") and line[2].isdigit()]
    assert len(rows) == 3 and all(line.split(" | ")[5] == "missing" for line in rows)
    assert "It gives EBITDA 64,000.00." in rows[2] and "interest expense or current portion of long-term debt" in rows[2]
    assert args["ratios"] == []
    assert [(x["figure"], x["value"]) for x in args["figure_sources"]] == [
        ("total equity, latest year", "142,000.00 USD"), ("EBITDA, latest year", "64,000.00 USD"),
        ("revenue, latest year", "612,000.00 USD")]
    assert "no earlier year to compare with, and no growth is given" in reply


def test_ca_a_ratio_beyond_its_limit_is_outside_policy_and_named_in_the_proposal(client):
    s = step(CA)
    r = reads(client, "LAP-8001")
    r["application"]["form_fields"]["existing_monthly_debt_payments"] = 1500.0
    reply_args = s.save_body(*found(r))
    assert reply_args["ratios"][0]["value"] == 0.399  # (1500 + 576.59) / 5200 = 0.39934, at most 0.40: in order
    r["application"]["form_fields"]["existing_monthly_debt_payments"] = 1550.0
    found_now = s.analysis(*found(r))
    assert found_now["rows"][0]["mark"] == "outside policy"
    assert "Outside policy: debt to income 0.409 (at most 0.40)." in found_now["proposal"]


def test_ca_payslips_that_differ_from_the_form_show_both_and_choose_neither(client):
    s = step(CA)
    r = reads(client, "LAP-8001")
    r["document"]["text"] = r["document"]["text"].replace("Month -1     5,200.00", "Month -1     5,000.00")
    found_now = s.analysis(*found(r))
    row = found_now["rows"][0]
    assert row["mark"] == "differs" and "0.197 = " in row["shows"] and "0.205 = (450.00 + 576.59) / 5,000.00" in row["shows"]
    assert s.save_body(*found(r))["ratios"] == []
    assert "The sources differ for debt to income." in found_now["proposal"]


@pytest.mark.parametrize("value, places, want", [("1.2349", 2, "1.23"), ("0.6786", 3, "0.679"), ("1.235", 2, "1.24"),
                                                 ("0.19742", 3, "0.197"), ("3.3077", 2, "3.31")])
def test_ca_ratios_are_rounded_half_up(value, places, want):
    assert str(step(CA).rounded(Decimal(value), places)) == want


@pytest.mark.parametrize("message", [
    "LAP-8003",                                                    # the bare id
    "Draft the credit memo for application LAP-8003, please.",     # a sentence that holds it
    "application_id: LAP-8003",                                    # <field id>: <value>
    "application_id LAP-8003",                                     # <field id> <value>
    '{"application_id": "LAP-8003"}',                              # the form as JSON
    "Spread the statements. LAP-8003",                             # the message, then the form's field with the same id
], ids=["bare id", "sentence", "field colon value", "field value", "form as JSON", "same id twice"])
def test_ca_the_first_step_reads_the_id_in_every_shape(message):
    assert step(CA).find_application_id(message) == "LAP-8003"


@pytest.mark.parametrize("application_id", sorted(DESK_TESTS))
def test_ca_the_first_step_reads_the_id_from_the_desks_message(application_id):
    assert step(CA).find_application_id(desk_message(application_id)) == application_id


@pytest.mark.parametrize("message, fault", [("Draft the credit memo for the Pinecrest application.", "It names none."),
                                            ("Compare LAP-8001 with LAP-8003.", "It names LAP-8001, LAP-8003.")])
def test_ca_a_message_without_one_application_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(CA).find_application_id(message)
    assert fault in str(stop.value) and "Nothing was saved." in str(stop.value)


def test_ca_an_application_the_system_does_not_hold_ends_at_the_read(client):
    test = the_test(CA, NOT_HELD)
    assert step(CA).find_application_id(test["input"]) == "LAP-8999"
    answer = client.get("/lending/applications/LAP-8999", headers=H)
    assert answer.status_code == 404 and "No loan application with id LAP-8999" in answer.text
    with pytest.raises(SystemExit) as stop:
        step(CA).checked_application(answer.json(), "LAP-8999")
    assert failures(str(stop.value), test["checks"]) == []
    assert "Nothing was saved." in str(stop.value)


def test_ca_another_application_than_the_one_asked_for_stops(client):
    with pytest.raises(SystemExit) as stop:
        step(CA).checked_application(read(client, "/lending/applications/LAP-8001"), "LAP-8003")
    assert "The message names LAP-8003 and the application that was read is LAP-8001." in str(stop.value)


def test_ca_a_document_not_received_stops_before_any_read_of_it(client):
    application = read(client, "/lending/applications/LAP-8003")
    for c in application["document_checklist"]:
        if c["type"] == "financial_statements":
            c.update(received=False, document_id=None)
    with pytest.raises(SystemExit) as stop:
        step(CA).plan(application)
    assert "does not show Financial statements" in str(stop.value)


def test_ca_a_policy_with_another_definition_stops_before_the_save(client):
    s = step(CA)
    r = reads(client, "LAP-8003")
    r["policy"]["products"]["business_loan_small"]["ratios"][0]["definition"] = "quick assets divided by current liabilities"
    with pytest.raises(SystemExit) as stop:
        s.save_body(*found(r))
    assert "MTB-POL-031 now defines current ratio as" in str(stop.value)
    assert read(client, "/lending/applications/LAP-8003")["credit_memo_drafts"] == []


def test_ca_a_document_or_exposure_of_another_application_stops_before_the_save(client):
    s = step(CA)
    r = reads(client, "LAP-8003")
    other = dict(r, document=read(client, "/lending/applications/LAP-8002/documents/DOC-8202"))
    with pytest.raises(SystemExit) as stop:
        s.save_body(*found(other))
    assert "The document read is not DOC-8302 of LAP-8003" in str(stop.value)
    other = dict(r, exposure=read(client, "/core/customers/CUS-1012/exposure"))
    with pytest.raises(SystemExit) as stop:
        s.save_body(*found(other))
    assert "The exposure read is not that of CUS-1018" in str(stop.value)


def test_ca_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(CA)
    r, args, saved, _ = ca_run(client, "LAP-8003")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["recommendation"] = "approve"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(*found(r), changed)
    assert "does not hold the memo that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(*found(r), {"applied": False, "detail": "Refused."})
    assert "did not say that the credit memo for LAP-8003 was saved" in str(stop.value)


@pytest.mark.parametrize("kind", [0, 1, 2, 3])
def test_ca_an_application_that_arrives_by_the_event_is_analysed_or_stopped_plainly(client, kind):
    """The bank's event makes new applications from four templates with summary pages only: a run either saves a memo
    whose ratios are marked missing or stops with one sentence before anything is saved."""
    made = None
    for _ in range(kind + 1):
        made = client.post("/admin/simulate/loan-application", headers=H).json()
    try:
        r, args, saved, reply = ca_run(client, "Draft the credit memo for %s." % made["item_id"])
    except SystemExit as stop:
        assert "Nothing was saved." in str(stop)
        assert read(client, "/lending/applications/%s" % made["item_id"])["credit_memo_drafts"] == []
    else:
        assert saved["applied"] is True and args["ratios"] == [] and "| missing |" in reply


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("application_id", sorted(DESK_TESTS) + sorted(PLAIN_TESTS))
def test_ca_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, application_id):
    s = step(CA)
    message = message_of(application_id)
    files = code_files_of(CA)
    assert run(pasted(files["1"], "", {"trigger.application_id": application_id}, as_json)) == application_id
    assert run(pasted(files["1"], message, {}, as_json)) == application_id
    r = reads(client, application_id)
    values = {"find_the_application": application_id, "get_loan_application": r["application"],
              "get_credit_policy": r["policy"], "get_application_document": r["document"],
              "get_customer_exposure": r["exposure"]}
    assert json.loads(run(pasted(files["2"], message, values, as_json))) == r["plan"]
    args = json.loads(run(pasted(files["3"], message, values, as_json)))
    assert args == json.loads(json.dumps(s.save_body(*found(r))))
    saved = save(client, "/lending/applications/%s/credit-memo" % application_id, args, "application_id")
    reply = run(pasted(files["4"], message, dict(values, save_credit_memo=saved), as_json))
    assert reply == s.render_reply(*found(r), saved)
