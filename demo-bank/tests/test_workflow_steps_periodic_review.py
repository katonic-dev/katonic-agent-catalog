"""The workflow of Periodic Review: its code steps, held to this bank at bank date 2026-11-24.

The helpers and the general tests are in test_workflow_steps.py. The workflow has one model step: it reads the fresh
documents of the review and gives, for each field of the profile a document states, the value and the line it came
from. No model runs here: a test plays the model's part with the right answer and with wrong answers.
"""
import json
from pathlib import Path

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

PR = "periodic-review"
if PR not in FORMS:
    pytest.skip("the workflow folder of Periodic Review is not next to this copy of the bank", allow_module_level=True)

DESK = Path(__file__).resolve().parents[2] / "banking" / "desks" / "onboarding-and-review"
CASES = ("KYR-1001", "KYR-1002", "KYR-1003")
NOTHING = "Nothing was saved."
TESTS = {"KYR-1001": "Bank connected, nothing has changed, sign-off only",
         "KYR-1002": "Bank connected, a new address and a new occupation, same rating",
         "KYR-1003": "Bank connected, a new owner in a higher-risk country, the rating change waits for approval"}
RATING = {"KYR-1001": "standard", "KYR-1002": "standard", "KYR-1003": "high"}

# The right answer of the model for each document: (field, value, the start of the line it is on, share, country).
RIGHT = {
    "KYD-1001-01": [("name", "Cassius Dunmore", "Surname and given names"), ("date_of_birth", "1965-09-04", "Date of birth"),
                    ("nationality", "Meridia", "Nationality"), ("id_number", "MID-021947", "Identity number")],
    "KYD-1001-02": [("name", "Cassius Dunmore", "Account holder"), ("address", "5 Thistledown Mews, Port Ilvane, Meridia", "Supply address")],
    "KYD-1002-01": [("name", "Leopold Fenwick-Aral", "Account holder"), ("address", "22 Barley Mill Lane, Tallowby, Meridia", "Supply address")],
    "KYD-1002-02": [("name", "Leopold Fenwick-Aral", "Subject"), ("occupation", "self-employed building surveyor", "This letter confirms"),
                    ("employer", "no employer", "This letter confirms")],
    "KYD-1003-01": [("name", "Orchard Lane Dental Group", "Company name"), ("registration_number", "XM-REG-007168", "Registration number"),
                    ("address", "30 Orchard Lane, Tallowby, Meridia", "Registered address"), ("activity", "dental clinics", "Main activity"),
                    ("director", "Ottoline Brackenridge", "Ottoline Brackenridge, director"),
                    ("director", "Hamish Brackenridge", "Hamish Brackenridge, director"),
                    ("owner", "Ottoline Brackenridge", "Ottoline Brackenridge (person", 40, "Meridia"),
                    ("owner", "Hamish Brackenridge", "Hamish Brackenridge (person", 30, "Meridia"),
                    ("owner", "Tavish Orrelby", "Tavish Orrelby (person", 30, "Kharnovia")],
    "KYD-1003-02": [("name", "Orchard Lane Dental Group", "Company:"),
                    ("owner", "Ottoline Brackenridge", "Ottoline Brackenridge: person", 40, "Meridia"),
                    ("owner", "Hamish Brackenridge", "Hamish Brackenridge: person", 30, "Meridia"),
                    ("owner", "Tavish Orrelby", "Tavish Orrelby: person", 30, "Kharnovia")],
}


def desk_message(review_id: str) -> str:
    """The desk's message for a case of cases.json: the instruction for the Periodic review kind, then the case."""
    config = json.loads((DESK / "desk.config.json").read_text(encoding="utf-8"))
    case = [c for c in json.loads((DESK / "cases.json").read_text(encoding="utf-8"))["cases"] if c["reference"] == review_id][0]
    return config["routing"]["kinds"][case["kind"]]["instruction"] + "\n\n" + case["text"]


def reads(client, review_id: str, message: str = ""):
    """Steps 2 to 7 of workflow/README.md: the review, its documents and the question."""
    s = step(PR)
    asked = s.find_review_id(message or desk_message(review_id))
    review = read(client, "/onboarding/reviews/%s" % asked)
    ids = s.checked_review(review, asked)
    documents = [read(client, "/onboarding/reviews/%s/documents/%s" % (asked, ids[k])) for k in ("document_one", "document_two")]
    return review, documents, s.prepare(review, documents)


