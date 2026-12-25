"""Operations, part 3: the review of a change against the management of change procedure MC-1 to MC-6 (Management of Change
Review), and the two changes a named person makes to it: recording a step, and approving or rejecting it.

For a change the system works out the reviews and the approvals its risk class needs and which are recorded, how long a
temporary change runs, whether the documents to update are listed, and whether a change put into use has its pre-start-up
review. The check approves nothing. record_change_step adds one review or approval and decides nothing; decide_change
approves or rejects, and is held to the check's own rows. Nothing here puts a change into use.
"""

from __future__ import annotations

from typing import Literal

from fastapi import Path
from pydantic import Field

from ..common import ForgivingModel, reg
from ..seed_common import days_between, long_date
from ..seed_operations import APPROVALS_BY_CLASS, REVIEWS_BY_CLASS
from .decisions import (OptionalText, PersonId, Whole, applied, held_or_404, holder_for, once, refusal, refuse_open_rows, saved_draft,
                        signed, still_true)
from .shared import Check, join, measure, proposal_of, register_check, who

SILENT = "for the change authority, the procedure is silent"
MISSING = "for the change authority, items missing before decision"
READY = "for the change authority, ready for decision"
MARKS = ("met", "complete", "missing", "not met", "does not apply", "rules silent")

NOT_RECORDED = "Nothing was recorded."
NOT_DECIDED = "Nothing was decided."
START_UP = "pre-start-up review"
# each step: the list of the change it is kept in, the word it is kept under, and the authority that signs it
STEPS = {
    "discipline engineer": ("reviews", "review", "discipline engineer"),
    "process safety": ("reviews", "review", "process safety engineer"),
    "HAZOP": ("reviews", "review", "process safety engineer"),
    "area supervisor": ("approvals", "approval", "area supervisor"),
    "asset manager": ("approvals", "approval", "asset manager"),
    "technical authority": ("approvals", "approval", "technical authority"),
    START_UP: ("pre_start_up_review", None, "area supervisor"),
}
WITH_REFERENCE = ("HAZOP", START_UP)
APPROVERS = tuple(dict.fromkeys(a for needed in APPROVALS_BY_CLASS.values() for a in needed))


