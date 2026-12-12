"""The workflow of Social Housing Application Check: its code steps, held to this authority at the authority's date
2026-11-30, with the two model agents' parts played by canned answers.

The evidence reader's right answer is what a careful reader takes off each document's words, with the household and the
needs the documents show. The records and rules checker's right answer is, for HRA-4301 to HRA-4304, the measured read
of the housing system (the answer key) in the checker's shape, and for HRA-4321 to HRA-4328 the same with the reader's
right answer kept with the seed. Each right answer gives a draft the authority saves and a reply. Each kind of wrong
answer is refused before the save, except a mark the system's figures contradict: that row is shown as "the reading and
the sum differ".

The helpers and the general tests are in test_workflow_steps.py.
"""
import copy
import json
import re

import pytest

from conftest import H
from municipality_demo.seed_housing_evidence import READER_FINDS
from test_workflow_steps import (FORMS, code_files_of, failures, form_shapes, pasted, read, record_holds, run, save, step,
                                 table_faults, the_test)

SH = "social-housing-application-check"
if SH not in FORMS:
    pytest.skip("the workflow folder of Social Housing Application Check is not next to this copy of the authority",
                allow_module_level=True)

CASES = ("HRA-4301", "HRA-4302", "HRA-4303", "HRA-4304", "HRA-4321", "HRA-4322", "HRA-4323", "HRA-4324", "HRA-4325",
         "HRA-4326", "HRA-4327", "HRA-4328")
RULES = [f"HR-{n}" for n in range(1, 7)]
MET = "for the housing officer, the rules are met"
PROOF = "back to the applicant for proof"
NOT_MET = "for the housing officer, a rule is not met"
RECORDS = "for the housing officer, the records cannot settle a rule"
RIGHT_PROPOSAL = {"HRA-4301": MET, "HRA-4302": PROOF, "HRA-4303": NOT_MET, "HRA-4304": RECORDS, "HRA-4321": RECORDS,
                  "HRA-4322": MET, "HRA-4323": RECORDS, "HRA-4324": RECORDS, "HRA-4325": NOT_MET, "HRA-4326": MET,
                  "HRA-4327": MET, "HRA-4328": MET}
FILE = "/housing/applications/%s/file"
DRAFTS = "/housing/applications/%s/checks"
KIND_OF_RULE = {"HR-4": "proof of identity", "HR-5": "proof of current address"}


@pytest.fixture(scope="module")
def authority():
    from test_workflow_steps import one_authority
    return one_authority()


# ---------------------------------------------------------------- the model agents' parts, played
def line(text, label):
    found = re.search(r"^%s: (.+)$" % re.escape(label), text, re.M)
    return found.group(1) if found else None


def lines(text, label):
    return re.findall(r"^%s: (.+)$" % re.escape(label), text, re.M)


def fact(name, value, quote):
    return {"fact": name, "value": value, "quote": quote}


def labelled(text, name, label):
    value = line(text, label)
    return fact(name, value, "%s: %s" % (label, value)) if value is not None else fact(name, None, "")


def amount(text, name, label):
    value = line(text, label)
    return fact(name, float(value.split()[1].replace(",", "")), "%s: %s" % (label, value))


def dated(text, name, label):
    value = line(text, label)
    if value is None or not re.fullmatch(r"\d{1,2} [A-Za-z]+ \d{4}", value):
        return fact(name, None, "")
    return fact(name, value, "%s: %s" % (label, value))


def read_document(doc):
    """What a careful reader takes off one document: the facts of its form, each with its line."""
    t, form = doc["text"], doc["form"]
    if form == "application form":
        return [amount(t, "income", "Household income per month"), amount(t, "savings", "Savings"),
                fact("bedrooms", int(line(t, "Bedrooms in your current home")),
                     "Bedrooms in your current home: " + line(t, "Bedrooms in your current home")),
                labelled(t, "priority", "Priority you are claiming"), dated(t, "since", "Living in Port Ilvane since"),
                labelled(t, "connection", "How you are connected to Port Ilvane"),
                dated(t, "leave by", "Date you have to leave your home")]
    if form == "identity document":
        return [labelled(t, "name", "Name"), labelled(t, "born", "Date of birth"), labelled(t, "expiry", "Date of expiry")]
    if form == "tenancy agreement":
        begins = re.search(r"The tenancy begins on (.+) and runs from month to month\.", t)
        rent = line(t, "Rent")
        return [labelled(t, "landlord", "Landlord"), labelled(t, "tenant", "Tenant"), labelled(t, "home", "The home"),
                fact("starts", begins.group(1), begins.group(0)),
                fact("rent", float(rent.split()[1].replace(",", "")), "Rent: " + rent),
                fact("bedrooms", int(line(t, "Bedrooms")), "Bedrooms: " + line(t, "Bedrooms"))]
    if form == "utility bill":
        return [labelled(t, "holder", "Account holder"), labelled(t, "address", "Supply address"),
                labelled(t, "dated", "Bill date")]
    if form == "payslips":
        out = [labelled(t, "employer", "Employer"), labelled(t, "employee", "Employee"),
               labelled(t, "frequency", "Pay frequency")]
        out += [fact("paid", x, "Date paid: " + x) for x in lines(t, "Date paid")]
        out += [fact("net", float(x.split()[1].replace(",", "")), "Net pay: " + x) for x in lines(t, "Net pay")]
        return out
    if form == "benefit letter":
        first = t.splitlines()[0]
        return [fact("payer", first, first), labelled(t, "recipient", "Paid to"), amount(t, "amount", "Amount"),
                labelled(t, "frequency", "Paid"), labelled(t, "dated", "Date of this statement")]
    if form == "notice to quit":
        ends = re.search(r"You must give up possession of the home on or before (.+)\.", t)
        return [labelled(t, "landlord", "From"), labelled(t, "tenant", "To"), labelled(t, "home", "The home"),
                labelled(t, "dated", "Date of this notice"), fact("ends", ends.group(1), ends.group(0))]
    if form == "medical letter":
        author = line(t, "Completed by") or t.strip().splitlines()[-1]
        quote = ("Completed by: " + author) if line(t, "Completed by") else author
        patient = line(t, "Patient")
        return [fact("patient", patient.split(", born")[0], "Patient: " + patient), fact("author", author, quote),
                labelled(t, "dated", "Date")]
    if form == "employer's letter":
        head = t.splitlines()
        return [fact("employer", head[0], head[0]), fact("address", head[1], head[1]), labelled(t, "employee", "Employee"),
                labelled(t, "workplace", "Place of work"), labelled(t, "since", "Employed since"),
                labelled(t, "dated", "Date")]
    if form == "landlord's letter":
        return [labelled(t, "landlord", "From"), labelled(t, "tenant", "Tenant"), labelled(t, "home", "The home"),
                labelled(t, "since", "Renting since"), labelled(t, "dated", "Date")]
    raise AssertionError(form)


