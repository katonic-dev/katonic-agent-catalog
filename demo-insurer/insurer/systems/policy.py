"""Policy administration: policies with their schedules and endorsements, and the policy wordings with numbered clauses."""

from __future__ import annotations

from ..company import C

from datetime import date

from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field

from ..common import Ctx, ForgivingModel, conflict, listing, make_subapp, not_found, paged, reg
from ..lifecycle import (cancel_policy as apply_cancellation, interested_parties, measure_delinquency, open_delinquency, account_of_policy,
                         reinstate_policy as apply_reinstatement, reinstatement_position, told_to)
from ..seed_policy import cover_on, long_date, return_premium, schedule_on

KEY = "policy"
TITLE = "Policy administration"
LINE = ("Policies with their schedules and endorsements, the transactions on each policy (new business, endorsement, "
        "renewal, cancellation, reinstatement), and the policy wordings with numbered clauses.")

REFUND_METHOD = Literal["pro_rata", "short_rate", "flat"]


INSURER_REASONS = ("non_payment", "underwriting_reasons", "misrepresentation")   # the reasons only the insurer cancels for


class CancelPolicy(ForgivingModel):
    reason: Literal["insured_request", "non_payment", "underwriting_reasons", "misrepresentation", "risk_no_longer_exists"] = Field(
        ..., description="Why the policy is cancelled. non_payment is accepted only when the billing system's notice of "
                         "cancellation has run out; the billing system's own cancel_policy_for_non_payment does the same change.")
    source: Literal["insured", "insurer"] = Field(..., description="Who asked for the cancellation: the policyholder or the insurer.")
    effective_date: str = Field(..., description="The date cover ends, as YYYY-MM-DD. Cover ends at the start of this day.")
    refund_method: REFUND_METHOD = Field(
        ..., description="How the return premium is worked out: pro_rata returns the whole unearned premium; short_rate keeps "
                         "10 percent of the unearned premium of the cover that ran, and leaves out of that the premium, added or "
                         "returned, of an endorsement that had not started by the cancellation date (no return premium is below "
                         "zero, so a reduction that had not started and returns more than that 90 percent gives 0.00); flat "
                         "cancels from the first "
                         "day of the period and returns everything charged for the period. short_rate is for a cancellation the "
                         "policyholder asks for, on any day but the first.")
    cancelled_by: str = Field(..., min_length=1, description="The person who cancels the policy.")


