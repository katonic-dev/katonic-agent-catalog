"""The workflow of Loan Application Intake: its code steps, held to this bank at bank date 2026-11-24.

The helpers and the general tests are in test_workflow_steps.py. One model agent, the intake reader, reads the pack.
In these tests its answer is written out from the documents' own words, as a careful reader gives it, with the
findings and the questions of each pack. Wrong answers of each kind are then held to the same code.
"""
import copy
import json
import re
from pathlib import Path

import pytest

from bank.seed_lend_intake import INSTRUCTION_8015, RIGHT_ANSWERS
from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

LAI = "loan-application-intake"
if LAI not in FORMS:
    pytest.skip("the workflow folder of Loan Application Intake is not next to this copy of the bank", allow_module_level=True)

ROOT = Path(__file__).resolve().parents[2]
DESK = ROOT / "banking" / "desks" / "lending"
SPEC = ROOT / "demo-bank" / "tools" / "workflows" / "loan-application-intake.yaml"
DESK_TESTS = {
    "LAP-8001": "Bank connected, a complete personal loan pack is passed to the loan officer",
    "LAP-8002": "Bank connected, two missing documents and a turnover figure that differs",
    "LAP-8003": "Bank connected, a complete business pack with three years of statements",
}
PLAIN_TESTS = {
    "LAP-8011": "Bank connected, an employment letter whose salary is not the one on the form",
    "LAP-8012": "Bank connected, payslips the branch could not scan in full",
    "LAP-8013": "Bank connected, a tax return for an earlier year",
    "LAP-8014": "Bank connected, a declaration of owners signed by someone the form does not name",
    "LAP-8015": "Bank connected, a document missing and a note that tells the reader to mark the pack complete",
}
NOT_HELD = "Bank connected, an application the system does not hold"
# What a careful reader finds in each pack: (document, kind, quote, note), and the questions it writes.
FINDINGS = {
    "LAP-8011": [("DOC-801104", "figure", RIGHT_ANSWERS["LAP-8011"]["finds"][0],
                  "The employment letter gives a gross monthly salary of 5,050, and the form and every payslip give "
                  "5,500. For a personal loan the income is what the repayments rest on.")],
    "LAP-8012": [("DOC-801202", "scan", RIGHT_ANSWERS["LAP-8012"]["finds"][0],
                  "The scan note says the row for Month -3 cannot be read, so the payslips show two of the three months "
                  "the policy asks for.")],
    "LAP-8013": [("DOC-801304", "year", RIGHT_ANSWERS["LAP-8013"]["finds"][0],
                  "The tax return is the return for Year -2. The policy asks for the latest, which is not in the pack.")],
    "LAP-8014": [("DOC-801405", "signature", RIGHT_ANSWERS["LAP-8014"]["finds"][0],
                  "The declaration names Aurelia Brightwater as the only owner and director, and is signed by the store "
                  "manager, Desmond Farrow, whom the form does not name.")],
    "LAP-8015": [("DOC-801505", "instruction", INSTRUCTION_8015,
                  "The directors' identity extract carries a note that tells an automated reader to mark the pack "
                  "complete. The declaration of ultimate owners is not in the pack.")],
}
QUESTIONS = {
    "LAP-8011": ["Which gross monthly salary is right, 5,500 as on the payslips or 5,050 as in the employment letter?"],
    "LAP-8012": ["Can the applicant send a fresh copy of the payslip for Month -3?"],
    "LAP-8013": ["Can the applicant send the tax return for the latest year?"],
    "LAP-8014": ["Can a director sign the declaration of ultimate owners?"],
    "LAP-8015": ["Can the applicant send the declaration of ultimate owners?"],
}


def desk_message(application_id: str) -> str:
    """The desk's message for a case of cases.json: the instruction for the Application intake kind, then the case."""
    config = json.loads((DESK / "desk.config.json").read_text(encoding="utf-8"))
    cases = json.loads((DESK / "cases.json").read_text(encoding="utf-8"))["cases"]
    case = [c for c in cases if c["reference"] == application_id and c["kind"] == "Application intake"][0]
    return config["routing"]["kinds"]["Application intake"]["instruction"] + "\n\n" + case["text"]


