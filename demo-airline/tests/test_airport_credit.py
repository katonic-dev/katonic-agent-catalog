"""The airport system, the credit notes to the tenants: the rules CNA-1 to CNA-3 and the right answers of
scenarios/airport.md proved against the service."""
import copy
import json
from datetime import date

import pytest

from change_checks import accepted, refused, set_day
from conftest import H

CHECK = {"rows": [{"item": "Electricity", "what_the_records_show": "x", "mark": "differs"}],
         "proposal": "for the property accountant, an invoice line that differs", "summary": "s"}
ACCOUNTANT, MANAGER = "property accountant", "property manager"

# A month end and its first days, 1 January, a weekend, the leap day, the first days of April, the last day covered.
DAYS = [date(2026, 12, 25), date(2026, 12, 31), date(2027, 1, 1), date(2027, 1, 30), date(2027, 1, 31), date(2027, 2, 28),
        date(2027, 4, 1), date(2027, 4, 3), date(2027, 10, 31), date(2028, 1, 1), date(2028, 2, 29), date(2028, 3, 1),
        date(2028, 4, 2), date(2028, 12, 31)]


def path(iid):
    return f"/airport/tenant-invoices/{iid}/credit-notes"


def body(charge, role=ACCOUNTANT, version=1, by="Hester Quillon"):
    return {"charge": charge, "draft_version": version, "issued_by": by, "role": role}


def check(client, iid):
    r = client.post(f"/airport/tenant-invoices/{iid}/billing-checks", json=CHECK, headers=H)
    assert r.status_code == 200, r.text


def read(client, iid):
    return client.get(f"/airport/tenant-invoices/{iid}/billing-check", headers=H).json()


def arrive(client):
    iid = client.post("/admin/simulate/tenant-invoice", headers=H).json()["item_id"]
    check(client, iid)
    return iid


def test_an_electricity_line_is_credited_for_the_difference(client, store):
    check(client, "TBI-7102")
    before, invoices = read(client, "TBI-7102"), copy.deepcopy(store.data["ap_invoices"])
    assert before["added_by_the_system"]["credit_notes"] == [] and before["added_by_the_system"]["credited_in_all"] == 0
    answer = accepted(client, path("TBI-7102"), body("electricity"))
    note = answer["credit_note"]
    assert answer["id"] == "TCN-7901" and note["amount"] == 42.0 and note["tenant_id"] == "TNT-7102"
    assert (note["by"], note["role"], note["on"], note["draft_version"]) == ("Hester Quillon", ACCOUNTANT, "2026-11-30", 1)
    worked = read(client, "TBI-7102")["added_by_the_system"]
    assert worked["credit_notes"] == [note] and worked["credited_in_all"] == 42.0
    assert worked["standing_by_item"] == before["added_by_the_system"]["standing_by_item"]
    assert worked["rows"][2]["facts"]["credited"] == {"credit_note": "TCN-7901", "amount": 42.0, "on": "2026-11-30"}
    assert worked["rows"][2]["sentence"].endswith("TCN-7901 of 30 Nov 2026 credits USD 42.00.")
    assert worked["rows"][:2] == before["added_by_the_system"]["rows"][:2]
    assert store.data["ap_invoices"] == invoices
    assert read(client, "TBI-7104")["added_by_the_system"]["credit_notes"] == []


def test_a_charge_not_in_the_lease_is_credited_whole(client):
    check(client, "TBI-7104")
    assert accepted(client, path("TBI-7104"), body("Terminal marketing levy"))["credit_note"]["amount"] == 250.0


def test_above_the_accountants_limit_the_manager_issues_it(client, store):
    check(client, "TBI-7103")
    refused(client, store, path("TBI-7103"), body("turnover rent"), "USD 15,000.00", "USD 1,000.00", "CNA-2", MANAGER)
    answer = accepted(client, path("TBI-7103"), body("turnover rent", MANAGER))
    assert answer["credit_note"]["amount"] == 15000.0 and answer["id"] == "TCN-7901"


@pytest.mark.parametrize("iid, charge, says", [
    ("TBI-7101", "base rent", "agrees with the lease"), ("TBI-7101", "service charge", "agrees with the lease"),
    ("TBI-7101", "electricity", "agrees with the lease"), ("TBI-7101", "turnover rent", "agrees with the lease"),
    ("TBI-7105", "turnover rent", "No turnover statement is held")])
def test_a_line_with_nothing_to_credit_is_refused(client, store, iid, charge, says):
    check(client, iid)
    for role in (ACCOUNTANT, MANAGER):
        refused(client, store, path(iid), body(charge, role), "CNA-1", says, "Nothing was credited.")


