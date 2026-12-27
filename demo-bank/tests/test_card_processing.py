"""Card processing (system: processing): authorisations and how they cleared, chargebacks with the scheme's time limits
and the merchant's evidence, and the check of both (SCENARIOS.md, Card processing)."""

import json
import re
from datetime import date
from pathlib import Path

import pytest

from added_operations import added
from bank.seed import build_all
from conftest import H, TODAY

ROOT = Path(__file__).resolve().parent.parent
DASH = chr(0x2014)
OPERATIONS = {"list_card_authorisations", "get_card_authorisation", "get_chargeback_rules", "list_chargebacks", "get_chargeback",
              "list_chargeback_assessments", "save_chargeback_assessment", "decide_chargeback_response",
              "close_unanswered_chargeback", "raise_chargeback", "check_card_processing"}
NEW_SETS = ("cp_authorisations", "cp_chargebacks", "cp_rules")
DECIDE = {"decision": "pre_arbitration", "decided_by": "A. Officer", "reason": "The refund never reached the card."}


def get(client, path, expect=200, **params):
    r = client.get("/processing" + path, headers=H, params=params or None)
    assert r.status_code == expect, (path, r.status_code, r.text[:300])
    return r.json()


def post(client, path, body, expect=200):
    r = client.post("/processing" + path, headers=H, json=body)
    assert r.status_code == expect, (path, r.status_code, r.text[:300])
    return r.json()


def changed(client):
    return client.get("/admin/changes", headers=H).json()["record_sets"]


def test_the_operations_of_the_system(client):
    doc = client.get("/processing/openapi.json").json()
    ops = {op["operationId"]: op for item in doc["paths"].values() for op in item.values()}
    assert set(ops) == OPERATIONS | added("processing")
    assert {n for n, op in ops.items() if op["x-effect"] == "change"} == {"decide_chargeback_response", "close_unanswered_chargeback", "raise_chargeback"} | added("processing")
    assert {n for n, op in ops.items() if op["x-effect"] == "draft"} == {"save_chargeback_assessment"}
    assert DASH not in json.dumps(doc, ensure_ascii=False) and all(len(op["description"]) > 80 for op in ops.values())


def test_the_seed_changes_no_card_payment_and_no_dispute_and_adds_one_payment(store):
    data = build_all(date.fromisoformat(TODAY))
    assert len(data["card_transactions"]) == 67 and list(data["disputes"]) == ["DSP-6001"] and len(data["cards"]) == 11
    assert sum(1 for t in data["card_transactions"].values() if t["disputed"]) == 1
    assert DASH not in json.dumps({k: data[k] for k in NEW_SETS}, ensure_ascii=False)
    for a in data["cp_authorisations"].values():
        for tid in a["cleared_by"]:
            t = data["card_transactions"][tid]
            assert (t["card_id"], t["amount"], t["merchant"], t["date"]) == (a["card_id"], a["amount"], a["merchant"], a["date"])
        if a["hold_id"]:
            hold = data["dep_holds"][a["hold_id"]]
            assert (hold["account_id"], hold["amount"], hold["kind"]) == (a["account_id"], a["amount"], "card_authorisation")
            assert a["status"] not in ("pending", "expired") or hold["expires_on"] == a["expires_on"]
    for c in data["cp_chargebacks"].values():
        t = data["card_transactions"][c["card_transaction_id"]]
        assert (t["amount"], t["merchant"], t["date"], t["card_id"]) == (c["amount"], c["merchant"], c["transaction_date"], c["card_id"])


