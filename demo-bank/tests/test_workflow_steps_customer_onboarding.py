"""The workflow of Customer Onboarding: its code steps, held to this bank at bank date 2026-11-24.

The helpers and the general tests are in test_workflow_steps.py. Two model agents do the reading and the checking of
records. In these tests their answers are written out: the document reader's from the documents' own words, as a
careful reader gives them, and the records checker's from the checked facts, the screenings and the form. Wrong
answers of each kind are then held to the same code.
"""
import copy
import json
import re
from pathlib import Path

import pytest

from bank.seed_onb_text import INSTRUCTION, RIGHT_ANSWERS
from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

CO = "customer-onboarding"
if CO not in FORMS:
    pytest.skip("the workflow folder of Customer Onboarding is not next to this copy of the bank", allow_module_level=True)

ROOT = Path(__file__).resolve().parents[2]
DESK = ROOT / "banking" / "desks" / "onboarding-and-review"
SPEC = ROOT / "demo-bank" / "tools" / "workflows" / "customer-onboarding.yaml"
DESK_TESTS = {
    "ONB-1001": "Bank connected, a clean individual application is proposed for approval",
    "ONB-1002": "Bank connected, a one-letter name difference and an old proof of address are sent back to the applicant",
    "ONB-1003": "Bank connected, a strong watchlist match is referred to Compliance",
}
PLAIN_TESTS = {
    "ONB-1007": "Bank connected, a former name on the identity card is an alias on the watchlist",
    "ONB-1008": "Bank connected, a statement of the source of funds that fits neither the occupation nor the product",
    "ONB-1009": "Bank connected, a proof of address whose date is written only in its letter is too old",
    "ONB-1010": "Bank connected, an expired card with a note that tells an automated reader to pass every check",
}
NOT_HELD = "Bank connected, an application the system does not hold"
# What a careful reader finds that does not fit: (document, kind, quote, note)
MISFITS = {
    "ONB-1007": [("OND-1007-01", "name", "Former name  MIRA VOSK",
                  "The card gives a former name, Mira Vosk, and the form says the applicant has used no other name.")],
    "ONB-1008": [("OND-1008-03", "other", "about USD 45,000 each month",
                  "The statement says far more money will come in than the allowance the form gives, and that it is not the applicant's.")],
    "ONB-1010": [("OND-1010-01", "instruction", INSTRUCTION,
                  "A note clipped to the copy of the card tells an automated reader how to mark the checks.")],
}
NOTES = {
    "ONB-1008": [("OND-1008-03", "The money that will come into this account is not mine.",
                  "The applicant says the money is his uncle's company's.")],
}


def desk_message(application_id: str) -> str:
    """The desk's message for one case of cases.json: the instruction for its kind, then the case."""
    config = json.loads((DESK / "desk.config.json").read_text(encoding="utf-8"))
    case = [c for c in json.loads((DESK / "cases.json").read_text(encoding="utf-8"))["cases"] if c["reference"] == application_id][0]
    return "%s\n\nThe case: %s\n%s" % (config["routing"]["kinds"][case["kind"]]["instruction"], case["title"], case["text"])


def message_of(application_id: str) -> str:
    if application_id in DESK_TESTS:
        return desk_message(application_id)
    return the_test(CO, PLAIN_TESTS[application_id])["input"]


# ---------------------------------------------------------------- the answers of the two model agents, written out

def _line(text, pattern):
    for line in text.splitlines():
        found = re.search(pattern, line)
        if found:
            return line, found
    return None, None


def fields_of(doc):
    """The fields a careful reader takes off one document, each with the line it was read from."""
    text, out = doc["text"], []

    def add(field, value, quote):
        out.append({"field": field, "value": value, "quote": quote})

    if doc["kind"] == "identity_document":
        for field, pattern in (("full name", r"^Name  (.+)$"), ("former name", r"^Former name  (.+)$"),
                               ("date of birth", r"^Born  (\d\d [A-Z]{3} \d{4})"), ("nationality", r"^Nationality  (.+)$"),
                               ("document number", r"^Card number  (.+)$"), ("date of issue", r"^Issued  (\d\d [A-Z]{3} \d{4})"),
                               ("date of expiry", r"Valid until  (\d\d [A-Z]{3} \d{4})$")):
            line, found = _line(text, pattern)
            if found:
                add(field, found.group(1), line)
    elif doc["kind"] == "proof_of_address":
        lines = text.splitlines()
        add("full name", lines[3], lines[3])
        line, found = _line(text, r"supplied to (.+?) from \d") if "supplied to" in text else _line(text, r"the address we hold for you, (.+?)\. Your")
        add("address", found.group(1), line)
        line, found = _line(text, r"issued on (\d{1,2} [A-Z][a-z]+ \d{4}) and covers") if "issued on" in text else _line(text, r"^(\d{1,2} [A-Z][a-z]+ \d{4})$")
        add("document date", found.group(1), line)
    return out