def answer_for(question: dict, right: dict = None, as_text: bool = True):
    """The model's answer, built from (field, value, line start[, share, country]) for each document."""
    right = right or RIGHT
    docs = []
    for d in question["documents"]:
        values = []
        for given in right[d["document_id"]]:
            field, value, start = given[:3]
            line = [x for x in d["lines"] if x.startswith(start)][0]
            item = {"field": field, "value": value, "line": line}
            if field == "owner":
                item.update(percent=given[3], country=given[4])
            values.append(item)
        docs.append({"document_id": d["document_id"], "values": values})
    answer = {"review_id": question["review_id"], "documents": docs}
    return json.dumps(answer) if as_text else answer


def screen(client, args: dict) -> list:
    """The four screening steps."""
    out = []
    for n in ("one", "two", "three", "four"):
        body = {"name": args["name_" + n], "date_of_birth": args["date_of_birth_" + n], "country": args["country_" + n]}
        answer = client.post("/screening/search", json=body, headers=H)
        assert answer.status_code == 200, answer.text
        out.append(answer.json())
    return out


def pr_run(client, review_id: str, answer=None, message: str = "", right: dict = None):
    """One run of the workflow on this bank, with the model's part played by answer (the right one when None)."""
    s = step(PR)
    review, documents, question = reads(client, review_id, message)
    answer = answer if answer is not None else answer_for(question, right)
    judged = s.check_answer(review, documents, answer)
    screens = screen(client, json.loads(json.dumps(s.screen_names(review, documents, judged))))
    args = json.loads(json.dumps(s.save_body(review, documents, judged, screens)))
    saved = save(client, "/onboarding/reviews/%s/profile-draft" % review_id, args, "review_id")
    return (review, documents), judged, screens, args, saved, s.render_reply(review, documents, judged, screens, saved)


def table(reply: str) -> list:
    """The rows of the table, without its heading."""
    return [[cell.strip() for cell in line.strip("|").split("|")] for line in reply.splitlines() if line.startswith("| ")][1:]


@pytest.mark.parametrize("review_id", CASES)
def test_pr_a_run_on_the_desks_message_passes_the_checks_of_its_test(client, review_id):
    test = the_test(PR, TESTS[review_id])
    *_, args, saved, reply = pr_run(client, review_id)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    after = read(client, "/onboarding/reviews/%s" % review_id)
    assert holds and record_holds(after[holds[0]["items"]], holds[0]) == []
    assert after["status"] == "open" and after["completion"] is None and len(after["profile_drafts"]) == 1
    assert args["proposed_risk_rating"] == RATING[review_id] and after["risk_rating"] == "standard"


@pytest.mark.parametrize("review_id", CASES)
def test_pr_the_reply_keeps_the_shape_the_desk_reads(client, review_id):
    *_, args, saved, reply = pr_run(client, review_id)
    lines = reply.splitlines()
    assert lines[0] == "Summary" and lines[1].startswith("Customer: ") and lines[2].startswith("Changes: ")
    assert lines[3].startswith("Screening: ") and lines[4].startswith("Risk rating: ") and lines[5].startswith("Not covered by a fresh document: ")
    assert lines[6].startswith("Saved: version 1 of the refreshed profile") and lines[7] == ""
    assert lines[8] == "Draft file. For the onboarding officer. Not issued."
    assert "| # | Item | Checked against | The file shows | Source | Mark | Note |" in lines
    rows = table(reply)
    assert [int(r[0]) for r in rows] == list(range(1, len(rows) + 1))
    assert all(len(r) == 7 for r in rows) and {r[5] for r in rows} <= {"agrees", "changed", "missing", "needs a person"}
    assert all(not r[1].startswith("-") for r in rows) and rows[-1][1] == "Risk rating"
    assert lines[-2] == "" and lines[-1].startswith("Proposal: ")
    assert args["drafted_by"] == "Periodic Review (workflow form)"
    for bad in ("_", "2026-1", "1965-", "mid-0", "days ago", " i ", "has been signed off", "is now complete", chr(0x2014)):
        assert bad not in reply.lower(), bad


