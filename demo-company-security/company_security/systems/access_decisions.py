"""Access security, the decisions part: the changes a member of staff makes in this system, and the rules of
who decides. The helper of every change is decisions.py.

An assignment in a privileged access review is kept or removed, an account in an account check is disabled, kept or given
an owner, and a change to an administrator group is let stand or ordered reversed. Each is decided one item at a time and
held in a list on the review or the check. Every gate is the measure of the read the agents use.
"""

from typing import Literal

from fastapi import Path
from pydantic import Field, model_validator

from ..common import Ctx, conflict, reg
from ..seed_access_decisions import REMOVED, SET
from ..seed_access_privileged import STATUS as OPEN_REVIEW
from ..seed_common import long_date, long_time
from ..seed_register import named
from .access_dormant import DRAFTS as CHECK_DRAFTS
from .access_groups import DRAFTS as GROUP_DRAFTS
from .access_privileged import DRAFTS as PACK_DRAFTS
from .decisions import (CLOSING, ClockIfAny, Note, Reason, StaffBody, StaffIdIfAny, Version, authority_read, decide,
                        draft_agrees, measured, must_decide, on_the_day, once, person_or_404, record_or_404, refused_when,
                        saved_draft)
from .shared import join, plural, received_only

END = CLOSING  # "Nothing was changed.", for the three changes
CERTIFIED = "certified"
OPPOSITE = {"added": "removed", "removed": "added"}
BY_PROPOSAL = {"propose keep": "keep", "propose remove": "remove"}


class AssignmentBody(StaffBody):
    draft_version: Version
    decision: Literal["keep", "remove"] = Field(
        ..., description="keep leaves the assignment as it is; remove takes the role from the account.")
    reason: Reason = ""
    note: Note = ""


class AccountBody(StaffBody):
    draft_version: Version
    decision: Literal["name an owner", "disable", "keep"] = Field(
        ..., description="name an owner gives a service account its owner; disable closes the account to sign-ins; keep "
                         "leaves it as it is.")
    owner_id: StaffIdIfAny = Field("", description="The employee id of the new owner, for example EMP-3018. Sent to name an "
                                                   "owner, and only then.")
    reason: Reason = ""
    note: Note = ""

    @model_validator(mode="after")
    def _owner_fits(self):
        if (self.decision == "name an owner") != bool(self.owner_id):
            raise ValueError(f"owner_id: to name an owner needs the owner's employee id, and no other decision takes one. {END}")
        return self


class GroupChangeBody(StaffBody):
    draft_version: Version
    decision: Literal["reverse", "let it stand"] = Field(
        ..., description="reverse orders the opposite change, with an approved ticket for it; let it stand accepts the "
                         "change as made.")
    at: ClockIfAny = Field("", description="The time of day the reversal is ordered, on the company date, written HH:MM: the "
                                           "approval time of its ticket. Sent to reverse, and only then.")
    reason: Reason = ""
    note: Note = ""

    @model_validator(mode="after")
    def _time_fits(self):
        if (self.decision == "reverse") != bool(self.at):
            raise ValueError(f"at: to reverse needs the time of day, and to let it stand takes none. {END}")
        return self


