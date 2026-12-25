"""The operations system's starting data: the people with their competences, the permits to work with their isolations and
gas tests, the control of work rules CW-1 to CW-6, the changes with their reviews and approvals, the management of
change procedure MC-1 to MC-6, and the decision rules with who holds each authority (seed_decisions).

Every date and time is built from the company date. The right answers in scenarios/operations.md are written for
2026-11-30.
"""

from __future__ import annotations

import copy
from datetime import date

from . import seed_decisions, seed_operations_overrides, seed_operations_shifts
from .seed_common import at, d_ago, d_ahead

INSTALLATION = "Tolland Alpha"

CONTROL_OF_WORK_RULES = [
    ("CW-1", "Isolations", "Every isolation point the permit lists is applied and verified on its isolation certificate before "
                           "the permit is authorised."),
    ("CW-2", "Gas test", "Hot work and confined space entry need a gas test taken no more than 2 hours before the permit starts, "
                         "with flammable gas below 10% of the lower explosive limit, oxygen from 19.5% to 23.5% and hydrogen "
                         "sulphide below 5 ppm. A test taken exactly 2 hours before the start is in time. Cold work needs no "
                         "gas test. The rules set no gas test for any other permit type."),
    ("CW-3", "Competence", "The performing authority holds the performing authority competence, and the gas tester the gas "
                           "tester competence, each in date on the day the permit starts. A competence is in date on its "
                           "expiry date."),
    ("CW-4", "Conflicting work", "No other permit that is requested or live is on the same equipment in a window that overlaps "
                                 "the permit's window."),
    ("CW-5", "Task risk assessment", "A task risk assessment is attached to the permit."),
    ("CW-6", "Validity", "A permit runs for no more than 12 hours, one shift. Exactly 12 hours is within the rule."),
]

CHANGE_PROCEDURE = [
    ("MC-1", "Risk class", "Every change is given a risk class, low, medium or high, before it is reviewed. The reviews and "
                           "approvals a change needs follow from its class."),
    ("MC-2", "Reviews", "A low risk change is reviewed by the discipline engineer; a medium risk change also by process safety; "
                        "a high risk change also by a hazard and operability study (HAZOP)."),
    ("MC-3", "Approvals", "A low risk change is approved by the area supervisor; a medium risk change by the asset manager; a "
                          "high risk change by the asset manager and the technical authority."),
    ("MC-4", "Temporary change", "A temporary change ends no more than 90 days after it starts. Exactly 90 days is within the "
                                 "rule. A permanent change has no end date."),
    ("MC-5", "Documents to update", "The change lists the drawings and procedures it updates."),
    ("MC-6", "Pre-start-up review", "A change is put into use only after a pre-start-up review is recorded. Before it is put "
                                    "into use the rule does not apply."),
]
REVIEWS_BY_CLASS = {"low": ["discipline engineer"], "medium": ["discipline engineer", "process safety"],
                    "high": ["discipline engineer", "process safety", "HAZOP"]}
APPROVALS_BY_CLASS = {"low": ["area supervisor"], "medium": ["asset manager"], "high": ["asset manager", "technical authority"]}


def people(today: date) -> dict:
    def person(pid, name, role, *competences):
        return {"id": pid, "name": name, "role": role, "installation": INSTALLATION,
                "competences": [{"competence": c, "expires_on": e} for c, e in competences]}

    return {p["id"]: p for p in [
        person("PER-3001", "Aled Morrow", "mechanical technician", ("performing authority", d_ahead(today, 400))),
        person("PER-3002", "Ines Callard", "production supervisor", ("area authority", d_ahead(today, 300)),
               ("performing authority", d_ahead(today, 300))),
        person("PER-3003", "Tomas Reddle", "instrument technician", ("performing authority", d_ahead(today, 2))),
        person("PER-3004", "Brid Hanlow", "safety technician", ("gas tester", d_ahead(today, 1))),
        person("PER-3005", "Kaito Fenn", "electrical technician", ("performing authority", d_ahead(today, 220)),
               ("gas tester", d_ahead(today, 150))),
        person("PER-3006", "Marit Osgood", "operations technician", ("gas tester", d_ago(today, 4)),
               ("performing authority", d_ahead(today, 180))),
        person("PER-3007", "Dov Prentiss", "diving supervisor", ("performing authority", d_ahead(today, 365))),
        person("PER-3008", "Sela Varga", "process safety engineer"),
        person("PER-3009", "Rhun Coyle", "asset manager"),
        person("PER-3010", "Petra Lomax", "technical authority"),
        person("PER-3011", "Gwil Arnot", "discipline engineer"),
    ]}


