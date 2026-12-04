"""The register of Tarnwell Group as the risk and compliance systems hold it: the copy of demo-company's register
(seed_register_rows.py) and the people that only the risk and compliance systems name.

The people below have ids demo-company does not use, EMP-3680 to EMP-3699, and sit in entities, departments and cost
centres of the company's register. Every system of this service reads the register and none changes it. A start date
is written as at 30 Nov 2026 and is built as the same number of days before the company date, so every date moves with
the company date.

The helpers at the end (employee_of, name_of, named, department_of, cost_centre_of, management_line, people) are what the
systems import. Each reads with .get, so it works while a record set is empty.
"""

from __future__ import annotations

from datetime import date, timedelta

from .seed_register_rows import DEPARTMENTS, EMPLOYEE_ROWS, ENTITIES, GRADES

PINNED = date(2026, 11, 30)  # the date the start dates are written against; never a date of the data
MONTH_NO = {m: i + 1 for i, m in enumerate(("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"))}

# The people only this service names.
# employee, name, title, entity, department, cost centre, grade, manager, start date as written
STAFF_ROWS = [
    ("EMP-3680", "Rosamund Carvosso", "head of risk and compliance", "ENT-1", "DEP-25", "CC-129", "G6", "EMP-3060", "3 Mar 2017"),
    ("EMP-3681", "Thaddeus Polwhele", "compliance manager", "ENT-1", "DEP-25", "CC-129", "G5", "EMP-3680", "12 Sep 2018"),
    ("EMP-3682", "Iseult Trevaskis", "regulatory change analyst", "ENT-1", "DEP-25", "CC-129", "G4", "EMP-3681", "7 Jun 2021"),
    ("EMP-3683", "Benedek Carnsew", "compliance officer", "ENT-1", "DEP-25", "CC-129", "G3", "EMP-3681", "16 Jan 2023"),
    ("EMP-3684", "Morgelyn Hosken", "enterprise risk manager", "ENT-1", "DEP-25", "CC-129", "G5", "EMP-3680", "20 Apr 2016"),
    ("EMP-3685", "Aurelian Trethowan", "risk analyst", "ENT-1", "DEP-25", "CC-129", "G4", "EMP-3684", "9 Nov 2020"),
    ("EMP-3686", "Clemency Bawden", "controls testing lead", "ENT-1", "DEP-25", "CC-129", "G4", "EMP-3680", "4 Feb 2019"),
    ("EMP-3687", "Jory Tremellen", "control tester", "ENT-1", "DEP-25", "CC-129", "G3", "EMP-3686", "18 Jul 2022"),
    ("EMP-3688", "Hester Polgreen", "third-party risk manager", "ENT-1", "DEP-25", "CC-129", "G5", "EMP-3680", "11 Mar 2019"),
    ("EMP-3689", "Kenwyn Rowe", "third-party risk analyst", "ENT-1", "DEP-25", "CC-129", "G3", "EMP-3688", "2 Oct 2023"),
    ("EMP-3690", "Melora Spargo", "ethics and investigations lead", "ENT-1", "DEP-25", "CC-129", "G5", "EMP-3680", "28 May 2018"),
    ("EMP-3691", "Peran Trebarwith", "investigator", "ENT-1", "DEP-25", "CC-129", "G4", "EMP-3690", "16 Aug 2021"),
    ("EMP-3692", "Wenna Rosewarne", "data protection officer", "ENT-1", "DEP-25", "CC-129", "G5", "EMP-3680", "8 Jan 2020"),
    ("EMP-3693", "Talan Nancarrow", "AI governance lead", "ENT-1", "DEP-25", "CC-129", "G4", "EMP-3680", "22 Feb 2024"),
    ("EMP-3694", "Elwyn Treganna", "senior internal auditor", "ENT-1", "DEP-25", "CC-130", "G4", "EMP-3058", "5 Sep 2017"),
    ("EMP-3695", "Ruan Chenoweth", "internal auditor", "ENT-1", "DEP-25", "CC-130", "G3", "EMP-3058", "13 Jun 2022"),
    ("EMP-3696", "Lowenna Trengrouse", "internal auditor for IT", "ENT-1", "DEP-25", "CC-130", "G3", "EMP-3058", "4 Dec 2023"),
    ("EMP-3697", "Gwithian Laity", "compliance monitoring analyst", "ENT-1", "DEP-25", "CC-129", "G3", "EMP-3681", "19 Apr 2022"),
]
STAFF = tuple(row[0] for row in STAFF_ROWS)