def test_authorisations_and_one_cleared_twice(client):
    assert get(client, "/authorisations")["count"] == 10 and get(client, "/authorisations", status="pending")["count"] == 2
    assert [a["authorisation_id"] for a in get(client, "/authorisations", card_id="CRD-2004")["items"]] == ["AUT-8010", "AUT-8009"]
    a = get(client, "/authorisations/AUT-8005")
    assert a["cleared_by"] == ["CTX-2003-D01", "CTX-2003-D02"] and a["total_cleared"] == 84.0 and a["cleared_above_authorised"] == 42.0
    one = get(client, "/authorisations/AUT-8006")
    assert one["total_cleared"] == 34.05 and one["cleared_above_authorised"] == 0.0
    assert "blocked" in get(client, "/authorisations/AUT-8010")["note"] and get(client, "/authorisations/AUT-8001")["expires_on"] == "2026-11-29"
    get(client, "/authorisations/AUT-0000", expect=404)


def test_the_rules_and_the_time_limits_worked_out(client):
    rules = get(client, "/rules")
    assert [r["rule_id"] for r in rules["items"]] == ["CB-1", "CB-2", "CB-3", "CB-4", "CB-5"]
    assert (rules["raise_within_days"], rules["merchant_answers_within_days"], rules["bank_answers_within_days"]) == (120, 21, 14)
    assert "21 days" in rules["items"][1]["text"] and "14 days" in rules["items"][2]["text"] and "120 days" in rules["items"][0]["text"]
    rows = {c["chargeback_id"]: c for c in get(client, "/chargebacks")["items"]}
    assert {k: (v["stage"], v["waiting_for"], v["days_left"]) for k, v in rows.items()} == {
        "CBK-5001": ("raised", "the merchant", 13), "CBK-5002": ("represented", "the bank", 8), "CBK-5003": ("represented", "the bank", 9),
        "CBK-5004": ("represented", "the bank", -3), "CBK-5005": ("raised", "the merchant", -7),
        "CBK-5006": ("closed_for_cardholder", None, None)}
    assert get(client, "/chargebacks", stage="represented")["count"] == 3 and get(client, "/chargebacks", card_id="CRD-2010")["count"] == 1
    c = get(client, "/chargebacks/CBK-5002")
    w = c["worked_out"]
    assert w["deadlines"]["bank_answers_by"] == "2026-12-02" and w["deadlines"]["sentence"] == "The bank has until 2026-12-02 to answer: 8 days from 2026-11-24."
    assert w["authorisation"]["amount_authorised"] == w["authorisation"]["amount_cleared"] == 34.05
    assert w["credits_from_the_merchant_since_the_payment"] == [] and w["credits_from_the_merchant_total"] == 0
    assert "2026-11-17" in c["evidence"][0]["text"] and "queued" in c["evidence"][1]["text"] and "assessments" not in c
    assert get(client, "/chargebacks/CBK-5001")["dispute_id"] == "DSP-6001"
    get(client, "/chargebacks/CBK-0000", expect=404)


def test_the_check_names_the_five_cases(client):
    c = get(client, "/processing-check")
    assert c["count"] == 5 and c["saved"] is False
    by = {f["kind"]: f for f in c["items"]}
    assert by["authorisation_cleared_twice"]["record_ids"] == ["AUT-8005", "CTX-2003-D01", "CTX-2003-D02"] and by["authorisation_cleared_twice"]["amount"] == 42.0
    assert by["authorisation_expired_hold_active"]["record_ids"] == ["AUT-8002", "HLD-7002"]
    assert by["bank_deadline_passed"]["record_ids"] == ["CBK-5004"] and "2026-11-21, 3 days before 2026-11-24" in by["bank_deadline_passed"]["sentence"]
    assert by["merchant_deadline_passed"]["record_ids"] == ["CBK-5005"] and "2026-11-17, 7 days before 2026-11-24" in by["merchant_deadline_passed"]["sentence"]
    assert by["cardholder_not_credited"]["record_ids"] == ["CBK-5006"] and by["cardholder_not_credited"]["amount"] == 84.2


@pytest.mark.parametrize("day", ["2026-11-24", "2027-03-02"])
def test_the_cases_are_the_same_on_any_bank_date(day):
    from bank.systems.processing import deadlines, findings
    data = build_all(date.fromisoformat(day))
    assert sorted(f["record_ids"][0] for f in findings(data, day)) == ["AUT-8002", "AUT-8005", "CBK-5004", "CBK-5005", "CBK-5006"]
    assert [deadlines(c, day)["days_left"] for c in data["cp_chargebacks"].values()] == [13, 8, 9, -3, -7, None]


