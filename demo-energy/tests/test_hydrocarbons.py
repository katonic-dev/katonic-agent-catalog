"""The hydrocarbons system: the monthly records on other company dates than the pinned one, and one month against another
record of the same month. Each check has its cases in check_cases.py and its agent's step test."""
from datetime import date, timedelta

import pytest

from energy_demo.seed import build_all
from energy_demo.seed_hydrocarbons import WELLS
from energy_demo.systems import hydrocarbons_allocation, hydrocarbons_emissions
from conftest import H, TODAY

PINNED = date.fromisoformat(TODAY)
# The first, fourth and last day of 26 months: every length of month at every place, both kinds of February among them.
FIRSTS = [date(2026 + (10 + n) // 12, (10 + n) % 12 + 1, 1) for n in range(26)]
DAYS = sorted({d for f in FIRSTS for d in (f, f + timedelta(days=3), (f + timedelta(days=31)).replace(day=1) - timedelta(days=1))})


@pytest.fixture(scope="module")
def built():
    return {day: build_all(day) for day in DAYS}


def standings(module, data, records, day):
    """The standings of each month's record, the last closed month first."""
    return [[m["standing"] for m in module.build(data, r, day.isoformat())["rule_measures"]] for r in data[records].values()]


def test_a_billing_line_names_the_month_of_its_billing_and_the_budget_its_years(built):
    for day, data in built.items():
        years = set()
        for b in data["hc_billings"].values():
            month, year = b["period"].split()
            years.add(year)
            assert [x["description"] for x in b["lines"] if x["description"].startswith("Platform operations")] == \
                [f"Platform operations, {month}"], (day, b["id"])
        title = data["hc_budgets"]["AFE-6202"]["title"]
        assert title == "Harl North platform operations, " + " and ".join(sorted(years)), day


def test_a_billing_is_received_after_the_month_it_bills(built):
    for day, data in built.items():
        for b, closed in zip(data["hc_billings"].values(), data["hc_allocations"]):
            assert closed + "-31" < b["received_on"] <= day.isoformat(), (day, b["id"])


def test_an_allocation_is_closed_on_or_before_the_company_date(built):
    for day, data in built.items():
        for a in data["hc_allocations"].values():
            assert a["id"] + "-31" < a["closed_on"] <= day.isoformat(), (day, a["id"])


def test_no_well_produces_on_more_days_than_the_month_has(built):
    for day, data in built.items():
        for a in data["hc_allocations"].values():
            assert all(0 < t["producing_days"] <= a["days_in_month"] for t in a["well_tests"].values()), (day, a["id"])


@pytest.mark.parametrize("module, records", [(hydrocarbons_allocation, "hc_allocations"), (hydrocarbons_emissions, "hc_emissions")])
def test_each_month_back_keeps_its_standings_on_every_company_date(built, module, records):
    wanted = standings(module, build_all(PINNED), records, PINNED)
    for day, data in built.items():
        assert standings(module, data, records, day) == wanted, day


def test_the_last_closed_month_flares_exactly_the_consents_limit(built):
    for day, data in built.items():
        month = next(iter(data["hc_emissions"].values()))
        assert sum(r["ksm3"] for r in month["flare_readings"]) == 1500.0, day


def test_a_months_actual_oil_is_the_fiscal_meters_total(client):
    for period in ("2026-10", "2026-09", "2026-08", "2026-07"):
        report = client.get(f"/hydrocarbons/deferments/{period}/report", headers=H).json()
        assert report["actual_oil_bbl"] == client.get(f"/hydrocarbons/allocations/{period}", headers=H).json()["fiscal_total_bbl"]


def test_no_loss_is_more_than_the_wells_can_produce_in_its_hours(store):
    for period, month in store.data["hc_deferments"].items():
        rates = {WELLS[w].split()[1]: t["rate_bbl_per_day"] for w, t in store.data["hc_allocations"][period]["well_tests"].items()}
        whole = sum(rates.values())
        rates["TA-09"] = store.data["hc_well_tests"]["WTR-1204"]["separator"]["oil_bbl_per_day"]
        for x in month["losses"]:
            rate = rates[x["well"]] if x["well"] else whole
            assert x["oil_bbl"] <= rate * x["hours"] / 24, x["loss"]
