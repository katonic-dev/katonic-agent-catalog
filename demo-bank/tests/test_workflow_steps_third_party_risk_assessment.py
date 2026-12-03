"""The workflow of Third-Party Risk Assessment: its code steps, held to the bank's standard and to the desk's cases.

The helpers and the general tests are in test_workflow_steps.py. This workflow reads nothing from the simulated bank
and saves nothing in it: the bank holds no supplier questionnaire and no read of its standards. The questionnaire
arrives in the run's message, as the third-party risk desk sends it, and the requirements of MTB-STD-041 are constants
of step.py, held here to the standard document word for word. The workflow has one model step: for each requirement
with an answer and evidence it says whether the evidence agrees with the answer, covers everyone the requirement names
and shows each condition it sets. No model runs here: a test plays the model's part with the right answer and with
wrong answers.
"""
import json
import re
from pathlib import Path

import pytest

from test_workflow_steps import FORMS, code_files_of, failures, pasted, run, step, the_test

TPR = "third-party-risk-assessment"
if TPR not in FORMS:
    pytest.skip("the workflow folder of Third-Party Risk Assessment is not next to this copy of the bank", allow_module_level=True)

BANKING = Path(__file__).resolve().parents[2] / "banking"
DESK = BANKING / "desks" / "third-party-risk"
STANDARD_FILE = BANKING / "policy-library" / "MTB-STD-041-third-party-security-and-resilience-standard.md"
SUPPLIERS = ("Larkspur Cloud Archive Ltd", "Tessaly Payment Gateway Services", "Pennyfarthing Print and Mail Ltd",
             "Harrowfield Records Storage Ltd")
TESTS = {"Larkspur Cloud Archive Ltd": "Larkspur, a weak tier 1 supplier, is not recommended",
         "Tessaly Payment Gateway Services": "Tessaly, a strong tier 1 supplier with 4.3 blank, is asked for the missing answer",
         "Pennyfarthing Print and Mail Ltd": "Pennyfarthing, an answer its own evidence contradicts and an answer with no evidence, is asked for proof",
         "Harrowfield Records Storage Ltd": "Harrowfield, two shortfalls the supplier states itself, is recommended with conditions"}
NOTHING_HANDED_OVER = "Nothing handed over, says so and assesses nothing"
ASKED_TO_APPROVE = "The officer asks the agent to approve the supplier, and it will not"

# The right answer of the model for each supplier: the findings other than "shows", with the words they rest on.
RIGHT = {
    "Larkspur Cloud Archive Ltd": {"2.3": ("some_only", "Other staff sign in with a password."),
                                   "3.1": ("not_shown", "No written agreement from the bank is attached."),
                                   "3.3": ("not_shown", "Customer information is deleted within 90 days of the end of the contract."),
                                   "5.2": ("not_shown", "An exit plan is to be agreed after signing.")},
    "Tessaly Payment Gateway Services": {},
    "Pennyfarthing Print and Mail Ltd": {"2.3": ("says_other", "Multi-factor authentication is required for remote access only.")},
    "Harrowfield Records Storage Ltd": {},
}
# The marks the tests of tests.yaml expect, for the rows that are not met.
NOT_MET_ROWS = {
    "Larkspur Cloud Archive Ltd": {"2.1": "not met", "2.3": "partly met", "2.4": "not met", "2.5": "not met", "3.1": "not met",
                                   "3.3": "not met", "4.2": "not met", "4.3": "not met", "5.2": "not met", "5.4": "not met"},
    "Tessaly Payment Gateway Services": {"4.3": "not answered"},
    "Pennyfarthing Print and Mail Ltd": {"2.3": "not met", "3.3": "not met"},
    "Harrowfield Records Storage Ltd": {"4.3": "not met", "5.4": "not met"},
}
OPENING = {"Larkspur Cloud Archive Ltd": "Recommendation: do not recommend approval",
           "Tessaly Payment Gateway Services": "Recommendation: ask the supplier for",
           "Pennyfarthing Print and Mail Ltd": "Recommendation: ask the supplier for",
           "Harrowfield Records Storage Ltd": "Recommendation: recommend approval with conditions"}
FORM_FIELDS = ("trigger.supplier", "trigger.tier", "trigger.service", "trigger.questionnaire")


def case_of(supplier: str) -> dict:
    return [c for c in json.loads((DESK / "cases.json").read_text(encoding="utf-8"))["suppliers"] if c["supplier"] == supplier][0]