def test_pr_nothing_changed_gives_each_field_and_the_age_of_the_proof_of_address(client):
    *_, args, saved, reply = pr_run(client, "KYR-1001")
    rows = table(reply)
    assert [(r[1], r[5]) for r in rows] == [("Name", "agrees"), ("Date of birth", "agrees"), ("Nationality", "agrees"),
                                             ("Identity number", "agrees"), ("Address", "agrees"), ("Proof of address", "agrees"),
                                             ("Screening of Cassius Dunmore, the customer", "agrees"), ("Risk rating", "agrees")]
    assert rows[0][4] == "KYD-1001-01, line 4 (Surname and given names); KYD-1001-02, line 3 (Account holder)"
    assert rows[1][2] == "Profile the bank holds: 4 Sep 1965" and rows[3][3] == "ending 1947"
    assert rows[5][3] == "dated 22 Oct 2026, 33 days old" and rows[5][4] == "KYD-1001-02"
    assert rows[6][6] == "Screened by name, date of birth and nationality. No entry of the list scores as a hit."
    lines = reply.splitlines()
    assert lines[2] == "Changes: none." and lines[3] == "Screening: no hit for Cassius Dunmore."
    assert lines[5] == "Not covered by a fresh document: occupation, employer and source of funds."
    assert lines[-1] == "Proposal: approve the refreshed profile for the reviewer's sign-off, nothing changed."
    assert args["changes"] == [] and args["unchanged_fields"] == ["name", "date of birth", "nationality", "identity number", "address"]


def test_pr_a_new_address_and_occupation_are_changes_with_their_documents(client):
    *_, args, saved, reply = pr_run(client, "KYR-1002")
    rows = {r[1]: r for r in table(reply)}
    assert rows["Address"][2:6] == ["Profile the bank holds: 8 Kestrel Hill, Marlow Reach, Meridia", "22 Barley Mill Lane, Tallowby, Meridia",
                                    "KYD-1002-01, line 4 (Supply address)", "changed"]
    assert rows["Occupation"][2:6] == ["Profile the bank holds: Quantity surveyor", "self-employed building surveyor", "KYD-1002-02, line 5", "changed"]
    assert "KYD-1002-02 says: This letter confirms that Leopold Fenwick-Aral is registered" in rows["Occupation"][6]
    assert "trading on their own account since 17 Jun 2026." in rows["Occupation"][6]
    assert rows["Employer"][3] == "no employer" and rows["Employer"][5] == "changed"
    assert [c["field"] for c in args["changes"]] == ["address", "occupation", "employer"]
    assert args["changes"][0] == {"field": "address", "old_value": "8 Kestrel Hill, Marlow Reach, Meridia",
                                  "new_value": "22 Barley Mill Lane, Tallowby, Meridia", "source_document_id": "KYD-1002-01"}
    assert reply.splitlines()[5] == "Not covered by a fresh document: date of birth, nationality, identity number and source of funds."
    assert reply.splitlines()[-1] == ("Proposal: approve the refreshed profile for the reviewer's sign-off, with the changes to address, "
                                      "occupation and employer.")


def test_pr_a_new_owner_in_a_higher_risk_country_sends_the_rating_for_approval(client):
    *_, screens, args, saved, reply = pr_run(client, "KYR-1003")
    rows = {r[1]: r for r in table(reply)}
    assert rows["Owner Ottoline Brackenridge"][2:6] == ["Profile the bank holds: 55 percent, Meridia", "40 percent, Meridia",
                                                        "KYD-1003-01, line 14; KYD-1003-02, line 6", "changed"]
    assert rows["Owner Ottoline Brackenridge"][6] == "The share changed from 55 percent to 40 percent. The officer checks the change before sign-off."
    assert rows["Owner Hamish Brackenridge"][3] == "30 percent, Meridia"
    tavish = rows["Owner Tavish Orrelby"]
    assert tavish[2:4] == ["Profile the bank holds: not an owner", "30 percent, Kharnovia"] and tavish[5] == "needs a person"
    assert tavish[6].startswith("A new owner of 30 percent") and "enhanced checks" in tavish[6]
    assert rows["Directors"][5] == "agrees" and rows["Registration number"][5] == "agrees"
    assert [r for r in rows if r.startswith("Screening of")] == ["Screening of Orchard Lane Dental Group, the company",
                                                                 "Screening of Ottoline Brackenridge, owner of 40 percent",
                                                                 "Screening of Hamish Brackenridge, owner of 30 percent",
                                                                 "Screening of Tavish Orrelby, owner of 30 percent"]
    assert [s["query"]["name"] for s in screens] == ["Orchard Lane Dental Group", "Ottoline Brackenridge", "Hamish Brackenridge", "Tavish Orrelby"]
    assert rows["Risk rating"][3:6] == ["proposed: high", "The bank's rule on higher-risk countries, in review KYR-1003", "needs a person"]
    assert args["proposed_risk_rating"] == "high" and "Tavish Orrelby, an owner of 30 percent, is in Kharnovia" in args["rating_reason"]
    assert [c["field"] for c in args["changes"]] == ["owner Ottoline Brackenridge", "owner Hamish Brackenridge", "owner Tavish Orrelby"]
    assert reply.splitlines()[-1] == ("Proposal: send the rating change for approval: high, from standard, because Tavish Orrelby, an owner "
                                      "of 30 percent, is in Kharnovia. A named person must approve the change before the review is completed.")