def install(app, ctx: Ctx):
    st = ctx.store
    authority_read(app, st, "access", SET)

    def measures_of(operation_id: str, ident: str) -> list:
        return measured(app, operation_id, ident)["added_by_the_company"]["measures"]

    def decided(record: dict, field: str) -> set:
        return {x["item"] for x in record.get(field, [])}

    def waiting(left: list, one: str) -> str:
        return (f"{plural(len(left), one)} {'waits' if len(left) == 1 else 'wait'} for a decision: {join(left)}." if left
                else f"No {one} waits for a decision.")

    # -------------------------------------------------------------- an assignment under privileged access review

    @reg(app, "post", "/privileged-reviews/{review_id}/assignments/{assignment_id}/decision", "decide_privileged_assignment",
         "Keep or remove one assignment in a privileged access review (change)",
         "Decide on one assignment of the role under a privileged access review, in the name of the member of staff in "
         "decided_by. keep leaves the assignment as it is; remove takes the role from the account at once. The decision is "
         "held on the review under assignment_decisions, once for each assignment, and the review reads certified when "
         "every assignment of its role is decided. By SE-AU-11 the owner of the role decides, and for a service account "
         "the owner of the account; the line manager decides on a role owner's own account, and in place of a role owner who "
         "starts after the company date. reason is needed to go against the proposal of the review; a service account "
         "has none. The decision rests on a saved review pack, "
         "draft_version, and its row on this assignment is compared with the records as they stand. No account is disabled. "
         + refused_when("review or assignment", END, "the assignment is of another role than the review's",
                        "a decision on the assignment is recorded in the review already, or another review removed it",
                        "the person owns the role and starts after the company date (SE-AU-11)",
                        "the person does not hold the decision", "the account is the person's own (SE-AU-1)",
                        "no review pack is saved with that version",
                        "the pack has no row on the assignment, or its mark differs from the records",
                        "the decision goes against the proposal and no reason is given, with the sentence of the review"))
    def decide_privileged_assignment(
            body: AssignmentBody,
            review_id: str = Path(..., description="The privileged access review's id, for example SEPV-8405."),
            assignment_id: str = Path(..., description="The assignment's id, for example SEPA-8542.")):
        with st.lock:
            d = st.data
            reviews, held, removed = d["ac_privileged_reviews"], d["ac_privileged_assignments"], d[REMOVED]
            r = record_or_404(reviews, "privileged access review", review_id, END)
            a = record_or_404({**removed, **held}, "privileged assignment", assignment_id, END)
            person, aid = body.decided_by, a["id"]
            person_or_404(d, person, END)
            if a["role_id"] != r["role_id"]:
                role = d["ac_privileged_roles"][a["role_id"]]
                raise conflict(f"{aid} is an assignment of {role['id']} {role['name']}, and {r['id']} reviews {r['role_id']} "
                               f"{d['ac_privileged_roles'][r['role_id']]['name']}. {END}")
            once(d, r, END, field="assignment_decisions", item=aid)
            if aid in removed:
                raise conflict(f"{aid} was removed on {long_date(a['removed_on'])} in {a['removed_in']}. {END}")
            account = d["ac_accounts"][a["account_id"]]
            service = account["kind"] == "service"
            owner = d["rg_employees"][d["ac_privileged_roles"][r["role_id"]]["owner_id"]]
            to_start = not service and owner["start_date"] > st.settings.company_today.isoformat()
            if to_start and person == owner["id"]:
                raise conflict(f"{named(d, person)} starts on {long_date(owner['start_date'])}, and a person who has not started "
                               f"decides nothing. By SE-AU-11 their line manager decides: {named(d, owner['manager_id'])}. {END}")
            held_as, rule_ids = must_decide(
                d, ("SE-AU-11",), {**a, "holder": account["employee_id"]},
                {} if service else {"holder": f"holds {account['id']}, the account of {aid}"}, person, END,
                roles=("owner of the account",) if service else ("line manager of the owner of the role",) if to_start else None)
            draft = saved_draft(r, "pack_drafts", body.draft_version, "review pack", END)
            measures = measures_of("get_privileged_review_proposals", r["id"])
            draft_agrees(draft, measures, END, item=aid)
            m = next(x for x in measures if x["item"] == aid)
            if BY_PROPOSAL.get(m["standing"], body.decision) != body.decision and not body.reason:
                raise conflict(f"To {body.decision} {aid} goes against the proposal of the review and needs a reason. "
                               f"{m['sentence']} {END}")

            if body.decision == "remove":
                removed[aid] = {**held.pop(aid), "removed_on": st.settings.company_today.isoformat(), "removed_in": r["id"]}
            made = decide(st, r, decision=body.decision, decided_by=person, held_as=held_as, rule_ids=rule_ids,
                          draft_version=body.draft_version, reason=body.reason, note=body.note, field="assignment_decisions",
                          item=aid)
            left = [x["item"] for x in measures if x["item"] not in decided(r, "assignment_decisions")]
            # Another review of the role may have waited for this assignment alone.
            certified = []
            for x in reviews.values():
                if x["role_id"] == r["role_id"] and x["status"] == OPEN_REVIEW and not (
                        {i for i, y in held.items() if y["role_id"] == x["role_id"]} - decided(x, "assignment_decisions")):
                    x["status"] = CERTIFIED
                    certified.append(x["id"])
            st.save()
            what = (f"{account['user_name']} no longer holds the role: {aid} is removed." if body.decision == "remove"
                    else f"{account['user_name']} keeps the role by {aid}.")
            return {"applied": True, "kind": "change", "review_id": r["id"], "assignment_id": aid, "decision": made,
                    "assignment": removed.get(aid) or held[aid], "privileged_access_review": received_only(r, PACK_DRAFTS),
                    "message": f"{what} Decided by {named(d, person)} as {held_as}. {waiting(left, 'assignment')} "
                               + (f"{join(certified)} {'reads' if len(certified) == 1 else 'read'} certified. " if certified
                                  else f"{r['id']} is not certified. ")
                               + "No account is disabled. get_privileged_review_proposals shows it."}

    # -------------------------------------------------------------- an account under account check

    @reg(app, "post", "/account-checks/{check_id}/accounts/{account_id}/decision", "decide_checked_account",
         "Disable an account, keep it, or name its owner (change)",
         "Decide on one account of an account check, in the name of the member of staff in decided_by. disable closes the "
         "account to sign-ins; keep leaves it as it is; name an owner gives a service account the owner in owner_id. The "
         "decision is held on the check under account_decisions, once for each account, and the check stays open. By "
         "SE-AU-12 the identity security engineer decides, and the engineer's line manager on the engineer's own account. "
         "reason is needed to keep an account whose holder has left, and to keep or disable a dormant one: whether it is "
         "still needed. The decision rests on a saved account check list, draft_version, and its row on this account is "
         "compared with the records as they stand. No role and no group membership is changed. owner_id is sent to name an "
         "owner and only then (422). "
         + refused_when("check, account or owner", END, "the account is not in the check",
                        "a decision on the account is recorded in the check already",
                        "the person does not hold the decision",
                        "the account is the person's own, or would be by the owner named (SE-AU-1)",
                        "no account check list is saved with that version",
                        "the list has no row on the account, or its mark differs from the records",
                        "the account is active or already disabled, so nothing is to be decided",
                        "a service account with no owner is disabled or kept before an owner is named (SE-DA-2)",
                        "an owner is named for an account that is not marked no owner",
                        "the owner named is on the leaver list, or starts after the company date",
                        "a reason is needed and none is given"))
    def decide_checked_account(
            body: AccountBody, check_id: str = Path(..., description="The account check's id, for example SEAK-8604."),
            account_id: str = Path(..., description="The account's id, for example SEU-8164.")):
        with st.lock:
            d = st.data
            c = record_or_404(d["ac_account_checks"], "account check", check_id, END)
            account = record_or_404(d["ac_accounts"], "account", account_id, END)
            person, aid = body.decided_by, account["id"]
            person_or_404(d, person, END)
            if body.owner_id:
                person_or_404(d, body.owner_id, END)
            if aid not in c["account_ids"]:
                raise conflict(f"{aid} {account['user_name']} is not in {c['id']}, which covers {c['scope']}: "
                               f"{join(c['account_ids'])}. {END}")
            once(d, c, END, field="account_decisions", item=aid)
            service = account["kind"] == "service"
            held_as, rule_ids = must_decide(
                d, ("SE-AU-12",), {"holder": None if service else account["employee_id"], "owner": body.owner_id},
                {"holder": f"holds {aid}, the account under check", "owner": f"is the owner named for {aid}"}, person, END)
            draft = saved_draft(c, "check_drafts", body.draft_version, "account check list", END)
            measures = measures_of("get_account_check_accounts", c["id"])
            draft_agrees(draft, measures, END, item=aid)
            m = next(x for x in measures if x["item"] == aid)
            stands, said = m["standing"], m["sentence"]
            if stands in ("active", "already disabled"):
                raise conflict(f"{aid} is {stands}, and nothing is to be decided on it. {said} {END}")
            if stands == "no owner" and body.decision != "name an owner":
                raise conflict(f"By SE-DA-2 a service account needs a new owner before anything else is done. {said} {END}")
            if stands != "no owner" and body.decision == "name an owner":
                raise conflict(f"An owner is named only for a service account marked no owner, and {aid} is marked {stands}. "
                               f"{said} {END}")
            gone = next((x for x in d["ac_leavers"].values() if x["employee_id"] == body.owner_id), None)
            if gone:
                raise conflict(f"{named(d, body.owner_id)} left on {long_date(gone['left_on'])} ({gone['id']}), and by SE-DA-2 "
                               f"a service account whose owner is on the leaver list has no owner. {END}")
            starts = d["rg_employees"][body.owner_id]["start_date"] if body.owner_id else ""
            if starts > st.settings.company_today.isoformat():
                raise conflict(f"{named(d, body.owner_id)} starts on {long_date(starts)}, and a service account is not given to a "
                               f"person who has not started. {END}")
            if not body.reason and (stands == "dormant" or body.decision == "keep"):
                why = ("ask the holder or owner whether it is still needed, and give the answer" if stands == "dormant"
                       else "its holder has left")
                raise conflict(f"To {body.decision} {aid} needs a reason: {why}. {said} {END}")

            if body.decision == "disable":
                account["enabled"] = False
                what = f"{aid} {account['user_name']} is disabled."
            elif body.decision == "keep":
                what = f"{aid} {account['user_name']} is kept as it is."
            else:
                account["employee_id"] = body.owner_id
                what = f"{aid} {account['user_name']} is owned by {named(d, body.owner_id)}."
            made = decide(st, c, decision=body.decision, decided_by=person, held_as=held_as, rule_ids=rule_ids,
                          draft_version=body.draft_version, reason=body.reason, note=body.note, field="account_decisions",
                          item=aid, **({"owner_id": body.owner_id} if body.owner_id else {}))
            left = [x["item"] for x in measures if x["standing"] not in ("active", "already disabled")
                    and x["item"] not in decided(c, "account_decisions")]
            return {"applied": True, "kind": "change", "check_id": c["id"], "account_id": aid, "decision": made,
                    "account": dict(account), "account_check": received_only(c, CHECK_DRAFTS),
                    "message": f"{what} Decided by {named(d, person)} as {held_as}. {waiting(left, 'account')} {c['id']} stays "
                               "open, and no role or group membership is changed. get_account_check_accounts shows it."}

    # -------------------------------------------------------------- a change to an administrator group

    @reg(app, "post", "/group-change-reviews/{review_id}/changes/{change_id}/decision", "decide_group_change",
         "Let an administrator group change stand, or order it reversed (change)",
         "Decide on one change to an administrator group in the window of a group change review, in the name of the member "
         "of staff in decided_by. let it stand accepts the change as made; reverse orders the opposite change, with an "
         "approved access ticket for it, approved at the time in at. The group itself is not changed: the reversal is made "
         "by an administrator, and then matches its ticket. The decision is held on the review under change_decisions, "
         "once for each change, and the review stays open. By SE-AU-13 the identity security engineer decides, and the "
         "engineer's line manager on a change the engineer's own account made or is the member of. reason is needed to let "
         "a change stand that is not marked matched, and to reverse one that is. The decision rests on a saved group "
         "change list, draft_version, and its row on this change is compared with the records as they stand. at is sent to "
         "reverse and only then (422). "
         + refused_when("review or group change", END, "the change is outside the review's window",
                        "the group is not an administrator group (SE-GC-1)",
                        "a decision on the change is recorded already, in this review or another",
                        "the person does not hold the decision",
                        "the person's own account made the change or is the member (SE-AU-1)",
                        "no group change list is saved with that version",
                        "the list has no row on the change, or its mark differs from the records",
                        "a reason is needed and none is given, with the sentence of the review"))
    def decide_group_change(
            body: GroupChangeBody,
            review_id: str = Path(..., description="The group change review's id, for example SEGR-8704."),
            change_id: str = Path(..., description="The group change's id, for example SEGC-8741.")):
        with st.lock:
            d = st.data
            r = record_or_404(d["ac_group_change_reviews"], "group change review", review_id, END)
            c = record_or_404(d["ac_group_changes"], "group change", change_id, END)
            person, cid = body.decided_by, c["id"]
            person_or_404(d, person, END)
            group, accounts = d["ac_groups"][c["group_id"]], d["ac_accounts"]
            if not r["window_from"] <= c["at"][:10] <= r["window_to"]:
                raise conflict(f"{cid} was made on {long_time(c['at'])}, outside the window of {r['id']}, "
                               f"{long_date(r['window_from'])} to {long_date(r['window_to'])}. {END}")
            if not group["administrator"]:
                raise conflict(f"{cid} is a change to {group['id']} {group['name']}, which is not an administrator group, and "
                               f"by SE-GC-1 it is not reviewed. {END}")
            for x in d["ac_group_change_reviews"].values():  # two reviews may cover the same day
                once(d, x, END, field="change_decisions", item=cid)
            member, maker = accounts[c["account_id"]], accounts[c["made_by"]]
            held_as, rule_ids = must_decide(
                d, ("SE-AU-13",), {"member": member["employee_id"], "maker": maker["employee_id"]},
                {"member": f"holds {member['id']}, the account {c['action']} in {cid}",
                 "maker": f"holds {maker['id']}, the account that made {cid}"}, person, END)
            draft = saved_draft(r, "review_drafts", body.draft_version, "group change list", END)
            measures = measures_of("get_group_change_review_changes", r["id"])
            draft_agrees(draft, measures, END, item=cid)
            m = next(x for x in measures if x["item"] == cid)
            if not body.reason and (m["standing"] == "matched") == (body.decision == "reverse"):
                raise conflict(f"To {'reverse ' + cid if body.decision == 'reverse' else 'let ' + cid + ' stand'} needs a "
                               f"reason, as it is marked {m['standing']}. {m['sentence']} {END}")

            ticket = None
            if body.decision == "reverse":
                tickets = d["ac_access_tickets"]
                tid = st.next_free("access ticket", 901, tickets, lambda n: f"SEKT-{n}")
                ticket = tickets[tid] = {"id": tid, "group_id": group["id"], "account_id": member["id"],
                                         "action": OPPOSITE[c["action"]], "approved_by": person,
                                         "approved_at": on_the_day(st, body.at), "status": "approved", "reverses": cid}
                what = (f"{cid} is ordered reversed: {tid} asks for {member['user_name']} to be {ticket['action']} "
                        f"{'to' if ticket['action'] == 'added' else 'from'} {group['id']} {group['name']}, approved on "
                        f"{long_time(ticket['approved_at'])}.")
            else:
                what = f"{cid} stands as made."
            made = decide(st, r, decision=body.decision, decided_by=person, held_as=held_as, rule_ids=rule_ids,
                          draft_version=body.draft_version, reason=body.reason, note=body.note, field="change_decisions",
                          item=cid, **({"ticket_id": ticket["id"]} if ticket else {}))
            settled = {i for x in d["ac_group_change_reviews"].values() for i in decided(x, "change_decisions")}
            left = [x["item"] for x in measures if x["item"] not in settled]
            return {"applied": True, "kind": "change", "review_id": r["id"], "change_id": cid, "decision": made,
                    "access_ticket": ticket, "group_change_review": received_only(r, GROUP_DRAFTS),
                    "message": f"{what} Decided by {named(d, person)} as {held_as}. {waiting(left, 'change')} {r['id']} stays "
                               "open, and the members of the group are unchanged. get_group_change_review_changes shows the "
                               "decision."}
