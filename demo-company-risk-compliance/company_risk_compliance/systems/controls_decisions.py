"""Control testing, the decisions part: the changes a member of staff makes in this system, and the rules of who decides.
The helper of every change is decisions.py.

Two changes. decide_remediation_action moves the due date of a remediation action, closes it or records its escalation.
An action may be moved more than once, so it keeps a list, `decisions`; it is escalated once and closed once.
raise_control_issue opens an issue of the issue tracker from a check that failed or drifted; the digest keeps the
decision, in a list with one entry for each check. Each rests on one line of a saved digest, and that line alone is
compared with the records: a decision on one line leaves the draft good for the others.
"""

from datetime import date
from typing import ClassVar, Literal

from fastapi import Path
from pydantic import Field, model_validator

from ..common import Ctx, conflict, not_found, reg
from ..seed_common import long_date
from ..seed_controls_decisions import SET
from ..seed_controls_remediation import ESCALATE_DAYS, ESCALATE_MOVES
from ..seed_register import named
from .decisions import (CLOSING, Day, Note, Reason, StaffBody, Text, Version, authority_read, decide, draft_agrees, measured,
                        must_hold, once, person_or_404, record_or_404, refused_when, saved_draft, who_decides)
from .shared import plural

MOVE, CLOSE, ESCALATE = "move the due date", "close", "escalate"
UNRAISED = "Nothing was raised."


class RemediationActionDecision(StaffBody):
    reason_needed_to: ClassVar[tuple] = (CLOSE,)
    draft_version: Version = Field(..., description="The version number of the saved overdue action digest it rests on.")
    decision: Literal["move the due date", "close", "escalate"] = Field(..., description="What is decided on the action.")
    new_due_on: Day | None = Field(None, description="The new due date, YYYY-MM-DD, after the company date. Needed to move "
                                                     "the due date, and sent with no other decision.")
    reason: Reason = Field("", description="Why, in at least 10 characters. Needed to close, and to move an action that "
                                           "meets the escalation rule or meets it by the move.")
    note: Note = ""

    @model_validator(mode="after")
    def _date_of_a_move(self):
        if self.decision == MOVE and self.new_due_on is None:
            raise ValueError(f"new_due_on: to move the due date needs the new due date. {CLOSING}")
        if self.decision != MOVE and self.new_due_on is not None:
            raise ValueError(f"new_due_on: a new due date is sent only to move the due date. {CLOSING}")
        return self


class ControlIssue(StaffBody):
    draft_version: Version = Field(..., description="The version number of the saved monitoring exceptions digest it rests on.")
    title: Text = Field(..., description="The title of the issue, in a few words of what is wrong.")
    note: Note = ""


