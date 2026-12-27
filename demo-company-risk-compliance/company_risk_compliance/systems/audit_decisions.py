"""Internal audit, the decisions part: the changes a member of staff makes in this system, and the rules of who decides.
The helper of every change is decisions.py.

A finding is closed, or its closure request sent back, on the closure evidence pack; a workpaper is signed off, or sent
back, on the review notes. Each measures the record again by the read the draft was made from, and refuses with the
sentence of that read.
"""

from typing import ClassVar, Literal

from fastapi import Path
from pydantic import Field

from ..common import Ctx, conflict, reg
from ..seed_audit_decisions import SET
from ..seed_common import long_date
from ..seed_register import named
from .audit_closure import DRAFTS as PACKS
from .audit_workpapers import DRAFTS as NOTES, ITEMS
from .decisions import (Note, Picks, Reason, StaffBody, Version, answer_of, authority_read, decide, draft_agrees, measured, once,
                        person_or_404, quotes_hold, record_or_404, refused_when, rests_on_the_picks, saved_draft, who_decides)
from .picking import not_shown
from .shared import received_only

CLOSED, SIGNED = "Nothing was closed.", "Nothing was signed."
FAULTS = ("short sample", "evidence gap", "unsupported conclusion")  # the marks of a passage the review gives no words of


class FindingClosureDecision(StaffBody):
    reason_needed_to: ClassVar[tuple] = ("send back",)
    draft_version: Version
    decision: Literal["close", "send back"] = Field(..., description="Close the finding, or send the closure request back "
                                                                     "to the action owner.")
    reason: Reason = Field("", description="What is missing, in at least 10 characters. Needed to send back.")
    note: Note = ""


class WorkpaperDecision(StaffBody):
    reason_needed_to: ClassVar[tuple] = ("send back",)
    draft_version: Version
    picks: Picks
    decision: Literal["sign off", "send back"] = Field(..., description="Sign the workpaper off, or send it back to its "
                                                                        "preparer.")
    reason: Reason = Field("", description="What the preparer is to put right, in at least 10 characters. Needed to send back.")
    note: Note = ""