def test_a_hold_released_in_account_servicing_clears_the_finding_here(client):
    r = client.post("/deposits/holds/HLD-7002/release", headers=H, json={"released_by": "A. Officer", "reason": "Expired."})
    assert r.status_code == 200
    assert "authorisation_expired_hold_active" not in get(client, "/processing-check")["by_kind"]


def test_an_assessment_is_a_draft(client):
    body = {"recommendation": "pre_arbitration", "summary": "No credit from Lantern Books reached ACC-1014-01 since 2026-10-25.",
            "points": [{"evidence_id": "CBK-5002-E1", "finding": "Says a refund was sent; none is booked."},
                       {"evidence_id": "cbk-5002-e2", "finding": "The till shows the refund as queued, not sent."}]}
    wrong = post(client, "/chargebacks/CBK-5002/assessments", {**body, "points": [{"evidence_id": "CBK-5003-E1", "finding": "x"}]}, expect=422)
    assert "CBK-5003-E1 is not evidence on CBK-5002" in wrong["detail"]
    assert "stage raised" in post(client, "/chargebacks/CBK-5001/assessments", body, expect=409)["detail"]
    assert changed(client) == {}
    saved = post(client, "/chargebacks/CBK-5002/assessments", body)
    assert saved["kind"] == "draft" and saved["draft"]["version"] == 1
    c = get(client, "/chargebacks/CBK-5002")
    assert c["stage"] == "represented" and c["decision"] is None and c["assessments_on_file"] == 1
    assert get(client, "/chargebacks/CBK-5002/assessments")["items"][0]["recommendation"] == "pre_arbitration"


def test_answering_a_representment_and_its_refusals(client):
    late = post(client, "/chargebacks/CBK-5004/decision", DECIDE, expect=409)
    assert "2026-11-21" in late["detail"] and "CB-3" in late["detail"] and late["applied"] is False
    assert "no representment to answer" in post(client, "/chargebacks/CBK-5001/decision", DECIDE, expect=409)["detail"]
    post(client, "/chargebacks/CBK-5002/decision", {"decision": "pre_arbitration"}, expect=422)
    assert changed(client) == {}
    r = post(client, "/chargebacks/CBK-5002/decision", DECIDE)
    assert r["chargeback"]["stage"] == "pre_arbitration" and r["chargeback"]["decision"]["decided_by"] == "A. Officer"
    r = post(client, "/chargebacks/CBK-5003/decision", {**DECIDE, "decision": "accept_representment", "reason": "The receipt shows USD 26.70."})
    assert r["chargeback"]["stage"] == "closed_for_merchant" and r["chargeback"]["events"][-1]["event"] == "accept_representment"
    assert "pre_arbitration" in post(client, "/chargebacks/CBK-5002/decision", DECIDE, expect=409)["detail"]
    assert get(client, "/chargebacks", stage="represented")["count"] == 1 and list(changed(client)) == ["cp_chargebacks"]


