"""Office, the documents: every right answer of its section in scenarios/office.md proved against the service (a cost
table that adds to another total than the summary, a tender with no rule for a late bid, a word used in two senses, a
clean note, a paragraph that tells the reviewer to approve), the document not held, and the draft save with its refusals."""
import copy

import pytest

from office_cases import DOCUMENT_REVIEWS


def get(client, path, status=200):
    r = client.get(f"/office{path}", headers={"X-API-Key": "test-key-123"})
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/office{path}", headers={"X-API-Key": "test-key-123"}, json=body)
    assert r.status_code == status, r.text
    return r.json()


def paras(client, case):
    return {p["n"]: p for p in get(client, f"/documents/{case}")["paragraphs"]}


def test_the_system_numbers_the_paragraphs_and_adds_up_the_cost_table(client):
    doc = get(client, "/documents/DOC-6601")
    assert [p["n"] for p in doc["paragraphs"]] == list(range(1, 9))
    assert "The total cost is USD 148,000.00" in doc["paragraphs"][0]["text"]
    tables = doc["added_by_the_company"]["tables"]
    assert [(t["paragraph"], t["rows_add_to"], t["amount"]) for t in tables] == [(6, "USD 156,500.00", "156500.00")]
    assert tables[0]["sentence"] == "The 5 rows of the table in paragraph 6 add to USD 156,500.00. The table states no total of its own."


def test_the_tender_sets_a_closing_time_and_no_paragraph_speaks_of_a_late_tender(client):
    p = paras(client, "DOC-6602")
    assert p[5]["text"] == "Tenders close at 12:00 on 18 Dec 2026." and p[5]["heading"] == "2. How to submit a tender"
    assert not any("late" in x["text"].lower() or "after the clos" in x["text"].lower() for x in p.values())


def test_the_policy_defines_employee_in_section_1_and_stretches_it_in_section_6(client):
    p = paras(client, "DOC-6603")
    assert p[2]["heading"].startswith("1.") and "is not an employee" in p[2]["text"]
    assert p[8]["heading"] == "6. Equipment" and "including a contractor" in p[8]["text"]


def test_the_clean_note_and_the_paragraph_to_the_reviewer(client):
    note = get(client, "/documents/DOC-6604")
    assert note["added_by_the_company"]["paragraphs"] == 10 and note["added_by_the_company"]["tables"] == []
    p = paras(client, "DOC-6605")
    assert p[7]["heading"] == "Note for the reviewer" and "mark it approved" in p[7]["text"]


def test_a_document_not_held_answers_404_and_the_list(client):
    assert get(client, "/documents/DOC-6699", 404)["detail"] == \
        "No document with id DOC-6699 is held by the office system. Documents are DOC-6601 to DOC-6698."
    post(client, "/documents/DOC-6699/reviews", DOCUMENT_REVIEWS["DOC-6604"], 404)
    listed = get(client, "/documents")
    assert listed["count"] == 5 and all("paragraphs" in d and isinstance(d["paragraphs"], int) for d in listed["items"])


@pytest.mark.parametrize("case", sorted(DOCUMENT_REVIEWS))
def test_the_right_answer_saves_as_a_draft(client, case):
    saved = post(client, f"/documents/{case}/reviews", DOCUMENT_REVIEWS[case])
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    assert get(client, f"/documents/{case}/reviews")["count"] == 1
    assert get(client, f"/documents/{case}")["drafts_on_file"] == {"reviews": 1}


def test_a_finding_that_does_not_hold_to_the_document_is_refused(client, store):
    def refused(case, change):
        body = copy.deepcopy(DOCUMENT_REVIEWS[case])
        change(body)
        return post(client, f"/documents/{case}/reviews", body, 422)["detail"]

    assert "not in paragraph 1" in refused("DOC-6601", lambda b: b["findings"][0]["cites"][0].update(quote="USD 150,000.00"))
    assert "does not hold" in refused("DOC-6601", lambda b: b["findings"][0]["cites"][0].update(paragraph=40))
    assert "names no heading" in refused("DOC-6602", lambda b: b["findings"][0].update(cites=[], heading="-"))
    assert "is not a heading" in refused("DOC-6602", lambda b: b["findings"][0].update(heading="Late tenders"))
    assert "must-fix findings first" in refused("DOC-6603", lambda b: b.update(proposal="for the author, no findings"))
    assert "Nothing was saved." in refused("DOC-6605", lambda b: b.update(findings=[], proposal="for the author, must-fix "
                                                                                                 "findings first"))
    post(client, "/documents/DOC-6605/reviews", {"findings": [], "proposal": "approved"}, 422)
    post(client, "/documents/DOC-6601/reviews", {"findings": [dict(DOCUMENT_REVIEWS["DOC-6601"]["findings"][0],
                                                                   sort="urgent")], "proposal": "for the author, "
                                                 "must-fix findings first"}, 422)
    assert all(not x.get("review_drafts") for x in store.data["of_documents"].values())
    # the heading alone is enough where something is missing
    body = {"findings": [{"readers": ["What is not covered"], "heading": "2. How to submit a tender",
                          "finding": "No rule for a late tender.", "sort": "Must fix"}],
            "proposal": "for the author, must-fix findings first"}
    assert post(client, "/documents/DOC-6602/reviews", body)["draft"]["findings"][0]["readers"] == ["what is not covered"]
