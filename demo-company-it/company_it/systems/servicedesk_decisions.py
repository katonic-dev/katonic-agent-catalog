"""Service desk, the decisions part: a change request approved or sent back, a ticket closed and a ticket reopened, each in
the name of a member of staff, and the read of the rules of who decides. The helper of every change is decisions.py.

What a decision rests on is measured by the reads the agents use: a change request by its risk review and its quality
review, a resolution note by the resolution review. A refusal quotes the sentence of the read.

A change request is decided once. A ticket may be closed, reopened and closed again, so its decisions are a list, oldest
first, and a second closing rests on a resolution note saved after the ticket was reopened.
"""

import json
from typing import Annotated, ClassVar, Literal

from fastapi import Path
from pydantic import BeforeValidator, Field

from ..common import Ctx, conflict, reg
from ..seed_common import WORKING_HOURS, days_between, long_date, long_time
from ..seed_register import named
from ..seed_servicedesk_decisions import SET
from ..seed_servicedesk_publishing import SET as PUBLISHING_SET
from ..seed_servicedesk_resolution import note_of
from .decisions import (Note, Reason, StaffBody, Version, _shown, _starts_with, authority_read, authority_rules, decide,
                        draft_agrees, holders, measured, must_hold, not_own, once, person_or_404, quotes_hold,
                        record_or_404, refused_when, saved_draft)
from .servicedesk_changes import changes, matrix_risk
from .servicedesk_picks import not_shown
from .servicedesk_postchange import tickets
from .servicedesk_resolution import NONE, RULE_OF
from .shared import join, plural

UNDECIDED = "Nothing was decided."
UNCLOSED = "Nothing was closed."
UNOPENED = "Nothing was reopened."
AWAITING = "awaiting the change check"  # the status of a change request that waits for the decision
APPROVAL = "IT-CK-5"  # the rule that asks for the approval, which the decision itself gives
CONFIRMED = "person confirmed"  # the words with which a work note says that the person who raised the ticket confirmed it
NeededReason = Annotated[Reason, BeforeValidator(_shown)]


class ChangeDecision(StaffBody):
    reason_needed_to: ClassVar[tuple] = ("send back",)
    draft_version: Version = Field(..., description="The version number of the saved change risk check the decision rests on.")
    decision: Literal["approve", "send back"] = Field(..., description="approve, or send back to the person who asked.")
    reason: Reason = Field("", description="Why, in at least 10 characters. Needed to send back.")
    note: Note = ""


class TicketClosing(StaffBody):
    draft_version: Version = Field(..., description="The version number of the saved resolution note the ticket is closed with.")
    cause: Note = Field("", description="The cause in the technician's words, or that it is not known. Needed where no work "
                                        "note says the cause, and left out where one does.")
    reason: Reason = Field("", description="Why the ticket was resolved past its target, in at least 10 characters. Needed "
                                           "only then.")
    note: Note = ""


class TicketReopening(StaffBody):
    reason: NeededReason = Field(..., description="Why the ticket is reopened, in at least 10 characters.")
    note: Note = ""


def every_ticket(d: dict) -> dict:
    """The tickets of the queues and the closed tickets of the service level report."""
    return {**d.get("sd_closed_tickets", {}), **tickets(d)}


def as_held(record: dict) -> dict:
    return {k: v for k, v in record.items() if not k.endswith("_drafts")}


