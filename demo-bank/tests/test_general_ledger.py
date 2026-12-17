"""General ledger (system: ledger): the journals posted from the records of the product systems, the trial balance, the
control accounts, the journals entered by people and the check of every batch (SCENARIOS.md, General ledger)."""

import json
import re
from datetime import date
from pathlib import Path

import pytest

from bank.seed import build_all
from bank.seed_ledger import build_batches, held_days
from conftest import H, TODAY

ROOT = Path(__file__).resolve().parent.parent
DASH = chr(0x2014)
OPERATIONS = {"list_ledger_accounts", "get_ledger_account", "list_account_postings", "list_accounting_periods", "get_posting_rules",
              "list_journals", "get_journal", "get_trial_balance", "get_control_report", "list_interface_batches",
              "get_interface_batch", "list_suspense_items", "list_journal_drafts", "save_journal_draft", "post_journal_draft",
              "reverse_journal", "post_interface_batch", "check_general_ledger"}
NEW_SETS = ("gl_accounts", "gl_posting_rules", "gl_periods", "gl_journals", "gl_journal_drafts")
DRAFT = {"description": "Cash sent to the central bank", "reason": "The branch held more cash than its limit.", "drafted_by": "A. Clerk",
         "lines": [{"account_code": "1100", "debit": 5000}, {"account_code": "1010", "credit": 5000}]}
REVERSE = {"reversed_by": "C. Controller", "reason": "The batch is in the ledger twice."}
LATE = {"posted_by": "C. Controller", "reason": "No journal carries the batch."}
CASES = {"interface_batch_not_posted": 1, "interface_batch_posted_twice": 1, "manual_posting_on_control_account": 1,
         "suspense_item_past_limit": 1}


def get(client, path, expect=200, **params):
    r = client.get("/ledger" + path, headers=H, params=params or None)
    assert r.status_code == expect, (path, r.status_code, r.text[:300])
    return r.json()


def post(client, path, body, expect=200):
    r = client.post("/ledger" + path, headers=H, json=body)
    assert r.status_code == expect, (path, r.status_code, r.text[:300])
    return r.json()


def changed(client):
    return client.get("/admin/changes", headers=H).json()["record_sets"]


def differing(client):
    return {(r["account_code"], r["currency"]): r["difference"] for r in get(client, "/control-accounts")["items"] if not r["agrees"]}


def test_the_operations_of_the_system(client):
    doc = client.get("/ledger/openapi.json").json()
    ops = {op["operationId"]: op for item in doc["paths"].values() for op in item.values()}
    assert set(ops) == OPERATIONS
    assert {n for n, op in ops.items() if op["x-effect"] == "change"} == {"post_journal_draft", "reverse_journal", "post_interface_batch"}
    assert {n for n, op in ops.items() if op["x-effect"] == "draft"} == {"save_journal_draft"}
    assert DASH not in json.dumps(doc, ensure_ascii=False) and all(len(op["description"]) > 80 for op in ops.values())


def test_the_seed_adds_its_own_record_sets_and_changes_no_other(store):
    data = build_all(date.fromisoformat(TODAY))
    assert sorted(k for k in data if k.startswith("gl_")) == sorted(NEW_SETS) and data["gl_journal_drafts"] == {}
    assert len(data["transactions"]) == 671 and round(sum(a["balance"] for a in data["accounts"].values() if a["currency"] == "USD"), 2) == 649730.84
    assert sum(ln["outstanding"] for ln in data["loans"].values()) == 712200.0 and len(data["ln_receipts"]) == 2
    assert DASH not in json.dumps({k: data[k] for k in NEW_SETS}, ensure_ascii=False)
    assert len(data["gl_accounts"]) == 11 and len(data["gl_posting_rules"]) == 17 and len(data["gl_journals"]) == 118
    assert data == build_all(date.fromisoformat(TODAY)), "the same date gives the same data"


def test_every_record_of_the_product_systems_is_in_one_batch_and_every_journal_balances(store):
    data, today = store.data, date.fromisoformat(TODAY)
    assert held_days(today) == ("2026-08-27", "2026-11-23")
    batches = build_batches(data, *held_days(today))
    seen = [e["record_id"] for b in batches.values() for e in b["entries"]]
    assert len(seen) == len(set(seen)) == 671 + 13 and set(data["transactions"]) <= set(seen)
    repayments = {p["repayment_id"] for rec in data["ln_servicing"].values() for p in rec["repayments"]}
    assert set(seen) - set(data["transactions"]) == repayments | set(data["ln_receipts"]) | {"LN-9001"} and len(repayments) == 10
    for j in data["gl_journals"].values():
        assert round(sum(l["debit"] for l in j["lines"]), 2) == round(sum(l["credit"] for l in j["lines"]), 2) > 0, j["journal_id"]
        assert all((l["debit"] > 0) != (l["credit"] > 0) for l in j["lines"]) and j["period"] == j["accounting_date"][:7]
    by_source = {}
    for j in data["gl_journals"].values():
        by_source[j["source"]] = by_source.get(j["source"], 0) + 1
    assert by_source == {"deposits_interface": 108, "loans_interface": 9, "manual": 1}
    assert len(batches) == 117 and sum(1 for b in batches.values() if b["currency"] == "EUR") == 20


