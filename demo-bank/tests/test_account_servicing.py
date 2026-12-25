"""Account servicing (system: deposits): balances by type, holds, standing orders, direct debits, statements, interest
and the check that sets them beside the booked entries (SCENARIOS.md, Account servicing)."""

import json
from datetime import date, timedelta
from pathlib import Path

import pytest

from added_operations import added, added_count
from bank.seed import build_all
from conftest import ALL_SYSTEMS, H, TODAY

ROOT = Path(__file__).resolve().parent.parent
DASH = chr(0x2014)
OPERATIONS = {"list_deposit_products", "get_deposit_product", "get_account_balances", "list_account_holds", "get_account_hold",
              "release_account_hold", "list_standing_orders", "get_standing_order", "cancel_standing_order",
              "list_direct_debit_mandates", "get_direct_debit_mandate", "list_direct_debit_collections",
              "cancel_direct_debit_mandate", "list_direct_debit_refund_claims", "save_direct_debit_refund_claim",
              "get_account_statement", "work_out_account_interest", "check_account_servicing"}
NEW_SETS = ("dep_products", "dep_holds", "dep_overdrafts", "dep_standing_orders", "dep_mandates", "dep_collections", "dep_refund_claims")


def get(client, path, expect=200, **params):
    r = client.get("/deposits" + path, headers=H, params=params or None)
    assert r.status_code == expect, (path, r.status_code, r.text[:300])
    return r.json()


def post(client, path, body, expect=200):
    r = client.post("/deposits" + path, headers=H, json=body)
    assert r.status_code == expect, (path, r.status_code, r.text[:300])
    return r.json()


def changed(client):
    return client.get("/admin/changes", headers=H).json()["record_sets"]


# ---------------------------------------------------------------- the system as a whole

def test_the_operations_of_the_system_and_the_total_across_the_bank(client):
    doc = client.get("/deposits/openapi.json").json()
    ops = {op["operationId"]: (m, op) for item in doc["paths"].values() for m, op in item.items()}
    assert set(ops) == OPERATIONS | added("deposits")
    assert {n for n, (m, op) in ops.items() if op["x-effect"] == "change"} == {"release_account_hold", "cancel_standing_order", "cancel_direct_debit_mandate"} | added("deposits")
    assert {n for n, (m, op) in ops.items() if op["x-effect"] == "draft"} == {"save_direct_debit_refund_claim"}
    assert DASH not in json.dumps(doc, ensure_ascii=False)
    for name, (_, op) in ops.items():
        assert len(op["description"]) > 80, name
    seen = [op["operationId"] for s in ALL_SYSTEMS for item in client.get(f"/{s}/openapi.json").json()["paths"].values() for op in item.values()]
    assert len(seen) == len(set(seen)) == 266 + added_count(ALL_SYSTEMS) and len(ALL_SYSTEMS) == 22


def test_the_seed_adds_record_sets_and_changes_nothing_the_bank_held(store):
    data = build_all(date.fromisoformat(TODAY))
    assert all(name in data for name in NEW_SETS)
    assert len(data["accounts"]) == 39 and len(data["transactions"]) == 671 and len(data["customers"]) == 24
    assert DASH not in json.dumps({k: data[k] for k in NEW_SETS}, ensure_ascii=False)


@pytest.mark.parametrize("day", ["2026-11-24", "2027-03-02", "2028-02-29"])
def test_the_cases_are_the_same_on_any_bank_date(day):
    from bank.systems.deposits import findings
    data = build_all(date.fromisoformat(day))
    rows = findings(data, day)
    assert sorted(f["kind"] for f in rows) == ["collection_above_mandate_limit", "collection_after_cancellation", "hold_past_expiry",
                                               "standing_order_paid_after_cancellation", "standing_order_paid_twice"]
    assert {f["record_ids"][0] for f in rows} == {"HLD-7002", "SO-3005", "SO-3014", "DDM-4001", "DDM-4002"}


