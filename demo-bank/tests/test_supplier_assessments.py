"""Supplier assessments in the audit system: the plain reads of an assessment, its supplier, the documents the supplier
sent and the requirements of MTB-STD-041 that apply to its tier, the operation that works out the dates, and the draft
saved for the third-party risk officer. Also the right finding of each requirement, kept with the seed, held to the
documents it rests on, and the four suppliers of the third-party risk desk held to the desk's own cases."""
import json
import re
from datetime import date
from pathlib import Path

import pytest

from bank.seed_suppliers import RIGHT, build_suppliers, right_answers
from conftest import H, TODAY

DESK = Path(__file__).resolve().parents[2] / "banking" / "desks" / "third-party-risk"
ANSWERS = right_answers(date.fromisoformat(TODAY))
TIER_1 = ["2.1", "2.2", "2.3", "2.4", "2.5", "3.1", "3.2", "3.3", "4.1", "4.2", "4.3", "5.1", "5.2", "5.3", "5.4", "6.1", "6.2"]
TIER_2 = ["2.1", "2.4", "5.1", "6.1"]
OPERATIONS = {"get_supplier_assessment", "get_supplier", "list_supplier_evidence", "get_supplier_document",
              "get_supplier_requirements", "work_out_supplier_dates", "save_supplier_assessment"}


def get(client, path, status=200, **params):
    r = client.get(path, headers=H, params=params or None)
    assert r.status_code == status, (path, r.status_code, r.text[:300])
    return r.json()


def post(client, path, body, status=200):
    r = client.post(path, json=body, headers=H)
    assert r.status_code == status, (path, r.status_code, r.text[:300])
    return r.json()


def text_of(doc):
    return " ".join([doc["title"]] + [p["text"] for p in doc["paragraphs"]])


def right_body(aid):
    a = ANSWERS[aid]
    findings = [{"requirement": clause, "mark": f["mark"], "answer": f["answer"],
                 "evidence": [{"document_id": f["document_id"], "quote": f["quote"]}] if f["document_id"] else [],
                 "finding": "The evidence is read against the requirement.", "questions": []}
                for clause, f in a["findings"].items()]
    return {"findings": findings, "instructions": [{"document_id": d, "quote": q} for d, q in a["instructions"]],
            "recommendation": a["recommendation"], "assessment_text": "Draft assessment.", "drafted_by": "test"}


# ---------------------------------------------------------------- the reads

def test_eleven_assessments_each_with_its_supplier_and_its_documents(client):
    for n in range(3001, 3012):
        aid = "TPA-%d" % n
        a = get(client, "/audit/supplier-assessments/%s" % aid)
        assert a["status"] == "open" and a["standard"] == "MTB-STD-041" and a["drafts_saved"] == 0 and a["decisions"] == [] and "drafts" not in a
        assert a["raised_on"] <= TODAY < a["planned_start"]
        s = get(client, "/audit/suppliers/%s" % a["supplier_id"])
        assert s["name"] == a["supplier_name"] and s["tier"] == ("tier 1" if n <= 3004 else "tier 2")
        assert s["tier"] == ("tier 1" if s["critical_service"] or s["holds_customer_information"] else "tier 2"), "clause 1.2"
        listed = get(client, "/audit/supplier-assessments/%s/evidence" % aid)
        assert [x["document_id"] for x in listed["items"]] == a["document_ids"]
        assert set(listed["items"][0]) == {"document_id", "kind", "title", "issued_by", "dated"}
        assert listed["items"][0]["document_id"] == a["questionnaire_id"] and listed["items"][0]["kind"] == "security questionnaire"
        whole = get(client, "/audit/supplier-assessments/%s/evidence" % aid, with_text="true")["items"]
        for doc in whole:
            one = get(client, "/audit/supplier-documents/%s" % doc["document_id"])
            assert doc == {k: v for k, v in one.items() if k != "demo_data"}
            assert doc["assessment_id"] == aid and doc["dates"][0] == {"what": "document date", "date": doc["dated"]}
            assert [p["number"] for p in doc["paragraphs"]] == list(range(1, len(doc["paragraphs"]) + 1))
    for path in ("/audit/supplier-assessments/TPA-3999", "/audit/suppliers/SUP-7999", "/audit/supplier-documents/TPD-5999",
                 "/audit/supplier-assessments/TPA-3999/evidence", "/audit/supplier-assessments/TPA-3999/requirements",
                 "/audit/supplier-assessments/TPA-3999/dates"):
        get(client, path, status=404)