def _isolation(point, what, certificate, verified_by=None, verified_at=None):
    return {"point": point, "description": what, "certificate": certificate, "applied": True,
            "verified_by": verified_by, "verified_at": verified_at}


def permits(today: date) -> dict:
    def permit(pid, ptype, asset, area, what, pa, start, end, *, tester=None, isolations=(), tests=(), tra=None,
               status="requested"):
        return {"id": pid, "permit_type": ptype, "installation": INSTALLATION, "asset_id": asset, "area": area,
                "description": what, "performing_authority": pa, "gas_tester": tester, "start_at": start, "end_at": end,
                "isolations": list(isolations), "gas_tests": list(tests), "task_risk_assessment": tra, "status": status,
                "requested_at": at(today, 0, "08:10")}

    def gas(when, by, lel, o2, h2s):
        return {"taken_at": when, "by": by, "lel_percent": lel, "oxygen_percent": o2, "h2s_ppm": h2s}

    return {p["id"]: p for p in [
        permit("PTW-4101", "hot work", "AST-2203", "production deck, pipe rack PR-2",
               "Weld a new pipe support on the production header pipe rack", "PER-3001",
               at(today, -1, "07:00"), at(today, -1, "19:00"), tester="PER-3004",
               isolations=[_isolation("IP-1", "production header block valve HV-201 closed and locked", "ISC-4301", "PER-3002",
                                      at(today, -1, "05:40")),
                           _isolation("IP-2", "header drained and vented to the flare", "ISC-4301", "PER-3002",
                                      at(today, -1, "05:45"))],
               tests=[gas(at(today, -1, "05:00"), "PER-3004", 0, 20.9, 0)], tra="TRA-4101"),
        permit("PTW-4102", "cold work", "AST-2205", "export pump room", "Replace the discharge check valve of export pump P-201",
               "PER-3005", at(today, -2, "08:00"), at(today, -2, "16:00"),
               isolations=[_isolation("IP-1", "pump motor isolated at the switchboard", "ISC-4302", "PER-3002",
                                      at(today, 0, "09:00")),
                           _isolation("IP-2", "suction valve closed and locked", "ISC-4302", "PER-3002", at(today, 0, "09:05")),
                           _isolation("IP-3", "discharge valve closed and locked", "ISC-4302")],
               tra="TRA-4102"),
        permit("PTW-4103", "confined space entry", "AST-2207", "first-stage separator V-110",
               "Enter separator V-110 to inspect the inlet baffle", "PER-3006", at(today, -1, "09:00"),
               at(today, -1, "15:00"), tester="PER-3006",
               isolations=[_isolation("IP-1", "separator inlet and outlet spaded", "ISC-4303", "PER-3002",
                                      at(today, 0, "16:00"))],
               tests=[gas(at(today, -1, "08:15"), "PER-3006", 0, 20.8, 7)], tra="TRA-4103"),
        permit("PTW-4104", "hot work", "AST-2203", "production deck, pipe rack PR-2",
               "Grind and paint the corroded pipe rack steel", "PER-3001", at(today, -3, "08:00"), at(today, -3, "14:00"),
               tester="PER-3005", tests=[gas(at(today, -3, "07:10"), "PER-3005", 0, 20.9, 0)], tra="TRA-4104"),
        permit("PTW-4110", "cold work", "AST-2203", "production deck, pipe rack PR-2",
               "Replace the cable tray brackets on the pipe rack", "PER-3003", at(today, -3, "06:00"), at(today, -3, "18:00"),
               tra="TRA-4110", status="live"),
        permit("PTW-4105", "cold work", "AST-2205", "export pump room", "Change the lubricating oil of export pump P-202",
               "PER-3002", at(today, -5, "06:00"), at(today, -5, "20:00")),
        permit("PTW-4106", "diving support", "AST-2206", "subsea manifold SM-1",
               "Support a diving team inspecting the subsea manifold clamps", "PER-3007", at(today, -4, "07:00"),
               at(today, -4, "17:00"), tra="TRA-4106"),
    ]}


