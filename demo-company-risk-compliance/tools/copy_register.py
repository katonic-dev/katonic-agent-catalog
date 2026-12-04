"""Write company_risk_compliance/seed_register_rows.py from the register of demo-company, so that the risk and compliance systems hold the same people,
entities, departments, cost centres and grades as the rest of Tarnwell Group.

The risk and compliance systems are a service of their own, so that they can be run and tested alone, and they keep a copy of the
register. tests/test_one_company.py holds the copy to demo-company's register whenever the two folders sit side by side.
Run from the demo-company-risk-compliance folder after demo-company's register changes:  python tools/copy_register.py
"""
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COMPANY = ROOT.parent / "demo-company"
OUT = ROOT / "company_risk_compliance" / "seed_register_rows.py"
PINNED = date(2026, 11, 30)
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
SETS = ("rg_entities", "rg_departments", "rg_cost_centres", "rg_grades", "rg_employees")
EMPLOYEE_FIELDS = ("id", "name", "title", "entity_id", "department_id", "cost_centre_id", "grade", "manager_id", "start_date")


def company_register() -> dict:
    """demo-company's register record sets, built at the pinned date, so that a start date is the date as written."""
    sys.path.insert(0, str(COMPANY))
    try:
        from company_demo.seed_registry import build_registry
    finally:
        sys.path.remove(str(COMPANY))
    built = build_registry(PINNED)
    return {name: built[name] for name in SETS}


def written(iso: str) -> str:
    day = date.fromisoformat(iso)
    return f"{day.day} {MONTHS[day.month - 1]} {day.year}"


def text(register: dict) -> str:
    out = ['"""The register of Tarnwell Group, as demo-company holds it: entities, departments with their cost centres and head,',
           "grades, and every employee. Written by tools/copy_register.py from demo-company's register. Do not edit by hand:",
           "change demo-company's register and run the script again. A start date is written as at 30 Nov 2026 and moves with",
           'the company date."""', "", "ENTITIES = ["]
    for e in register["rg_entities"].values():
        out.append(f"    {(e['id'], e['name'], e['town'], e['what_it_does'])!r},")
    out += ["]", "", "# department, name, entity, (first cost centre, name), (second cost centre, name), the department's head",
            "DEPARTMENTS = ["]
    centres = register["rg_cost_centres"]
    for dep in register["rg_departments"].values():
        first, second = dep["cost_centres"]
        out.append(f"    {(dep['id'], dep['name'], dep['entity_id'], (first, centres[first]['name']), (second, centres[second]['name']), dep['head_id'])!r},")
    out += ["]", "", "GRADES = ["]
    for g in register["rg_grades"].values():
        out.append(f"    {(g['id'], g['meaning'])!r},")
    out += ["]", "", "# employee, name, title, entity, department, cost centre, grade, manager, start date as written",
            "EMPLOYEE_ROWS = ["]
    for e in sorted(register["rg_employees"].values(), key=lambda x: x["id"]):
        row = tuple(e[f] for f in EMPLOYEE_FIELDS[:-1]) + (written(e["start_date"]),)
        out.append(f"    {row!r},")
    out += ["]", ""]
    return "\n".join(out)


if __name__ == "__main__":
    OUT.write_text(text(company_register()), encoding="utf-8", newline="\n")
    print(f"wrote {OUT.relative_to(ROOT)}")