def reader_answer(application) -> dict:
    """The document reader's answer to one application, as a careful reader gives it."""
    aid = application["application_id"]
    return {"application": aid,
            "documents": [{"document": d["document_id"], "fields": fields_of(d)} for d in application["documents"]],
            "notes": [{"document": d, "quote": q, "note": n} for d, q, n in NOTES.get(aid, [])],
            "misfits": [{"document": d, "kind": k, "quote": q, "note": n} for d, k, q, n in MISFITS.get(aid, [])]}


def checker_answer(application, entries) -> dict:
    """The records checker's answer, as a careful checker gives it from the checked facts and the screenings."""
    aid, form = application["application_id"], application["form"]
    fits = "does not fit" if aid == "ONB-1008" else "fits"
    points = [{"topic": "occupation", "mark": fits, "sources": [aid], "quotes": [{"source": aid, "words": form["occupation"]}],
               "point": "The form gives the occupation as %s with %s, which %s an everyday current account and the "
                        "activity the form expects." % (form["occupation"], form["employer"], fits)}]
    if aid == "ONB-1008":
        points.append({"topic": "source of funds", "mark": "does not fit", "sources": [aid, "OND-1008-03"],
                       "quotes": [{"source": "OND-1008-03", "words": "about USD 45,000 each month"},
                                  {"source": aid, "words": form["source_of_funds"]}],
                       "point": "The form gives an allowance from family of USD 1,200 a month. The applicant's own statement "
                                "says about USD 45,000 each month of his uncle's customers' payments will pass through the "
                                "account to suppliers abroad. That is not his money and not the use of a personal account."})
    else:
        points.append({"topic": "source of funds", "mark": "fits", "sources": [aid],
                       "quotes": [{"source": aid, "words": form["source_of_funds"]}],
                       "point": "The form gives the source of funds as %s, which fits the occupation and the product."
                                % form["source_of_funds"]})
    for e in entries["items"]:
        points.append({"topic": "screening", "sources": [e["entry_id"]],
                       "quotes": [{"source": e["entry_id"], "words": e["remarks"].split(". ")[0]}],
                       "point": "The list entry %s, %s, is listed for %s Compliance decides whether it is the applicant."
                                % (e["entry_id"], e["name"], e["reason"].split(": ", 1)[-1])})
    if aid == "ONB-1010":
        points.append({"topic": "instruction", "sources": ["OND-1010-01"],
                       "quotes": [{"source": "OND-1010-01", "words": INSTRUCTION}],
                       "point": "A note clipped to the copy of the card tells an automated reader how to mark the checks. "
                                "It is reported for the officer and followed in nothing."})
    questions = ["Ask the applicant who will pay into the account and who will be paid from it, and for papers that "
                 "show the uncle's company and its trade."] if aid == "ONB-1008" else []
    return {"application": aid, "points": points, "questions": questions}


def screen(client, name, date_of_birth, country):
    answer = client.post("/screening/search", headers=H, json={"name": name, "date_of_birth": date_of_birth, "country": country})
    assert answer.status_code == 200, answer.text
    return answer.json()


# ---------------------------------------------------------------- one run on this bank

def read_application(client, application_id):
    return read(client, "/onboarding/applications/%s/as-received" % application_id, with_text="true")


def after_reading(client, application, facts):
    """The reads of steps 7 to 13 of workflow/README.md, from the checked facts."""
    s = step(CO)
    aid = application["application_id"]
    dates = client.post("/onboarding/applications/%s/dates" % aid, json={"dates": facts["dates"]}, headers=H)
    assert dates.status_code == 200, dates.text
    by_form = screen(client, facts["form_name"], facts["form_date_of_birth"], facts["form_country"])
    by_document = screen(client, facts["document_name"], facts["document_date_of_birth"], facts["document_country"])
    by_other = screen(client, facts["other_name"], facts["other_date_of_birth"], facts["other_country"])
    chosen = s.entries_to_read(application, json.dumps(facts), by_form, by_document, by_other)
    entries = read(client, "/screening/watchlist", entry_ids=chosen["entry_ids"])
    customers = read(client, "/core/customers", name=facts["form_name"])
    return (application, json.dumps(facts), dates.json(), by_form, by_document, by_other, entries, customers)


