"""Tests for the core system's sums of the fees on an account, its check of the passages a reply cites, and the draft
contact note that is refused when a citation, an id or a fee sum does not hold (SCENARIOS.md, Customer questions)."""
from pathlib import Path

from bank.seed_policy_library import TEXTS
from conftest import H

POLICY_DIR = Path(__file__).resolve().parents[2] / "banking" / "policy-library"
WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


def get(client, path, status=200, **kw):
    r = client.get(path, headers=H, **kw)
    assert r.status_code == status, (path, r.status_code, r.text[:300])
    return r.json()


def post(client, path, body, status=200):
    r = client.post(path, json=body, headers=H)
    assert r.status_code == status, (path, r.status_code, r.text[:400])
    return r.json()


def note(**extra):
    return {"subject": "Draft reply for staff. Not sent.", "summary": "A draft reply.", "drafted_by": "Banking Support", **extra}


# ---------------------------------------------------------------- the fee sums

def test_a_fee_refunded_part_way_through_a_month_is_taken_off(client):
    s = get(client, "/core/accounts/ACC-1016-01/fees", params={"date_from": "2026-09-01"})
    assert (s["date_from"], s["date_to"], s["records_from"]) == ("2026-09-01", "2026-11-24", "2026-08-27")
    assert [(f["transaction_id"], f["date"], f["amount"]) for f in s["fees"]] == [
        ("TXN-101601-0020", "2026-09-17", 12.0), ("TXN-101601-0021", "2026-10-17", 12.0), ("TXN-101601-0022", "2026-11-16", 12.0)]
    assert s["fees"][2]["refunded_by"] == ["TXN-101601-0023"] and s["fees"][0]["refunded_by"] == []
    assert [(r["transaction_id"], r["date"], r["refund_of"], r["kind"]) for r in s["refunds"]] == [
        ("TXN-101601-0023", "2026-11-20", "TXN-101601-0022", "Monthly account fee")]
    t = s["totals"]
    assert (t["fees_charged"], t["fees_charged_count"], t["fees_refunded"], t["fees_refunded_count"], t["fees_net"]) == (36.0, 3, 12.0, 1, 24.0)
    months = {m["month"]: m for m in s["by_month"]}
    assert months["2026-09"]["paid_in_counted"] == months["2026-10"]["paid_in_counted"] == 5240.0
    assert months["2026-11"]["fees_charged"] == 12.0 and months["2026-11"]["fees_refunded"] == 12.0 and months["2026-11"]["fees_net"] == 0.0
    assert months["2026-10"]["whole_month_in_records"] is True and months["2026-11"]["whole_month_in_records"] is False
    assert s["by_kind"] == [{"kind": "Monthly account fee", "fees_charged": 36.0, "fees_charged_count": 3, "fees_refunded": 12.0,
                             "fees_refunded_count": 1, "fees_net": 24.0}]
    assert "USD 36.00 in 3 entries" in s["sentences"][0] and "USD 24.00 net" in s["sentences"][0]
    august = get(client, "/core/accounts/ACC-1016-01/fees", params={"date_from": "2026-08-01", "date_to": "2026-08-31"})
    assert august["by_month"][0]["whole_month_in_records"] is False and "do not cover the whole month" in august["sentences"][-2]


def test_the_double_fee_case_gives_the_october_payments_in_and_no_refund(client):
    s = get(client, "/core/accounts/ACC-1009-01/fees")
    assert s["totals"]["fees_charged"] == 48.0 and s["totals"]["fees_refunded"] == 0.0 and s["refunds"] == []
    oct_ = next(m for m in s["by_month"] if m["month"] == "2026-10")
    assert oct_["paid_in_counted"] == 2930.0 and oct_["paid_in_own_accounts"] == 0.0
    nov = next(m for m in s["by_month"] if m["month"] == "2026-11")
    assert nov["fees_charged"] == 24.0 and nov["fees_charged_count"] == 2


def test_payments_from_the_customers_own_accounts_are_kept_apart(client, store):
    acc = store.data["accounts"]["ACC-1004-01"]
    store.data["transactions"]["TXN-T-1"] = {**next(t for t in store.data["transactions"].values() if t["account_id"] == "ACC-1004-01"),
                                             "transaction_id": "TXN-T-1", "date": "2026-10-28", "amount": 500.0, "direction": "credit",
                                             "type": "transfer_in", "counterparty": "Own Saver Account", "counterparty_id": "ACC-1004-02"}
    oct_ = next(m for m in get(client, f"/core/accounts/{acc['account_id']}/fees")["by_month"] if m["month"] == "2026-10")
    assert oct_["paid_in_own_accounts"] == 500.0 and oct_["paid_in_total"] == round(oct_["paid_in_counted"] + 500.0, 2)


