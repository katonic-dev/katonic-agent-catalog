"""The insurer is built on every date, also where a date so many years on or back would fall on 29 February."""
from datetime import date

import pytest

from conftest import make_env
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