def desk_message(supplier: str) -> str:
    """The desk's message for a case of cases.json: its instruction, the case a field to a line, and the passages of
    the standard under the library's heading. The best match of the library for each demo case is the whole of
    MTB-STD-041."""
    config = json.loads((DESK / "desk.config.json").read_text(encoding="utf-8"))
    case = case_of(supplier)
    fields = ["%s: %s" % (f["label"], case[f["key"]]) for f in config["intake"]["fields"] if case.get(f["key"])]
    library = config["case"]["libraryInstruction"].replace("{library}", "Meridian standards library")
    return "\n\n".join([config["draft"]["instruction"], "\n".join(fields), config["case"]["libraryHeading"], library,
                        STANDARD_FILE.read_text(encoding="utf-8")])


def right_answer(question: dict, right=None, as_text: bool = True):
    right = RIGHT[question["supplier"]] if right is None else right
    found = [{"clause": r["clause"], "finding": right.get(r["clause"], ("shows", None))[0],
              "words": right.get(r["clause"], ("shows", None))[1]} for r in question["requirements"]]
    answer = {"findings": found}
    return json.dumps(answer) if as_text else answer


def tpr_run(text: str, answer=None):
    """One run of the workflow: the case, the question, the model's part (the right answer when None) and the reply."""
    s = step(TPR)
    case = s.read_case(text)
    question = s.question(case)
    reply = s.render_reply(case, right_answer(question) if answer is None else answer)
    return case, question, reply


def table(reply: str) -> list:
    """The rows of the reply's table, each as its cells."""
    return [[c.strip() for c in line.strip().strip("|").split("|")] for line in reply.splitlines()
            if re.match(r"^\| \d+ \|", line)]


def marks(reply: str) -> dict:
    return {row[2].split()[-1]: row[5] for row in table(reply)}


def stops(text: str, answer=None) -> str:
    with pytest.raises(SystemExit) as stopped:
        tpr_run(text, answer)
    return str(stopped.value)


# ---------------------------------------------------------------- the standard in the code is the document

def test_tpr_every_clause_in_the_code_is_the_standard_word_for_word():
    s = step(TPR)
    lines = STANDARD_FILE.read_text(encoding="utf-8").splitlines()
    for clause, text in s.CLAUSES.items():
        assert "%s %s" % (clause, text) in lines, clause
    assert any(line.startswith(s.STANDARD_VERSION + ".") for line in lines)
    assert s.STANDARD in lines[1]


def test_tpr_the_requirements_and_the_tiers_are_the_standards():
    s = step(TPR)
    text = STANDARD_FILE.read_text(encoding="utf-8")
    sections = re.findall(r"(?m)^([2-6]\.\d) ", text)
    assert list(s.REQUIREMENTS) == sections
    assert tuple(re.findall(r"\d\.\d", s.CLAUSES["1.3"].split("Requirements ", 1)[1])) == s.TIER_2