def test_every_booked_payment_and_collection_is_an_entry_of_the_core_system(store):
    txns = store.data["transactions"]
    for o in store.data["dep_standing_orders"].values():
        assert len(o["executions"]) >= 3
        for run in o["executions"]:
            t = txns[run["transaction_id"]]
            assert (t["account_id"], t["date"], t["amount"], t["direction"]) == (o["account_id"], run["date"], run["amount"], "debit")
    collected = [c for c in store.data["dep_collections"].values() if c["status"] == "collected"]
    assert len(collected) == 12
    for c in collected:
        t = txns[c["transaction_id"]]
        assert (t["account_id"], t["date"], t["amount"]) == (c["account_id"], c["due_date"], c["amount"])
        assert t["counterparty"] == store.data["dep_mandates"][c["mandate_id"]]["creditor_name"]
    assert all(c["transaction_id"] is None for c in store.data["dep_collections"].values() if c["status"] != "collected")
    # The complaint CMP-1009 says nothing on the account shows the energy company's refused direct debit: that still holds.
    assert not [m for m in store.data["dep_mandates"].values() if m["account_id"] == "ACC-1005-01"]


# ---------------------------------------------------------------- products, balances, holds

def test_products_carry_the_terms_of_the_policy_library(client, store):
    rows = get(client, "/products")
    assert rows["count"] == 5 and sum(p["accounts"] for p in rows["items"]) == 39
    saver = get(client, "/products/DEP-SAV-01")
    assert [(t["balance_up_to"], t["rate_percent_a_year"]) for t in saver["interest_tiers"]] == [(5000.0, 1.5), (25000.0, 2.25), (None, 2.75)]
    assert saver["withdrawal_notice_days"] == 14 and saver["terms_document"] == "MTB-PRD-052"
    text = json.dumps(store.data["policy_library"]["MTB-PRD-052"])
    assert "1.50 percent" in text and "2.25 percent" in text and "2.75 percent" in text and "14 days" in text
    assert get(client, "/products/DEP-CUR-01")["monthly_fee"] == 12.0 and "USD 12.00" in json.dumps(store.data["policy_library"]["MTB-PRD-051"])
    get(client, "/products/DEP-XXX-01", expect=404)


def test_balances_by_type_and_a_hold_never_lowers_the_booked_balance(client, store):
    b = get(client, "/accounts/ACC-1003-01/balances")
    by = {x["type"]: x for x in b["balances"]}
    booked = store.data["accounts"]["ACC-1003-01"]["balance"]
    assert by["booked"]["amount"] == booked == client.get("/core/accounts/ACC-1003-01", headers=H).json()["balance"]
    assert by["held"] == {"type": "held", "amount": 200.0, "hold_ids": ["HLD-7001", "HLD-7002"]}
    assert by["arranged_overdraft"]["amount"] == 500.0 and by["available"]["amount"] == round(booked - 200.0 + 500.0, 2)
    assert f"less held USD 200.00 plus arranged overdraft USD 500.00 gives available USD {by['available']['amount']:,.2f}." in b["working"]
    plain = get(client, "/accounts/ACC-1001-01/balances")
    assert plain["balances"][1]["amount"] == 0 and plain["balances"][3]["amount"] == plain["balances"][0]["amount"]
    due = get(client, "/accounts/ACC-1019-02/balances")
    assert [c["collection_id"] for c in due["collections_due"]] == ["DDC-5014"] and due["collections_due_total"] == 3800.0
    assert due["balances"][3]["amount"] == due["balances"][0]["amount"], "a collection that is due is not yet taken off"
    get(client, "/accounts/ACC-9999-01/balances", expect=404)


def test_releasing_a_hold_is_a_change_with_its_refusals(client, store):
    assert get(client, "/holds")["count"] == 6
    assert [h["hold_id"] for h in get(client, "/holds", account_id="ACC-1003-01", status="active")["items"]] == ["HLD-7001", "HLD-7002"]
    legal = post(client, "/holds/HLD-7004/release", {"released_by": "A. Officer", "reason": "Asked by the customer."}, expect=409)
    assert "legal order" in legal["detail"] and "USD 5,000.00" in legal["detail"] and legal["applied"] is False
    gone = post(client, "/holds/HLD-7005/release", {"released_by": "A. Officer", "reason": "Again."}, expect=409)
    assert "already released" in gone["detail"]
    post(client, "/holds/HLD-7002/release", {"reason": "Expired."}, expect=422)
    assert changed(client) == {}
    before = get(client, "/accounts/ACC-1003-01/balances")["balances"][3]["amount"]
    r = post(client, "/holds/HLD-7002/release", {"released_by": "A. Officer", "reason": "The authorisation expired and was never cleared."})
    assert r["applied"] is True and r["kind"] == "change" and r["hold"]["status"] == "released" and r["hold"]["released_on"] == TODAY
    assert r["available_after"] == round(before + 120.0, 2)
    assert store.data["accounts"]["ACC-1003-01"]["balance"] == build_all(date.fromisoformat(TODAY))["accounts"]["ACC-1003-01"]["balance"]
    assert list(changed(client)) == ["dep_holds"]
    assert "hold_past_expiry" not in get(client, "/servicing-check")["by_kind"]
    assert client.post("/admin/reset/deposits", headers=H).json()["put_back"] == ["dep_holds"]
    assert get(client, "/holds/HLD-7002")["status"] == "active"


