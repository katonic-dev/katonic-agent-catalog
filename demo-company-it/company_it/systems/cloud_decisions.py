"""Cloud, the decisions part: the changes a member of staff makes in this system, and the rules of who decides. The
helper of every change is decisions.py.

decide_commitment_proposal buys the commitment of a proposal or refuses it, and sign_off_showback_run signs a showback
run off. Each rests on a saved draft of the agent of its record and on the system's own read of it, called when the
change is made. The cloud provider is simulated, and so is the purchase.
"""

from typing import ClassVar, Literal

from fastapi import Path
from pydantic import Field

from ..common import Ctx, conflict, reg
from ..seed_cloud_commitments import TERM_DAYS, commitment
from ..seed_cloud_decisions import SET
from ..seed_common import long_date, usd
from ..seed_register import named
from .decisions import (Note, Reason, StaffBody, Version, authority_read, authority_rules, decide, draft_agrees, holders,
                        measured, must_hold, once, person_or_404, record_or_404, refused_when, saved_draft)
from .shared import plural, received_only

NOT_BOUGHT = "Nothing was bought."
NOT_SIGNED = "Nothing was changed."
FINANCE, CHIEF = "IT finance manager", "chief financial officer"


class CommitmentDecision(StaffBody):
    reason_needed_to: ClassVar[tuple] = ("refuse",)
    draft_version: Version
    decision: Literal["approve", "refuse"] = Field(..., description="approve or refuse.")
    reason: Reason = Field("", description="Why, in at least 10 characters. Needed to refuse.")


class ShowbackSignOff(StaffBody):
    draft_version: Version
    note: Note = ""


