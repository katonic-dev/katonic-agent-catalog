"""The names of people and the figures every system takes: a name holds a character that can be read, a figure is finite."""

import importlib
import json
import pkgutil
from typing import get_type_hints

import pytest
from pydantic import BaseModel, ValidationError, create_model

import bank.systems
from conftest import H

BLANKS = ["   ", "\t", "\u00a0", "\u200b", "\u2800", "\u3164", "\u200b \ufe0f"]
NOT_FINITE = [float("nan"), float("inf"), float("-inf")]


def fields():
    """Every field of every body the systems take: the name of its place, and a model that holds it alone."""
    for module in pkgutil.iter_modules(bank.systems.__path__):
        m = importlib.import_module(f"bank.systems.{module.name}")
        for name, model in vars(m).items():
            if isinstance(model, type) and issubclass(model, BaseModel) and model.__module__ == m.__name__:
                hints = get_type_hints(model, include_extras=True)
                for field, info in model.model_fields.items():
                    yield f"{module.name}.{name}.{field}", info, create_model("One", x=(hints[field], getattr(m, "Field")(
                        ... if info.is_required() else info.default)))


def refused(model, value):
    try:
        model(x=value)
    except ValidationError:
        return True
    return False


def test_every_name_of_a_person_holds_a_character_that_can_be_read():
    needed = optional = 0
    for where, info, one in fields():
        if not where.endswith("_by") or where.endswith("rating_change_approved_by"):  # held to the same rule in its operation
            continue
        assert one(x="Zoë Ó Briain").x == "Zoë Ó Briain", where
        if info.is_required():
            needed += 1
            assert all(refused(one, blank) for blank in ["", *BLANKS]), where
        else:
            optional += 1
            assert {one(x=blank).x for blank in ["", *BLANKS]} == {"agent"}, where
    assert needed >= 14 and optional >= 30


def test_no_figure_is_without_an_end():
    seen = 0
    for where, info, one in fields():
        if info.annotation is float:
            seen += 1
            assert all(refused(one, value) for value in NOT_FINITE), where
    assert seen >= 16


@pytest.mark.parametrize("blank", BLANKS)
def test_a_change_with_a_blank_name_is_refused_and_changes_nothing(client, blank):
    for path, body in (("/deposits/holds/HLD-7002/release", {"released_by": blank, "reason": "Expired."}),
                       ("/screening/alerts/SCR-2001/close", {"disposition": "false_positive", "decided_by": blank}),
                       ("/fraud/cases/FRD-3002/decision", {"decision": "release", "decided_by": blank})):
        r = client.post(path, json=body, headers=H)
        assert r.status_code == 422 and "name of a person" in r.json()["detail"] and r.json()["applied"] is False, path
    assert client.get("/admin/changes", headers=H).json()["record_sets"] == {}


def test_a_blank_name_beside_a_default_is_stored_as_agent(client):
    r = client.post("/cards/cards/CRD-2001/block", json={"reason": "lost", "requested_by": "\u200b"}, headers=H)
    assert r.json()["card"]["blocked_by"] == "agent"


@pytest.mark.parametrize("value", NOT_FINITE)
def test_a_figure_that_is_not_finite_is_refused_and_the_record_still_reads(client, value):
    draft = {"response_text": "x", "outcome": "upheld", "log_entry": "x", "redress_amount": value, "redress_account_id": "ACC-1009-01"}
    entries = {"resolution": "refer_to_person", "evidence": ["x"], "adjusting_amount": value}
    code = {"code": "def run_record(record):\n    return {}", "tests": [{"test": "T1", "inputs": {"A": [value]}, "expected": {"B": 1}}]}
    for path, body, read in (("/complaints/complaints/CMP-1001/response-draft", draft, "/complaints/complaints/CMP-1001"),
                             ("/recon/breaks/BRK-4001/proposal", entries, "/recon/breaks/BRK-4001"),
                             ("/legacy/programs/LATEFEE/conversion-tests", code, "/legacy/programs/LATEFEE")):
        r = client.post(path, content=json.dumps(body), headers={**H, "Content-Type": "application/json"})
        assert r.status_code == 422 and "finite number" in r.json()["detail"], (path, r.text)
        assert client.get(read, headers=H).status_code == 200


@pytest.mark.parametrize("path, name", [("/recon/ledger", "amount_from"), ("/recon/ledger", "amount_to"), ("/recon/statements", "amount_from"),
                                        ("/recon/statements", "amount_to"), ("/core/accounts/ACC-1001-01/transactions", "min_amount")])
def test_a_search_by_an_amount_that_is_not_finite_is_refused(client, path, name):
    for value in ("NaN", "inf", "1e400"):
        assert client.get(path, headers=H, params={name: value}).status_code == 422, value