def test_the_fee_sums_refuse_a_bad_period_and_an_unknown_account(client):
    get(client, "/core/accounts/ACC-9999-01/fees", status=404)
    assert "not a date" in get(client, "/core/accounts/ACC-1016-01/fees", status=422, params={"date_from": "1 Sep 2026"})["detail"]
    assert "before it starts" in get(client, "/core/accounts/ACC-1016-01/fees", status=422,
                                     params={"date_from": "2026-11-01", "date_to": "2026-10-01"})["detail"]


def test_the_new_entries_change_no_balance_and_read_like_the_bank(client, store):
    assert store.data["accounts"]["ACC-1016-01"]["balance"] == 12999.89 and store.data["accounts"]["ACC-1011-01"]["balance"] == 6569.48
    fee = store.data["transactions"]["TXN-101101-0019"]
    assert (fee["date"], fee["amount"], fee["type"], fee["narrative"]) == ("2026-11-14", 5.0, "fee", "Copy statement fee")
    assert get(client, "/core/customers/CUS-1011/contacts")["count"] == 0  # the email reaches the agent in the staff member's message
    text = store.data["transactions"]["TXN-101601-0023"]["narrative"]
    assert "\u2014" not in text and "yesterday" not in text and not any(w in text for w in WEEKDAYS)
    assert text == "Refund of TXN-101601-0022, monthly account fee waived for November 2026"


# ---------------------------------------------------------------- the check of cited passages

def test_the_check_reads_the_same_text_as_the_knowledge_source():
    for pid in ("MTB-PRD-051", "MTB-PRD-052"):
        path = next(POLICY_DIR.glob(f"{pid}-*.md"), None)
        if path is not None:
            assert path.read_text(encoding="utf-8").strip() == TEXTS[pid].strip()


def test_passages_found_letter_for_letter_and_ones_that_are_not(client):
    out = post(client, "/core/passages/check", {"passages": [
        {"source": "MTB-PRD-051", "clause": "2.2", "words": "2.2 The fee is waived for a calendar month if the total paid into the account in the "
                                                            "previous calendar month was at least USD 3,000.00."},
        {"source": "MTB-PRD-051", "clause": "2.1", "words": "Only one monthly account fee is charged in a calendar month"},
        {"source": "MTB-PRD-051", "words": "A copy statement costs USD 5.00."},
        {"source": "MTB-PRD-051", "clause": "5.2", "words": "The fee for a copy statement is set in the Tariff of Charges"},
        {"source": "mtb-prd-052", "words": "the first USD 5,000.00"},
        {"source": "CNT-5004", "words": "Dispute started by phone"},
        {"source": "MTB-PRD-099", "words": "anything"},
        {"source": "MTB-PRD-051", "clause": "9.9", "words": "anything"},
        {"source": "MTB-PRD-051", "clause": "2.1", "words": "The monthly account fee is USD 12.00. It is charged once in each calendar month."}]})
    found = [r["found"] for r in out["items"]]
    assert found == [True, False, False, False, False, True, False, False, True] and out["all_found"] is False
    s = out["sentences"]
    assert s[1] == "Passage 2: The words are in MTB-PRD-051 clause 2.3, not in clause 2.1."
    assert "are not in MTB-PRD-051, letter for letter" in s[2] and "are not in MTB-PRD-051 clause 5.2" in s[3]
    assert s[6] == "Passage 7: The bank holds no document MTB-PRD-099." and s[7] == "Passage 8: MTB-PRD-051 has no clause 9.9."
    assert out["items"][0]["found_in_clause"] == "2.2"
    tier = post(client, "/core/passages/check", {"passages": [{"source": "MTB-PRD-052", "words": "The first USD 5,000.00 earns 1.50 percent a year"}]})
    assert tier["all_found"] is True and tier["items"][0]["found_in_clause"] == "2.2"
    post(client, "/core/passages/check", {"passages": []}, status=422)


# ---------------------------------------------------------------- the draft note refuses what does not hold

def test_a_draft_note_saved_the_old_way_is_stored_as_before(client, store):
    out = post(client, "/core/customers/CUS-1016/contacts", note())
    assert set(out["contact"]) == {"contact_id", "customer_id", "channel", "date", "direction", "subject", "summary", "recorded_by",
                                   "drafted_by", "drafted_at", "version"}