# ---------------------------------------------------------------- the check and its cases

def test_the_check_names_the_five_cases_with_their_figures(client, store):
    c = get(client, "/servicing-check")
    assert c["count"] == 5 and c["saved"] is False and c["read_on"] == TODAY
    by = {f["kind"]: f for f in c["items"]}
    assert by["hold_past_expiry"]["record_ids"] == ["HLD-7002"] and by["hold_past_expiry"]["amount"] == 120.0
    assert "expired on 2026-11-15, 9 days before 2026-11-24" in by["hold_past_expiry"]["sentence"]
    twice = by["standing_order_paid_twice"]
    assert twice["corrected"] is True and twice["record_ids"] == ["SO-3005", "TXN-100501-0018", "TXN-100501-0019"]
    back = store.data["transactions"]["TXN-100501-0019"]
    assert back["direction"] == "credit" and back["amount"] == twice["amount"] == 1010.0 and "TXN-100501-0018" in back["narrative"]
    late = by["standing_order_paid_after_cancellation"]
    assert late["record_ids"] == ["SO-3014", "TXN-101401-0013"] and late["amount"] == 1070.0 and "4 days later" in late["sentence"]
    over = by["collection_above_mandate_limit"]
    assert over["record_ids"] == ["DDM-4001", "DDC-5001", "TXN-101902-0016"] and over["amount"] == 446.42
    assert "USD 3,946.42" in over["sentence"] and "limit of USD 3,500.00" in over["sentence"]
    after = by["collection_after_cancellation"]
    assert after["record_ids"] == ["DDM-4002", "DDC-5004", "TXN-102202-0017"] and after["amount"] == 5804.43 and "14 days later" in after["sentence"]
    one = get(client, "/servicing-check", account_id="ACC-1022-02")
    assert [f["kind"] for f in one["items"]] == ["collection_after_cancellation"]
    assert get(client, "/servicing-check", account_id="ACC-1001-01")["count"] == 0
    get(client, "/servicing-check", account_id="ACC-0000-00", expect=404)


def test_clean_records_that_look_like_cases_are_not_findings(client):
    # A legal order has no expiry and is not past it; a refused collection after a cancellation debited nothing;
    # a collection under its limit and a mandate with no limit are in order.
    kinds = {(f["kind"], f["record_ids"][0]) for f in get(client, "/servicing-check")["items"]}
    assert not {x for x in kinds if x[1] in ("HLD-7004", "HLD-7001", "DDM-4003", "DDM-4005", "DDM-4006", "DDM-4007", "SO-3001")}
    m = get(client, "/mandates/DDM-4002")
    assert [(c["collection_id"], c["status"]) for c in m["collections"]] == [("DDC-5003", "collected"), ("DDC-5004", "collected"), ("DDC-5013", "refused")]
    assert m["total_collected"] == 9811.11 and m["collections"][2]["transaction_id"] is None
    assert get(client, "/collections", status="pending")["count"] == 2 and get(client, "/collections", mandate_id="DDM-4001")["count"] == 2