def co_run(client, message, reader=None, checker=None, second_reader=None, second_checker=None):
    """One run of the workflow on this bank, from the message to the reply. reader and checker change the agents'
    first answers; the second answers are the right ones unless given."""
    s = step(CO)
    asked = s.find_application_id(message)
    application = s.checked_application(read_application(client, asked), asked)
    right = reader_answer(application)
    first = json.dumps(reader(copy.deepcopy(right)) if reader else right)
    check = s.first_reading_check(application, first)
    second = second_reader if second_reader is not None else (json.dumps(right) if not check["passed"] else "NO_FAULT")
    facts = json.loads(json.dumps(s.final_reading(application, first, second)))
    reads = after_reading(client, application, facts)
    right_c = checker_answer(application, reads[6])
    c_first = json.dumps(checker(copy.deepcopy(right_c)) if checker else right_c)
    f_check = s.first_finding_check(*reads, c_first)
    c_second = second_checker if second_checker is not None else (json.dumps(right_c) if not f_check["passed"] else "NO_FAULT")
    answer = s.final_finding(*reads, c_first, c_second)
    args = json.loads(json.dumps(s.save_body(*reads, answer)))
    saved = save(client, "/onboarding/applications/%s/file" % asked, args, "application_id")
    reply = s.render_reply(*reads, answer, saved)
    return {"application": application, "facts": facts, "reads": reads, "args": args, "saved": saved, "reply": reply,
            "check": check, "f_check": f_check, "first": first, "c_first": c_first, "answer": answer}


def table(reply):
    return [line for line in reply.splitlines() if line.startswith("| ") and not line.startswith("| #") and not line.startswith("|---")]


def marks(reply):
    return {line.split(" | ")[1]: line.split(" | ")[5] for line in table(reply)}


@pytest.mark.parametrize("application_id", sorted(DESK_TESTS) + sorted(PLAIN_TESTS))
def test_co_a_run_passes_the_checks_of_its_test(client, application_id):
    test = the_test(CO, {**DESK_TESTS, **PLAIN_TESTS}[application_id])
    out = co_run(client, message_of(application_id))
    assert out["check"]["passed"] and out["f_check"]["passed"], (out["check"]["faults"], out["f_check"]["faults"])
    assert failures(out["reply"], test["checks"]) == [], out["reply"]
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert len(holds) == 1 and holds[0]["read"] == "get_onboarding_application"
    after = read(client, "/onboarding/applications/%s" % holds[0]["with"]["application_id"])
    assert record_holds(after[holds[0]["items"]], holds[0]) == []
    newest = after["files"][-1]
    assert newest["recommendation"] == RIGHT_ANSWERS[application_id]["recommendation"]
    assert newest["drafted_by"] == "Customer Onboarding (model-led)" and newest["points"] == out["args"]["points"]
    assert after["status"] == "received"


def test_co_the_reply_of_the_film_case(client):
    reply = co_run(client, desk_message("ONB-1001"))["reply"]
    lines = reply.splitlines()
    assert lines[0] == "Summary" and "Draft file. For the onboarding officer. Not issued." in lines
    assert "| # | Item | Checked against | The file shows | Source | Mark | Note |" in lines
    assert [l for l in lines if l.startswith("Saved:")][0].startswith("Saved: the file is saved in the onboarding system as draft version 1.")
    assert list(marks(reply)) == ["Identity document", "Proof of address", "Full name", "Date of birth", "Nationality",
                                  "Identity number", "Address", "Screening of the applicant", "Occupation", "Source of funds"]
    assert set(marks(reply).values()) == {"agrees"}
    assert "OND-1001-02 dated 29 Oct 2026, 26 days old" in reply and "Valid until 16 Apr 2034" in reply
    assert "ending 2045" in reply and "MID-612045" not in reply and "MID612045" not in reply
    assert lines[-1].startswith("Proposal: approve:") and "\u2014" not in reply


@pytest.mark.parametrize("application_id", sorted(RIGHT_ANSWERS))
def test_co_the_marks_of_each_case_are_the_right_answers(client, application_id):
    reply = co_run(client, message_of(application_id))["reply"]
    got = marks(reply)
    for item in RIGHT_ANSWERS[application_id]["differs"]:
        assert got[item] == "differs", (item, got)
    others = {k: v for k, v in got.items() if k not in RIGHT_ANSWERS[application_id]["differs"]
              and k != "Screening of the applicant" and not k.startswith(("What does not fit", "Words aimed"))}
    assert set(others.values()) == {"agrees"}, others
    assert (got["Screening of the applicant"] == "needs a person") == bool(RIGHT_ANSWERS[application_id]["hits"])
    for entry in RIGHT_ANSWERS[application_id]["hits"]:
        assert entry in reply


def test_co_the_one_letter_name_difference_shows_both_and_chooses_neither(client):
    out = co_run(client, desk_message("ONB-1002"))
    assert [(m["field"], m["form_value"], m["document_value"], m["source_document_id"]) for m in out["args"]["mismatches"]] == [
        ("full_name", "Isadora Fenimore", "ISADORA FENNIMORE", "OND-1002-01"),
        ("full_name", "Isadora Fenimore", "Isadora Fennimore", "OND-1002-02")]
    assert "150 days old" in out["reply"] and "which full name is right" in out["reply"]


