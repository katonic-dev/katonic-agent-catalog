"""The operator is built from its date, on any day. A day near the end of a month is a day some earlier month does not have."""
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from operator_demo.app import create_app
from operator_demo.seed import build_all
from operator_demo.seed_common import add_months
from conftest import H, make_env

# Every 29th, 30th and 31st of the year after the first, and the 29 February after it.
FIRST = date(2026, 12, 1)
LAST_DAYS = [d.isoformat() for d in (FIRST + timedelta(days=n) for n in range(365)) if d.day >= 29] + ["2028-02-29"]


def test_a_month_that_does_not_have_the_day_gives_its_last_day():
    assert add_months(date(2026, 12, 31), -18) == date(2025, 6, 30)
    assert add_months(date(2027, 1, 31), 1) == date(2027, 2, 28)
    assert add_months(date(2028, 2, 29), -12) == date(2027, 2, 28) and add_months(date(2028, 2, 29), 48) == date(2032, 2, 29)
    assert add_months(date(2027, 8, 17), -62) == date(2022, 6, 17) and add_months(date(2026, 11, 28), 2) == date(2027, 1, 28)


@pytest.mark.parametrize("day", LAST_DAYS)
def test_the_operator_is_built_on_the_last_days_of_a_month(day):
    assert build_all(date.fromisoformat(day))["inv_resources"]


@pytest.mark.parametrize("day,fitted_2702,fitted_2707", [
    ("2026-12-31", "31 Oct 2021", "30 Jun 2025"),    # June has no 31st: the string of RES-2707 is fitted on its last day
    ("2027-01-31", "30 Nov 2021", "31 Jul 2025"),    # November has no 31st: the string of RES-2702
    ("2027-08-30", "30 Jun 2022", "28 Feb 2026"),    # February has no 30th
    ("2028-02-29", "29 Dec 2022", "29 Aug 2026"),
])
def test_a_battery_string_is_as_old_on_a_last_day_of_the_month_as_on_any_other(day, fitted_2702, fitted_2707):
    """The strings of RES-2702 and RES-2707 are fitted 62 and 18 months before the operator date, on every date."""
    c = TestClient(create_app(make_env(OPERATOR_TODAY=day)))
    for rid, fitted, months, status in (("RES-2702", fitted_2702, 62, "in the range"), ("RES-2707", fitted_2707, 18, "outside the range")):
        r = c.get(f"/performance/equipment/{rid}", headers=H).json()
        age = next(x for x in r["readings"] if x["kind"] == "battery age")
        assert age["latest_weekly_figure"] == months and age["latest_daily_reading"]["value"] == months, (rid, age)
        assert age["comparison"]["status"] == status
        assert r["record"]["sentence"].startswith(f"The asset record gives the battery string as fitted on {fitted}.")
    listed = [x["resource_id"] for x in c.get("/performance/equipment", headers=H).json()["items"]]
    assert listed[0] == "RES-2702" and "RES-2707" not in listed