def build(d: dict, r: dict, today: str) -> dict:
    cid, ms, risk = r["id"], [], r.get("risk_class")
    # MC-1 risk class
    if risk:
        ms.append(measure("Risk class", "MC-1", "met", f"The change is given the risk class {risk}.", cid))
    else:
        ms.append(measure("Risk class", "MC-1", "rules silent", "No risk class is recorded. The reviews and approvals follow "
                          "from the class, so which ones the change needs cannot be told.", cid))
    # MC-2 reviews and MC-3 approvals
    for rule, kind, needed_by, held_key, field in (("MC-2", "review", REVIEWS_BY_CLASS, "review", "reviews"),
                                                   ("MC-3", "approval", APPROVALS_BY_CLASS, "approval", "approvals")):
        if not risk:
            ms.append(measure(f"{kind.capitalize()}s", rule, "rules silent", f"With no risk class, the {kind}s the change needs "
                              "cannot be told from the procedure.", cid))
            continue
        held = {x[held_key]: x for x in r.get(field) or []}
        for need in needed_by[risk]:
            if need in held:
                x = held[need]
                ms.append(measure(f"{kind.capitalize()} by {need}", rule, "complete", f"A {risk} risk change needs the {kind} "
                                  f"by {need}: recorded by {who(d, x['by'])} on {long_date(x['on'])}.", x["by"]))
            else:
                ms.append(measure(f"{kind.capitalize()} by {need}", rule, "missing", f"A {risk} risk change needs the {kind} by "
                                  f"{need}: none is recorded.", cid))
    # MC-4 temporary change
    if r["change_type"] == "temporary":
        n = days_between(r["starts_on"], r["ends_on"])
        span = f"A temporary change from {long_date(r['starts_on'])} to {long_date(r['ends_on'])}: {n} days"
        if n <= 90:
            exact = "; exactly 90 days is within the rule" if n == 90 else ""
            ms.append(measure("Temporary change", "MC-4", "met", f"{span}, no more than 90 days{exact}.", cid, days=n))
        else:
            ms.append(measure("Temporary change", "MC-4", "not met", f"{span}, more than 90 days.", cid, days=n))
    else:
        ms.append(measure("Temporary change", "MC-4", "does not apply", "A permanent change has no end date.", cid))
    # MC-5 documents
    docs = r.get("documents_to_update") or []
    if docs:
        ms.append(measure("Documents to update", "MC-5", "met", f"Listed: {join(docs)}.", cid, documents=docs))
    else:
        ms.append(measure("Documents to update", "MC-5", "missing", "No drawing or procedure to update is listed.", cid))
    # MC-6 pre-start-up review
    if r["status"] != "in use":
        ms.append(measure("Pre-start-up review", "MC-6", "does not apply", f"The change is {r['status']}, "
                          f"{'not in use' if r['status'] == 'rejected' else 'not yet in use'}.", cid))
    elif r.get("pre_start_up_review"):
        p = r["pre_start_up_review"]
        ms.append(measure("Pre-start-up review", "MC-6", "complete", f"The change is in use; a pre-start-up review is recorded "
                          f"by {who(d, p['by'])} on {long_date(p['on'])}.", p["by"]))
    else:
        ms.append(measure("Pre-start-up review", "MC-6", "missing", f"The change is in use since {long_date(r['starts_on'])} "
                          "and no pre-start-up review is recorded.", cid))
    kind = f"{r['change_type']}, {risk} risk" if risk else f"{r['change_type']}, no risk class recorded"
    headline = (f"{cid}: {r['title'][:1].lower() + r['title'][1:]} on {r['asset_id']} ({kind}); owner {who(d, r['owner'])}; "
                f"raised {long_date(r['raised_on'])}; status {r['status']}.")
    if r.get("decision"):
        x = r["decision"]
        headline += f" It was {x['decision']} by {who(d, x['by'])} on {long_date(x['on'])}."
    return {"headline": headline, "rule_measures": ms, "owner": who(d, r["owner"])}


CHECK = Check(
    name="change review", op="change_review", records="op_changes", path="/changes/{change_id}/review",
    id_param="change_id", id_example="MOC-3101", kind="change request", system_words="operations system", marks=MARKS,
    proposals=((SILENT, ("rules silent",)), (MISSING, ("missing", "not met"))), default=READY,
    unchanged="The change is unchanged: nothing was approved, rejected or put into use.", build=build,
    case_description=("the owner by name; the reviews and the approvals the risk class needs, each recorded or not; the days a "
                      "temporary change runs; the documents to update; and whether a change in use has its pre-start-up review"),
    who="the change authority", rules_words="the management of change procedure MC-1 to MC-6")


class StepBody(ForgivingModel):
    step: Literal[tuple(STEPS)] = Field(..., description=(  # type: ignore[valid-type]
        "The step that was carried out. One of: " + ", ".join(STEPS) + ". The first three are reviews, the next three are "
        "approvals."))
    signed_by: PersonId = Field(..., description="The id of the person who signs the step, for example PER-3008.")
    reference: OptionalText = Field(None, description="The reference of the study or the review report. Needed for a HAZOP and "
                                                      "for a pre-start-up review; kept with any other step when it is given.")


class DecisionBody(ForgivingModel):
    decision: Literal["approve", "reject"] = Field(..., description="approve or reject.")
    decided_by: PersonId = Field(..., description="The id of the person who decides, for example PER-3009.")
    draft_version: Whole = Field(..., ge=1, description="The version of the saved change review the decision rests on.")
    reason: OptionalText = Field(None, description="Why. Needed to reject; kept with an approval when it is given.")


