"""Receivables, Credit Limit Review: every right answer of the credit section of scenarios/receivables.md proved against
the service, the rules that must not fire, the invoice read, the draft, the arrival and the reset."""
import copy
from pathlib import Path

from conftest import H

ROOT = Path(__file__).resolve().parent.parent


def get(client, path, status=200):
    r = client.get(f"/receivables{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/receivables{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def review(client, cus):
    a = get(client, f"/customers/{cus}/credit-review")["added_by_the_company"]
    return a, {m["item"]: m for m in a["rule_measures"]}


ITEMS = ["Request", "Exposure", "Days sales outstanding", "Payment history", "Overdue", "Approver", "New customer",
         "Credit insurance", "Balance"]


def test_cus_601_every_rule_met_and_the_prepaid_order_counts_nothing(client):
    a, r = review(client, "CUS-601")
    assert [m["item"] for m in a["rule_measures"]] == ITEMS
    assert a["proposal_the_rules_give"] == "for the credit controller, every rule met"
    assert a["exposure"] == 57000.0 and a["headroom"] == 3000.0 and a["open_invoice_balance"] == 31000.0
    assert r["Exposure"]["facts"]["exposure_if_prepayments_were_not_taken_off"] == 69000.0  # must not fire
    assert a["days_sales_outstanding"] == 41.0 and a["sales_of_the_90_days"] == 68000.0
    assert len(a["late_payments_in_the_12_months"]) == 2
    assert [m["standing"] for m in a["rule_measures"]] == ["met"] * 8 + ["does not apply"]
    assert "USD 60,000.00 is within it" in r["Credit insurance"]["sentence"]


def test_cus_602_rules_not_met(client):
    a, r = review(client, "CUS-602")
    assert a["proposal_the_rules_give"] == "for the credit controller, rules not met to weigh"
    assert a["exposure"] == 72000.0 and a["headroom"] == 8000.0
    assert a["days_sales_outstanding"] == 64.3 and a["sales_of_the_90_days"] == 78412.5 and "19.3 over" in r["Days sales outstanding"]["sentence"]
    assert sorted(x["days_late"] for x in a["late_payments_in_the_12_months"]) == [6, 9, 12, 21]
    assert r["Overdue"]["standing"] == "not met" and "SI-9103, USD 22,000.00, 65 days past due (due 26 Sep 2026)" in r["Overdue"]["sentence"]
    assert r["Credit insurance"]["standing"] == "not met" and "USD 5,000.00 over the cap" in r["Credit insurance"]["sentence"]
    assert [r[k]["standing"] for k in ("Exposure", "Approver", "New customer", "Balance")] == ["met", "met", "met", "does not apply"]


def test_cus_603_exactly_on_two_limits_and_a_control_point(client):
    a, r = review(client, "CUS-603")
    assert a["proposal_the_rules_give"] == "for the credit controller, a control point first"
    assert a["exposure"] == 71000.0 and a["headroom"] == 19000.0
    assert a["days_sales_outstanding"] == 60.0 and r["Days sales outstanding"]["standing"] == "met"  # must not fire
    assert r["Overdue"]["standing"] == "met" and "60 days past due (due 1 Oct 2026)" in r["Overdue"]["sentence"]  # must not fire
    assert len(a["late_payments_in_the_12_months"]) == 2 and r["Payment history"]["standing"] == "met"
    assert r["Approver"]["standing"] == "control point" and r["Approver"]["facts"]["amount_over"] == 40000.0
    assert r["Credit insurance"]["standing"] == "does not apply"


def test_cus_604_the_statement_disagrees_and_six_months_today(client):
    a, r = review(client, "CUS-604")
    assert a["proposal_the_rules_give"] == "for the credit controller, the records disagree"
    assert r["Balance"]["standing"] == "disagree"
    assert "SI-9111 paid on 24 Nov 2026 by EHT-5521, which no receipt holds" in r["Balance"]["sentence"]
    assert "statement of 25 Nov 2026 USD 12,000.00" in r["Balance"]["sentence"]
    assert (a["exposure"], a["headroom"]) == (36500.0, 3500.0)
    s = a["by_the_statement"]
    assert (s["exposure"], s["headroom"], s["days_sales_outstanding"]) == (27000.0, 13000.0, 22.5)
    assert a["days_sales_outstanding"] == 40.3
    assert r["New customer"]["standing"] == "met" and "6 months today, not new" in r["New customer"]["sentence"]  # must not fire
    assert a["new_until"] == "2026-11-30"


def test_cus_605_a_temporary_limit_the_rules_are_silent(client):
    a, r = review(client, "CUS-605")
    assert a["proposal_the_rules_give"] == "for the credit controller, the rules do not cover it"
    assert r["Request"]["standing"] == "rules silent"
    assert (a["exposure"], a["headroom"], a["days_sales_outstanding"]) == (38600.0, 6400.0, 38.7)
    assert r["New customer"]["standing"] == "not met" and "new until 12 Jan 2027" in r["New customer"]["sentence"]
    assert "USD 25,000.00 over the USD 20,000.00" in r["New customer"]["sentence"]
    assert r["Credit insurance"]["standing"] == "does not apply"


def test_what_is_not_held_and_no_open_request(client):
    assert "CUS-699" in get(client, "/customers/CUS-699/credit-review", 404)["detail"]
    none = get(client, "/customers/CUS-606/credit-review")
    assert none["sentence"] == "No credit limit request is open for CUS-606." and none["request_open"] is False
    assert get(client, "/credit-requests?state=open")["count"] == 5
    assert {x["state"] for x in get(client, "/credit-requests?customer_id=CUS-619")["items"]} == {"declined"}
    assert get(client, "/credit-requests?requested_on=today")["items"][0]["customer_id"] == "CUS-605"


def test_the_invoice_read(client):
    inv = get(client, "/invoices/SI-9101")
    assert inv["id"] == "SI-9101" and inv["due_date"] == "2026-12-10" and inv["added_by_the_company"]["days_past_due_today"] is None
    assert get(client, "/invoices/SI-9103")["added_by_the_company"]["days_past_due_today"] == 65
    assert get(client, "/invoices/SI-9121")["due_date_printed"] == "2026-11-08"
    cn = get(client, "/invoices/SI-9123")
    assert cn["kind"] == "credit note" and cn["approved_by"] is None and cn["corrects"] == "SI-9122"
    assert "SI-9199" in get(client, "/invoices/SI-9199", 404)["detail"]
    assert get(client, "/invoices?customer_id=CUS-602&open=true")["count"] == 3


def test_a_review_is_a_draft_and_changes_nothing(client, store):
    before = copy.deepcopy(store.data["ar_credit"])
    body = {"rows": [{"check": "Request", "what_the_records_show": "x", "rule": "CR-9", "mark": "Met"}],
            "proposal": "for the credit controller, every rule met."}
    assert post(client, "/customers/CUS-601/credit-reviews", body)["draft"]["version"] == 1
    assert post(client, "/customers/CUS-601/credit-reviews", body)["draft"]["version"] == 2
    assert store.data["ar_credit"] == before and store.data["ar_credit_requests"]["CLR-9501"]["state"] == "open"
    assert get(client, "/customers/CUS-601/credit-review")["drafts_on_file"] == {"credit_limit_reviews": 2}
    assert get(client, "/customers/CUS-601/credit-reviews")["count"] == 2
    post(client, "/customers/CUS-601/credit-reviews", {**body, "proposal": "raise it"}, 422)
    post(client, "/customers/CUS-606/credit-reviews", body, 409)


def test_the_arrival_follows_the_customer_and_replaces_its_own_request(client, store):
    seen = []
    for _ in range(6):
        out = client.post("/admin/simulate/credit-limit-request", headers=H).json()
        cus = store.data["ar_credit_requests"][out["item_id"]]["customer_id"]
        seen.append((cus, review(client, cus)[0]["proposal_the_rules_give"]))
    assert seen[:5] == [("CUS-640", "for the credit controller, every rule met"),
                        ("CUS-641", "for the credit controller, a control point first"),
                        ("CUS-642", "for the credit controller, rules not met to weigh"),
                        ("CUS-643", "for the credit controller, every rule met"),
                        ("CUS-644", "for the credit controller, a control point first")]
    assert seen[5][0] == "CUS-640"
    assert sum(1 for x in store.data["ar_credit_requests"].values() if x["customer_id"] == "CUS-640" and x["state"] == "open") == 1
    _, r = review(client, "CUS-642")
    assert "new until 1 Apr 2027" in r["New customer"]["sentence"]
    client.post("/admin/reset/receivables", headers=H)
    assert not any(x.get("added_by_arrival") for x in store.data["ar_credit_requests"].values())


def test_reset_puts_receivables_back_and_leaves_the_ledger_alone(client, store):
    body = {"rows": [{"check": "Request", "what_the_records_show": "x", "mark": "met"}],
            "proposal": "for the credit controller, every rule met"}
    post(client, "/customers/CUS-602/credit-reviews", body)
    client.post("/ledger/journals/JE-8102/reviews", headers=H, json={
        "rows": [{"check": "Balance", "what_the_records_show": "x", "mark": "error"}],
        "proposal": "back to the preparer, corrections first"})
    client.post("/admin/reset/receivables", headers=H)
    assert "review_drafts" not in store.data["ar_credit_requests"]["CLR-9502"]
    assert store.data["gl_journals"]["JE-8102"].get("review_drafts")


def test_every_case_is_in_the_scenarios_file():
    text = (ROOT / "scenarios" / "receivables.md").read_text(encoding="utf-8")
    assert text.startswith("## Receivables (system: receivables)")
    for case in ("CUS-601", "CUS-602", "CUS-603", "CUS-604", "CUS-605", "CUS-699"):
        assert case in text, case


BLANKS = ("", "  ", "\t", "\u00a0", "\u200b", "\u3164", "\u115f", "-", "\u2013")
W = "what_the_records_show"
SAVES = [
    ("/customers/CUS-601/credit-reviews", ("check", W), "met", "for the credit controller, every rule met"),
    ("/collections/drafts", ("account", "overdue_ageing_and_score"), "excluded", "for the credit controller, no letter is due"),
    ("/budget-lines/commentaries?cost_centre_id=CC-115&month=2026-10", ("account_line", "budget_actual_and_variance"),
     "explained", "for the finance business partner, fully explained"),
    ("/refund-requests/RFR-6701/reviews", ("check", W), "matched", "for the credit controller, matched and approved"),
]


def test_no_save_takes_a_needed_text_that_shows_nothing(client):
    for path, fields, mark, proposal in SAVES:
        body = {"rows": [{**{k: "words" for k in fields}, "mark": mark}], "proposal": proposal}
        for k in fields:
            for blank in BLANKS:
                post(client, path, {**body, "rows": [{**body["rows"][0], k: blank}]}, 422)
        saved = post(client, path, {**body, "drafted_by": "\u3164 "})["draft"]
        assert (saved["version"], saved["drafted_by"]) == (1, "agent"), path
        assert post(client, path, {**body, "drafted_by": "Halla Prothero"})["draft"]["drafted_by"] == "Halla Prothero"


def test_the_rules_read_gives_every_rule(client):
    held = [x["id"] for x in get(client, "/rules")["items"]]
    assert held == [f"{a}-{n}" for a, last in (("CR", 9), ("DN", 9), ("BV", 7), ("RV", 6)) for n in range(1, last + 1)]
