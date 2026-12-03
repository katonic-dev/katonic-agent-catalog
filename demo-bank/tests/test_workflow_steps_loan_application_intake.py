"""The workflow of Loan Application Intake: its code steps, held to this bank at bank date 2026-11-24.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the lending system
gives the application with its form figures and document checklist, the list of documents received, the policy with
the documents each product requires, and each document's text as labelled lines and text tables. Code checks each
document by its lines, compares every form figure with each document that gives it, and writes every row.
"""
import json
from pathlib import Path

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

LAI = "loan-application-intake"
if LAI not in FORMS:
    pytest.skip("the workflow folder of Loan Application Intake is not next to this copy of the bank", allow_module_level=True)

DESK = Path(__file__).resolve().parents[2] / "banking" / "desks" / "lending"
DESK_TESTS = {
    "LAP-8001": "Bank connected, a complete personal loan pack is passed to the loan officer",
    "LAP-8002": "Bank connected, two missing documents and a turnover figure that differs",
    "LAP-8003": "Bank connected, a complete business pack with three years of statements",
}
NOT_HELD = "Bank connected, an application the system does not hold"
DOCUMENTS = ["document_%d" % n for n in range(1, 7)]


def desk_message(application_id: str) -> str:
    """The desk's message for a case of cases.json: the instruction for the Application intake kind, then the case."""
    config = json.loads((DESK / "desk.config.json").read_text(encoding="utf-8"))
    cases = json.loads((DESK / "cases.json").read_text(encoding="utf-8"))["cases"]
    case = [c for c in cases if c["reference"] == application_id and c["kind"] == "Application intake"][0]
    return config["routing"]["kinds"]["Application intake"]["instruction"] + "\n\n" + case["text"]


def reads(client, application_id: str) -> dict:
    """Steps 3 to 12 of workflow/README.md: the application, the list, the plan, the policy and the six documents."""
    s = step(LAI)
    application = read(client, "/lending/applications/%s" % application_id)
    listed = read(client, "/lending/applications/%s/documents" % application_id)
    p = s.plan(s.checked_application(application, application_id), listed)
    documents = [read(client, "/lending/applications/%s/documents/%s" % (application_id, p[k])) for k in DOCUMENTS]
    return {"application": application, "listed": listed, "plan": p, "policy": read(client, "/lending/policy"),
            "documents": documents}


def found(r: dict) -> tuple:
    return r["application"], r["listed"], r["policy"], r["documents"]


def lai_run(client, message: str):
    """One run of the workflow on this bank, from the message to the reply."""
    s = step(LAI)
    asked = s.find_application_id(message)
    r = reads(client, asked)
    args = json.loads(json.dumps(s.save_body(*found(r))))
    saved = save(client, "/lending/applications/%s/missing-items" % asked, args, "application_id")
    return r, args, saved, s.render_reply(*found(r), saved)


def rows_of(reply: str) -> list:
    return [line.split(" | ") for line in reply.split("\n") if line.startswith("| ") and line[2].isdigit()]


@pytest.mark.parametrize("application_id", sorted(DESK_TESTS))
def test_lai_a_run_passes_the_checks_of_its_test(client, application_id):
    test = the_test(LAI, DESK_TESTS[application_id])
    before = read(client, "/lending/applications/%s" % application_id)
    r, args, saved, reply = lai_run(client, desk_message(application_id))
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert len(holds) == 1 and holds[0]["read"] == "get_loan_application"
    after = read(client, "/lending/applications/%s" % holds[0]["with"]["application_id"])
    assert record_holds(after[holds[0]["items"]], holds[0]) == []
    newest = after[holds[0]["items"]][-1]
    assert newest["drafted_by"] == "Loan Application Intake (workflow form)" and newest["version"] == 1
    keep = ("status", "amount", "form_fields", "document_checklist", "credit_memo_drafts")
    assert {k: after[k] for k in keep} == {k: before[k] for k in keep}, "the save changed the application"


def test_lai_the_reply_has_the_shape_the_instructions_set(client):
    *_, reply = lai_run(client, "LAP-8002")
    lines = reply.split("\n")
    saved_at = [i for i, line in enumerate(lines) if line.startswith("Saved: ")]
    assert lines[0] == "Summary" and saved_at == [5] and all(lines[1:6])
    assert lines[5] == ("Saved: version 1 of the list of missing items and figures is saved as a draft. Nothing was sent "
                        "to the applicant and the application's status did not change.")
    assert lines[6:9] == ["", "Draft review. For the lending officer. Not issued.", ""]
    assert lines[9] == "| # | Item | Required by | What the file shows | Source | Mark | Note |"
    rows = rows_of(reply)
    assert len(rows) == 9 and all(len(row) == 7 for row in rows)
    assert [row[0] for row in rows] == ["| %d" % n for n in range(1, 10)]
    assert [row[5] for row in rows] == ["in order", "in order", "in order", "missing", "missing", "in order",
                                        "differs", "differs", "in order"]
    assert all(not row[2].startswith("-") for row in rows)
    assert lines[-2] == "" and lines[-1].startswith("Proposal: send the list to the loan officer. 1. ")
    assert "_" not in reply and chr(0x2014) not in reply