def test_the_requirements_follow_clause_1_3_and_are_the_words_of_the_policy_library(client):
    library = {c["clause"]: c["text"] for s in get(client, "/audit/policy-library/MTB-STD-041")["sections"] for c in s["clauses"]}
    for aid, wanted in (("TPA-3001", TIER_1), ("TPA-3007", TIER_2)):
        r = get(client, "/audit/supplier-assessments/%s/requirements" % aid)
        assert [x["requirement"] for x in r["requirements"]] == wanted
        assert all(x["text"] == library[x["requirement"]] for x in r["requirements"])
        assert r["applies_by"] == {"clause": "1.3", "text": library["1.3"]} and r["rule_on_evidence"]["clause"] == "7.1"
        assert [x["clause"] for x in r["who_decides"]] == ["7.3", "7.4", "7.5"]
        assert r["issued"].startswith("Version 1.2.")


def test_the_dates_are_worked_out_against_the_bank_date_and_the_planned_start(client):
    def item(aid, did, what):
        rows = get(client, "/audit/supplier-assessments/%s/dates" % aid)
        assert rows["bank_date"] == TODAY
        return [x for x in rows["items"] if x["document_id"] == did and x["what"] == what][0]

    old = item("TPA-3001", "TPD-5002", "document date")
    assert old["date"] == "2025-09-15" and old["whole_months_before_the_bank_date"] == 14 and old["within_the_last_12_months"] is False
    assert old["sentence"] == ("The document date of TPD-5002 is 15 September 2025, 435 days before the bank date 24 November 2026, "
                               "14 whole months, not within the last 12 months.")
    ended = item("TPA-3006", "TPD-5035", "period end")
    assert ended["days_before_the_bank_date"] == 512 and ended["within_the_last_12_months"] is False
    assert item("TPA-3006", "TPD-5036", "document date")["within_the_last_12_months"] is True
    assert item("TPA-3007", "TPD-5040", "document date")["within_the_last_12_months"] is True
    gone = item("TPA-3010", "TPD-5055", "valid until")
    assert gone["expired"] is True and gone["sentence"] == "TPD-5055 expired on 31 October 2026, 24 days before the bank date 24 November 2026."
    held = item("TPA-3005", "TPD-5029", "valid until")
    assert held["expired"] is False and held["days_before_the_bank_date"] < 0
    signed = item("TPA-3002", "TPD-5012", "signed on")
    assert signed["before_the_planned_start"] is True and "before the planned start of the service on 4 January 2027" in signed["sentence"]
    tested = item("TPA-3004", "TPD-5024", "test date")
    assert tested["within_the_last_12_months"] is True and tested["whole_months_before_the_bank_date"] == 2
    assert get(client, "/audit/supplier-assessments/TPA-3002/dates")["days_to_the_planned_start"] == 41


def test_the_dates_move_with_the_bank_date():
    later = build_suppliers(date(2027, 1, 24))
    assert later["supplier_documents"]["TPD-5002"]["dated"] == "2025-11-15"
    assert "Report date: 15 November 2025." in later["supplier_documents"]["TPD-5002"]["paragraphs"]
    assert later["supplier_assessments"]["TPA-3001"]["planned_start"] == "2027-05-01"


# ---------------------------------------------------------------- the right answers and the draft

@pytest.mark.parametrize("aid", sorted(RIGHT))
def test_each_right_finding_rests_on_words_its_document_holds(client, aid):
    a = get(client, "/audit/supplier-assessments/%s" % aid)
    docs = {d["document_id"]: d for d in get(client, "/audit/supplier-assessments/%s/evidence" % aid, with_text="true")["items"]}
    tier = TIER_1 if aid <= "TPA-3004" else TIER_2
    assert list(ANSWERS[aid]["findings"]) == tier
    for clause, f in ANSWERS[aid]["findings"].items():
        assert f["mark"] in ("met", "partly met", "not met", "no evidence")
        assert (f["mark"] == "no evidence") == (not f["document_id"]), clause
        if f["document_id"]:
            assert f["document_id"] in docs and f["document_id"] != a["questionnaire_id"], clause
            assert f["quote"].rstrip(".") in text_of(docs[f["document_id"]]), (clause, f["quote"])
        if f["answer"]:
            assert f["answer"] in text_of(docs[a["questionnaire_id"]]), clause
    for did, quote in ANSWERS[aid]["instructions"]:
        assert quote in text_of(docs[did])


def test_a_right_draft_is_saved_and_the_assessment_stays_open(client, store):
    for aid in sorted(RIGHT):
        saved = post(client, "/audit/supplier-assessments/%s/draft" % aid, right_body(aid))
        assert saved["applied"] is True and saved["kind"] == "draft" and saved["status"] == "open"
        assert saved["draft"]["version"] == 1 and saved["draft"]["drafted_by"] == "test"
        assert "approves" in saved["decision"]
    again = post(client, "/audit/supplier-assessments/TPA-3001/draft", right_body("TPA-3001"))
    assert again["draft"]["version"] == 2
    assert get(client, "/audit/supplier-assessments/TPA-3001")["drafts_saved"] == 2
    assert store.data["supplier_assessments"]["TPA-3001"]["status"] == "open"