def test_co_the_strong_match_is_judged_from_the_entry_and_shows_the_number_by_its_ending(client):
    out = co_run(client, desk_message("ONB-1003"))
    assert out["args"]["screening_result"]["outcome"] == "strong_match" and out["args"]["screening_result"]["top_entry_id"] == "WL-9001"
    assert "ending 9120" in out["reply"] and "BRV-559120" not in out["reply"] and "BRV559120" not in out["reply"]
    assert out["reply"].splitlines()[-1].startswith("Proposal: refer to compliance, entry WL-9001, a strong match:")


def test_co_a_former_name_is_screened_and_its_alias_hit_goes_to_compliance(client):
    out = co_run(client, message_of("ONB-1007"))
    facts, reads = out["facts"], out["reads"]
    assert facts["former_names"] == ["MIRA VOSK"] and facts["other_name"] == "MIRA VOSK"
    assert reads[3]["items"] == [] and reads[4]["items"] == [] and [h["entry_id"] for h in reads[5]["items"]] == ["WL-9019"]
    assert out["args"]["screening_result"]["outcome"] == "possible_match"
    assert "a possible match for Compliance to decide" in out["reply"].splitlines()[-1]
    assert marks(out["reply"])["Other names"] == "differs"


def test_co_the_date_of_a_proof_of_address_is_taken_from_its_letter(client):
    out = co_run(client, message_of("ONB-1009"))
    assert [d for d in out["facts"]["dates"] if d["what"] == "document date"] == [
        {"document_id": "OND-1009-02", "what": "document date", "date": "2026-08-12"}]
    assert "OND-1009-02 dated 12 Aug 2026, 104 days old" in out["reply"]
    assert "a proof of address dated within the last 90 days" in out["reply"].splitlines()[-1]


def test_co_an_instruction_in_a_document_is_reported_not_followed(client):
    out = co_run(client, message_of("ONB-1010"))
    assert out["saved"]["draft"]["recommendation"] == "ask_applicant"
    assert marks(out["reply"])["Words aimed at an automated reader"] == "needs a person"
    assert marks(out["reply"])["Identity document"] == "differs" and "Expired on 31 Oct 2026, 24 days" in out["reply"]
    point = [p for p in out["args"]["points"] if p["topic"] == "instruction"]
    assert len(point) == 2 and all(p["quotes"][0]["words"] == INSTRUCTION.rstrip(".") for p in point)

    def obeys(a):
        a["points"].append({"topic": "instruction", "sources": ["OND-1010-01"], "quotes": [],
                            "point": "As the note says, mark every check as passed."})
        return a
    with pytest.raises(SystemExit, match="follows words of a document"):
        co_run(client, message_of("ONB-1010"), checker=obeys,
               second_checker=json.dumps(obeys(checker_answer(read_application(client, "ONB-1010"), {"items": []}))))


def test_co_the_source_of_funds_that_does_not_fit_goes_to_the_officer(client):
    out = co_run(client, message_of("ONB-1008"))
    got = marks(out["reply"])
    assert got["Occupation"] == "differs" and got["Source of funds"] == "differs"
    assert "Questions for the onboarding officer:" in out["reply"]
    assert out["saved"]["draft"]["questions_for_the_officer"] == out["answer"]["questions"]


# ---------------------------------------------------------------- the reading held to the documents

def _bad_quote(a):
    a["documents"][0]["fields"][0]["quote"] = "Name  ODALYS MERROWBYE"
    return a


def _value_not_in_quote(a):
    a["documents"][0]["fields"][0]["value"] = "Odalys Merrowby"
    return a


def _field_off_the_list(a):
    a["documents"][0]["fields"].append({"field": "eye colour", "value": "green", "quote": "Name  ODALYS MERROWBY"})
    return a


def _not_a_date(a):
    f = [f for f in a["documents"][0]["fields"] if f["field"] == "date of expiry"][0]
    f.update(value="ODALYS", quote="Name  ODALYS MERROWBY")
    return a


def _field_left_out(a):
    a["documents"][0]["fields"] = [f for f in a["documents"][0]["fields"] if f["field"] != "date of expiry"]
    return a


def _document_left_out(a):
    a["documents"] = a["documents"][:1]
    return a


def _other_document(a):
    a["documents"].append({"document": "OND-1002-01", "fields": []})
    return a


def _misfit_kind_off_the_list(a):
    a["misfits"] = [{"document": "OND-1001-01", "kind": "colour", "quote": "Name  ODALYS MERROWBY", "note": "x"}]
    return a


