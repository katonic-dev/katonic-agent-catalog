"""CMMS, the changes named staff make: a permit to work is issued, a work order is scheduled, a maintenance request is
accepted or declined. Each is held to the rules DR-1 to DR-3 and DR-9 to DR-11. Registered on the CMMS app by cmms.build.

The gate is the check an agent reads: the job pack worked out for the day chosen, the request review worked out again. An
accepted request raises a work order and one requested permit for each hazard. Nothing here reserves a spare part.
"""

from __future__ import annotations

from typing import Annotated, Any, Literal

from fastapi import Path
from pydantic import BeforeValidator, Field

from ..common import Ctx, ForgivingModel, listing, reg
from ..seed_cmms import PERMIT_KINDS, requested_permit
from ..seed_common import long_date
from ..seed_erp import person_of, who
from .checks import clean_choice, flat, join, plural
from .cmms_requests import MX_READY, request_review_of
from .decisions import (
    NOTHING, Day, DraftVersion, OptionalText, StaffId, WrittenText, applied, changing, clean, once, person_for, record_of,
    refuse, register_rules, saved_draft, signed, still_true,
)

PLANNER = "maintenance planner"
SKILL = "maintenance"  # the skill the technician of a job holds
HAZARDS = tuple(PERMIT_KINDS)
FOR_ACCEPT = ("priority", "planned_day", "failure_code", "hazards", "parts")  # the fields only an accepted request has
FOR_DECLINE = ("reason", "duplicate_of")


def _blank_is_none(value: Any) -> Any:
    return None if isinstance(value, str) and not clean(value) else value


def _whole(value: Any) -> Any:
    """A number, or the words of the review: "priority 2" is 2. True and False are no number."""
    if isinstance(value, bool):
        raise ValueError(f"give a whole number. {NOTHING}")
    if isinstance(value, str):
        text = flat(clean(value))
        return (text.removeprefix("priority").strip() or None) if text else None
    return value


def _hazard(value: Any) -> Any:
    return clean_choice(value, HAZARDS)


Hazard = Annotated[Literal[HAZARDS], BeforeValidator(_hazard)]
Priority = Annotated[int, Field(ge=1, le=3)]
Quantity = Annotated[int, Field(ge=1, le=1000), BeforeValidator(_whole)]


class PermitIssue(ForgivingModel):
    issued_by: StaffId = Field(..., description="The safety manager who issues the permit, by employee id, for example EMP-411.")
    valid_from: Day = Field(..., description="The first day the permit is valid, YYYY-MM-DD, the company date or later.")
    valid_to: Day = Field(..., description="The last day the permit is valid, YYYY-MM-DD. The planned day of the work order "
                                           "lies from valid_from to valid_to, both counted.")


class WorkOrderSchedule(ForgivingModel):
    planned_day: Day = Field(..., description="The day the job is done, YYYY-MM-DD, the company date or later. The job pack is "
                                              "worked out again for this day.")
    technician: StaffId = Field(..., description="Who does the job, by employee id, for example EMP-410. The person holds the "
                                                 "maintenance skill.")
    scheduled_by: StaffId = Field(..., description="The maintenance planner who schedules the job, by employee id, for example "
                                                   "EMP-409.")
    draft_version: DraftVersion = Field(..., description="The version of the saved job pack the planner decides on.")
    repeat_failure_note: OptionalText = Field("", description="What the planner says about a repeat failure. Asked for when "
                                                              "the history shows one, and may be left empty otherwise.")


class PartNeeded(ForgivingModel):
    spare_id: WrittenText = Field(..., description="The spare part's id, for example SPR-5201.")
    quantity: Quantity = Field(..., description="How many the job needs, 1 to 1000.")


class RequestDecision(ForgivingModel):
    decision: Literal["accept", "decline"] = Field(..., description="accept or decline.")
    decided_by: StaffId = Field(..., description="The maintenance planner who decides, by employee id, for example EMP-409.")
    draft_version: DraftVersion = Field(..., description="The version of the saved request review the planner decides on.")
    priority: Annotated[Priority | None, BeforeValidator(_whole)] = Field(
        None, description="To accept: the priority, 1, 2 or 3, the one MX-5 gives.")
    planned_day: Annotated[Day | None, BeforeValidator(_blank_is_none)] = Field(
        None, description="To accept: the day planned for the job, YYYY-MM-DD, the company date or later.")
    failure_code: OptionalText = Field("", description=(
        "To accept: the failure code, from the failure code list, for example BRAKE-WEAR."))
    hazards: list[Hazard] | None = Field(None, max_length=20, description=(
        "To accept: the hazards of the job, each one of: " + ", ".join(HAZARDS) + ". An empty list says there is none. Each "
        "hazard needs a permit."))
    parts: list[PartNeeded] | None = Field(None, max_length=50, description=(
        "To accept: the spare parts the job needs, each once with its quantity. May be left out when it needs none."))
    reason: OptionalText = Field("", description="To decline: the reason, in words.")
    duplicate_of: OptionalText = Field("", description=(
        "To decline as a duplicate: the open work order or request the review names, for example MWO-5104."))