def test_a_journal_is_the_entries_of_its_day_posted_by_rule(client, store):
    j = get(client, "/journals/JNL-10118")
    assert (j["batch_id"], j["source"], j["business_date"], j["posted_at"], j["prepared_by"]) == (
        "GLB-DEP-20261123", "deposits_interface", "2026-11-23", "2026-11-24 01:10", "End of day run")
    day = [t for t in store.data["transactions"].values() if t["date"] == "2026-11-23"]
    total = lambda kind: round(sum(t["amount"] for t in day if t["type"] == kind), 2)
    assert [(l["account_code"], l["debit"], l["credit"], l["rule_id"], l["entries"]) for l in j["lines"]] == [
        ("1100", total("transfer_in"), 0.0, "PR-01", 1), ("2100", 0.0, total("transfer_in"), "PR-01", 1),
        ("2100", total("transfer_out"), 0.0, "PR-04", 1), ("1100", 0.0, total("transfer_out"), "PR-04", 1),
        ("2100", total("card_purchase"), 0.0, "PR-06", 3), ("1100", 0.0, total("card_purchase"), "PR-06", 3)]
    assert j["total_debits"] == j["total_credits"] == 16029.09 and j["batch"]["state"] == "posted" and len(day) == 5
    assert j["lines"][1]["account_name"] == "Customer deposits, control account"
    b = get(client, "/batches/GLB-DEP-20261123")
    assert [r["record_id"] for r in b["records"]] == sorted(t["transaction_id"] for t in day) and b["journal_ids"] == ["JNL-10118"]
    assert b["lines_of_the_entries"] == b["journals"][0]["lines"] and b["effects"] == []
    drawn = get(client, "/batches/GLB-LNS-20260910")
    assert [(r["record_id"], r["event"]) for r in drawn["records"]] == [("LN-9001", "loan_drawn"), ("RPY-9101-01", "repayment_from_account")]
    assert drawn["debits_of_the_entries"] == 250210.0 and drawn["state"] == "posted"
    rules = get(client, "/posting-rules")
    assert rules["count"] == 17 and get(client, "/posting-rules", source="loans_interface")["count"] == 5
    assert [(l["side"], l["account_code"], l["amount"]) for l in rules["items"][13]["lines"]] == [
        ("debit", "2200", "amount"), ("credit", "4100", "interest"), ("credit", "1400", "principal")]
    get(client, "/journals/JNL-1", expect=404)
    get(client, "/batches/GLB-DEP-20261124", expect=404)


def test_the_trial_balance_balances_in_each_currency(client, store):
    tb = get(client, "/trial-balance")
    usd, eur = tb["currencies"]
    assert (usd["currency"], usd["total_debit_balances"], usd["total_credit_balances"], usd["balances"]) == ("USD", 1234809.86, 1234809.86, True)
    assert (eur["currency"], eur["total_debit_balances"], eur["total_credit_balances"], eur["balances"]) == ("EUR", 32017.35, 32017.35, True)
    rows = {r["account_code"]: r for r in usd["accounts"]}
    assert len(rows) == 11 and rows["2100"]["brought_forward_credit"] == 359084.87 and rows["2100"]["balance_credit"] == 666059.79
    assert rows["1400"]["balance_debit"] == 717934.43 and rows["3100"]["balance_credit"] == 317445.48 and rows["1700"]["debits"] == 0.0
    early = get(client, "/trial-balance", as_at="2026-09-30")
    assert [c["balances"] for c in early["currencies"]] == [True, True] and early["currencies"][0]["total_debit_balances"] == 989123.5
    assert "before 2026-08-27" in get(client, "/trial-balance", expect=422, as_at="2026-01-01")["detail"]
    assert "after the bank's date" in get(client, "/trial-balance", expect=422, as_at="2026-12-01")["detail"]
    # the balance brought forward on the control account and every booked entry since give the customer balances
    net = sum(t["amount"] if t["direction"] == "credit" else -t["amount"] for t in store.data["transactions"].values() if t["currency"] == "USD")
    assert round(359084.87 + net, 2) == round(sum(a["balance"] for a in store.data["accounts"].values() if a["currency"] == "USD"), 2)


