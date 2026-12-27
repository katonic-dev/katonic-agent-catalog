"""Integrity, part 4: the check of a request to defer safety-critical maintenance against the deferral procedure MDR-1 to
MDR-5 (Maintenance Deferral Request Check), and the technical authority's decision on it.

For a deferral request the system reads the work order it names and checks the risk assessment, the measures in place,
the earlier deferrals of the same task, the length of the deferral and the signatures due before the technical
authority decides. A request for work not on a safety-critical element is named as one the procedure does not cover. The
check grants and refuses nothing.

decide_deferral_request grants or refuses. A grant puts a deferral on the work order. A work order keeps every deferral it
had: deferral is the latest, earlier_deferrals the ones before it, so a backlog report of an earlier week still finds the
deferral that stood then. A decided request keeps the deferral that stood before its own decision, so its check reads the
same after it.
"""

from __future__ import annotations

from typing import Literal

from fastapi import Path
from pydantic import Field

from ..common import ForgivingModel, listing, reg
from ..seed_common import days_between, long_date
from ..seed_integrity_backlog import MAX_DEFERRAL_DAYS, SIGNATURES_DUE
from .decisions import (Day, OptionalText, PersonId, Whole, applied, held_or_404, holder_for, once, refusal, refuse_open_rows,
                        saved_draft, signed, still_true)
from .shared import Check, join, measure, register_check, who

SILENT = "for the technical authority, the deferral procedure is silent"
MISSING = "for the technical authority, parts of the request missing"
WEIGH = "for the technical authority, a repeat or long deferral to weigh"
READY = "for the technical authority, a request complete for the decision"
MARKS = ("met", "missing", "repeat deferral", "too long", "signature due", "rules silent")
NOTHING = "Nothing was decided."


def deferrals_of(w: dict) -> list[dict]:
    """Every deferral of a work order, oldest first."""
    return w.get("earlier_deferrals", []) + ([w["deferral"]] if w["deferral"] else [])


def deferral_before(w: dict, r: dict) -> dict | None:
    """The deferral a request is measured against: the work order's latest, or, once the request is decided, the one that
    stood before the decision."""
    if r.get("decision"):
        return next((f for f in deferrals_of(w) if f["deferral"] == r["decision"]["deferral_before"]), None)
    return w["deferral"]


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
        f = deferral_before(w, r)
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
    if r.get("decision"):
        x = r["decision"]
        what = f"granted to {long_date(x['granted_to'])} under {x['deferral']}" if x["decision"] == "granted" else "refused"
        headline += f" It was {what} by {who(d, x['by'])} on {long_date(x['on'])}."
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


class DeferralDecisionBody(ForgivingModel):
    decision: Literal["grant", "refuse"] = Field(..., description="grant or refuse.")
    decided_by: PersonId = Field(..., description="The id of the person who decides, for example PER-3010.")
    draft_version: Whole = Field(..., ge=1, description="The version of the saved deferral check the decision rests on.")
    granted_to: Day | None = Field(None, description="The day the work is deferred to, YYYY-MM-DD. Needed to grant; not used "
                                                     "when the request is refused.")
    grounds: OptionalText = Field(None, description="Why the task is deferred again. Needed to grant a repeat deferral; kept "
                                                    "with any other decision when it is given.")
    reason: OptionalText = Field(None, description="Why the request is refused. Needed to refuse; kept with a grant when it is "
                                                   "given.")


def grant_stands(w: dict, r: dict, measures: list[dict], body: DeferralDecisionBody, today: str) -> None:
    """Hold a grant to the procedure and to AR-10. The length is judged on the day granted, not on the day asked for."""
    refuse_open_rows(r["id"], measures, ("met", "repeat deferral", "too long"), NOTHING, also="AR-10")
    f, to = w["deferral"], body.granted_to
    if to is None:
        raise refusal("A grant names the day the work is deferred to, and none is given.", "AR-10", NOTHING)
    if to > r["new_date"]:
        raise refusal(f"{r['id']} asks for {long_date(r['new_date'])}, and {long_date(to)} is later than it asks.", "AR-10", NOTHING)
    due = f["deferred_to"] if f else w["due_on"]
    if to <= due or to < today:
        raise refusal(f"{w['id']} is due now on {long_date(due)}. A deferral runs to a day after that and not before the company "
                      f"date, {long_date(today)}, and {long_date(to)} is not such a day.", "AR-10", NOTHING)
    days = days_between(due, to)
    if days > MAX_DEFERRAL_DAYS:
        raise refusal(f"{w['id']} is due now on {long_date(due)}, and {long_date(to)} is {days} days later, more than the "
                      f"{MAX_DEFERRAL_DAYS}-day limit.", ("MDR-4", "AR-10"), NOTHING)
    if f and not body.grounds:
        raise refusal(f"{w['id']} was deferred before under {f['deferral']}. A repeat deferral is granted with written grounds, and "
                      "none are given.", ("MDR-3", "AR-10"), NOTHING)