@pytest.mark.parametrize("answer, fault", [
    ("The documents agree with the profile.", "it is not one JSON object with a list of documents"),
    (lambda a: dict(a, review_id="KYR-1001"), "it names review KYR-1001"),
    (lambda a: dict(a, documents=a["documents"][:1]), "it does not answer KYD-1002-02"),
    (lambda a: dict(a, documents=a["documents"] + a["documents"][:1]), "it answers KYD-1002-01 twice"),
    (lambda a: dict(a, documents=[dict(a["documents"][0], document_id="KYD-1001-02")] + a["documents"][1:]),
     "KYD-1001-02, which is not a fresh document of KYR-1002"),
    (lambda a: dict(a, documents=[dict(a["documents"][0], values=a["documents"][0]["values"] + [
        {"field": "risk rating", "value": "standard", "line": "Payment status: paid by direct debit."}])] + a["documents"][1:]),
     'the field "risk rating" of KYD-1002-01 is not one of the list'),
    (lambda a: dict(a, documents=a["documents"][:1] + [dict(a["documents"][1], values=[
        {"field": "occupation", "value": "building surveyor", "line": "He works as a building surveyor."}])]),
     "the line given for occupation in KYD-1002-02 is not a line of the document"),
    (lambda a: dict(a, documents=a["documents"][:1] + [dict(a["documents"][1], values=[
        dict(a["documents"][1]["values"][1], value="chartered building surveyor")])]),
     "the value given for occupation in KYD-1002-02 is not in its line"),
    (lambda a: dict(a, documents=[dict(a["documents"][0], values=[dict(a["documents"][0]["values"][1], value="22 Barley Mill Lane")])]
                    + a["documents"][1:]),
     "the value of address in KYD-1002-01 is not the whole of what follows the label of its line"),
    (lambda a: dict(a, documents=[dict(a["documents"][0], values=a["documents"][0]["values"] * 2)] + a["documents"][1:]),
     "KYD-1002-01 gives name twice"),
    (lambda a: dict(a, documents=[dict(a["documents"][0], values=[])] + a["documents"][1:]), "it gives no value from KYD-1002-01"),
    (lambda a: dict(a, documents=[dict(a["documents"][0], values="none")] + a["documents"][1:]), '"values" of KYD-1002-01 is not a list'),
], ids=["not JSON", "another review", "a document left out", "a document twice", "a document not of the review", "a field outside the list",
        "a line not in the document", "a value not in its line", "part of a labelled value", "a field twice", "no value", "not a list"])
def test_pr_a_wrong_answer_is_refused_and_nothing_is_saved(client, answer, fault):
    s = step(PR)
    review, documents, question = reads(client, "KYR-1002")
    given = answer(answer_for(question, as_text=False)) if callable(answer) else answer
    with pytest.raises(SystemExit) as stop:
        s.check_answer(review, documents, json.dumps(given) if isinstance(given, dict) else given)
    said = str(stop.value)
    assert said.startswith("The model's answer was not accepted: ") and fault in said and said.endswith(NOTHING), said
    assert read(client, "/onboarding/reviews/KYR-1002")["profile_drafts"] == []