def test_lai_the_personal_loan_compares_every_figure_scenarios_gives(client):
    r, args, saved, reply = lai_run(client, desk_message("LAP-8001"))
    rows = rows_of(reply)
    assert [row[1] for row in rows] == ["Identity document", "Payslips, last three months", "Bank statements, last three months",
                                        "Employment letter", "gross monthly income, payslips",
                                        "gross monthly income, employment letter", "existing monthly debt payments",
                                        "employment start", "net pay against salary credits"]
    assert {row[5] for row in rows} == {"in order"}
    assert rows[8][2] == "Intake check" and "Month -1 net 4,010.00, salary credit 4,010.00" in rows[8][3]
    assert "DOC-8103 loan payments Month -3 450.00" in rows[6][3]
    assert "MID-014028" not in reply and "1988-02-16" not in reply, "an identity number or a date of birth"
    assert args["missing_items"] == [] and args["notes"] == ""
    assert {"name": "gross monthly income", "value": "5,200.00 USD", "source_document_id": "FORM"} in args["extracted_figures"]
    assert {x["source_document_id"] for x in args["extracted_figures"]} == {"FORM", "DOC-8102", "DOC-8103", "DOC-8104"}


def test_lai_the_business_loan_shows_both_turnover_figures_and_chooses_neither(client):
    r, args, saved, reply = lai_run(client, desk_message("LAP-8002"))
    rows = rows_of(reply)
    assert "total credits 308,400.00 over six months = 51,400.00 a month" in rows[6][3]
    assert "The gap is 10,600.00 (17.10 percent of the form figure)" in rows[6][6]
    assert "Application form 744,000.00; DOC-8202 revenue, latest year 612,000.00" in rows[7][3]
    assert "612,000.00 over twelve months is 51,000.00 a month." in rows[7][6]
    assert ("Figures: 3 compared, 2 differ: average monthly turnover, 62,000.00 on the application form against 51,400.00 "
            "worked out from DOC-8203") in reply
    assert "2. Ask the applicant for the declaration of ultimate owners." in reply.split("\n")[-1]
    assert args["missing_items"] == ["tax_return", "ownership_declaration"]
    assert "62,000.00 on the application form against 51,400.00" in args["notes"]


def test_lai_the_three_years_and_the_one_percent_rule(client):
    r, args, saved, reply = lai_run(client, desk_message("LAP-8003"))
    rows = rows_of(reply)
    assert "three years (Year -2, Year -1, latest year), as MTB-POL-031 asks for a loan over USD 100,000.00" in rows[1][3]
    assert "Application form 136,667.00; DOC-8303, worked out: total credits 819,400.00 over six months = 136,566.67 a month" in rows[6][3]
    assert rows[6][5] == "in order" and "The gap is 100.33 (0.07 percent of the form figure)" in rows[6][6]
    assert rows[7][5] == "in order" and len(rows) == 8


def test_lai_one_year_of_statements_for_a_loan_over_the_limit_differs(client):
    s = step(LAI)
    r = reads(client, "LAP-8002")
    r["application"]["amount"] = 150000.0
    row = s.review(*found(r))["rows"][1]
    assert row["mark"] == "differs" and "one year and three years are needed" in row["note"]


def test_lai_a_document_that_contradicts_the_form_differs_and_is_named_in_the_proposal(client):
    s = step(LAI)
    r = reads(client, "LAP-8001")
    r["application"]["form_fields"]["employer"] = "Harbourline Ferries"
    found_now = s.review(*found(r))
    marks = {row["item"]: row["mark"] for row in found_now["rows"]}
    assert marks["Payslips, last three months"] == "differs" and marks["Employment letter"] == "differs"
    assert "The employer is Westergate Water Board and the form gives Harbourline Ferries" in found_now["rows"][1]["note"]
    assert found_now["proposal"].startswith("send the list to the loan officer. 1. Check DOC-8102, Payslips")


def test_lai_a_worked_out_figure_one_percent_away_differs(client):
    s = step(LAI)
    r = reads(client, "LAP-8003")
    r["application"]["form_fields"]["average_monthly_turnover"] = 137947.14   # 1,380.47 above 136,566.67: 1.0007 percent
    row = [x for x in s.review(*found(r))["rows"] if x["item"] == "average monthly turnover"][0]
    assert row["mark"] == "differs" and "1 percent or more" in row["note"]


def test_lai_a_missing_document_reads_the_first_document_again(client):
    s = step(LAI)
    p = s.plan(read(client, "/lending/applications/LAP-8002"), read(client, "/lending/applications/LAP-8002/documents"))
    assert [p[k] for k in DOCUMENTS] == ["DOC-8201", "DOC-8202", "DOC-8203", "DOC-8204", "DOC-8201", "DOC-8201"]