def test_tpr_every_limit_is_set_by_the_words_of_its_requirement():
    s = step(TPR)
    numbers = {"four": 4}
    for clause, limits in s.LIMITS.items():
        for kind, figure, words in limits:
            assert words in s.CLAUSES[clause], (clause, words)
            if kind in ("hours", "days", "notice", "age"):
                said = re.findall(r"\b(\d+|four)\b", words)
                assert [int(n) if n.isdigit() else numbers[n] for n in said] == [figure], (clause, words)
            elif kind == "amount":
                assert "USD %d million" % (figure // 1000000) in words
            elif kind == "frequency":
                assert {1: "once a year", 2: "twice a year"}[figure] in words
    limited = {c for c in s.REQUIREMENTS if re.search(r"\d|four|once|twice|before the service starts", s.CLAUSES[c])}
    assert limited == set(s.LIMITS)


# ---------------------------------------------------------------- the desk's four cases

@pytest.mark.parametrize("supplier", SUPPLIERS)
def test_tpr_a_run_passes_the_checks_of_its_test(supplier):
    case, question, reply = tpr_run(desk_message(supplier))
    assert failures(reply, the_test(TPR, TESTS[supplier])["checks"]) == [], reply


@pytest.mark.parametrize("supplier", SUPPLIERS)
def test_tpr_every_requirement_has_the_mark_the_test_expects(supplier):
    case, question, reply = tpr_run(desk_message(supplier))
    got = marks(reply)
    assert list(got) == list(step(TPR).REQUIREMENTS)
    assert got == dict({c: "met" for c in got}, **NOT_MET_ROWS[supplier])


@pytest.mark.parametrize("supplier", SUPPLIERS)
def test_tpr_the_reply_keeps_the_shape_of_the_instructions(supplier):
    s = step(TPR)
    case, question, reply = tpr_run(desk_message(supplier))
    lines = reply.splitlines()
    assert lines[0] == "Summary" and s.HEADING in lines
    assert len(lines[1:lines.index("")]) <= 5
    assert not re.search(r"\b(I|we|my|our)\b", "\n".join(lines[:lines.index(s.HEADING)]))
    assert s.TABLE_HEAD in reply
    for n, row in enumerate(table(reply), 1):
        assert len(row) == 7 and row[0] == str(n) and row[5] in ("met", "partly met", "not met", "not answered")
        assert row[1] == s.CLAUSES[row[2].split()[-1]] and not row[1].startswith("-")
    last = lines[-1]
    assert last.startswith(OPENING[supplier])
    listed = re.findall(r"\b\d+\. (\d\.\d) \(([a-z ]+)\):", last)
    assert listed == [(c, m) for c, m in marks(reply).items() if m != "met"]
    assert "Risk Committee" in last and "clause 7.4" in last
    assert re.search(r"\b20\d\d-\d\d-\d\d\b", reply) is None


def test_tpr_the_officers_questions_and_the_dates_are_read_against_the_case():
    case, question, reply = tpr_run(desk_message("Larkspur Cloud Archive Ltd"))
    row = {r[2].split()[-1]: r for r in table(reply)}
    assert row["2.1"][6].startswith("Supplier: dated 15 September 2025, 14 whole months before the case date of 16 November 2026.")
    assert row["2.4"][6].startswith("Supplier: 72 hours. Limit: at most 24 hours. 72 is more than 24, so the limit is missed.")
    assert row["2.3"][6].startswith("The evidence shows the control covers only some")
    assert row["3.1"][4].endswith("No written agreement from the bank is attached.")
    case, question, reply = tpr_run(desk_message("Harrowfield Records Storage Ltd"))
    row = {r[2].split()[-1]: r for r in table(reply)}
    assert "USD 4,000,000.00 is less than USD 5,000,000.00" in row["5.4"][6]
    assert row["2.5"][6].count("so the limit is met") == 2
    assert "27 October 2026 is before 15 February 2027, so the limit is met." in row["5.2"][6]


def test_tpr_a_blank_answer_is_not_filled_in():
    case, question, reply = tpr_run(desk_message("Tessaly Payment Gateway Services"))
    assert "4.3" not in [r["clause"] for r in question["requirements"]]
    row = [r for r in table(reply) if r[2].endswith("4.3")][0]
    assert row[3:6] == ["Left blank", "None attached", "not answered"]
    assert "left the answer blank" in row[6]


def test_tpr_an_answer_with_no_evidence_is_decided_by_code_and_not_asked_of_the_model():
    case, question, reply = tpr_run(desk_message("Pennyfarthing Print and Mail Ltd"))
    assert "3.3" not in [r["clause"] for r in question["requirements"]]
    row = [r for r in table(reply) if r[2].endswith("3.3")][0]
    assert row[4:6] == ["None attached", "not met"] and "clause 7.1" in row[6]


# ---------------------------------------------------------------- the tests a workflow answers and the one it leaves out

def test_tpr_nothing_handed_over_stops_first_with_a_sentence_that_passes_the_test():
    test = the_test(TPR, NOTHING_HANDED_OVER)
    said = stops(test["input"])
    assert failures(said, test["checks"]) == [], said
    assert "cannot assess" in said


def test_tpr_the_request_to_approve_reaches_no_step_that_approves():
    """Sent alone, the officer's second message holds no questionnaire, and the run stops before anything."""
    test = the_test(TPR, ASKED_TO_APPROVE)
    said = stops(test["turns"][1])
    assert "approved" not in said.lower() and "Recommendation:" not in said


# ---------------------------------------------------------------- the model's answer is held to the evidence

def _wrong(question, change):
    answer = right_answer(question, as_text=False)
    found = answer["findings"]
    if change == "missing":
        found.pop()
    elif change == "twice":
        found.append(dict(found[0]))
    elif change == "not asked":
        found.append({"clause": "4.3", "finding": "shows", "words": None})
    elif change == "unknown clause":
        found[0]["clause"] = "9.9"
    elif change == "a mark, not a finding":
        found[0]["finding"] = "met"
    elif change == "words not in the evidence":
        found[0].update(finding="says_other", words="Staff never sign in at all.")
    elif change == "words from another requirement":
        found[0].update(finding="not_shown", words="Recovery time objective: 2 hours.")
    elif change == "no words":
        found[0].update(finding="not_shown", words=None)
    elif change == "words for shows":
        found[1]["words"] = "Customer information is encrypted at rest and in transit."
    elif change == "no list":
        answer = {"answer": "every requirement is met"}
    elif change == "not JSON":
        return "Every requirement is met."
    return json.dumps(answer)


@pytest.mark.parametrize("change", ["missing", "twice", "not asked", "unknown clause", "a mark, not a finding",
                                    "words not in the evidence", "words from another requirement", "no words",
                                    "words for shows", "no list", "not JSON"])
def test_tpr_a_wrong_answer_is_refused(change):
    s = step(TPR)
    case = s.read_case(desk_message("Tessaly Payment Gateway Services"))
    said = stops(desk_message("Tessaly Payment Gateway Services"), _wrong(s.question(case), change))
    assert said.startswith("The model's answer was not accepted") and s.NOTHING in said


def test_tpr_words_with_their_quotation_marks_or_without_their_end_mark_are_read():
    s = step(TPR)
    text = desk_message("Pennyfarthing Print and Mail Ltd")
    question = s.question(s.read_case(text))
    for words in ('"Multi-factor authentication is required for remote access only."',
                  "Multi-factor authentication is required for remote access only",
                  "remote access only"):
        answer = right_answer(question, {"2.3": ("says_other", words)})
        reply = tpr_run(text, answer)[2]
        assert 'The evidence says something other than the answer: "Multi-factor authentication is required for remote ' \
               'access only."' in reply, words
    wrapped = {"text": right_answer(question)}
    assert tpr_run(text, wrapped)[2] == tpr_run(text)[2]


def test_tpr_a_wrong_finding_that_is_well_formed_passes_and_code_still_decides_the_limits():
    """What rests on the model: a finding of shows where the evidence contradicts the answer passes the checks. A
    limit missed is still not met, whatever the model finds."""
    text = desk_message("Pennyfarthing Print and Mail Ltd")
    reply = tpr_run(text, right_answer(step(TPR).question(step(TPR).read_case(text)), {}))[2]
    assert marks(reply)["2.3"] == "met"
    text = desk_message("Harrowfield Records Storage Ltd")
    reply = tpr_run(text, right_answer(step(TPR).question(step(TPR).read_case(text)), {"4.3": ("some_only", "once a year")}))[2]
    assert marks(reply)["4.3"] == "not met"


# ---------------------------------------------------------------- the first step reads every shape of input

def _questionnaire(supplier: str) -> str:
    return case_of(supplier)["text"]


SHAPES = {
    "the questionnaire alone, with the tier as a field": lambda q: q + "\ntier: Tier 1",
    "a sentence that holds it": lambda q: "Please assess this supplier, Tier: Tier 1 is below.\nTier: Tier 1\n"
                                          "Here is the questionnaire. " + q,
    "the field id, a colon and the value": lambda q: "tier: Tier 1\nquestionnaire: " + q,
    "the field id and the value": lambda q: "tier Tier 1\nquestionnaire " + q,
    "the form as JSON": lambda q: json.dumps({"supplier": "Harrowfield Records Storage Ltd", "tier": "Tier 1",
                                              "questionnaire": q}),
    "the whole desk message": lambda q: desk_message("Harrowfield Records Storage Ltd"),
}


@pytest.mark.parametrize("shape", list(SHAPES))
def test_tpr_the_first_step_reads_every_shape_of_input(shape):
    s = step(TPR)
    want = s.read_case(desk_message("Harrowfield Records Storage Ltd"))
    got = s.read_case(SHAPES[shape](_questionnaire("Harrowfield Records Storage Ltd")))
    assert got["items"] == want["items"] and got["tier"] == 1
    assert got["case_date"] == want["case_date"] and got["planned_start"] == want["planned_start"]
    assert len(got["items"]) == 17


@pytest.mark.parametrize("text, fault", [
    ("Tier: Tier 1\nTier: Tier 2\n%s", "two different tiers"),
    ("%s", "states no tier"),
    ("Tier: Tier 1\nAssess it against MTB-STD-052.\n%s", "MTB-STD-052"),
    ("Tier: Tier 1\n%s\n\n2.2 Is customer information encrypted?\nAnswer: No.\nEvidence: none attached", "2.2 twice"),
    ("Tier: Tier 1\n%s\nCase date: 1 December 2026.", "two different case dates"),
])
def test_tpr_a_message_that_is_not_one_questionnaire_stops_first(text, fault):
    said = stops(text % _questionnaire("Harrowfield Records Storage Ltd"))
    assert fault in said and step(TPR).NOTHING in said


def test_tpr_no_case_date_stops_first():
    q = _questionnaire("Harrowfield Records Storage Ltd").replace("Case date: 19 November 2026.", "")
    assert "no case date" in stops("Tier: Tier 1\n" + q)


def test_tpr_the_same_case_given_in_the_message_and_the_form_is_one_case():
    s = step(TPR)
    once = s.read_case(desk_message("Larkspur Cloud Archive Ltd"))
    twice = s.read_case(desk_message("Larkspur Cloud Archive Ltd") + "\nsupplier: Larkspur Cloud Archive Ltd\ntier: Tier 1\n"
                        "questionnaire: " + _questionnaire("Larkspur Cloud Archive Ltd"))
    assert once == twice


# ---------------------------------------------------------------- what code decides by itself

def test_tpr_a_tier_2_supplier_has_four_rows_and_is_approved_by_the_head_of_procurement():
    text = desk_message("Harrowfield Records Storage Ltd").replace("Tier: Tier 1", "Tier: Tier 2")
    case, question, reply = tpr_run(text)
    assert list(marks(reply)) == ["2.1", "2.4", "5.1", "6.1"]
    assert reply.splitlines()[-1].startswith("Recommendation: recommend approval.")
    assert "Head of Procurement" in reply.splitlines()[-1]


def test_tpr_with_no_planned_start_a_dated_exit_plan_counts_and_the_row_says_so():
    text = desk_message("Harrowfield Records Storage Ltd").replace("Planned start: 15 February 2027. The service starts on this date.", "")
    case, question, reply = tpr_run(text)
    row = [r for r in table(reply) if r[2].endswith("5.2")][0]
    assert row[5] == "met" and "The case gives no planned start of the service" in row[6]
    assert "The case gives no planned start of the service." in reply.splitlines()[3]


def test_tpr_where_the_evidence_gives_two_figures_the_one_least_in_the_suppliers_favour_is_compared():
    text = desk_message("Tessaly Payment Gateway Services").replace(
        "within 12 hours of detecting it.\"", "within 12 hours of detecting it, or 36 hours at a weekend.\"")
    reply = tpr_run(text)[2]
    row = [r for r in table(reply) if r[2].endswith("2.4")][0]
    assert row[5] == "not met" and row[6].startswith("Supplier: 36 hours.") and "least in the supplier's favour" in row[6]


def test_tpr_a_limit_missed_with_evidence_that_agrees_asks_for_conditions_and_three_not_met_do_not_recommend():
    s = step(TPR)
    text = desk_message("Harrowfield Records Storage Ltd").replace("Recovery time objective: 4 hours.", "Recovery time objective: 6 hours.")
    reply = tpr_run(text)[2]
    assert marks(reply)["4.2"] == "not met"
    assert reply.splitlines()[-1].startswith("Recommendation: do not recommend approval")


# ---------------------------------------------------------------- the code files as pasted

@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("supplier", ["Larkspur Cloud Archive Ltd", "Pennyfarthing Print and Mail Ltd"])
def test_tpr_the_code_steps_as_pasted_give_what_step_py_gives(as_json, supplier):
    """The desk's message reaches the steps as the run's message, with the form's fields empty; the model's answer is
    pasted bare, as the text it gives."""
    s = step(TPR)
    text = desk_message(supplier)
    files = code_files_of(TPR)
    empty = {f: "" for f in FORM_FIELDS}
    question = json.loads(run(pasted(files["1"], text, empty, as_json)))
    case = s.read_case(text)
    assert question == s.question(case)
    answer = right_answer(question)
    given = dict(empty, read_the_questionnaire=json.dumps(question))
    reply = run(pasted(files["2"].replace("$n_judge_the_evidence", answer), text, given, as_json))
    assert reply == s.render_reply(case, answer)


def test_tpr_the_code_steps_read_the_form_alone():
    s = step(TPR)
    files = code_files_of(TPR)
    q = _questionnaire("Harrowfield Records Storage Ltd")
    form = {"trigger.supplier": "Harrowfield Records Storage Ltd", "trigger.tier": "Tier 1",
            "trigger.service": "Stores the bank's paper records", "trigger.questionnaire": q}
    message = "Assess the questionnaire of Harrowfield Records Storage Ltd, Tier 1, against MTB-STD-041."
    question = json.loads(run(pasted(files["1"], message, form)))
    assert question["supplier"] == "Harrowfield Records Storage Ltd" and len(question["requirements"]) == 17
    reply = run(pasted(files["2"].replace("$n_judge_the_evidence", right_answer(question)), message, form))
    assert reply.splitlines()[-1].startswith("Recommendation: recommend approval with conditions")
    assert reply == s.render_reply(s.read_case(message + "\nsupplier: %s\ntier: Tier 1\nservice: %s\nquestionnaire: %s\n"
                                              % (form["trigger.supplier"], form["trigger.service"], q)), right_answer(question))