@pytest.mark.parametrize("change, fault", [
    (lambda o: dict(o, percent=45), "the share of Tavish Orrelby in KYD-1003-01 is not a number of its line"),
    (lambda o: dict(o, country="Meridia"), "the country of Tavish Orrelby in KYD-1003-01 is not in its line"),
], ids=["a share not in the line", "a country not in the line"])
def test_pr_an_owner_is_held_to_the_line_and_the_shares_to_100(client, change, fault):
    s = step(PR)
    review, documents, question = reads(client, "KYR-1003")
    answer = answer_for(question, as_text=False)
    answer["documents"][0]["values"][8] = change(answer["documents"][0]["values"][8])
    with pytest.raises(SystemExit) as stop:
        s.check_answer(review, documents, answer)
    assert fault in str(stop.value)
    answer = answer_for(question, as_text=False)
    del answer["documents"][1]["values"][3]
    with pytest.raises(SystemExit) as stop:
        s.check_answer(review, documents, answer)
    assert "the owners of KYD-1003-02 add up to 70 percent, not 100 percent" in str(stop.value)


def test_pr_a_value_copied_with_an_end_mark_and_in_other_letters_is_the_documents(client):
    s = step(PR)
    review, documents, question = reads(client, "KYR-1002")
    answer = answer_for(question, as_text=False)
    answer["documents"][0]["values"][1]["value"] = "22 BARLEY MILL LANE, TALLOWBY, MERIDIA."
    answer["documents"][1]["values"][2]["line"] = answer["documents"][1]["values"][2]["line"].rstrip(".")
    judged = s.check_answer(review, documents, {"text": json.dumps(answer)})
    assert judged["documents"][0]["values"]["address"]["value"] == "22 Barley Mill Lane, Tallowby, Meridia"


def test_pr_documents_that_disagree_choose_neither(client):
    """What still rests on the model is which values it gives; where two documents give two values code chooses neither."""
    right = dict(RIGHT, **{"KYD-1003-02": [("name", "Orchard Lane Dental Group", "Company:"),
                                           ("owner", "Ottoline Brackenridge", "Ottoline Brackenridge: person", 40, "Meridia"),
                                           ("owner", "Hamish Brackenridge", "Hamish Brackenridge: person", 30, "Meridia"),
                                           ("owner", "Tavish Orrelby", "Tavish Orrelby: person", 30, "")]})
    *_, args, saved, reply = pr_run(client, "KYR-1003", right=right)
    rows = {r[1]: r for r in table(reply)}
    assert rows["Owner Tavish Orrelby"][5] == "needs a person"
    assert "Tavish Orrelby" in reply.splitlines()[-1]


def test_pr_an_old_proof_of_address_is_not_accepted_and_the_customer_is_asked(client, store):
    store.data["kyc_documents"]["KYR-1002"]["KYD-1002-01"]["document_date"] = "2026-07-01"
    *_, args, saved, reply = pr_run(client, "KYR-1002")
    rows = {r[1]: r for r in table(reply)}
    assert "Address" not in rows
    assert rows["Proof of address"][3:6] == ["dated 1 Jul 2026, 146 days old", "KYD-1002-01", "missing"]
    assert reply.splitlines()[-1] == "Proposal: ask the customer for 1. a proof of address dated within the last 90 days."
    assert [c["field"] for c in args["changes"]] == ["occupation", "employer"]


@pytest.mark.parametrize("message, found", [
    ("KYR-1001", "KYR-1001"),
    ("Draft the refreshed profile for periodic review KYR-1001.", "KYR-1001"),
    ("review_id: KYR-1001", "KYR-1001"),
    ("review_id KYR-1001", "KYR-1001"),
    ('{"review_id": "KYR-1001"}', "KYR-1001"),
    ("Review KYR-1001. KYR-1001", "KYR-1001"),
    ("review kyr-1001", "KYR-1001"),
], ids=["the bare id", "a sentence", "field: value", "field value", "the form as JSON", "the same id twice", "lower case"])
def test_pr_the_first_step_reads_every_shape_of_input(message, found):
    assert step(PR).find_review_id(message) == found


@pytest.mark.parametrize("review_id", CASES)
def test_pr_the_first_step_takes_the_review_from_the_whole_desk_message(review_id):
    message = desk_message(review_id)
    assert "Review: %s" % review_id in message
    assert step(PR).find_review_id(message) == review_id


@pytest.mark.parametrize("message, fault", [("Draft the refreshed profile for Cassius Dunmore.", "It names none."),
                                            ("Compare KYR-1001 with KYR-1002.", "It names KYR-1001, KYR-1002.")])