@pytest.mark.parametrize("message", [
    "LAP-8002",                                                    # the bare id
    "Check the pack for application LAP-8002, please.",            # a sentence that holds it
    "application_id: LAP-8002",                                    # <field id>: <value>
    "application_id LAP-8002",                                     # <field id> <value>
    '{"application_id": "LAP-8002"}',                              # the form as JSON
    "Check the pack. LAP-8002",                                    # the message, then the form's field with the same id
], ids=["bare id", "sentence", "field colon value", "field value", "form as JSON", "same id twice"])
def test_lai_the_first_step_reads_the_id_in_every_shape(message):
    assert step(LAI).find_application_id(message) == "LAP-8002"


@pytest.mark.parametrize("application_id", sorted(DESK_TESTS))
def test_lai_the_first_step_reads_the_id_from_the_desks_message(application_id):
    assert step(LAI).find_application_id(desk_message(application_id)) == application_id


@pytest.mark.parametrize("message, fault", [("Check the pack for the Harrowgate application.", "It names none."),
                                            ("Compare LAP-8001 with LAP-8003.", "It names LAP-8001, LAP-8003.")])
def test_lai_a_message_without_one_application_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(LAI).find_application_id(message)
    assert fault in str(stop.value) and "Nothing was saved." in str(stop.value)


def test_lai_an_application_the_system_does_not_hold_ends_at_the_read(client):
    test = the_test(LAI, NOT_HELD)
    assert step(LAI).find_application_id(test["input"]) == "LAP-8999"
    answer = client.get("/lending/applications/LAP-8999", headers=H)
    assert answer.status_code == 404 and "No loan application with id LAP-8999" in answer.text
    with pytest.raises(SystemExit) as stop:
        step(LAI).checked_application(answer.json(), "LAP-8999")
    assert failures(str(stop.value), test["checks"]) == []
    assert "Nothing was saved." in str(stop.value)


def test_lai_another_application_than_the_one_asked_for_stops(client):
    with pytest.raises(SystemExit) as stop:
        step(LAI).checked_application(read(client, "/lending/applications/LAP-8001"), "LAP-8003")
    assert "The message names LAP-8003 and the application that was read is LAP-8001." in str(stop.value)


def test_lai_a_document_read_that_is_not_the_applications_stops_before_the_save(client):
    s = step(LAI)
    r = reads(client, "LAP-8003")
    r["documents"][1] = read(client, "/lending/applications/LAP-8002/documents/DOC-8202")
    with pytest.raises(SystemExit) as stop:
        s.save_body(*found(r))
    assert "The documents read do not hold DOC-8302 of LAP-8003" in str(stop.value)
    assert read(client, "/lending/applications/LAP-8003")["missing_items_drafts"] == []


def test_lai_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(LAI)
    r, args, saved, _ = lai_run(client, "LAP-8002")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["missing_items"] = []
    with pytest.raises(SystemExit) as stop:
        s.render_reply(*found(r), changed)
    assert "does not hold the list that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(*found(r), {"applied": False, "detail": "Refused."})
    assert "did not say that the list of missing items for LAP-8002 was saved" in str(stop.value)


@pytest.mark.parametrize("kind", [0, 1, 2, 3])
def test_lai_an_application_that_arrives_by_the_event_is_checked(client, kind):
    """The bank's event makes new applications from four templates whose documents are summary pages only: a run saves
    a list in which the documents whose lines code reads differ and each document not on file is missing."""
    made = None
    for _ in range(kind + 1):
        made = client.post("/admin/simulate/loan-application", headers=H).json()
    r, args, saved, reply = lai_run(client, "Check the pack for %s." % made["item_id"])
    assert saved["applied"] is True and "| differs |" in reply
    assert reply.split("\n")[-1].startswith("Proposal: send the list to the loan officer. 1. ")
    application = read(client, "/lending/applications/%s" % made["item_id"])
    assert args["missing_items"] == [c["type"] for c in application["document_checklist"] if not c["received"]]


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("application_id", sorted(DESK_TESTS))
def test_lai_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, application_id):
    s = step(LAI)
    message = desk_message(application_id)
    files = code_files_of(LAI)
    assert run(pasted(files["1"], "", {"trigger.application_id": application_id}, as_json)) == application_id
    assert run(pasted(files["1"], message, {}, as_json)) == application_id
    r = reads(client, application_id)
    values = {"find_the_application": application_id, "get_loan_application": r["application"],
              "list_application_documents": r["listed"], "get_credit_policy": r["policy"]}
    values.update({"get_document_" + n: d for n, d in zip(("one", "two", "three", "four", "five", "six"), r["documents"])})
    assert json.loads(run(pasted(files["2"], message, values, as_json))) == r["plan"]
    args = json.loads(run(pasted(files["3"], message, values, as_json)))
    assert args == json.loads(json.dumps(s.save_body(*found(r))))
    saved = save(client, "/lending/applications/%s/missing-items" % application_id, args, "application_id")
    reply = run(pasted(files["4"], message, dict(values, save_missing_items=saved), as_json))
    assert reply == s.render_reply(*found(r), saved)