def register(app, ctx) -> None:
    st = ctx.store

    def today() -> str:
        return st.settings.energy_today.isoformat()

    @reg(app, "get", "/deferral-procedure", "get_deferral_procedure", "Get the deferral procedure MDR-1 to MDR-5",
         "Read the deferral procedure MDR-1 to MDR-5 for safety-critical maintenance, each step with its id, title and words. "
         "It judges no request: the check read of a deferral request does that.")
    def get_deferral_procedure():
        return listing(list(st.data["in_deferral_procedure"].values()), sentence="The deferral procedure is MDR-1 to MDR-5.")

    register_check(app, st, CHECK, today)

    @reg(app, "post", "/deferral-requests/{request_id}/decision", "decide_deferral_request",
         "Grant or refuse a maintenance deferral (change)",
         "Grant or refuse a request to defer safety-critical maintenance, in the name of the technical authority, on a saved "
         "deferral check. A grant puts a deferral (SDF-) on the work order to the day granted, which may be earlier than the "
         "request asks; the deferral it replaces is kept with the work order. The work order stays open. A refusal records its "
         "reason and leaves the work order as it was. Refused with 409, and nothing decided, when the request is already "
         "decided; when the person is not held or is not the technical authority; when no check is saved with that version, or "
         "its proposal is not the one the rules give; when the work is not on a safety-critical element, for a grant and for a "
         "refusal alike; when a refusal gives no reason; and, for a grant, when the request has no risk assessment, no measure "
         "or a signature due, no day is given, the day is later than the request asks, is not after the day the task is due "
         "now, is before the company date or is more than 90 days after the day the task is due now, or a task deferred before "
         "is given no grounds. A blank name, a decision that is not grant or refuse, or a day the calendar does not have "
         "answers 422. An id the system does not hold answers 404.")
    def decide_deferral_request(body: DeferralDecisionBody,
                                request_id: str = Path(..., description="The request's id, for example SDR-1801.")):
        with st.lock:
            d = st.data
            r = held_or_404(d, "in_deferral_requests", request_id, "deferral request", "integrity system")
            w = d["in_work_orders"][r["work_order"]]
            once(d, r, "decision", NOTHING)
            holder_for(d, body.decided_by, "technical authority", NOTHING)
            draft = saved_draft(r, CHECK, body.draft_version, NOTHING)
            measures = still_true(d, CHECK, r, draft, today(), NOTHING)
            if not w["safety_critical"]:
                refuse_open_rows(r["id"], measures, ("met",), NOTHING)
            before = w["deferral"]["deferral"] if w["deferral"] else None
            kept = {k: v for k, v in (("grounds", body.grounds), ("reason", body.reason)) if v}
            if body.decision == "refuse":
                if not body.reason:
                    raise refusal("A request is refused with a reason, and none is given.", "AR-10", NOTHING)
                r["decision"] = signed("refused", body.decided_by, today(), draft_version=draft["version"], deferral_before=before,
                                       **kept)
                said = f"{r['id']} is refused by {who(d, body.decided_by)}. {w['id']} is unchanged."
            else:
                grant_stands(w, r, measures, body, today())
                taken = {f["deferral"] for x in d["in_work_orders"].values() for f in deferrals_of(x)}
                new_id = st.next_free("SDF", 1870, taken, lambda n: f"SDF-{n}")
                if w["deferral"]:
                    w["earlier_deferrals"] = deferrals_of(w)
                w["deferral"] = {"deferral": new_id, "approved_by": body.decided_by, "approved_on": today(),
                                 "deferred_to": body.granted_to, "request": r["id"]}
                r["decision"] = signed("granted", body.decided_by, today(), draft_version=draft["version"], deferral=new_id,
                                       granted_to=body.granted_to, deferral_before=before, **kept)
                said = (f"{r['id']} is granted by {who(d, body.decided_by)}: {w['id']} is deferred to {long_date(body.granted_to)} "
                        f"under {new_id}. The work order stays open.")
            st.save()
            return applied("request_id", r["id"], "deferral_request", r, said)
