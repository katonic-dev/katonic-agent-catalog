"""A change is made for a named member of staff. A name that is empty or only spaces is no name, in every system."""
import importlib
import pkgutil
from datetime import date

import pytest
from pydantic import BaseModel, ValidationError

import operator_demo.systems as systems
from operator_demo.seed import build_all
from conftest import H, TODAY


def required_names():
    """Every required field of a request that says who did it, as (part of a system, request, field)."""
    found = []
    for info in pkgutil.iter_modules(systems.__path__):
        module = importlib.import_module(f"operator_demo.systems.{info.name}")
        for cls in vars(module).values():
            if isinstance(cls, type) and issubclass(cls, BaseModel) and cls.__module__ == module.__name__:
                found += [(info.name, cls, name) for name, field in cls.model_fields.items()
                          if name.endswith("_by") and field.is_required()]
    return found


NAMES = required_names()


def test_the_changes_of_every_system_ask_for_a_name():
    parts = {part for part, _, _ in NAMES}
    assert len(NAMES) >= 28 and {"assurance", "billing", "business", "care", "change", "compliance_privacy", "customer_contacts",
                                 "field", "fraud_swaps", "inventory_network", "orders", "performance_equipment", "wholesale"} <= parts


@pytest.mark.parametrize("part,request_model,field", NAMES, ids=[f"{p}.{c.__name__}.{f}" for p, c, f in NAMES])
@pytest.mark.parametrize("blank", ["", "   ", " \t\n", None, 7])
def test_spaces_are_no_name(part, request_model, field, blank):
    with pytest.raises(ValidationError) as refused:
        request_model.model_validate({field: blank})
    mine = [e for e in refused.value.errors() if e["loc"] == (field,)]
    assert mine, f"{request_model.__name__}.{field} took {blank!r} as a name"


@pytest.mark.parametrize("part,request_model,field", NAMES, ids=[f"{p}.{c.__name__}.{f}" for p, c, f in NAMES])
def test_a_name_is_kept_without_the_spaces_around_it(part, request_model, field):
    try:
        request_model.model_validate({field: "  Corin Maddox "})
    except ValidationError as refused:   # the other fields of the request are missing; the name itself is taken
        assert not [e for e in refused.errors() if e["loc"] == (field,)]


@pytest.mark.parametrize("path,body,field", [
    ("/business/quotes/QUO-4900/send", {"sent_by": "   "}, "sent_by"),
    ("/business/requirements/REQ-4604/quotes", {"draft_version": 1, "approved_by": " \t "}, "approved_by"),
    ("/change/requests/CHG-9001/decision", {"decision": "approved", "decided_by": "  ", "reason": "The plan is complete."}, "decided_by"),
    ("/billing/disputes/DSP-7101/outcome", {"outcome": "no credit", "rule": "ADJ-1", "decided_by": " "}, "decided_by"),
    ("/performance/equipment/RES-2702/work-orders", {"work": "Replace the battery string.", "raised_by": "    "}, "raised_by"),
])
def test_a_change_with_a_name_of_spaces_is_refused_and_changes_nothing(client, store, path, body, field):
    r = client.post(path, headers=H, json=body)
    assert r.status_code == 422, r.text
    said = r.json()
    assert said["applied"] is False and f"body.{field}" in said["detail"] and "a name is needed" in said["detail"]
    assert store.data == build_all(date.fromisoformat(TODAY))