def step_recorded(d: dict, r: dict, body: StepBody) -> str:
    """Hold a step to the procedure and to AR-8. Gives the authority it is signed under."""
    cid, risk, step = r["id"], r.get("risk_class"), body.step
    field, key, authority = STEPS[step]
    if r["status"] == "rejected":
        raise refusal(f"{cid} is rejected, and a rejected change takes no further step.", "AR-2", NOT_RECORDED)
    if not risk:
        raise refusal(f"{cid} has no risk class recorded, so the steps it needs cannot be told.", "MC-1", NOT_RECORDED)
    if step == START_UP:
        held = r.get(field)
        if not held and r["status"] == "in review":
            raise refusal(f"{cid} is in review. A pre-start-up review is recorded once a change is approved.", ("MC-6", "AR-8"),
                          NOT_RECORDED)
    else:
        needed = (REVIEWS_BY_CLASS if key == "review" else APPROVALS_BY_CLASS)[risk]
        if step not in needed:
            raise refusal(f"{cid} is a {risk} risk change and needs no {key} by {step}. The {key}s it needs: {join(needed)}.",
                          "MC-2" if key == "review" else "MC-3", NOT_RECORDED)
        held = next((x for x in r[field] if x[key] == step), None)
    if held:
        name = step if step == START_UP else f"{key} by {step}"
        raise refusal(f"The {name} of {cid} is already recorded by {who(d, held['by'])} on {long_date(held['on'])}.", "AR-2",
                      NOT_RECORDED)
    holder_for(d, body.signed_by, authority, NOT_RECORDED)
    if key == "approval":
        done = {x["review"] for x in r["reviews"]}
        missing = [x for x in REVIEWS_BY_CLASS[risk] if x not in done]
        if missing:
            raise refusal(f"{cid} still needs the review by {join(missing)}. The reviews are recorded before the approvals.",
                          ("MC-2", "AR-8"), NOT_RECORDED)
    if step in WITH_REFERENCE and not body.reference:
        raise refusal(f"A {step} is recorded with its reference, and none is given.", "AR-8", NOT_RECORDED)
    return authority