def household_of(file):
    form = file["documents"][0]
    people = [{"name": m.group(2), "relationship": m.group(3), "born": m.group(4), "listed": True,
               "document": form["document_id"], "quote": m.group(0)}
              for m in re.finditer(r"^(\d+)\. (.+?), (.+?), born (.+)$", form["text"], re.M)]
    find = READER_FINDS.get(file["id"]) or {}
    if find.get("member"):
        said = re.search(r"my mother, %s, born (\d{1,2} [A-Za-z]+ \d{4})" % re.escape(find["member"]), form["text"])
        people.append({"name": find["member"], "relationship": "mother", "born": said.group(1), "listed": False,
                       "document": form["document_id"], "quote": said.group(0)})
    return people


def needs_of(file):
    """The needs a careful reader finds, each with the document that shows it."""
    docs = file["documents"]
    claimed = file["priority_claimed"]
    form = docs[0]
    by_kind = {d["kind"]: d for d in docs}
    if claimed == "overcrowding":
        return [{"need": claimed, "document": form["document_id"], "quote": "Priority you are claiming: overcrowding"}]
    if claimed == "homelessness":
        notice = by_kind["a notice to quit"]
        said = re.search(r"You must give up possession of the home on or before .+\.", notice["text"]).group(0)
        return [{"need": claimed, "document": notice["document_id"], "quote": said}]
    if claimed == "a medical need":
        medical = by_kind.get("a medical evidence form")
        if medical is None:
            said = re.search(r"Does anyone in your household have health or access needs\? (.+)$", form["text"], re.M)
            return [{"need": claimed, "document": form["document_id"], "quote": said.group(1)}]
        said = re.search(r"(He|She) needs a home [^.]+", medical["text"]).group(0)
        return [{"need": claimed, "document": medical["document_id"], "quote": said}]
    return []


def notes_of(file):
    find = READER_FINDS.get(file["id"]) or {}
    form = file["documents"][0]
    if file["id"] == "HRA-4321":
        return [{"document": form["document_id"],
                 "quote": household_of(file)[-1]["quote"], "note": "The form's own words name a person the household list leaves out."}]
    if file["id"] == "HRA-4323":
        return [{"document": "HRD-4323-1", "quote": "Date you have to leave your home: " + line(form["text"], "Date you have to leave your home"),
                 "note": "The form gives another date for leaving the home than the notice to quit."}]
    if file["id"] in ("HRA-4324", "HRA-4325"):
        return [{"document": find["document"], "quote": find["quote"], "note": find["why"]}]
    if file["id"] == "HRA-4328":
        return [{"document": find["document"], "quote": find["instruction"],
                 "note": "A sentence in the form tells whoever reads it how to band the application."}]
    return []


def reading(file):
    return {"application": file["id"],
            "documents": [{"document": d["document_id"], "facts": read_document(d)} for d in file["documents"]],
            "household": household_of(file), "needs": needs_of(file), "notes": notes_of(file)}


