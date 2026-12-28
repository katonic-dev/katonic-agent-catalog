"""Procurement, the cases read by month or quarter on other company dates: the records of the scorecards stand in the last complete
quarter, those of the price checks in the company's month, the spend lines and the savings claims in the months before it, and
CTR-8601's notice date in its window."""
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from company_demo.app import create_app
from company_demo.seed import build_all
from company_demo.seed_common import is_working_day
from conftest import H, TODAY, make_env

DAYS = ["2026-12-31", "2027-01-01", "2027-01-02", "2027-01-11", "2027-01-15", "2027-02-28", "2027-03-31", "2027-04-01", "2027-07-18",
        "2027-10-31", "2028-02-29", "2028-08-13", "2028-12-31"]
CASES = [f"/supplier-scorecards/VEN-{n}" for n in (504, 507, 511, 537, 512, 501)]
CASES += [f"/catalogue-price-checks/VEN-{n}" for n in (525, 538, 540, 537, 518, 512)]
CASES += [f"/off-contract-reviews/CC-{n}" for n in (113, 115, 114, 125, 126)]
CASES += ["/maverick-report", "/renewal-watch", "/renewal-watch?contract=CTR-8601"]
CASES += [f"/requisitions/PRQ-{n}/check" for n in range(7601, 7606)]


def answers(day) -> dict:
    out = {}
    with TestClient(create_app(make_env(COMPANY_TODAY=day))) as client:
        for path in CASES:
            a = client.get(f"/procurement{path}", headers=H).json()["added_by_the_company"]
            out[path] = (a["proposal_the_rules_give"], sorted((m["rule"], m["standing"]) for m in a["rule_measures"]))
        for kind, backs in (("savings-check", (1, 2, 3, 4)), ("maverick-report", (3, 4, 5))):
            for back in backs:
                n = int(day[:4]) * 12 + int(day[5:7]) - 1 - back
                a = client.get(f"/procurement/{kind}?month={n // 12}-{n % 12 + 1:02d}", headers=H).json()["added_by_the_company"]
                out[f"{kind}, {back} months back"] = (a["proposal_the_rules_give"],
                                                      sorted((m["rule"], m["standing"]) for m in a["rule_measures"]))
    return out


@pytest.fixture(scope="module")
def pinned():
    return answers(TODAY)


@pytest.mark.parametrize("day", DAYS)
def test_every_case_read_by_month_or_quarter_keeps_its_answer(day, pinned):
    got = answers(day)
    # finance's own records of VEN-512 (INV-7303, INV-7311, INV-7312) fall in the quarter that ended in the first days of a
    # quarter; on the 1st of a month no price line can be created after VEN-537's order
    left_out = set()
    into = (date.fromisoformat(day) - date(int(day[:4]), 3 * ((int(day[5:7]) - 1) // 3) + 1, 1)).days
    if into < 50:
        left_out.add("/supplier-scorecards/VEN-512")
        assert got["/supplier-scorecards/VEN-512"][0] == pinned["/supplier-scorecards/VEN-512"][0]
    if day.endswith("-01"):
        left_out.add("/catalogue-price-checks/VEN-537")
    assert {k for k in pinned if got[k] != pinned[k]} <= left_out


@pytest.mark.parametrize("day", [TODAY, *DAYS])
def test_the_records_stand_in_their_month_or_quarter(day):
    today = date.fromisoformat(day)
    data = build_all(today)
    pos, grs, invs = data["ap_purchase_orders"], data["ap_goods_receipts"], data["ap_invoices"]
    ours = {k: p for k, p in pos.items() if "PO-7140" <= k <= "PO-7151"}
    for p in ours.values():
        assert p["raised_on"] < p["approved_on"] <= day
        assert all(p["approved_on"] <= g["received_on"] <= day for g in grs.values() if g["po_id"] == p["id"])
        assert all(p["approved_on"] <= i["invoice_date"] <= day for i in invs.values() if i["po_id"] == p["id"])
    for g in data["pc_goods_receipt_notes"].values():
        assert pos[g["po_id"]]["approved_on"] <= g["received_on"] <= day, g["id"]
    # a claim's order is raised by the end of the claim's month, one to four months before the company's
    months = set()
    for x in data["pc_savings_claims"].values():
        back = (today.year - int(x["month"][:4])) * 12 + today.month - int(x["month"][5:])
        months.add(back)
        if x["po_id"]:
            assert pos[x["po_id"]]["raised_on"][:7] <= x["month"], x["id"]
    assert months == {1, 2, 3, 4}
    # CTR-8601: the notice date is the last working day of the 60 days, 40 working days before the term end
    c = data["pc_contracts"]["CTR-8601"]
    notice = today + timedelta(days=60)
    while not is_working_day(notice):
        notice -= timedelta(days=1)
    end = date.fromisoformat(c["term_end"])
    assert sum(is_working_day(notice + timedelta(days=n)) for n in range(1, (end - notice).days + 1)) == 40
    after = end + timedelta(days=1)
    assert (c["term_start"][:7], c["first_start"][:7]) == (f"{after.year - 1}-{after.month:02d}", f"{after.year - 4}-{after.month:02d}")
    # every requisition's year holds the budget of its cost centre
    for r in data["pc_requisitions"].values():
        assert f"PB-{r['cost_centre_id']}-{r['submitted_at'][:4]}" in data["pc_budgets"], r["id"]


def test_the_dates_of_30_nov_2026_are_as_written():
    data = build_all(date.fromisoformat(TODAY))
    c = data["pc_contracts"]["CTR-8601"]
    assert (c["first_start"], c["term_start"], c["term_end"]) == ("2023-03-30", "2026-03-30", "2027-03-29")
    assert [x["month"] for x in data["pc_savings_claims"].values()] == (
        ["2026-07"] * 3 + ["2026-08"] * 2 + ["2026-09"] * 2 + ["2026-10"] * 3)
    assert data["ap_purchase_orders"]["PO-7140"]["raised_on"] == "2026-07-03"
    assert data["pc_delivery_promises"]["PO-7145-4"]["company_changes"][0]["to_date"] == "2026-08-30"
    lines = data["pc_contract_price_lines"]
    assert (lines["CPL-8506"]["valid_to"], lines["CPL-8507"]["valid_from"], lines["CPL-8509"]["created_on"]) == (
        "2026-10-31", "2026-11-01", "2026-11-24")
    assert (data["pc_spend_lines"]["SPL-8805"]["date"], data["pc_spend_lines"]["SPL-8864"]["date"]) == ("2026-10-13", "2026-07-09")
    assert data["pc_spend_lines"]["SPL-8805"]["item"] == "data lines for 12 handheld scanners, October"
