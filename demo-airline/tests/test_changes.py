"""What holds for every change of the company, whichever system it is in: a named person, a description that names its
refusals, and nothing changed by a call that is refused. Each change's own rules are in its system's tests."""
import pytest

from change_checks import check_what_every_change_keeps
from conftest import ALL_SYSTEMS


@pytest.mark.parametrize("system", ALL_SYSTEMS)
def test_every_change_needs_a_named_person_and_refuses_odd_input(client, store, system):
    check_what_every_change_keeps(client, store, system)