def test_a_right_draft_note_is_saved_with_what_it_rests_on(client, store):
    body = note(citations=[{"source": "MTB-PRD-051", "clause": "2.2", "words": "The fee is waived for a calendar month if the total paid into "
                                                                              "the account in the previous calendar month was at least USD 3,000.00"},
                           {"source": "CNT-5004", "words": "Dispute started by phone"}],
                figures=[{"label": "Monthly fees net since September", "value": 24.0, "account_id": "ACC-1016-01", "measure": "fees_net",
                          "date_from": "2026-09-01", "date_to": "2026-11-24"},
                         {"label": "Paid in from others, September", "value": 5240.0, "account_id": "ACC-1016-01", "measure": "paid_in_counted",
                          "date_from": "2026-09-01", "month": "2026-09"},
                         {"label": "Monthly fee refunded in November", "value": 12.0, "account_id": "ACC-1016-01", "measure": "fees_refunded",
                          "date_from": "2026-09-01", "month": "2026-11", "kind": "Monthly account fee"}],
                record_ids=["ACC-1016-01", "TXN-101601-0022", "TXN-101601-0023", "MTB-PRD-051"])
    # CNT-5004 is Emeric Lowenhall's: a note for CUS-1016 cannot cite it
    r = client.post("/core/customers/CUS-1016/contacts", json=body, headers=H)
    assert r.status_code == 422 and r.json()["detail"] == "Citation 2: CNT-5004 is not a contact of CUS-1016. Nothing was saved."
    body["citations"] = body["citations"][:1]
    out = post(client, "/core/customers/CUS-1016/contacts", body)
    rec = store.data["contacts"][out["contact"]["contact_id"]]
    assert rec["figures"][0]["value"] == 24.0 and rec["record_ids"][1] == "TXN-101601-0022" and rec["citations"][0]["clause"] == "2.2"


def test_a_sum_added_up_by_hand_is_refused(client, store):
    before = len(store.data["contacts"])
    fig = {"label": "Monthly fees since September", "value": 36.0, "account_id": "ACC-1016-01", "measure": "fees_net", "date_from": "2026-09-01"}
    r = client.post("/core/customers/CUS-1016/contacts", json=note(figures=[fig]), headers=H)
    assert r.status_code == 422
    assert r.json()["detail"] == ("Figure 1 (Monthly fees since September) is USD 36.00, but the fee sums of ACC-1016-01 from 2026-09-01 to "
                                  "2026-11-24 give USD 24.00 for fees_net. Nothing was saved.")
    assert len(store.data["contacts"]) == before
    for bad, said in (({**fig, "measure": "fees_owed"}, "is not one of"), ({**fig, "account_id": "ACC-1009-01"}, "is not an account of CUS-1016"),
                      ({**fig, "month": "2027-01"}, "give no fees_net")):
        r = client.post("/core/customers/CUS-1016/contacts", json=note(figures=[bad]), headers=H)
        assert r.status_code == 422 and said in r.json()["detail"], r.json()
    assert len(store.data["contacts"]) == before


def test_a_citation_not_in_its_source_and_an_id_not_held_are_refused(client, store):
    before = len(store.data["contacts"])
    r = client.post("/core/customers/CUS-1011/contacts", headers=H, json=note(
        citations=[{"source": "MTB-PRD-051", "clause": "4.1", "words": "A copy statement costs USD 5.00"}]))
    assert r.status_code == 422 and r.json()["detail"] == ("Citation 1: The words 'A copy statement costs USD 5.00' are not in MTB-PRD-051 "
                                                           "clause 4.1, letter for letter. Nothing was saved.")
    for rid in ("TXN-101601-0022", "TXN-999999-0001", "CNT-5001", "ACC-1016-01"):
        r = client.post("/core/customers/CUS-1011/contacts", headers=H, json=note(record_ids=[rid]))
        assert r.status_code == 422 and r.json()["detail"] == f"The id {rid} is not a record of CUS-1011 that the bank holds. Nothing was saved."
    assert len(store.data["contacts"]) == before
    ok = post(client, "/core/customers/CUS-1011/contacts", note(
        citations=[{"source": "MTB-PRD-051", "clause": "5.2", "words": "The fee for a payment sent to an account outside Meridia is set in the "
                                                                      "Tariff of Charges."}],
        record_ids=["CUS-1011", "ACC-1011-01", "TXN-101101-0019", "MTB-PRD-051", "MTB-PRD-052"]))
    assert ok["applied"] is True and ok["contact"]["version"] == 1


def test_a_period_wider_than_the_records_gives_the_months_of_the_records(client):
    path = "/core/accounts/ACC-1001-01/fees"
    usual = get(client, path)
    wide = get(client, path, params={"date_from": "0001-01-01", "date_to": "9999-12-31"})
    assert (wide["date_from"], wide["date_to"]) == ("0001-01-01", "9999-12-31")
    assert [m["month"] for m in wide["by_month"]] == [m["month"] for m in usual["by_month"]] and wide["totals"] == usual["totals"]
    assert get(client, path, params={"date_from": "9999-01-01", "date_to": "9999-12-31"})["by_month"] == []