def test_the_control_report_sets_the_ledger_against_the_records(client, store):
    report = get(client, "/control-accounts")
    rows = {(r["account_code"], r["currency"]): r for r in report["items"]}
    assert list(rows) == [("1400", "USD"), ("2100", "USD"), ("2100", "EUR"), ("2200", "USD"), ("2300", "USD")]
    assert report["differing"] == 3 and report["posted_through"] == "2026-11-23" and report["first_day_held"] == "2026-08-27"
    loans, deposits = rows[("1400", "USD")], rows[("2100", "USD")]
    assert (loans["ledger_balance"], loans["subledger_balance"], loans["difference"]) == (717934.43, 712200.0, 5734.43)
    assert loans["subledger_balance"] == sum(ln["outstanding"] for ln in store.data["loans"].values())
    assert (loans["differs_since"], loans["days_outstanding"]) == ("2026-10-05", 50)
    assert [(w["kind"], w["record_ids"], w["amount"]) for w in loans["explained_by"]] == [("interface_batch_not_posted", ["GLB-LNS-20261005"], 5734.43)]
    assert (deposits["ledger_balance"], deposits["subledger_balance"], deposits["difference"]) == (666059.79, 649730.84, 16328.95)
    assert deposits["subledger_balance"] == round(sum(a["balance"] for a in store.data["accounts"].values() if a["currency"] == "USD"), 2)
    assert [(w["kind"], w["amount"]) for w in deposits["explained_by"]] == [("interface_batch_posted_twice", 16828.95),
                                                                           ("manual_posting_on_control_account", -500.0)]
    assert (deposits["differs_since"], deposits["days_outstanding"]) == ("2026-11-18", 6)
    assert rows[("2100", "EUR")]["agrees"] is True and rows[("2100", "EUR")]["ledger_balance"] == store.data["accounts"]["ACC-1022-03"]["balance"]
    assert (rows[("2200", "USD")]["ledger_balance"], rows[("2200", "USD")]["subledger_balance"]) == (275.0, 0.0)
    suspense = rows[("2300", "USD")]
    assert suspense["agrees"] is True and suspense["ledger_balance"] == 2372.17
    assert suspense["ledger_balance"] == client.get("/loans/receipts", headers=H, params={"status": "unallocated"}).json()["total_unallocated"]
    assert all(r["unexplained"] == 0 for r in rows.values()), "every difference is one of the cases"
    one = get(client, "/accounts/2100")
    assert one["control"] == [deposits, rows[("2100", "EUR")]] and one["posting_by_hand"] is False and len(one["rules"]) == 12
    assert [a["account_code"] for a in get(client, "/accounts", role="control")["items"]] == ["1400", "2100"]
    assert get(client, "/accounts")["count"] == 11
    get(client, "/accounts/9999", expect=404)


def test_the_check_names_the_four_cases_and_nothing_else(client):
    c = get(client, "/ledger-check")
    assert c["count"] == 4 and c["by_kind"] == CASES and c["saved"] is False and c["control_accounts_differing"] == 3
    missing, twice, by_hand, waiting = c["items"]
    assert missing["record_ids"] == ["GLB-LNS-20261005"] and (missing["since"], missing["days_outstanding"]) == ("2026-10-05", 50)
    assert [(e["account_code"], e["ledger_is"], e["by"]) for e in missing["effects"]] == [
        ("1100", "too_low", 6500.0), ("1400", "too_high", 5734.43), ("2200", "too_high", 275.0), ("4100", "too_low", 1040.57)]
    assert missing["sentence"] == ("Batch GLB-LNS-20261005, the 2 entries of loan servicing for 2026-10-05, debits USD 6,775.00, is not in "
                                   "the ledger: no journal carries it. It has been missing for 50 days. Because of it account 1400 is "
                                   "USD 5,734.43 too high and account 2200 is USD 275.00 too high.")
    assert twice["record_ids"] == ["GLB-DEP-20261118", "JNL-10110", "JNL-10112"] and twice["days_outstanding"] == 6
    assert [(e["account_code"], e["ledger_is"], e["by"]) for e in twice["effects"]] == [("1100", "too_high", 16828.95), ("2100", "too_high", 16828.95)]
    assert "is in the ledger 2 times: JNL-10110, JNL-10112." in twice["sentence"] and "USD 31,868.83" in twice["sentence"]
    assert by_hand["record_ids"] == ["JNL-10114"] and "Barnaby Thistlewood" in by_hand["sentence"]
    assert [(e["account_code"], e["ledger_is"], e["by"]) for e in by_hand["effects"]] == [("2100", "too_low", 500.0), ("4200", "too_high", 500.0)]
    assert waiting["record_ids"] == ["RCT-6101"] and waiting["days_outstanding"] == 11 and "The limit is 7 days." in waiting["sentence"]
    items = get(client, "/suspense-items")
    assert [(i["item_id"], i["days_in_suspense"], i["past_the_limit"], i["batch_id"]) for i in items["items"]] == [
        ("RCT-6101", 11, True, "GLB-LNS-20261113"), ("RCT-6102", 6, False, "GLB-LNS-20261118")]
    assert items["total"] == 2372.17 and items["limit_days"] == 7
    states = get(client, "/batches", date_from="2026-08-27")
    assert states["count"] == 117 and get(client, "/batches", state="posted")["count"] == 115
    assert [b["batch_id"] for b in get(client, "/batches", state="not_posted")["items"]] == ["GLB-LNS-20261005"]
    assert [b["batch_id"] for b in get(client, "/batches", state="posted_twice")["items"]] == ["GLB-DEP-20261118"]
    assert get(client, "/batches")["count"] == 18 and get(client, "/batches", source="loans_interface")["count"] == 2