def test_pr_a_message_without_one_review_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(PR).find_review_id(message)
    assert fault in str(stop.value) and str(stop.value).endswith(NOTHING)


def test_pr_a_review_the_system_does_not_hold_ends_at_the_read(client):
    """The test of tests.yaml with KYR-9999: the Tool step's read fails with the system's own words, before the model
    and before any save."""
    test = the_test(PR, "Bank connected, a review the system does not hold")
    assert step(PR).find_review_id(test["input"]) == "KYR-9999"
    answer = client.get("/onboarding/reviews/KYR-9999", headers=H)
    assert answer.status_code == 404 and "No review with id KYR-9999" in answer.text
    assert failures(answer.json()["detail"], test["checks"]) == []


def test_pr_another_review_or_a_completed_one_stops(client):
    s = step(PR)
    with pytest.raises(SystemExit) as stop:
        s.checked_review(read(client, "/onboarding/reviews/KYR-1001"), "KYR-1002")
    assert "The message names KYR-1002 and the review that was read is KYR-1001." in str(stop.value)
    *_, saved, _ = pr_run(client, "KYR-1001")
    assert client.post("/onboarding/reviews/KYR-1001/complete", json={"signed_off_by": "Reviewer"}, headers=H).status_code == 200
    with pytest.raises(SystemExit) as stop:
        s.checked_review(read(client, "/onboarding/reviews/KYR-1001"), "KYR-1001")
    assert "gives review KYR-1001 as completed" in str(stop.value)


def test_pr_documents_that_are_not_the_reviews_stop_before_the_model(client):
    s = step(PR)
    review, documents, _ = reads(client, "KYR-1001")
    other = read(client, "/onboarding/reviews/KYR-1002/documents/KYD-1002-01")
    with pytest.raises(SystemExit) as stop:
        s.prepare(review, [documents[0], other])
    assert "A document that was read is not a fresh document of KYR-1001" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.prepare(review, [documents[0], documents[0]])
    assert "The documents that were read are not the fresh documents of KYR-1001" in str(stop.value)


def test_pr_a_screening_of_another_name_stops_before_the_save(client):
    s = step(PR)
    review, documents, question = reads(client, "KYR-1001")
    judged = s.check_answer(review, documents, answer_for(question))
    screens = screen(client, s.screen_names(review, documents, judged))
    screens[0] = client.post("/screening/search", json={"name": "Wynn Castellano"}, headers=H).json()
    with pytest.raises(SystemExit) as stop:
        s.save_body(review, documents, judged, screens)
    assert "Screening 1 that was read is not the screening of Cassius Dunmore" in str(stop.value)


def test_pr_a_hit_is_for_the_officer(client):
    """No review of the starting data has a hit. A hit, as the screening service gives it, is a row that needs a person."""
    s = step(PR)
    review, documents, question = reads(client, "KYR-1001")
    judged = s.check_answer(review, documents, answer_for(question))
    screens = screen(client, s.screen_names(review, documents, judged))
    screens[0]["items"] = [{"entry_id": "WL-9001", "name": "Cassius Dunmore", "category": "sanctions", "score": 100,
                            "date_of_birth": "differs", "nationality": "unknown"}]
    args = s.save_body(review, documents, judged, screens)
    saved = save(client, "/onboarding/reviews/KYR-1001/profile-draft", args, "review_id")
    reply = s.render_reply(review, documents, judged, screens, saved)
    row = [r for r in table(reply) if r[1].startswith("Screening of")][0]
    assert row[3] == "1 hit: WL-9001, Cassius Dunmore, score 100" and row[5] == "needs a person"
    assert "WL-9001, date of birth differs, nationality not known" in row[6]
    assert reply.splitlines()[-1].endswith("The screening hit on Cassius Dunmore is for the officer to decide first.")