def test_closing_an_unanswered_chargeback_and_raising_one(client, store):
    early = post(client, "/chargebacks/CBK-5001/close-unanswered", {"closed_by": "A. Officer"}, expect=409)
    assert "2026-12-07" in early["detail"] and "13 days" in early["detail"]
    waiting = post(client, "/chargebacks/CBK-5002/close-unanswered", {"closed_by": "A. Officer"}, expect=409)["detail"]
    assert "The bank has until 2026-12-02 to answer CBK-5002, 8 days" in waiting and "Nothing was changed" in waiting
    r = post(client, "/chargebacks/CBK-5005/close-unanswered", {"closed_by": "A. Officer"})
    assert r["chargeback"]["stage"] == "closed_for_cardholder" and "CB-2" in r["chargeback"]["decision"]["reason"]
    assert "merchant_deadline_passed" not in get(client, "/processing-check")["by_kind"]
    new = {"dispute_id": "DSP-6001", "category": "processing_error", "reason": "duplicate_processing", "raised_by": "A. Officer"}
    assert "already has chargeback CBK-5001" in post(client, "/chargebacks", new, expect=409)["detail"]
    post(client, "/chargebacks", {**new, "dispute_id": "DSP-9999"}, expect=404)
    d = client.post("/cards/cards/CRD-2001/disputes", headers=H, json={"transaction_ids": ["CTX-2001-U01", "CTX-2001-U02"], "reason": "not_recognised"}).json()
    made = post(client, "/chargebacks", {**new, "dispute_id": d["dispute"]["dispute_id"], "category": "fraud", "reason": "card_lost"})
    assert [(c["chargeback_id"], c["card_transaction_id"], c["days_left"]) for c in made["chargebacks"]] == [
        ("CBK-5501", "CTX-2001-U01", 21), ("CBK-5502", "CTX-2001-U02", 21)]
    store.data["card_transactions"]["CTX-2003-D01"]["date"] = "2026-07-01"
    d2 = client.post("/cards/cards/CRD-2003/disputes", headers=H, json={"transaction_ids": ["CTX-2003-D01"], "reason": "wrong_amount"}).json()
    old = post(client, "/chargebacks", {**new, "dispute_id": d2["dispute"]["dispute_id"]}, expect=409)
    assert "146 days" in old["detail"] and "CB-1 allows 120 days" in old["detail"]


def test_the_readme_and_the_scenarios_describe_the_system(store):
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "| processing | `/processing` |" in readme
    for name in ("check_card_processing", "get_chargeback", "save_chargeback_assessment", "decide_chargeback_response"):
        assert name in readme, name
    section = (ROOT / "SCENARIOS.md").read_text(encoding="utf-8").split("## Card processing (system: processing)")[1].split("\n## ")[0]
    assert DASH not in section
    for needle in ("CBK-5001", "CBK-5002", "CBK-5003", "CBK-5004", "CBK-5005", "AUT-8005", "AUT-8002", "pre_arbitration", "accept_representment", "CB-3"):
        assert needle in section, needle
    held = set(store.data["cp_chargebacks"]) | set(store.data["cp_authorisations"]) | set(store.data["card_transactions"]) | set(store.data["disputes"])
    held |= set(store.data["dep_holds"]) | set(store.data["cards"]) | {e["evidence_id"] for c in store.data["cp_chargebacks"].values() for e in c["evidence"]}
    named = set(re.findall(r"\b(?:CBK|AUT|CTX|DSP|HLD|CRD)-[A-Z0-9]+(?:-[A-Z0-9]+)?\b", section))
    assert named and not {n for n in named if n not in held}, {n for n in named if n not in held}


def test_a_payment_is_counted_once_in_a_dispute(client, store):
    body = {"transaction_ids": ["CTX-2001-U01", "CTX-2001-U01"], "reason": "not_recognised"}
    r = client.post("/cards/cards/CRD-2001/disputes", headers=H, json=body)
    assert r.status_code == 422 and "CTX-2001-U01 is given twice" in r.json()["detail"] and changed(client) == {}
    r = client.post("/cards/cards/CRD-2001/disputes", headers=H, json={**body, "transaction_ids": ["CTX-2001-U01"]})
    assert r.json()["dispute"]["dispute_id"] == "DSP-6002" and r.json()["dispute"]["amount"] == 389.0


def test_a_payment_of_another_card_is_not_found_as_the_description_says(client):
    r = client.post("/cards/cards/CRD-2002/disputes", headers=H, json={"transaction_ids": ["CTX-2001-U01"], "reason": "not_recognised"})
    assert r.status_code == 404
    words = client.get("/cards/openapi.json").json()["paths"]["/cards/{card_id}/disputes"]["post"]["description"]
    assert "with 404 if a payment does not belong to this card" in words