@pytest.mark.parametrize("day", ["2026-11-24", "2027-03-02"])
def test_the_cases_are_the_same_on_any_bank_date(day):
    from bank.systems.ledger import control_rows, findings, trial_balance
    today = date.fromisoformat(day)
    data = build_all(today)
    found = findings(data, today)
    assert [(f["kind"], f["days_outstanding"]) for f in found] == [("interface_batch_not_posted", 50), ("interface_batch_posted_twice", 6),
                                                                 ("manual_posting_on_control_account", 4), ("suspense_item_past_limit", 11)]
    assert [(r["account_code"], r["currency"], r["ledger_balance"], r["difference"], r["unexplained"]) for r in control_rows(data, today)] == [
        ("1400", "USD", 717934.43, 5734.43, 0.0), ("2100", "USD", 666059.79, 16328.95, 0.0), ("2100", "EUR", 32017.35, 0.0, 0.0),
        ("2200", "USD", 275.0, 275.0, 0.0), ("2300", "USD", 2372.17, 0.0, 0.0)]
    assert [(c["currency"], c["total_debit_balances"], c["balances"]) for c in trial_balance(data)] == [("USD", 1234809.86, True), ("EUR", 32017.35, True)]
    periods = list(data["gl_periods"].values())
    assert periods[-1]["status"] == "open" and periods[-1]["period"] == day[:7] and periods[0]["status"] == "closed"
    if day == "2027-03-02":  # before the 5th, the month just ended is still open
        assert [(p["period"], p["status"]) for p in periods] == [("2026-12", "closed"), ("2027-01", "closed"), ("2027-02", "open"), ("2027-03", "open")]


def test_the_lists_give_the_last_14_days_unless_asked_for_more(client):
    recent = get(client, "/journals")
    assert (recent["count"], recent["date_from"], recent["date_to"]) == (20, "2026-11-11", "2026-11-24")
    assert get(client, "/journals", date_from="2026-08-27")["count"] == 118 and get(client, "/journals", date_to="2026-09-30")["count"] == 44
    assert [j["journal_id"] for j in get(client, "/journals", batch_id="GLB-DEP-20261118")["items"]] == ["JNL-10110", "JNL-10112"]
    assert get(client, "/journals", source="manual", date_from="2026-08-27")["items"][0]["journal_id"] == "JNL-10114"
    assert [j["journal_id"] for j in get(client, "/journals", account_code="2300", date_from="2026-08-27")["items"]] == ["JNL-10104", "JNL-10111"]
    assert get(client, "/journals", status="reversed", date_from="2026-08-27")["count"] == 0
    get(client, "/journals", account_code="9999", expect=404)
    assert "is not" in get(client, "/journals", expect=422, date_from="soon")["detail"]
    p = get(client, "/accounts/2300/postings", date_from="2026-08-27")
    assert [(x["journal_id"], x["credit"], x["balance_after"]) for x in p["items"]] == [("JNL-10104", 2072.17, 2072.17), ("JNL-10111", 300.0, 2372.17)]
    assert (p["balance_before"], p["balance_after"], p["normal_side"]) == (0.0, 2372.17, "credit")
    whole = get(client, "/accounts/1400/postings", date_from="2026-08-27")
    assert (whole["count"], whole["balance_before"], whole["balance_after"]) == (9, 478412.6, 717934.43)
    last = get(client, "/accounts/2100/postings")
    assert last["date_from"] == "2026-11-11" and last["balance_after"] == 666059.79 and last["items"][-1]["balance_after"] == 666059.79
    assert get(client, "/accounts/2100/postings", currency="EUR", date_from="2026-08-27")["balance_after"] == 32017.35
    periods = get(client, "/periods")
    assert [(p_["period"], p_["status"], p_["closed_on"], p_["journals"]) for p_ in periods["items"]] == [
        ("2026-08", "closed", "2026-09-05", 5), ("2026-09", "closed", "2026-10-05", 39), ("2026-10", "closed", "2026-11-05", 41),
        ("2026-11", "open", None, 33)]