def test_a_charge_is_credited_once(client, store):
    check(client, "TBI-7102")
    accepted(client, path("TBI-7102"), body("electricity"))
    for role in (ACCOUNTANT, MANAGER):
        refused(client, store, path("TBI-7102"), body("ELECTRICITY", role, by="Other"),
                "credited with TCN-7901, USD 42.00, by Hester Quillon on 30 Nov 2026", "CNA-3")


def test_exactly_the_limit_is_within_it_and_a_cent_over_is_not(client, store):
    iid = arrive(client)
    assert iid == "TBI-7170"
    line = store.data["ap_invoices"][iid]["lines"][0]
    line["amount"] = 19500.01
    refused(client, store, path(iid), body("base rent"), "USD 1,000.01", "CNA-2")
    line["amount"] = 19500.00
    answer = accepted(client, path(iid), body("base rent"))
    assert answer["credit_note"]["amount"] == 1000.0 and "exactly the limit" in answer["message"]


def test_the_limit_is_on_the_invoice_and_not_on_each_note(client, store):
    arrive(client)
    iid = arrive(client)
    accepted(client, path(iid), body("base rent"))
    refused(client, store, path(iid), body("service charge"), "USD 400.00, with USD 700.00 credited on the invoice before",
            "USD 1,100.00", "CNA-2")
    answer = accepted(client, path(iid), body("service charge", MANAGER, by="Anselm Roke"))
    assert answer["credited_on_the_invoice"] == 1100.0
    assert read(client, iid)["added_by_the_system"]["credited_in_all"] == 1100.0
    check(client, "TBI-7102")
    accepted(client, path("TBI-7102"), body("electricity"))


def test_a_line_billed_under_the_lease_is_a_re_bill(client, store):
    arrive(client), arrive(client)
    iid = arrive(client)
    refused(client, store, path(iid), body("base rent", MANAGER), "USD 200.00 under the amount due", "re-bill")
    assert read(client, iid)["period"] == "2026-11" and read(client, iid)["issued"] == "2026-11-30"


def test_odd_input_is_refused(client, store):
    refused(client, store, path("TBI-7102"), body("electricity"), "none is saved")
    check(client, "TBI-7102")
    for version in (2, 10 ** 30):
        refused(client, store, path("TBI-7102"), body("electricity", version=version), "the one version saved is 1")
    for charge in ("turnover rent", "x" * 500):
        said = refused(client, store, path("TBI-7102"), body(charge), "base rent, service charge and electricity", status=422)
        assert said.endswith("Nothing was credited.")
    r = client.post(path("TBI-7102"), headers={**H, "Content-Type": "application/json"},  # half a character
                    content=json.dumps(body("\ud800 rent")))
    assert r.status_code == 422 and r.json()["applied"] is False
    for iid in ("TBI-7199", "%20"):
        refused(client, store, path(iid), body("electricity"), "No invoice with id", status=404)
    for wrong in ({"role": "agent"}, {"role": None}, {"charge": " \t"}, {"charge": 3}, {"amount": 5000}):
        refused(client, store, path("TBI-7102"), {**body("electricity"), **wrong}, status=422)


def test_the_rules_are_listed_with_the_limits(client):
    items = client.get("/airport/tenant-credit-rules", headers=H).json()["items"]
    assert [r["id"] for r in items] == ["CNA-1", "CNA-2", "CNA-3"]
    assert items[1]["levels"] == [{"role": ACCOUNTANT, "limit_usd": 1000}, {"role": MANAGER, "limit_usd": None}]


def test_the_cases_hold_on_every_date(client, store):
    for day in DAYS:
        set_day(store, day)
        for iid in ("TBI-7101", "TBI-7102", "TBI-7103", "TBI-7104", "TBI-7105"):
            check(client, iid)
        refused(client, store, path("TBI-7101"), body("electricity"), "agrees")
        refused(client, store, path("TBI-7105"), body("turnover rent"), "cannot be told")
        refused(client, store, path("TBI-7103"), body("turnover rent"), "CNA-2")
        assert accepted(client, path("TBI-7102"), body("electricity"))["credit_note"]["amount"] == 42.0, day
        assert accepted(client, path("TBI-7104"), body("terminal marketing levy"))["credit_note"]["amount"] == 250.0, day
        assert accepted(client, path("TBI-7103"), body("turnover rent", MANAGER))["credit_note"]["amount"] == 15000.0, day
        iid = arrive(client)
        assert accepted(client, path(iid), body("base rent"))["credit_note"]["amount"] == 1000.0, day