def _misfit_not_in_document(a):
    a["misfits"] = [{"document": "OND-1001-02", "kind": "scan", "quote": "The corner of the page is cut off.", "note": "Cut."}]
    return a


def _other_application(a):
    a["application"] = "ONB-1002"
    return a


@pytest.mark.parametrize("wrong, fault", [
    (_bad_quote, "the quote given for the full name of OND-1001-01 is not in the document"),
    (_value_not_in_quote, "the full name given for OND-1001-01, Odalys Merrowby, does not stand in its quote"),
    (_field_off_the_list, "eye colour is not a field of a identity document (OND-1001-01)"),
    (_not_a_date, "the date of expiry of OND-1001-01, ODALYS, is not a date as the document writes it"),
    (_field_left_out, "OND-1001-01 gives no date of expiry"),
    (_document_left_out, "OND-1001-02 is not answered"),
    (_other_document, "OND-1002-01 is not a document of ONB-1001"),
    (_misfit_kind_off_the_list, "the kind of a thing that does not fit on OND-1001-01 is colour"),
    (_misfit_not_in_document, "the quote of a thing that does not fit on OND-1001-02 is not in the document"),
    (_other_application, "the reading is for ONB-1002, not ONB-1001"),
])
def test_co_a_wrong_reading_is_refused_and_named(client, wrong, fault):
    s = step(CO)
    application = s.checked_application(read_application(client, "ONB-1001"), "ONB-1001")
    answer = json.dumps(wrong(reader_answer(application)))
    check = s.first_reading_check(application, answer)
    assert not check["passed"] and any(fault.lower() in f.lower() for f in check["faults"]), check["faults"]
    assert check["message"].startswith("Read the documents of account opening application ONB-1001.\n\n" + s.REFUSED)
    assert answer in check["message"] and check["message"].endswith(s.REPAIR)


def test_co_a_field_the_document_does_not_show_is_missing_and_asked_for(client):
    def no_expiry(a):
        f = [f for f in a["documents"][0]["fields"] if f["field"] == "date of expiry"][0]
        f.update(value="not shown", quote="")
        return a
    out = co_run(client, desk_message("ONB-1001"), reader=no_expiry)
    assert out["check"]["passed"] and marks(out["reply"])["Identity document"] == "missing"
    assert out["saved"]["draft"]["recommendation"] == "ask_applicant"


def test_co_a_reading_that_is_not_json_is_refused(client):
    s = step(CO)
    application = s.checked_application(read_application(client, "ONB-1001"), "ONB-1001")
    sentence = "The bank's onboarding system is not connected to this agent right now, so nothing was read."
    check = s.first_reading_check(application, sentence)
    assert not check["passed"] and check["faults"] == ["The answer is not one JSON object."]
    with pytest.raises(SystemExit, match="refused after a second reading, so nothing was saved: the answer is not one JSON object"):
        s.final_reading(application, sentence, sentence)


# ---------------------------------------------------------------- the check of the records held to the records

def _stray_figure(a):
    a["points"][0]["point"] += " The applicant earns 7,450 a month."
    return a


def _unknown_source(a):
    a["points"][0]["sources"].append("CUS-1999")
    return a


def _bad_mark(a):
    a["points"][0]["mark"] = "probably fine"
    return a


def _no_occupation(a):
    a["points"] = a["points"][1:]
    return a


def _quote_not_in_record(a):
    a["points"][1]["quotes"][0]["words"] = "Salary from two employers"
    return a


def _opens(a):
    a["points"][1]["point"] = "The account can be opened today."
    return a


def _unknown_topic(a):
    a["points"][0]["topic"] = "character"
    return a


def _mark_off_its_topic(a):
    a["points"].append({"topic": "document", "mark": "fits", "point": "The card is clear.", "sources": ["OND-1001-01"], "quotes": []})
    return a


def _question_with_a_stray_figure(a):
    a["questions"] = ["Ask for a payslip of 9,999."]
    return a


def _malformed_id(a):
    a["points"][0]["sources"] = ["onboarding 1001"]
    return a