def test_a_journal_entered_by_a_person_is_a_draft_until_a_second_person_posts_it(client):
    lines = lambda *rows: {**DRAFT, "lines": [dict(zip(("account_code", "debit", "credit"), r)) for r in rows]}
    out = post(client, "/journal-drafts", lines(("1100", 5000, 0), ("1010", 0, 4500)), expect=422)
    assert "USD 5,000.00" in out["detail"] and "USD 4,500.00" in out["detail"] and "out by USD 500.00" in out["detail"]
    control = post(client, "/journal-drafts", lines(("2100", 500, 0), ("4200", 0, 500)), expect=422)
    assert "account 2100 Customer deposits, control account is a control account" in control["detail"]
    assert "a debit or a credit" in post(client, "/journal-drafts", lines(("1100", 5, 5), ("1010", 0, 5)), expect=422)["detail"]
    assert "no account 9999" in post(client, "/journal-drafts", lines(("9999", 5, 0), ("1010", 0, 5)), expect=422)["detail"]
    closed = post(client, "/journal-drafts", {**DRAFT, "accounting_date": "2026-10-31"}, expect=422)
    assert "period 2026-10, which was closed on 2026-11-05" in closed["detail"]
    post(client, "/journal-drafts", {**DRAFT, "accounting_date": "2026-12-01"}, expect=422)
    post(client, "/journal-drafts", {**DRAFT, "lines": DRAFT["lines"][:1]}, expect=422)
    assert changed(client) == {}
    saved = post(client, "/journal-drafts", DRAFT)
    assert saved["kind"] == "draft" and saved["draft_id"] == "JDR-1001" and saved["draft"]["version"] == 1
    assert saved["draft"]["accounting_date"] == TODAY and saved["draft"]["total_debits"] == 5000.0
    again = post(client, "/journal-drafts", {**DRAFT, "reason": "The cash count of the evening before."})
    assert (again["draft_id"], again["draft"]["version"]) == ("JDR-1001", 2) and get(client, "/journal-drafts")["count"] == 1
    assert list(changed(client)) == ["gl_journal_drafts"], "a draft posts nothing"
    cash = lambda: get(client, "/accounts/1010")["balances"][0]["balance"]["amount"]
    assert cash() == 170248.73
    same = post(client, "/journal-drafts/JDR-1001/post", {"approved_by": "a. clerk"}, expect=409)
    assert "cannot approve it" in same["detail"] and "USD 5,000.00" in same["detail"] and same["applied"] is False
    post(client, "/journal-drafts/JDR-9999/post", {"approved_by": "B. Checker"}, expect=404)
    done = post(client, "/journal-drafts/JDR-1001/post", {"approved_by": "B. Checker"})
    j = done["journal"]
    assert (j["journal_id"], j["source"], j["prepared_by"], j["approved_by"], j["accounting_date"]) == ("JNL-20001", "manual", "A. Clerk", "B. Checker", TODAY)
    assert j["reason"] == "The cash count of the evening before." and cash() == 165248.73
    assert [c["balances"] for c in get(client, "/trial-balance")["currencies"]] == [True, True]
    assert "already posted as JNL-20001" in post(client, "/journal-drafts/JDR-1001/post", {"approved_by": "B. Checker"}, expect=409)["detail"]
    assert post(client, "/journal-drafts", DRAFT)["draft_id"] == "JDR-1002", "a posted draft takes no new version"
    assert get(client, "/ledger-check")["by_kind"] == CASES, "a journal between general accounts is no finding"
    assert sorted(changed(client)) == ["gl_journal_drafts", "gl_journals"]


