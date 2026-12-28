"""Payables, Expense Claim Review: every right answer of the expense section of scenarios/payables.md proved against the
service, the limits that must not fire, and the draft."""
import copy
from datetime import date

from company_demo.seed import build_all
from conftest import H


def get(client, path, status=200):
    r = client.get(f"/payables{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/payables{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def review(client, cid):
    return get(client, f"/expense-claims/{cid}/review")["added_by_the_company"]


def rows(client, cid):
    return {m["item"]: m for m in review(client, cid)["rule_measures"]}


def test_exp_7501_exactly_on_the_hotel_limit_and_the_receipt_line(client):
    a = review(client, "EXP-7501")
    assert a["proposal_the_rules_give"] == "for the expenses team lead, within policy" and a["claim_total"] == 355.5
    r = rows(client, "EXP-7501")
    assert all(m["standing"] in ("within policy", "met", "nothing found") for m in r.values())
    assert "exactly on the limit" in r["Line 2, hotel night"]["sentence"] and "USD 200.00" in r["Line 2, hotel night"]["sentence"]
    assert "Exactly USD 25.00 needs a receipt, and one is held" in r["Line 5, taxi"]["sentence"]
    assert "USD 25.00 under it" in r["Line 5, taxi"]["sentence"] and "needs no receipt" in r["Line 4, lunch"]["sentence"]
    assert r["Meals of 17 Nov 2026"]["facts"]["total"] == 48.5 and r["Meals of 18 Nov 2026"]["facts"]["total"] == 18.0
    assert max(m["facts"].get("days_to_submit", 0) for m in r.values()) == 7
    assert "USD 75,000.00" in r["Approver"]["sentence"] and r["Split check"]["standing"] == "nothing found"


def test_exp_7502_mileage_hotel_meals_over_and_a_receipt_missing(client):
    a = review(client, "EXP-7502")
    assert a["proposal_the_rules_give"] == "back to the claimant for receipts or corrections" and a["claim_total"] == 381.0
    r = rows(client, "EXP-7502")
    assert r["Line 1, mileage"]["standing"] == "over the limit" and r["Line 1, mileage"]["facts"]["mileage_worked_out"] == 95.4
    assert r["Line 1, mileage"]["facts"]["difference"] == 10.6
    assert r["Line 2, hotel night"]["standing"] == "over the limit" and r["Line 2, hotel night"]["facts"]["amount_over"] == 15.0
    assert r["Meals of 23 Nov 2026"]["standing"] == "over the limit" and r["Meals of 23 Nov 2026"]["facts"]["amount_over"] == 8.0
    assert r["Line 5, parking"]["standing"] == "receipt missing" and r["Line 3, lunch"]["standing"] == "within policy"
    assert r["Approver"]["standing"] == "met"


def test_exp_7503_the_claimant_approves_and_a_split(client):
    a = review(client, "EXP-7503")
    assert a["proposal_the_rules_give"] == "for the expenses team lead, a control point first"
    r = rows(client, "EXP-7503")
    assert r["Line 1, training course"]["standing"] == "within policy"
    assert r["Approver"]["standing"] == "control point" and "the claimant" in r["Approver"]["sentence"]
    assert "Clemence Ardley (EMP-3032)" in r["Approver"]["sentence"]
    assert r["Split check"]["standing"] == "control point" and r["Split check"]["facts"]["together"] == 1940.0
    assert "EXP-7513, USD 960.00" in r["Split check"]["sentence"] and "G6 or above" in r["Split check"]["sentence"]
    other = rows(client, "EXP-7513")
    assert other["Approver"]["standing"] == "met" and other["Split check"]["standing"] == "control point"


def test_exp_7504_the_receipt_and_the_card_line_disagree(client):
    a = review(client, "EXP-7504")
    assert a["proposal_the_rules_give"] == "for the expenses team lead, the records disagree" and a["claim_total"] == 300.0
    line = rows(client, "EXP-7504")["Line 2, hotel night"]
    assert line["standing"] == "disagree" and "USD 10.00 under it" in line["sentence"] and "USD 14.00 over it" in line["sentence"]
    assert "CCL-8801" in line["sentence"] and rows(client, "EXP-7504")["Meals of 20 Nov 2026"]["facts"]["total"] == 52.0


def test_exp_7505_a_category_the_policy_does_not_hold_and_the_60th_day(client):
    a = review(client, "EXP-7505")
    assert a["proposal_the_rules_give"] == "for the expenses team lead, the policy does not cover it" and a["claim_total"] == 185.0
    r = rows(client, "EXP-7505")
    assert r["Line 1, home working equipment: desk chair"]["standing"] == "rules silent"
    net = r["Line 2, phone and internet at home"]
    assert net["standing"] == "within policy" and "exactly on the limit" in net["sentence"]
    assert net["facts"]["days_to_submit"] == 60 and "28 Sep 2026, on the last day, in time" in net["sentence"]


def test_plain_claims_and_the_one_not_held(client):
    for cid in ("EXP-7511", "EXP-7512", "EXP-7514", "EXP-7515"):
        assert get(client, f"/expense-claims/{cid}")["state"] == "paid"
        assert review(client, cid)["proposal_the_rules_give"] == "for the expenses team lead, within policy"
    assert "EXP-7599" in get(client, "/expense-claims/EXP-7599/review", 404)["detail"]
    assert {x["id"] for x in get(client, "/expense-claims?claimant_id=EMP-3036")["items"]} == {"EXP-7503", "EXP-7513"}
    assert get(client, "/expense-claims?submitted_on=2026-11-26")["count"] == 3
    assert get(client, "/expense-claims?submitted_on=today")["count"] == 0


def test_a_review_is_a_draft_and_changes_nothing(client, store):
    before = copy.deepcopy(store.data["ap_expense_claims"]["EXP-7501"])
    body = {"rows": [{"line_or_check": "Line 2, hotel night", "what_the_records_show": "USD 200.00, exactly the limit",
                      "rule": "EX-1", "mark": "within policy"}], "proposal": "for the expenses team lead, within policy."}
    assert post(client, "/expense-claims/EXP-7501/reviews", body)["draft"]["version"] == 1
    assert {k: v for k, v in store.data["ap_expense_claims"]["EXP-7501"].items() if k != "review_drafts"} == before
    assert get(client, "/expense-claims/EXP-7501")["drafts_on_file"] == {"expense_claim_reviews": 1}
    post(client, "/expense-claims/EXP-7501/reviews", {**body, "proposal": "approve the claim"}, 422)
    assert get(client, "/expense-claims/EXP-7501/reviews")["count"] == 1


def test_forty_arrivals_each_keep_the_answer_of_their_kind(client):
    made = [client.post("/admin/simulate/expense-claim", headers=H).json()["item_id"] for _ in range(40)]
    right = ("for the expenses team lead, within policy", "back to the claimant for receipts or corrections",
             "back to the claimant for receipts or corrections")
    assert [review(client, i)["proposal_the_rules_give"] for i in made] == [right[n % 3] for n in range(40)]


def test_the_month_of_the_phone_line_is_the_month_of_its_expense_date():
    for day, words in ((date(2026, 11, 30), "phone and internet at home, September"),
                       (date(2027, 2, 27), "phone and internet at home, December")):
        assert build_all(day)["ap_expense_claims"]["EXP-7505"]["lines"][1]["description"] == words