def changes(today: date) -> dict:
    def change(cid, title, ctype, risk, asset, owner, start, end, *, status="in review", reviews=(), approvals=(), docs=(),
               pssr=None, raised=20):
        return {"id": cid, "title": title, "change_type": ctype, "risk_class": risk, "asset_id": asset, "owner": owner,
                "starts_on": start, "ends_on": end, "status": status, "raised_on": d_ago(today, raised),
                "reviews": [{"review": r, "by": b, "on": o} for r, b, o in reviews],
                "approvals": [{"approval": a, "by": b, "on": o} for a, b, o in approvals],
                "documents_to_update": list(docs), "pre_start_up_review": pssr}

    return {c["id"]: c for c in [
        change("MOC-3101", "Temporary clamp on the corroded section of the production header", "temporary", "medium",
               "AST-2203", "PER-3011", d_ahead(today, 5), d_ahead(today, 95),
               reviews=[("discipline engineer", "PER-3011", d_ago(today, 6)), ("process safety", "PER-3008", d_ago(today, 4))],
               approvals=[("asset manager", "PER-3009", d_ago(today, 2))],
               docs=["P&ID 22-PR-0002 marked up", "inspection procedure IN-14"]),
        change("MOC-3102", "New chemical injection point on well TA-07", "permanent", "high", "AST-2202", "PER-3011",
               d_ahead(today, 40), None,
               reviews=[("discipline engineer", "PER-3011", d_ago(today, 9)), ("process safety", "PER-3008", d_ago(today, 7))],
               approvals=[("asset manager", "PER-3009", d_ago(today, 3))],
               docs=["P&ID 22-WL-0007", "chemical injection procedure CI-3"]),
        change("MOC-3103", "Temporary bypass of the low-level trip on the closed drain drum", "temporary", "low", "AST-2207",
               "PER-3002", d_ago(today, 9), d_ahead(today, 111),
               reviews=[("discipline engineer", "PER-3011", d_ago(today, 12))],
               approvals=[("area supervisor", "PER-3002", d_ago(today, 11))],
               docs=["cause and effect chart CE-07"]),
        change("MOC-3104", "Replace the export pump seal type", "permanent", "medium", "AST-2205", "PER-3005",
               d_ago(today, 14), None, status="in use",
               reviews=[("discipline engineer", "PER-3011", d_ago(today, 30)), ("process safety", "PER-3008", d_ago(today, 28))],
               approvals=[("asset manager", "PER-3009", d_ago(today, 25))],
               docs=["pump datasheet DS-P201", "maintenance routine MR-55"], raised=35),
        change("MOC-3105", "Change the flare tip purge gas rate", "permanent", None, "AST-2207", "PER-3008",
               d_ahead(today, 20), None, docs=["flare operating procedure FL-2"]),
        change("MOC-3107", "Add a second inspection port to separator V-110", "permanent", "medium", "AST-2207", "PER-3011",
               d_ahead(today, 60), None, status="approved",
               reviews=[("discipline engineer", "PER-3011", d_ago(today, 40)), ("process safety", "PER-3008", d_ago(today, 38))],
               approvals=[("asset manager", "PER-3009", d_ago(today, 35))],
               docs=["vessel drawing VD-110"], raised=45),
    ]}


