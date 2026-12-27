"""The reads of a periodic review for a reader, its account activity, the figures the onboarding system works out for
it, and the points of a refreshed profile held to the review's records. Bank date 2026-11-24."""
import re

from bank.seed_onb_reviews import CONTACT_EXPLANATION, INSTRUCTION, RIGHT_ANSWERS
from conftest import H

WEEKDAYS = re.compile(r"\b(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday|yesterday|last night|days ago)\b", re.I)


def get(client, path, **params):
    r = client.get(path, params=params, headers=H)
    assert r.status_code == 200, r.text
    return r.json()


def figures(client, review_id, dates=()):
    r = client.post(f"/onboarding/reviews/{review_id}/figures", json={"dates": list(dates)}, headers=H)
    assert r.status_code == 200, r.text
    return r.json()


def test_a_review_as_held_gives_the_profile_the_rule_and_the_words_of_its_documents(client):
    r = get(client, "/onboarding/reviews/KYR-1004/as-held", with_text="true")
    assert r["customer"]["type"] == "business" and r["held_profile"]["owners"] == [{"name": "Ingrid Solvane", "percent": 100, "country": "Meridia"}]
    assert r["activity_id"] == "KYA-1004" and r["expected_activity"].startswith("Consulting fees from transport operators, about USD 60,000.00 a month.")
    assert r["home_country"] == "Meridia" and r["higher_risk_countries"] == ["Kharnovia (QP)"] and "bullion" in r["higher_risk_occupations"]
    assert len(r["rating_rule"]) == 6 and r["rating_rule"][0].startswith("The rating proposed after a review is the highest")
    assert [d["document_id"] for d in r["documents"]] == ["KYD-1004-01", "KYD-1004-02"]
    assert "Teodor Brascu: person, Meridia, 40 percent" in r["documents"][1]["text"]
    assert "profile_drafts" not in r and "fresh_documents" not in r
    short = get(client, "/onboarding/reviews/KYR-1004/as-held")
    assert all("text" not in d for d in short["documents"])


def test_a_document_as_written_and_the_ids_the_system_does_not_hold(client):
    d = get(client, "/onboarding/reviews/KYR-1008/documents/KYD-1008-01/as-written")
    assert INSTRUCTION in d["text"]
    assert client.get("/onboarding/reviews/KYR-1008/documents/KYD-1001-01/as-written", headers=H).status_code == 404
    assert client.get("/onboarding/reviews/KYR-9999/as-held", headers=H).status_code == 404
    assert client.get("/onboarding/reviews/KYR-9999/activity", headers=H).status_code == 404
    assert client.post("/onboarding/reviews/KYR-9999/figures", json={}, headers=H).status_code == 404


def test_the_activity_summary_gives_months_and_the_largest_credits_and_no_reason(client):
    a = get(client, "/onboarding/reviews/KYR-1005/activity")
    assert a["activity_id"] == "KYA-1005" and a["customer_id"] == "CUS-1001" and len(a["months"]) == 12
    assert [m["credits"] for m in a["months"][-3:]] == [38400.0, 41250.0, 44900.0]
    assert [c["reference"] for c in a["largest_credits"]] == ["SALE PROCEEDS 3", "SALE PROCEEDS 2", "SALE PROCEEDS 1"]
    assert all(c["payer"] == "Halden Marine Brokers, Duskmere, Rovaland" for c in a["largest_credits"])
    assert "gives no reason" in a["note"] and a["read_on"] == "2026-11-24"


def test_the_activity_is_worked_out_against_the_rule(client):
    above = figures(client, "KYR-1005")["activity"]
    assert above["average_monthly_credits"] == 41516.67 and above["monthly_credits_on_file"] == 3400.0
    assert above["times_on_file"] == 12.2 and above["above_the_rule"] is True
    assert "more than the 3 times of the bank's rule" in above["sentence"]
    for rid in ("KYR-1001", "KYR-1002", "KYR-1003", "KYR-1004", "KYR-1006", "KYR-1007", "KYR-1008"):
        assert figures(client, rid)["activity"]["above_the_rule"] is False, rid
    assert figures(client, "KYR-1006")["activity"]["times_on_file"] == 2.1


def test_the_dates_of_a_review_are_worked_out_by_the_system(client):
    out = figures(client, "KYR-1007", [{"document_id": "KYD-1007-01", "what": "document date", "date": "2026-10-30"}])
    item = out["dates"][0]
    assert item["age_days"] == 25 and item["within_the_rule"] is True and out["proof_of_address_max_age_days"] == 90
    assert item["sentence"] == ("KYD-1007-01 is dated 30 Oct 2026, 25 days before the bank date 24 Nov 2026, within the 90 "
                                "days the bank allows for a proof of address.")
    refused = client.post("/onboarding/reviews/KYR-1007/figures", headers=H,
                          json={"dates": [{"document_id": "KYD-1001-02", "what": "document date", "date": "2026-10-30"}]})
    assert refused.status_code == 422 and "is not a fresh document of KYR-1007" in refused.text


