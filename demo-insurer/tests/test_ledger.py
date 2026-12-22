"""The general ledger: it adds up, and the reconciliation finds each planted break and follows the other systems."""

from conftest import H


def get(client, path, status=200):
    r = client.get("/ledger" + path, headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(path, headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def test_the_ledger_adds_up(client, store):
    tb = get(client, "/trial-balance")
    assert tb["in_balance"] is True and tb["total_debit_balances"] == tb["total_credit_balances"] == 43529.97
    for e in store.data["gl_entries"].values():
        assert round(sum(l["debit"] for l in e["lines"]), 2) == round(sum(l["credit"] for l in e["lines"]), 2)
    accounts = {a["account"]: a["balance"] for a in get(client, "/accounts")["items"]}
    assert accounts == {"1000": 37179.97, "2100": 43117.97, "2900": 412.0, "5000": 6000.0, "5100": 350.0}
    # the journal is numbered in the order of the posting dates
    posted = [e["posted_on"] for e in store.data["gl_entries"].values()]
    assert posted == sorted(posted) and list(store.data["gl_entries"]) == [f"GL-{30001 + n}" for n in range(len(posted))]


def test_the_entries_are_paged_and_filtered(client):
    first = get(client, "/entries")
    assert (first["count"], first["total"], first["next_offset"]) == (50, 218, 50)
    last = get(client, "/entries?offset=200")
    assert (last["count"], last["next_offset"], last["items"][-1]["entry_id"]) == (18, None, "GL-30218")
    assert [e["entry_id"] for e in get(client, "/entries?source=PAY-9105-02")["items"]] == ["GL-30150", "GL-30151"]
    assert [e["entry_id"] for e in get(client, "/entries?account=2900")["items"]] == ["GL-30208"]
    assert get(client, "/entries/GL-30208")["source"] is None
    get(client, "/entries/GL-0", 404)


def test_the_reconciliation_finds_three_breaks_and_one_suspense_item(client):
    r = get(client, "/reconciliation")
    assert [(b["source"], b["kind"], b["difference"]) for b in r["breaks"]] == [
        ("CP-4014-1", "reversal_not_posted", -1200.0), ("PAY-9105-02", "posted_twice", 61.5), ("PAY-9108-04", "reversal_not_posted", 233.0)]
    assert (r["cash_in_the_ledger"], r["cash_by_billing_and_claims"], r["difference"]) == (37179.97, 37673.47, -493.5)
    assert [b["entries"] for b in r["breaks"]] == [["GL-30212"], ["GL-30150", "GL-30151"], ["GL-30206"]]
    assert r["suspense_items"][0]["entry_id"] == "GL-30208"
    assert r["suspense_items"][0]["amount"] == 412.0 and r["breaks_total"] == -905.5 and r["explained"] is True and r["saved"] is False


def test_a_correcting_entry_clears_a_break(client):
    entry = {"text": "Reverse the return of PAY-9108-04.", "source": "PAY-9108-04", "posted_by": "Greta Lindqvist",
             "lines": [{"account": "2100", "debit": 233}, {"account": "1000", "credit": 233}]}
    assert "does not balance" in post(client, "/ledger/entries", {**entry, "lines": [{"account": "2100", "debit": 233}, {"account": "1000", "credit": 230}]}, 409)["detail"]
    assert "no account 9999" in post(client, "/ledger/entries", {**entry, "lines": [{"account": "9999", "debit": 233}, {"account": "1000", "credit": 233}]}, 409)["detail"]
    post(client, "/ledger/entries", {**entry, "lines": [{"account": "2100", "debit": 233, "credit": 233}, {"account": "1000"}]}, 409)
    done = post(client, "/ledger/entries", entry)["entry"]
    assert done["entry_id"] == "GL-30501" and done["kind"] == "manual" and done["posted_on"] == "2026-11-26"
    r = get(client, "/reconciliation")
    assert [b["source"] for b in r["breaks"]] == ["CP-4014-1", "PAY-9105-02"] and r["explained"] is True
    assert get(client, "/trial-balance")["in_balance"] is True


def test_the_reconciliation_follows_billing_and_claims(client):
    new = post(client, "/billing/accounts/BA-9105/payments", {"amount": 100, "method": "card", "recorded_by": "Nell Arkwright"})["payment"]["payment_id"]
    post(client, "/claims/claims/CLM-4009/money/payments/CP-4009-2/status", {"status": "stopped", "reason": "Fee note withdrawn.", "recorded_by": "Ottilie Marsh"})
    kinds = {b["source"]: b["kind"] for b in get(client, "/reconciliation")["breaks"]}
    assert kinds[new] == "not_posted" and kinds["CP-4009-2"] == "reversal_not_posted" and len(kinds) == 5
    post(client, "/ledger/entries", {"text": "x", "source": "PAY-0000-01", "posted_by": "Greta Lindqvist",
                                     "lines": [{"account": "1000", "debit": 5}, {"account": "2100", "credit": 5}]})
    assert {b["source"]: b["kind"] for b in get(client, "/reconciliation")["breaks"]}["PAY-0000-01"] == "no_such_source_record"


def test_a_note_is_a_draft(client, store):
    before = len(store.data["gl_entries"])
    saved = post(client, "/ledger/reconciliation/notes", {"finding": "PAY-9105-02 is posted twice: GL-30150 and GL-30151.",
                                                          "proposed_entry": "Debit 2100, credit 1000, 61.50."})
    assert saved["kind"] == "draft" and saved["draft"]["version"] == 1 and len(store.data["gl_entries"]) == before
    assert get(client, "/reconciliation/notes")["count"] == 1