def register(app, ctx) -> None:
    st = ctx.store

    def today() -> str:
        return st.settings.energy_today.isoformat()

    @reg(app, "get", "/changes/{change_id}", "get_change", "Get one change request as held",
         "Read one change request as held: id, title, change type (permanent or temporary), risk class, asset, owner, start "
         "and end dates, status (in review, approved, rejected or in use), each review and approval recorded with who and when, "
         "the documents to update, any pre-start-up review and, once it is decided, the decision with who made it and when. "
         "Nothing is worked out here: the review read does that. An id the system does not hold answers 404 with the id "
         "written out.")
    def get_change(change_id: str = Path(..., description="The change's id, for example MOC-3101.")):
        r = held_or_404(st.data, "op_changes", change_id, "change request", "operations system")
        return {k: v for k, v in r.items() if not k.endswith("_drafts")}

    register_check(app, st, CHECK, today)

    @reg(app, "post", "/changes/{change_id}/steps", "record_change_step", "Record a review or an approval of a change (change)",
         "Record one step of a change as carried out, in the name of the person who signs it, dated on the company date: a "
         "review by the discipline engineer or process safety, a HAZOP, an approval by the area supervisor, the asset manager "
         "or the technical authority, or the pre-start-up review of a change that is approved or in use. It decides nothing: "
         "the change keeps its status, and decide_change approves or rejects it. A review saved before the step may no longer "
         "agree with the rules, so save another before the decision. Refused with 409, and nothing recorded, when the change is "
         "rejected or has no risk class; when its risk class does not need the step; when the step is already recorded; when a "
         "pre-start-up review is sent for a change still in review; when the person is not held or does not hold the authority "
         "the step belongs to (process safety and a HAZOP: the process safety engineer; the pre-start-up review: the area "
         "supervisor; any other step: the authority it is named for); when an approval is sent while a review is missing; or "
         "when a HAZOP or a pre-start-up review has no reference. A step that is not one of the seven or a blank name answers "
         "422. An id the system does not hold answers 404.")
    def record_change_step(body: StepBody, change_id: str = Path(..., description="The change's id, for example MOC-3102.")):
        with st.lock:
            d = st.data
            r = held_or_404(d, "op_changes", change_id, "change request", "operations system")
            step_recorded(d, r, body)
            field, key, _ = STEPS[body.step]
            row = {**({key: body.step} if key else {}), "by": body.signed_by, "on": today(),
                   **({"reference": body.reference} if body.reference else {})}
            if key:
                r[field].append(row)
            else:
                r[field] = row
            st.save()
            gives = proposal_of(build(d, r, today())["rule_measures"], CHECK.proposals, CHECK.default)
            name = f"{key} by {body.step}" if key else body.step
            return applied("change_id", r["id"], "change", r,
                           f"The {name} of {r['id']} is recorded, signed by {who(d, body.signed_by)}. The change is {r['status']}, "
                           f"as before. The rules give: \"{gives}\".")

    @reg(app, "post", "/changes/{change_id}/decision", "decide_change", "Approve or reject a change (change)",
         "Approve or reject a change that is in review, in the name of the person who decides, on a saved change review. The "
         "change is decided by the last approver its risk class names in MC-3: the area supervisor for low, the asset manager "
         "for medium, the technical authority for high. A change with no risk class can only be rejected, by any of the three. "
         "An approved change counts as approved wherever it is named, such as in the work list of a shutdown; it is not put "
         "into use. A rejected change takes no further step. Refused with 409, and nothing decided, when the change is already "
         "decided or is not in review; when the person is not held or does not hold that authority; when no review is saved "
         "with that version, or its proposal is not the one the rules give; when a rejection gives no reason; and, for an "
         "approval, when a review, an approval or the documents to update are missing, a temporary change runs more than 90 "
         "days, no risk class is recorded, or the person is the owner of the change. A blank name or a decision that is not "
         "approve or reject answers 422. An id the system does not hold answers 404.")
    def decide_change(body: DecisionBody, change_id: str = Path(..., description="The change's id, for example MOC-3101.")):
        with st.lock:
            d = st.data
            r = held_or_404(d, "op_changes", change_id, "change request", "operations system")
            cid, risk = r["id"], r.get("risk_class")
            once(d, r, "decision", NOT_DECIDED)
            if r["status"] != "in review":
                raise refusal(f"{cid} is {r['status']}, and only a change in review is decided.", "AR-2", NOT_DECIDED)
            holder_for(d, body.decided_by, APPROVALS_BY_CLASS[risk][-1] if risk else APPROVERS, NOT_DECIDED)
            draft = saved_draft(r, CHECK, body.draft_version, NOT_DECIDED)
            measures = still_true(d, CHECK, r, draft, today(), NOT_DECIDED)
            if body.decision == "approve":
                if body.decided_by == r["owner"]:
                    measures = measures + [measure("Approver", "AR-9", "not met", f"{who(d, r['owner'])} owns the change, and its "
                                                   "owner does not approve it.", cid)]
                refuse_open_rows(cid, measures, ("met", "complete", "does not apply"), NOT_DECIDED)
            elif not body.reason:
                raise refusal("A change is rejected with a reason, and none is given.", "AR-9", NOT_DECIDED)
            r["status"] = "approved" if body.decision == "approve" else "rejected"
            r["decision"] = signed(r["status"], body.decided_by, today(), draft_version=draft["version"],
                                   **({"reason": body.reason} if body.reason else {}))
            st.save()
            after = "It is not put into use." if r["status"] == "approved" else "It takes no further step."
            return applied("change_id", cid, "change", r, f"{cid} is {r['status']} by {who(d, body.decided_by)} on version "
                                                          f"{draft['version']} of the change review. {after}")