def test_a_refund_claim_is_a_draft_checked_against_the_bank_s_sum(client, store):
    body = {"collection_ids": ["DDC-5004"], "reason": "collected_after_cancellation", "amount_claimed": 5804.43,
            "explanation": "Mandate DDM-4002 was cancelled on 2026-10-25 and DDC-5004 was debited on 2026-11-08."}
    wrong = post(client, "/mandates/DDM-4002/refund-claims", {**body, "amount_claimed": 5800.0}, expect=422)
    assert "5,800.00" in wrong["detail"] and "5,804.43" in wrong["detail"]
    refused = post(client, "/mandates/DDM-4002/refund-claims", {**body, "collection_ids": ["DDC-5013"], "amount_claimed": 4120.0}, expect=422)
    assert "refused" in refused["detail"] and "nothing to claim back" in refused["detail"]
    other = post(client, "/mandates/DDM-4002/refund-claims", {**body, "collection_ids": ["DDC-5001"]}, expect=422)
    assert "not a collection of mandate DDM-4002" in other["detail"]
    no_limit = post(client, "/mandates/DDM-4002/refund-claims", {**body, "reason": "amount_above_mandate_limit"}, expect=422)
    assert "has no limit" in no_limit["detail"]
    assert changed(client) == {}
    saved = post(client, "/mandates/DDM-4002/refund-claims", body)
    assert saved["kind"] == "draft" and saved["draft"]["version"] == 1 and saved["draft"]["amount_claimed"] == 5804.43
    part = post(client, "/mandates/DDM-4001/refund-claims", {"collection_ids": ["ddc-5001"], "reason": "amount_above_mandate_limit",
                                                             "amount_claimed": 446.42, "explanation": "Above the limit of 3,500.00."})
    assert part["draft"]["collection_ids"] == ["DDC-5001"]
    assert list(changed(client)) == ["dep_refund_claims"], "a draft changes no collection and no mandate"
    assert get(client, "/mandates/DDM-4002/refund-claims")["count"] == 1 and get(client, "/mandates/DDM-4002")["refund_claim_drafts_on_file"] == 1
    assert get(client, "/servicing-check")["count"] == 5, "a draft puts nothing right"


def test_cancelling_a_standing_order_and_a_mandate(client):
    assert get(client, "/standing-orders")["count"] == 14
    so = get(client, "/standing-orders/SO-3014")
    assert so["status"] == "cancelled" and so["cancelled_on"] == "2026-11-04" and so["next_due"] is None
    assert "2026-11-04" in post(client, "/standing-orders/SO-3014/cancel", {"requested_by": "A. Officer"}, expect=409)["detail"]
    r = post(client, "/standing-orders/SO-3003/cancel", {"requested_by": "A. Officer", "note": "The customer moved."})
    assert r["standing_order"]["status"] == "cancelled" and r["standing_order"]["cancelled_on"] == TODAY and len(r["standing_order"]["executions"]) == 3
    assert "2026-10-25" in post(client, "/mandates/DDM-4002/cancel", {"requested_by": "A. Officer"}, expect=409)["detail"]
    r = post(client, "/mandates/DDM-4006/cancel", {"requested_by": "A. Officer"})
    assert r["mandate"]["status"] == "cancelled" and get(client, "/mandates", account_id="ACC-1024-02")["items"][0]["cancelled_on"] == TODAY
    assert get(client, "/servicing-check")["count"] == 5, "cancelling today makes no payment of the past wrong"
    post(client, "/standing-orders/SO-9999/cancel", {"requested_by": "A. Officer"}, expect=404)


# ---------------------------------------------------------------- statement and interest

def test_a_statement_agrees_with_the_core_system(client, store):
    s = get(client, "/accounts/ACC-1016-01/statement", period="2026-11")
    assert s["interim"] is True and s["complete"] is True and s["to"] == TODAY
    assert s["closing_balance"] == store.data["accounts"]["ACC-1016-01"]["balance"]
    assert round(s["opening_balance"] + s["total_paid_in"] - s["total_paid_out"], 2) == s["closing_balance"]
    assert s["entries"][-1]["balance_after"] == s["closing_balance"] and s["count"] == len(s["entries"])
    ids = {t["transaction_id"] for t in store.data["transactions"].values() if t["account_id"] == "ACC-1016-01" and t["date"] >= "2026-11-01"}
    assert {e["transaction_id"] for e in s["entries"]} == ids
    october = get(client, "/accounts/ACC-1016-01/statement", period="2026-10")
    assert october["closing_balance"] == s["opening_balance"] and october["interim"] is False and october["to"] == "2026-10-31"
    august = get(client, "/accounts/ACC-1016-01/statement", period="2026-08")
    assert august["complete"] is False and august["from"] == (date.fromisoformat(TODAY) - timedelta(days=89)).isoformat()
    assert "after the bank's date" in get(client, "/accounts/ACC-1016-01/statement", expect=422, period="2026-12")["detail"]
    assert "ends before" in get(client, "/accounts/ACC-1016-01/statement", expect=422, period="2026-07")["detail"]
    get(client, "/accounts/ACC-1016-01/statement", expect=422, period="October")