def install(app, ctx: Ctx):
    st = ctx.store
    authority_read(app, st, "servicedesk", SET, PUBLISHING_SET)

    # -------------------------------------------------------------- a change request

    def refuse_a_broken_rule(change_id: str) -> None:
        """409 on the first rule of the risk review and the quality review that is not met, the approval itself apart."""
        for read in ("get_change_risk_review", "get_change_quality_review"):
            for m in measured(app, read, change_id)["added_by_the_company"]["measures"]:
                if m["standing"] != "met" and m["item"] != APPROVAL:
                    say = "The rules are silent" if m["standing"] == "rules silent" else "A rule is not met"
                    raise conflict(f"{say} ({m['item']}): {m['sentence']} {UNDECIDED}")

    def decide_change_request(body: ChangeDecision, change_id: str = Path(
            ..., description="The change request's id, for example CHG-7011.")):
        with st.lock:
            d = st.data
            c = record_or_404(changes(d), "change request", change_id, UNDECIDED)
            who = body.decided_by
            person_or_404(d, who, UNDECIDED)
            once(d, c, UNDECIDED)
            if c.get("made"):
                raise conflict(f"The work of {c['id']} began on {long_time(c['made']['started'])}, and a change is decided "
                               f"before its work. {UNDECIDED}")
            if c["status"] != AWAITING:
                raise conflict(f"{c['id']} is {c['status']}, and only a change {AWAITING} is decided. {UNDECIDED}")
            needed = "change board" if matrix_risk(d, c)[0] == "high" else "change manager"
            manager = [h["employee_id"] for h in holders(d, authority_rules(d)["IT-AU-11"], c)]
            its_own = c.get("requested_by") in manager or c.get("implementer_id") in manager
            rule = "IT-AU-12" if its_own else "IT-AU-11"
            held_as = must_hold(d, rule, c, who, UNDECIDED, roles=None if its_own else (needed,))
            not_own(d, c, {"requested_by": f"asked for {c['id']}", "implementer_id": f"carries out {c['id']}"}, who, UNDECIDED)
            draft = saved_draft(c, "risk_check_drafts", body.draft_version, "change risk check", UNDECIDED)
            measures = measured(app, "get_change_risk_review", c["id"])["added_by_the_company"]["measures"]
            draft_agrees(draft, measures, UNDECIDED)
            approve = body.decision == "approve"
            if approve:
                refuse_a_broken_rule(c["id"])
                on_it = next(m for m in measures if m["item"] == APPROVAL)
                if on_it["standing"] == "met":
                    raise conflict(f"The approval {c['id']} needs is on it already ({APPROVAL}): {on_it['sentence']} {UNDECIDED}")
                today = st.settings.company_today.isoformat()
                # The company has no clock, and the reads give an approval's time: it is that of the end of the working day.
                given = {"as": needed, "by": who, "at": f"{today}T{WORKING_HOURS[1].strftime('%H:%M')}"}
                if its_own:
                    given.update(in_place_of="change manager", how="in place of the change manager")
                c["approvals"] = [*(c.get("approvals") or []), given]
            c["status"] = "approved" if approve else "sent back to the person who asked for it"
            made = decide(st, c, decision=body.decision, decided_by=who, held_as=held_as, rule_ids=[rule],
                          draft_version=body.draft_version, reason=body.reason, note=body.note)
            if approve:
                message = (f"{c['id']} {c['title']} is approved: the approval of the {needed} by {named(d, who)} is on it. Nothing "
                           "is scheduled or made, and no one is written to. get_change_risk_review and "
                           "get_change_quality_review show the approval.")
            else:
                message = (f"{c['id']} {c['title']} is sent back to {named(d, c['requested_by'])}. Its planned time and the "
                           "approvals given before stay on it, and no one is written to. get_change_risk_review and "
                           "get_change_quality_review show the status and the reason.")
            return {"applied": True, "kind": "change", "change_id": c["id"], "decision": made, "change_request": as_held(c),
                    "message": message}

    reg(app, "post", "/changes/{change_id}/decision", "decide_change_request",
        "Approve a change request or send it back (change)",
        "Approve one change request, or send it back to the person who asked for it, in the name of the member of staff in "
        "decided_by. The change manager decides, and at high risk by the matrix does so as the change board (IT-AU-11). The "
        "IT manager decides on a change the change manager asked for or carries out (IT-AU-12). The decision rests on a "
        "saved change risk check, named by draft_version. To approve adds the approval that IT-CK-5 asks for and sets the "
        "status to approved. To send back needs a reason, sets the status and leaves the approvals and the planned time as "
        "they are. The answer gives the decision, the change request as held and a message. Nothing is scheduled or made, "
        "and no one is written to. " + refused_when(
            "change request", UNDECIDED, "a decision is already recorded on the change request",
            "its work has begun or its status is not " + AWAITING, "the person does not hold the decision",
            "the person asked for the change or carries it out (IT-AU-1)", "no change risk check with that version is saved",
            "the change risk check does not agree with the records", "to approve, a rule of IT-CK-1 to IT-CK-4 or IT-CQ-1 to "
            "IT-CQ-6 is not met or is silent", "to approve, the approval the change needs is on it already"),
        )(decide_change_request)

    # -------------------------------------------------------------- a ticket

    def last_reopening(t: dict) -> dict | None:
        made = t.get("decisions") or []
        return made[-1] if made and made[-1]["decision"] == "reopen" else None

    def closed_words(t: dict) -> str:
        made = t.get("decisions") or []
        by = f" by {named(st.data, made[-1]['decided_by'])}" if made else ""
        return f"{t['id']} was closed{by} on {long_date(t['closed_on'])}" if t.get("closed_on") else f"{t['id']} is closed"

    def picks_measured(t: dict, draft: dict) -> tuple[list, dict]:
        """The measures of a saved note, from the read, and the words each part rests on, by part; or 409."""
        about, picks, parts = f"Version {draft['version']}", [], {}
        rows = {rule: [r for r in draft["rows"] if _starts_with(r["item"], rule)] for rule, _ in RULE_OF.values()}
        for rule, found in rows.items():
            if len(found) > 1:
                raise conflict(f"{about} has {len(found)} rows on {rule}, and one is asked for. {UNCLOSED}")
        held = quotes_hold(draft, {n["note"]: n["text"] for n in t["work_notes"]}, UNCLOSED, not_shown)
        for part, (rule, _) in RULE_OF.items():
            for row in rows[rule]:
                if row["mark"] in ("check the words", "not a choice"):
                    raise conflict(f"{about} marks {rule} {row['mark']}, and a ticket is closed only with a note whose picks "
                                   f"are settled. {UNCLOSED}")
                if row["mark"] == "proposed":
                    parts[part] = held[row["item"]]
                    picks.append({"item": part, "choice": parts[part]["note"], "quote": parts[part]["quote"]})
                elif row["mark"] == "none fits":
                    picks.append({"item": part, "choice": NONE, "quote": ""})
        answer = json.dumps({"picks": picks})
        measures = measured(app, "get_resolution_review", t["id"], answer=answer)["added_by_the_company"]["measures"]
        draft_agrees(draft, measures, UNCLOSED)
        return measures, parts

    def close_ticket(body: TicketClosing, ticket_id: str = Path(..., description="The ticket's id, for example SDT-4616.")):
        with st.lock:
            d = st.data
            t = record_or_404(every_ticket(d), "ticket", ticket_id, UNCLOSED)
            who = body.decided_by
            person_or_404(d, who, UNCLOSED)
            again = last_reopening(t)
            if t["status"] == "closed":
                raise conflict(f"{closed_words(t)} already. {UNCLOSED}")
            if t["status"] != "resolved" and not again:
                raise conflict(f"{t['id']} is not resolved: its status is {t['status']}. {UNCLOSED}")
            held_as = must_hold(d, "IT-AU-13", t, who, UNCLOSED)
            others = [named(d, h["employee_id"]) for h in holders(d, authority_rules(d)["IT-AU-13"], t)
                      if h["employee_id"] != who]
            not_own(d, t, {"opened_by": f"raised {t['id']}"}, who, UNCLOSED, f"{join(others)} closes it." if others else "")
            draft = saved_draft(t, "resolution_drafts", body.draft_version, "resolution note", UNCLOSED)
            if again and body.draft_version <= again["notes_saved_before"]:
                raise conflict(f"Version {body.draft_version} was saved before {t['id']} was reopened on "
                               f"{long_date(again['decided_on'])}, and a second closing rests on a note saved after it. {UNCLOSED}")
            measures, parts = picks_measured(t, draft)
            by_rule = {m["item"]: m for m in measures}

            def standing(rule: str) -> str:
                return by_rule[rule]["standing"]

            raised_by = named(d, t["opened_by"])
            if standing("IT-RS-1") != "proposed" and not body.cause:
                raise conflict(f"No work note says the cause (IT-RS-1): {by_rule['IT-RS-1']['sentence']} Give the cause in the "
                               f"field cause, or say there that it is not known. {UNCLOSED}")
            if standing("IT-RS-1") == "proposed" and body.cause:
                raise conflict(f"{parts['cause']['note']} says the cause, so the field cause is left out. {UNCLOSED}")
            if standing("IT-RS-2") != "proposed":
                raise conflict(f"No work note says what fixed it (IT-RS-2): {by_rule['IT-RS-2']['sentence']} {UNCLOSED}")
            if standing("IT-RS-3") != "proposed":
                raise conflict(f"No work note says that the person confirmed it works (IT-RS-3): "
                               f"{by_rule['IT-RS-3']['sentence']} Ask {raised_by}, who raised it, first. {UNCLOSED}")
            confirmed = next(n for n in t["work_notes"] if n["note"] == parts["confirmed"]["note"])
            if CONFIRMED not in " ".join(confirmed["text"].lower().split()):
                raise conflict(f"{confirmed['note']} reads \"{confirmed['text']}\" and does not say that the person confirmed it "
                               f"works (IT-RS-3). Ask {raised_by}, who raised it, first. {UNCLOSED}")
            if standing("IT-RS-4") != "met" and not body.reason:
                raise conflict(f"To close a ticket resolved past its target needs a reason (IT-RS-4): "
                               f"{by_rule['IT-RS-4']['sentence']} {UNCLOSED}")
            cause = (parts["cause"]["note"], parts["cause"]["quote"]) if "cause" in parts else (None, body.cause)
            t["resolution_note"] = note_of(cause=cause, **{p: (parts[p]["note"], parts[p]["quote"]) for p in ("fix", "confirmed")})
            t["status"], t["closed_on"] = "closed", st.settings.company_today.isoformat()
            made = decide(st, t, decision="close", decided_by=who, held_as=held_as, rule_ids=["IT-AU-13"],
                          draft_version=body.draft_version, reason=body.reason, note=body.note, field="decisions",
                          one_of_several=True)
            days = authority_rules(d)["IT-AU-14"]["limit"]["days"]
            return {"applied": True, "kind": "change", "ticket_id": t["id"], "decision": made, "ticket": as_held(t),
                    "message": f"{t['id']} {t['title']} is closed, with version {body.draft_version} as its resolution note. "
                               f"{raised_by}, who raised it, can have it reopened up to {plural(days, 'day')} after today. No one is "
                               "written to. get_resolution_question shows the ticket as held."}

    reg(app, "post", "/tickets/{ticket_id}/close", "close_ticket", "Close a resolved ticket with its resolution note (change)",
        "Close one resolved ticket with a saved resolution note, in the name of the member of staff in decided_by: the "
        "technician who holds the ticket or the service desk lead (IT-AU-13). The note is the one draft_version names. Its "
        "cause, fix and confirmation, each with the work note and the words it rests on, are written on the ticket as "
        "resolution_note, the status becomes closed and closed_on the company date. Where no work note says the cause, the "
        "technician gives it in cause, or says there that it is not known. A ticket resolved past its target needs a reason. "
        "A reopened ticket is closed again with a note saved after it was reopened. The answer gives the decision, the ticket "
        "as held and a message. No one is written to. " + refused_when(
            "ticket", UNCLOSED, "the ticket is closed already", "it is not resolved and was not reopened",
            "the person does not hold the decision", "the person raised the ticket (IT-AU-1)",
            "no resolution note with that version is saved", "the note was saved before the ticket was reopened",
            "the note has two rows on one part or a pick that is not settled",
            "the words it quotes are not in the work note it names", "the note does not agree with the records",
            "no work note says the cause and cause is left out, or one does and cause is given (IT-RS-1)",
            "no work note says the fix (IT-RS-2)", "the work note picked does not say that the person confirmed it works, or "
            "none does (IT-RS-3)", "the ticket was resolved past its target and no reason is given (IT-RS-4)"),
        )(close_ticket)

    def reopen_ticket(body: TicketReopening, ticket_id: str = Path(
            ..., description="The ticket's id, for example SDT-4618.")):
        with st.lock:
            d = st.data
            t = record_or_404(every_ticket(d), "ticket", ticket_id, UNOPENED)
            who = body.decided_by
            person_or_404(d, who, UNOPENED)
            if t["status"] != "closed":
                again = last_reopening(t)
                since = f", since {named(d, again['decided_by'])} reopened it on {long_date(again['decided_on'])}" if again else ""
                raise conflict(f"{t['id']} is not closed: its status is {t['status']}{since}. {UNOPENED}")
            held_as = must_hold(d, "IT-AU-14", t, who, UNOPENED)
            most = authority_rules(d)["IT-AU-14"]["limit"]["days"]
            if not t.get("closed_on"):
                raise conflict(f"{t['id']} is held with no closing day, so the {plural(most, 'day')} of IT-AU-14 cannot be counted. "
                               f"Open a new ticket. {UNOPENED}")
            today = st.settings.company_today.isoformat()
            ago = days_between(t["closed_on"], today)
            if ago > most:
                raise conflict(f"{t['id']} was closed on {long_date(t['closed_on'])}, {plural(ago, 'day')} ago, and a ticket is "
                               f"reopened up to {plural(most, 'day')} after it was closed (IT-AU-14). Open a new ticket. {UNOPENED}")
            t.setdefault("earlier_notes", []).append({"closed_on": t["closed_on"], "resolution_note": t["resolution_note"]})
            t["status"], t["closed_on"], t["resolution_note"] = "open", None, None
            made = decide(st, t, decision="reopen", decided_by=who, held_as=held_as, rule_ids=["IT-AU-14"], reason=body.reason,
                          note=body.note, field="decisions", one_of_several=True,
                          notes_saved_before=len(t.get("resolution_drafts", [])))
            return {"applied": True, "kind": "change", "ticket_id": t["id"], "decision": made, "ticket": as_held(t),
                    "message": f"{t['id']} {t['title']} is open again, with {named(d, t['assignee_id'])}. Its resolution note is "
                               "kept in earlier_notes, and its work notes and the time it was resolved stay. No one is written "
                               "to. get_resolution_question shows the ticket as held."}

    reg(app, "post", "/tickets/{ticket_id}/reopen", "reopen_ticket", "Reopen a closed ticket (change)",
        "Reopen one closed ticket, with a reason, in the name of the member of staff in decided_by: the person who raised it "
        "or the service desk lead, up to 14 days after it was closed (IT-AU-14). Exactly 14 days is within the limit. The "
        "status becomes open, closed_on and resolution_note are emptied, and the note is kept in earlier_notes with the day the "
        "ticket was closed. The technician, the work notes and the time it was resolved stay. The answer gives the decision, "
        "the ticket as held and a message. No one is written to. " + refused_when(
            "ticket", UNOPENED, "the ticket is not closed", "the person neither raised it nor is the service desk lead",
            "the ticket is held with no closing day", "it was closed more than 14 days ago, and a new ticket is opened instead"),
        )(reopen_ticket)