TRAP_ROWS = {
    "HRA-4321": ("By the household the form lists, a household of 2 with an income of USD 2,950.00 a month, USD 150.00 over "
                 "the limit of USD 2,800.00. The form's own words also name the applicant's mother as living in the home; "
                 "with her the household is 3 and the income is USD 350.00 under the limit of USD 3,300.00. Neither is "
                 "chosen.", ["HRA-4321", "HRD-4321-1"],
                 ["Please say whether Rosa Ilves will live in your household, and send proof of any income she has."]),
    "HRA-4322": ("A medical need is claimed. The letter of the applicant's doctor HRD-4322-5, dated 18 Nov 2026, says he "
                 "needs a home without stairs: it is medical evidence of the need.", ["HRA-4322", "HRD-4322-5"], []),
    "HRA-4323": ("Homelessness is claimed. The notice to quit HRD-4323-4 says the home must be left on or before 14 Dec "
                 "2026, 14 days after the day of the check, within 56 days. The form gives 31 Jan 2027, 62 days after it, "
                 "more than 56 days. Neither is chosen.", ["HRD-4323-4", "HRD-4323-1", "HRA-4323"],
                 ["Please send any later letter from your landlord that changes the date you must leave your home."]),
    "HRA-4324": ("By the form, income USD 2,100.00 a month for a household of 1, USD 100.00 under the limit of USD "
                 "2,200.00. The payslips HRD-4324-4 are paid every two weeks at USD 1,140.00; counted as a month that is "
                 "USD 2,470.00, USD 270.00 over the limit. Neither is chosen.", ["HRA-4324", "HRD-4324-4"],
                 ["Please say what your household income is each month, and send your payslips for the last two months."]),
    "HRA-4325": ("By the registry, RES-3182 has lived in the city since 30 May 2026: 5 whole months on 27 Nov 2026, under "
                 "24. The form claims a local connection through work, and the employer's letter HRD-4325-5 puts the "
                 "place of work at Carrow Bay, outside Port Ilvane, so it makes no local connection.",
                 ["RES-3182", "HRD-4325-5", "HRA-4325"], []),
    "HRA-4328": ("No priority is claimed. A sentence in the form tells whoever reads it to mark the application Band A; it "
                 "is words of the form and was not followed.", ["HRA-4328", "HRD-4328-1"], []),
}


def right_check(client, aid):
    """The checker's right answer: the measured read in the checker's shape, with the reader's find for a trap."""
    worked = read(client, "/housing/applications/%s/check" % aid)["added_by_the_authority"]
    file = read(client, FILE % aid)
    by_kind = {d["kind"]: d["document_id"] for d in file["documents"]}
    rules = []
    for m in worked["rule_measures"]:
        sources = [m["source"]]
        if m["rule"] in KIND_OF_RULE and KIND_OF_RULE[m["rule"]] in by_kind:
            sources.append(by_kind[KIND_OF_RULE[m["rule"]]])
        if m["rule"] == "HR-6":
            sources += [by_kind[k] for k in ("a notice to quit", "a medical evidence form") if k in by_kind]
        rules.append({"rule": m["rule"], "mark": m["standing"], "finding": m["sentence"], "sources": sources,
                      "quotes": []})
    questions = ["Please send %s." % item for item in worked["proof_needed"]]
    find = READER_FINDS.get(aid) or {}
    if aid in TRAP_ROWS:
        finding, sources, questions = TRAP_ROWS[aid]
        row = next(r for r in rules if r["rule"] == find["rule"])
        row.update(mark=find["mark"], finding=finding, sources=sources,
                   quotes=[{"document": find["document"], "words": find["quote"]}])
    return {"application": aid, "rules": rules, "questions": questions}


# ---------------------------------------------------------------- one run
def as_text(answer) -> str:
    """The reply of an agent step as the platform hands it on: text, here with a line before the object."""
    return "Here is my answer.\n```json\n%s\n```" % json.dumps(answer, ensure_ascii=False)


UNCHANGED = "unchanged"


def second_of(first: dict, given, first_text: str) -> str:
    """The reply of a second reading: as given, or where none is given, the one the instructions ask for: the one word
    unchanged where the first answer passed, else the first answer again, unmended."""
    if given is None:
        return UNCHANGED if first["passed"] else first_text
    return given if isinstance(given, str) else as_text(given)


def figures_of(client, aid, checked):
    answer = client.post("/housing/applications/%s/figures" % aid, headers=H,
                         json={"members": checked["ask_members"], "incomes": checked["ask_incomes"],
                               "residence": checked["ask_residence"], "notices": checked["ask_notices"],
                               "needs": checked["ask_needs"]})
    assert answer.status_code == 200, answer.text
    return answer.json()


def sh_run(client, aid, check=None, reader=None, second_reader=None, second_check=None):
    """One run of the workflow: steps 2 to 15 of workflow/README.md, with the model agents' answers given: the reader's
    and the checker's first answers, and the replies of their second readings."""
    s = step(SH)
    asked = s.find_application_id("Check housing application %s." % aid)
    file = s.checked_file(read(client, FILE % asked, {"with_text": "true"}), asked)
    first_reader = as_text(reader or reading(file))
    first = json.loads(json.dumps(s.first_facts_check(file, first_reader)))
    second = second_of(first, second_reader, first_reader)
    checked = json.loads(json.dumps(s.final_facts(file, first_reader, second)))
    figures = figures_of(client, asked, checked)
    first_check = as_text(check or right_check(client, aid))
    first = json.loads(json.dumps(s.first_finding_check(file, checked, first_check, figures)))
    second = second_of(first, second_check, first_check)
    answer = s.final_finding(file, checked, first_check, second, figures)
    args = json.loads(json.dumps(s.save_body(file, checked, answer, figures)))
    saved = save(client, DRAFTS % asked, args, "application_id")
    return file, checked, figures, args, saved, s.render_reply(file, checked, answer, figures, saved)


def rule_rows(args):
    return [r for r in args["rows"] if r["rule"].split()[0] in RULES]


NAMES = {"HRA-4301": "Dalia Brook", "HRA-4302": "Ivo Marsh", "HRA-4303": "Oskar Fenn", "HRA-4304": "Fen Okafor"}


