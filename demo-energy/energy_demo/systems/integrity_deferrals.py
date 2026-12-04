"""Integrity, part 4: the check of a request to defer safety-critical maintenance against the deferral procedure MDR-1 to
MDR-5 (Maintenance Deferral Request Check).

For a deferral request the system reads the work order it names and checks the risk assessment, the measures in place,
the earlier deferrals of the same task, the length of the deferral and the signatures due before the technical
authority decides. A request for work not on a safety-critical element is named as one the procedure does not cover. It
grants and refuses no deferral.
"""

from __future__ import annotations

from ..common import listing, reg
from ..seed_common import days_between, long_date
from ..seed_integrity_backlog import MAX_DEFERRAL_DAYS, SIGNATURES_DUE
from .shared import Check, join, measure, register_check

SILENT = "for the technical authority, the deferral procedure is silent"
MISSING = "for the technical authority, parts of the request missing"
WEIGH = "for the technical authority, a repeat or long deferral to weigh"
READY = "for the technical authority, a request complete for the decision"
MARKS = ("met", "missing", "repeat deferral", "too long", "signature due", "rules silent")


def build(d: dict, r: dict, today: str) -> dict:
    w = d["in_work_orders"][r["work_order"]]
    task = f"{w['id']} ({w['description']})"
    ms = []
    if not w["safety_critical"]:
        ms.append(measure("work order", "MDR-5", "rules silent", f"{task} is not on a safety-critical element, and the deferral "
                          "procedure covers safety-critical maintenance only: it gives no way to check the request.", w["id"]))
    else:
        if r["risk_assessment"]:
            ms.append(measure("risk assessment", "MDR-1", "met", f"Made under risk assessment {r['risk_assessment']}.",
                              r["risk_assessment"]))
        else:
            ms.append(measure("risk assessment", "MDR-1", "missing", "The request names no risk assessment.", r["id"]))
        if r["measures"]:
            ms.append(measure("measures", "MDR-2", "met", "Measures in place: " + "; ".join(r["measures"]) + ".", r["id"]))
        else:
            ms.append(measure("measures", "MDR-2", "missing", "The request records no measure in place while the work waits.",
                              r["id"]))
        f = w["deferral"]
        if f:
            ms.append(measure("earlier deferrals", "MDR-3", "repeat deferral", f"The task was deferred before under "
                              f"{f['deferral']}, approved on {long_date(f['approved_on'])}, from {long_date(w['due_on'])} to "
                              f"{long_date(f['deferred_to'])}: this request is a repeat deferral.", f["deferral"]))
        else:
            ms.append(measure("earlier deferrals", "MDR-3", "met", "The task has not been deferred before.", w["id"]))
        now = f["deferred_to"] if f else w["due_on"]
        days = days_between(now, r["new_date"])
        said = (f"The task is due now on {long_date(now)}; the request asks for {long_date(r['new_date'])}, {days} days later")
        if days > MAX_DEFERRAL_DAYS:
            ms.append(measure("length", "MDR-4", "too long", f"{said}, more than the {MAX_DEFERRAL_DAYS}-day limit.", r["id"],
                              days=days))
        else:
            exact = f" Exactly {MAX_DEFERRAL_DAYS} days is within the limit." if days == MAX_DEFERRAL_DAYS else ""
            ms.append(measure("length", "MDR-4", "met", f"{said}, within the {MAX_DEFERRAL_DAYS}-day limit.{exact}", r["id"],
                              days=days))
        signed = {s["role"]: s for s in r["signatures"]}
        due = [role for role in SIGNATURES_DUE if role not in signed]
        if due:
            ms.append(measure("signatures", "MDR-5", "signature due", f"Not yet signed by the {join(due)}.", r["id"],
                              due=due))
        else:
            ms.append(measure("signatures", "MDR-5", "met", "Signed by " + "; ".join(
                f"the {s['role']} {s['by']} on {long_date(s['signed_on'])}" for s in r["signatures"]) + ".", r["id"]))
    headline = (f"{r['id']}: a request of {long_date(r['requested_on'])} to defer {task} at {w['installation']} to "
                f"{long_date(r['new_date'])}, because {r['reason']}.")
    return {"headline": headline, "rule_measures": ms}


CHECK = Check(
    name="deferral check", op="deferral_check", records="in_deferral_requests", path="/deferral-requests/{request_id}/check",
    id_param="request_id", id_example="SDR-1801", kind="deferral request", system_words="integrity system", marks=MARKS,
    proposals=((SILENT, ("rules silent",)), (MISSING, ("missing", "signature due")), (WEIGH, ("repeat deferral", "too long"))),
    default=READY, unchanged="No deferral was granted or refused and the work order is unchanged.", build=build,
    case_description=("the risk assessment, the measures in place, the earlier deferrals of the same task, the length of the "
                      "deferral against the date the task is due now, and the signatures due before the technical authority "
                      "decides"),
    who="the technical authority", rules_words="the deferral procedure MDR-1 to MDR-5")


def register(app, ctx) -> None:
    st = ctx.store

    @reg(app, "get", "/deferral-procedure", "get_deferral_procedure", "Get the deferral procedure MDR-1 to MDR-5",
         "Read the deferral procedure MDR-1 to MDR-5 for safety-critical maintenance, each step with its id, title and words. "
         "It judges no request: the check read of a deferral request does that.")
    def get_deferral_procedure():
        return listing(list(st.data["in_deferral_procedure"].values()), sentence="The deferral procedure is MDR-1 to MDR-5.")

    register_check(app, st, CHECK, lambda: st.settings.energy_today.isoformat())
