"""Control testing, the remediation part: the remediation rules RX-RA-1 to RX-RA-4, the remediation actions and the weekly
digests of a function's actions. One read gives the whole digest: one line for each open action of the function, with
its owner, its due date, the days past due, a reminder drafted for the owner where it is past due, and whether it
meets the escalation rule, for the head of function. Nothing here sends a reminder, escalates, moves a due date or
closes an action.
"""

from datetime import date

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date
from ..seed_controls_remediation import ESCALATE_DAYS, ESCALATE_MOVES
from ..seed_register import employee_of, named
from .shared import draft_operations, measure, plural, received_only, worked

MARKS = ("meets escalation", "past due", "not yet due")
PROPOSALS = ("for the head of function, decide on escalation of the actions that meet the escalation rule",
             "for the issue manager, check the reminder drafts and decide whether to send them",
             "for the issue manager, no action of the function is past due: nothing to send")
DRAFTS = {"digest_drafts": "overdue_action_digests"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def digest_or_404(ident: str) -> dict:
        r = d().get("ct_action_digests", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("action digest", ident.strip().upper(),
                            "The control testing system holds no action digest with that id. Nothing else was looked up "
                            "and nothing was saved.")
        return r

    def actions_of(function: str, status: str) -> list:
        return [a for a in sorted(d().get("ct_remediation_actions", {}).values(), key=lambda a: int(a["id"].split("-")[1]))
                if a["function_id"] == function and a["status"] == status]

    def one(a: dict, head_id: str) -> dict:
        days = (st.settings.company_today - date.fromisoformat(a["due_on"])).days
        known = employee_of(d(), a["owner_id"]) is not None
        owner, head = named(d(), a["owner_id"]), named(d(), head_id)
        to = owner if known else head
        who = (f"owned by {owner}" if known else
               f"owned by {a['owner_id']}, who is not in the employee register, so the reminder is for the head of "
               f"function, {head} (RX-RA-3)")
        text = f"{a['title']}, raised from {a['raised_from']}, {who}."
        moved = a["due_date_moves"] >= ESCALATE_MOVES
        late = days > ESCALATE_DAYS
        if days <= 0:
            text += (f" It is due on {long_date(a['due_on'])}, so it is not yet due and no reminder is drafted "
                     "(RX-RA-4).")
        else:
            text += f" It was due on {long_date(a['due_on'])}: {plural(days, 'day')} past due (RX-RA-1)."
        if late or moved:
            why = (f"more than {ESCALATE_DAYS} days past due" if late else
                   f"its due date has moved {a['due_date_moves']} times")
            text += (f" It meets the escalation rule, {why} (RX-RA-2): {head}, the head of function, decides on "
                     "escalation.")
        if days > 0:
            text += (f" Reminder draft for {to}: the action {a['id']}, {a['title']}, was due on {long_date(a['due_on'])} "
                     "and is open. Not sent.")
        standing = "meets escalation" if late or moved else "past due" if days > 0 else "not yet due"
        return measure(a["id"], a["title"], standing, text, a["id"], days_past_due=max(days, 0),
                       due_date_moves=a["due_date_moves"])

    def whole(r: dict) -> dict:
        dep = d()["rg_departments"][r["function_id"]]
        measures = [one(a, dep["head_id"]) for a in actions_of(r["function_id"], "open")]
        closed = actions_of(r["function_id"], "closed")
        count = {m: sum(1 for x in measures if x["standing"] == m) for m in MARKS}
        reminders = sum(1 for x in measures if "Reminder draft for" in x["sentence"])
        facts = [("function", f"{dep['id']} {dep['name']}"), ("head of function", named(d(), dep["head_id"])),
                 ("open actions", str(len(measures))),
                 ("meet the escalation rule", str(count["meets escalation"]) if count["meets escalation"] else "none"),
                 ("reminder drafts", str(reminders) if reminders else "none"),
                 ("closed actions left out", ", ".join(a["id"] for a in closed) if closed else "none"),
                 ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, measures,
            decision_note="The system sends no reminder and escalates nothing: the head of function decides.")}

    @reg(app, "get", "/remediation/rules", "get_remediation_rules", "Get the remediation rules",
         "Read the remediation rules RX-RA-1 to RX-RA-4, each with its id, title and words: when an action is past due, "
         "when it meets the escalation rule, who gets the reminder, and what is not listed. It judges no action.")
    def get_remediation_rules():
        return listing(list(d().get("ct_remediation_rules", {}).values()),
                       sentence="The remediation rules are RX-RA-1 to RX-RA-4.")

    @reg(app, "get", "/remediation/actions", "list_remediation_actions", "List the remediation actions",
         "List the remediation actions of the issue tracker: id, the function (function_id), title, what it was raised "
         "from (raised_from), owner_id, due_on, due_date_moves, closed_on and status. An action "
         "decided on by decide_remediation_action has its decisions as well, in the list decisions. No filter. It reads only.")
    def list_remediation_actions():
        items = list(d().get("ct_remediation_actions", {}).values())
        return listing(items, sentence=f"The issue tracker holds {plural(len(items), 'remediation action')}.")

    did_p = Path(..., description="The action digest's id, for example RXOD-6101.")

    @reg(app, "get", "/action-digests/{action_digest_id}/review", "get_action_digest_review",
         "Get one action digest with every open action measured",
         "Read one weekly action digest whole, in one call, with every open action of the function measured. First the "
         "digest as opened: the function and the day. Then, under added_by_the_company: the day of the review; the "
         "facts the reply opens with (function, head of function, open actions, meet the escalation rule, reminder "
         "drafts, closed actions left out, status); and measures, one for each open action, each with a standing in "
         "the words of the marks (meets escalation, past due, not yet due), a sentence with the owner, the due date, "
         f"the days past due, whether it meets the escalation rule (more than {ESCALATE_DAYS} days past due, or the due "
         f"date moved {ESCALATE_MOVES} times or more) and, where it is past due, a reminder drafted for the owner, not "
         "sent, and a source. The read changes nothing. An id the system does not hold answers 404 with the id written "
         "out.")
    def get_action_digest_review(action_digest_id: str = did_p):
        return whole(digest_or_404(action_digest_id))

    draft_operations(app, st, path="/action-digests/{action_digest_id}/drafts", id_name="action_digest_id",
                     id_example="RXOD-6101", record_or_404=digest_or_404, field="digest_drafts",
                     label="overdue_action_digests", what="overdue action digest", list_op="list_overdue_action_digests",
                     save_op="save_overdue_action_digest", for_whom="issue manager", marks=MARKS, proposals=PROPOSALS,
                     item_words="an open action of the function", model_name="OverdueActionDigest",
                     unchanged="The remediation actions are unchanged; no reminder is sent, nothing is escalated and no "
                               "due date is moved.")