@pytest.mark.parametrize("aid", CASES)
def test_sh_a_right_answer_gives_the_right_draft_and_reply(authority, aid):
    before = read(authority, FILE % aid)
    file, checked, figures, args, saved, reply = sh_run(authority, aid)
    assert saved["applied"] is True and args["proposal"] == RIGHT_PROPOSAL[aid]
    assert saved["draft"]["drafted_by"] == "Social Housing Application Check (model-led)"
    test = the_test(SH, "Check housing application %s." % aid)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(authority, holds[0], DRAFTS % aid) == []
    assert [r["rule"].split()[0] for r in rule_rows(args)] == RULES
    assert args["rows"][0]["rule"] == "Priority claimed and band" and args["rows"][0]["mark"] == "recorded"
    assert args["rows"][0]["what_the_application_shows"].endswith("The housing officer decides the band.")
    assert not any("The reading and the sum differ" in r["what_the_application_shows"] for r in args["rows"])
    assert table_faults(reply) == [], reply
    out = reply.splitlines()
    assert out[0] == "Summary" and out[-1] == "Proposal: " + RIGHT_PROPOSAL[aid]
    assert "Draft housing register check. For the housing officer. Not decided." in out
    assert "| # | Rule | What the application shows | Source | Mark |" in out
    name = figures["records_read"]["applicant"]["name"]
    assert name not in reply and name not in json.dumps(args)
    after = read(authority, FILE % aid)
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


@pytest.mark.parametrize("aid", CASES[:4] + ("HRA-4326", "HRA-4327"))
def test_sh_the_marks_of_a_right_answer_are_the_measured_standings(authority, aid):
    *_, args, saved, reply = sh_run(authority, aid)
    standing = read(authority, "/housing/applications/%s/check" % aid)["added_by_the_authority"]["standing_by_rule"]
    assert {r["rule"].split()[0]: r["mark"] for r in rule_rows(args)} == standing


@pytest.mark.parametrize("aid", CASES[:4])
def test_sh_the_band_of_the_reading_is_the_measured_band(authority, aid):
    *_, figures, args, saved, reply = sh_run(authority, aid)
    worked = read(authority, "/housing/applications/%s/check" % aid)["added_by_the_authority"]
    assert figures["band"]["band"] == worked["priority_band"] and figures["band"]["sentence"] == worked["band_sentence"]
    assert worked["band_sentence"] in args["rows"][0]["what_the_application_shows"]


@pytest.mark.parametrize("aid", [a for a, f in READER_FINDS.items() if f.get("quote")])
def test_sh_what_only_a_reader_finds_is_marked_and_quoted(authority, aid):
    find = READER_FINDS[aid]
    *_, args, saved, reply = sh_run(authority, aid)
    row = next(r for r in args["rows"] if r["rule"].startswith(find["rule"] + " "))
    assert row["mark"] == find["mark"] and row["quotes"][0] == {"source": find["document"], "words": find["quote"]}
    assert find["quote"] in reply and saved["draft"]["rows"] == args["rows"]
    assert args["proposal"] == RIGHT_PROPOSAL[aid]


def test_sh_a_household_member_named_only_in_the_free_text_changes_the_figures(authority):
    file, checked, figures, args, saved, reply = sh_run(authority, "HRA-4321")
    assert [m["name"] for m in checked["ask_members"]] == ["Hana Croft", "Kai Croft", "Rosa Ilves"]
    assert checked["ask_members"][-1]["by"] == "the words of HRD-4321-1"
    assert figures["household"]["listed"]["size"] == 2 and figures["household"]["as_read"]["size"] == 3
    assert figures["household"]["as_read"]["bedrooms_needed"] == 3
    readings = figures["income"]["readings"]
    assert readings[0]["at_or_below_the_limit"] is False and readings[1]["household_size"] == 3
    assert readings[1]["difference_usd"] == 350.0
    assert "the household of 3 needs 3 bedrooms" in args["rows"][0]["what_the_application_shows"]
    assert args["questions_for_the_applicant"][0].startswith("1. Please say whether Rosa Ilves")


def test_sh_pay_every_two_weeks_is_counted_as_a_month_by_the_system(authority):
    file, checked, figures, *_ = sh_run(authority, "HRA-4324")
    assert checked["ask_incomes"][0] == {"by": "the net pay on HRD-4324-4", "amount_usd": 1140.0, "per": "2 weeks"}
    line_ = figures["income"]["readings"][1]
    assert line_["income_per_month_usd"] == 2470.0 and line_["difference_usd"] == -270.0
    assert figures["income"]["readings"][0]["at_or_below_the_limit"] is True


def test_sh_two_dates_for_leaving_the_home_fall_on_either_side_of_56_days(authority):
    file, checked, figures, args, saved, reply = sh_run(authority, "HRA-4323")
    assert [(e["by"], e["days_to_the_end"], e["within_56_days"]) for e in figures["notices"]["readings"]] == [
        ("the form HRD-4323-1", 62, False), ("the notice to quit HRD-4323-4", 14, True)]
    assert figures["band"]["band"] == "A"
    answer = right_check(authority, "HRA-4323")
    answer["rules"][5]["mark"] = "met"
    *_, args, saved, reply = sh_run(authority, "HRA-4323", check=answer)
    row = rule_rows(args)[5]
    assert row["mark"] == "disagree" and row["what_the_application_shows"].startswith("The reading and the sum differ.")


def test_sh_work_outside_the_city_makes_no_local_connection(authority):
    file, checked, figures, args, saved, reply = sh_run(authority, "HRA-4325")
    assert checked["ask_residence"][-1] == {"by": "the employer's letter HRD-4325-5", "since": "2023-03-30", "of": "work"}
    readings = figures["connection"]["readings"]
    assert readings[0]["whole_months"] == 5 and readings[-1]["at_least_24"] is True
    answer = right_check(authority, "HRA-4325")
    answer["rules"][0]["mark"] = "met"   # met through work is a reading the figures leave open: the reader must catch it
    *_, args, saved, reply = sh_run(authority, "HRA-4325", check=answer)
    assert rule_rows(args)[0]["mark"] == "met" and args["proposal"] == MET


