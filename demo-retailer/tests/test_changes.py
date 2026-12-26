"""What holds for every change of the tables of change_tables.py, whichever system it is in. The rules of each change are
in the test file of its system."""
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from change_checks import check_change, refused
from change_tables import CALLS, OPERATIONS, PEOPLE, TABLES
from conftest import ALL_SYSTEMS, H, make_env
from retailer.app import create_app
from retailer.store import STATE_FILE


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


def test_the_pages_say_which_changes_take_the_version_of_a_draft():
    here = Path(__file__).resolve().parent.parent
    readme, scenarios = ((here / name).read_text(encoding="utf-8") for name in ("README.md", "SCENARIOS.md"))
    line = next(x for x in readme.splitlines() if x.startswith("Where a change rests on a saved draft"))
    for name, (_, _, body) in CALLS.items():
        if OPERATIONS[name] == "change" and name != "record_refund_payment":
            assert ("draft_version" not in body) == (f"`{name}`" in line), name
    assert "`record_refund_payment` takes a version only with a return request" in line
    assert "after the draft it rests on" not in scenarios
    for name in ("record_order_cancellation", "record_shift_change"):
        assert f"`{name}`" in scenarios.split("rest on no draft", 1)[0].rsplit("\n", 1)[1], name


def test_a_reset_puts_right_a_state_file_of_another_version(tmp_path):
    """Such a file can lack fields that this version reads. The README says what to do."""
    env = make_env(DATA_DIR=str(tmp_path))
    with TestClient(create_app(env)) as client:
        assert client.post("/people/rosters/RS-261130-R014/check", headers=H, json={"breaches": []}).status_code == 200
    file = tmp_path / STATE_FILE
    saved = json.loads(file.read_text(encoding="utf-8"))
    for batch in saved["data"]["batches"].values():
        del batch["recall_counts"], batch["recall_closure"]
    file.write_text(json.dumps(saved), encoding="utf-8")
    with TestClient(create_app(env)) as client:
        assert client.post("/admin/reset", headers=H).status_code == 200
        assert client.get("/stock/batches", headers=H).status_code == 200
    page = (Path(__file__).resolve().parent.parent / "README.md").read_text(encoding="utf-8")
    assert "A state file written by another version of the service can lack fields" in page


def test_true_is_not_a_number_of_minutes_or_units(client, store):
    for table in TABLES:
        table.first(client)
        for name, field in [("record_shift_change", "break_minutes"), ("record_recall_count", "units_held_apart")]:
            if name in table.CALLS:
                _, path, body = table.CALLS[name]
                refused(client, store, path, {**body, field: True}, field, status=422)