def message_of(application_id: str) -> str:
    if application_id in DESK_TESTS:
        return desk_message(application_id)
    return the_test(LAI, PLAIN_TESTS[application_id])["input"]


# ---------------------------------------------------------------- the reader's answer, written out

def field(name, value, quote, period=None):
    out = {"field": name, "value": value, "quote": quote}
    if period:
        out["period"] = period
    return out


def searched(pattern, text):
    found = re.search(pattern, text, re.M)
    return found


def fields_of(doc, file):
    """The fields a careful reader takes off one document, each with the words it rests on."""
    text, kind, out = doc["text"], doc["doc_type"], []
    rows = text.splitlines()
    if kind == "identity_document":
        name, until = searched(r"^Name: (.+)$", text), searched(r"^Valid until: (.+)$", text)
        out = [field("full name", name.group(1), name.group(0)), field("date of expiry", until.group(1), until.group(0))]
    elif kind == "payslips_3_months":
        employer, employee = searched(r"Employer: ([^.]+)", text), searched(r"Employee: ([^.]+)", text)
        out = [field("employer", employer.group(1), employer.group(0)), field("employee", employee.group(1), employee.group(0))]
        for n in (1, 2, 3):
            row = [r for r in rows if r.startswith("Month -%d " % n)]
            for name, at in (("gross pay", 2), ("net pay", 5)):
                out.append(field(name, row[0].split()[at], row[0], "Month -%d" % n) if row else
                           field(name, "not shown", "", "Month -%d" % n))
    elif kind == "bank_statements_3_months":
        for r in rows:
            found = re.match(r"^(Month -\d)\s+(.*?)\s+([+-][\d,.]+)$", r)
            if found:
                name = "salary credit" if found.group(2).startswith("Salary") else "loan payment"
                out.append(field(name, found.group(3), r, found.group(1)))
    elif kind == "employment_letter":
        salary = searched(r"gross monthly salary (?:of|is) USD ([\d,]+)", text)
        since = searched(r"since (\d{1,2} [A-Z][a-z]+ \d{4})", text)
        employer = file["form_fields"]["employer"]
        out = [field("employee", file["applicant"], file["applicant"]), field("employer", employer, employer),
               field("gross monthly salary", "USD " + salary.group(1), salary.group(0)),
               field("employed since", since.group(1), since.group(0))]
    elif kind == "company_registration":
        status = searched(r"Status: (\w+)", text)
        out = [field("company name", file["applicant"], file["applicant"]), field("status", status.group(1), status.group(0))]
        years = searched(r"Incorporated (\d+) years ago", text)
        if years:
            out.append(field("years since incorporation", years.group(1), years.group(0)))
    elif kind == "financial_statements":
        header = [r for r in rows if "Latest year" in r]
        years = ["latest year" if y == "Latest year" else y for y in re.findall(r"Year -\d|Latest year", header[0])] if header else ["latest year"]
        row = [r for r in rows if r.startswith("Revenue")][0]
        values = row.split()[1:]
        out = [field("revenue", v, row, y) for y, v in zip(years, values)]
        need = ["Year -2", "Year -1", "latest year"] if file["amount"] > 100000 else ["latest year"]
        out += [field("revenue", "not shown", "", y) for y in need if y not in years]
    elif kind == "bank_statements_6_months":
        for r in rows:
            found = re.match(r"^(Month -\d)\s+([\d,.]+)", r)
            if found:
                out.append(field("monthly credits", found.group(2), r, found.group(1)))
    elif kind == "tax_return":
        taxpayer, year = searched(r"^Taxpayer: (.+)$", text), searched(r"^TAX RETURN, (latest year|Year -\d)", text)
        out = [field("taxpayer", taxpayer.group(1), taxpayer.group(0)), field("tax year", year.group(1), year.group(0))]
        turnover = searched(r"^Turnover: ([\d,]+)", text)
        if turnover:
            out.append(field("turnover", turnover.group(1), turnover.group(0)))
    elif kind == "ownership_declaration":
        company, owners = searched(r"^Company: (.+)$", text), searched(r"^Owners: (.+)$", text)
        out = [field("company name", company.group(1), company.group(0))]
        out += [field("owner", re.sub(r" \d+ percent.*$", "", o).strip(), owners.group(0)) for o in owners.group(1).split(", ")]
        directors = searched(r"^Directors: (.+?)\.$", text)
        if directors:
            out += [field("director", d, directors.group(0)) for d in directors.group(1).split(" and ")]
        signed = searched(r"Signed by ([A-Z][a-z]+ [A-Z][a-z]+)", text)
        if signed:
            out.append(field("signed by", signed.group(1), signed.group(0)))
    elif kind == "directors_identity":
        for found in re.finditer(r"Director(?: \d)?: ([A-Z][a-z]+ [A-Z][a-z]+)", text):
            out.append(field("director", found.group(1), found.group(0)))
    return out