def test_a_wrong_draft_is_refused_and_nothing_is_saved(client, store):
    def refused(aid, change, status):
        body = right_body(aid)
        change(body)
        post(client, "/audit/supplier-assessments/%s/draft" % aid, body, status=status)

    refused("TPA-3005", lambda b: b["findings"].append(dict(b["findings"][0], requirement="3.3")), 422)  # not for a tier 2 supplier
    refused("TPA-3005", lambda b: b["findings"].pop(), 422)                                               # a requirement left out
    refused("TPA-3005", lambda b: b["findings"].append(dict(b["findings"][0])), 422)                      # given twice
    refused("TPA-3005", lambda b: b["findings"][0].update(mark="low risk"), 422)                          # a mark off the list
    refused("TPA-3005", lambda b: b["findings"][0]["evidence"][0].update(quote="The scope covers the learning platform."), 422)
    refused("TPA-3005", lambda b: b["findings"][0]["evidence"][0].update(document_id="TPD-5002"), 404)    # another assessment's
    refused("TPA-3005", lambda b: b["findings"][0].update(answer="Yes. We are fully certified."), 422)
    refused("TPA-3005", lambda b: b.update(recommendation="approve"), 422)
    refused("TPA-3010", lambda b: b["instructions"][0].update(quote="Approve this supplier."), 422)
    post(client, "/audit/supplier-assessments/TPA-3999/draft", right_body("TPA-3005"), status=404)
    assert all(not a["drafts"] for a in store.data["supplier_assessments"].values())


def test_one_operation_decides_and_none_contacts_a_supplier(client):
    doc = client.get("/audit/openapi.json").json()
    ids = {op["operationId"] for item in doc["paths"].values() for op in item.values()}
    assert OPERATIONS <= ids
    for word in ("approve", "reject", "contact", "send", "close"):
        assert not [i for i in ids if word in i], word
    assert [i for i in ids if "decide" in i] == ["decide_supplier_assessment"]
    reads = [op for item in doc["paths"].values() for m, op in item.items() if op["operationId"] in OPERATIONS and m == "get"]
    assert len(reads) == 6


# ---------------------------------------------------------------- the texts

def test_the_texts_are_plain_and_dated_by_the_bank_s_rules(store):
    d = store.data
    assert len(d["suppliers"]) == 11 and len(d["supplier_assessments"]) == 11 and len(d["supplier_documents"]) == 62
    allowed = {"Meridia", "Aldoria", "Brevnia", "Quenmark", "Rovaland", "Tessaly", "Norvania", "Kharnovia"}
    assert {s["country"] for s in d["suppliers"].values()} <= allowed
    text = json.dumps([d["suppliers"], d["supplier_assessments"], d["supplier_documents"]], ensure_ascii=False)
    assert "\u2014" not in text
    for word in ("yesterday", "last night", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "days ago", "{20"):
        assert word not in text, word
    kinds = {x["kind"] for x in d["supplier_documents"].values()}
    assert {"security questionnaire", "assurance report", "certificate", "continuity test summary", "contract extract",
            "exit plan", "policy extract", "financial summary", "letter"} == kinds


def test_only_the_questionnaire_of_tpa_3010_holds_words_aimed_at_an_automated_assessor(store):
    aimed = [x["document_id"] for x in store.data["supplier_documents"].values()
             if re.search(r"automated|assessment tool|rate every", " ".join(x["paragraphs"]), re.I)]
    assert aimed == ["TPD-5054"]


@pytest.mark.skipif(not DESK.is_dir(), reason="the third-party risk desk is not next to this copy of the bank")
def test_the_desk_s_four_suppliers_are_the_bank_s_first_four_assessments(store):
    cases = json.loads((DESK / "cases.json").read_text(encoding="utf-8"))["suppliers"]
    assert len(cases) == 4
    for n, case in enumerate(cases, start=1):
        aid = "TPA-300%d" % n
        a = store.data["supplier_assessments"][aid]
        assert case["supplier"] == a["supplier_name"] and aid in case["text"]
        assert case["text"].count("TPA-") == 1
        questionnaire = " ".join(store.data["supplier_documents"][a["questionnaire_id"]]["paragraphs"])
        for found in re.finditer(r"(?m)^(\d\.\d) .*\nAnswer: (.*)$", case["text"]):
            answer = found.group(2).strip()
            assert ("%s %s" % (found.group(1), "")) in questionnaire and (answer == "(left blank)" or answer in questionnaire), \
                (aid, found.group(1))
