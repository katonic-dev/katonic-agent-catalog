"""One company, more than one service. The risk and compliance systems hold a copy of demo-company's register, and no id of theirs outside
the register is an id of demo-company, or of any other demo-company-* service next to it, and no record prefix is shared.

Skipped when demo-company is not next to this folder.
"""
import importlib
import re
import sys
from datetime import date
from pathlib import Path

import pytest

from company_risk_compliance.seed import build_all
from company_risk_compliance.seed_register import STAFF_ROWS
from conftest import TODAY

ROOT = Path(__file__).resolve().parents[1]
COMPANY = ROOT.parent / "demo-company"
if not (COMPANY / "company_demo" / "seed.py").is_file():
    pytest.skip("demo-company is not next to this folder", allow_module_level=True)

DAY = date.fromisoformat(TODAY)
REGISTER = ("rg_entities", "rg_departments", "rg_cost_centres", "rg_grades", "rg_employees")
ID = re.compile(r"[A-Z]{2,4}-[0-9A-Z-]+")
STAFF = {row[0] for row in STAFF_ROWS}


def imported(folder: Path, module: str):
    sys.path.insert(0, str(folder))
    try:
        return importlib.import_module(module)
    finally:
        sys.path.remove(str(folder))


def others() -> dict:
    """Every other service of the company next to this one: demo-company and any demo-company-* folder, by name."""
    found = {"demo-company": ("company_demo", COMPANY)}
    for folder in sorted(ROOT.parent.glob("demo-company-*")):
        packages = [p.parent.name for p in folder.glob("*/seed.py") if (p.parent / "app.py").is_file()]
        if folder != ROOT and len(packages) == 1:
            found[folder.name] = (packages[0], folder)
    return found


def ids_of(data: dict) -> dict:
    """Every record id outside the register, with the record set that holds it."""
    found = {}
    for name, records in data.items():
        if name in REGISTER:
            continue
        keys = records.keys() if isinstance(records, dict) else [r.get("id") for r in records if isinstance(r, dict)]
        for key in keys:
            if key and ID.fullmatch(str(key)):
                found[str(key)] = name
    return found


def prefix(ident: str) -> str:
    return ident.split("-")[0]


@pytest.fixture(scope="module")
def built() -> dict:
    return {name: imported(folder, package + ".seed").build_all(DAY) for name, (package, folder) in others().items()}


def test_the_register_is_demo_companys_register():
    theirs = imported(COMPANY, "company_demo.seed_registry").build_registry(DAY)
    mine = build_all(DAY)
    for name in REGISTER:
        held = {k: v for k, v in mine[name].items() if k not in STAFF}
        assert held.keys() == theirs[name].keys(), f"{name}: run python tools/copy_register.py"
        for key, record in held.items():
            for field, value in record.items():
                assert theirs[name][key].get(field) == value, f"{name} {key} {field}: run python tools/copy_register.py"


def test_the_people_only_this_service_names_have_ids_demo_company_does_not_use():
    theirs = imported(COMPANY, "company_demo.seed_registry").build_registry(DAY)
    extra = set(build_all(DAY)["rg_employees"]) - set(theirs["rg_employees"])
    assert extra == STAFF
    assert all(3680 <= int(e.split("-")[1]) <= 3699 for e in extra)


def test_no_id_and_no_prefix_is_shared_with_another_service_of_the_company(built):
    mine = ids_of(build_all(DAY))
    assert mine, "the risk and compliance systems hold no record id"
    for service, data in built.items():
        theirs = ids_of(data)
        shared = sorted(set(mine) & set(theirs))
        assert not shared, f"ids in the risk and compliance systems and in {service}: " + ", ".join(f"{i} ({mine[i]}, {theirs[i]})" for i in shared[:10])
        prefixes = sorted({prefix(i) for i in mine} & {prefix(i) for i in theirs})
        assert not prefixes, f"record prefixes the risk and compliance systems share with {service}: {prefixes}"


def test_every_rule_id_starts_with_the_packs_prefix():
    for name, records in build_all(DAY).items():
        if name.endswith("_rules") and isinstance(records, dict):
            assert all(key.startswith("RX-") for key in records), name