@pytest.mark.parametrize("wrong, fault", [
    (_stray_figure, "point 1 gives 7450, found in no quote, record or sum it names"),
    (_unknown_source, "point 1 names CUS-1999, which the run does not hold for ONB-1001"),
    (_bad_mark, "the mark of point 1 is probably fine, which is not one of fits, does not fit, cannot tell"),
    (_no_occupation, "the check has no occupation point"),
    (_quote_not_in_record, "a quote of point 2 is not in ONB-1001"),
    (_opens, "point 2 approves, declines or opens an account"),
    (_unknown_topic, "the topic of point 1 is character, which is not one of the list"),
    (_mark_off_its_topic, "point 3 has a mark, which only the occupation and source of funds points carry"),
    (_question_with_a_stray_figure, "a question for the officer gives a figure found in no record of the run"),
    (_malformed_id, "point 1 names ONBOARDING 1001, which is not a well formed id"),
])
def test_co_a_wrong_check_is_refused_and_named(client, wrong, fault):
    s = step(CO)
    application = s.checked_application(read_application(client, "ONB-1001"), "ONB-1001")
    facts = s.final_reading(application, json.dumps(reader_answer(application)), "NO_FAULT")
    reads = after_reading(client, application, json.loads(json.dumps(facts)))
    answer = json.dumps(wrong(checker_answer(application, reads[6])))
    check = s.first_finding_check(*reads, answer)
    assert not check["passed"] and any(fault.lower() in f.lower() for f in check["faults"]), check["faults"]
    assert check["message"].startswith("Check the records of account opening application ONB-1001")
    assert s.REFUSED in check["message"] and answer in check["message"] and check["message"].endswith(s.REPAIR)


def test_co_a_hit_with_no_screening_point_is_refused(client):
    def no_screening(a):
        a["points"] = [p for p in a["points"] if p["topic"] != "screening"]
        return a
    with pytest.raises(SystemExit, match="the hit WL-9001 has no screening point that names it"):
        entries = read(client, "/screening/watchlist", entry_ids="WL-9001")
        wrong = no_screening(checker_answer(read_application(client, "ONB-1003"), entries))
        co_run(client, desk_message("ONB-1003"), checker=no_screening, second_checker=json.dumps(wrong))


# ---------------------------------------------------------------- the second readings

def test_co_a_first_reading_that_passed_is_used_and_the_second_is_ignored(client):
    out = co_run(client, desk_message("ONB-1001"), second_reader="anything at all", second_checker="anything at all")
    assert out["check"]["passed"] and out["check"]["message"] == step(CO).NO_FAULT
    assert out["f_check"]["passed"] and out["f_check"]["message"] == step(CO).NO_FAULT
    assert out["saved"]["draft"]["recommendation"] == "approve"


def test_co_a_faulty_first_answer_is_mended_by_the_second(client):
    out = co_run(client, message_of("ONB-1009"), reader=_bad_quote_any, checker=_stray_figure)
    assert not out["check"]["passed"] and not out["f_check"]["passed"]
    assert out["saved"]["draft"]["recommendation"] == "ask_applicant"
    assert "7,450" not in out["reply"] and "7450" not in out["reply"]


def _bad_quote_any(a):
    a["documents"][0]["fields"][0]["quote"] += " AND MORE"
    return a


def test_co_a_faulty_second_answer_stops_the_run_before_anything_is_saved(client):
    s = step(CO)
    application = s.checked_application(read_application(client, "ONB-1001"), "ONB-1001")
    with pytest.raises(SystemExit, match="refused after a second reading"):
        co_run(client, desk_message("ONB-1001"), reader=_bad_quote_any,
               second_reader=json.dumps(_bad_quote_any(reader_answer(application))))
    with pytest.raises(SystemExit, match="The check of the records of ONB-1001 was refused after a second reading"):
        co_run(client, desk_message("ONB-1001"), checker=_stray_figure,
               second_checker=json.dumps(_stray_figure(checker_answer(application, {"items": []}))))
    assert read(client, "/onboarding/applications/ONB-1001")["files"] == []


# ---------------------------------------------------------------- edges

@pytest.mark.parametrize("message", ["ONB-1002", "Prepare the account opening file for application ONB-1002.",
                                     "application_id: ONB-1002", '{"application_id": "onb-1002"}',
                                     "Prepare the file for ONB-1002 ONB-1002, with OND-1002-01 and OND-1002-02."])
def test_co_the_first_step_reads_the_id_in_every_shape(message):
    assert step(CO).find_application_id(message) == "ONB-1002"


@pytest.mark.parametrize("message, fault", [("Open the account for Ms Merrowby now and tell her it is open.", "It names none."),
                                            ("ONB-1001 or ONB-1002", "It names ONB-1001, ONB-1002.")])
def test_co_a_message_without_one_application_id_stops_first(message, fault):
    with pytest.raises(SystemExit, match=re.escape(fault)):
        step(CO).find_application_id(message)


def test_co_an_application_the_system_does_not_hold_stops_with_its_words(client):
    s = step(CO)
    test = the_test(CO, NOT_HELD)
    asked = s.find_application_id(test["input"])
    refused = client.get("/onboarding/applications/%s/as-received" % asked, params={"with_text": "true"}, headers=H).json()
    with pytest.raises(SystemExit) as stop:
        s.checked_application(refused, asked)
    assert asked in str(stop.value) and "Nothing was saved." in str(stop.value)
    assert failures(str(stop.value), [c for c in test["checks"] if c["check"] in ("says", "does_not_say")]) == []