def install(app, ctx: Ctx):
    st = ctx.store
    authority_read(app, st, "cloud", SET)

    @reg(app, "post", "/commitment-proposals/{commitment_proposal_id}/decision", "decide_commitment_proposal",
         "Approve or refuse a commitment to the cloud provider (change)",
         "Decide on one commitment proposal (IT-AU-51). Below USD 10,000.00 the approval of the IT finance manager buys the "
         "commitment. From USD 10,000.00 on, exactly that included, the chief financial officer approves it as well, in "
         "either order: the first approval is kept in approvals and nothing is bought until the second. The last approval "
         "puts the commitment on file for the units and the cost the system works out, from the company date for 12 months; "
         "the caller gives neither. Either of the two may refuse, with a reason, and that ends the proposal: a refusal with "
         "no reason answers 422. The decision is kept on the proposal, and list_cloud_commitments lists what is bought. The "
         "provider is simulated: nothing real is bought or paid. "
         + refused_when("commitment proposal", NOT_BOUGHT,
                        "the proposal is decided, or the person has approved it already",
                        "the person is not one of those who decide at this cost: the chief financial officer is not asked "
                        "below USD 10,000.00",
                        "no commitment purchase brief with that version is saved on the proposal, or it does not show the "
                        "standings the records show",
                        "to approve, the commitment rules are silent on the proposal",
                        "to approve, no unit is left to commit"))
    def decide_commitment_proposal(
            body: CommitmentDecision,
            commitment_proposal_id: str = Path(..., description="The commitment proposal's id, for example CCP-8608.")):
        with st.lock:
            d, who, end = st.data, body.decided_by, NOT_BOUGHT
            r = record_or_404(d["cl_commitment_proposals"], "commitment proposal", commitment_proposal_id, end)
            person_or_404(d, who, end)
            once(d, r, end)
            first = next(iter(r.get("approvals", [])), None)
            if first and first["decided_by"] == who:
                raise conflict(f"{named(d, who)} approved {r['id']} on {long_date(first['decided_on'])}, and nobody gives two "
                               f"approvals. It is {r['status']}. {end}")
            added = measured(app, "get_commitment_proposal_review", r["id"])["added_by_the_company"]
            units, cost = added["units_to_commit"], added["cost"]
            rule = authority_rules(d)["IT-AU-51"]
            limit = rule["limit"]["usd"]
            both = bool(first) or cost >= limit
            roles = (FINANCE, CHIEF) if both else (FINANCE,)
            why = end
            if not both and any(h["employee_id"] == who for h in holders(d, rule, r, (CHIEF,))):
                price = f"The commitment costs {usd(cost)}" if units else "There is nothing to commit"
                why = f"{price}, and the {CHIEF} is asked only from {usd(limit)}. {end}"
            held_as = must_hold(d, "IT-AU-51", r, who, why, roles)
            draft = saved_draft(r, "commitment_brief_drafts", body.draft_version, "commitment purchase brief", end)
            draft_agrees(draft, added["measures"], end)
            approve = body.decision == "approve"
            if approve:
                for standing in ("rules silent", "nothing to commit"):
                    for m in added["measures"]:
                        if m["standing"] == standing:
                            raise conflict(f"{m['sentence']} ({m['item']}) {end}")
            made = dict(decision=body.decision, decided_by=who, held_as=held_as, rule_ids=["IT-AU-51", "IT-CM-5"],
                        draft_version=draft["version"], reason=body.reason)
            bought = None
            what = f"{plural(units, 'unit')} of {r['size']} in {added['account']}"
            if approve:
                made |= {"units": units, "cost": cost}
            if approve and both and not first:
                other = CHIEF if held_as == FINANCE else FINANCE
                r["status"] = f"awaiting the {other}"
                decision = decide(st, r, field="approvals", one_of_several=True, **made)
                message = (f"{named(d, who)} approves {r['id']}: {what} for {usd(cost)}. From {usd(limit)} on, the {other} "
                           f"approves it as well (IT-AU-51), so it waits and nothing is bought yet. "
                           "get_commitment_proposal_review shows the approval.")
            elif approve:
                taken = {i for held in d.values() if isinstance(held, dict) for i in held}
                cid = st.next_free("cl_commitment", 1, taken, lambda n: f"CMT-{n}")
                bought = commitment(st.settings.company_today, cid, r["cloud_account_id"], r["size"], units, 0, TERM_DAYS)
                d["cl_commitments"][cid] = bought
                r["status"] = "bought"
                if first:
                    decide(st, r, field="approvals", one_of_several=True, **made)
                decision = decide(st, r, commitment_id=cid, **made)
                message = (f"{cid} is bought: {what} for {usd(cost)}, until {long_date(bought['ends_on'])}. No resource is "
                           "changed, and the provider is simulated, so nothing real is paid. list_cloud_commitments lists it, "
                           "and get_commitment_proposal_review takes its units off every proposal for the same account and "
                           "size.")
            else:
                r["status"] = "refused"
                decision = decide(st, r, **made)
                message = (f"{r['id']} is refused by {named(d, who)}. Nothing is bought, and the commitments held are "
                           "unchanged. get_commitment_proposal_review shows the decision.")
            return {"applied": True, "kind": "change", "commitment_proposal_id": r["id"], "decision": decision,
                    "proposal": received_only(r, {"commitment_brief_drafts": "commitment_purchase_briefs"}),
                    "commitment": bought, "message": message}

    @reg(app, "post", "/showback-runs/{showback_run_id}/sign-off", "sign_off_showback_run",
         "Sign off a showback run (change)",
         "Sign one showback run off, in the name of the IT finance manager (IT-AU-52). The decision is kept on the run and "
         "its status is signed off. No cost is moved, no tag is changed and no one is told. Untagged cost above 5% of the "
         "bill does not stop it: it is for the owner of the account to tag before the next report, and the message says so. "
         + refused_when("showback run", NOT_SIGNED,
                        "the run is signed off already",
                        "the person is not the IT finance manager",
                        "no showback report with that version is saved on the run, or it does not show the standings the "
                        "records show",
                        "the showback rules are silent on a cost",
                        "a tag names no cost centre of the register (IT-SB-4)"))
    def sign_off_showback_run(
            body: ShowbackSignOff,
            showback_run_id: str = Path(..., description="The showback run's id, for example CSB-8806.")):
        with st.lock:
            d, who, end = st.data, body.decided_by, NOT_SIGNED
            r = record_or_404(d["cl_showback_runs"], "showback run", showback_run_id, end)
            person_or_404(d, who, end)
            once(d, r, end)
            held_as = must_hold(d, "IT-AU-52", r, who, end)
            draft = saved_draft(r, "showback_drafts", body.draft_version, "showback report", end)
            added = measured(app, "get_showback_run_review", r["id"])["added_by_the_company"]
            draft_agrees(draft, added["measures"], end)
            for standing in ("rules silent", "tag not valid"):
                for m in added["measures"]:
                    if m["standing"] == standing:
                        raise conflict(f"{m['sentence']} {end}")
            r["status"] = "signed off"
            decision = decide(st, r, decision="sign off", decided_by=who, held_as=held_as, rule_ids=["IT-AU-52", "IT-SB-4"],
                              draft_version=draft["version"], note=body.note, bill=added["bill"])
            above = " ".join(m["sentence"] for m in added["measures"] if m["standing"] == "untagged above the limit")
            message = (f"{r['id']}, {added['account']} for {added['month']}, is signed off by {named(d, who)}: a bill of "
                       f"{usd(added['bill'])}. No cost is moved, no tag is changed and no one is told. "
                       f"{'Left for the owner of the account: ' + above + ' ' if above else ''}"
                       "get_showback_run_review shows the decision.")
            return {"applied": True, "kind": "change", "showback_run_id": r["id"], "decision": decision,
                    "run": received_only(r, {"showback_drafts": "showback_reports"}), "message": message}