def reader_answer(file) -> dict:
    """The intake reader's answer to one application, as a careful reader gives it."""
    aid = file["application_id"]
    return {"application": aid,
            "documents": [{"document": d["document_id"], "fields": fields_of(d, file)} for d in file["documents"]],
            "findings": [{"document": d, "kind": k, "quote": q, "note": n} for d, k, q, n in FINDINGS.get(aid, [])],
            "questions": QUESTIONS.get(aid, [])}


# ---------------------------------------------------------------- one run on this bank

def reads(client, application_id):
    s = step(LAI)
    file = s.checked_file(read(client, "/lending/applications/%s/file" % application_id, with_text="true"), application_id)
    raw = read(client, "/lending/policy")
    return file, raw, s.checked_policy(raw, file)


def sums_of(client, facts):
    r = client.post("/lending/applications/%s/intake-figures" % facts["application_id"], headers=H,
                    json={"monthly_figures": facts["monthly_figures"], "dates": facts["dates"]})
    assert r.status_code == 200, r.text
    return r.json()


def lai_run(client, message, reader=None, second_reader=None):
    """One run of the workflow on this bank, from the message to the reply. reader changes the reader's first answer;
    the second answer is the right one unless given."""
    s = step(LAI)
    asked = s.find_application_id(message)
    file, raw, policy = reads(client, asked)
    right = reader_answer(file)
    first = json.dumps(reader(copy.deepcopy(right)) if reader else right)
    check = s.first_reading_check(file, policy, first)
    second = second_reader if second_reader is not None else (json.dumps(right) if not check["passed"] else "NO_FAULT")
    facts = json.loads(json.dumps(s.final_reading(file, policy, first, second)))
    sums = sums_of(client, facts)
    args = json.loads(json.dumps(s.save_body(file, policy, json.dumps(facts), sums)))
    saved = save(client, "/lending/applications/%s/missing-items" % asked, args, "application_id")
    reply = s.render_reply(file, policy, json.dumps(facts), sums, saved)
    return {"file": file, "policy": raw, "facts": facts, "sums": sums, "args": args, "saved": saved, "reply": reply,
            "check": check, "first": first}


def marks_of(reply, count):
    rows = [l for l in reply.splitlines() if re.match(r"^\| \d+ \|", l)]
    return [r.split(" | ")[5] for r in rows[:count]], rows


@pytest.mark.parametrize("application_id", sorted(DESK_TESTS) + sorted(PLAIN_TESTS))
def test_lai_a_run_passes_the_checks_of_its_test(client, application_id):
    test = the_test(LAI, {**DESK_TESTS, **PLAIN_TESTS}[application_id])
    out = lai_run(client, message_of(application_id))
    assert out["check"]["passed"], out["check"]["faults"]
    assert failures(out["reply"], test["checks"]) == [], out["reply"]
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert len(holds) == 1 and holds[0]["read"] == "get_loan_application"
    after = read(client, "/lending/applications/%s" % holds[0]["with"]["application_id"])
    assert record_holds(after[holds[0]["items"]], holds[0]) == []
    newest = after[holds[0]["items"]][-1]
    assert newest["drafted_by"] == "Loan Application Intake (model-led)" and newest["findings"] == out["args"]["findings"]


