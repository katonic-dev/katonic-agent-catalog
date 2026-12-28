"""Ledger, the seven saves: a needed text that shows nothing, a hyphen where a name is needed, a row sent twice and a blank
author; and no read but the list of the drafts gives a saved draft away."""
import pytest

from conftest import H

BLANKS = (" ", "\t", "\u00a0", "\u200b", "\u3164", "\u115f")
SHOWS = "what_the_records_show"
# the save, the first cell, the second, the names of three rows, a mark, a proposal, the field the drafts are kept in
SAVES = {
    "journal": ("/journals/JE-8111/reviews", "check", SHOWS, ("balance", "period", "reversal"), "met",
                "for the finance controller, ready to post"),
    "bank": ("/bank-accounts/1010/reviews", "item", SHOWS, ("BSL-8202", "CHQ-004402", "the unexplained difference"), "zero",
             "for the treasury accountant, reconciled"),
    "intercompany": ("/intercompany/reconciliations", "pair", "balances_and_items",
                     ("ENT-1 and ENT-2, IC-2026-10-12", "ENT-1 and ENT-3, IC-2026-10-13", "JE-8145"), "agree",
                     "for the group reporting accountant, the balances agree"),
    "close": ("/close-checklists/reviews", "task", "owner_due_and_state", ("CL-3, payroll approved", "CL-20", "Days of the close left"),
              "met", "for the finance controller, nothing to chase"),
    "accruals": ("/accruals/reviews", "order_line", SHOWS, ("ACL-6101, PO-7801 line 1", "ACL-6102", "Accruals to book"),
                 "to accrue", "for the management accountant, ready to book"),
    "asset": ("/capital-invoices/CAP-4101/checks", "invoice_line", SHOWS, ("Line 1, rack server", "Line 2", "Line 3"),
              "capitalised rightly", "for the financial accountant, coded rightly"),
    "cash": ("/cash-forecasts/drafts", "week_or_item", SHOWS, ("Week 1, 30 Nov 2026 to 6 Dec 2026", "Week 10", "Assumptions"),
             "worked out", "for the treasury analyst, ready to share"),
}


def body_of(name, **change):
    _, first, second, names, mark, proposal = SAVES[name]
    return {"rows": [{first: n, second: "as the records show", "mark": mark} for n in names], "proposal": proposal,
            "summary": "SAVED-DRAFT-TEXT", **change}


@pytest.mark.parametrize("name", SAVES)
def test_a_draft_needs_its_texts_and_each_row_once(client, name):
    path, first, second, names, _, _ = SAVES[name]

    def refused(body, *words):
        r = client.post("/ledger" + path, headers=H, json=body)
        assert r.status_code == 422 and "Nothing was saved" in r.json()["detail"], r.text
        assert all(w in r.json()["detail"] for w in words), r.text

    for blank in (*BLANKS, "-", "\u2013", " - "):
        for cell in (first, second):
            body = body_of(name)
            body["rows"][1][cell] = blank
            refused(body, cell)
    body = body_of(name)
    body["rows"].append({**body["rows"][0], first: "  " + names[0].upper().replace(" ", "  ")})
    refused(body, "two rows are about", "Send one row for each")
    assert client.get("/ledger" + path, headers=H).json()["count"] == 0

    for blank in BLANKS:
        r = client.post("/ledger" + path, headers=H, json=body_of(name, drafted_by=blank))
        assert r.status_code == 200, r.text
    assert {x["drafted_by"] for x in client.get("/ledger" + path, headers=H).json()["items"]} == {"agent"}


def test_the_same_worksheet_line_or_forecast_item_under_two_names_is_one_row(client):
    for name, one, two in (("accruals", "ACL-6101, PO-7801 line 1", "ACL-6101"), ("cash", "Week 1, 30 Nov 2026 to 6 Dec 2026", "week 1"),
                           ("cash", "CFI-1001, customer invoice", "cfi-1001")):
        path, first, second, _, mark, proposal = SAVES[name]
        rows = [{first: n, second: "as the records show", "mark": mark} for n in (one, two)]
        r = client.post("/ledger" + path, headers=H, json={"rows": rows, "proposal": proposal})
        assert r.status_code == 422 and "two rows are about" in r.json()["detail"], r.text