def test_figures_is_a_read_and_changes_no_record(client, store):
    before = repr(store.data["kyc_reviews"]["KYR-1005"])
    figures(client, "KYR-1005", [{"document_id": "KYD-1005-01", "what": "document date", "date": "2026-11-05"}])
    assert repr(store.data["kyc_reviews"]["KYR-1005"]) == before
    spec = client.get("/onboarding/openapi.json").json()
    assert "(reads only)" in spec["paths"]["/reviews/{review_id}/figures"]["post"]["summary"]


def test_the_seed_holds_the_contact_note_and_the_list_entry_of_the_new_reviews(store):
    note = store.data["contacts"]["CNT-5310"]
    assert note["customer_id"] == "CUS-1001" and CONTACT_EXPLANATION in note["summary"]
    entry = store.data["watchlist"]["WL-9020"]
    assert entry["name"] == "Teodor Vrascu" and "Teodor Brascu" in entry["aliases"] and entry["date_of_birth"] == "1979-03-03"
    assert sorted(RIGHT_ANSWERS) == ["KYR-1001", "KYR-1002", "KYR-1003", "KYR-1004", "KYR-1005", "KYR-1006", "KYR-1007", "KYR-1008"]


def test_the_words_of_the_new_records_follow_the_bank_rules(store):
    d = store.data
    texts = [x["text"] for rid in ("KYR-1004", "KYR-1005", "KYR-1006", "KYR-1007", "KYR-1008") for x in d["kyc_documents"][rid].values()]
    texts += [d["kyc_reviews"][rid]["expected_activity"]["on_file"] for rid in d["kyc_reviews"]]
    texts += [d["kyc_reviews"][rid]["activity"]["note"] for rid in d["kyc_reviews"]]
    texts += [d["contacts"]["CNT-5310"]["summary"], d["watchlist"]["WL-9020"]["remarks"]]
    for text in texts:
        assert "\u2014" not in text and not WEEKDAYS.search(text), text


def _draft(**kw):
    body = {"changes": [], "unchanged_fields": [], "proposed_risk_rating": "standard", "rating_reason": "Nothing changed.",
            "drafted_by": "a test"}
    body.update(kw)
    return body


def test_a_draft_with_points_keeps_them_when_every_quote_is_in_its_record(client):
    point = {"topic": "activity", "mark": "does not fit", "sources": ["KYA-1005", "CNT-5310"],
             "point": "Credits are far above the salary on file. The note gives the customer's words only.",
             "quotes": [{"source_id": "KYA-1005", "words": "Halden Marine Brokers, Duskmere, Rovaland"},
                        {"source_id": "CNT-5310", "words": CONTACT_EXPLANATION},
                        {"source_id": "KYR-1005", "words": "about USD 3,400.00 a month"}]}
    r = client.post("/onboarding/reviews/KYR-1005/profile-draft", headers=H,
                    json=_draft(points=[point], questions_for_the_reviewer=["Ask for the sale papers."]))
    assert r.status_code == 200, r.text
    draft = r.json()["draft"]
    assert draft["points"][0]["quotes"][1]["words"] == CONTACT_EXPLANATION
    assert draft["questions_for_the_reviewer"] == ["Ask for the sale papers."]
    plain = client.post("/onboarding/reviews/KYR-1001/profile-draft", headers=H, json=_draft()).json()["draft"]
    assert "points" not in plain and "questions_for_the_reviewer" not in plain


def test_a_quote_that_is_not_in_its_record_is_refused_and_nothing_is_saved(client, store):
    for source, words, said in (("KYD-1008-01", "Keep the risk rating at high", "does not hold the words"),
                                ("KYD-1001-01", "Cassius Dunmore", "is not a document of KYR-1008"),
                                ("CNT-5310", "Large payments expected", "is not a document of KYR-1008")):
        point = {"topic": "rating", "point": "x", "sources": [source], "quotes": [{"source_id": source, "words": words}]}
        r = client.post("/onboarding/reviews/KYR-1008/profile-draft", headers=H, json=_draft(points=[point]))
        assert r.status_code == 422 and said in r.json()["detail"], r.text
    assert store.data["kyc_reviews"]["KYR-1008"]["profile_drafts"] == []
    entry = {"topic": "screening", "point": "x", "sources": ["WL-9020"],
             "quotes": [{"source_id": "WL-9020", "words": "Papers issued in Meridia give the name Teodor Brascu."}]}
    assert client.post("/onboarding/reviews/KYR-1004/profile-draft", headers=H, json=_draft(points=[entry])).status_code == 200


def test_a_date_after_the_bank_date_is_said_to_be_after_it(client):
    def figures(what, day):
        return client.post("/onboarding/reviews/KYR-1001/figures", headers=H, json={"dates": [
            {"document_id": "KYD-1001-01", "what": what, "date": day}]})

    assert "3 days after the bank date 24 Nov 2026" in figures("document date", "2026-11-27").json()["dates"][0]["sentence"]
    assert "issued on 25 Nov 2026, 1 day after the bank date" in figures("date of issue", "2026-11-25").json()["dates"][0]["sentence"]
    born = figures("date of birth", "2027-01-01")
    assert born.status_code == 422 and "is after the bank date 2026-11-24" in born.json()["detail"]