def test_interest_by_tier_on_the_daily_balance(client, store):
    i = get(client, "/accounts/ACC-1002-02/interest", date_from="2026-10-01", date_to="2026-10-31")
    assert i["days"] == 31 and i["posted"] is False and sum(s["days"] for s in i["stretches"]) == 31
    expected = sum(s["balance"] * 1.5 / 100 / 365 * s["days"] for s in i["stretches"])
    assert all(s["balance"] <= 5000 for s in i["stretches"]) and i["interest"] == round(expected, 2) == 3.26
    assert i["stretches"][-1]["balance"] == get(client, "/accounts/ACC-1002-02/statement", period="2026-10")["closing_balance"]
    tiered = get(client, "/accounts/ACC-1012-02/interest", date_from="2026-11-01", date_to="2026-11-24")
    balance = store.data["accounts"]["ACC-1012-02"]["balance"]
    assert balance > 5000 and tiered["by_tier"][1]["interest"] > 0 and tiered["by_tier"][2]["interest"] == 0
    assert abs(tiered["interest"] - sum(t["interest"] for t in tiered["by_tier"])) < 0.01
    none = get(client, "/accounts/ACC-1001-01/interest", date_from="2026-11-01", date_to="2026-11-24")
    assert none["interest"] == 0.0 and "pays no interest" in none["working"]
    assert "last 90 days" in get(client, "/accounts/ACC-1002-02/interest", expect=422, date_from="2026-11-01", date_to="2026-12-01")["detail"]
    get(client, "/accounts/ACC-1002-02/interest", expect=422, date_from="2026-11-10", date_to="2026-11-01")
    assert client.get("/admin/changes", headers=H).json()["changed"] is False


# ---------------------------------------------------------------- the files

def test_the_readme_and_the_scenarios_describe_the_system(client, store):
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "| deposits | `/deposits` |" in readme and "| 21 |" in readme
    for name in ("check_account_servicing", "get_account_balances", "save_direct_debit_refund_claim", "release_account_hold"):
        assert name in readme, name
    text = (ROOT / "SCENARIOS.md").read_text(encoding="utf-8")
    section = text.split("## Account servicing (system: deposits)")[1].split("\n## ")[0]
    assert DASH not in section
    for needle in ("HLD-7002", "SO-3005", "SO-3014", "DDM-4001", "DDM-4002", "DDC-5004", "446.42", "5,804.43", "HLD-7004", "DDC-5013"):
        assert needle in section, needle
    import re
    held = set()
    for name in NEW_SETS:
        held |= set(store.data[name])
    held |= set(store.data["transactions"]) | set(store.data["accounts"])
    named = set(re.findall(r"\b(?:HLD|SO|DDM|DDC|DEP|TXN|ACC)-[A-Z0-9-]+\b", section))
    assert named and not {n for n in named if n not in held}, {n for n in named if n not in held}


def test_a_cancelled_mandate_leaves_no_collection_due(client):
    for mandate, account, collection, amount in (("DDM-4003", "ACC-1019-02", "DDC-5014", 3800.0), ("DDM-4007", "ACC-1011-01", "DDC-5015", 46.5)):
        assert get(client, f"/accounts/{account}/balances")["collections_due_total"] == amount
        assert post(client, f"/mandates/{mandate}/cancel", {"requested_by": "A. Officer"})["collections_refused"] == [collection]
        after = get(client, f"/accounts/{account}/balances")
        assert after["collections_due_total"] == 0 and after["collections_due"] == []
        row = next(c for c in get(client, f"/mandates/{mandate}")["collections"] if c["collection_id"] == collection)
        assert row["status"] == "refused" and row["reason"] == next(
            c["reason"] for c in get(client, "/mandates/DDM-4002")["collections"] if c["collection_id"] == "DDC-5013")
    assert post(client, "/mandates/DDM-4006/cancel", {"requested_by": "A. Officer"})["collections_refused"] == []


def test_a_claim_counts_each_collection_once(client):
    r = post(client, "/mandates/DDM-4002/refund-claims", {
        "collection_ids": ["DDC-5004", "ddc-5004"], "reason": "collected_after_cancellation", "amount_claimed": 11608.86,
        "explanation": "Debited after the cancellation."}, expect=422)
    assert "DDC-5004 is given twice" in r["detail"] and "Nothing was saved" in r["detail"] and changed(client) == {}
