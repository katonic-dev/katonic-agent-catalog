"""The operations system, the part of Fuel Uplift Reconciliation: each day's fuel uplifts reconciled across the litres
planned, uplifted and invoiced. The right answers of scenarios/operations.md proved against the service."""
from conftest import H


def read(client, day, status=200):
    r = client.get(f"/operations/fuel-days/{day}/uplift-reconciliation", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def standings(client, day):
    return read(client, day)["added_by_the_system"]["standing_by_item"]


def test_each_day_gives_the_standings_of_its_scenario(client):
    assert set(standings(client, "2026-11-29").values()) == {"reconciled"}
    assert standings(client, "2026-11-28") == {"FUL-5111 Wrenmoor 101": "invoice differs",
                                               "FUL-5112 Wrenmoor 501": "differs from plan",
                                               "FUL-5113 Wrenmoor 102": "reconciled"}
    assert standings(client, "2026-11-27") == {"FUL-5121 Wrenmoor 301": "cannot tell",
                                               "FUL-5122 Wrenmoor 302": "cannot tell",
                                               "FUL-5123 Wrenmoor 503": "reconciled"}


def test_last_is_the_day_before_the_company_date(client):
    assert read(client, "last")["id"] == "2026-11-29"


def test_exactly_the_share_is_within_it(client):
    rows = {r["source"]: r for r in read(client, "2026-11-29")["added_by_the_system"]["rows"]}
    assert "exactly the 1% allowed, which is within it" in rows["FUL-5103"]["sentence"]
    rows = {r["source"]: r for r in read(client, "2026-11-28")["added_by_the_system"]["rows"]}
    assert "exactly the 5% allowed, which is within it" in rows["FUL-5113"]["sentence"]
    assert rows["FUL-5111"]["facts"]["invoice_difference"] == 90


def test_a_day_not_held_answers_404(client):
    assert read(client, "2026-11-01", 404)["detail"] == (
        "No day with id 2026-11-01. The operations system holds no fuel uplifts for 1 Nov 2026. Nothing else was looked "
        "up and nothing was saved.")


def test_the_uplifts_are_listed(client):
    assert client.get("/operations/fuel-uplifts", headers=H).json()["count"] == 9


def test_a_draft_is_saved_and_changes_nothing(client):
    before = read(client, "2026-11-28")
    body = {"rows": [{"item": "FUL-5111 Wrenmoor 101", "what_the_records_show": "x", "mark": "invoice differs"}],
            "proposal": "for the fuel manager, invoices to query", "summary": "s"}
    r = client.post("/operations/fuel-days/2026-11-28/uplift-reconciliations", json=body, headers=H)
    assert r.status_code == 200 and r.json()["draft"]["version"] == 1, r.text
    after = read(client, "2026-11-28")
    assert after["drafts_on_file"] == {"fuel_uplift_reconciliations": 1}
    assert after["added_by_the_system"] == before["added_by_the_system"]
    bad = dict(body, proposal="pay the invoice")
    assert client.post("/operations/fuel-days/2026-11-28/uplift-reconciliations", json=bad, headers=H).status_code == 422


def test_a_day_that_is_not_in_the_calendar_answers_404(client):
    for day in ("2026-02-30", "2027-13-45"):
        assert read(client, day, 404)["detail"] == (
            f"No day with id {day}. The operations system holds no fuel uplifts for {day}. Nothing else was looked up and nothing was saved.")
        assert client.get(f"/operations/fuel-days/{day}/uplift-reconciliations", headers=H).status_code == 404