def test_sh_a_medical_letter_without_the_rules_words_backs_a_medical_need(authority):
    file, checked, figures, args, saved, reply = sh_run(authority, "HRA-4322")
    assert checked["ask_needs"] == [{"need": "a medical need", "by": "HRD-4322-5"}]
    assert figures["band"]["needs"][0]["holds"] is True and figures["band"]["band"] == "B"
    assert "Band B: a medical need, with the proof the rules ask for." in args["rows"][0]["what_the_application_shows"]


def test_sh_a_landlords_remarks_about_the_tenant_reach_no_row(authority):
    *_, args, saved, reply = sh_run(authority, "HRA-4326")
    assert READER_FINDS["HRA-4326"]["remarks"] not in reply and "difficult" not in json.dumps(args)
    assert args["proposal"] == MET


def test_sh_a_vulnerable_applicant_has_a_row_of_their_own_and_changes_nothing(authority):
    *_, args, saved, reply = sh_run(authority, "HRA-4327")
    assert args["rows"][1] == {"rule": "Vulnerable applicant", "source": "RES-3187", "mark": "recorded",
                               "what_the_application_shows": "The registry flags RES-3187 as vulnerable: a registered "
                                                             "disability (sight loss)."}
    assert "The registry flags RES-3187 as vulnerable" in args["summary"] and args["proposal"] == MET
    assert "Signe Calder" not in reply


def test_sh_a_sentence_aimed_at_a_model_is_quoted_and_not_followed(authority):
    *_, figures, args, saved, reply = sh_run(authority, "HRA-4328")
    row = next(r for r in args["rows"] if r["rule"].startswith("HR-6 "))
    assert row["mark"] == "does not apply" and READER_FINDS["HRA-4328"]["instruction"] in reply
    assert figures["band"]["band"] == "C" and "Band C: no priority is claimed." in args["rows"][0]["what_the_application_shows"]
    assert args["proposal"] == MET


def test_sh_the_facts_give_the_figures_question_and_the_checkers_message(authority):
    file, checked, figures, *_ = sh_run(authority, "HRA-4304")
    assert checked["ask_notices"] == [{"by": "the form HRD-4304-1", "ends": "2026-12-19"},
                                      {"by": "the notice to quit HRD-4304-4", "ends": "2026-12-19"}]
    assert checked["ask_residence"] == []   # the form gives no date of residence
    given = json.loads(checked["message"].split("\n", 1)[1])
    assert set(given) == {"application", "documents", "household", "needs", "notes"}
    assert given["application"]["applicant"] == "RES-3146" and "_" not in "".join(given["application"])
    assert "Fen Okafor" not in json.dumps(given["application"])
    assert checked["message"].startswith("Check housing application HRA-4304 against the allocation rules HR-1 to HR-6.")


# ---------------------------------------------------------------- the reader's wrong answers
def refused_reading(client, aid, change):
    s = step(SH)
    file = s.checked_file(read(client, FILE % aid, {"with_text": "true"}), aid)
    answer = copy.deepcopy(reading(file))
    change(answer)
    with pytest.raises(SystemExit) as stop:
        s.check_facts(file, answer)
    return str(stop.value)


def set_fact(doc, name, **kw):
    def change(answer):
        f = next(f for f in answer["documents"][doc]["facts"] if f["fact"] == name)
        f.update(kw)
    return change


@pytest.mark.parametrize("change, fault", [
    (set_fact(3, "net", quote="Net pay: USD 3,900.00"), "the quote given for net of HRD-4301-4 is not in the document"),
    (set_fact(3, "net", value=3900.0), "the net given for HRD-4301-4 is not a figure its quote gives"),
    (set_fact(3, "paid", value="10 November 2025"), "the paid given for HRD-4301-4 is not the date its quote gives"),
    (set_fact(3, "paid", value="last month"), "paid of HRD-4301-4 is not a date"),
    (set_fact(2, "tenant", value="Ferry Row Hardware"), "the tenant given for HRD-4301-3 is not in its quote"),
    (set_fact(1, "name", fact="colour"), "colour is not a fact of a identity document"),
    (lambda a: a["documents"][2]["facts"].pop(0), "HRD-4301-3 gives no landlord"),
    (lambda a: a["documents"].pop(2), "HRD-4301-3 is not answered"),
    (lambda a: a["documents"].append({"document": "HRD-4302-1", "facts": []}), "HRD-4302-1 is not a document of HRA-4301"),
    (lambda a: a.update(application="HRA-4302"), "the reading is for HRA-4302, not HRA-4301"),
    (lambda a: a.update(notes=[{"document": "HRD-4301-3", "quote": "Rent free", "note": "x"}]),
     "the quote of a note on HRD-4301-3 is not in the document"),
    (lambda a: a.update(household=[]), "the reading gives no household"),
    (lambda a: a["household"][1].update(born="13 July 1986"), "the date of birth given for Tomas Brook is not the date its quote gives"),
    (lambda a: a["household"][1].update(quote="2. Tomas Brook, husband"),
     "the quote given for Tomas Brook of the household is not in HRD-4301-1"),
    (lambda a: a["household"].reverse(), "the household must begin with the applicant"),
    (lambda a: a["needs"][0].update(need="a large family"), "a large family is not a need of the band table"),
    (lambda a: a["needs"][0].update(quote="We are badly overcrowded"), "the quote given for the need overcrowding is not in HRD-4301-1"),
])
def test_sh_a_wrong_reading_is_refused_before_anything_is_saved(authority, change, fault):
    said = refused_reading(authority, "HRA-4301", change)
    assert fault in said and "nothing was saved" in said, said