class ReinstatePolicy(ForgivingModel):
    reason: Literal["payment_received", "cancelled_in_error", "underwriter_decision"] = Field(
        ..., description="Why the policy is reinstated. payment_received is checked against rule BR-8 of the billing rules.")
    reinstated_by: str = Field(..., min_length=1, description="The person who reinstates the policy.")


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE,
                      description="This system holds the insurer's policies (holder, period, status, schedule, endorsements) and the "
                                  "policy wordings, each as a list of numbered clauses. It also holds the transactions on each "
                                  "policy: every policy is changed only by a transaction, and cancel_policy and "
                                  "reinstate_policy are changes for a named person.")
    st = ctx.store
    d = lambda: st.data
    pol_p = Path(..., description="Policy id, for example POL-2001.")

    def policy_or_404(i):
        p = d()["policies"].get(i)
        if not p:
            raise not_found("policy", i, "Use search_policies with the holder's name to find the id.")
        return p

    def summary(p):
        return {k: p[k] for k in ("policy_id", "product", "holder", "address", "status", "period_start", "period_end", "wording_id")}

    @reg(app, "get", "/policies", "search_policies", "Search policies by holder or address",
         "Find policies by the holder's name or the insured address. Any word of the text may match, in any order, so a name with one "
         "word misspelt is still found. With no text, every policy is listed. Each row gives the policy id, product (private_motor or "
         "home), holder, address, status (in_force, lapsed or cancelled), the policy period and the wording id. Check a row's holder and "
         "address against what you were told before you rely on it.")
    def search_policies(text: str | None = Query(None, description="Words from the holder's name or the address, for example Stannaway "
                                                                   "or Otterburn Gardens. Leave empty to list every policy.")):
        words = [w.lower() for w in (text or "").replace(",", " ").split() if len(w) > 2]
        rows = []
        for p in d()["policies"].values():
            hay = f"{p['holder']} {p['address']} {p['policy_id']}".lower()
            if not words or any(w in hay for w in words):
                rows.append(summary(p))
        return listing(rows, searched_for=text or "")

    @reg(app, "get", "/policies/{policy_id}", "get_policy", "Get one policy",
         "Read one policy in full: holder, address, product, status with a note on why it is lapsed or cancelled, the policy period, the "
         "wording id and version, the schedule (the insured vehicle or home, sums insured, the deductible, named drivers, listed items, "
         "limits worked out from the sums insured, and any interested party such as a lender) and every endorsement with its id, "
         "title, effective date and text. An endorsement changes the wording for this policy. `schedule` is the schedule at the "
         "start of the policy period. An endorsement with a `changes` part changes the schedule from its effective date: "
         "`schedule_as_it_stands` is the schedule on the day of reading, `read_on`, with every such change in effect by then. "
         "For the schedule on another date use `get_policy_as_it_stands_on_date` of the servicing system.")
    def get_policy(policy_id: str = pol_p):
        p, today = policy_or_404(policy_id), ctx.settings.insurer_today.isoformat()
        return {**p, "schedule_as_it_stands": schedule_on(p, today), "read_on": today}

    @reg(app, "get", "/policies/{policy_id}/cover", "check_policy_cover_on_date", "Check whether a policy was in force on a date",
         "Say whether the policy was in force on one date, usually the date of a loss. The answer gives in_force (true or false) and "
         "the reason in a sentence, with the dates and the number of days worked out by the system. Use this answer and do not work "
         "out the days yourself.")
    def check_policy_cover_on_date(policy_id: str = pol_p,
                                   on: str = Query(..., description="The date to check, as YYYY-MM-DD, for example 2026-11-17.")):
        p = policy_or_404(policy_id)
        try:
            date.fromisoformat(on)
        except ValueError:
            raise HTTPException(422, f"The date {on} is not valid. Send it as YYYY-MM-DD, for example 2026-11-17. Nothing was checked.")
        return cover_on(p, on)

    @reg(app, "get", "/wordings/{wording_id}", "get_policy_wording", "Get a policy wording with its numbered clauses",
         "Read one policy wording in full: its title, version, a note on how to read it, and every clause with its number, section, "
         "heading and text. Section 1 is what is covered, section 2 what is not covered, section 3 the most that is paid, section 4 "
         "the deductible, section 5 the conditions. The wording covers nothing it does not name. A policy's wording id is on the policy.")
    def get_policy_wording(wording_id: str = Path(..., description="Wording id, for example TMI-MOT-01.")):
        w = d()["wordings"].get(wording_id)
        if not w:
            raise not_found("policy wording", wording_id, "The wording id is on the policy: read the policy first.")
        return {**w, "clause_count": len(w["clauses"])}

    # ------------------------------------------------------------ the transactions on a policy
    tx_keys = ("transaction_id", "policy_id", "type", "status", "effective_date", "created_on", "premium_change", "reason")

    @reg(app, "get", "/policies/{policy_id}/transactions", "list_policy_transactions", "List the transactions on a policy",
         "List the transactions on one policy, oldest first by the date each was written: how the policy came to be as it is. "
         "Each row gives the transaction "
         "id, the type (new_business, endorsement, renewal, cancellation or reinstatement), the status (issued, or not_taken for a renewal "
         "that was offered and not taken up), the effective date, the date it was created, the premium change it made and the "
         "reason. A policy's status is the result of its transactions: read them to say when and why a policy was cancelled, "
         "lapsed or reinstated. The list is paged: the answer gives count, total, limit, offset and next_offset, which is empty "
         "on the last page.")
    def list_policy_transactions(policy_id: str = pol_p,
                                 limit: int = Query(50, ge=1, le=200, description="How many rows to return in one page, from 1 to 200."),
                                 offset: int = Query(0, ge=0, description="How many rows to skip. Use next_offset of the last answer.")):
        policy_or_404(policy_id)
        rows = sorted((t for t in d()["policy_transactions"].values() if t["policy_id"] == policy_id),
                      key=lambda t: (t["created_on"], t["transaction_id"]))
        return paged([{k: t[k] for k in tx_keys} for t in rows], limit, offset, policy_id=policy_id)

    @reg(app, "get", "/transactions/{transaction_id}", "get_policy_transaction", "Get one transaction on a policy",
         "Read one transaction on a policy in full: the policy, the type, the status, the effective date, the date it was "
         "created, the premium change and the annual premium after it, the reason, who asked for it (the insured or the "
         "insurer), for a cancellation the refund method (pro_rata, short_rate or flat), a note in a sentence, and who made it. "
         "The cancellation of a policy that names an interested party, such as a lender, on its last day of cover or on the day "
         "the cancellation was made also carries `interested_parties_to_notify`, the parties who must be told of it; for a "
         "cancellation from the first day of the period the schedule as issued, with the endorsements dated on that day, is "
         "read in place of the last day of cover, and a policy that had not started on the day the cancellation was made is "
         "read as issued for that day too. No other transaction has that key, and a cancellation without it named nobody. It is "
         "the record of who was to be told: for a policy cancelled already, read the list here and not from the schedule. The "
         "schedule of a cancelled policy on a date holds only the endorsements in effect on that date and leaves out every "
         "endorsement the cancellation overtook, so it can lack a party the list names or show a party the list does not name.")
    def get_policy_transaction(transaction_id: str = Path(..., description="Transaction id, for example PTX-5001.")):
        t = d()["policy_transactions"].get(transaction_id)
        if not t:
            raise not_found("policy transaction", transaction_id, "Use list_policy_transactions with the policy id to find ids.")
        return {**t, "read_on": ctx.settings.insurer_today.isoformat()}

    def effective_or_422(p, effective, method):
        try:
            on = date.fromisoformat(effective)
        except ValueError:
            raise HTTPException(422, f"The date {effective} is not valid. Send it as YYYY-MM-DD, for example 2026-11-17. Nothing was worked out.")
        start, end = date.fromisoformat(p["period_start"]), date.fromisoformat(p["period_end"])
        if not start <= on <= end:
            raise conflict(f"{long_date(effective)} is outside the policy period of {p['policy_id']}, which runs from "
                           f"{long_date(p['period_start'])} to {long_date(p['period_end'])}. Nothing was worked out.")
        if method == "flat" and on != start:
            raise conflict(f"A flat cancellation takes effect on the first day of the policy period, {long_date(p['period_start'])}. "
                           f"For {long_date(effective)} use pro_rata or short_rate. Nothing was worked out.")
        if method == "short_rate" and on == start:
            raise conflict(f"A cancellation from the first day of the policy period, {long_date(p['period_start'])}, earns nothing, "
                           "so a short rate keeps nothing: use flat. Nothing was worked out.")

    @reg(app, "get", "/policies/{policy_id}/cancellation-figures", "calculate_cancellation_figures",
         "Work out the earned and the return premium for a cancellation date",
         "Work out, for one policy and one cancellation date, what a reader must not count for itself: the annual premium on the "
         "last day of cover (the premium at issue when no day was covered), the days in the policy period, the days on risk up "
         "to the cancellation date (cover ends at the start "
         "of that day), the premium charged for the period (the premium at issue and every endorsement premium), the unearned "
         "premium (of each amount charged, the part for the days after the cancellation), the earned premium (the premium charged "
         "less the unearned premium), and the return premium by the refund method: pro_rata returns the whole unearned premium; "
         "short_rate keeps 10 percent of the unearned premium of the cover that ran, and leaves out of that the premium, added "
         "or returned, of an endorsement that had not started by the cancellation date (no return premium is below zero, so "
         "a reduction that had not started and returns more than that 90 percent gives 0.00); flat cancels from the first day "
         "and returns everything charged for the period. The answer gives the working, line by line. It is the premium for the "
         "period, not what the policyholder has paid: the billing system holds that. It saves nothing and changes nothing. "
         "`interested_parties_to_notify` lists every lender or other party who must be told of the cancellation, each once: "
         "first the parties the schedule names on the last day of cover, then any other party the schedule names on the day "
         "the cancellation is made, which for this answer is the insurer date. So a cancellation dated back to before an "
         "endorsement added a party still names that party when the schedule names it on the day the cancellation is made, and "
         "a party named on the last day of cover stays on the list whatever a later endorsement says. A cancellation from the "
         "first day of the period has no day of cover: in place of the last day of cover it reads the schedule as issued, with "
         "the endorsements dated on that first day, and a policy that has not started on the day the cancellation is made is "
         "read as issued for that day too. These two schedules decide the list. A party that neither of them names is not "
         "listed, even one the schedule named between them, and an endorsement in effect in neither of them changes nobody on "
         "the list. The list is empty for most policies. Once the policy is cancelled its schedule can differ from the list: "
         "the schedule on a date holds only the endorsements in effect on that date, and the cancellation overtakes an "
         "endorsement dated on or after its date. The schedule can lack a party the list names or show a party the list does "
         "not name. The company holds no notice period for such a party and records no notice to it. Refused with 409 "
         "when the policy is not in force (cancelled already: the return premium of that cancellation is on its transaction; "
         "or lapsed: its period ran to its end, so there is no cancellation), when the date is outside the policy period, when "
         "flat is asked for any day but the first, or when short_rate is asked for the first day, on which nothing is earned "
         "and flat applies.")
    def calculate_cancellation_figures(policy_id: str = pol_p,
                                       effective_date: str = Query(..., description="The cancellation date, as YYYY-MM-DD."),
                                       refund_method: REFUND_METHOD = Query("pro_rata", description="pro_rata, short_rate or flat.")):
        p = policy_or_404(policy_id)
        if p["status"] == "cancelled":
            raise conflict(f"{policy_id} is cancelled already, with effect from {long_date(p['cancelled_on'])}. The return premium "
                           "of that cancellation is on its transaction. Nothing was worked out.")
        if p["status"] != "in_force":
            raise conflict(f"{policy_id} is {p['status']}, not in force: it ran to the end of its period on record, so no "
                           "cancellation is worked out here. Whether a lapsed policy can be cancelled back into its period is for a "
                           "person to decide: no rule measures the lapse. The servicing rules still apply to the request "
                           "(SR-1 for its date, SR-4 for an open claim). Nothing was worked out.")
        effective_or_422(p, effective_date, refund_method)
        made_on = ctx.settings.insurer_today.isoformat()   # a cancellation asked about now would be made on the insurer date
        return {"policy_id": policy_id, "effective_date": effective_date, "currency": C.currency,
                **return_premium(p, effective_date, refund_method),
                "interested_parties_to_notify": interested_parties(p, effective_date, made_on), "saved": False}

    @reg(app, "post", "/policies/{policy_id}/cancel", "cancel_policy", "Cancel a policy (change)",
         "Cancel a policy that is in force. This is a change and needs the name of the person who cancels it. It sets the policy "
         "to cancelled from the effective date, adds a cancellation transaction with the reason, who asked for it, the refund "
         "method and the return premium, and makes void the unpaid invoices of the billing system that fall due on or after that "
         "date. When the schedule names an interested party, such as a lender, on the last day of cover or on the "
         "day the cancellation is made, the answer and the transaction list it in `interested_parties_to_notify`: "
         "that party must be told of the cancellation. So a cancellation dated back to before an endorsement added a "
         "party still names that party when the schedule names it on the day the cancellation is made. A "
         "cancellation from the first day of the period reads, in place of the last day of cover, the schedule as "
         "issued, with the endorsements dated on that first day. `calculate_cancellation_figures` gives the rule in "
         "full and, asked on the same day, the same list. The company holds no notice period for such a party and "
         "records no notice to it: the cancellation takes effect on its date. Refused with 409 when the policy "
         "is not in force, when the date is outside the policy period, when flat is asked for any day but the first, when short_rate "
         "is asked for the first day or for a cancellation the insurer makes (the source is insurer, or the reason is "
         "non_payment, underwriting_reasons or misrepresentation: a short rate is kept only when the policyholder cancels), "
         "or when the reason is non_payment and the billing system does not give cancellation as the next step of an open "
         "delinquency on the policy: the answer then says what the billing rules give.")
    def cancel_policy(body: CancelPolicy, policy_id: str = pol_p):
        p = policy_or_404(policy_id)
        today = ctx.settings.insurer_today
        if p["status"] != "in_force":
            raise conflict(f"{policy_id} is {p['status']}, not in force. Nothing was cancelled.")
        effective_or_422(p, body.effective_date, body.refund_method)
        if body.refund_method == "short_rate" and (body.source == "insurer" or body.reason in INSURER_REASONS):
            raise conflict("A short rate is kept only when the policyholder cancels. For a cancellation the insurer makes (the "
                           "source is insurer, or the reason is non_payment, underwriting_reasons or misrepresentation) use "
                           "pro_rata. Nothing was cancelled.")
        dlq = None
        if body.reason == "non_payment":
            account = account_of_policy(d(), policy_id)
            dlq = open_delinquency(d(), account["account_id"]) if account else None
            measured = measure_delinquency(d(), dlq, today) if dlq else None
            if not measured or measured["next_step"] != "cancel_for_non_payment":
                said = (f"The next step on {dlq['delinquency_id']} is {measured['next_step']}. {measured['reason']}" if measured else
                        "The billing system holds no open delinquency on the policy.")
                raise conflict(f"{policy_id} cannot be cancelled for non-payment: the billing rules do not give cancellation as the "
                               f"next step. {said} Nothing was cancelled.")
            if body.effective_date != dlq["cancellation_date"]:
                raise conflict(f"A cancellation for non-payment takes effect on the cancellation date in the notice, "
                               f"{long_date(dlq['cancellation_date'])} ({dlq['cancellation_date']}). Nothing was cancelled.")
        with st.lock:
            tid = st.next_free("policy_tx", 5101, d()["policy_transactions"], lambda k: f"PTX-{k}")
            done = apply_cancellation(d(), p, effective=body.effective_date, reason=body.reason, source=body.source,
                                      refund_method=body.refund_method, by=body.cancelled_by, role="policy administration",
                                      today=today, transaction_id=tid)
            if dlq:
                dlq["status"] = "policy_cancelled"
                dlq["steps"].append({"step": "cancellation", "done_on": today.isoformat(),
                                     "by": {"name": body.cancelled_by, "role": "policy administration"}})
            st.save()
        parties = done["interested_parties_to_notify"]
        told = told_to(parties)
        return {"applied": True, "kind": "change", "policy_id": policy_id, "status": "cancelled",
                "transaction": done["transaction"], "figures": done["figures"], "invoices_voided": done["invoices_voided"],
                "interested_parties_to_notify": parties,
                "message": f"{policy_id} is cancelled with effect from {long_date(body.effective_date)}.{told}"}

    @reg(app, "post", "/policies/{policy_id}/reinstate", "reinstate_policy", "Reinstate a cancelled policy (change)",
         "Reinstate a cancelled policy. This is a change and needs the name of the person who reinstates it. The policy is in "
         "force again from its cancellation date, so there is no gap in cover; a reinstatement transaction is added; the "
         "invoices the cancellation made void are billed again; an endorsement dated on or after the cancellation date is in "
         "effect again, and a lower premium it brings is credited on the invoices unless they carry it already; and the money "
         "held unapplied on the billing account is applied to the invoices, oldest first. Refused with 409 when the policy is not cancelled, or when the reason is payment_received and "
         "rule BR-8 of the billing rules is not met: the answer then gives each condition as measured. With the reason "
         "underwriter_decision or cancelled_in_error the rule is not tested: the named person takes the decision.")
    def reinstate_policy(body: ReinstatePolicy, policy_id: str = pol_p):
        p = policy_or_404(policy_id)
        today = ctx.settings.insurer_today
        if p["status"] != "cancelled":
            raise conflict(f"{policy_id} is {p['status']}, not cancelled. Nothing was reinstated.")
        if body.reason == "payment_received":
            pos = reinstatement_position(d(), p, today)
            if not pos["meets_the_rule"]:
                measured = " ".join(f"{c['condition']}: {'met' if c['met'] else 'not met'}. {c['measured']}" for c in pos["conditions"])
                raise conflict(f"{policy_id} cannot be reinstated on payment received. {pos['reason']} {measured} Nothing was reinstated.")
        with st.lock:
            tid = st.next_free("policy_tx", 5101, d()["policy_transactions"], lambda k: f"PTX-{k}")
            done = apply_reinstatement(d(), p, reason=body.reason, by=body.reinstated_by, role="policy administration",
                                       today=today, transaction_id=tid)
            st.save()
        return {"applied": True, "kind": "change", "policy_id": policy_id, "status": "in_force", **done,
                "message": f"{policy_id} is in force again from {long_date(done['transaction']['effective_date'])}."}

    return app
