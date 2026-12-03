"""Ledger, Cash Forecast Preparation: every right answer of scenarios/ledger-cash.md proved against the service, the week
closing exactly at the minimum, the week read when none is sent, and the draft."""
from conftest import H


def get(client, week, status=200):
    r = client.get("/ledger/cash-forecasts/forecast", headers=H, params={"week_starting": week} if week is not None else {})
    assert r.status_code == status, r.text
    return r.json()


def rows(client, week):
    a = get(client, week)["added_by_the_company"]
    return a, a["rule_measures"]


def test_30_nov_ready_with_a_disputed_invoice_left_out(client):
    a, r = rows(client, "30 Nov 2026")
    assert [x["item"].split(",")[0] for x in r] == [f"Week {n}" for n in range(1, 14)] + ["Left out CFI-0901", "Assumptions"]
    assert all(x["standing"] == "at or above minimum" for x in r[:13])
    assert r[0]["facts"]["closing"] == 429000.0 and r[12]["facts"]["closing"] == 828600.0
    assert a["proposal_the_rules_give"] == "for the treasury analyst, ready to share"


def test_an_empty_date_reads_the_company_week(client):
    out = get(client, "")
    assert out["week_starting"] == "2026-11-30" and "30 Nov 2026" in out["date_read_sentence"]
    assert get(client, None)["id"] == "CFW-2026-11-30"


def test_23_nov_weeks_below_the_minimum(client):
    a, r = rows(client, "2026-11-23")
    assert [x["standing"] for x in r[:13]].count("below minimum") == 3
    assert [x["facts"]["week"] for x in r[:13] if x["standing"] == "below minimum"] == [3, 4, 5]
    assert r[2]["facts"]["closing"] == 209100.0 and "USD 40,900.00 below the minimum" in r[2]["sentence"]
    assert a["proposal_the_rules_give"] == "for the treasury analyst, weeks below the minimum first"


def test_16_nov_an_item_with_no_date(client):
    a, r = rows(client, "16 November 2026")
    assert r[13]["item"] == "Not placed CFI-2901" and r[13]["standing"] == "cannot tell"
    assert a["proposal_the_rules_give"] == "for the treasury analyst, items with no date first"


def test_9_nov_exactly_at_the_minimum_is_not_below(client):
    a, r = rows(client, "9 Nov 2026")
    assert r[0]["facts"]["closing"] == 250000.0 and r[0]["standing"] == "at or above minimum"
    assert "exactly at the minimum USD 250,000.00, which is not below it" in r[0]["sentence"]
    assert a["proposal_the_rules_give"] == "for the treasury analyst, ready to share"


def test_a_week_with_no_input_answers_404_and_saves_nothing(client):
    assert "No cash forecast input is held for the week starting 7 Dec 2026." in get(client, "7 Dec 2026", 404)["detail"]


def test_the_forecast_is_saved_as_a_draft_and_changes_nothing(client):
    before = get(client, "30 Nov 2026")
    body = {"rows": [{"week_or_item": "Assumptions", "what_the_records_show": "x", "rule": "FC-2", "mark": "Worked out"}],
            "proposal": "Proposal: for the treasury analyst, ready to share.", "drafted_by": "t"}
    saved = client.post("/ledger/cash-forecasts/drafts", headers=H, params={"week_starting": "2026-11-30"}, json=body).json()
    assert saved["applied"] is True and saved["draft"]["rows"][0]["mark"] == "worked out"
    listed = client.get("/ledger/cash-forecasts/drafts", headers=H, params={"week_starting": "30 Nov 2026"}).json()
    assert listed["count"] == 1
    after = get(client, "30 Nov 2026")
    assert after["drafts_on_file"] == {"cash_forecasts": 1} and after["items"] == before["items"]
    assert client.post("/ledger/cash-forecasts/drafts", headers=H, params={"week_starting": "2026-11-30"},
                       json=dict(body, proposal="borrow")).status_code == 422


def test_the_finance_policy_restates_the_forecast_rules(client):
    text = client.get("/ledger/policy/FP-38", headers=H).json()["text"]
    assert "FC-1: The cash forecast runs 13 weeks" in text and "FC-7:" in text