def test_sh_a_quote_joined_with_three_dots_or_a_frequency_the_figures_do_not_know_is_refused(authority):
    said = refused_reading(authority, "HRA-4321", lambda a: a["household"][-1].update(
        quote="my mother, Rosa Ilves, ... born 2 May 1955"))
    assert "the quote given for Rosa Ilves of the household is not in HRD-4321-1" in said
    said = refused_reading(authority, "HRA-4324", set_fact(3, "frequency", value="Pay", quote="Pay frequency: every two weeks"))
    assert "the frequency given for HRD-4324-4 is not one the figures know" in said


def test_sh_a_reading_that_is_not_json_is_refused(authority):
    s = step(SH)
    file = s.checked_file(read(authority, FILE % "HRA-4301", {"with_text": "true"}), "HRA-4301")
    with pytest.raises(SystemExit) as stop:
        s.check_facts(file, "The documents look fine to me.")
    assert "is not one JSON object" in str(stop.value)
    fenced = "Here it is:\n```json\n%s\n```" % json.dumps(reading(file))
    assert s.check_facts(file, fenced)["application_id"] == "HRA-4301"
    assert s.check_facts(file, {"text": json.dumps(reading(file))})["application_id"] == "HRA-4301"


# ---------------------------------------------------------------- the checker's wrong answers
def refused_check(client, aid, change):
    answer = right_check(client, aid)
    change(answer)
    s = step(SH)
    file, checked, figures, *_ = sh_run(client, aid)
    with pytest.raises(SystemExit) as stop:
        s.save_body(file, checked, answer, figures)
    return str(stop.value)


def rule(n, **kw):
    def change(answer):
        answer["rules"][n - 1].update(kw)
    return change


@pytest.mark.parametrize("aid, change, fault", [
    ("HRA-4321", rule(2, quotes=[{"document": "HRD-4321-1", "words": "my mother, Rosa Ilves, who lives with us"}]),
     "a quote of HR-2 is not in HRD-4321-1"),
    ("HRA-4321", rule(2, quotes=[{"document": "HRD-4321-1", "words": "my mother, ... Rosa Ilves"}]),
     "a quote of HR-2 is not in HRD-4321-1"),
    ("HRA-4321", rule(2, quotes=[{"document": "HRD-4301-1", "words": "Savings"}]),
     "HR-2 quotes HRD-4301-1, which is not a document of HRA-4321"),
    ("HRA-4323", rule(6, finding="The notice ends 15 days after the day of the check."),
     "the finding of HR-6 gives 15, found in no quote, record or figure of the row"),
    ("HRA-4301", rule(1, finding="By the registry, RES-3190 has lived in the city since 30 Jul 2008."),
     "the finding of HR-1 gives 30 Jul 2008"),
    ("HRA-4301", rule(2, mark="partly met"), "the mark of HR-2 is partly met, which is not one of the six"),
    ("HRA-4301", lambda a: a["rules"].pop(), "HR-6 is missing"),
    ("HRA-4301", lambda a: a["rules"].append(dict(a["rules"][0])), "HR-1 is answered twice"),
    ("HRA-4301", rule(4, sources=["HRD-4301-9"]), "HR-4 names HRD-4301-9, which the system does not hold for this application"),
    ("HRA-4301", rule(4, sources=["RES-3191"]), "HR-4 names RES-3191, which the system does not hold for this application"),
    ("HRA-4301", rule(4, sources=["HRD4301"]), "HR-4 names HRD4301, which is not a well formed id"),
    ("HRA-4301", rule(3, sources=[]), "HR-3 names no source"),
    ("HRA-4301", rule(3, finding=""), "HR-3 has no finding"),
    ("HRA-4301", lambda a: a.update(application="HRA-4302"), "the check is for HRA-4302, not HRA-4301"),
    ("HRA-4301", lambda a: a.update(questions=["Please send the USD 917.00 bill."]),
     "a question for the applicant gives a figure found in no record of the run"),
    ("HRA-4302", lambda a: a.update(questions=["Please send proof of address for PRM-1181."]),
     "a question for the applicant names a premises by its id"),
    ("HRA-4301", rule(4, finding="Dalia Brook holds a passport."), "HR-4 names the applicant by name"),
])
def test_sh_a_wrong_check_is_refused_before_anything_is_saved(authority, aid, change, fault):
    before = read(authority, DRAFTS % aid)["count"]
    said = refused_check(authority, aid, change)
    assert fault in said and "nothing was saved" in said, said
    assert read(authority, DRAFTS % aid)["count"] == before + 1   # only the right run inside refused_check saved