def written_to_date(today: date, written: str) -> str:
    """'4 Feb 2019' -> the date as many days before the company date as 4 Feb 2019 is before 30 Nov 2026, as YYYY-MM-DD."""
    day, month, year = written.split()
    back = (PINNED - date(int(year), MONTH_NO[month], int(day))).days
    return (today - timedelta(days=back)).isoformat()


def employee_records(today: date) -> list[dict]:
    rows = list(EMPLOYEE_ROWS) + list(STAFF_ROWS)
    return [{"id": eid, "name": name, "title": title, "entity_id": ent, "department_id": dep, "cost_centre_id": cc,
             "grade": grade, "manager_id": manager, "start_date": written_to_date(today, started)}
            for eid, name, title, ent, dep, cc, grade, manager, started in rows]


def build_register(today: date) -> dict:
    departments, cost_centres = {}, {}
    for dep, name, ent, cc1, cc2, head in DEPARTMENTS:
        departments[dep] = {"id": dep, "name": name, "entity_id": ent, "cost_centres": [cc1[0], cc2[0]], "head_id": head}
        for cc, cc_name in (cc1, cc2):
            cost_centres[cc] = {"id": cc, "name": cc_name, "department_id": dep, "entity_id": ent, "manager_id": head}
    return {
        "rg_entities": {e: {"id": e, "name": n, "town": t, "what_it_does": w} for e, n, t, w in ENTITIES},
        "rg_departments": departments,
        "rg_cost_centres": cost_centres,
        "rg_grades": {g: {"id": g, "meaning": m} for g, m in GRADES},
        "rg_employees": {e["id"]: e for e in employee_records(today)},
    }


# ------------------------------------------------------------------ helpers the systems import
def _key(any_id) -> str:
    return str(any_id or "").strip().upper()


def employee_of(d: dict, employee_id) -> dict | None:
    return d.get("rg_employees", {}).get(_key(employee_id))


def entity_of(d: dict, entity_id) -> dict | None:
    return d.get("rg_entities", {}).get(_key(entity_id))


def department_of(d: dict, department_id) -> dict | None:
    return d.get("rg_departments", {}).get(_key(department_id))


def cost_centre_of(d: dict, cost_centre_id) -> dict | None:
    return d.get("rg_cost_centres", {}).get(_key(cost_centre_id))


def name_of(d: dict, any_id) -> str | None:
    """The name of an employee, entity, department or cost centre, or None when the register holds none."""
    for rec in (employee_of(d, any_id), entity_of(d, any_id), department_of(d, any_id), cost_centre_of(d, any_id)):
        if rec:
            return rec.get("name")
    return None


def named(d: dict, any_id) -> str:
    """'Kit Sandercock (EMP-3018)', or the id alone when the register holds no name for it."""
    name = name_of(d, any_id)
    return f"{name} ({_key(any_id)})" if name else str(any_id)


def management_line(d: dict, employee_id) -> list[dict]:
    """The employee's managers upward, nearest first, to the one who reports to no one."""
    out, seen = [], set()
    emp = employee_of(d, employee_id)
    while emp and emp.get("manager_id") and emp["manager_id"] not in seen:
        seen.add(emp["manager_id"])
        emp = employee_of(d, emp["manager_id"])
        if emp:
            out.append(emp)
    return out


def people(d: dict) -> list[dict]:
    """Every employee of the register, in id order."""
    return [d["rg_employees"][k] for k in sorted(d.get("rg_employees", {}))]
