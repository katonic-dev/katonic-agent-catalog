"""What holds for every change of the tables of change_tables.py, whichever system it is in. The rules of each change are
in the test file of its system."""
import pytest

from change_checks import check_change
from change_tables import OPERATIONS, PEOPLE, TABLES
from conftest import ALL_SYSTEMS


@pytest.mark.parametrize("table", TABLES, ids=lambda t: t.__name__)
def test_a_change_refuses_odd_input_and_is_made_once(client, store, table):
    table.first(client)
    for name, (method, path, body) in table.CALLS.items():
        if OPERATIONS[name] == "change":
            check_change(client, store, path, body, PEOPLE)


def test_the_tables_and_the_descriptions_say_what_each_change_is_and_when_it_is_refused(client):
    for table in TABLES:
        assert set(table.CALLS) == {name for held in table.OPERATIONS.values() for name in held}, table.__name__
        for system, held in table.OPERATIONS.items():
            assert system in ALL_SYSTEMS
            doc = client.get(f"/{system}/openapi.json").json()
            served = {op["operationId"]: op for item in doc["paths"].values() for op in item.values()}
            for name, effect in held.items():
                assert served[name]["x-effect"] == effect, name
                assert len(served[name]["description"]) > 80 and "422" not in served[name]["responses"], name
                assert all(p.get("description") for p in served[name].get("parameters", [])), name
                if effect == "change":
                    for words in ("This is a change", "404", "409", "422"):
                        assert words in served[name]["description"], (name, words)
