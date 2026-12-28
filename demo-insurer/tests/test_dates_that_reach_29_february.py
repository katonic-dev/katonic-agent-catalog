"""The insurer is built on every date, also where a date so many years on or back would fall on 29 February, and a
triangle valued on that day says what its accident years are."""
from datetime import date

import pytest
from fastapi.testclient import TestClient

from conftest import H, make_env
from insurer.app import create_app
from insurer.seed_policy import years_from


def test_the_same_day_years_on_is_28_february_where_the_year_has_no_29_february():
    assert years_from(date(2028, 2, 29), -25) == date(2003, 2, 28)
    assert years_from(date(2028, 2, 29), 3) == date(2031, 2, 28)
    assert years_from(date(2028, 2, 29), 4) == date(2032, 2, 29)
    assert years_from(date(2026, 11, 26), -25) == date(2001, 11, 26)


@pytest.mark.parametrize("day", ["2028-02-23", "2028-02-29", "2028-03-17"])
def test_the_insurer_is_built_on_a_date_that_reaches_29_february(day):
    """On 2028-02-23 a change takes effect on 29 February for a driver who is exactly 25 that day; on 2028-03-17 a policy
    started on 29 February and the test of its car falls due three years on."""
    assert create_app(make_env(INSURER_TODAY=day)) is not None


@pytest.mark.parametrize("day, ends_on, runs", [
    ("2028-02-29", "the last day of February", "from 01 March 2027 to 29 February 2028"),
    ("2032-02-29", "the last day of February", "from 01 March 2031 to 29 February 2032"),
    ("2028-02-28", "28 February", "from 01 March 2027 to 28 February 2028"),
    ("2028-03-01", "1 March", "from 02 March 2027 to 01 March 2028"),
    ("2029-02-28", "28 February", "from 29 February 2028 to 28 February 2029"),
    ("2027-02-28", "28 February", "from 01 March 2026 to 28 February 2027")])
def test_an_accident_year_valued_on_29_february_begins_on_1_march(day, ends_on, runs):
    """An accident year is the 12 months that end on the valuation day. Most years have no 29 February, so valued on that
    day the years end on the last day of February and the latest begins on 1 March, a whole year like every other."""
    client = TestClient(create_app(make_env(INSURER_TODAY=day)))
    listed = client.get("/reserving/triangles", headers=H).json()["items"]
    assert len(listed) == 4
    for triangle in listed:
        one = client.get(f"/reserving/triangles/{triangle['triangle_id']}", headers=H).json()
        assert one["valued_on"] == triangle["valued_on"] == day
        assert one["accident_year_is"] == triangle["accident_year_is"] == (
            f"The 12 months that end on {ends_on} of the year named. Accident year {day[:4]} runs {runs}, "
            "so it is a complete year at 12 months on the valuation day."), one["accident_year_is"]