def install(app, ctx: Ctx):
    st = ctx.store
    authority_read(app, st, "controls", SET)

    def measure_of(operation_id: str, digest_id: str, item: str) -> dict:
        measures = measured(app, operation_id, digest_id)["added_by_the_company"]["measures"]
        return next(m for m in measures if m["item"] == item)

    @reg(app, "post", "/action-digests/{action_digest_id}/actions/{action_id}/decision", "decide_remediation_action",
         "Move, close or escalate a remediation action (change)",
         "Decide on one open action of a function's weekly digest, in the name of the head of the function. To move the due "
         "date sets new_due_on and counts the move; to close closes the action on the company date; to escalate records that "
         "the action is escalated. An action may be moved again; it is escalated once and closed once, and each decision "
         "stays on the action, in decisions. No reminder is sent and no one is told. The digest and the list of the "
         "remediation actions show the change. After a decision that changes what the digest says of the action, the next "
         "decision on it rests on a digest saved after it. It is refused with 422 when a move has no new due date, another "
         "decision has one, or a close has no reason. "
         + refused_when("action digest, the digest's function no such action", CLOSING,
                        "the action is closed, or is escalated already and is to be escalated",
                        "the person is not the head of the action's function, or owns the action, and then the line manager "
                        "of the head decides (RX-AU-31, RX-AU-1)",
                        "the digest has no saved draft with that version, or its line on the action differs from what the "
                        "records show",
                        f"an action is to be escalated that is not more than {ESCALATE_DAYS} days past due and has moved fewer "
                        f"than {ESCALATE_MOVES} times (RX-RA-2)",
                        "the new due date is not after the company date, or is the due date the action has",
                        "a move is given no reason and the action meets the escalation rule, before the move or by it "
                        "(RX-AU-31)"))
    def decide_remediation_action(body: RemediationActionDecision,
                                  action_digest_id: str = Path(..., description="The action digest's id, for example RXOD-6106."),
                                  action_id: str = Path(..., description="The id of an action of the digest's function, for "
                                                                         "example RXRA-13.")):
        with st.lock:
            d = st.data
            digest = record_or_404(d["ct_action_digests"], "action digest", action_digest_id, CLOSING)
            a = record_or_404(d["ct_remediation_actions"], "remediation action", action_id, CLOSING)
            if a["function_id"] != digest["function_id"]:
                raise not_found("remediation action", f"{a['id']} in {digest['id']}",
                                f"The digest is for {digest['function_id']}, and the action belongs to {a['function_id']}. "
                                f"{CLOSING}")
            person_or_404(d, body.decided_by, CLOSING)
            for final in (CLOSE, ESCALATE) if body.decision == ESCALATE else (CLOSE,):
                made = next((x for x in a.get("decisions", []) if x["decision"] == final), None)
                once(d, {"id": a["id"], "decision": made}, CLOSING)
            if a["status"] != "open":
                raise conflict(f"{a['id']} was closed on {long_date(a['closed_on'])}, and a closed action is not decided on. "
                               f"{CLOSING}")
            held = who_decides(d, "RX-AU-31", a, body.decided_by, {a["owner_id"]: f"owns {a['id']}"}, CLOSING)
            draft = saved_draft(digest, "digest_drafts", body.draft_version, "overdue action digest", CLOSING)
            m = measure_of("get_action_digest_review", digest["id"], a["id"])
            draft_agrees(draft, [m], CLOSING, item=a["id"])
            today = st.settings.company_today
            meets, more = m["standing"] == "meets escalation", {"action_digest_id": digest["id"]}
            if body.decision == ESCALATE and not meets:
                rule = d["ct_remediation_rules"]["RX-RA-2"]["words"]
                raise conflict(f"{a['id']} does not meet the escalation rule. {m['sentence']} RX-RA-2: {rule} {CLOSING}")
            if body.decision == MOVE:
                due, moves = long_date(body.new_due_on), a["due_date_moves"] + 1
                if date.fromisoformat(body.new_due_on) <= today:
                    raise conflict(f"The new due date, {due}, is not after the company date, {long_date(today.isoformat())}. "
                                   f"{CLOSING}")
                if body.new_due_on == a["due_on"]:
                    raise conflict(f"{a['id']} is due on {due} already, so the date does not move. {CLOSING}")
                if (meets or moves >= ESCALATE_MOVES) and not body.reason:
                    why = "" if meets else f" by this move, for its due date will have moved {plural(moves, 'time')}"
                    raise conflict(f"{a['id']} meets the escalation rule{why} (RX-RA-2), so the move needs a reason (RX-AU-31). "
                                   f"{m['sentence']} {CLOSING}")
                more |= {"due_on_before": a["due_on"], "new_due_on": body.new_due_on}
                a["due_on"], a["due_date_moves"] = body.new_due_on, moves
                done = f"{a['id']} is due on {due}, and its due date has moved {plural(moves, 'time')}."
            elif body.decision == CLOSE:
                a["closed_on"], a["status"] = today.isoformat(), "closed"
                done = f"{a['id']} is closed. The digest {digest['id']} leaves it out."
            else:
                done = f"{a['id']} is recorded as escalated. Its due date and its line in the digest are as they were."
            made = decide(st, a, decision=body.decision, decided_by=body.decided_by, held_as=held["as"], rule_ids=held["rule_ids"],
                          draft_version=body.draft_version, reason=body.reason, note=body.note, field="decisions",
                          one_of_several=True, **more)
            return {"applied": True, "kind": "change", "action_digest_id": digest["id"], "action_id": a["id"], "decision": made,
                    "action": a, "message": f"{done} No reminder was sent and no one was told. list_remediation_actions shows "
                                            "the action with its decisions, and get_action_digest_review the open actions."}

    @reg(app, "post", "/monitoring-digests/{monitoring_digest_id}/checks/{check_id}/issue", "raise_control_issue",
         "Raise a control issue from a failed check (change)",
         "Open an issue in the issue tracker from one check of a monitoring digest that failed or drifted, in the name of the "
         "compliance monitoring analyst. The issue is on the check's control, is owned by the control's owner, holds what the "
         "check found and is open from the company date. The digest keeps the decision, in decisions. No one is told and "
         "nothing is fixed in a system. The reads that count the open issues of a control count this one: the digests of the "
         "checks, and the reads of the risks the control answers. "
         + refused_when("monitoring digest, the digest no such check", UNRAISED,
                        "an issue is raised already from the check in this digest",
                        "the person is not the compliance monitoring analyst (RX-AU-32)",
                        "the digest has no saved draft with that version, or its line on the check differs from what the "
                        "records show",
                        "the check did not run (RX-CM-3) or passed (RX-CM-5)",
                        "an issue is open for the check's control (RX-CM-4)"))
    def raise_control_issue(body: ControlIssue,
                            monitoring_digest_id: str = Path(..., description="The monitoring digest's id, for example RXD-4106."),
                            check_id: str = Path(..., description="The id of a check of the digest, for example RXM-9.")):
        with st.lock:
            d = st.data
            digest = record_or_404(d["ct_monitoring_digests"], "monitoring digest", monitoring_digest_id, UNRAISED)
            check = record_or_404(d["ct_checks"], "automated check", check_id, UNRAISED)
            if check["id"] not in digest["checks"]:
                raise not_found("automated check", f"{check['id']} in {digest['id']}", f"The digest does not cover it. {UNRAISED}")
            person_or_404(d, body.decided_by, UNRAISED)
            once(d, digest, UNRAISED, field="decisions", item=check["id"])
            control = d["ct_controls"][check["control_id"]]
            held_as = must_hold(d, "RX-AU-32", check, body.decided_by, UNRAISED)
            draft = saved_draft(digest, "digest_drafts", body.draft_version, "monitoring exceptions digest", UNRAISED)
            m = measure_of("get_monitoring_digest_review", digest["id"], check["id"])
            draft_agrees(draft, [m], UNRAISED, item=check["id"])
            if m["standing"] not in ("failed", "drifted"):
                rule = "RX-CM-3" if m["standing"] == "not run" else "RX-CM-5"
                result = "did not run" if rule == "RX-CM-3" else "passed"
                raise conflict(f"{check['id']} {result} on the day of the digest, and an issue is raised only from a check that "
                               f"failed or drifted. {m['sentence']} {rule}: {d['ct_monitoring_rules'][rule]['words']} {UNRAISED}")
            if any(i["control_id"] == control["id"] and i["status"] == "open" for i in d["ct_issues"].values()):
                raise conflict(f"{m['sentence']} {UNRAISED}")
            today = st.settings.company_today.isoformat()
            run = next(r for r in reversed(check["runs"]) if r["on"] == digest["day"])
            iid = st.next_free("control issue", 4, d["ct_issues"], lambda n: f"RXJ-{n}")
            issue = {"id": iid, "control_id": control["id"], "title": " ".join(body.title.split()),
                     "owner_id": control["owner_id"], "opened_on": today, "closed_on": None, "status": "open",
                     "raised_by": body.decided_by,
                     "raised_from": {"monitoring_digest_id": digest["id"], "check_id": check["id"], "found": run["found"]}}
            d["ct_issues"][iid] = issue
            made = decide(st, digest, decision="raise", decided_by=body.decided_by, held_as=held_as, rule_ids=["RX-AU-32"],
                          draft_version=body.draft_version, note=body.note, field="decisions", item=check["id"], issue_id=iid)
            return {"applied": True, "kind": "change", "monitoring_digest_id": digest["id"], "check_id": check["id"],
                    "issue_id": iid, "decision": made, "issue": issue,
                    "message": f"{iid} is open on {control['id']} {control['title']}, owned by {named(d, control['owner_id'])}. "
                               "No one was told and nothing was fixed. list_control_issues shows the issue, and the digest "
                               "drafts no new ticket for the control."}
