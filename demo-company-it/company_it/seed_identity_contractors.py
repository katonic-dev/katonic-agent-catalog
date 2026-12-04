"""Seed of the contractor part of the identity system: the contractor rules IT-CT-1 to IT-CT-4, the weekly contractor scans
CXS-6701 to CXS-6705, one for each department that sponsors contractors, and the contractor accounts they find.

A contractor scan is what the identity system runs each week for one department: every enabled contractor account the
department sponsors, with its sponsor, its end date and any extension the sponsor asked for. Contractors are not in the
register; their sponsors are. The rules are ITP-10 of the IT policy.
"""

from __future__ import annotations

from datetime import date

from .seed_common import add_working_days, at, d_ago, working_day_back

RULES = [
    ("IT-CT-1", "A sponsor", "A contractor's account has a sponsor, who is an employee. (ITP-10)"),
    ("IT-CT-2", "At most 6 months", "An account's end date is at most 6 months after the day it is set, and an extension is "
     "again at most 6 months. (ITP-10)"),
    ("IT-CT-3", "Asking the sponsor", "The sponsor is asked 10 working days before the end date whether to extend it. "
     "(ITP-10)"),
    ("IT-CT-4", "Disabled on the end date", "The account is disabled on its end date unless the sponsor extended it before "
     "then. (ITP-10)"),
]
MONTHS = 6
ASK_WORKING_DAYS = 10

# scan, department
SCANS = [("CXS-6701", "DEP-19"), ("CXS-6702", "DEP-13"), ("CXS-6703", "DEP-24"), ("CXS-6704", "DEP-17"),
         ("CXS-6705", "DEP-20")]

# account, name, work, department, sponsor, set days ago, end date (("wd", n) n working days after the company date,
# ("back", n) n working days before it, ("days", n) n days after it), extension (asked working days before the company
# date, or ("after end", 1) one day after the end date; months asked) or None
CONTRACTORS = [
    ("CNA-421", "Jago Pellowe", "a driver through an agency", "DEP-19", "EMP-3036", 170, ("wd", 3), None),
    ("CNA-422", "Tressa Kemp", "a driver through an agency", "DEP-19", "EMP-3036", 178, ("back", 1), None),
    ("CNA-423", "Bran Nancarrow", "a driver through an agency", "DEP-19", "EMP-3036", 60, ("days", 120), None),
    ("CNA-431", "Hedra Polkinghorne", "a network contractor for the new sites", "DEP-13", "EMP-3603", 175, ("wd", 4),
     (8, 6)),
    ("CNA-432", "Kitto Rowse", "a cloud contractor for the migration", "DEP-13", "EMP-3603", 165, ("wd", 9), (3, 7)),
    ("CNA-441", "Meraud Tangye", "a planning contractor for the winter rota", "DEP-24", "EMP-3101", 50, ("days", 90), None),
    ("CNA-442", "Perran Hendy", "a planning contractor for the service contracts", "DEP-24", "EMP-3054", 40,
     ("days", 110), None),
    ("CNA-451", "Ysolt Couch", "a controls engineer for the press line", "DEP-17", "EMP-3030", 180, ("back", 3),
     (("after end", 1), 3)),
    ("CNA-452", "Gwithian Varcoe", "a maintenance contractor for the boiler house", "DEP-17", "EMP-3030", 150, ("wd", 10),
     None),
    ("CNA-461", "Senan Carveth", "an events contractor for the trade shows", "DEP-20", "EMP-3350", 30, ("days", 140), None),
    ("CNA-462", "Lamorna Treloar", "a pricing contractor for the deal desk", "DEP-20", "EMP-3356", 75, ("days", 95), None),
]


def add_months(day: str, months: int) -> str:
    """The same day of the month, months later; the last day of that month where it is shorter."""
    y, m, d = int(day[:4]), int(day[5:7]), int(day[8:10])
    m += months
    while m > 12:
        y, m = y + 1, m - 12
    last = [31, 29 if (y % 4 == 0 and y % 100 != 0) or y % 400 == 0 else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][m - 1]
    return date(y, m, min(d, last)).isoformat()


def end_of(today: date, end: tuple) -> str:
    kind, n = end
    if kind == "wd":
        return add_working_days(today.isoformat(), n)
    if kind == "back":
        return working_day_back(today, n)
    return d_ago(today, -n)


def build(today: date) -> dict:
    accounts = {}
    for cid, name, work, dep, sponsor, set_ago, end, extension in CONTRACTORS:
        first, user = name.lower().split()
        ends_on = end_of(today, end)
        accounts[cid] = {"id": cid, "employee_id": None, "name": f"{name} (contractor)", "user_name": f"c.{first}.{user}",
                         "kind": "contractor", "status": "enabled", "created_on": d_ago(today, set_ago),
                         "last_sign_in": at(today, 1 if end[0] != "back" else end[1], "08:05"),
                         "password_last_set": d_ago(today, min(set_ago, 45)), "sign_in_methods": ["authenticator app"],
                         "locked": False, "sponsor_id": sponsor, "department_id": dep, "end_date_set_on": d_ago(today, set_ago),
                         "ends_on": ends_on, "extension": None, "note": f"{name[0].upper()}{name[1:]}, {work}."}
        if extension:
            asked, months = extension
            asked_on = (d_ago(date.fromisoformat(ends_on), -1) if isinstance(asked, tuple)
                        else working_day_back(today, asked))
            accounts[cid]["extension"] = {"asked_by": sponsor, "asked_on": asked_on, "from": ends_on,
                                          "to": add_months(ends_on, months)}
    scans = {sid: {"id": sid, "department_id": dep, "scanned_at": at(today, 0, "06:00"),
                   "status": "awaiting the identity administrator"} for sid, dep in SCANS}
    return {
        "id_contractor_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "id_accounts_contractors": accounts,
        "id_contractor_scans": scans,
    }


def counts(d: dict) -> dict:
    return {"contractor scans": len(d.get("id_contractor_scans", {}))}


def _arrive(store, n: int):
    """A new contractor scan: the weekly scan of a department run again."""
    deps = ["DEP-19", "DEP-17", "DEP-20"]
    sid = f"CXS-{6901 + n}"
    store.data["id_contractor_scans"][sid] = {"id": sid, "department_id": deps[n % len(deps)],
                                              "scanned_at": at(store.settings.company_today, 0, f"06:{(5 + n * 7) % 60:02d}"),
                                              "status": "awaiting the identity administrator"}
    return sid, f"A contractor scan, {sid}, finished for {deps[n % len(deps)]}. It awaits the identity administrator."


EVENTS = {"contractor-scan": _arrive}
