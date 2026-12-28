"""Marketing, part 10: the proposal requests, the library of approved answers and the proposal drafts; the case study
requests with their interview notes, outcome figures and quotes and the case study drafts; the FAQ requests with their
buyer questions and the answer drafts. Every right answer of SCENARIOS.md: each planted case, each case that must not
fire and each refusal."""
import json
import re
import time
from pathlib import Path

from company_demo.systems import marketing_enablement
from conftest import H

P = "/marketing"
NOTHING = ("Nothing here publishes, posts, schedules or sends anything, and nothing changes a budget or a consent record. "
           "A named person decides.")


def get(client, path, status=200):
    r = client.get(P + path, headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(P + path, headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def changed(client):
    return client.get("/admin/changes", headers=H).json()


# ------------------------------------------------------------------ proposal answers
# id: (customer, questions, can be answered, for review only, no source, in full, cautions)
PROPOSALS = {"RFP-6401": ("Weybourne Academies", 6, [1, 2, 3, 4, 5, 6], [], [], True, 1),
             "RFP-6402": ("Hallam Water Services", 6, [1, 2, 4, 6], [], [3, 5], False, 3),
             "RFP-6403": ("Easterby Housing Trust", 4, [1, 3, 4], [2], [], False, 1)}
# id: (topic, approved on, age in days, standing)
ANSWERS = {"APA-6501": ("standards", "2026-04-14", 230, "current"),
           "APA-6502": ("installation method", "2026-03-03", 272, "current"),
           "APA-6503": ("maintenance booking", "2026-06-22", 161, "current"),
           "APA-6504": ("commissioning", "2026-06-22", 161, "current"),
           "APA-6505": ("quality inspection", "2025-10-02", 424, "stale"),
           "APA-6506": ("health and safety", "2025-11-30", 365, "current"),
           "APA-6507": ("delivery", "2026-01-12", 322, "withdrawn"),
           "APA-6508": ("delivery", "2026-09-01", 90, "current"),
           "APA-6509": ("the company", "2026-02-02", 301, "current")}


def test_the_proposal_requests_with_what_can_be_answered(client):
    r = get(client, "/proposal-requests")
    assert r["count"] == 3 and r["sentence"] == "Looked for: everything. Found 3."
    for x in r["items"]:
        assert (x["customer"], x["questions_held"], x["questions_that_can_be_answered"], x["questions_for_review_only"],
                x["questions_with_no_source"], x["can_be_answered_in_full"], x["cautions"]) == PROPOSALS[x["id"]], x["id"]
    assert [(x["id"], x["due_on"], x["days_to_due"]) for x in r["items"]] == [
        ("RFP-6401", "2026-12-14", 14), ("RFP-6402", "2026-12-15", 15), ("RFP-6403", "2026-12-16", 16)]
    assert [x["id"] for x in get(client, "/proposal-requests?can_be_answered_in_full=false")["items"]] == [
        "RFP-6402", "RFP-6403"]
    assert [x["id"] for x in get(client, "/proposal-requests?product_id=prd-1707")["items"]] == ["RFP-6401"]
    assert get(client, "/proposal-requests?product_id=PRD-1709")["sentence"] == (
        "Looked for: product PRD-1709. The marketing system holds no proposal request that matches.")


def test_a_request_that_can_be_answered_in_full(client):
    r = get(client, "/proposal-requests/rfp-6401")
    assert r["sentence"] == "RFP-6401, Weybourne Academies: 6 questions; 6 can be answered. Due 14 Dec 2026. 1 caution."
    assert [(q["number"], q["topic"], q["standing"], q["sources_usable"], q["sources_for_review_only"])
            for q in r["questions"]] == [
        (1, "maintenance booking", "can be answered", ["APA-6503"], []),
        (2, "installation method", "can be answered", ["APA-6502"], []),
        (3, "commissioning", "can be answered", ["APA-6504"], []),
        (4, "health and safety", "can be answered", ["APA-6506"], []),
        (5, "delivery", "can be answered", ["APA-6508"], ["APA-6507"]),
        (6, "plan for a single site", "can be answered", ["PFT-9108"], [])]
    assert r["cautions"] == ["Question 5 can be answered from APA-6508. APA-6507 is withdrawn and is not the answer to "
                             "use (PRA-2)."]
    assert r["questions"][5]["records"] == [{"id": "PFT-9108", "kind": "product fact",
                                             "text": "The plan for a single site covers two planned visits a year.",
                                             "standing": "usable", "usable": True, "why_not": None}]
    assert r["can_be_answered_in_full"] is True and r["drafts"] == []
    assert r["requested_by_named"] == "Bersaba Nankivell (EMP-3260)"


def test_two_questions_with_no_source(client):
    r = get(client, "/proposal-requests/RFP-6402")
    assert r["sentence"] == ("RFP-6402, Hallam Water Services: 6 questions; 4 can be answered, 2 with no source (questions "
                             "3 and 5). Due 15 Dec 2026. 3 cautions.")
    assert r["questions_with_no_source"] == [3, 5] and r["questions_for_review_only"] == []
    assert [(q["number"], q["standing"], q["sources_usable"]) for q in r["questions"]] == [
        (1, "can be answered", ["APA-6501"]), (2, "can be answered", ["MCL-7201"]), (3, "no source", []),
        (4, "can be answered", ["MCL-7203"]), (5, "no source", []), (6, "can be answered", ["APA-6508"])]
    assert r["questions"][2]["text"] == "Are the fittings approved for drinking water?"
    assert r["questions"][2]["sentence"] == (
        "Question 3 has no source: no approved answer, claim or product fact bears on it. It is listed as unanswered and "
        "no answer is made up (PRA-3).")
    assert r["questions"][1]["records"][0]["kind"] == "claim" and r["questions"][1]["records"][0]["usable"] is True
    assert r["cautions"][:2] == [r["questions"][2]["sentence"], r["questions"][4]["sentence"]]


def test_a_question_whose_only_answer_is_stale(client):
    r = get(client, "/proposal-requests/RFP-6403")
    assert r["sentence"] == ("RFP-6403, Easterby Housing Trust: 4 questions; 3 can be answered, 1 only from a stale or "
                             "withdrawn answer (question 2). Due 16 Dec 2026. 1 caution.")
    q = r["questions"][1]
    assert (q["standing"], q["sources_usable"], q["sources_for_review_only"]) == (
        "only a stale or withdrawn answer", [], ["APA-6505"])
    assert q["approved_answers"][0]["age_days"] == 424 and q["approved_answers"][0]["standing"] == "stale"
    assert r["cautions"] == ["Question 2: the only answer on file is APA-6505, stale. An answer that rests on it is marked "
                             "for review (PRA-2)."]


def test_the_library_of_approved_answers_with_the_stale_and_the_withdrawn(client):
    r = get(client, "/approved-answers")
    assert {x["id"]: (x["topic"], x["approved_on"], x["age_days"], x["standing"]) for x in r["items"]} == ANSWERS
    assert [x["id"] for x in r["items"] if not x["usable_as_it_stands"]] == ["APA-6505", "APA-6507"]
    assert [x["id"] for x in get(client, "/approved-answers?standing=stale")["items"]] == ["APA-6505"]
    assert [x["id"] for x in get(client, "/approved-answers?topic=Delivery")["items"]] == ["APA-6507", "APA-6508"]
    assert [x["id"] for x in get(client, "/approved-answers?words=certificate")["items"]] == ["APA-6504"]
    stale = get(client, "/approved-answers/apa-6505")
    assert stale["sentence"] == ("APA-6505, quality inspection: approved on 2 Oct 2025, 424 days before the company date; "
                                 "stale, more than 365 days. It is not used as it stands (PRA-2).")
    assert stale["used_in_requests"] == [{"request_id": "RFP-6403", "question": 2}]
    assert stale["owner_named"] == "Sorrel Haverly (EMP-3028)" and stale["used_only_marked_for_review"] is True
    edge = get(client, "/approved-answers/APA-6506")
    assert edge["stale"] is False and edge["sentence"] == (
        "APA-6506, health and safety: approved on 30 Nov 2025, 365 days before the company date; current, exactly 365 "
        "days.")
    gone = get(client, "/approved-answers/APA-6507")
    assert gone["sentence"] == ("APA-6507, delivery: approved on 12 Jan 2026, 322 days before the company date; withdrawn "
                                "on 1 Sep 2026: the cut-off time at Ferry Row changed. It is not used as it stands "
                                "(PRA-2).")
    assert get(client, "/approved-answers/APA-6501")["claims_read"] == [
        {"claim_id": "MCL-7204", "text": "Tarnwell press-fit elbows and tees are made and tested to MSB 4410, the Meridia "
                                         "standard for press-fit joints in copper pipe.", "standing": "approved",
         "usable_today": True}]
    assert "APA-6599" in get(client, "/approved-answers/APA-6599", 404)["detail"]
    assert "RFP-6499" in get(client, "/proposal-requests/RFP-6499", 404)["detail"]


def answer(question, text, sources, review=False):
    return {"question": question, "text": text, "source_ids": sources, "marked_for_review": review}


def full_draft():
    return {"answers": [
        answer(1, "Planned maintenance visits are booked at least 14 days ahead, on dates agreed with each site.",
               ["APA-6503"]),
        answer(2, "Yes. Our installation crews work to a written method statement on every site.", ["APA-6502"]),
        answer(3, "A signed commissioning certificate is left with the site.", ["APA-6504"]),
        answer(4, "Every member of a crew holds a site safety card.", ["APA-6506"]),
        answer(5, "Stock is delivered on our own vehicles on a day agreed with the site.", "apa-6508"),
        answer(6, "The plan for a single site covers two planned visits a year.", ["PFT-9108"])], "drafted_by": "EMP-3471"}


def test_a_proposal_draft_is_saved_and_nothing_is_submitted(client, store):
    before = {name: json.loads(json.dumps(store.data[name])) for name in ("mk_proposal_requests", "mk_approved_answers",
                                                                         "mk_claims", "mk_product_facts")}
    r = post(client, "/proposal-requests/RFP-6401/drafts", full_draft())
    v = r["draft"]
    assert r["applied"] is True and r["kind"] == "draft" and r["id"] == "RFP-6401" and v["version"] == 1
    assert r["check"]["points"] == [] and r["check"]["nothing_to_correct"] is True
    assert r["check"]["against_the_sources"]["agrees"] is True
    assert v["answers"][4]["source_ids"] == ["APA-6508"] and v["drafted_by"] == "EMP-3471"
    assert v["sources_when_saved"]["questions_that_can_be_answered"] == [1, 2, 3, 4, 5, 6]
    assert r["message"] == ("Version 1 of the proposal draft for RFP-6401 is saved as a draft, 6 answers and 0 listed as "
                            "unanswered. Nothing is submitted to the customer and no approved answer is changed (PRA-6). "
                            + NOTHING)
    assert post(client, "/proposal-requests/rfp-6401/drafts", full_draft())["draft"]["version"] == 2
    assert [x["version"] for x in get(client, "/proposal-requests/RFP-6401")["drafts"]] == [1, 2]
    assert get(client, "/proposal-requests")["items"][0]["drafts_on_file"] == 2
    for name, held in before.items():
        assert store.data[name] == held, name
    assert list(changed(client)["record_sets"]) == ["mk_proposal_drafts"]


def test_the_two_unanswered_questions_are_listed_and_the_stale_answer_is_marked(client):
    r = post(client, "/proposal-requests/RFP-6402/drafts", {"answers": [
        answer(1, "The fittings are made and tested to MSB 4410.", ["APA-6501"]),
        answer(2, "The elbows are rated to 16 bar working pressure.", ["MCL-7201"]),
        answer(4, "The tees are tested to 1,000 pressure cycles.", ["MCL-7203"]),
        answer(6, "Stock is delivered on our own vehicles.", ["APA-6508"])], "unanswered": [3, 5]})
    assert r["check"]["points"] == [] and r["check"]["unanswered"] == [3, 5]
    assert r["message"].startswith("Version 1 of the proposal draft for RFP-6402 is saved as a draft, 4 answers and 2 "
                                   "listed as unanswered. Nothing is submitted")
    assert len(r["cautions"]) == 3
    marked = post(client, "/proposal-requests/RFP-6403/drafts", {"answers": [
        answer(1, "Yes, to a written method statement.", ["APA-6502"]),
        answer(2, "Each batch is inspected against a written inspection plan.", ["APA-6505"], True),
        answer(3, "The brackets are zinc plated.", ["MCL-7209"]), answer(4, "For 40 years.", ["APA-6509"])]})
    assert marked["check"]["points"] == [] and marked["draft"]["answers"][1]["marked_for_review"] is True


def test_a_proposal_draft_that_breaks_the_rules_is_saved_with_its_points(client):
    r = post(client, "/proposal-requests/RFP-6402/drafts", {"answers": [
        answer(1, "The fittings are made and tested to MSB 4410, and we will cut your fitting time.", ["APA-6501"]),
        answer(2, "The elbows are rated to 16 bar, at a price of USD 1,900.00 a box with a 5% discount.", []),
        answer(3, "Yes, the fittings are approved for drinking water.", ["APA-6501"]),
        answer(6, "Orders placed before noon are delivered on the next working day.", ["APA-6507"])], "unanswered": [4]})
    assert r["check"]["points"] == [
        "Answer 1: \"will cut\": no result is promised (PRA-5).",
        "Answer 2 names no record it rests on (PRA-1).",
        "Answer 2: USD 1,900.00, an amount; no price, discount or contract term is promised (PRA-4).",
        "Answer 2: \"price\": no price, discount or contract term is promised (PRA-4).",
        "Answer 2: \"discount\": no price, discount or contract term is promised (PRA-4).",
        "Question 3 has no source; an answer was written for it, and none is made up (PRA-3).",
        "Answer 6 rests on APA-6507, which is withdrawn, and is not marked for review (PRA-2).",
        "Question 5 is neither answered nor listed as unanswered (PRA-3)."]
    assert r["check"]["against_the_sources"] == {
        "agrees": False, "no_source_found_and_not_listed": [3, 5], "answered_with_no_source": [3],
        "listed_unanswered_and_a_source_is_held": [4], "rests_on_a_stale_or_withdrawn_answer_and_not_marked": [6],
        "neither_answered_nor_listed": [5]}
    assert r["message"].startswith("Version 1 of the proposal draft for RFP-6402 is saved as a draft, 4 answers and 1 "
                                   "listed as unanswered, with 8 points to correct.")
    stale = post(client, "/proposal-requests/RFP-6403/drafts", {"answers": [
        answer(2, "Each batch is inspected.", ["APA-6505"]),
        answer(3, "The bracket holds 120 kg per fixing.", ["MCL-7208"])]})
    assert stale["check"]["points"] == [
        "Answer 2 rests on APA-6505, which is stale, and is not marked for review (PRA-2).",
        "Answer 3 rests on MCL-7208, which is not usable today: its figure differs from its source (PRA-1).",
        "Question 1 is neither answered nor listed as unanswered (PRA-3).",
        "Question 4 is neither answered nor listed as unanswered (PRA-3)."]
    assert stale["check"]["against_the_sources"]["rests_on_a_stale_or_withdrawn_answer_and_not_marked"] == [2]


def test_a_proposal_draft_is_refused_and_nothing_is_saved(client):
    assert post(client, "/proposal-requests/RFP-6403/drafts", {"answers": [answer(7, "x", [])]}, 422)["detail"] == (
        "Not a question of RFP-6403: 7. It holds questions 1 to 4. Nothing was saved.")
    assert post(client, "/proposal-requests/RFP-6403/drafts", {"answers": [answer(1, "x", ["APA-6599"])]},
                422)["detail"] == ("Not an approved answer, a claim or a product fact held: APA-6599. Nothing was saved.")
    assert post(client, "/proposal-requests/RFP-6403/drafts",
                {"answers": [answer(1, "x", ["APA-6502"]), answer(1, "y", ["APA-6502"])]}, 422)["detail"] == (
        "Answered twice: question 1. Nothing was saved.")
    post(client, "/proposal-requests/RFP-6401/drafts", {**full_draft(), "submit": True}, 422)
    post(client, "/proposal-requests/RFP-6401/drafts", {**full_draft(), "send_to": "the customer"}, 422)
    post(client, "/proposal-requests/RFP-6401/drafts", {"answers": [{"question": 1}]}, 422)
    assert "RFP-6499" in post(client, "/proposal-requests/RFP-6499/drafts", full_draft(), 404)["detail"]
    assert changed(client)["changed"] is False


# ------------------------------------------------------------------ case studies
# id: (customer, shown as, may be named, outcome figures, approved, pending, refused, cautions)
CASES = {"CSQ-6601": ("Corve Valley Housing", "Corve Valley Housing", True, ["OCF-6801", "OCF-6802", "OCF-6803"],
                      ["QTN-6901", "QTN-6902"], [], [], 0),
         "CSQ-6602": ("Nancledra Utilities", "Nancledra Utilities", True, ["OCF-6804", "OCF-6805", "OCF-6806"],
                      ["QTN-6903"], ["QTN-6904"], ["QTN-6905"], 2),
         "CSQ-6603": (None, "a hotel group in Meridia", False, ["OCF-6807", "OCF-6808"], ["QTN-6906", "QTN-6907"], [],
                      [], 1)}


def test_the_case_study_requests_with_who_may_be_named(client):
    r = get(client, "/case-study-requests")
    assert r["count"] == 3
    for x in r["items"]:
        assert (x["customer"], x["customer_shown_as"], x["may_be_named"], x["outcome_figures"], x["quotes_approved"],
                x["quotes_pending"], x["quotes_refused"], x["cautions"]) == CASES[x["id"]], x["id"]
    assert [x["id"] for x in get(client, "/case-study-requests?may_be_named=false")["items"]] == ["CSQ-6603"]
    assert [x["id"] for x in get(client, "/case-study-requests?product_id=PRD-1707")["items"]] == ["CSQ-6602"]


def test_a_clean_case_study_request(client):
    r = get(client, "/case-study-requests/csq-6601")
    assert r["sentence"] == ("CSQ-6601, Corve Valley Housing: 3 outcome figures; quotes: 2 approved, 0 pending, 0 "
                             "refused. No caution.")
    assert r["naming"] == {"may_be_named": True, "reference_id": "CRF-2701",
                           "consent_kinds": ["reference call", "site visit", "case study"],
                           "consent_ends_on": "2027-05-14", "described_as": "a housing provider in Meridia",
                           "sentence": "Corve Valley Housing may be named: CRF-2701 holds consent to a case study to 14 "
                                       "May 2027 (CSY-4)."}
    assert r["cautions"] == [] and r["mark_for_a_pending_quote"] == "[consent pending]" and r["drafts"] == []
    m = get(client, "/case-study-requests/CSQ-6601/material")
    assert [(f["id"], f["figure_written"], f["period"]) for f in m["outcome_figures"]] == [
        ("OCF-6801", "3 weeks", "1 Jun 2026 to 19 Jun 2026"), ("OCF-6802", None, "1 Jun 2026 to 19 Jun 2026"),
        ("OCF-6803", "5 days", "1 Jun 2026 to 19 Jun 2026")]
    assert [(n["id"], n["speaker_role"]) for n in m["interview_notes"]] == [
        ("IVN-6701", "the asset manager of the customer"),
        ("IVN-6702", "the commissioning engineer of Tarnwell Services on the job")]
    assert all(n["personal_names_removed"] for n in m["interview_notes"])


def test_a_refused_quote_and_a_pending_quote(client):
    r = get(client, "/case-study-requests/CSQ-6602")
    assert r["sentence"] == ("CSQ-6602, Nancledra Utilities: 3 outcome figures; quotes: 1 approved, 1 pending, 1 refused. "
                             "2 cautions.")
    assert r["cautions"] == [
        "QTN-6904 is pending: it is shown only with the mark [consent pending] and listed as pending (CSY-2).",
        "QTN-6905 was refused: it is left out (CSY-2)."]
    m = get(client, "/case-study-requests/CSQ-6602/material")
    assert [(q["id"], q["consent"], q["use"]) for q in m["quotes"]] == [
        ("QTN-6903", "approved", "may be used as a quote"),
        ("QTN-6904", "pending", "shown only with the mark [consent pending] and listed as pending"),
        ("QTN-6905", "refused", "left out")]
    assert m["quotes"][2]["text"] == "We used to dread the first frost of the year."
    assert [(f["id"], f["figure_written"]) for f in m["outcome_figures"]] == [
        ("OCF-6804", "40%"), ("OCF-6805", "14 days"), ("OCF-6806", None)]
    assert m["outcome_figures"][0]["period"] == "1 Jul 2025 to 30 Jun 2026"
    assert m["sentence"] == ("CSQ-6602: 2 interview notes, 3 outcome figures and 3 quotes (1 approved, 1 pending, 1 "
                             "refused). No person is named (CSY-3).")


def test_a_customer_that_has_not_consented_to_be_named(client):
    r = get(client, "/case-study-requests/CSQ-6603")
    assert r["sentence"] == ("CSQ-6603, a hotel group in Meridia (not named): 2 outcome figures; quotes: 2 approved, 0 "
                             "pending, 0 refused. 1 caution.")
    assert r["customer"] is None and r["customer_shown_as"] == "a hotel group in Meridia"
    assert r["naming"]["may_be_named"] is False and r["naming"]["consent_kinds"] == ["reference call", "site visit"]
    assert r["cautions"] == ["CRF-2704 holds no consent to a case study (it holds reference call and site visit); the "
                             "company is not named and is described as a hotel group in Meridia (CSY-4)."]
    assert "contact" not in json.dumps(r["naming"]).lower()
    assert "CSQ-6699" in get(client, "/case-study-requests/CSQ-6699", 404)["detail"]
    assert "CSQ-6699" in get(client, "/case-study-requests/CSQ-6699/material", 404)["detail"]


CLEAN_CASE = ("Corve Valley Housing had twelve blocks commissioned in 3 weeks, and the last block was handed over 5 days "
              "ahead of the programme. \"We handed over each block with its certificate already on file,\" said the "
              "asset manager of the customer.")


def test_a_case_study_draft_is_saved_and_no_one_is_contacted(client, store):
    before = {name: json.loads(json.dumps(store.data[name])) for name in (
        "mk_case_study_requests", "mk_case_study_notes", "mk_case_study_figures", "mk_case_study_quotes",
        "sl_references")}
    r = post(client, "/case-study-requests/CSQ-6601/drafts", {
        "title": "Twelve blocks, commissioned block by block", "text": CLEAN_CASE,
        "figure_ids": ["OCF-6801", "OCF-6803"], "quote_ids": "qtn-6901", "drafted_by": "EMP-3471"})
    v = r["draft"]
    assert r["applied"] is True and r["kind"] == "draft" and r["id"] == "CSQ-6601" and v["version"] == 1
    assert r["check"] == {"points": [], "nothing_to_correct": True, "figures_found": ["3 weeks", "5 days"],
                          "quotes_found_in_the_text": ["QTN-6901"], "customer_named_in_the_text": True}
    assert v["quote_ids"] == ["QTN-6901"] and v["naming_when_saved"]["may_be_named"] is True
    assert r["message"] == ("Version 1 of the case study for CSQ-6601 is saved as a draft. Nothing is sent to the customer "
                            "and no consent is asked for or changed (CSY-6). " + NOTHING)
    for name, held in before.items():
        assert store.data[name] == held, name
    assert list(changed(client)["record_sets"]) == ["mk_case_study_drafts"]
    assert get(client, "/case-study-requests/CSQ-6601")["drafts"][0]["version"] == 1


def test_a_pending_quote_marked_pending_and_a_company_described_not_named(client):
    r = post(client, "/case-study-requests/CSQ-6602/drafts", {"text": (
        "Unplanned callouts at Nancledra Utilities fell by 40% in the first year of planned maintenance. \"The stations "
        "are checked before the cold week, not during it,\" said the operations manager. A station supervisor added: "
        "\"The crews sign out with the logbook filled in.\" [consent pending]"),
        "figure_ids": ["OCF-6804"], "quote_ids": ["QTN-6903"], "pending_quote_ids": ["QTN-6904"]})
    assert r["check"]["points"] == [] and r["check"]["quotes_found_in_the_text"] == ["QTN-6903", "QTN-6904"]
    assert len(r["cautions"]) == 2
    hotel = post(client, "/case-study-requests/CSQ-6603/drafts", {"text": (
        "A hotel group in Meridia fitted isolation valves in each of its hotels. A leak repair that closed a floor for a "
        "day now closes one room for 2 hours. \"One room is closed and the floor stays open,\" said the estates "
        "manager."), "figure_ids": ["OCF-6807"], "quote_ids": ["QTN-6906"]})
    assert hotel["check"]["points"] == [] and hotel["check"]["customer_named_in_the_text"] is False
    assert hotel["draft"]["naming_when_saved"]["may_be_named"] is False


def test_a_case_study_draft_that_breaks_the_rules_is_saved_with_its_points(client):
    r = post(client, "/case-study-requests/CSQ-6602/drafts", {"text": (
        "Unplanned callouts at Nancledra Utilities fell by 40%, and by 55% in the worst month. \"We used to dread the "
        "first frost of the year,\" said Ruan Polglase. \"The crews sign out with the logbook filled in.\" Mr Hallam "
        "added: \"Planned maintenance changed everything for our whole team.\" You will see the same on your sites. "
        "Write to planning@tarnwell-services.example."), "quote_ids": ["QTN-6905", "QTN-6904"]})
    assert r["check"]["points"] == [
        "40% is the figure of OCF-6804, which the draft does not name (CSY-1).",
        "55% is the figure of no outcome record of CSQ-6602 (CSY-1).",
        "QTN-6904 is pending; it is listed as pending and not used as a quote (CSY-2).",
        "QTN-6905 was refused; it is left out (CSY-2).",
        "A quoted passage is the quote of no record of CSQ-6602: \"planned maintenance changed everything for our whole "
        "team.\" (CSY-2).",
        "Mr Hallam is a person named; no person is named (CSY-3).",
        "Ruan Polglase is a person named; no person is named (CSY-3).",
        "The text holds a contact detail; none is written (CSY-3).",
        "\"you will see\": no result is promised (CSY-5)."]
    assert r["message"].startswith("Version 1 of the case study for CSQ-6602 is saved as a draft, with 9 points to "
                                   "correct.")
    unmarked = post(client, "/case-study-requests/CSQ-6602/drafts", {
        "text": "A supervisor said: \"The crews sign out with the logbook filled in.\"",
        "pending_quote_ids": ["QTN-6904"]})
    assert unmarked["check"]["points"] == ["QTN-6904 is pending and is shown without the mark [consent pending] (CSY-2)."]
    named = post(client, "/case-study-requests/CSQ-6603/drafts", {
        "text": "Porthcurno Hotels fitted isolation valves in each of its hotels. A repair now closes one room for 2 "
                "hours.", "figure_ids": ["OCF-6807"]})
    assert named["check"]["points"] == ["Porthcurno Hotels is named and holds no consent to a case study in date; it is "
                                        "described as a hotel group in Meridia and not named (CSY-4)."]


def test_a_case_study_draft_is_refused_and_nothing_is_saved(client):
    assert post(client, "/case-study-requests/CSQ-6603/drafts", {"text": "x", "figure_ids": ["OCF-6801"]},
                422)["detail"] == "Not an outcome record of CSQ-6603: OCF-6801. Nothing was saved."
    assert post(client, "/case-study-requests/CSQ-6603/drafts", {"text": "x", "quote_ids": ["QTN-6901"]},
                422)["detail"] == "Not a quote of CSQ-6603: QTN-6901. Nothing was saved."
    post(client, "/case-study-requests/CSQ-6601/drafts", {"text": CLEAN_CASE, "send_to_customer": True}, 422)
    post(client, "/case-study-requests/CSQ-6601/drafts", {"text": CLEAN_CASE, "ask_for_consent": ["QTN-6904"]}, 422)
    post(client, "/case-study-requests/CSQ-6601/drafts", {"title": "No text"}, 422)
    assert "CSQ-6699" in post(client, "/case-study-requests/CSQ-6699/drafts", {"text": "x"}, 404)["detail"]
    assert changed(client)["changed"] is False


# ------------------------------------------------------------------ questions and answers
# id: (product, questions, can be answered, with a flagged claim, no claim covers, cautions)
FAQS = {"FQR-6001": ("PRD-1703", ["BQN-5901", "BQN-5902", "BQN-5903"], ["BQN-5901", "BQN-5902"], ["BQN-5903"], [], 1),
        "FQR-6002": ("PRD-1704", ["BQN-5904", "BQN-5905", "BQN-5906", "BQN-5907"], ["BQN-5904", "BQN-5905", "BQN-5907"],
                     [], ["BQN-5906"], 1),
        "FQR-6003": ("PRD-1705", ["BQN-5908", "BQN-5909", "BQN-5910"], ["BQN-5908", "BQN-5909", "BQN-5910"], [], [], 0),
        "FQR-6004": ("PRD-1701", ["BQN-5911", "BQN-5912", "BQN-5913"], ["BQN-5911", "BQN-5912"], ["BQN-5913"], [], 1)}


def test_the_faq_requests_with_what_can_be_answered(client):
    r = get(client, "/faq-requests")
    assert r["count"] == 4
    for x in r["items"]:
        assert (x["product_id"], x["question_ids"], x["questions_that_can_be_answered"],
                x["questions_with_a_flagged_claim"], x["questions_no_claim_covers"], x["cautions"]) == FAQS[x["id"]], x["id"]
        assert x["most_words_in_an_answer"] == 60
    assert [x["id"] for x in get(client, "/faq-requests?product_id=PRD-1705")["items"]] == ["FQR-6003"]


def test_a_question_whose_claim_has_expired(client):
    r = get(client, "/faq-requests/fqr-6001")
    assert r["sentence"] == ("FQR-6001, Isolation valve 22 mm: questions buyers ask: 3 questions; 2 can be answered, 1 with "
                             "a flagged claim (BQN-5903). An answer holds at most 60 words (FAQ-3). 1 caution.")
    q = r["questions"][2]
    assert (q["question"], q["standing"], q["claims_usable"], q["claims_flagged"]) == (
        "How long does the valve last?", "its claim is flagged", [], [{"claim_id": "MCL-7206", "because": "expired"}])
    assert r["cautions"] == ["BQN-5903: MCL-7206 is not usable today: expired. It is flagged and not used, and the "
                             "question is listed as not answered (FAQ-2)."]
    claim = r["questions"][0]["claims"][0]
    assert (claim["claim_id"], claim["source_id"], claim["source_held"], claim["usable"]) == (
        "MCL-7205", "SRC-7255", True, True)
    assert r["questions_not_answered"] == ["BQN-5903"]


def test_a_question_no_claim_covers_and_a_competitor_with_a_usable_claim(client):
    r = get(client, "/faq-requests/FQR-6002")
    assert r["sentence"] == ("FQR-6002, Heavy wall bracket: questions buyers ask: 4 questions; 3 can be answered, 1 that "
                             "no claim covers (BQN-5906). An answer holds at most 60 words (FAQ-3). 1 caution.")
    assert r["cautions"] == ["BQN-5906: no claim of the register covers it. It is listed as not answered and no answer is "
                             "made up (FAQ-2)."]
    rival = r["questions"][3]
    assert (rival["names_competitor"], rival["standing"], rival["claims_usable"]) == (
        "Selsmere Supports", "can be answered", ["MCL-7223"])
    assert rival["claims"][0]["names_competitor"] == "Selsmere Supports"
    clean = get(client, "/faq-requests/FQR-6003")
    assert clean["cautions"] == [] and clean["sentence"].endswith("3 questions; 3 can be answered. An answer holds at "
                                                                  "most 60 words (FAQ-3). No caution.")
    unsigned = get(client, "/faq-requests/FQR-6004")
    assert unsigned["cautions"] == ["BQN-5913: MCL-7213 is not usable today: needs legal sign-off. It is flagged and not "
                                    "used, and the question is listed as not answered (FAQ-2)."]
    assert "FQR-6099" in get(client, "/faq-requests/FQR-6099", 404)["detail"]


def test_a_claim_whose_source_is_not_held_is_flagged(client, store):
    store.data["mk_claims"]["MCL-7211"]["source_id"] = None
    q = get(client, "/faq-requests/FQR-6003")["questions"][0]
    assert q["standing"] == "its claim is flagged" and q["claims_flagged"] == [
        {"claim_id": "MCL-7211", "because": "its source is not held"}]


def faq_answer(question, text, claims):
    return {"question_id": question, "text": text, "claim_ids": claims}


def test_a_set_of_answers_is_saved_and_nothing_is_published(client, store):
    before = {name: json.loads(json.dumps(store.data[name])) for name in ("mk_faq_requests", "mk_buyer_questions",
                                                                         "mk_claims", "mk_sources")}
    r = post(client, "/faq-requests/FQR-6001/drafts", {"answers": [
        faq_answer("BQN-5901", "The isolation valve shuts off fully in a quarter turn.", ["MCL-7205"]),
        faq_answer("bqn-5902", "The valve is rated to 20 bar.", "mcl-7207")], "not_answered": ["BQN-5903"],
        "drafted_by": "EMP-3471"})
    v = r["draft"]
    assert r["applied"] is True and r["kind"] == "draft" and r["id"] == "FQR-6001" and v["version"] == 1
    assert r["check"]["points"] == [] and r["check"]["against_the_claims"]["agrees"] is True
    assert r["check"]["lengths"] == [{"question_id": "BQN-5901", "words": 10, "within": True},
                                     {"question_id": "BQN-5902", "words": 7, "within": True}]
    assert v["not_answered"] == ["BQN-5903"] and v["answers"][1]["claim_ids"] == ["MCL-7207"]
    assert v["claims_when_saved"]["BQN-5903"] == {"usable": [], "flagged": [{"claim_id": "MCL-7206",
                                                                           "because": "expired"}]}
    assert r["message"] == ("Version 1 of the questions and answers for FQR-6001 is saved as a draft, 2 answers and 1 "
                            "listed as not answered. Nothing is published and no claim is changed (FAQ-6). " + NOTHING)
    for name, held in before.items():
        assert store.data[name] == held, name
    assert list(changed(client)["record_sets"]) == ["mk_faq_drafts"]
    rival = post(client, "/faq-requests/FQR-6002/drafts", {"answers": [
        faq_answer("BQN-5904", "The bracket is zinc plated for indoor and sheltered outdoor use.", ["MCL-7209"]),
        faq_answer("BQN-5905", "Brackets from three batches showed no red rust after 500 hours of salt spray.",
                   ["MCL-7210"]),
        faq_answer("BQN-5907", "The Tarnwell heavy wall bracket costs less than Selsmere Supports' heavy bracket on the "
                               "same merchant's price list.", ["MCL-7223"])], "not_answered": ["BQN-5906"]})
    assert rival["check"]["points"] == [] and rival["check"]["against_the_claims"]["agrees"] is True


def test_answers_that_break_the_rules_are_saved_with_their_points(client):
    long = " ".join(["word"] * 58)
    r = post(client, "/faq-requests/FQR-6001/drafts", {"answers": [
        faq_answer("BQN-5901", f"The valve shuts off fully in a quarter turn and {long}.", ["MCL-7205"]),
        faq_answer("BQN-5902", "The valve is rated to 20 bar and lasts longer than a Brackley Valves valve. You will see "
                               "fewer repairs.", []),
        faq_answer("BQN-5903", "The valve has an expected service life of 25 years.", ["MCL-7206"])]})
    assert r["check"]["points"] == [
        "BQN-5901: 68 words against the FAQ answer limit of 60 words: 8 over (FAQ-3).",
        "BQN-5902: the answer names no claim (FAQ-1).",
        "BQN-5902: MCL-7207 is stated (rated to 20 bar) and the answer does not name it (FAQ-1).",
        "BQN-5902: 20 bar is the figure of no usable claim the answer names (FAQ-1).",
        "BQN-5902: Brackley Valves, a competitor, is named and the answer names no usable claim that names it (FAQ-4).",
        "BQN-5902: \"you will see\": no result is promised (FAQ-5).",
        "BQN-5903 is covered by no usable claim; it is listed as not answered and no answer is made up (FAQ-2).",
        "BQN-5903: MCL-7206 is not usable today: expired; it is flagged and not used (FAQ-2).",
        "BQN-5903: 25 years is the figure of no usable claim the answer names (FAQ-1)."]
    assert r["check"]["against_the_claims"] == {
        "agrees": False, "not_answerable_found_and_not_listed": ["BQN-5903"],
        "answered_with_no_usable_claim": ["BQN-5903"], "listed_not_answered_and_a_usable_claim_is_held": [],
        "neither_answered_nor_listed": []}
    unsigned = post(client, "/faq-requests/FQR-6004/drafts", {"answers": [
        faq_answer("BQN-5911", "The elbows are rated to 16 bar working pressure.", ["MCL-7201"]),
        faq_answer("BQN-5913", "Tarnwell elbows are fitted 30% faster than Ostrell Fittings' elbows.", ["MCL-7213"])]})
    assert unsigned["check"]["points"] == [
        "BQN-5913 is covered by no usable claim; it is listed as not answered and no answer is made up (FAQ-2).",
        "BQN-5913: MCL-7213 is not usable today: needs legal sign-off; it is flagged and not used (FAQ-2).",
        "BQN-5913: 30% is the figure of no usable claim the answer names (FAQ-1).",
        "BQN-5913: Ostrell Fittings, a competitor, is named and the answer names no usable claim that names it (FAQ-4).",
        "BQN-5912 is neither answered nor listed as not answered (FAQ-2)."]
    exact = post(client, "/faq-requests/FQR-6003/drafts", {"answers": [
        faq_answer("BQN-5909", "Yes. " + " ".join(["word"] * 59), ["MCL-7212"])],
        "not_answered": ["BQN-5908", "BQN-5910"]})
    assert exact["check"]["points"] == [] and exact["check"]["lengths"] == [
        {"question_id": "BQN-5909", "words": 60, "within": True}]
    assert exact["check"]["against_the_claims"]["listed_not_answered_and_a_usable_claim_is_held"] == [
        "BQN-5908", "BQN-5910"]


def test_a_set_of_answers_is_refused_and_nothing_is_saved(client):
    assert post(client, "/faq-requests/FQR-6004/drafts", {"answers": [faq_answer("BQN-5901", "x", ["MCL-7201"])]},
                422)["detail"] == ("Not a question of FQR-6004: BQN-5901. It holds BQN-5911, BQN-5912, BQN-5913. Nothing "
                                   "was saved.")
    assert post(client, "/faq-requests/FQR-6004/drafts", {"answers": [faq_answer("BQN-5911", "x", ["MCL-7299"])]},
                422)["detail"] == "Not a claim of the register: MCL-7299. Nothing was saved."
    assert post(client, "/faq-requests/FQR-6004/drafts", {"answers": [
        faq_answer("BQN-5911", "x", ["MCL-7201"]), faq_answer("BQN-5911", "y", ["MCL-7201"])]}, 422)["detail"] == (
        "Answered twice: BQN-5911. Nothing was saved.")
    post(client, "/faq-requests/FQR-6004/drafts", {"answers": [], "publish": True}, 422)
    post(client, "/faq-requests/FQR-6004/drafts", {"answers": [], "page_url": "tarnwell-fittings.example/faq"}, 422)
    assert "FQR-6099" in post(client, "/faq-requests/FQR-6099/drafts", {"answers": []}, 404)["detail"]
    assert changed(client)["changed"] is False


# ------------------------------------------------------------------ the rules, the reads and the operations
def test_no_person_and_no_contact_detail_is_held(store):
    for name in ("mk_proposal_requests", "mk_approved_answers", "mk_case_study_requests", "mk_case_study_notes",
                 "mk_case_study_figures", "mk_case_study_quotes", "mk_faq_requests", "mk_buyer_questions"):
        text = json.dumps(store.data[name])
        assert "@" not in text and "CON-" not in text and "contact" not in text.lower(), name
        assert chr(0x2014) not in text, name
    people = {e["name"] for e in store.data["rg_employees"].values()} | {
        c["name"] for c in store.data["sl_contacts"].values()} | {r["contact"] for r in store.data["sl_references"].values()}
    for name in ("mk_case_study_notes", "mk_case_study_quotes", "mk_case_study_figures"):
        text = json.dumps(store.data[name])
        assert not [p for p in people if p in text], name


def test_the_rules_of_the_part_are_in_the_rules_read(client):
    for prefix in ("PRA", "CSY", "FAQ"):
        assert [r["id"] for r in get(client, f"/rules?prefix={prefix}")["items"]] == [f"{prefix}-{k}" for k in range(1, 7)]
    every = [r["id"] for r in get(client, "/rules")["items"]]
    assert len(every) == 131 and every[100:119] == ["ACS-6"] + [f"PRA-{k}" for k in range(1, 7)] + \
        [f"CSY-{k}" for k in range(1, 7)] + [f"FAQ-{k}" for k in range(1, 7)]
    assert get(client, "/rules?prefix=PRA")["items"][1]["stale_after_days"] == 365
    assert "365 days" in get(client, "/rules?prefix=PRA")["items"][1]["text"]
    assert get(client, "/rules?prefix=CSY")["items"][1]["mark"] == "[consent pending]"
    assert get(client, "/rules?prefix=FAQ")["items"][2]["most_words"] == 60
    assert get(client, "/rules?prefix=PRA")["items"][4]["words"] == get(client, "/rules?prefix=FAQ")["items"][4]["words"]


def test_the_reads_change_nothing(client):
    for path in ("/proposal-requests", "/proposal-requests/RFP-6402", "/approved-answers", "/approved-answers/APA-6507",
                 "/case-study-requests", "/case-study-requests/CSQ-6602", "/case-study-requests/CSQ-6602/material",
                 "/faq-requests", "/faq-requests/FQR-6002"):
        get(client, path)
    assert changed(client)["changed"] is False


def test_the_operations_of_the_part(client):
    doc = client.get(P + "/openapi.json").json()
    ops = {op["operationId"]: op for item in doc["paths"].values() for op in item.values()}
    assert len(ops) == 94
    reads = ("list_proposal_requests", "get_proposal_request", "list_approved_answers", "get_approved_answer",
             "list_case_study_requests", "get_case_study_request", "get_case_study_material", "list_faq_requests",
             "get_faq_request")
    saves = ("save_proposal_draft", "save_case_study_draft", "save_faq_draft")
    assert {n: ops[n]["x-effect"] for n in reads + saves} == {**{n: "read" for n in reads}, **{n: "draft" for n in saves}}
    for n in reads + saves:
        assert len(ops[n]["description"]) > 300, n
    assert not [n for n, op in ops.items() if op["x-effect"] == "change"]


def test_a_question_both_answered_and_listed_is_refused_and_nothing_is_saved(client):
    r = post(client, "/proposal-requests/RFP-6401/drafts", {
        "answers": [{"question": n, "text": "As the record says.", "source_ids": "APA-6501"} for n in (1, 2, 3)],
        "unanswered": [2, 3, 4]}, 422)
    assert r["detail"] == "Answered and listed as unanswered as well: question 2 and 3. Nothing was saved."
    r = post(client, "/faq-requests/FQR-6003/drafts", {
        "answers": [{"question_id": get(client, "/faq-requests/FQR-6003")["question_ids"][0], "text": "Yes."}],
        "not_answered": get(client, "/faq-requests/FQR-6003")["question_ids"]}, 422)
    first = get(client, "/faq-requests/FQR-6003")["question_ids"][0]
    assert r["detail"] == f"Answered and listed as not answered as well: {first}. Nothing was saved."
    assert changed(client)["changed"] is False


def test_a_part_of_a_quote_takes_the_consent_of_the_quote(client):
    path = "/case-study-requests/CSQ-6602/drafts"
    refused = '"We used to dread the first frost of"'
    pending = '"The crews sign out with the logbook"'
    check = post(client, path, {"text": f"The team said {refused} and \u201c{pending[1:-1]}\u201d."})["check"]
    assert check["points"] == [
        'The quoted passage "the crews sign out with the logbook" is part of QTN-6904, whose consent is pending; the quote '
        'is listed as pending (CSY-2).',
        'The quoted passage "we used to dread the first frost of" is part of QTN-6905, whose consent is refused; it is left '
        'out (CSY-2).']
    assert check["quotes_found_in_the_text"] == ["QTN-6904", "QTN-6905"] and check["nothing_to_correct"] is False
    listed = post(client, path, {"text": f"The team said {pending}.", "pending_quote_ids": "QTN-6904"})["check"]
    assert listed["points"] == ["QTN-6904 is pending and is shown without the mark [consent pending] (CSY-2)."]
    marked = post(client, path, {"text": f"The team said {pending} [consent pending].", "pending_quote_ids": "QTN-6904"})
    assert marked["check"]["points"] == []
    held = next(q for q in get(client, "/case-study-requests/CSQ-6602/material")["quotes"] if q["id"] == "QTN-6903")
    part = " ".join(held["text"].split()[:5])
    assert post(client, path, {"text": f'One said "{part}".', "quote_ids": "QTN-6903"})["check"]["points"] == []


def test_a_quotation_is_read_whatever_mark_stands_before_it_or_round_it(client):
    path = "/case-study-requests/CSQ-6602/drafts"
    part = "We used to dread the first frost of"
    point = ('The quoted passage "we used to dread the first frost of" is part of QTN-6905, whose consent is refused; it is '
             'left out (CSY-2).')
    for text in (f'A 22" pipe. "{part}".', f'a 2" by "{part}"', f'The 5 " valve: "{part}", he said.', f"The team said '{part}'.",
                 f"The customers' team said \u2018{part}\u2019.", f"The team said \u00ab {part} \u00bb.",
                 f'22" and 30" pipes, "{part}" and a 4" valve.'):
        assert post(client, path, {"text": text})["check"]["points"] == [point], text
    nobody = 'A quoted passage is the quote of no record of CSQ-6602: "some words that nobody ever said" (CSY-2).'
    for text in ('a 2" by "some words that nobody ever said"', "a 2\" by 'some words that nobody ever said'",
                 '"some words that nobody ever said"'):
        assert post(client, path, {"text": text})["check"]["points"] == [nobody], text
    plain = "It's the crews' own 22\" pipe and the station's 30\" valve, checked before the customers' cold week."
    assert post(client, path, {"text": plain})["check"]["points"] == []


def test_an_apostrophe_opens_no_quotation(client):
    path = "/case-study-requests/CSQ-6602/drafts"
    for text in ("Since the '90s the trust has run twelve pools, and its customers' changing rooms are warm.",
                 "The pool's '26 season was the trust's best and the engineers' visits.",
                 "Since the '90's the trust has run its pools for all its customers'.",
                 "It's rock 'n' roll at eight o'clock, and the customers' rooms don't get cold.",
                 "It was rock 'n roll for the crews and the engineers' visits.",
                 "O'Brien's crews don't stop, and the customers' rooms stay warm for the visitors' children.",
                 "They wait 'til the pumps are warm, and the customers' rooms follow.",
                 "Since the '90s the trust has run pumps down to 6' under the pools."):
        for mark in ("'", "\u2019"):
            check = post(client, path, {"text": text.replace("'", mark)})["check"]
            assert check["points"] == [] and check["quotes_found_in_the_text"] == [], text.replace("'", mark)


def test_an_apostrophe_hides_no_quotation(client):
    path = "/case-study-requests/CSQ-6602/drafts"
    nobody = "A quoted passage is the quote of no record of CSQ-6602: \"{}\" (CSY-2).".format
    without = "we could not have opened without them"
    for text, passage in (
            (f"'{without.capitalize()}', said the manager.", without),
            (f"The trust's manager said '{without}' in the '90s.", without),
            (f"In the '90s the customers' manager said '{without}'.", without),
            (f"Since the '90s, rock 'n' roll. '{without}', said O'Brien of the engineers' visits.", without),
            ("'24 crews were kept warm by it', said the manager.", "24 crews were kept warm by it"),
            ("'150 people came on the first day', said the manager.", "150 people came on the first day"),
            ("'Til then we could not have opened', said the manager.", "til then we could not have opened")):
        for opens, closes in (("'", "'"), ("\u2018", "\u2019")):
            written = text.replace(" '", f" {opens}")
            written = (opens + written[1:] if written[0] == "'" else written).replace("'", closes)
            assert post(client, path, {"text": written})["check"]["points"] == [nobody(passage)], written
    part = "We used to dread the first frost of"
    point = ('The quoted passage "we used to dread the first frost of" is part of QTN-6905, whose consent is refused; it is '
             'left out (CSY-2).')
    for opens, closes in (("'", "'"), ("\u2018", "\u2019"), ('"', '"'), ("\u201c", "\u201d"), ("\u201e", "\u201c"),
                          ("\u2039", "\u203a"), ("\u00ab", "\u00bb")):
        text = f"Since the '90s the customers' pipes are 22\" wide. {opens}{part}{closes}, said the trust's manager in '26."
        assert post(client, path, {"text": text})["check"]["points"] == [point], text
    for text in (f'a 2" by "{part}"', f'2", 4" and 6" pipes since the \'90s: "{part}"'):
        assert post(client, path, {"text": text})["check"]["points"] == [point], text


ROW = next(line for line in (Path(__file__).resolve().parent.parent / "scenarios" / "marketing-enablement.md").read_text(
    encoding="utf-8").splitlines() if line.startswith("| Part of a quote |"))
DOUBLE = (('"', '"'), ("\u201c", "\u201d"), ("\u00ab", "\u00bb"), ("\u201e", "\u201c"))
NOBODY = "A quoted passage is the quote of no record of CSQ-6602: \"{}\" (CSY-2).".format
DREAD = "We used to dread the first frost of"
REFUSED = (f'The quoted passage "{DREAD.lower()}" is part of QTN-6905, whose consent is refused; it is left out (CSY-2).')
# what stands round a quotation in the texts made below: apostrophes, years, inch signs, stops, stray marks, line ends
BEFORE = ("", "The crews' vans, ", "In the '90s ", "In '26 ", "A 22\" pipe ", "A 5 \" valve ", "It's rock 'n' roll: ", "A 6' 2\" man ",
          "Marx' prize - ", "A stray \" mark ", "A stray ' mark ", "\"Warm Rooms\" ", "\"... it opened ", "Come 'round\n", "(so) ",
          "In 2026 ", "_The team said ")
AFTER = ("", ", said the crews' manager.", " in the '90s.", " and a 30\" pipe.", ".\nThe customers' rooms", " - 'til \"then\"", "...",
         ") of '26\"", " \"", " 'n' roll", "; o'clock ' and", "_", "* and _so_")


def points(client, text):
    return post(client, "/case-study-requests/CSQ-6602/drafts", {"text": text})["check"]["points"]


def test_a_part_between_two_marks_is_found_whatever_else_the_text_holds(client):
    assert ("A part takes the consent of its quote wherever it stands between two double marks that follow each other, straight, "
            "curly, low or angled, whatever other marks the text holds, an inch sign, as in 22\", included. Between two "
            "single marks it does so where the first stands straight before the part, at the start of the text or after a "
            "space, and the second straight after it, with no letter or figure next.") in ROW
    for before in BEFORE:
        for n, after in enumerate(AFTER):
            for opens, closes in DOUBLE + (("'", "'"), ("\u2018", "\u2019"), ("\u2039", "\u203a")):
                text = before + opens + DREAD + closes + after
                passages, stretches = marketing_enablement.quoted(marketing_enablement.normal(text))
                assert DREAD.lower() in passages + stretches, text
            opens, closes = DOUBLE[n % 4] if n % 2 else ("'", "'")
            found = [x for x in points(client, before + opens + DREAD + closes + after) if "is part of QTN-6905" in x]
            assert found == [REFUSED], before + opens + DREAD + closes + after


def test_a_passage_between_the_two_double_marks_of_a_pair_is_read(client):
    assert ("A passage of that length that is no part of a quote and holds none gets a point of its own where the double "
            "marks of the text come in pairs and none stands straight after a figure.") in ROW
    # a made-up quotation that ends in an apostrophe, and one with a space inside its marks and a stop after them
    assert points(client, "\"It is all for the customers'\", said the crews of the pool.") == [
        NOBODY("it is all for the customers'")]
    assert points(client, "The crews said \u00ab we could not have opened \u00bb.") == [NOBODY("we could not have opened")]
    starts = ("we wait", "'til then we wait", "'90s crews wait", "... we wait", "\u2026 we wait", ". . . we wait", "'round here we wait")
    ends = ("the customers'", "the crews", "Marx'", "the good ol'", "the '90s", "a warm pool.", "the pool \u2014", "rock 'n'")
    follows = (", said the crews.", ".", "; so", ") and", "", " said the crews' manager", "said he", "\u2014so", "... so", "\u2026")
    for start in starts:
        for end in ends:
            for n, follow in enumerate(follows):
                passage = f"{start} for {end}"
                for opens, closes in DOUBLE:
                    for space in ("", " "):
                        for lead in ("The trust's crews: ", "In 2026 ", "At 5 (", "The crews of 2026 \u2014"):
                            text = f"{lead}{opens}{space}{passage}{space}{closes}{follow}"
                            low = marketing_enablement.normal(text)
                            assert passage.lower() in [p.strip() for p in marketing_enablement.quoted(low)[0]], text
                if n == len(start) % 10:
                    assert NOBODY(passage.lower()) in points(client, f'The crews: "{passage}"{follow}'), passage
    # two pairs, the first followed by a word with no space between
    for text in ("\"We wait for the customers'\"said he, and then:\"We could not have opened\"said she.",
                 "\"We wait for the pool \"said he, and \"we could not have opened\"."):
        found = points(client, text)
        assert NOBODY(text.lower().split('"')[1].strip()) in found and NOBODY("we could not have opened") in found, text


def test_a_figure_and_a_space_before_a_quotation_do_not_hide_it(client):
    without = "we could not have opened without them"
    for opens, closes in DOUBLE:
        for after in ("\u2014the words of the manager.", "\u2026", "..."):
            text = f"In 2026 {opens} {without} {closes}{after}"
            assert points(client, text) == [NOBODY(without)], text
    assert points(client, "In 2026 \"it was all for the customers'\"\u2014and she said:\"we could not have opened it\".") == [
        NOBODY("it was all for the customers'"), NOBODY("we could not have opened it")]
    assert points(client, "\" We could open for them in 2026 \"\u2014so said the manager.") == [
        NOBODY("we could open for them in 2026")]


def test_signs_of_emphasis_hide_no_quotation(client):
    without = "we could not have opened without them"
    for opens, closes in (("'", "'"), ("\u2018", "\u2019")):
        for sign in ("_", "*", "**"):
            assert points(client, f"{sign}The team said {opens}{DREAD}{closes}{sign}") == [REFUSED], sign
            assert points(client, f"{sign}{opens}{DREAD}{closes}{sign} said the crews.") == [REFUSED], sign
            assert points(client, f"{sign}{opens}{without}{closes}{sign}, he said.") == [NOBODY(without)], sign
            assert points(client, f"In the {sign}{closes}90s{sign} the crews{closes} vans were red.") == [], sign


def test_a_single_mark_opens_after_each_sign_the_docstring_names(client):
    named = " ".join(marketing_enablement.quoted.__doc__.split())
    assert ("A single mark opens at the start of the text or after a space, ( or [, a hyphen, an en dash, an em dash or a "
            "double mark, with no space after it, and so does one that only asterisks and underscores part from such a place; "
            "it closes with no space before it and no letter or figure after it.") in named
    without = "we could not have opened without them"
    for sign in ("", "so ", "(", "[", "-", "\u2013", "\u2014", "*", "_", "\""):
        assert points(client, f"{sign}'{without}', he said.") == [NOBODY(without)], sign
    for sign in ("{", "\u2015", "/", "a", "5"):
        assert points(client, f"{sign}'{without}', he said.") == [], sign
    for place in ("", "so ", "(", "[", "-", "\u2013", "\u2014", "\""):
        for signs in ("*", "_", "**", "__", "*_", "***"):
            assert points(client, f"{place}{signs}'{without}'{signs}, he said.") == [NOBODY(without)], (place, signs)
    for place in ("a", "5", "pool", "{", "/", "."):
        for signs in ("*", "_", "**", "__"):
            assert points(client, f"{place}{signs}'{without}', he said.") == [], (place, signs)


def test_a_possessive_after_a_word_in_signs_of_emphasis_opens_no_quotation(client):
    without = "we could not have opened without them"
    for mark in ("'", "\u2019"):
        for sign in ("**", "*", "_", "__"):
            for text in (f"{sign}The pool{sign}{mark}s rooms are warm and the crews{mark} vans are red.",
                         f"The {sign}trust{sign}{mark}s manager keeps the pools{mark} rooms warm.",
                         f"{sign}Corve Valley{sign}{mark}s crews keep the trust{mark}s pools and the customers{mark} rooms warm."):
                assert points(client, text) == [], text
            assert points(client, f"The {sign}trust{sign}{mark}s manager said '{without}'.") == [NOBODY(without)], (sign, mark)
            assert points(client, f"The {sign}trust{sign}{mark}s manager said {sign}'{DREAD}'{sign}.") == [REFUSED], (sign, mark)


def test_a_year_before_a_possessive_in_signs_of_emphasis_opens_no_quotation(client):
    without = "we could not have opened without them"
    for mark in ("'", "\u2019"):
        for sign in ("**", "*", "_", "__"):
            for text in (f"In {mark}26 the {sign}trust{sign}{mark}s {sign}crews{sign}{mark} vans were red.",
                         f"In the {mark}90s the {sign}trust{sign}{mark}s {sign}customers{sign}{mark} rooms were cold.",
                         f"In {mark}26 the pool{mark}s {sign}crews{sign}{mark} vans were red.",
                         f"Since {mark}05 all the {sign}pumps of 2026{sign}{mark} valves were warm."):
                assert points(client, text) == [], text
            text = f"In {mark}26 the {sign}trust{sign}{mark}s manager said '{without}'."
            assert points(client, text) == [NOBODY(without)], text


def test_a_word_cut_short_before_a_possessive_in_signs_of_emphasis_opens_no_quotation(client):
    texts = ("Rock {m}n roll kept the good {s}crews{s}{m} vans warm.", "It was {m}til the good {s}crews{s}{m} vans came.",
             "They say {m}tis the good {s}crews{s}{m} vans that came.", "Give {m}em the good {s}crews{s}{m} vans.",
             "They say {m}twas the good {s}crews{s}{m} vans that came.", "We came {m}cos the good {s}crews{s}{m} vans were red.",
             "We wait {m}til all the {s}pumps of 2026{s}{m} valves are warm.")
    assert {text.split("{m}")[1].split()[0] for text in texts} == set(marketing_enablement.WORDS_CUT_SHORT)
    for mark in ("'", "\u2019"):
        for sign in ("**", "*", "_", "__"):
            for text in texts:
                assert points(client, text.format(m=mark, s=sign)) == [], text.format(m=mark, s=sign)


def test_signs_of_emphasis_after_another_letter_end_a_quotation_that_a_year_or_a_word_cut_short_begins(client):
    for mark in ("'", "\u2019"):
        for sign in ("**", "*", "_", "__"):
            for said in (f"26 was the best year yet for the {sign}trust{sign}",
                         f"til the frost came we kept the {sign}trust{sign}"):
                text = f"{mark}{said}{mark}, said the manager."
                assert points(client, text) == [NOBODY(said)], text


def test_the_length_of_a_part_is_counted_as_the_page_says(client):
    assert ("A part counts when it holds four words or more and 12 characters or more. A space inside the marks is a "
            "character, and several together are one. The words are counted once the stops, commas, colons, semicolons, "
            "exclamation and question marks at either end of the part are left out, and a word is whatever then stands between "
            "two spaces or at an end: a dash, a comma or three dots that stand alone count as one.") in ROW
    for passage, counts in (("It is for us", True), ("It is on us", False), (" It is on us", True), ("It is on us ", True),
                            (" It is on us ", True), ("It  is  on  us", False), ("We wait for them", True),
                            ("We were waiting", False), ("Warm - cold - pools", True), ("Warm \u2013 cold pools", True),
                            ("Warm \u2014 pools again.", True), ("Warm, cold pools", False), ("- warm cold pools", True),
                            ("Warm , cold pools", True), ("Warm ... cold pools", True), ("Warm cold pools ...", False),
                            ("Warm cold pools \u2026", True), (", warm cold pools", False), ("Warm & cold pools", True),
                            ("Warm cold pools ?!", False), ("... warm cold pools.", False), ("Warm cold pools , now", True),
                            ("Warm cold pools ;", False), (": warm cold pools", False), ("Warm cold pools \u2014", True),
                            ("\u2013 warm cold pools", True), (". . warm cold pools", False)):
        for opens, closes in DOUBLE:
            text = f"{opens}{passage}{closes}, he said."
            assert points(client, text) == ([NOBODY(" ".join(passage.lower().split()))] if counts else []), text


def test_an_inch_sign_inside_a_quotation_does_not_hide_the_quotation(client):
    for text, passage in (("\"Our 22\" pipe was the best of all\", he said.", 'our 22" pipe was the best of all'),
                          ("\"Our 22\" and 30\" pipes froze every winter\".", 'our 22" and 30" pipes froze every winter'),
                          ("\"Our 22\" pipe froze in 2026\", said the manager.", 'our 22" pipe froze in 2026')):
        assert points(client, text) == [NOBODY(passage)], text
    for text in ("\"It opened in 2026\", said the manager of the 22\" pipe.", "\"It opened in 2026\", said he. The pipe is 22\"."):
        assert points(client, text) == [NOBODY("it opened in 2026")], text


def test_the_page_says_which_apostrophes_open_no_quotation(client):
    assert ("A single mark inside a word or straight after a letter (don't, O'Brien, the customers' rooms) opens no "
            "quotation. One before a year of two figures ('90s, '26) or one of six words cut short ('n', 'til, 'tis, 'twas, "
            "'em, 'cos) opens none when the next single mark outside a word stands after an s or a figure, or after "
            "asterisks and underscores that follow one, unless a double mark stands straight after the two figures.") in ROW
    words = [w.strip("'") for w in re.search(r"one of six words cut short \(([^)]*)\)", ROW)[1].split(", ")]
    assert len(words) == 6 and words == list(marketing_enablement.WORDS_CUT_SHORT)
    sent = 0
    for before in ("", "It is warm ", "The crews' vans (", "It's warm \u2014", "The \"warm pool\" of ", "It is warm\n", "O'Brien's - ",
                   "It is _"):
        for short in ["'90s", "'26", "'90's", "'05"] + ["'" + w for w in words] + ["don't", "O'Brien", "customers'", "ol'"]:
            for end in ("the crews' vans are red", "the pipe is 6' long", "the customers' (all of them)", "the crews'\nvans"):
                for text in (f"{before}{short} the pumps and {end}", f"{before}{short} pumps, he said - {end}.",
                             f"{before}{short}_ the pumps and {end}"):
                    for mark in ("'", "\u2019"):
                        low = marketing_enablement.normal(text.replace("'", mark))
                        assert marketing_enablement.quoted(low)[0] == [], text
                    sent += 1
                    if sent % 9 == 0:
                        assert points(client, text) == [], text
    # with another letter before the next mark, or another word cut short, the same words are read as a quotation
    for word in words + ["26"]:
        passage = f"{word} the pumps are warm again"
        assert points(client, f"'{passage}', said the manager.") == [NOBODY(passage)], word


def test_the_page_gives_texts_the_check_misreads(client):
    can, over = re.search(r"So it can give a point where nothing is quoted, for example in (.*), which gets one for the words after "
                          r"the quotation as well\. It can also pass over a quotation that is no part of a quote, for example in "
                          r"(`[^`]*`)\. The person who reads the draft decides\. \|", ROW).groups()
    examples = re.findall("`([^`]*)`", can)
    expected = (["round to the pool and see the crews"], ["26 the trust won marx"], ["til the good ol"],
                ["wide and the pipe is 6"], ["... it opened in '26", "26\", said the manager of the crews"])
    assert len(examples) == len(expected)
    for example, passages in zip(examples, expected):
        for mark in ("'", "\u2019"):
            assert points(client, example.replace("'", mark)) == [NOBODY(p) for p in passages], example
    assert points(client, over.strip("`")) == []


def test_a_year_before_a_closing_double_mark_opens_no_quotation(client):
    # < and > stand for the double marks that open and close
    for text, expected in (
            ("The <roaring '90s> were cold and the crews' vans were red.", []),
            ("The <roaring '90's> were cold and the crews' vans were red.", []),
            ("The pool of <summer '26> is warm and the crews' vans are red.", []),
            ("<It opened in '26>, said the manager of the crews' visits.", [NOBODY("it opened in '26")]),
            ("He said:<It opened in '26>, and so did the crews' manager.", [NOBODY("it opened in '26")]),
            ("A 22\" pipe. <It opened in '26>, said the manager of the crews' visits.", [NOBODY("it opened in '26")]),
            (f"The <roaring '90s> were cold. '{DREAD}', said the crews' manager.", [REFUSED]),
            (f"<Warm since '26>, and <{DREAD}>, said the crews' manager.", [REFUSED]),
            ("The <roaring '90s> were cold. 'We could not have opened without them', said the crews' manager.",
             [NOBODY("we could not have opened without them")])):
        for single in ("'", "\u2019"):
            for opens, closes in DOUBLE:
                written = text.replace("'", single).replace("<", opens).replace(">", closes)
                assert points(client, written) == expected, written
    # 26 inches: outside a double quotation, and after a mark with a space on both sides, which is an inch sign as well
    for text in ("'26\" pipes for all the crews', said the manager.",
                 "A \"warm pipe\", he said. '26\" pipes for all the crews', said the manager.",
                 "The 5 \" valve and '26\" pipes for all the crews', said the manager."):
        assert NOBODY("26\" pipes for all the crews") in points(client, text), text


def test_a_very_long_text_of_marks_is_read_in_step_with_its_length():
    for unit, length in (('"', 200_000), ("'\"", 25_000), ("'a' ", 25_000), ("'", 200_000), ('"a ', 200_000), ("\"a '26\" ", 200_000)):
        text = marketing_enablement.normal(unit * (length // len(unit)))
        started = time.process_time()
        marketing_enablement.quoted(text)
        assert time.process_time() - started < 4, unit  # half a second or less where the time grows in step with the length
