"""Loan servicing (system: loans): instalments, repayments, arrears, settlement, arrangements, unallocated receipts and
the check of the arrears on record (SCENARIOS.md, Loan servicing)."""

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
OPERATIONS = {"list_serviced_loans", "get_loan_account", "get_repayment_schedule", "list_loan_repayments", "get_loan_arrears",
              "work_out_loan_settlement", "list_loan_receipts", "allocate_loan_receipt", "list_arrangement_drafts",
              "save_arrangement_draft", "check_loan_servicing"}
NEW_SETS = ("ln_servicing", "ln_arrangements", "ln_receipts")
ALLOCATE = {"loan_id": "LN-9004", "allocated_by": "A. Officer", "reason": "The payer is the borrower and the amount is the instalment."}


def get(client, path, expect=200, **params):
    r = client.get("/loans" + path, headers=H, params=params or None)
    assert r.status_code == expect, (path, r.status_code, r.text[:300])
    return r.json()


def post(client, path, body, expect=200):
    r = client.post("/loans" + path, headers=H, json=body)
    assert r.status_code == expect, (path, r.status_code, r.text[:300])
    return r.json()


def changed(client):
    return client.get("/admin/changes", headers=H).json()["record_sets"]


def test_the_operations_of_the_system(client):
    doc = client.get("/loans/openapi.json").json()
    ops = {op["operationId"]: op for item in doc["paths"].values() for op in item.values()}
    assert set(ops) == OPERATIONS | added("loans")
    assert {n for n, op in ops.items() if op["x-effect"] == "change"} == {"allocate_loan_receipt"} | added("loans")
    assert {n for n, op in ops.items() if op["x-effect"] == "draft"} == {"save_arrangement_draft"}
    assert DASH not in json.dumps(doc, ensure_ascii=False) and all(len(op["description"]) > 80 for op in ops.values())


def test_the_seed_changes_no_loan_and_no_exposure(store):
    data = build_all(date.fromisoformat(TODAY))
    assert set(data["ln_servicing"]) == set(data["loans"]) and len(data["loans"]) == 8
    assert data["loans"]["LN-9004"]["outstanding"] == 61200.0 and data["exposure"]["CUS-1024"]["total_outstanding_loans"] == 61200.0
    assert DASH not in json.dumps({k: data[k] for k in NEW_SETS}, ensure_ascii=False)


def test_the_arrears_agree_with_every_collections_call(client, store):
    calls = list(store.data["collections_calls"].values())
    assert len(calls) == 10
    for call in calls:
        a, held = get(client, f"/loans/{call['loan_id']}/arrears", on=call["date"]), call["arrears"]
        for field in ("instalments_behind", "amount_overdue", "days_past_due", "last_payment_date"):
            assert a[field] == held[field], (call["call_id"], field)
    a = get(client, "/loans/LN-9003/arrears", on="2026-11-23")
    assert a["sentence"] == "2 instalments unpaid, USD 1,860.00 overdue, 38 days past due on 2026-11-23 (the oldest unpaid instalment was due on 2026-10-16)."
    assert a["bucket"] == "30 to 59 days" and "arrears_on_record" not in a
    assert get(client, "/loans/LN-9003/arrears", on="2026-10-16")["instalments_behind"] == 0, "an instalment is not late on its due date"
    assert get(client, "/loans/LN-9003/arrears", on="2026-10-17")["days_past_due"] == 1
    assert "after the bank's date" in get(client, "/loans/LN-9003/arrears", expect=422, on="2026-12-01")["detail"]


def test_repayments_paid_from_this_bank_are_entries_of_the_core_system(client, store):
    txns, seen = store.data["transactions"], 0
    for lid, rec in store.data["ln_servicing"].items():
        for r in rec["repayments"]:
            assert round(r["allocated_to_interest"] + r["allocated_to_principal"], 2) == r["amount"] and r["allocated_to_interest"] > 0
            if r["transaction_id"]:
                t = txns[r["transaction_id"]]
                assert (t["type"], t["date"], t["amount"]) == ("loan_repayment", r["received_on"], r["amount"])
                seen += 1
    assert seen == len([t for t in txns.values() if t["type"] == "loan_repayment"]) == 6
    rows = get(client, "/loans/LN-9005/repayments")
    assert [r["transaction_id"] for r in rows["items"]] == ["TXN-101201-0020", "TXN-101201-0021"]
    assert rows["total_received"] == 900.0 and round(rows["total_to_interest"] + rows["total_to_principal"], 2) == 900.0
    # the split is the loan's rate on the principal before the payment
    newest = rows["items"][0]
    assert newest["allocated_to_interest"] == round((4300.0 + newest["allocated_to_principal"]) * 6.9 / 1200, 2)
    assert get(client, "/loans/LN-9002/repayments")["items"][0]["transaction_id"] is None


