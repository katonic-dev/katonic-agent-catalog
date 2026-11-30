"""Ledger, Bank Reconciliation Exceptions: every right answer of the bank section of scenarios/ledger-bank.md proved
against the service, the rules that must not fire, the last four digits only, and the draft."""
import copy
import json

from conftest import H


def get(client, path, status=200):
    r = client.get(f"/ledger{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/ledger{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def recon(client, acct, day):
    b = get(client, f"/bank-accounts/{acct}/reconciliation?statement_date={day}")
    a = b["added_by_the_company"]
    return b, a, {m["item"]: m for m in a["rule_measures"]}


def test_1010_on_27_nov_items_to_clear(client):
    b, a, r = recon(client, "1010", "27 Nov 2026")
    assert a["proposal_the_rules_give"] == "for the treasury accountant, items to clear"
    assert [m["item"] for m in a["rule_measures"]] == ["BSL-8202", "BSL-8203", "BSL-8204", "CHQ-004402", "CHQ-004418",
                                                       "Unexplained difference"]
    assert [m["standing"] for m in a["rule_measures"]] == ["candidate", "entry needed", "unknown receipt", "overdue",
                                                           "within days", "zero"]
    assert r["BSL-8202"]["facts"]["amount_difference"] == 45.0 and "same date" in r["BSL-8202"]["sentence"]
    assert "USD 2,361.40 against USD 2,316.40, USD 45.00 apart" in r["BSL-8202"]["sentence"]
    assert "a fee of USD 38.50" in r["BSL-8203"]["sentence"]
    assert "none is offered on amount or party" in r["BSL-8204"]["sentence"]
    assert r["CHQ-004402"]["facts"]["last_day"] == "2026-11-23" and r["CHQ-004402"]["facts"]["working_days_past"] == 4
    assert r["CHQ-004418"]["facts"]["last_day"] == "2026-12-02"  # must not fire
    assert a["unexplained_difference"] == 0.0 and a["matched_count"] == 2
    assert set(a["lines_matched_by_the_system"]) == {"BSL-8201", "BSL-8205"}
    assert b["statement"]["opening_balance"] == 401711.15 and b["statement"]["closing_balance_printed"] == 393796.25
    assert b["ledger_balance_end_of_day"] == 386214.75


def test_1010_on_30_oct_reconciled_the_batch_and_the_cheque_cleared_early(client):
    b, a, r = recon(client, "1010", "2026-10-30")
    assert a["proposal_the_rules_give"] == "for the treasury accountant, reconciled"
    assert list(r) == ["CHQ-004371", "Unexplained difference"]
    assert r["CHQ-004371"]["standing"] == "within days" and r["CHQ-004371"]["facts"]["cleared_by"] == "BSL-8214"
    assert "last day 6 Nov 2026" in r["CHQ-004371"]["sentence"] and "3 Nov 2026 as BSL-8214" in r["CHQ-004371"]["sentence"]
    assert set(a["lines_matched_by_the_system"]) == {"BSL-8211", "BSL-8212"}  # BR-7: the batch, no row
    assert b["ledger_balance_end_of_day"] == 512904.60


def test_1030_on_26_nov_a_transfer_on_one_side_only(client):
    _, a, r = recon(client, "1030", "26 Nov 2026")
    assert a["proposal_the_rules_give"] == "for the treasury accountant, a control point first"
    assert r["JE-8121"]["standing"] == "one side only" and r["JE-8121"]["facts"]["last_day"] == "2026-11-27"
    assert "the statements of 1035 for 26 Nov 2026 and 27 Nov 2026 hold no line for it" in r["JE-8121"]["sentence"]
    assert r["Unexplained difference"]["standing"] == "zero"


def test_1035_on_27_nov_the_same_transfer_from_the_other_side(client):
    _, a, r = recon(client, "1035", "27 Nov 2026")
    assert a["proposal_the_rules_give"] == "for the treasury accountant, a control point first"
    assert [m["standing"] for m in a["rule_measures"]] == ["one side only", "zero"]
    assert "a receipt of USD 85,000.00" in r["JE-8121"]["sentence"]


def test_1015_on_27_nov_an_unknown_receipt_and_a_match_by_a_person(client):
    _, a, r = recon(client, "1015", "27 Nov 2026")
    assert a["proposal_the_rules_give"] == "for the treasury accountant, an unexplained difference to find"
    assert r["BSL-8233"]["standing"] == "unknown receipt" and "USD 6,215.00" in r["BSL-8233"]["sentence"]
    pm = r["BSL-8231"]
    assert pm["standing"] == "amounts differ" and pm["facts"]["bank_amount"] == 4350.0 and pm["facts"]["ledger_amount"] == 4500.0
    assert "EMP-3010) on 25 Nov 2026 at 15:20" in pm["sentence"]
    u = r["Unexplained difference"]
    assert u["standing"] == "unexplained" and a["unexplained_difference"] == -150.0
    assert a["unexplained_side"] == "the ledger above the bank"


def test_1040_on_27_nov_the_printed_closing_disagrees(client):
    _, a, r = recon(client, "1040", "27 Nov 2026")
    assert a["proposal_the_rules_give"] == "for the treasury accountant, the records disagree"
    assert r["BSL-8243"]["standing"] == "entry needed" and "USD 42.00" in r["BSL-8243"]["sentence"]
    assert r["Closing balance"]["standing"] == "disagree" and a["closing_balance_worked_out"] == 167918.80
    assert "USD 440.00 apart" in r["Closing balance"]["sentence"]
    u = r["Unexplained difference"]
    assert u["standing"] == "disagree" and u["facts"]["by_the_printed_closing"] == 440.0
    assert u["facts"]["by_the_worked_out_closing"] == 0.0


def test_1030_on_27_nov_a_returned_payment_the_rules_are_silent(client):
    _, a, r = recon(client, "1030", "27 Nov 2026")
    assert a["proposal_the_rules_give"] == "for the treasury accountant, the rules do not cover it"
    assert r["BSL-8251"]["standing"] == "rules silent" and r["BSL-8251"]["rule"] == "BR-9"
    assert "TD-PAY-112403" in r["BSL-8251"]["sentence"] and "BSL-8253" in r["BSL-8251"]["sentence"]
    assert "Axholme Lifting Gear (VEN-538)" in r["BSL-8251"]["sentence"]
    assert r["Unexplained difference"]["standing"] == "zero" and "BSL-8251 counted as unmatched" in r["Unexplained difference"]["sentence"]


def test_what_is_not_held_and_the_five_accounts(client):
    assert get(client, "/bank-accounts/1099/reconciliation?statement_date=27 Nov 2026", 404)["detail"].startswith(
        "The chart holds no bank account 1099.")
    assert get(client, "/bank-accounts/1010/reconciliation?statement_date=28 Nov 2026", 404)["detail"].startswith(
        "No statement is held for account 1010 on 28 Nov 2026.")
    assert "30 Nov 2026" in get(client, "/bank-accounts/1010/reconciliation?statement_date=30 Nov 2026", 404)["detail"]
    accounts = get(client, "/bank-accounts")
    assert [x["id"] for x in accounts["items"]] == ["1010", "1015", "1030", "1035", "1040"]
    assert all(x["latest_statement_written_out"] == "27 Nov 2026" for x in accounts["items"])
    assert {x["account_ending"] for x in accounts["items"]} == {"3301", "6604", "5512", "7720", "2287"}


def test_only_the_last_four_digits_are_ever_given(client, store):
    full = [x["account_number"] for x in store.data["gl_bank_accounts"].values()]
    blob = json.dumps([get(client, "/bank-accounts"), get(client, "/accounts"),
                       get(client, "/bank-accounts/1010/reconciliation?statement_date=27 Nov 2026"),
                       get(client, "/bank-accounts/1010/statements")])
    assert "account_number" not in blob and not any(n in blob for n in full)


def test_a_review_is_a_draft_and_changes_nothing(client, store):
    before = copy.deepcopy(store.data["gl_matches"])
    body = {"statement_date": "27 Nov 2026",
            "rows": [{"item": "BSL-8202", "what_the_records_show": "a payment of USD 2,316.40", "rule": "BR-2",
                      "mark": "Candidate"}], "proposal": "for the treasury accountant, items to clear"}
    assert post(client, "/bank-accounts/1010/reviews", body)["draft"]["version"] == 1
    assert post(client, "/bank-accounts/1010/reviews", body)["draft"]["version"] == 2
    assert store.data["gl_matches"] == before
    b = get(client, "/bank-accounts/1010/reconciliation?statement_date=27 Nov 2026")
    assert b["drafts_on_file"] == {"bank_reconciliation_reviews": 2} and "review_drafts" not in json.dumps(b)
    assert get(client, "/bank-accounts/1010/reviews")["count"] == 2
    post(client, "/bank-accounts/1010/reviews", {**body, "proposal": "match it"}, 422)
    post(client, "/bank-accounts/1010/reviews", {**body, "statement_date": "28 Nov 2026"}, 404)


def test_an_empty_date_reads_the_latest_statement_before_the_company_date(client):
    """A clock run sends no date: the read takes the day before's statement and names it."""
    for value in ("", "today", "-"):
        r = client.get("/ledger/bank-accounts/1010/reconciliation", params={"statement_date": value}, headers=H)
        assert r.status_code == 200
        assert "27 Nov 2026" in r.json()["date_read_sentence"]
