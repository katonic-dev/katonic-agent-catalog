"""Ledger, Accrual Review: every right answer of scenarios/ledger-accruals.md proved against the service, the receipt after
the month's end that must not be accrued, the month read when none is sent, and the draft."""
from conftest import H


def get(client, month, status=200):
    r = client.get("/ledger/accruals/review", headers=H, params={"month": month} if month is not None else {})
    assert r.status_code == status, r.text
    return r.json()


def rows(client, month):
    a = get(client, month)["added_by_the_company"]
    return a, {x["item"].split(",")[0]: x for x in a["rule_measures"]}


def test_october_ready_to_book(client):
    a, r = rows(client, "October 2026")
    assert a["proposal_the_rules_give"] == "for the management accountant, ready to book"
    assert {k: v["standing"] for k, v in r.items()} == {"ACL-6101": "to accrue", "ACL-6102": "to accrue",
                                                        "ACL-6103": "nothing to accrue", "ACL-6104": "nothing to accrue",
                                                        "Accruals to book": "worked out"}
    assert r["ACL-6101"]["facts"]["accrual"] == 4625.0 and "250 received by GR-7801 on 14 Oct 2026" in r["ACL-6101"]["sentence"]
    assert r["ACL-6102"]["facts"]["accrual"] == 3200.0 and "SCF-7801" in r["ACL-6102"]["sentence"]
    assert "Invoiced in full" in r["ACL-6103"]["sentence"] and r["ACL-6103"]["rule"] == "AC-5"
    # the rule that must not fire: a receipt dated after the month's end is not accrued
    assert "3 Nov 2026, after the month's end, and counts for November 2026" in r["ACL-6104"]["sentence"]
    assert r["Accruals to book"]["facts"]["total"] == 7825.0


def test_an_empty_month_reads_the_last_month_ended(client):
    out = get(client, "")
    assert out["period"] == "2026-10" and "Read the last month ended, October 2026" in out["date_read_sentence"]
    assert get(client, None)["id"] == "ACW-2026-10"


def test_september_two_lines_with_no_support(client):
    a, r = rows(client, "2026-09")
    assert a["proposal_the_rules_give"] == "for the management accountant, lines with no support first"
    assert r["ACL-6111"]["facts"]["accrual"] == 1530.0
    assert r["ACL-6112"]["standing"] == "no support" and r["ACL-6112"]["facts"]["value_at_the_order_price"] == 2400.0
    assert r["ACL-6113"]["standing"] == "no support" and "SCF-7813 is not signed" in r["ACL-6113"]["sentence"]
    assert "2 lines with no support, USD 4,250.00 at the order's price, not accrued" in r["Accruals to book"]["sentence"]


def test_august_received_over_the_order(client):
    a, r = rows(client, "Aug 2026")
    assert a["proposal_the_rules_give"] == "for the management accountant, receipts over the order first"
    assert r["ACL-6121"]["standing"] == "over the order" and r["ACL-6121"]["facts"]["accrual"] == 3100.0
    assert r["ACL-6121"]["facts"]["quantity_over_the_order"] == 40
    assert r["Accruals to book"]["facts"]["by_entity"] == {"ENT-1": 2750.0, "ENT-2": 3100.0}


def test_july_a_line_with_no_price_cannot_be_told(client):
    a, r = rows(client, "July 2026")
    assert a["proposal_the_rules_give"] == "for the management accountant, lines that cannot be told first"
    assert r["ACL-6132"]["standing"] == "cannot tell" and r["ACL-6132"]["facts"]["accrual"] is None
    assert r["Accruals to book"]["facts"]["total"] == 3800.0


def test_a_month_with_no_worksheet_answers_404_and_saves_nothing(client):
    assert "No accrual worksheet is held for June 2026." in get(client, "June 2026", 404)["detail"]
    r = client.post("/ledger/accruals/reviews", headers=H, params={"month": "June 2026"},
                    json={"rows": [{"order_line": "x", "what_the_records_show": "y", "mark": "to accrue"}],
                          "proposal": "for the management accountant, ready to book"})
    assert r.status_code == 404


def test_the_review_is_saved_as_a_draft_and_changes_nothing(client):
    before = get(client, "October 2026")
    body = {"rows": [{"order_line": "Accruals to book", "what_the_records_show": "2 lines", "rule": "AC-1",
                      "mark": "Worked out"}],
            "proposal": "Proposal: for the management accountant, ready to book.", "summary": "s", "drafted_by": "t"}
    saved = client.post("/ledger/accruals/reviews", headers=H, params={"month": "October 2026"}, json=body).json()
    assert saved["applied"] is True and saved["draft"]["version"] == 1 and saved["draft"]["rows"][0]["mark"] == "worked out"
    listed = client.get("/ledger/accruals/reviews", headers=H, params={"month": "2026-10"}).json()
    assert listed["count"] == 1 and listed["items"][0]["proposal"] == "for the management accountant, ready to book"
    after = get(client, "October 2026")
    assert after["drafts_on_file"] == {"accrual_reviews": 1}
    assert after["added_by_the_company"] == before["added_by_the_company"]
    bad = dict(body, proposal="post it")
    assert client.post("/ledger/accruals/reviews", headers=H, params={"month": "October 2026"}, json=bad).status_code == 422


def test_the_finance_policy_restates_the_accrual_rules(client):
    text = client.get("/ledger/policy/FP-18", headers=H).json()["text"]
    assert "AC-1: At each month's end an accrual is booked" in text and "AC-6:" in text