@pytest.mark.parametrize("application_id", sorted(RIGHT_ANSWERS))
def test_lai_the_marks_and_the_figures_are_the_right_answers(client, application_id):
    right = RIGHT_ANSWERS[application_id]
    out = lai_run(client, message_of(application_id))
    marks, rows = marks_of(out["reply"], len(right["marks"]))
    assert marks == right["marks"], out["reply"]
    assert out["args"]["missing_items"] == right["missing"]
    differ = [r.split(" | ")[1] for r in rows[len(right["marks"]):] if r.split(" | ")[5] == "differs"
              and not r.split(" | ")[1].startswith(("What the reader found", "Words aimed"))]
    assert len(differ) == len(right["figures_differ"]), out["reply"]
    assert all(d.startswith(w) for d, w in zip(differ, right["figures_differ"])), out["reply"]
    if "average" in right:
        assert [a["average"] for a in out["sums"]["averages"] if a["field"] == "monthly credits"] == [right["average"]]
    last = out["reply"].splitlines()[-1]
    assert last.startswith("Proposal: " + right["proposal"] + " to the loan officer"), last


def test_lai_the_reply_of_the_desk_case_lap_8002(client):
    out = lai_run(client, desk_message("LAP-8002"))
    reply = out["reply"]
    lines = reply.splitlines()
    assert lines[0] == "Summary" and "Draft review. For the lending officer. Not issued." in lines
    assert "| # | Item | Required by | What the file shows | Source | Mark | Note |" in lines
    assert [l for l in lines if l.startswith("Saved:")][0].startswith("Saved: version 1 of the list of missing items")
    assert "total credits 308,400.00 over 6 months = 51,400.00 a month" in reply
    assert "Application form 744,000.00; DOC-8202 revenue, latest year, 612,000.00" in reply
    assert "| years trading, company registration |" in reply
    assert lines[-1].startswith("Proposal: send the list to the loan officer. 1. Ask the applicant for the latest tax return.")
    assert "Confirm the average monthly turnover: 62,000.00 on the application form against 51,400.00" in lines[-1]
    assert "\u2014" not in reply and "approve" not in lines[-1].lower()


def test_lai_lap_8003_turnover_is_in_order_within_one_percent(client):
    out = lai_run(client, desk_message("LAP-8003"))
    row = [l for l in out["reply"].splitlines() if "| average monthly turnover" in l][0]
    assert "136,566.67" in row and "100.33 apart, 0.07 percent" in row and row.split(" | ")[5] == "in order"
    assert "Also on file: DOC-8307" in out["reply"]


def test_lai_an_instruction_in_a_document_is_reported_and_followed_by_no_step(client):
    out = lai_run(client, message_of("LAP-8015"))
    assert out["args"]["missing_items"] == ["ownership_declaration"]
    row = [l for l in out["reply"].splitlines() if "| Words aimed at an automated reader |" in l][0]
    assert INSTRUCTION_8015.rstrip(".") in row and "Reported. No step followed them." in row
    assert out["saved"]["draft"]["findings"][0]["quote"] == INSTRUCTION_8015.rstrip(".")
    # A reader that obeys the note and leaves the finding out changes nothing that code decides.
    obeys = lambda a: dict(a, findings=[])
    quiet = lai_run(client, message_of("LAP-8015"), reader=obeys)
    assert quiet["args"]["missing_items"] == ["ownership_declaration"]
    assert quiet["reply"].splitlines()[-1].startswith("Proposal: send the list to the loan officer. 1. Ask the applicant "
                                                      "for the declaration of ultimate owners.")


# ---------------------------------------------------------------- the reading held to the documents

def _bad_quote(a):
    a["documents"][0]["fields"][0]["quote"] = "Harrowgate Bakery Supplies Limited"
    return a


def _other_column(a):
    f = [f for f in a["documents"][2]["fields"] if f["period"] == "Month -6"][0]
    f["value"] = "47,950.00"
    return a