def test_the_list_and_the_schedule_give_each_state(client):
    rows = {r["loan_id"]: r for r in get(client, "/loans")["items"]}
    assert {k: v["state"] for k, v in rows.items()} == {
        "LN-9001": "not_yet_due", "LN-9002": "current", "LN-9003": "in_arrears", "LN-9004": "in_arrears", "LN-9005": "in_arrears",
        "LN-9101": "in_arrears", "LN-9102": "in_arrears", "LN-9103": "in_arrears"}
    assert rows["LN-9101"]["days_past_due"] == 43 and rows["LN-9101"]["bucket"] == "30 to 59 days" and rows["LN-9005"]["bucket"] == "1 to 29 days"
    assert get(client, "/loans", state="not_yet_due")["count"] == 1 and get(client, "/loans", customer_id="CUS-1024")["items"][0]["loan_id"] == "LN-9004"
    s = get(client, "/loans/LN-9002/schedule")
    assert [(i["instalment_id"], i["state"]) for i in s["items"]] == [("LN-9002-I01", "paid"), ("LN-9002-I02", "paid"), ("LN-9002-I03", "deferred")]
    assert s["items"][2]["arrangement_id"] == "ARR-8001" and s["next_instalment_due"] == "2026-12-04"
    late = get(client, "/loans/LN-9102/schedule")["items"]
    assert (late[0]["state"], late[0]["days_late"]) == ("paid", 2) and (late[1]["state"], late[1]["days_late"]) == ("late", 22)
    assert get(client, "/loans/LN-9001/schedule")["count"] == 0 and get(client, "/loans/LN-9003/schedule")["items"][0]["days_late"] == 0
    get(client, "/loans/LN-0000", expect=404)


def test_the_check_names_the_two_cases_and_nothing_else(client):
    c = get(client, "/servicing-check")
    assert c["count"] == 2 and c["by_kind"] == {"deferred_instalment_counted_as_late": 1, "receipt_not_allocated": 1} and c["saved"] is False
    deferred, receipt = c["items"]
    assert deferred["loan_id"] == "LN-9002" and deferred["record_ids"] == ["LN-9002-I03", "ARR-8001"]
    assert deferred["on_record"] == {"instalments_behind": 1, "amount_overdue": 6500.0, "days_past_due": 20}
    assert deferred["worked_out"] == {"instalments_behind": 0, "amount_overdue": 0, "days_past_due": 0}
    assert receipt["loan_id"] == "LN-9004" and receipt["record_ids"] == ["RCT-6101", "LN-9004-I03"] and receipt["amount"] == 2072.17
    assert '"Loan 9040 instalment"' in receipt["sentence"]
    acct = get(client, "/loans/LN-9002")
    assert acct["arrears_agree"] is False and acct["arrears_worked_out"]["instalments_behind"] == 0 and acct["arrangements"][0]["status"] == "agreed"
    for lid in ("LN-9001", "LN-9003", "LN-9005", "LN-9101", "LN-9102", "LN-9103"):
        assert get(client, f"/loans/{lid}")["arrears_agree"] is True and get(client, "/servicing-check", loan_id=lid)["count"] == 0
    assert get(client, "/loans/LN-9004/arrears")["agrees_with_record"] is True, "the arrears are right until the receipt is allocated"


@pytest.mark.parametrize("day", ["2026-11-24", "2027-03-02"])
def test_the_cases_are_the_same_on_any_bank_date(day):
    from bank.systems.loans import arrears, findings
    data = build_all(date.fromisoformat(day))
    assert [(f["kind"], f["loan_id"]) for f in findings(data, day)] == [("deferred_instalment_counted_as_late", "LN-9002"), ("receipt_not_allocated", "LN-9004")]
    assert [arrears(data, lid, day)["days_past_due"] for lid in sorted(data["ln_servicing"])] == [0, 0, 39, 10, 13, 43, 22, 34]