def test_pr_a_completed_review_is_refused_by_the_save_with_the_systems_words(client):
    s = step(PR)
    review, documents, question = reads(client, "KYR-1001")
    judged = s.check_answer(review, documents, answer_for(question))
    screens = screen(client, s.screen_names(review, documents, judged))
    body = s.save_body(review, documents, judged, screens)
    assert client.post("/onboarding/reviews/KYR-1001/profile-draft", json={k: v for k, v in body.items() if k != "review_id"},
                       headers=H).status_code == 200
    assert client.post("/onboarding/reviews/KYR-1001/complete", json={"signed_off_by": "Reviewer"}, headers=H).status_code == 200
    answer = client.post("/onboarding/reviews/KYR-1001/profile-draft", json={k: v for k, v in body.items() if k != "review_id"}, headers=H)
    assert answer.status_code == 409 and "already completed" in answer.text
    with pytest.raises(SystemExit) as stop:
        s.render_reply(review, documents, judged, screens, answer.json())
    assert "did not say that the refreshed profile of KYR-1001 was saved" in str(stop.value)


def test_pr_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(PR)
    (review, documents), judged, screens, args, saved, _ = pr_run(client, "KYR-1003")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposed_risk_rating"] = "standard"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(review, documents, judged, screens, changed)
    assert "does not hold the refreshed profile that was built" in str(stop.value)


@pytest.mark.parametrize("arrival", [1, 2])
def test_pr_a_review_that_arrives_by_the_event_is_drafted(client, arrival):
    """Not tests of tests.yaml: a review the bank adds with POST /admin/simulate/kyc-review has one fresh document, which
    both document steps read. A new address is a change; a new owner in Kharnovia sends the rating for approval."""
    for _ in range(arrival + 1):
        made = client.post("/admin/simulate/kyc-review", headers=H).json()
    rid = made["item_id"]
    s = step(PR)
    review, documents, question = reads(client, rid, "Draft the refreshed profile for periodic review %s." % rid)
    assert documents[0] == documents[1] and len(question["documents"]) == 1
    lines = question["documents"][0]["lines"]
    did = question["documents"][0]["document_id"]
    if arrival == 1:
        right = {did: [("address", [x for x in lines if x.startswith("Supply address: ")][0][len("Supply address: "):], "Supply address")]}
    else:
        owners = [x for x in lines if ": person, " in x]
        right = {did: [("owner", x.split(":")[0], x, int(x.split(", ")[-1].split()[0]), x.split(", ")[1]) for x in owners]}
    *_, args, saved, reply = pr_run(client, rid, answer_for(question, right), "Draft the refreshed profile for periodic review %s." % rid)
    assert reply.splitlines()[-1].startswith({1: "Proposal: approve the refreshed profile for the reviewer's sign-off, with the changes to address",
                                              2: "Proposal: send the rating change for approval: high"}[arrival]), reply


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("review_id", ["KYR-1002", "KYR-1003"])
def test_pr_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, review_id):
    """The model's answer is pasted bare, as the text it gives; the outputs of the Tool steps as Python values, or as JSON."""
    s = step(PR)
    message = desk_message(review_id)
    files = code_files_of(PR)
    assert run(pasted(files["1"], "", {"trigger.review_id": review_id}, as_json)) == review_id
    found = run(pasted(files["1"], message, {}, as_json))
    assert found == review_id
    review = read(client, "/onboarding/reviews/%s" % found)
    ids = json.loads(run(pasted(files["2"], message, {"get_kyc_review": review, "find_the_review": found}, as_json)))
    assert ids == s.checked_review(review, review_id)
    documents = [read(client, "/onboarding/reviews/%s/documents/%s" % (found, ids[k])) for k in ("document_one", "document_two")]
    given = {"get_kyc_review": review, "get_document_one": documents[0], "get_document_two": documents[1]}
    question = json.loads(run(pasted(files["3"], message, given, as_json)))
    assert question == s.prepare(review, documents)
    answer = answer_for(question)
    args = json.loads(run(pasted(files["4"].replace("$n_read_the_documents", answer), message, given, as_json)))
    judged = s.check_answer(review, documents, answer)
    assert args == s.screen_names(review, documents, judged)
    screens = screen(client, args)
    given.update({"screen_" + n: screens[i] for i, n in enumerate(("one", "two", "three", "four"))})
    body = json.loads(run(pasted(files["5"].replace("$n_read_the_documents", answer), message, given, as_json)))
    assert body == s.save_body(review, documents, judged, screens)
    saved = save(client, "/onboarding/reviews/%s/profile-draft" % review_id, body, "review_id")
    reply = run(pasted(files["6"].replace("$n_read_the_documents", answer), message, dict(given, save_refreshed_profile=saved), as_json))
    assert reply == s.render_reply(review, documents, judged, screens, saved)