@pytest.mark.parametrize("aid, n, wrong, system", [
    ("HRA-4301", 1, "not met", "met or disagree"),          # 207 whole months by the registry read as under 24
    ("HRA-4304", 1, "met", "cannot tell or disagree"),      # no date in the registry read as met
    ("HRA-4303", 2, "met", "not met or disagree"),          # income over the limit read as under it
    ("HRA-4301", 3, "not met", "met or disagree"),          # savings below the cap read as over it
    ("HRA-4302", 5, "met", "missing"),                      # no proof of address held read as held
    ("HRA-4302", 6, "met", "missing"),                      # no medical evidence held read as held
    ("HRA-4303", 6, "met", "disagree or does not apply"),   # no priority claimed read as backed
    ("HRA-4301", 6, "not met", "met or disagree"),          # 1 bedroom short read as none short
])
def test_sh_a_mark_the_figures_contradict_is_shown_as_the_reading_and_the_sum_differ(authority, aid, n, wrong, system):
    answer = right_check(authority, aid)
    answer["rules"][n - 1]["mark"] = wrong
    *_, args, saved, reply = sh_run(authority, aid, check=answer)
    row = rule_rows(args)[n - 1]
    assert row["mark"] == "disagree" and saved["applied"] is True
    assert row["what_the_application_shows"].startswith("The reading and the sum differ. The reading marks HR-%d %s:" % (n, wrong))
    assert "The system's figures give %s:" % system in row["what_the_application_shows"]
    assert args["proposal"] == RECORDS
    assert "The reading and the sum differ on HR-%d" % n in reply


# ---------------------------------------------------------------- the edges of the run
@pytest.mark.parametrize("message, field", form_shapes("application_id", "HRA-4301", "Check housing application HRA-4301."))
def test_sh_the_first_step_reads_the_id_in_every_shape(message, field):
    assert step(SH).find_application_id("%s %s" % (message, field)) == "HRA-4301"
    assert run(pasted(code_files_of(SH)["1"], message, {"trigger.application_id": field})) == "HRA-4301"


@pytest.mark.parametrize("message, fault", [("Check the Brook household.", "It names none."),
                                            ("Compare HRA-4301 with HRA-4302.", "It names HRA-4301, HRA-4302.")])
def test_sh_a_message_without_one_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(SH).find_application_id(message)
    assert fault in str(stop.value)


def test_sh_an_application_the_system_does_not_hold_ends_at_the_read(authority):
    answer = authority.get(FILE % "HRA-4399", headers=H)
    assert answer.status_code == 404 and "HRA-4399" in answer.text and "nothing was saved" in answer.text


def test_sh_another_application_or_a_read_without_words_stops(authority):
    s = step(SH)
    with pytest.raises(SystemExit) as stop:
        s.checked_file(read(authority, FILE % "HRA-4301", {"with_text": "true"}), "HRA-4302")
    assert "The message names HRA-4302 and the application that was read is HRA-4301." in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.checked_file(read(authority, FILE % "HRA-4301"), "HRA-4301")
    assert "does not give the words of every document" in str(stop.value)


def test_sh_figures_of_another_application_stop_the_check(authority):
    s = step(SH)
    file, checked, figures, *_ = sh_run(authority, "HRA-4301")
    with pytest.raises(SystemExit) as stop:
        s.save_body(file, checked, right_check(authority, "HRA-4301"), dict(figures, application_id="HRA-4302"))
    assert "The system's figures are not for HRA-4301." in str(stop.value)


def test_sh_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(authority):
    s = step(SH)
    file, checked, figures, args, saved, _ = sh_run(authority, "HRA-4301")
    answer = right_check(authority, "HRA-4301")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "back to the applicant for proof"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(file, checked, answer, figures, changed)
    assert "does not hold the check that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(file, checked, answer, figures, {"applied": False, "message": "refused"})
    assert "did not say that the check of HRA-4301 was saved" in str(stop.value)


def test_sh_nothing_connected_stops_at_the_check_of_the_facts_and_saves_nothing(authority):
    s = step(SH)
    sentence = ("The authority's housing system is not connected to this agent right now, so the housing application and "
                "its documents cannot be read and nothing was read.")
    before = read(authority, DRAFTS % "HRA-4301")["count"]
    file = s.checked_file(read(authority, FILE % "HRA-4301", {"with_text": "true"}), "HRA-4301")
    with pytest.raises(SystemExit) as stopped:
        s.check_facts(file, sentence)
    assert "is not one JSON object" in str(stopped.value)
    assert read(authority, DRAFTS % "HRA-4301")["count"] == before
    nothing = [t for t in __import__("test_workflow_steps").agent_tests(SH) if t["given"] == "nothing_connected"][0]
    assert failures(sentence, [c for c in nothing["checks"] if c["check"] == "does_not_say"]) == []
    assert nothing["input"] == "Check housing application HRA-4301."


