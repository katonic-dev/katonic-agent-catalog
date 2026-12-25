"""What holds for every change of the tables of change_tables.py, whichever system it is in. The rules of each change are
in the test file of its system."""
from pathlib import Path

import pytest

from change_checks import check_change, refused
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


def test_the_pages_name_every_change_its_rule_and_that_no_agent_holds_it():
    here = Path(__file__).resolve().parent.parent
    readme, scenarios = ((here / name).read_text(encoding="utf-8") for name in ("README.md", "SCENARIOS.md"))
    table = readme.split("## Changes held to a rule")[1].split("\n## ")[0]
    assert "No agent in `../retail/agents` is given any change" in table
    for name in (n for n, effect in OPERATIONS.items() if effect == "change"):
        assert f"`{name}`" in table and f"`{name}`" in scenarios, name
    for held in (here.parent / "retail" / "agents").glob("*/agent.yaml"):
        assert not [n for n, effect in OPERATIONS.items() if effect == "change" and n in held.read_text(encoding="utf-8")], held


def test_true_is_not_a_number_of_minutes_or_units(client, store):
    for table in TABLES:
        table.first(client)
        for name, field in [("record_shift_change", "break_minutes"), ("record_recall_count", "units_held_apart")]:
            if name in table.CALLS:
                _, path, body = table.CALLS[name]
                refused(client, store, path, {**body, field: True}, field, status=422)