def test_a_saved_draft_is_given_by_its_own_list_alone(client, store):
    for name, (path, *_) in SAVES.items():
        assert client.post("/ledger" + path, headers=H, json=body_of(name)).status_code == 200, name
    client.post("/ledger/bank-accounts/1030/reviews", headers=H, json=body_of("bank"))
    for jid in [j for j in store.data["gl_journals"] if "JE-8130" < j]:
        client.post(f"/ledger/journals/{jid}/reviews", headers=H, json=body_of("journal"))
    reads = ["/journals", "/journals/JE-8111", "/journals/JE-8111/review", "/journals/JE-8131", "/bank-accounts", "/accruals/review",
             "/bank-accounts/1010/reconciliation", "/capital-invoices/CAP-4101/check", "/cash-forecasts/forecast",
             "/close-checklists", "/close-checklists/review", "/close-checklists/review?month=October 2026", "/lock-dates",
             "/intercompany/balances/IC-2026-10-12", "/intercompany/reconciliation"]
    reads += [f"/bank-accounts/{a}/statements" for a in (1010, 1015, 1030, 1035, 1040)]
    reads += [f"/intercompany/reconciliation?month=2026-{m:02d}" for m in range(5, 11)]
    for path in reads:
        r = client.get("/ledger" + path, headers=H)
        assert r.status_code == 200, path
        assert "SAVED-DRAFT-TEXT" not in r.text and "review_drafts" not in r.text, path


def test_the_drafts_saved_with_an_empty_month_are_listed_with_an_empty_month(client):
    """The save, the read and the list take an empty month as the same month, the last one ended."""
    path = SAVES["intercompany"][0]
    client.post("/ledger" + path, headers=H, json=body_of("intercompany"))
    for q in ("", "?month=", "?month=today", "?month=-", "?month=October 2026"):
        out = client.get("/ledger" + path + q, headers=H).json()
        assert (out["month"], out["count"]) == ("2026-10", 1), q
    assert client.get("/ledger" + path + "?month=2026-11", headers=H).json()["count"] == 0


def test_a_month_that_cannot_be_read_is_refused_by_every_read_list_and_save(client):
    bad = ("2026-10-12T99:00", "October or 2026", "9999-12", "0000-10", "Feb 0", "2026-1\u00b2", "2026-10-99", "2026-99", "Oct 99999999999", "1999-12", "2101-01")
    for m in bad:
        for path in ("/intercompany/reconciliation", "/intercompany/reconciliations", "/close-checklists/review",
                     "/close-checklists/reviews", "/accruals/review", "/accruals/reviews"):
            r = client.get("/ledger" + path, headers=H, params={"month": m})
            assert r.status_code == 422 and "cannot be read as a month" in r.json()["detail"], (path, m, r.text)
        for name in ("intercompany", "close"):
            r = client.post("/ledger" + SAVES[name][0], headers=H, json=body_of(name, month=m))
            assert r.status_code == 422 and r.json()["applied"] is False, (name, m, r.text)
        r = client.post("/ledger/accruals/reviews", headers=H, params={"month": m}, json=body_of("accruals"))
        assert r.status_code == 422, (m, r.text)
    for m in ("October 2026", "Oct 2026", "october, 2026", "2026-10", "2026-10-12", "IC-2026-10-12", "CLK-2026-10",
              "2026-10-12T10:00", "2026-10-12 08:00 UTC", "October of 2026", "Oct. of 2026"):
        r = client.get("/ledger/intercompany/reconciliation", headers=H, params={"month": m})
        assert r.json()["month"] == "2026-10", m


def test_the_descriptions_say_what_an_empty_date_or_month_reads(client):
    doc = client.get("/ledger/openapi.json", headers=H).json()
    bank, month = "hyphen is the latest statement held before the company date", "hyphen is the last month ended"
    for path, method, words in (("/bank-accounts/{account_id}/reconciliation", "get", bank),
                                ("/bank-accounts/{account_id}/reviews", "post", bank),
                                ("/intercompany/reconciliation", "get", month), ("/intercompany/reconciliations", "get", month)):
        op = doc["paths"][path][method]
        texts = [op["description"], *(x.get("description", "") for x in op.get("parameters", []) if x["in"] == "query")]
        assert all(words in t for t in texts), (path, texts)
    fields = doc["components"]["schemas"]
    assert bank in fields["ReconReview"]["properties"]["statement_date"]["description"]
    assert month in fields["IcReconciliation"]["properties"]["month"]["description"]
