"""Identity, the decisions part: the changes a member of staff makes in this system, and the rules of who decides. The
helper of every change is decisions.py.

An access request is approved or refused by its approvers, one approval at a time, and then granted by the identity
administrator, which adds the group membership. In an access review the owner of the business system keeps or removes one
holding at a time. Every gate is the measure of the read the agents use.
"""

from typing import ClassVar, Literal

from fastapi import Path
from pydantic import Field

from ..common import Ctx, conflict, not_found, reg
from ..seed_common import long_date, long_time
from ..seed_identity import group_of
from ..seed_identity_decisions import GRANTED, SET
from ..seed_register import named
from .decisions import (Note, Reason, StaffBody, Version, authority_read, authority_rules, decide, draft_agrees, holders,
                        measured, must_hold, not_own, once, person_or_404, record_or_404, refused_when, saved_draft)
from .identity_access import DRAFTS as REQUEST_DRAFTS
from .identity_reviews import DRAFTS as REVIEW_DRAFTS
from .shared import join, plural, received_only

REQUEST_END = "Nothing was changed."
GRANT_END = "Nothing was granted."
HOLDING_END = "Nothing was changed."
END_OF_DAY = "18:00"  # the company has a date and no clock: an approval is held at the end of the working day
ASKED_FOR = {"sensitive": ("line manager", "business system owner"), "privileged": ("line manager", "IT manager")}
SETTLED = ("met", "does not apply")


class ApprovalBody(StaffBody):
    reason_needed_to: ClassVar[tuple] = ("refuse",)
    approval_as: Literal["line manager", "business system owner", "IT manager"] = Field(
        ..., description="The role the person decides in. One person who holds two roles gives one approval for each.")
    decision: Literal["approve", "refuse"] = Field(..., description="approve adds this approval; refuse ends the request.")
    reason: Reason = ""
    note: Note = ""


class GrantBody(StaffBody):
    draft_version: Version
    note: Note = ""


class HoldingBody(StaffBody):
    draft_version: Version
    decision: Literal["keep", "remove"] = Field(
        ..., description="keep leaves the account in the group; remove takes it out of the group.")
    reason: Reason = ""