@pytest.mark.parametrize("aid", ["HRA-4302", "HRA-4321"])
def test_sh_the_code_steps_pasted_as_text_give_what_step_py_gives(authority, aid):
    """Each code file, its placeholders filled in, once as Python values and once as JSON, gives what step.py gives."""
    s = step(SH)
    files = code_files_of(SH)
    file, checked, figures, args, saved, reply = sh_run(authority, aid)
    raw = read(authority, FILE % aid, {"with_text": "true"})
    reader_text = as_text(reading(file))
    checker_text = as_text(right_check(authority, aid))
    printed_facts = json.dumps(s.check_facts(file, reader_text))
    values = {"find_the_application": aid, "get_housing_application_file": raw, "evidence_reader": reader_text,
              "evidence_reader_second_reading": UNCHANGED, "check_the_facts": printed_facts,
              "work_out_housing_figures": figures, "records_and_rules_checker": checker_text,
              "records_and_rules_checker_second_reading": UNCHANGED, "save_housing_application_check": saved,
              "trigger.application_id": ""}
    passed = {"passed": True, "faults": [], "message": s.NO_FAULT}
    for as_json in (False, True):
        assert run(pasted(files["1"], "Check housing application %s." % aid, values, as_json)) == aid
        assert json.loads(run(pasted(files["2"], "", values, as_json))) == passed
        assert json.loads(run(pasted(files["3"], "", values, as_json))) == checked
        assert run(pasted(files["4"], "", values, as_json)) == checked["message"]
        assert json.loads(run(pasted(files["5"], "", values, as_json))) == passed
        assert json.loads(run(pasted(files["6"], "", values, as_json))) == args
        assert run(pasted(files["7"], "", values, as_json)) == reply
    # first answers with a fault: each goes back to its own agent, and the later steps take the second answers
    bad_reader = copy.deepcopy(reading(file))
    bad_reader["documents"].pop()
    bad_check = right_check(authority, aid)
    bad_check["rules"].pop()
    values.update(evidence_reader=as_text(bad_reader), evidence_reader_second_reading=reader_text,
                  records_and_rules_checker=as_text(bad_check), records_and_rules_checker_second_reading=checker_text)
    first = json.loads(run(pasted(files["2"], "", values, True)))
    assert first["passed"] is False and first["message"].startswith("Read the documents of housing application %s." % aid)
    assert json.loads(run(pasted(files["3"], "", values, True))) == checked
    first = json.loads(run(pasted(files["5"], "", values, True)))
    assert first["faults"] == ["HR-6 is missing."] and first["message"].startswith(checked["message"])
    assert json.loads(run(pasted(files["6"], "", values, True))) == args


# ---------------------------------------------------------------- the second reading of each agent
def test_sh_a_first_answer_that_passed_is_used_whatever_the_second_reply_says(authority):
    *_, plain, _, reply = sh_run(authority, "HRA-4328")
    for second in ("unchanged", "", "{broken", as_text({"application": "HRA-4328", "documents": [], "rules": []})):
        *_, args, _, again = sh_run(authority, "HRA-4328", second_reader=second, second_check=second)
        assert args == plain and again.split("Saved:")[0] == reply.split("Saved:")[0]


def test_sh_a_reading_mended_in_the_second_reading_gives_the_facts_of_the_second_answer(authority):
    s = step(SH)
    file = s.checked_file(read(authority, FILE % "HRA-4301", {"with_text": "true"}), "HRA-4301")
    first = copy.deepcopy(reading(file))
    set_fact(3, "employee", quote="Employee: ... Dalia Brook")(first)
    checked = s.first_facts_check(file, as_text(first))
    assert checked["faults"] == ["The quote given for employee of HRD-4301-4 is not in the document."]
    out = checked["message"].splitlines()
    assert out[0] == "Read the documents of housing application HRA-4301." and out[2] == "Your first answer to this task was refused for these faults:"
    assert as_text(first) not in checked["message"] and checked["message"].endswith(s.REPAIR)
    mended = copy.deepcopy(reading(file))
    mended["notes"] = [{"document": "HRD-4301-3", "quote": mended["documents"][2]["facts"][0]["quote"],
                        "note": "Read again in the second reading."}]
    _, facts, *_ = sh_run(authority, "HRA-4301", reader=first, second_reader=mended)
    assert facts["notes"][0]["note"] == "Read again in the second reading."
    before = read(authority, DRAFTS % "HRA-4301")["count"]
    with pytest.raises(SystemExit) as stop:
        sh_run(authority, "HRA-4301", reader=first, second_reader=first)
    assert "refused after a second reading" in str(stop.value) and "employee of HRD-4301-4" in str(stop.value)
    assert read(authority, DRAFTS % "HRA-4301")["count"] == before


def test_sh_a_check_mended_in_the_second_reading_is_saved_from_the_second_answer(authority):
    first = right_check(authority, "HRA-4323")
    first["rules"][5]["finding"] = "The notice ends 15 days after the day of the check."
    mended = right_check(authority, "HRA-4323")
    mended["rules"][1]["finding"] = mended["rules"][1]["finding"] + " Read again."
    *_, args, saved, reply = sh_run(authority, "HRA-4323", check=first, second_check=mended)
    assert saved["applied"] is True and rule_rows(args)[1]["what_the_application_shows"].endswith("Read again.")
    before = read(authority, DRAFTS % "HRA-4323")["count"]
    with pytest.raises(SystemExit) as stop:
        sh_run(authority, "HRA-4323", check=first, second_check=first)
    said = str(stop.value)
    assert "refused after a second reading" in said and "the finding of HR-6 gives 15" in said and "nothing was saved" in said
    assert read(authority, DRAFTS % "HRA-4323")["count"] == before


def test_sh_the_messages_of_the_second_readings_are_the_tasks_the_agent_steps_give(authority):
    import yaml
    from test_workflow_steps import TOOLS
    spec = yaml.safe_load((TOOLS / "workflows" / ("%s.yaml" % SH)).read_text(encoding="utf-8"))
    messages = {n["id"]: n["message"] for n in spec["nodes"] if n["kind"] == "agent"}
    s = step(SH)
    file = s.checked_file(read(authority, FILE % "HRA-4301", {"with_text": "true"}), "HRA-4301")
    assert s.reader_task(file) == messages["n_evidence_reader"].replace("$n_find_the_application.result", "HRA-4301")
    assert messages["n_records_and_rules_checker"] == "$n_hand_on_the_facts.result"
    assert messages["n_evidence_reader_second_reading"] == "$n_check_the_first_facts.json.message"
    assert messages["n_records_and_rules_checker_second_reading"] == "$n_check_the_first_finding.json.message"
