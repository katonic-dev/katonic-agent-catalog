"""The airport system, the part of Airport Tenant Billing Check: the tenants, their leases, meter readings, turnover
statements and invoices. The right answers of scenarios/airport.md proved against the service."""
from datetime import date

from airline_demo.seed_airport_billing import billing
from conftest import H


def read(client, iid, status=200):
    r = client.get(f"/airport/tenant-invoices/{iid}/billing-check", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def standings(client, iid):
    return list(read(client, iid)["added_by_the_system"]["standing_by_item"].values())


def test_each_invoice_gives_the_standings_of_its_scenario(client):
    assert standings(client, "TBI-7101") == ["agrees"] * 4
    assert standings(client, "TBI-7102") == ["agrees", "agrees", "differs"]
    assert standings(client, "TBI-7103") == ["agrees", "agrees", "agrees", "differs"]
    assert standings(client, "TBI-7104") == ["agrees", "agrees", "agrees", "not in the lease"]
    assert standings(client, "TBI-7105") == ["agrees", "agrees", "agrees", "cannot tell"]


def test_electricity_is_the_metered_units_at_the_rate(client):
    row = read(client, "TBI-7102")["added_by_the_system"]["rows"][2]
    assert row["facts"] == {"billed": 336.0, "due": 294.0, "kwh": 1400, "difference": 42.0}
    assert row["source"] == "MRE-7102, LSE-7102"


def test_turnover_rent_counts_only_the_turnover_above_the_threshold(client):
    assert read(client, "TBI-7101")["added_by_the_system"]["rows"][3]["facts"]["due"] == 1000.0
    row = read(client, "TBI-7103")["added_by_the_system"]["rows"][3]
    assert row["facts"]["due"] == 6240.0 and row["facts"]["difference"] == 15000.0


def test_an_invoice_not_held_answers_404(client):
    assert read(client, "TBI-7199", 404)["detail"] == (
        "No invoice with id TBI-7199. The airport system holds no tenant invoice with that id. Nothing else was looked up "
        "and nothing was saved.")


def test_a_draft_is_saved_and_changes_nothing(client):
    before = read(client, "TBI-7102")
    body = {"rows": [{"item": "Electricity", "what_the_records_show": "x", "mark": "differs"}],
            "proposal": "for the property accountant, an invoice line that differs", "summary": "s"}
    r = client.post("/airport/tenant-invoices/TBI-7102/billing-checks", json=body, headers=H)
    assert r.status_code == 200 and r.json()["draft"]["version"] == 1, r.text
    after = read(client, "TBI-7102")
    assert after["drafts_on_file"] == {"billing_checks": 1}
    assert after["added_by_the_system"] == before["added_by_the_system"]
    assert after["lines"] == before["lines"]


def test_an_invoice_is_issued_after_the_month_it_bills_and_not_after_the_company_date():
    for today in (date(2026, 11, 30), date(2027, 1, 1), date(2027, 2, 5), date(2027, 3, 26), date(2027, 3, 31)):
        for x in billing(today)["ap_invoices"].values():
            assert x["issued"][:7] > x["period"] and x["issued"] <= today.isoformat(), today