def build_operations(today: date) -> dict:
    return {
        "op_people": people(today),
        "op_permits": {**permits(today), **seed_operations_shifts.live_permits(today)},
        "op_control_of_work_rules": {rid: {"id": rid, "title": t, "text": x} for rid, t, x in CONTROL_OF_WORK_RULES},
        "op_changes": changes(today),
        "op_change_procedure": {rid: {"id": rid, "title": t, "text": x} for rid, t, x in CHANGE_PROCEDURE},
        **seed_decisions.build(people(today)),
        **seed_operations_overrides.build(today),
        **seed_operations_shifts.build(today),
    }


def counts(d: dict) -> dict:
    return {"permits to work": len(d.get("op_permits", {})), "changes": len(d.get("op_changes", {}))}


# ---------------------------------------------------------------- arrivals

def _arrive(store, kind_set, template_id, prefix, start, n, fields):
    records = store.data["op_" + kind_set]
    new_id = store.next_free(prefix, start, records, lambda k: f"{prefix}-{k}")
    record = copy.deepcopy(build_operations(store.settings.energy_today)["op_" + kind_set][template_id])
    record.update(id=new_id, **fields)
    record.pop(kind_set[:-1] + "_drafts", None)
    records[new_id] = record
    return new_id, record


def permit_requested(store, n: int):
    """A permit to work is requested. Two templates in turn: the hot work of PTW-4101 (ready for review) and the cold work of
    PTW-4102 with one isolation point not verified. The work is on the first day, from a week on, that no other permit is on
    the same equipment."""
    template = ("PTW-4101", "PTW-4102")[n % 2]
    new_id, r = _arrive(store, "permits", template, "PTW", 4170, n, {})
    requested_at = r["requested_at"]
    others = [p for p in store.data["op_permits"].values() if p["id"] != new_id and p["asset_id"] == r["asset_id"]]
    _later(r, 7)
    while any(p["start_at"] < r["end_at"] and r["start_at"] < p["end_at"] for p in others):
        _later(r, 1)
    r["requested_at"] = requested_at
    if r.get("gas_tester"):  # a gas tester whose competence is in date on that day
        r["gas_tester"] = "PER-3005"
        for t in r["gas_tests"]:
            t["by"] = "PER-3005"
    return new_id, (f"A permit to work was requested: {new_id}, {r['permit_type']} on {r['asset_id']}, {r['description'].lower()}. "
                    f"Review permit to work {new_id}.")


def change_raised(store, n: int):
    """A change is raised. Two templates in turn: the medium risk clamp of MOC-3101 and the high risk injection point of
    MOC-3102. It is raised on the company date, so no review and no approval is recorded on it yet."""
    template = ("MOC-3101", "MOC-3102")[n % 2]
    new_id, r = _arrive(store, "changes", template, "MOC", 3170, n,
                        {"raised_on": d_ago(store.settings.energy_today, 0), "reviews": [], "approvals": []})
    return new_id, f"A change was raised: {new_id}, {r['title'].lower()}. Review change {new_id}."


def _later(value, days: int):
    """Move every date and time of a record on by a number of days."""
    from datetime import datetime, timedelta
    if isinstance(value, dict):
        for k, v in value.items():
            if isinstance(v, str) and len(v) == 16 and v[10:11] == "T":
                value[k] = (datetime.fromisoformat(v) + timedelta(days=days)).isoformat(timespec="minutes")
            else:
                _later(v, days)
    elif isinstance(value, list):
        for v in value:
            _later(v, days)


EVENTS = {"permit-requested": permit_requested, "change-raised": change_raised}
