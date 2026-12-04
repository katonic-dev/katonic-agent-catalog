"""The register of Tarnwell Group as the IT systems hold it: the copy of demo-company's register (seed_register_rows.py)
and the IT team that only the IT systems name.

demo-company's register holds two people of the IT department: its head, Kit Sandercock (EMP-3018), and one support
analyst. The IT systems name the rest of the team, EMP-3600 to EMP-3616, ids that demo-company does not use. Every other
system of the IT service reads the register and none changes it. A start date is written as at 30 Nov 2026 and is built as
the same number of days before the company date, so every date moves with the company date.

The helpers at the end (employee_of, name_of, named, department_of, cost_centre_of, management_line, people) are what the
systems import. Each reads with .get, so it works while a record set is empty.
"""

from __future__ import annotations

from datetime import date, timedelta

from .seed_register_rows import DEPARTMENTS, EMPLOYEE_ROWS, ENTITIES, GRADES

PINNED = date(2026, 11, 30)  # the date the start dates are written against; never a date of the data
MONTH_NO = {m: i + 1 for i, m in enumerate(("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"))}

# The IT team beyond the two people demo-company's register holds. All in DEP-13 of ENT-1.
# employee, name, title, cost centre, grade, manager, start date as written
IT_STAFF_ROWS = [
    ("EMP-3600", "Isolde Penwarden", "service desk lead", "CC-105", "G4", "EMP-3018", "6 Mar 2019"),
    ("EMP-3601", "Garrick Trenoweth", "service desk analyst", "CC-105", "G2", "EMP-3600", "14 Jun 2022"),
    ("EMP-3602", "Lowenna Bassett", "service desk analyst", "CC-105", "G2", "EMP-3600", "3 Oct 2023"),
    ("EMP-3603", "Hal Kernick", "infrastructure lead", "CC-105", "G5", "EMP-3018", "21 Jan 2016"),
    ("EMP-3604", "Morgelyn Yeo", "infrastructure engineer", "CC-105", "G3", "EMP-3603", "9 Aug 2020"),
    ("EMP-3605", "Treve Polsue", "network engineer", "CC-105", "G3", "EMP-3603", "2 May 2018"),
    ("EMP-3606", "Ennor Cardinham", "cloud engineer", "CC-106", "G3", "EMP-3603", "17 Feb 2022"),
    ("EMP-3607", "Bryher Lugg", "change manager", "CC-105", "G4", "EMP-3018", "11 Nov 2017"),
    ("EMP-3608", "Talan Mennear", "problem manager", "CC-105", "G4", "EMP-3018", "25 Apr 2019"),
    ("EMP-3609", "Nessa Trethewey", "IT asset manager", "CC-105", "G4", "EMP-3018", "8 Jul 2015"),
    ("EMP-3610", "Austol Coad", "identity administrator", "CC-105", "G3", "EMP-3603", "30 Sep 2021"),
    ("EMP-3611", "Elowyn Rodda", "knowledge manager", "CC-105", "G3", "EMP-3600", "12 Jan 2021"),
    ("EMP-3612", "Pasco Hendra", "cloud cost lead", "CC-106", "G4", "EMP-3018", "4 Mar 2020"),
    ("EMP-3613", "Rosenwyn Bolver", "IT compliance lead", "CC-105", "G4", "EMP-3018", "19 Oct 2018"),
    ("EMP-3614", "Ythan Carne", "IT finance manager", "CC-106", "G4", "EMP-3018", "7 Dec 2016"),
    ("EMP-3615", "Ebrel Hoskin", "end-user computing engineer", "CC-105", "G3", "EMP-3603", "22 Aug 2019"),
    ("EMP-3616", "Dowr Penhallow", "major incident manager", "CC-105", "G4", "EMP-3018", "15 May 2017"),
]
IT_STAFF = tuple(row[0] for row in IT_STAFF_ROWS)


def written_to_date(today: date, written: str) -> str:
    """'4 Feb 2019' -> the date as many days before the company date as 4 Feb 2019 is before 30 Nov 2026, as YYYY-MM-DD."""
    day, month, year = written.split()
    back = (PINNED - date(int(year), MONTH_NO[month], int(day))).days
    return (today - timedelta(days=back)).isoformat()


def employee_records(today: date) -> list[dict]:
    rows = list(EMPLOYEE_ROWS) + [(eid, name, title, "ENT-1", "DEP-13", cc, grade, manager, started)
                                  for eid, name, title, cc, grade, manager, started in IT_STAFF_ROWS]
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