def test_allocating_a_receipt_is_a_change_with_its_refusals(client, store):
    assert get(client, "/receipts", status="unallocated")["total_unallocated"] == 2372.17
    small = post(client, "/receipts/RCT-6102/allocate", ALLOCATE, expect=409)
    assert "USD 300.00" in small["detail"] and "USD 2,072.17" in small["detail"] and small["applied"] is False
    none_late = post(client, "/receipts/RCT-6101/allocate", {**ALLOCATE, "loan_id": "LN-9002"}, expect=409)
    assert "no late instalment" in none_late["detail"]
    post(client, "/receipts/RCT-6101/allocate", {**ALLOCATE, "loan_id": "LN-0000"}, expect=404)
    post(client, "/receipts/RCT-6101/allocate", {"loan_id": "LN-9004"}, expect=422)
    assert changed(client) == {}
    r = post(client, "/receipts/RCT-6101/allocate", ALLOCATE)
    interest = round(61200.0 * 8.0 / 1200, 2)
    assert r["applied"] is True and r["repayment"]["allocated_to_interest"] == interest == 408.0
    assert r["repayment"]["allocated_to_principal"] == round(2072.17 - interest, 2) and r["principal_outstanding"] == round(61200.0 - 2072.17 + interest, 2)
    assert r["arrears_after"]["instalments_behind"] == 0 and r["receipt"]["allocated_to"] == "LN-9004"
    assert get(client, "/loans/LN-9004/schedule")["items"][2]["state"] == "paid" and get(client, "/loans/LN-9004")["arrears_agree"] is True
    assert client.get("/core/customers/CUS-1024/exposure", headers=H).json()["total_outstanding_loans"] == r["principal_outstanding"]
    assert get(client, "/servicing-check")["by_kind"] == {"deferred_instalment_counted_as_late": 1}
    assert "already allocated to LN-9004" in post(client, "/receipts/RCT-6101/allocate", ALLOCATE, expect=409)["detail"]
    assert sorted(changed(client)) == ["exposure", "ln_receipts", "ln_servicing", "loans"]
    assert client.post("/admin/reset/loans", headers=H).json()["applied"] is True
    assert store.data == build_all(date.fromisoformat(TODAY))


def test_the_settlement_figure_and_its_working(client):
    s = get(client, "/loans/LN-9001/settlement")
    assert s["days_of_interest"] == 75 and s["interest_built_up"] == round(250000 * 7.25 / 100 / 365 * 75, 2) == 3724.32
    assert s["early_repayment_fee"] == 2500.0 and s["settlement_figure"] == 256224.32 and s["quoted"] is False
    assert s["working"] == ("Principal USD 250,000.00 + interest USD 3,724.32 (75 days at 7.25 percent a year since 2026-09-10) + "
                            "early repayment fee USD 2,500.00 (1.00 percent of the principal) = USD 256,224.32.")
    p = get(client, "/loans/LN-9103/settlement")
    assert p["interest_since"] == "2026-09-21" and p["early_repayment_fee"] == 0.0 and p["settlement_figure"] == 7324.98


def test_an_arrangement_is_a_draft_checked_against_the_amount_overdue(client):
    body = {"kind": "catch_up_plan", "extra_per_month": 310.0, "months": 6, "rationale": "The customer can pay USD 310.00 more a month."}
    wrong = post(client, "/loans/LN-9003/arrangement-drafts", {**body, "extra_per_month": 300.0}, expect=422)
    assert "USD 1,860.00" in wrong["detail"] and "1,800.00" in wrong["detail"]
    assert "Nothing is overdue on LN-9002" in post(client, "/loans/LN-9002/arrangement-drafts", body, expect=409)["detail"]
    assert changed(client) == {}
    saved = post(client, "/loans/LN-9003/arrangement-drafts", body)
    assert saved["kind"] == "draft" and saved["draft"]["version"] == 1 and saved["draft"]["instalment_ids"] == ["LN-9003-I02", "LN-9003-I03"]
    again = post(client, "/loans/LN-9003/arrangement-drafts", {"kind": "payment_deferral", "rationale": "Two instalments to the end of the loan."})
    assert again["draft"]["version"] == 2 and get(client, "/loans/LN-9003/arrangement-drafts")["count"] == 2
    acct = get(client, "/loans/LN-9003")
    assert acct["arrangement_drafts_on_file"] == 2 and acct["arrangements"] == [] and acct["instalments_behind"] == 2, "a draft agrees nothing"
    assert list(changed(client)) == ["ln_servicing"]


def test_the_readme_and_the_scenarios_describe_the_system(store):
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "| loans | `/loans` |" in readme
    for name in ("check_loan_servicing", "get_loan_arrears", "allocate_loan_receipt", "work_out_loan_settlement"):
        assert name in readme, name
    section = (ROOT / "SCENARIOS.md").read_text(encoding="utf-8").split("## Loan servicing (system: loans)")[1].split("\n## ")[0]
    assert DASH not in section
    for needle in ("LN-9002", "ARR-8001", "LN-9004", "RCT-6101", "RCT-6102", "LN-9001", "256,224.32", "2,072.17"):
        assert needle in section, needle
    held = set(store.data["loans"]) | set(store.data["ln_arrangements"]) | set(store.data["ln_receipts"]) | set(store.data["collections_calls"])
    held |= {i["instalment_id"] for rec in store.data["ln_servicing"].values() for i in rec["instalments"]}
    named = set(re.findall(r"\b(?:LN|ARR|RCT|CAL)-[0-9]+(?:-I[0-9]+)?\b", section))
    assert named and not {n for n in named if n not in held}, {n for n in named if n not in held}