def install(app, ctx: Ctx):
    st = ctx.store
    authority_read(app, st, "identity", SET)

    def role_of(rule_id: str, record: dict, person: str, closing: str, own: dict, words: dict, roles=None) -> str:
        """The role the person decides in, or 409. `own` holds the people the decision is about and `words` what each
        is to it. One who holds the decision as a rule hears that it is their own, and who holds it in their place."""
        d = st.data
        rule = authority_rules(d)[rule_id]
        others = [h for h in holders(d, rule, record, roles) if h["employee_id"] != person]
        lead, = holders(d, authority_rules(d)["IT-AU-4"], record, ("IT compliance lead",))
        instead = (f"By {rule_id} the decision is held by the {others[0]['as']}, {named(d, others[0]['employee_id'])}."
                   if others else f"The rules name no one in their place: the {lead['as']}, "
                                  f"{named(d, lead['employee_id'])}, settles who decides.")
        if person in [h["employee_id"] for h in holders(d, rule, record)]:
            not_own(d, own, words, person, closing, instead)
        role = must_hold(d, rule_id, record, person, closing, roles)
        not_own(d, own, words, person, closing, instead)
        return role

    def own_words(r: dict) -> dict:
        return {"for": f"is the person {r['id']} is for", "asked_by": f"asked for {r['id']}"}

    def group_words(gid: str) -> str:
        return f"{gid} {group_of(st.data, gid)['name']}"

    def measures_of(operation_id: str, ident: str) -> list:
        return measured(app, operation_id, ident)["added_by_the_company"]["measures"]

    # -------------------------------------------------------------- an access request

    rid_p = Path(..., description="The access request's id, for example ARQ-6008.")

    @reg(app, "post", "/access-requests/{access_request_id}/approvals", "record_access_approval",
         "Approve or refuse an access request as one of its approvers (change)",
         "Give one approval to an access request, or refuse the request whole, in the name of the member of staff in "
         "decided_by. approval_as says in which role: line manager, for every request; business system owner, for a "
         "sensitive group; IT manager, for a privileged group. The register and the group say who holds the role, by "
         "IT-AU-2. approve adds that approval, held at 18:00 on the company date, as the company has no clock; it grants "
         "nothing. refuse ends the request with the status refused, and needs a reason of at least 10 characters (422 without "
         "one). The answer gives the decision, the request, and a message with the access rules that still stand open. "
         + refused_when("access request", REQUEST_END, "the request is refused or granted already",
                        "the approval in that role is on the request already",
                        "the group asks for no approval in that role", "the person does not hold the role",
                        "the access is for the person or the person asked for it (IT-AU-1)"))
    def record_access_approval(body: ApprovalBody, access_request_id: str = rid_p):
        with st.lock:
            d = st.data
            r = record_or_404(d["id_access_requests"], "access request", access_request_id, REQUEST_END)
            person, role = body.decided_by, body.approval_as
            person_or_404(d, person, REQUEST_END)
            once(d, r, REQUEST_END)
            held = {h["employee_id"] for h in holders(d, authority_rules(d)["IT-AU-2"], r, (role,))}
            given = next((x for x in r["approvals"] if x["as"] == role and x["by"] in held), None)
            if given:
                raise conflict(f"The approval as {role} is already on {r['id']}, by {named(d, given['by'])} on "
                               f"{long_time(given['at'])}. {REQUEST_END}")
            sensitivity = group_of(d, r["group_id"])["sensitivity"]
            asked_for = ASKED_FOR.get(sensitivity, ("line manager",))
            if role not in asked_for:
                raise conflict(f"{group_words(r['group_id'])} is a {sensitivity} group, and IT-AU-2 asks for no approval as "
                               f"{role}: it asks for {join('the ' + x for x in asked_for)}. {REQUEST_END}")
            role_of("IT-AU-2", r, person, REQUEST_END, r, own_words(r), roles=(role,))
            if body.decision == "refuse":
                r["status"] = "refused"
                made = decide(st, r, decision="refuse", decided_by=person, held_as=role, rule_ids=["IT-AU-2"],
                              reason=body.reason, note=body.note)
                said = (f"{r['id']} is refused by {named(d, person)} as {role}, and the request is closed. No access is "
                        "granted.")
            else:
                at = f"{st.settings.company_today.isoformat()}T{END_OF_DAY}"
                made = decide(st, r, decision="approve", decided_by=person, held_as=role, rule_ids=["IT-AU-2"],
                              reason=body.reason, note=body.note, field="approvals", one_of_several=True, by=person, at=at)
                still = [m for m in measures_of("get_access_request_review", r["id"]) if m["standing"] not in SETTLED]
                said = (f"The approval of {named(d, person)} as {role} is on {r['id']}. "
                        + (f"Still open: {join(m['item'] + ' ' + m['standing'] for m in still)}. " if still
                           else "Every access rule is met. ")
                        + "No access is granted: IT-AU-3 says who grants it.")
            return {"applied": True, "kind": "change", "access_request_id": r["id"], "decision": made,
                    "access_request": received_only(r, REQUEST_DRAFTS),
                    "message": f"{said} get_access_request_review shows it."}

    @reg(app, "post", "/access-requests/{access_request_id}/grant", "grant_access_request",
         "Grant the access of an approved request (change)",
         "Grant an access request in the name of the member of staff in decided_by: the account becomes a member of the "
         "group, and the request is closed with the status granted. By IT-AU-3 the identity administrator grants; the IT "
         "manager grants what is for the identity administrator or what the identity administrator asked for. The grant "
         "rests on a saved access request preparation, draft_version, and each of its rows is compared with the records as "
         "they stand. It adds no approval. "
         + refused_when("access request", GRANT_END, "the request is refused or granted already",
                        "the person does not hold the decision",
                        "the access is for the person or the person asked for it (IT-AU-1)",
                        "no preparation is saved with that version",
                        "a row of the preparation differs from the records, is missing or is on nothing measured",
                        "a rule of IT-AR-1 to IT-AR-7 is not met, missing or silent, with the sentence of the review"))
    def grant_access_request(body: GrantBody, access_request_id: str = rid_p):
        with st.lock:
            d = st.data
            r = record_or_404(d["id_access_requests"], "access request", access_request_id, GRANT_END)
            person = body.decided_by
            person_or_404(d, person, GRANT_END)
            once(d, r, GRANT_END)
            administrators = [h["employee_id"] for h in holders(d, authority_rules(d)["IT-AU-3"], r)]
            theirs = r["for"] in administrators or r["asked_by"] in administrators
            role = role_of("IT-AU-3", r, person, GRANT_END, r, own_words(r), roles=("IT manager",) if theirs else None)
            draft = saved_draft(r, "preparation_drafts", body.draft_version, "access request preparation", GRANT_END)
            measures = measures_of("get_access_request_review", r["id"])
            draft_agrees(draft, measures, GRANT_END)
            for m in measures:
                if m["standing"] not in SETTLED:
                    raise conflict(f"{m['item']} is {m['standing'].replace('rules silent', 'silent')} on {r['id']}: "
                                   f"{m['sentence']} {GRANT_END}")
            taken = {i for held in d.values() if isinstance(held, dict) for i in held}
            mid = st.next_free("membership", 19101, taken, lambda n: f"MBR-{n}")
            membership = {"id": mid, "account_id": r["account_id"], "group_id": r["group_id"],
                          "added_on": st.settings.company_today.isoformat(), "added_by": "an approved access request",
                          "access_request_id": r["id"]}
            d[GRANTED][mid] = membership
            r["status"] = "granted"
            made = decide(st, r, decision="grant", decided_by=person, held_as=role, rule_ids=["IT-AU-3"],
                          draft_version=body.draft_version, note=body.note, membership_id=mid)
            return {"applied": True, "kind": "change", "access_request_id": r["id"], "decision": made,
                    "membership": membership, "access_request": received_only(r, REQUEST_DRAFTS),
                    "message": f"{r['id']} is granted by {named(d, person)}: {r['account_id']} of {named(d, r['for'])} is a "
                               f"member of {group_words(r['group_id'])}, {mid}. No approval is added and no other access is "
                               "changed. get_directory_account shows the group, and get_access_request_review the request."}

    # -------------------------------------------------------------- a holding under access review

    @reg(app, "post", "/access-reviews/{access_review_id}/holdings/{account_id}/decision", "decide_access_holding",
         "Keep or remove one access in an access review (change)",
         "Decide on one account that holds the group of an access review, in the name of the member of staff in "
         "decided_by. keep leaves the access as it is; remove takes the account out of the group at once. The decision is "
         "held on the review under holding_decisions, once for each account, and the review is not signed off by it. By "
         "IT-AU-4 the owner of the business system decides; the IT manager on the owner's own access; the IT compliance "
         "lead where the access review rules are silent. The decision rests on a saved access review preparation, "
         "draft_version, and its row on this account is compared with the records as they stand. "
         + refused_when("access review, or the review no such account among those that hold its group,", HOLDING_END,
                        "a decision on the account is recorded in the review already",
                        "the access is the person's own (IT-AU-1)", "the person does not hold the decision",
                        "no preparation is saved with that version",
                        "the preparation has no row on the account, or its mark differs from the records",
                        "no reason is given to keep an access marked for the owner, or to decide where the rules are silent"))
    def decide_access_holding(
            body: HoldingBody, access_review_id: str = Path(..., description="The access review's id, for example UAR-6407."),
            account_id: str = Path(..., description="The account that holds the group, for example ADM-3604.")):
        with st.lock:
            d = st.data
            r = record_or_404(d["id_access_reviews"], "access review", access_review_id, HOLDING_END)
            aid, person, gid = account_id.strip().upper(), body.decided_by, r["group_id"]
            measures = measures_of("get_access_review_holdings", r["id"])
            m = next((x for x in measures if x["item"] == aid), None)
            decided = {x["item"] for x in r.get("holding_decisions", [])}
            if m is None and aid not in decided:
                raise not_found("holding", aid, f"No account with that id holds {group_words(gid)}, the group of {r['id']}. "
                                                f"{HOLDING_END}")
            person_or_404(d, person, HOLDING_END)
            once(d, r, HOLDING_END, field="holding_decisions", item=aid)
            account = next(held[aid] for name, held in sorted(d.items()) if name.startswith("id_accounts") and aid in held)
            roles = {"rules silent": ("IT compliance lead",), "for the IT manager": ("IT manager",)}.get(m["standing"])
            role = role_of("IT-AU-4", r, person, HOLDING_END,
                           {"holder": account.get("employee_id") or account.get("owner_id")},
                           {"holder": f"holds {aid}, the access under review"}, roles)
            draft = saved_draft(r, "preparation_drafts", body.draft_version, "access review preparation", HOLDING_END)
            draft_agrees(draft, measures, HOLDING_END, item=aid)
            silent = m["standing"] == "rules silent"
            if not body.reason and (silent or (body.decision == "keep" and m["standing"] == "for the owner")):
                why = "the access review rules are silent on it" if silent else "it is marked for the owner's decision"
                raise conflict(f"To {body.decision} the access of {aid} needs a reason, as {why}: {m['sentence']} "
                               f"{HOLDING_END}")
            found = [(held, i) for name, held in sorted(d.items()) if name.startswith("id_memberships")
                     for i, x in held.items() if x["account_id"] == aid and x["group_id"] == gid]
            memberships = [dict(held[i]) for held, i in found]
            if body.decision == "remove":
                for held, i in found:
                    del held[i]
            made = decide(st, r, decision=body.decision, decided_by=person, held_as=role, rule_ids=["IT-AU-4"],
                          draft_version=body.draft_version, reason=body.reason, field="holding_decisions", item=aid,
                          memberships=memberships)
            left = [x["item"] for x in measures if x["item"] not in decided | {aid}]
            what = (f"{aid} is taken out of {group_words(gid)}: {join(x['id'] for x in memberships)} is removed."
                    if body.decision == "remove" else f"{aid} keeps {group_words(gid)}. No access is changed.")
            return {"applied": True, "kind": "change", "access_review_id": r["id"], "account_id": aid, "decision": made,
                    "access_review": received_only(r, REVIEW_DRAFTS),
                    "message": f"{what} Decided by {named(d, person)} as {role} on "
                               f"{long_date(made['decided_on'])}. " + (
                                   f"{plural(len(left), 'holding')} of {r['id']} {'waits' if len(left) == 1 else 'wait'} for "
                                   f"a decision: {join(left)}. " if left else f"Every holding of {r['id']} is decided. ")
                               + "The review is not signed off. get_access_review_holdings shows the decision, and "
                                 "get_directory_account the groups of the account."}