def install(app, ctx: Ctx):
    st = ctx.store
    authority_read(app, st, "audit", SET)

    def decide_finding_closure(body: FindingClosureDecision, closure_request_id: str = Path(
            ..., description="The closure request's id, for example RXFC-9506.")):
        with st.lock:
            d = st.data
            r = record_or_404(d["au_closure_requests"], "closure request", closure_request_id, CLOSED)
            person_or_404(d, body.decided_by, CLOSED)
            once(d, r, CLOSED)
            f = d["au_findings"][r["finding_id"]]
            if f.get("closed_on"):
                raise conflict(f"{f['id']} was closed on {long_date(f['closed_on'])}, on the request {f['closed_on_request']}, "
                               f"and a finding is closed once. {CLOSED}")
            held = who_decides(d, "RX-AU-51", r, body.decided_by,
                               {r["action_owner_id"]: f"owns the action and asked for {f['id']} to be closed"}, CLOSED)
            draft = saved_draft(r, "pack_drafts", body.draft_version, "closure evidence pack", CLOSED)
            measures = measured(app, "get_closure_request_review", r["id"])["added_by_the_company"]["measures"]
            draft_agrees(draft, measures, CLOSED)
            if body.decision == "close":
                if not f["response"]:
                    raise conflict(f"No management response to {f['id']} is on file, and no finding is closed without one "
                                   f"(RX-AU-51, RX-RP-5). {CLOSED}")
                for m in measures:
                    if m["standing"] != "evidenced":
                        raise conflict(f"{m['sentence']} A finding is closed when each part of its action is evidenced "
                                       f"(RX-FC-1). {CLOSED}")
                f["closed_on"] = st.settings.company_today.isoformat()
                f["closed_on_request"], f["status"] = r["id"], "closed"
                r["status"] = "finding closed"
                said = (f"{f['id']}, {f['title']}, is closed on {r['id']}. The audit plan and the compliance risk assessment "
                        "do not count it as open: get_plan_draft_review and get_assessment_round_review show it.")
            else:
                r["status"] = "sent back to the action owner"
                said = (f"{r['id']} is sent back to its action owner, {named(d, r['action_owner_id'])}. {f['id']} stays open. "
                        "No message was sent. get_closure_request_review shows the decision.")
            made = decide(st, r, decision=body.decision, decided_by=body.decided_by, held_as=held["as"],
                          rule_ids=held["rule_ids"], draft_version=body.draft_version, reason=body.reason, note=body.note)
            return {"applied": True, "kind": "change", "closure_request_id": r["id"], "decision": made,
                    "closure_request": received_only(r, PACKS),
                    "finding": {k: f.get(k) for k in ("id", "area_id", "title", "closed_on", "closed_on_request", "status")},
                    "message": said}

    reg(app, "post", "/closure-requests/{closure_request_id}/decision", "decide_finding_closure",
        "Close a finding or send the request back (change)",
        "Close the audit finding of a closure request, or send the request back to the action owner with what is missing, in "
        "the name of an internal auditor or the internal audit manager (RX-AU-51). It rests on a saved closure evidence pack, "
        "which is compared with the records again. To close writes on the finding the day (closed_on), the request that "
        "closed it (closed_on_request) and the status closed; to send back leaves the finding open. Both write the "
        "decision and the status on the request. No message is sent. " + refused_when(
            "closure request", CLOSED, "a decision is recorded on the request", "the finding is closed, on any request",
            "the person does not hold the decision, or owns the action", "the pack is not saved, or a mark of it differs "
            "from what the records show", "to close, no management response to the finding is on file",
            "to close, a part of the action has no evidence, or only evidence dated before the action was agreed")
        )(decide_finding_closure)

    def sign_off_audit_workpaper(body: WorkpaperDecision, workpaper_id: str = Path(
            ..., description="The workpaper's id, for example RXWR-9606.")):
        with st.lock:
            d = st.data
            r = record_or_404(d["au_workpapers"], "workpaper", workpaper_id, SIGNED)
            person_or_404(d, body.decided_by, SIGNED)
            once(d, r, SIGNED)
            held = who_decides(d, "RX-AU-52", r, body.decided_by, {r["preparer_id"]: f"prepared {r['id']}"}, SIGNED)
            draft = saved_draft(r, "note_drafts", body.draft_version, "workpaper review notes", SIGNED)
            measures = measured(app, "get_audit_workpaper_review", r["id"],
                                answer=answer_of(body.picks))["added_by_the_company"]["measures"]
            draft_agrees(draft, measures, SIGNED)
            passages = {p["label"]: p["text"] for p in r["passages"]}
            rests_on_the_picks(draft, measures, list(passages), SIGNED)
            quotes_hold(draft, passages, SIGNED, not_shown, ("noted",), FAULTS, measures=measures)
            if body.decision == "sign off":
                for m, (rule, title, _) in zip(measures, ITEMS.values()):
                    if m["standing"] != "noted":
                        raise conflict(f"{m['sentence']} A workpaper is signed off when every step is shown (RX-WR-6). {SIGNED}")
                    # The read knows a passage by its label, so a pick of the wrong one could hide a step that is missing.
                    label = m["facts"]["passage"]
                    if not passages[label].startswith(f"{title}:"):
                        raise conflict(f"The pick for the {title.lower()} is {label}, which does not open with "
                                       f'"{title}:", so it does not show that step ({rule}). {SIGNED}')
                r["status"] = "signed off"
                said = f"{r['id']} is signed off."
            else:
                r["status"] = "sent back to the preparer"
                said = f"{r['id']} is sent back to its preparer, {named(d, r['preparer_id'])}. No message was sent."
            made = decide(st, r, decision=body.decision, decided_by=body.decided_by, held_as=held["as"],
                          rule_ids=held["rule_ids"], draft_version=body.draft_version, reason=body.reason, note=body.note)
            return {"applied": True, "kind": "change", "workpaper_id": r["id"], "decision": made,
                    "workpaper": received_only(r, NOTES),
                    "message": f"{said} Its passages are unchanged. get_audit_workpaper_question and "
                               "get_audit_workpaper_review show the decision."}

    reg(app, "post", "/audit-workpapers/{workpaper_id}/sign-off", "sign_off_audit_workpaper",
        "Sign off an audit workpaper or send it back (change)",
        "Sign an audit workpaper off, or send it back to its preparer with what is to be put right, in the name of the senior "
        "internal auditor or the internal audit manager (RX-AU-52), and never of its preparer (RX-AU-1). It rests on saved "
        "review notes and on the picks they were made from: the system measures the picks again and compares the notes with "
        "what it finds. It writes the decision and the status on the workpaper and changes none of its passages. No message is "
        "sent. " + refused_when(
            "workpaper", SIGNED, "a decision is recorded on the workpaper", "the person does not hold the decision, or "
            "prepared the workpaper", "the notes are not saved, or a mark of them differs from what the picks and the records "
            "show", "a row of the notes names another passage than the one picked, quotes words that passage does not hold, or is "
            "marked noted and quotes no run of three letters or figures or more",
            "to sign off, a step is missing, a pick is no passage or its words are not in it, the sample is smaller "
            "than the method asks, a document named as evidence is not on file, or the conclusion does not agree with the "
            "exceptions recorded", "to sign off, a step is picked from a passage that does not open with the step's name, such "
            "as Procedure:")
        )(sign_off_audit_workpaper)