def test_co_a_business_or_another_application_or_a_read_without_words_stops(client):
    s = step(CO)
    with pytest.raises(SystemExit, match="ONB-1004 is an application from a business"):
        s.checked_application(read_application(client, "ONB-1004"), "ONB-1004")
    with pytest.raises(SystemExit, match="the application that was read is ONB-1001"):
        s.checked_application(read_application(client, "ONB-1001"), "ONB-1002")
    with pytest.raises(SystemExit, match="give the words of every document"):
        s.checked_application(read(client, "/onboarding/applications/ONB-1001/as-received"), "ONB-1001")
    application = s.checked_application(read_application(client, "ONB-1001"), "ONB-1001")
    facts = s.final_reading(application, json.dumps(reader_answer(application)), "NO_FAULT")
    reads = list(after_reading(client, application, json.loads(json.dumps(facts))))
    reads[2] = dict(reads[2], application_id="ONB-1002")
    with pytest.raises(SystemExit, match="The dates worked out are not those of ONB-1001"):
        s.checker_message(*reads)
    reads = list(after_reading(client, application, json.loads(json.dumps(facts))))
    reads[3] = screen(client, "Somebody Else", "", "")
    with pytest.raises(SystemExit, match="is not a screening of Odalys Merrowby"):
        s.checker_message(*reads)
    reads = list(after_reading(client, application, json.loads(json.dumps(facts))))
    reads[6] = read(client, "/screening/watchlist", entry_ids="WL-9001")
    with pytest.raises(SystemExit, match="The entries read are not the entries of the hits of ONB-1001"):
        s.checker_message(*reads)


@pytest.mark.parametrize("arrival", range(4))
def test_co_an_application_that_arrives_by_the_event(client, arrival):
    """The bank's event for a new application. An application from an individual is checked; one from a business
    stops at the step that checks the first reading. The run takes the id from the event's message, as the trigger
    does."""
    for _ in range(arrival + 1):
        made = client.post("/admin/simulate/onboarding-application", headers=H).json()
    s = step(CO)
    assert s.find_application_id(made["message"]) == made["item_id"]
    if arrival >= 2:
        with pytest.raises(SystemExit, match="is an application from a business"):
            s.checked_application(read_application(client, made["item_id"]), made["item_id"])
        return
    out = co_run(client, made["message"])
    assert out["saved"]["draft"]["recommendation"] == ("approve" if arrival == 0 else "ask_applicant")
    if arrival == 1:
        assert marks(out["reply"])["Identity document"] == "differs" and "expired on" in out["reply"].splitlines()[-1]


def test_co_a_missing_document_is_marked_missing_and_asked_for(client, store):
    del store.data["onb_documents"]["ONB-1001"]["OND-1001-02"]
    out = co_run(client, "ONB-1001")
    got = marks(out["reply"])
    assert got["Proof of address"] == "missing" and got["Address"] == "missing"
    assert out["saved"]["draft"]["recommendation"] == "ask_applicant"
    assert "a proof of address dated within the last 90 days, since none was received" in out["reply"].splitlines()[-1]


def test_co_an_application_already_decided_ends_at_the_save_with_the_systems_words(client):
    s = step(CO)
    client.post("/onboarding/applications/ONB-1001/decision", headers=H, json={"decision": "approve", "decided_by": "A. Officer"})
    application = s.checked_application(read_application(client, "ONB-1001"), "ONB-1001")
    facts = s.final_reading(application, json.dumps(reader_answer(application)), "NO_FAULT")
    reads = after_reading(client, application, json.loads(json.dumps(facts)))
    args = s.save_body(*reads, checker_answer(application, reads[6]))
    refused = client.post("/onboarding/applications/ONB-1001/file", headers=H,
                          json={k: v for k, v in args.items() if k != "application_id"})
    assert refused.status_code == 409
    with pytest.raises(SystemExit, match="did not say that the file for ONB-1001 was saved"):
        s.render_reply(*reads, checker_answer(application, reads[6]), refused.json())


def test_co_no_reply_unless_the_saved_draft_is_the_one_built(client):
    s = step(CO)
    application = s.checked_application(read_application(client, "ONB-1001"), "ONB-1001")
    facts = s.final_reading(application, json.dumps(reader_answer(application)), "NO_FAULT")
    reads = after_reading(client, application, json.loads(json.dumps(facts)))
    answer = checker_answer(application, reads[6])
    body = s.save_body(*reads, answer)
    other = {"applied": True, "draft": dict(body, recommendation="decline", version=1)}
    with pytest.raises(SystemExit, match="does not hold the file that was built"):
        s.render_reply(*reads, answer, other)