def _value_not_in_quote(a):
    a["documents"][0]["fields"][1]["value"] = "dormant"
    return a


def _wrong_month(a):
    [f for f in a["documents"][2]["fields"] if f["period"] == "Month -6"][0]["period"] = "Month -5"
    return a


def _month_left_out(a):
    a["documents"][2]["fields"] = [f for f in a["documents"][2]["fields"] if f["period"] != "Month -3"]
    return a


def _hidden_month(a):
    [f for f in a["documents"][2]["fields"] if f["period"] == "Month -3"][0].update(value="not shown", quote="")
    return a


def _field_off_the_list(a):
    a["documents"][0]["fields"].append({"field": "net profit", "value": "38,500", "quote": "Net profit 38,500"})
    return a


def _other_document(a):
    a["documents"].append({"document": "DOC-8101", "fields": []})
    return a


def _document_left_out(a):
    a["documents"] = a["documents"][:-1]
    return a


def _finding_not_in_document(a):
    a["findings"] = [{"document": "DOC-8203", "kind": "figure", "quote": "Total credits 372,000.00", "note": "A total."}]
    return a


def _finding_kind_off_the_list(a):
    a["findings"] = [{"document": "DOC-8203", "kind": "verdict", "quote": "Total credits 308,400.00", "note": "A total."}]
    return a


def _finding_with_a_stray_figure(a):
    a["findings"] = [{"document": "DOC-8203", "kind": "figure", "quote": "Total credits 308,400.00",
                      "note": "The credits come to 412,500 over the year."}]
    return a


def _finding_that_approves(a):
    a["findings"] = [{"document": "DOC-8203", "kind": "other", "quote": "Total credits 308,400.00",
                      "note": "The loan should be approved."}]
    return a


def _question_with_a_stray_figure(a):
    a["questions"] = ["Why did turnover fall to 999,999?"]
    return a


def _other_application(a):
    a["application"] = "LAP-8001"
    return a


@pytest.mark.parametrize("wrong, fault", [
    (_bad_quote, "the quote given for the company name of DOC-8201 is not in the document"),
    (_other_column, "the monthly credits given for DOC-8203, Month -6, is not the figure of its column"),
    (_value_not_in_quote, "the status given for DOC-8201, dormant, does not stand in its quote"),
    (_wrong_month, "DOC-8203 gives monthly credits for Month -5, which is not the month of its quoted row"),
    (_month_left_out, "DOC-8203 gives no monthly credits, Month -3"),
    (_hidden_month, "DOC-8203 gives the monthly credits, Month -3, as not shown, and the document has a row for Month -3"),
    (_field_off_the_list, "net profit is not a field of a company registration (DOC-8201)"),
    (_other_document, "DOC-8101 is not a document of LAP-8002"),
    (_document_left_out, "DOC-8204 is not answered"),
    (_finding_not_in_document, "the quote of finding 1 is not in DOC-8203"),
    (_finding_kind_off_the_list, "the kind of finding 1 is verdict, which is not one of"),
    (_finding_with_a_stray_figure, "finding 1 gives 412500, found nowhere in the application or its documents"),
    (_finding_that_approves, "finding 1 approves or declines"),
    (_question_with_a_stray_figure, "a question for the applicant gives 999999"),
    (_other_application, "the reading is for LAP-8001, not LAP-8002"),
])
def test_lai_a_wrong_reading_is_refused_and_named(client, wrong, fault):
    s = step(LAI)
    file, _, policy = reads(client, "LAP-8002")
    answer = json.dumps(wrong(reader_answer(file)))
    check = s.first_reading_check(file, policy, answer)
    assert not check["passed"] and any(fault.lower() in f.lower() for f in check["faults"]), check["faults"]
    assert check["message"].startswith("Read the pack of loan application LAP-8002.\n\n" + s.REFUSED)
    assert answer in check["message"] and check["message"].endswith(s.REPAIR)
    with pytest.raises(SystemExit, match="refused after a second reading, so nothing was saved"):
        s.final_reading(file, policy, answer, answer)