def test_reversing_a_journal_and_its_refusals(client):
    only = post(client, "/journals/JNL-10118/reverse", REVERSE, expect=409)
    assert "the only journal that carries batch GLB-DEP-20261123" in only["detail"] and "USD 16,029.09" in only["detail"]
    post(client, "/journals/JNL-0/reverse", REVERSE, expect=404)
    post(client, "/journals/JNL-10112/reverse", {"reversed_by": "C. Controller"}, expect=422)
    assert changed(client) == {}
    done = post(client, "/journals/JNL-10112/reverse", REVERSE)
    new = done["journal"]
    assert done["reversed"]["status"] == "reversed" and done["reversed"]["reversed_by"] == new["journal_id"] == "JNL-20001"
    assert (new["reverses"], new["accounting_date"], new["business_date"], new["batch_id"], new["prepared_by"]) == (
        "JNL-10112", TODAY, "2026-11-18", "GLB-DEP-20261118", "C. Controller")
    was = get(client, "/journals/JNL-10112")
    assert [(l["account_code"], l["debit"], l["credit"]) for l in new["lines"]] == [(l["account_code"], l["credit"], l["debit"]) for l in was["lines"]]
    assert [(r["account_code"], r["currency"], r["difference"]) for r in done["control_accounts_after"]] == [("2100", "USD", -500.0), ("2100", "EUR", 0.0)]
    assert "already reversed by JNL-20001" in post(client, "/journals/JNL-10112/reverse", REVERSE, expect=409)["detail"]
    assert "itself the reversal of JNL-10112" in post(client, "/journals/JNL-20001/reverse", REVERSE, expect=409)["detail"]
    assert "the only journal that carries batch GLB-DEP-20261118" in post(client, "/journals/JNL-10110/reverse", REVERSE, expect=409)["detail"]
    assert get(client, "/batches/GLB-DEP-20261118")["state"] == "posted" and get(client, "/journals", status="reversed", date_from="2026-08-27")["count"] == 1
    by_hand = post(client, "/journals/JNL-10114/reverse", {**REVERSE, "reason": "No entry in account servicing stands behind it."})
    assert all(r["agrees"] for r in by_hand["control_accounts_after"]) and by_hand["journal"]["source"] == "manual"
    assert get(client, "/ledger-check")["by_kind"] == {"interface_batch_not_posted": 1, "suspense_item_past_limit": 1}
    assert differing(client) == {("1400", "USD"): 5734.43, ("2200", "USD"): 275.0}
    assert [c["balances"] for c in get(client, "/trial-balance")["currencies"]] == [True, True]
    assert list(changed(client)) == ["gl_journals"]


def test_posting_a_missing_batch_and_its_refusals(client, store):
    there = post(client, "/batches/GLB-DEP-20261118/post", LATE, expect=409)
    assert "already in the ledger: JNL-10110, JNL-10112" in there["detail"] and "USD 31,868.83" in there["detail"]
    post(client, "/batches/GLB-LNS-20261124/post", LATE, expect=404)
    post(client, "/batches/GLB-LNS-20261005/post", {"posted_by": "C. Controller"}, expect=422)
    assert changed(client) == {}
    done = post(client, "/batches/GLB-LNS-20261005/post", LATE)
    j = done["journal"]
    assert (j["journal_id"], j["accounting_date"], j["business_date"], j["period"], j["source"]) == ("JNL-20001", TODAY, "2026-10-05", "2026-11", "loans_interface")
    assert [(l["account_code"], l["debit"], l["credit"], l["rule_id"]) for l in j["lines"]] == [
        ("2200", 275.0, 0.0, "PR-14"), ("4100", 0.0, 35.8, "PR-14"), ("1400", 0.0, 239.2, "PR-14"),
        ("1100", 6500.0, 0.0, "PR-15"), ("4100", 0.0, 1004.77, "PR-15"), ("1400", 0.0, 5495.23, "PR-15")]
    paid = {p["repayment_id"]: p for rec in store.data["ln_servicing"].values() for p in rec["repayments"]}
    assert paid["RPY-9002-02"]["allocated_to_principal"] == 5495.23 and paid["RPY-9102-01"]["transaction_id"] == "TXN-100401-0018"
    assert all(r["agrees"] for r in done["control_accounts_after"]) and [r["account_code"] for r in done["control_accounts_after"]] == ["1400", "2200"]
    assert "already in the ledger: JNL-20001" in post(client, "/batches/GLB-LNS-20261005/post", LATE, expect=409)["detail"]
    assert get(client, "/ledger-check")["by_kind"] == {k: v for k, v in CASES.items() if k != "interface_batch_not_posted"}