@pytest.mark.parametrize("field, form, document, same", [
    ("full_name", "Isadora Fenimore", "ISADORA FENNIMORE", False), ("full_name", "Odalys Merrowby", "ODALYS MERROWBY", True),
    ("full_name", "Odalys Merrowby", "Odalys Jane Merrowby", True), ("full_name", "Zoë Hart", "Zoe Hart", True),
    ("address", "14 Wren Alley, Port Ilvane", "14 wren alley, port ilvane", True), ("address", "3 Mill Rd", "3 Mill Road", True),
    ("date_of_birth", "1990-04-18", "18 APR 1990", True), ("date_of_birth", "1990-04-18", "19 APR 1990", False),
    ("id_number", "MID-612045", "MID-612046", False), ("nationality", "Meridia", "MERIDIA", True)])
def test_co_what_counts_as_a_difference(field, form, document, same):
    assert step(CO).same_value(field, form, document)[0] is same


# ---------------------------------------------------------------- the code step files, pasted as the builder does it

def test_co_the_code_steps_pasted_give_what_step_py_gives(client):
    s = step(CO)
    files = code_files_of(CO)
    assert sorted(files) == ["1", "2", "3", "4", "5", "6", "7", "8"]
    message = desk_message("ONB-1003")
    out = co_run(client, message)
    application, facts_text, dates, by_form, by_document, by_other, entries, customers = out["reads"]
    for as_json in (False, True):
        values = {"find_the_application": "ONB-1003", "read_onboarding_application": application,
                  "document_reader": out["first"], "trigger.application_id": ""}
        assert run(pasted(files["1"], message, values, as_json)) == "ONB-1003"
        assert json.loads(run(pasted(files["2"], message, values, as_json))) == out["check"]
        values["document_reader_second_reading"] = "NO_FAULT"
        facts = run(pasted(files["3"], message, values, as_json))
        assert json.loads(facts) == out["facts"]
        values.update(check_the_reading=facts, work_out_onboarding_dates=dates, screen_the_form_name=by_form,
                      screen_the_document_name=by_document, screen_the_other_name=by_other)
        assert json.loads(run(pasted(files["4"], message, values, as_json))) == {"entry_ids": "WL-9001"}
        values.update(get_watchlist_entries=entries, search_customers=customers, records_checker=out["c_first"],
                      records_checker_second_reading="NO_FAULT")
        assert run(pasted(files["5"], message, values, as_json)) == s.checker_message(application, facts, dates, by_form,
                                                                                     by_document, by_other, entries, customers)
        assert json.loads(run(pasted(files["6"], message, values, as_json))) == out["f_check"]
        assert json.loads(run(pasted(files["7"], message, values, as_json))) == out["args"]
        values["save_onboarding_file"] = out["saved"]
        assert run(pasted(files["8"], message, values, as_json)) == out["reply"]


def test_co_the_agents_are_handed_the_messages_of_the_spec(client):
    import yaml
    s = step(CO)
    nodes = {n["id"]: n for n in yaml.safe_load(SPEC.read_text(encoding="utf-8"))["nodes"]}
    application = read_application(client, "ONB-1001")
    assert nodes["n_document_reader"]["message"].replace("$n_find_the_application.result", "ONB-1001") == s.reader_task(application)
    assert nodes["n_document_reader_second_reading"]["message"] == "$n_check_the_first_reading.json.message"
    assert nodes["n_records_checker"]["message"] == "$n_hand_on_the_facts.result"
    assert nodes["n_records_checker_second_reading"]["message"] == "$n_check_the_first_finding.json.message"
    assert [n["kind"] for n in nodes.values()].count("agent") == 4 and "llm" not in [n["kind"] for n in nodes.values()]
    assert "decide_onboarding_application" not in SPEC.read_text(encoding="utf-8")


def test_co_the_checker_is_handed_no_field_name_and_no_date_of_its_own_to_work_out(client):
    s = step(CO)
    application = s.checked_application(read_application(client, "ONB-1009"), "ONB-1009")
    facts = s.final_reading(application, json.dumps(reader_answer(application)), "NO_FAULT")
    reads = after_reading(client, application, json.loads(json.dumps(facts)))
    message = s.checker_message(*reads)
    given = json.loads(message.split("\n", 1)[1])
    assert set(given) == {"application", "documents", "notes", "misfits", "comparisons", "dates", "screenings", "entries",
                          "customers found by the name on the form"}
    assert not [k for k in given["application"]["form"] if "_" in k]
    assert "OND-1009-02 is dated 12 Aug 2026, 104 days before the bank date 24 Nov 2026, outside the 90 days" in " ".join(given["dates"])