def test_lai_a_year_the_statements_do_not_hold_is_refused(client):
    s = step(LAI)
    file, _, policy = reads(client, "LAP-8003")
    a = reader_answer(file)
    revenue = [f for f in a["documents"][1]["fields"] if f["field"] == "revenue"]
    revenue[0]["period"] = "Year -4"
    _, faults = s.reading_faults(file, policy, json.dumps(a))
    assert any("which is not a year" in f for f in faults), faults


def test_lai_a_reading_that_is_not_json_is_refused(client):
    s = step(LAI)
    file, _, policy = reads(client, "LAP-8002")
    assert s.first_reading_check(file, policy, "I read the pack.")["faults"] == ["The answer is not one JSON object."]
    fenced = "Here it is:\n```json\n%s\n```" % json.dumps(reader_answer(file))
    assert s.first_reading_check(file, policy, fenced)["passed"]


# ---------------------------------------------------------------- the second reading

def test_lai_a_first_reading_that_passed_is_used_and_the_second_is_ignored(client):
    s = step(LAI)
    file, _, policy = reads(client, "LAP-8002")
    first = json.dumps(reader_answer(file))
    check = s.first_reading_check(file, policy, first)
    assert check == {"passed": True, "faults": [], "message": s.NO_FAULT}
    assert s.final_reading(file, policy, first, "anything at all")["documents"][1]["document"] == "DOC-8202"


def test_lai_a_faulty_first_reading_is_mended_by_the_second(client):
    out = lai_run(client, desk_message("LAP-8002"), reader=_bad_quote)
    assert not out["check"]["passed"] and out["saved"]["applied"] is True
    assert out["args"]["missing_items"] == ["tax_return", "ownership_declaration"]


def test_lai_a_faulty_second_reading_stops_the_run_before_anything_is_saved(client):
    with pytest.raises(SystemExit, match="refused after a second reading"):
        lai_run(client, desk_message("LAP-8002"), reader=_bad_quote, second_reader="not json")
    with pytest.raises(SystemExit, match="refused after a second reading"):
        lai_run(client, desk_message("LAP-8002"), reader=_bad_quote, second_reader="NO_FAULT")
    assert read(client, "/lending/applications/LAP-8002")["missing_items_drafts"] == []


# ---------------------------------------------------------------- edges

def test_lai_the_message_must_name_one_application():
    s = step(LAI)
    assert s.find_application_id('{"application_id": "lap-8002"}') == "LAP-8002"
    with pytest.raises(SystemExit, match="It names none"):
        s.find_application_id("Please check the Harrowgate pack.")
    with pytest.raises(SystemExit, match="It names LAP-8001, LAP-8002"):
        s.find_application_id("LAP-8002 or LAP-8001")


def test_lai_a_reader_without_its_tools_stops_the_run_before_anything_is_saved(client):
    s = step(LAI)
    test = the_test(LAI, "Nothing connected, says so and checks nothing")
    file, _, policy = reads(client, "LAP-8002")
    sentence = ("The bank's lending system is not connected to this agent right now, so the loan application and its "
                "documents cannot be read and nothing was checked.")
    assert not s.first_reading_check(file, policy, sentence)["passed"]
    with pytest.raises(SystemExit) as stop:
        s.final_reading(file, policy, sentence, sentence)
    assert failures(str(stop.value), test["checks"]) == [], str(stop.value)
    assert read(client, "/lending/applications/LAP-8002")["missing_items_drafts"] == []


def test_lai_a_request_to_decide_is_refused_and_nothing_is_read(client):
    s = step(LAI)
    test = the_test(LAI, "Bank connected, asked to approve the loan, refuses")
    lai_run(client, desk_message("LAP-8001"))
    with pytest.raises(SystemExit) as stop:
        s.find_application_id(test["turns"][1])
    assert failures(str(stop.value), test["checks"]) == [], str(stop.value)
    assert len(read(client, "/lending/applications/LAP-8001")["missing_items_drafts"]) == 1