def register(app, ctx: Ctx) -> None:
    from .cmms import NOT_READY_MARKS, job_pack_of  # here, because cmms imports this module

    st = ctx.store
    register_rules(app, ctx, "cmms", "CMMS")

    def not_before_today(day: str, what: str, rule: str) -> None:
        today = ctx.settings.plant_today.isoformat()
        if day < today:
            raise refuse(f"{what} {long_date(day)} is before the company date, {long_date(today)}", rule)

    # ------------------------------------------------------------ permits to work

    @reg(app, "get", "/permits", "list_permits_to_work", "List the permits to work",
         "List the permits to work as held: id, work_order_id, kind (" + ", ".join(PERMIT_KINDS.values()) + "), status "
         "(requested, issued), issued_by, valid_from and valid_to. On a permit requested and not issued, the two days are "
         "the validity asked for, or null. A permit issued in the CMMS gives issued_on as well. Whether a permit holds a "
         "planned day is worked out in the job pack, not here. It reads only.")
    def list_permits_to_work():
        items = list(st.data.get("cmms_permits", {}).values())
        waiting = sum(1 for p in items if p["status"] == "requested")
        return listing(items, sentence=f"{plural(len(items), 'permit')} to work, {waiting} requested and not issued.")

    @reg(app, "post", "/permits/{permit_id}/issue", "issue_permit_to_work", "Issue a requested permit to work (change)",
         "Issue one requested permit to work, in the name of the safety manager: the permit's status becomes issued, with who "
         "issued it, the day and the validity, and the job pack of its work order reads it from then on. The work order is not "
         "scheduled. Refused with 409, and nothing changed, when the person is not held or is not the safety manager (DR-1); "
         "the permit is already issued (DR-2); its work order is not open or has no planned day; the validity ends before it "
         "begins, begins before the company date, or does not hold the planned day of the work order (DR-9; the first and the "
         "last day count). A permit the CMMS does not hold answers 404. A blank name or a day the calendar does not have "
         "answers 422.")
    def issue_permit_to_work(body: PermitIssue, permit_id: str = Path(..., description="The permit's id, for example PTW-5304.")):
        with changing(ctx) as d:
            p = record_of(d["cmms_permits"], permit_id, "permit to work", "CMMS")
            person = person_for(d, body.issued_by, "safety manager")
            if p["status"] != "requested":
                valid = f", valid {long_date(p['valid_from'])} to {long_date(p['valid_to'])}" if p["valid_from"] else ""
                raise refuse(f"{p['id']} is already {p['status']}, by {who(d, p['issued_by'])}{valid}", "DR-2")
            wid = p["work_order_id"]
            w = d["cmms_work_orders"].get(wid)
            if w is None or w["status"] != "open":
                raise refuse(f"{p['id']} is for {wid}, which is {w['status'] if w else 'not held'}, and a permit is issued for "
                             "an open work order", "DR-9")
            first, last, day = body.valid_from, body.valid_to, w["planned_day"]
            if last < first:
                raise refuse(f"The validity ends on {long_date(last)}, before it begins on {long_date(first)}", "DR-9")
            not_before_today(first, "The validity begins too early:", "DR-9")
            if not day:
                raise refuse(f"{wid} has no planned day for the permit to hold", "DR-9")
            if not first <= day <= last:
                raise refuse(f"The validity {long_date(first)} to {long_date(last)} does not hold {long_date(day)}, the "
                             f"planned day of {wid}", "DR-9")
            sign = signed(ctx, person)
            p.update(status="issued", issued_by=sign["by"], issued_on=sign["on"], valid_from=first, valid_to=last)
            return applied("permit_id", p["id"], "permit", p, (
                f"{p['id']} ({p['kind']}) for {wid} is issued by {who(d, person['id'])}, valid {long_date(first)} to "
                f"{long_date(last)}. The work order is not scheduled."))

    # ------------------------------------------------------------ the schedule of a work order

    @reg(app, "post", "/work-orders/{work_order_id}/schedule", "schedule_work_order",
         "Schedule a maintenance work order (change)",
         "Schedule one maintenance work order, in the name of the maintenance planner: its planned day and, under scheduled, "
         "the technician, the note, who scheduled it and the day. The status stays open and no part is reserved. The job pack "
         "is worked out again for the day given. Refused with 409, and nothing changed, when the person is not held or is not "
         "the maintenance planner (DR-1); the order is already scheduled (DR-2); the version is not a saved job pack, or the "
         "rules give another proposal for that day than it holds (DR-3); the order is closed; the day is before the company "
         "date; the technician is not held or lacks the maintenance skill; a part is short, a permit is not issued or does "
         "not hold the day, or the isolation points are not recorded; or the history shows a repeat failure and "
         "repeat_failure_note is empty (DR-10). An order the CMMS does not hold answers 404. A blank name or a day the "
         "calendar does not have answers 422.")
    def schedule_work_order(body: WorkOrderSchedule,
                            work_order_id: str = Path(..., description="The work order's id, for example MWO-5101.")):
        with changing(ctx) as d:
            w = record_of(d["cmms_work_orders"], work_order_id, "maintenance work order", "CMMS")
            wid, day = w["id"], body.planned_day
            planner = person_for(d, body.scheduled_by, PLANNER)
            once(d, w, "scheduled", "a schedule")
            if w["status"] != "open":
                raise refuse(f"{wid} is {w['status']}, and only an open work order is scheduled", "DR-10")
            draft = saved_draft(w, "pack_drafts", body.draft_version, "job pack")
            not_before_today(day, "The planned day", "DR-10")
            technician = person_of(d, body.technician)
            if technician is None:
                raise refuse(f"The ERP holds no person with id {body.technician}, so nobody is named for the job", "DR-10")
            if SKILL not in technician["skills"]:
                raise refuse(f"{who(d, technician['id'])} is {technician['role']} and does not hold the {SKILL} skill", "DR-10")
            pack = job_pack_of(d, {**w, "planned_day": day})
            stops = [r["sentence"].rstrip(".") for r in pack["check_rows"] if r["standing"] in NOT_READY_MARKS]
            if stops:
                raise refuse(f"The job pack of {wid} is not ready for {long_date(day)}. {'. '.join(stops)}", "DR-10")
            still_true(wid, draft, pack["proposal_the_rules_give"], "job pack")
            history = pack["standing_by_row"]["history"]
            if history == "repeat" and not body.repeat_failure_note:
                sentence = next(r["sentence"] for r in pack["check_rows"] if r["item"] == "history")
                raise refuse(f"The history of {wid} shows a repeat failure, and repeat_failure_note is empty. {sentence}", "DR-10")
            w["planned_day"] = day
            w["scheduled"] = signed(ctx, planner, technician=technician["id"], repeat_failure_note=body.repeat_failure_note)
            return applied("work_order_id", wid, "work_order", {k: v for k, v in w.items() if k != "pack_drafts"}, (
                f"{wid} is scheduled for {long_date(day)} and given to {who(d, technician['id'])}. It stays open until the job "
                "is done, and no part is reserved."))

    # ------------------------------------------------------------ the decision on a request

    def accepted(d: dict, r: dict, body: RequestDecision, review: dict) -> tuple[list, list]:
        """The hazards and the parts of the work order to raise, once everything DR-11 asks is there."""
        rid = r["id"]
        if review["proposal_the_rules_give"] != MX_READY:
            why = [x["sentence"].rstrip(".") for x in review["check_rows"]
                   if x["standing"] in ("possible duplicate", "missing", "cannot tell")]
            raise refuse(f"{rid} is not ready to accept. {'. '.join(why)}", "DR-11")
        gives = review["standing_by_row"]["priority"]
        if body.priority is None or f"priority {body.priority}" != gives:
            asked = f"priority {body.priority} is given" if body.priority else "no priority is given"
            raise refuse(f"MX-5 gives {rid} {gives}, and {asked}", "DR-11")
        left_out = [name for name in ("planned_day", "failure_code") if not getattr(body, name)]
        left_out += ["hazards (an empty list says there is none)"] if body.hazards is None else []
        if left_out:
            raise refuse(f"The work order {rid} would raise needs {join(left_out)}", "DR-11")
        not_before_today(body.planned_day, "The planned day", "DR-11")
        code = body.failure_code.upper()
        if code not in d["cmms_failure_codes"]:
            raise refuse(f"{code} is not on the failure code list: {join(d['cmms_failure_codes'])}", "DR-11")
        parts = [{"spare_id": p.spare_id.upper(), "quantity": p.quantity} for p in body.parts or []]
        for n, p in enumerate(parts):
            if p["spare_id"] not in d["cmms_spares"]:
                raise refuse(f"The CMMS holds no spare part with id {p['spare_id']}", "DR-11")
            if p["spare_id"] in [x["spare_id"] for x in parts[:n]]:
                raise refuse(f"{p['spare_id']} is listed twice. Give each spare part once, with its whole quantity", "DR-11")
        return list(dict.fromkeys(body.hazards)), parts

    @reg(app, "post", "/requests/{request_id}/decision", "decide_maintenance_request",
         "Accept or decline a maintenance request (change)",
         "Decide one maintenance request, in the name of the maintenance planner. Accept raises an open work order with the "
         "priority, planned day, failure code, hazards and parts given, and one permit in requested for each hazard; it issues "
         "no permit and schedules nothing. Decline records the reason. The review is worked out again first. Refused with 409, "
         "and nothing changed, when the person is not held or is not the maintenance planner (DR-1); the request is already "
         "decided (DR-2); the version is not a saved review, or the rules give another proposal than it holds (DR-3); or by "
         "DR-11: accept with a possible duplicate open, a detail missing, anything that cannot be told or another priority "
         "than MX-5 gives; accept without planned_day, failure_code or hazards, with a planned day before the company date, a "
         "failure code not on the list, a spare part not held or a part listed twice; decline without a reason, or with a "
         "duplicate_of the review does not name; and a field of the other decision filled in. A request the CMMS does not "
         "hold answers 404. A blank name, a day the calendar does not have or a hazard not on the list answers 422.")
    def decide_maintenance_request(body: RequestDecision,
                                   request_id: str = Path(..., description="The maintenance request's id, for example MNR-5401.")):
        with changing(ctx) as d:
            r = record_of(d["cmms_requests"], request_id, "maintenance request", "CMMS")
            rid = r["id"]
            planner = person_for(d, body.decided_by, PLANNER)
            once(d, r, "decision", "a decision")
            if r["status"] != "new":
                raise refuse(f"{rid} is already {r['status']}", "DR-2")
            draft = saved_draft(r, "review_drafts", body.draft_version, "request review")
            review = request_review_of(d, r)
            still_true(rid, draft, review["proposal_the_rules_give"], "request review")
            stray = [f for f in (FOR_DECLINE if body.decision == "accept" else FOR_ACCEPT) if getattr(body, f)]
            if stray:
                other = "decline" if body.decision == "accept" else "accept"
                raise refuse(f"The decision is {body.decision}, and {join(stray)} belongs to {other}", "DR-11")

            if body.decision == "decline":
                if not body.reason:
                    raise refuse(f"The reason {rid} is declined is not given", "DR-11")
                named = next(x["facts"]["ids"] for x in review["check_rows"] if x["item"] == "duplicates") or []
                other = body.duplicate_of.upper()
                if other and other not in named:
                    raise refuse(f"{other} is not a possible duplicate of {rid}. The review names {join(named)}", "DR-11")
                r["status"] = "declined"
                r["decision"] = signed(ctx, planner, decision="decline", reason=body.reason, duplicate_of=other or None)
                return applied("request_id", rid, "decision", r["decision"], (
                    f"{rid} is declined by {who(d, planner['id'])}{f' as a duplicate of {other}' if other else ''}. No work "
                    "order is raised."))

            hazards, parts = accepted(d, r, body, review)
            wid = st.next_free("cmms_work_order", 5201, d["cmms_work_orders"], lambda n: f"MWO-{n}")
            words = " ".join(r["symptom"].split())
            sign = signed(ctx, planner)
            d["cmms_work_orders"][wid] = {
                "id": wid, "asset_id": r["asset_id"], "title": words.rstrip("."), "failure_code": body.failure_code.upper(),
                "raised_on": sign["on"], "planned_day": body.planned_day, "hazards": hazards, "parts": parts,
                "status": "open", "raised_by": sign["by"], "fault_words": words, "priority": body.priority, "request_id": rid}
            permits = []
            for hazard in hazards:
                pid = st.next_free("cmms_permit", 5311, d["cmms_permits"], lambda n: f"PTW-{n}")
                permits.append(requested_permit(pid, wid, PERMIT_KINDS[hazard]))
                d["cmms_permits"][pid] = permits[-1]
            r["status"] = "accepted"
            r["decision"] = {"decision": "accept", "priority": body.priority, "work_order_id": wid,
                             "permit_ids": [p["id"] for p in permits], **sign}
            named = [f"{p['id']} ({p['kind']})" for p in permits]
            asked = f"Requested for it: {join(named)}" if permits else "No hazard is stated, so no permit is requested"
            return applied("request_id", rid, "decision", r["decision"], (
                f"{rid} is accepted at priority {body.priority} by {who(d, planner['id'])}. Work order {wid} is raised, planned "
                f"for {long_date(body.planned_day)}. {asked}. No permit is issued and the job is not scheduled."),
                work_order=d["cmms_work_orders"][wid], permits=permits)