def test_the_ledger_is_clean_once_each_case_is_put_right_and_one_system_is_put_back(client, store):
    post(client, "/journals/JNL-10112/reverse", REVERSE)
    post(client, "/journals/JNL-10114/reverse", REVERSE)
    post(client, "/batches/GLB-LNS-20261005/post", LATE)
    assert get(client, "/ledger-check")["by_kind"] == {"suspense_item_past_limit": 1} and differing(client) == {}
    # the receipt is allocated in loan servicing, not in the ledger; the ledger stays as posted until tonight's run
    r = client.post("/loans/receipts/RCT-6101/allocate", headers=H, json={"loan_id": "LN-9004", "allocated_by": "A. Officer", "reason": "The payer is the borrower."})
    assert r.status_code == 200 and store.data["loans"]["LN-9004"]["outstanding"] < 61200.0
    clean = get(client, "/ledger-check")
    assert clean["count"] == 0 and clean["control_accounts_differing"] == 0 and differing(client) == {}
    rows = {(x["account_code"], x["currency"]): x for x in get(client, "/control-accounts")["items"]}
    assert rows[("1400", "USD")]["subledger_balance"] == 712200.0 and rows[("2300", "USD")]["subledger_balance"] == 2372.17
    assert [(i["item_id"], i["state"], i["past_the_limit"]) for i in get(client, "/suspense-items")["items"]] == [
        ("RCT-6101", "allocated", False), ("RCT-6102", "waiting", False)]
    assert sorted(changed(client)) == ["exposure", "gl_journals", "ln_receipts", "ln_servicing", "loans"]
    back = client.post("/admin/reset/ledger", headers=H).json()
    assert back["applied"] is True and back["put_back"] == ["gl_journals"]
    assert get(client, "/ledger-check")["by_kind"] == {k: v for k, v in CASES.items() if k != "suspense_item_past_limit"}
    assert client.post("/admin/reset/loans", headers=H).json()["applied"] is True
    assert store.data == build_all(date.fromisoformat(TODAY))


def test_an_entry_booked_late_for_a_day_already_posted_is_named_and_put_right(client, store):
    late = {**store.data["transactions"]["TXN-100101-0001"], "transaction_id": "TXN-100101-9001", "date": "2026-11-21", "amount": 40.0,
            "direction": "debit", "type": "card_purchase"}
    store.data["transactions"][late["transaction_id"]] = late
    acc = store.data["accounts"][late["account_id"]]
    acc["balance"] = round(acc["balance"] - 40.0, 2)
    found = [f for f in get(client, "/ledger-check")["items"] if f["kind"] == "interface_journal_differs_from_entries"]
    assert len(found) == 1 and found[0]["record_ids"] == ["GLB-DEP-20261121", "JNL-10116"]
    assert [(e["account_code"], e["ledger_is"], e["by"]) for e in found[0]["effects"]] == [("1100", "too_high", 40.0), ("2100", "too_high", 40.0)]
    row = next(r for r in get(client, "/control-accounts")["items"] if (r["account_code"], r["currency"]) == ("2100", "USD"))
    assert row["difference"] == 16368.95 and row["unexplained"] == 0
    assert get(client, "/batches/GLB-DEP-20261121")["state"] == "differs"
    post(client, "/journals/JNL-10116/reverse", {**REVERSE, "reason": "An entry was booked for the day after the run."})
    assert get(client, "/batches/GLB-DEP-20261121")["state"] == "not_posted"
    again = post(client, "/batches/GLB-DEP-20261121/post", LATE)
    cards = [t for t in store.data["transactions"].values() if t["date"] == "2026-11-21" and t["type"] == "card_purchase"]
    line = next(l for l in again["journal"]["lines"] if l["event"] == "card_purchase" and l["debit"])
    assert (line["entries"], line["debit"]) == (len(cards), round(sum(t["amount"] for t in cards), 2)) and late in cards
    assert get(client, "/batches/GLB-DEP-20261121")["state"] == "posted"
    assert get(client, "/ledger-check")["by_kind"] == CASES
    # an entry booked on the bank's date is for tonight's run: it moves neither side of the control report
    today = {**late, "transaction_id": "TXN-100101-9002", "date": TODAY, "amount": 25.0}
    store.data["transactions"][today["transaction_id"]] = today
    acc["balance"] = round(acc["balance"] - 25.0, 2)
    row = next(r for r in get(client, "/control-accounts")["items"] if (r["account_code"], r["currency"]) == ("2100", "USD"))
    assert (row["subledger_balance"], row["difference"]) == (649690.84, 16328.95) and get(client, "/ledger-check")["by_kind"] == CASES


def test_a_difference_no_batch_explains_is_named(client, store):
    assert all(r["unexplained"] == 0 for r in get(client, "/control-accounts")["items"])
    acc = store.data["accounts"][store.data["transactions"]["TXN-100101-0001"]["account_id"]]
    acc["balance"] = round(acc["balance"] + 75.0, 2)  # a balance moved with no entry behind it
    found = get(client, "/ledger-check")
    assert found["by_kind"] == {**CASES, "control_difference_unexplained": 1} and found["count"] == 5
    last = found["items"][-1]
    assert last["record_ids"] == ["2100"] and last["effects"] == [{"account_code": "2100", "account_name": "Customer deposits, control account",
                                                                  "role": "control", "currency": "USD", "ledger_is": "too_low", "by": 75.0}]
    assert "would still be USD 75.00 below the records" in last["sentence"]
    row = next(r for r in get(client, "/control-accounts")["items"] if (r["account_code"], r["currency"]) == ("2100", "USD"))
    assert (row["difference"], row["unexplained"]) == (16253.95, -75.0)
    acc["balance"] = round(acc["balance"] - 75.0, 2)
    assert get(client, "/ledger-check")["by_kind"] == CASES