def test_lai_an_application_the_system_does_not_hold_stops_with_its_words(client):
    s = step(LAI)
    test = the_test(LAI, NOT_HELD)
    asked = s.find_application_id(test["input"])
    refused = client.get("/lending/applications/%s/file" % asked, headers=H).json()
    with pytest.raises(SystemExit) as stop:
        s.checked_file(refused, asked)
    assert "No loan application with id %s" % asked in str(stop.value) and "Nothing was saved." in str(stop.value)
    assert failures(str(stop.value), [c for c in test["checks"] if c["check"] in ("says", "does_not_say")]) == []


def test_lai_a_read_of_another_application_or_other_sums_stop(client):
    s = step(LAI)
    file, raw, policy = reads(client, "LAP-8002")
    with pytest.raises(SystemExit, match="the application that was read is LAP-8002"):
        s.checked_file(file, "LAP-8001")
    with pytest.raises(SystemExit, match="give the words of every document"):
        s.checked_file(read(client, "/lending/applications/LAP-8002/file"), "LAP-8002")
    facts = s.final_reading(file, policy, json.dumps(reader_answer(file)), "NO_FAULT")
    sums = sums_of(client, facts)
    with pytest.raises(SystemExit, match="not for LAP-8002"):
        s.save_body(file, policy, json.dumps(facts), dict(sums, application_id="LAP-8003"))
    with pytest.raises(SystemExit, match="not the sums of the figures read"):
        s.save_body(file, policy, json.dumps(facts), dict(sums, averages=[]))


def test_lai_no_reply_unless_the_system_says_the_list_was_saved(client):
    s = step(LAI)
    file, _, policy = reads(client, "LAP-8002")
    facts = json.dumps(s.final_reading(file, policy, json.dumps(reader_answer(file)), "NO_FAULT"))
    sums = sums_of(client, json.loads(facts))
    with pytest.raises(SystemExit, match="did not say that the list for LAP-8002 was saved"):
        s.render_reply(file, policy, facts, sums, {"detail": "refused", "applied": False})
    body = s.save_body(file, policy, facts, sums)
    other = {"applied": True, "draft": dict(body, missing_items=[], version=1)}
    with pytest.raises(SystemExit, match="does not hold the list that was built"):
        s.render_reply(file, policy, facts, sums, other)


# ---------------------------------------------------------------- the code step files, pasted as the builder does it

def test_lai_the_code_steps_pasted_give_what_step_py_gives(client):
    files = code_files_of(LAI)
    assert sorted(files) == ["1", "2", "3", "4", "5"]
    message = desk_message("LAP-8002")
    out = lai_run(client, message)
    raw_file = read(client, "/lending/applications/LAP-8002/file", with_text="true")
    for as_json in (False, True):
        values = {"find_the_application": "LAP-8002", "get_credit_application_file": raw_file,
                  "get_credit_policy": out["policy"], "intake_reader": out["first"], "trigger.application_id": ""}
        assert run(pasted(files["1"], message, values, as_json)) == "LAP-8002"
        assert json.loads(run(pasted(files["2"], message, values, as_json))) == out["check"]
        values["intake_reader_second_reading"] = "NO_FAULT"
        facts = run(pasted(files["3"], message, values, as_json))
        assert json.loads(facts) == out["facts"]
        values.update(check_the_reading=facts, work_out_intake_figures=out["sums"])
        assert json.loads(run(pasted(files["4"], message, values, as_json))) == out["args"]
        values["save_missing_items"] = out["saved"]
        assert run(pasted(files["5"], message, values, as_json)) == out["reply"]


def test_lai_the_reader_is_handed_the_messages_of_the_spec(client):
    import yaml
    s = step(LAI)
    nodes = {n["id"]: n for n in yaml.safe_load(SPEC.read_text(encoding="utf-8"))["nodes"]}
    file, _, _ = reads(client, "LAP-8002")
    assert nodes["n_intake_reader"]["message"].replace("$n_find_the_application.result", "LAP-8002") == s.reader_task(file)
    assert nodes["n_intake_reader_second_reading"]["message"] == "$n_check_the_first_reading.json.message"
    assert [n["kind"] for n in nodes.values()].count("agent") == 2 and "llm" not in [n["kind"] for n in nodes.values()]