def test_simulated_arrivals_that_book_entries_show_in_the_ledger(client, store):
    """A simulated complaint books fees and lowers the balance; a simulated monitoring alert books entries and moves no balance."""
    before = set(store.data["transactions"])
    assert client.post("/admin/simulate/complaint", headers=H).status_code == 200
    fees = [store.data["transactions"][t] for t in sorted(set(store.data["transactions"]) - before)]
    assert fees and all(t["type"] == "fee" and t["date"] < TODAY for t in fees)
    total = round(sum(t["amount"] for t in fees), 2)
    found = get(client, "/ledger-check")
    late = [f for f in found["items"] if f["kind"] == "interface_journal_differs_from_entries"]
    assert len(late) == len({t["date"] for t in fees}) and found["by_kind"].get("control_difference_unexplained") is None
    assert sorted((e["account_code"], e["ledger_is"]) for f in late for e in f["effects"]) == [("2100", "too_high"), ("4200", "too_low")] * len(late)
    assert differing(client)[("2100", "USD")] == round(16328.95 + total, 2)
    before = set(store.data["transactions"])
    assert client.post("/admin/simulate/monitoring-alert", headers=H).status_code == 200
    new = [store.data["transactions"][t] for t in sorted(set(store.data["transactions"]) - before)]
    net = round(sum(t["amount"] if t["direction"] == "credit" else -t["amount"] for t in new), 2)
    assert new and net and all(t["date"] < TODAY for t in new)
    found = get(client, "/ledger-check")
    left = [f for f in found["items"] if f["kind"] == "control_difference_unexplained"]
    assert len(left) == 1 and left[0]["effects"][0]["by"] == abs(net) and left[0]["effects"][0]["ledger_is"] == ("too_high" if net > 0 else "too_low")
    assert differing(client)[("2100", "USD")] == round(16328.95 + total, 2), "the alert moved no balance and no journal"
    assert [c["balances"] for c in get(client, "/trial-balance")["currencies"]] == [True, True]
    for system in ("aml", "complaints"):
        assert client.post(f"/admin/reset/{system}", headers=H).json()["applied"] is True
    assert get(client, "/ledger-check")["by_kind"] == CASES and store.data == build_all(date.fromisoformat(TODAY))


def test_the_readme_and_the_scenarios_describe_the_system(store):
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "| ledger | `/ledger` |" in readme
    for name in ("check_general_ledger", "get_control_report", "reverse_journal", "post_interface_batch", "save_journal_draft", "get_trial_balance"):
        assert name in readme, name
    section = (ROOT / "SCENARIOS.md").read_text(encoding="utf-8").split("## General ledger (system: ledger)")[1].split("\n## ")[0]
    assert DASH not in section
    for needle in ("GLB-LNS-20261005", "GLB-DEP-20261118", "JNL-10110", "JNL-10112", "JNL-10114", "RCT-6101", "RCT-6102",
                   "5,734.43", "16,828.95", "16,328.95", "500.00", "275.00", "1,234,809.86"):
        assert needle in section, needle
    today = date.fromisoformat(TODAY)
    held = set(store.data["gl_journals"]) | set(build_batches(store.data, *held_days(today))) | set(store.data["ln_receipts"])
    held |= set(store.data["loans"]) | set(store.data["gl_posting_rules"]) | set(store.data["transactions"])
    held |= {p["repayment_id"] for rec in store.data["ln_servicing"].values() for p in rec["repayments"]}
    named = set(re.findall(r"\b(?:JNL-[0-9]+|GLB-[A-Z]{3}-[0-9]{8}(?:-[A-Z]{3})?|RCT-[0-9]+|RPY-[0-9]+-[0-9]+|LN-[0-9]+|TXN-[0-9A-Z]+-[0-9A-Z]+|PR-[0-9]+)\b", section))
    assert named and not {n for n in named if n not in held}, {n for n in named if n not in held}
    codes = set(re.findall(r"\baccount ([0-9]{4})\b", section))
    assert codes and codes <= set(store.data["gl_accounts"]), codes - set(store.data["gl_accounts"])
