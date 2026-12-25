"""The money of a claim, as operations of the claims system: reserves, payments with their own life, recoveries, and
closing and reopening. Every movement is a transaction, and the system adds them up."""

from __future__ import annotations

from ..company import C

from typing import Literal

from fastapi import Path
from pydantic import Field

from ..common import ForgivingModel, conflict, not_found, reg
from ..seed_claim_money import add_payment, alike, empty_ledger, ENDED, money_id, post, set_reserve
from ..seed_policy import long_date

COST_TYPE = Literal["indemnity", "expense"]
ROLE = Literal["handler", "senior adjuster", "claims manager"]
ROLE_FIELD = "That person's role: handler, senior adjuster or claims manager. Rule HG-5 gives what each may approve."


def usd(amount: float) -> str:
    return f"{C.money(amount, 2)}"


class ReserveProposal(ForgivingModel):
    cost_type: COST_TYPE = Field(..., description="indemnity for the loss itself; expense for the cost of handling the claim.")
    proposed_outstanding: float = Field(..., ge=0, description="The reserve proposed: what is still expected to be paid on this "
                                                               "cost type, not counting what is already paid.")
    reason: str = Field(..., min_length=1, description="Why, with the figure and the id of the document or record it comes from.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")


class SetReserve(ForgivingModel):
    cost_type: COST_TYPE = Field(..., description="indemnity for the loss itself; expense for the cost of handling the claim.")
    outstanding: float = Field(..., ge=0, description="The new reserve: what is still expected to be paid on this cost type, "
                                                      "not counting what is already paid.")
    reason: str = Field(..., min_length=1, description="Why the reserve is set or changed, in a sentence.")
    set_by: str = Field(..., min_length=1, description="The person who sets the reserve.")
    role: ROLE = Field(..., description=ROLE_FIELD)


class IssuePayment(ForgivingModel):
    cost_type: COST_TYPE = Field(..., description="indemnity for the loss itself; expense for the cost of handling the claim.")
    amount: float = Field(..., gt=0, description="The amount to pay. It cannot be more than the reserve on the cost type.")
    payment_type: Literal["partial", "final"] = Field(
        ..., description="partial when more is still to be paid on this cost type; final for the last payment, which releases "
                         "what is left of the reserve.")
    payee_type: Literal["insured", "claimant", "vendor", "other"] = Field(..., description="What the payee is to the claim.")
    payee: str = Field(..., min_length=1, description="Who is paid, by name.")
    method: Literal["bank_transfer", "cheque"] = Field(..., description="How it is paid.")
    note: str = Field("", description="What the payment is for, in a few words.")
    approved_by: str = Field(..., min_length=1, description="The person who approves the payment.")
    role: ROLE = Field(..., description=ROLE_FIELD)


class PaymentStatus(ForgivingModel):
    status: Literal["cleared", "voided", "stopped"] = Field(
        ..., description="cleared when the bank has paid it; voided when the payment is cancelled before it reached the payee; "
                         "stopped when the bank was told not to pay a cheque that was sent.")
    reason: str = Field("", description="Why the payment was voided or stopped. Needed for those two.")
    recorded_by: str = Field(..., min_length=1, description="The person who records it.")


class OpenRecovery(ForgivingModel):
    category: Literal["subrogation", "salvage", "deductible"] = Field(
        ..., description="subrogation: money claimed from another party whose act caused the loss. salvage: money from selling "
                         "what is left of the damaged item. deductible: a deductible to collect from the policyholder.")
    against: str = Field(..., min_length=1, description="Who the money is expected from, by name.")
    expected_amount: float = Field(..., gt=0, description="The amount expected.")
    reason: str = Field(..., min_length=1, description="Why a recovery is expected, with the id of the document that names the party.")
    opened_by: str = Field(..., min_length=1, description="The person of the recoveries team who opens it.")


class RecoveryReceipt(ForgivingModel):
    amount: float = Field(..., gt=0, description="The amount received.")
    closes_the_recovery: bool = Field(False, description="true when nothing more is expected. A recovery also closes when the "
                                                         "amount received reaches the amount expected.")
    received_by: str = Field(..., min_length=1, description="The person who records the receipt.")


class CloseClaim(ForgivingModel):
    outcome: Literal["paid_in_full", "nothing_payable", "declined", "withdrawn", "duplicate"] = Field(
        ..., description="How the claim ended. nothing_payable is for a claim on which cover is accepted and whose settlement "
                         "gives nothing to pay, for example a loss within the deductible.")
    closed_by: str = Field(..., min_length=1, description="The person who closes the claim.")


class ReopenClaim(ForgivingModel):
    reason: Literal["new_information", "further_payment_due", "closed_in_error", "recovery_received"] = Field(
        ..., description="Why the claim is reopened.")
    note: str = Field(..., min_length=1, description="What happened, in a sentence.")
    reopened_by: str = Field(..., min_length=1, description="The person who reopens the claim.")


def totals(ledger: dict) -> dict:
    """What a claim's transactions add up to. A voided or stopped payment pays nothing."""
    pays = list(ledger["payments"].values())
    live = [p for p in pays if p["status"] in ("issued", "cleared")]
    paid = {ct: round(sum(p["amount"] for p in live if p["cost_type"] == ct), 2) for ct in ("indemnity", "expense")}
    recs = list(ledger["recoveries"].values())
    received = round(sum(r["received_amount"] for r in recs), 2)
    still = round(sum(max(r["expected_amount"] - r["received_amount"], 0.0) for r in recs if r["status"] == "open"), 2)
    out_ind, out_exp = ledger["reserves"]["indemnity"], ledger["reserves"]["expense"]
    total_paid, total_out = round(paid["indemnity"] + paid["expense"], 2), round(out_ind + out_exp, 2)
    incurred = round(total_paid + total_out, 2)
    return {"paid_indemnity": paid["indemnity"], "paid_expense": paid["expense"], "total_paid": total_paid,
            "paid_and_not_yet_cleared": round(sum(p["amount"] for p in pays if p["status"] == "issued"), 2),
            "outstanding_indemnity_reserve": out_ind, "outstanding_expense_reserve": out_exp, "total_outstanding_reserve": total_out,
            "gross_incurred": incurred, "recoveries_received": received, "recoveries_still_expected": still,
            "net_incurred": round(incurred - received, 2),
            "working": [f"Paid: {C.n(paid['indemnity'], 2)} indemnity + {C.n(paid['expense'], 2)} expense = {C.n(total_paid, 2)}",
                        f"Outstanding reserves: {C.n(out_ind, 2)} indemnity + {C.n(out_exp, 2)} expense = {C.n(total_out, 2)}",
                        f"Gross incurred: {C.n(total_paid, 2)} + {C.n(total_out, 2)} = {C.n(incurred, 2)}",
                        f"Net incurred: {C.n(incurred, 2)} - {C.n(received, 2)} recovered = {C.n(incurred - received, 2)}"]}


def authority(guide: dict, amount: float) -> str:
    return next(level["approver"] for level in guide["settlement_authority"]["levels"]
                if level["up_to"] is None or amount <= level["up_to"])


ORDER = ["handler", "senior adjuster", "claims manager"]


def held_lines_could_pay(draft: dict) -> bool:
    """Whether the lines a saved settlement calculation holds for the adjuster could still make something payable: allowed
    in full, they would take the total above the deductible. A calculation that gives 0.00 and holds such lines does not
    say that nothing is payable. Held lines that stay within the deductible change nothing, whatever the adjuster settles."""
    held = draft.get("total_held", 0)
    return held > 0 and draft["total_allowed"] + held > draft["deductible"]


def post_settlement_payment(data: dict, claim: dict, amount: float, on: str, approved_by: str, role: str) -> dict:
    """Keep the claim's money in step when record_claim_payment pays a settlement: one final indemnity payment, approved
    by the person and in the role the claim record holds. The claim is then closed as close_claim closes it, with the
    outcome paid_in_full, when nothing else stands in the way: no reserve outstanding and no other payment issued and not
    cleared. Otherwise it stays open, and the answer names what stands in the way."""
    ledger = data["claim_money"].setdefault(money_id(claim["claim_id"]), empty_ledger(claim["claim_id"]))
    by = {"name": approved_by, "role": role}
    if ledger["reserves"]["indemnity"] < amount:
        set_reserve(ledger, "indemnity", amount, on, by, "Raised to the settlement approved.")
    payment = add_payment(ledger, "indemnity", amount, "final", "insured", claim["claimant"], "bank_transfer", on, by,
                          "Settlement paid through record_claim_payment.")
    in_the_way = [f"an {ct} reserve of {usd(held)} is outstanding"
                  for ct, held in ledger["reserves"].items() if held > 0]
    others = round(sum(p["amount"] for p in ledger["payments"].values() if p["status"] == "issued" and p is not payment), 2)
    if others > 0:
        in_the_way.append(f"{usd(others)} paid earlier is issued and has not cleared")
    if not in_the_way:
        claim["status"] = "closed"
        closed_by = {"name": approved_by}
        post(ledger, "claim_closed", None, 0.0, on, closed_by, "Closed: paid_in_full.")
        ledger["closed"] = {"outcome": "paid_in_full", "closed_on": on, "closed_by": closed_by}
    return {"payment": payment, "closed": not in_the_way, "in_the_way": in_the_way}


def entry_on_the_claim_record(claim: dict, payment_id: str, payment: dict, payments: dict) -> dict | None:
    """The entry of the claim record's own payments that is this payment of the money record: the one with its id, or,
    for an entry written without an id, one with its date, amount and payee. An expense payment has no such entry: a
    claim record holds what was paid for the loss itself. One entry is one payment, as payments_that_pay reads them:
    the other payments of the money record alike that still pay something, and that no entry names, each have an entry
    of their own first. So a payment that is on the claim record nowhere, such as one issued from the reserve beside a
    settlement alike, takes no entry from the payment the entry was written for."""
    entries = claim.get("payments") or []
    named = next((e for e in entries if e.get("payment_id") == payment_id), None)
    if named:
        return named
    same = [e for e in entries if not e.get("payment_id") and e.get("status") not in ENDED and alike(e, payment)]
    by_id = {e["payment_id"] for e in entries if e.get("payment_id")}
    others = [pid for pid, p in payments.items() if pid != payment_id and pid not in by_id and p["status"] not in ENDED
              and same and alike(same[0], p)]   # alike the entries, as this payment is: an expense payment is not
    return same[0] if len(same) > len(others) else None


def add_operations(app, ctx, claim_or_404):
    st = ctx.store
    d = lambda: st.data
    today = lambda: ctx.settings.insurer_today.isoformat()
    clm_p = Path(..., description="Claim id, for example CLM-4009.")

    def ledger_of(claim_id, create=False):
        claim_or_404(claim_id)
        money = d()["claim_money"]
        key = money_id(claim_id)
        if key not in money:
            if not create:
                return empty_ledger(claim_id)
            money[key] = empty_ledger(claim_id)
        return money[key]

    def check_authority(amount, role, what, nothing):
        needed = authority(d()["handling_guide"], amount)
        if ORDER.index(role) < ORDER.index(needed):
            raise conflict(f"{what} of {usd(amount)} needs the {needed} under rule HG-5; the role given is {role}. {nothing}")

    @reg(app, "get", "/claims/{claim_id}/money", "get_claim_money", "Get the money of a claim: reserves, payments and recoveries",
         "Read the money of one claim. Its reserves by cost type (indemnity is the loss itself, expense is the cost of handling "
         "the claim): a reserve is what is still expected to be paid, not counting what is already paid. Every payment with its "
         "id, cost type, amount, type (partial or final), payee, method and status (issued, cleared, voided or stopped): a voided "
         "or stopped payment pays nothing and its amount is back in the reserve. Every recovery with its category (subrogation, "
         "salvage or deductible), who it is expected from, the amounts expected and received and its status (open or closed). "
         "Every transaction in order, each with its date, amount and the reserve after it. And the sums, worked out by the system "
         "with the working: paid, paid and not yet cleared, outstanding reserves, gross incurred (paid plus outstanding), "
         "recoveries received and still expected, and net incurred. Use these figures and add up nothing yourself. Saved reserve "
         "proposals are only counted: list_reserve_proposals reads them.")
    def get_claim_money(claim_id: str = clm_p):
        claim = claim_or_404(claim_id)
        ledger = ledger_of(claim_id)
        return {"money_id": ledger["money_id"], "claim_id": claim_id, "claim_status": claim["status"], "estimate_on_the_claim_record": claim.get("estimate"),
                "currency": C.currency, "reserves": ledger["reserves"], "payments": list(ledger["payments"].values()),
                "recoveries": list(ledger["recoveries"].values()), "transactions": ledger["transactions"],
                "totals": totals(ledger), "reserve_proposals_on_file": len(ledger["reserve_proposal_drafts"]), "read_on": today()}

    @reg(app, "get", "/claims/{claim_id}/money/reserve-proposals", "list_reserve_proposals", "List the reserve proposals saved on a claim",
         "Read every reserve proposal saved on a claim, each with its version number, who wrote it and when. A proposal is "
         "somebody's draft, not a reserve: the reserves of the claim are in get_claim_money.")
    def list_reserve_proposals(claim_id: str = clm_p):
        drafts = ledger_of(claim_id)["reserve_proposal_drafts"]
        return {"count": len(drafts), "items": drafts, "claim_id": claim_id}

    @reg(app, "post", "/claims/{claim_id}/money/reserve-proposals", "save_reserve_proposal", "Save a proposed reserve for a claim (draft)",
         "Save a proposed reserve on one cost type of a claim, with the reason. This is a draft: stored with who wrote it, a time "
         "and a version number, earlier versions kept. It sets no reserve and pays nothing: set_claim_reserve sets a reserve, for "
         "a named person with the authority for the amount.")
    def save_reserve_proposal(body: ReserveProposal, claim_id: str = clm_p):
        with st.lock:
            ledger = ledger_of(claim_id, create=True)
            v = st.add_draft(ledger, "reserve_proposal_drafts", body.model_dump(exclude={"drafted_by"}), body.drafted_by)
        return {"applied": True, "kind": "draft", "draft": v}

    @reg(app, "post", "/claims/{claim_id}/money/reserves", "set_claim_reserve", "Set or change a reserve on a claim (change)",
         "Set the reserve on one cost type of a claim to a new figure. This is a change and needs the name and the role of the "
         "person who sets it. The system records a transaction for the difference. Refused with 409 when the claim is closed, "
         "when the new reserve is the same as the reserve held, or when the new reserve is above what the role may approve "
         f"under rule HG-5: a handler up to {C.money(5000, 0)}, a senior adjuster up to {C.money(25000, 0)}, the claims manager above that. A figure "
         "exactly on a limit is within it.")
    def set_claim_reserve(body: SetReserve, claim_id: str = clm_p):
        claim = claim_or_404(claim_id)
        if claim["status"] == "closed":
            raise conflict(f"{claim_id} is closed. Reopen it with reopen_claim before a reserve is changed. Nothing was changed.")
        held = ledger_of(claim_id)["reserves"][body.cost_type]
        if round(body.outstanding, 2) == held:
            raise conflict(f"The {body.cost_type} reserve of {claim_id} is already {usd(held)}. Nothing was changed.")
        check_authority(body.outstanding, body.role, "A reserve", "Nothing was changed.")
        with st.lock:
            ledger = ledger_of(claim_id, create=True)
            tx = set_reserve(ledger, body.cost_type, body.outstanding, today(), {"name": body.set_by, "role": body.role}, body.reason)
            st.save()
        return {"applied": True, "kind": "change", "claim_id": claim_id, "transaction": tx, "reserves": ledger["reserves"],
                "totals": totals(ledger)}

    @reg(app, "post", "/claims/{claim_id}/money/payments", "issue_claim_payment", "Issue a payment on a claim (change)",
         "Issue one payment on a claim from the reserve of a cost type. This is a change and needs the name and the role of the "
         "person who approves it. A partial payment lowers the reserve by its amount; a final payment releases what is left of "
         "the reserve. The payment starts as issued; update_claim_payment_status records what became of it. Refused with 409 "
         "when the claim is closed, when an indemnity payment is asked for and no adjuster has accepted cover, when the amount "
         "is more than the reserve on the cost type (the reserve is raised first, by a person with the authority), or when the "
         "amount is above what the role may approve under rule HG-5. A figure exactly on a limit is within it.")
    def issue_claim_payment(body: IssuePayment, claim_id: str = clm_p):
        claim = claim_or_404(claim_id)
        if claim["status"] == "closed":
            raise conflict(f"{claim_id} is closed. Reopen it with reopen_claim before a payment is issued. Nothing was paid.")
        if body.cost_type == "indemnity" and (claim.get("decision") or {}).get("decision") != "cover_accepted":
            raise conflict(f"No adjuster has accepted cover on {claim_id}. An indemnity payment is issued only after that. Nothing was paid.")
        held = ledger_of(claim_id)["reserves"][body.cost_type]
        if body.amount > held:
            raise conflict(f"{usd(body.amount)} is more than the {body.cost_type} reserve of {claim_id}, which is {usd(held)}. The reserve "
                           "is raised first with set_claim_reserve, by a person with the authority for it. Nothing was paid.")
        check_authority(body.amount, body.role, "A payment", "Nothing was paid.")
        with st.lock:
            ledger = ledger_of(claim_id, create=True)
            payment = add_payment(ledger, body.cost_type, body.amount, body.payment_type, body.payee_type, body.payee, body.method,
                                  today(), {"name": body.approved_by, "role": body.role}, body.note)
            st.save()
        return {"applied": True, "kind": "change", "claim_id": claim_id, "payment": payment, "reserves": ledger["reserves"],
                "totals": totals(ledger)}

    @reg(app, "post", "/claims/{claim_id}/money/payments/{payment_id}/status", "update_claim_payment_status",
         "Record what became of a claim payment (change)",
         "Record that an issued payment cleared, was voided or was stopped. This is a change and needs the name of the person "
         "who records it. A voided or stopped payment pays nothing: its amount goes back into the reserve of its cost type and a "
         "transaction says so, and the payment is marked on the claim record too. When the claim is closed, a void or a stop "
         "reopens it in the same change, because a closed claim holds no reserve: the claim goes back to in_assessment, a "
         "transaction says why, and the answer says so. Refused with 409 when the payment is not in the status issued (a cleared payment "
         "cannot be voided or stopped: the money is recovered instead), or when a void or a stop gives no reason.")
    def update_claim_payment_status(body: PaymentStatus, claim_id: str = clm_p,
                                    payment_id: str = Path(..., description="Payment id, for example CP-4009-2.")):
        claim = claim_or_404(claim_id)
        ledger = ledger_of(claim_id)
        payment = ledger["payments"].get(payment_id)
        if not payment:
            raise not_found("payment", payment_id, f"The payments of {claim_id} are: {', '.join(ledger['payments']) or 'none'}.")
        if payment["status"] != "issued":
            raise conflict(f"{payment_id} is {payment['status']}, not issued. Only an issued payment can clear, be voided or be stopped. "
                           "Nothing was changed.")
        if body.status != "cleared" and not body.reason.strip():
            raise conflict(f"A payment that is {body.status} needs the reason. Nothing was changed.")
        by = {"name": body.recorded_by}
        reopened = False
        with st.lock:
            entry = entry_on_the_claim_record(claim, payment_id, payment, ledger["payments"])
            if body.status == "cleared":
                payment.update(status="cleared", cleared_on=today())
                if entry and "status" in entry:  # an entry that carries a status follows the money record
                    entry["status"] = "cleared"
            else:
                payment.update(status=body.status, ended_on=today(), end_reason=body.reason)
                ct = payment["cost_type"]
                ledger["reserves"][ct] = round(ledger["reserves"][ct] + payment["amount"], 2)
                post(ledger, f"payment_{body.status}", ct, -payment["amount"], today(), by, body.reason, payment_id=payment_id,
                     outstanding_after=ledger["reserves"][ct])
                if entry:  # the claim record says what the money record says: the payment pays nothing
                    entry.update(status=body.status, ended_on=today(), end_reason=body.reason)
                if claim["status"] == "closed":
                    # A closed claim holds no reserve, and this amount is back in one: the claim is reopened as reopen_claim
                    # reopens it, in the same change. Whether the amount is still owed is for the person to say: a transfer
                    # the bank returned is, a payment entered twice is not.
                    reopened = True
                    claim["status"] = "in_assessment"
                    post(ledger, "claim_reopened", None, 0.0, today(), by,
                         f"payment_{body.status}: {payment_id} of {usd(payment['amount'])} was {body.status} after the claim was "
                         f"closed, so the amount is back in the reserve and the claim is open again. {body.reason}")
                    ledger.pop("closed", None)
            st.save()
        out = {"applied": True, "kind": "change", "claim_id": claim_id, "payment": payment, "reserves": ledger["reserves"],
               "totals": totals(ledger)}
        if reopened:  # only a void or a stop on a closed claim says so; every other answer is as it was
            out.update(claim_status="in_assessment", claim_reopened=True,
                       message=f"{payment_id} is {body.status} and pays nothing: {usd(payment['amount'])} is back in the "
                               f"{payment['cost_type']} reserve. {claim_id} was closed and is reopened on {long_date(today())}, "
                               "because a closed claim holds no reserve. Pay the amount again if it is still owed, or lower "
                               "the reserve by it with set_claim_reserve.")
        return out

    @reg(app, "post", "/claims/{claim_id}/money/recoveries", "open_claim_recovery", "Open a recovery on a claim (change)",
         "Open a recovery: money the insurer expects to get back on a claim, by subrogation against another party, from salvage "
         "or as a deductible. This is a change for a named person of the recoveries team, who decides whether to pursue a "
         "recovery (rule HG-7). It records the category, who the money is expected from and the amount expected. It contacts "
         "nobody. Refused with 409 when nothing has been paid on the claim: there is nothing to recover yet.")
    def open_claim_recovery(body: OpenRecovery, claim_id: str = clm_p):
        ledger = ledger_of(claim_id)
        if totals(ledger)["total_paid"] <= 0:
            raise conflict(f"Nothing has been paid on {claim_id}, so there is nothing to recover yet. Nothing was opened.")
        with st.lock:
            ledger = ledger_of(claim_id, create=True)
            recovery_id = f"RC-{claim_id.split('-')[1]}-{len(ledger['recoveries']) + 1}"
            by = {"name": body.opened_by, "role": "recoveries team"}
            recovery = {"recovery_id": recovery_id, "category": body.category, "against": body.against,
                        "expected_amount": round(body.expected_amount, 2), "received_amount": 0.0, "status": "open",
                        "reason": body.reason, "opened_on": today(), "opened_by": by, "receipts": [], "currency": C.currency}
            ledger["recoveries"][recovery_id] = recovery
            post(ledger, "recovery_opened", None, body.expected_amount, today(), by, body.reason, recovery_id=recovery_id)
            st.save()
        return {"applied": True, "kind": "change", "claim_id": claim_id, "recovery": recovery, "totals": totals(ledger)}

    @reg(app, "post", "/claims/{claim_id}/money/recoveries/{recovery_id}/receipts", "record_recovery_received",
         "Record money received on a recovery (change)",
         "Record money received on an open recovery. This is a change and needs the name of the person who records it. The amount "
         "lowers the net incurred of the claim. The recovery closes when the amount received reaches the amount expected, or when "
         "the receipt says nothing more is expected. Refused with 409 when the recovery is closed.")
    def record_recovery_received(body: RecoveryReceipt, claim_id: str = clm_p,
                                 recovery_id: str = Path(..., description="Recovery id, for example RC-4009-1.")):
        ledger = ledger_of(claim_id)
        recovery = ledger["recoveries"].get(recovery_id)
        if not recovery:
            raise not_found("recovery", recovery_id, f"The recoveries of {claim_id} are: {', '.join(ledger['recoveries']) or 'none'}.")
        if recovery["status"] != "open":
            raise conflict(f"{recovery_id} is closed. Nothing was recorded.")
        with st.lock:
            by = {"name": body.received_by}
            recovery["received_amount"] = round(recovery["received_amount"] + body.amount, 2)
            recovery["receipts"].append({"amount": round(body.amount, 2), "received_on": today(), "by": by})
            if body.closes_the_recovery or recovery["received_amount"] >= recovery["expected_amount"]:
                recovery["status"] = "closed"
            post(ledger, "recovery_received", None, body.amount, today(), by, f"Received on {recovery_id}.", recovery_id=recovery_id)
            st.save()
        return {"applied": True, "kind": "change", "claim_id": claim_id, "recovery": recovery, "totals": totals(ledger)}

    @reg(app, "post", "/claims/{claim_id}/close", "close_claim", "Close a claim (change)",
         "Close a claim. This is a change and needs the name of the person who closes it. Refused with 409, with the figures, "
         "when the claim is already closed, when a reserve is still outstanding (a final payment or a reserve set to nothing "
         "releases it), when a payment is issued and has not cleared, or when the outcome is paid_in_full and no indemnity was "
         "paid (an expense payment, such as a loss adjuster's fee, does not pay the claim). The outcome agrees with the file: "
         "every outcome but paid_in_full is refused, with the figure, while indemnity is paid on the claim (a voided or stopped "
         "payment pays nothing); declined is refused unless the decision recorded on the claim is declined; and nothing_payable, "
         "for a claim whose settlement gives nothing to pay such as a loss within the deductible, is refused unless cover is "
         "accepted on the claim and its latest saved settlement calculation gives nothing to pay. A calculation that gives 0.00 "
         "while lines held for the adjuster would, if allowed in full, take the total above the deductible does not count. "
         "An open recovery does not stop a claim from closing: money received later is recorded after the claim is reopened.")
    def close_claim(body: CloseClaim, claim_id: str = clm_p):
        claim = claim_or_404(claim_id)
        if claim["status"] == "closed":
            raise conflict(f"{claim_id} is already closed. Nothing was changed.")
        t = totals(ledger_of(claim_id))
        # The outcome agrees with the file. A claim on which indemnity is paid closes as paid_in_full and as nothing else: the
        # figure comes first, whichever outcome is asked for. A claim closes as declined on a recorded decision to decline, and
        # as nothing_payable when cover is accepted and its latest saved settlement calculation gives nothing to pay, with
        # no lines held for the adjuster that, if allowed in full, would take the total above the deductible.
        if body.outcome != "paid_in_full" and t["paid_indemnity"] > 0:
            raise conflict(f"{usd(t['paid_indemnity'])} of indemnity is paid on {claim_id}, so it cannot close as {body.outcome}. "
                           "Close it as paid_in_full. Nothing was changed.")
        decided = (claim.get("decision") or {}).get("decision")
        recorded = (f"The decision recorded on it is {decided.replace('_', ' ')}" if decided else
                    "No decision is recorded on it: record_claim_decision records one")
        if body.outcome == "declined" and decided != "declined":
            raise conflict(f"{claim_id} cannot close as declined: a claim closes as declined only when the decision recorded on it "
                           f"is declined. {recorded}. Close it with the outcome that agrees with the file. Nothing was changed.")
        if body.outcome == "nothing_payable":
            drafts = claim.get("settlement_drafts") or []
            if decided != "cover_accepted":
                raise conflict(f"{claim_id} cannot close as nothing_payable: a claim closes as nothing_payable only when cover is "
                               f"accepted on it and its settlement gives nothing to pay. {recorded}. Close it with the outcome "
                               "that agrees with the file. Nothing was changed.")
            if not drafts:
                raise conflict(f"{claim_id} cannot close as nothing_payable: no settlement calculation is saved on it. "
                               "save_settlement_calculation saves one, and the claim closes as nothing_payable when that "
                               "calculation gives nothing to pay. Nothing was changed.")
            if drafts[-1]["amount_payable"] > 0:
                raise conflict(f"{claim_id} cannot close as nothing_payable: its latest saved settlement calculation, version "
                               f"{drafts[-1]['version']}, gives {usd(drafts[-1]['amount_payable'])} payable. record_claim_payment "
                               "pays it. Nothing was changed.")
            if held_lines_could_pay(drafts[-1]):   # a held line is out of the figure until the adjuster settles it
                raise conflict(f"{claim_id} cannot close as nothing_payable: its latest saved settlement calculation, version "
                               f"{drafts[-1]['version']}, leaves lines of {usd(drafts[-1]['total_held'])} held for the adjuster, so "
                               "it does not yet say what is payable. Save a calculation once the adjuster has settled those "
                               "lines. Nothing was changed.")
        if t["total_outstanding_reserve"] > 0:
            raise conflict(f"{claim_id} still has {usd(t['total_outstanding_reserve'])} of outstanding reserve. A final payment or a "
                           "reserve set to nothing releases it. Nothing was changed.")
        if t["paid_and_not_yet_cleared"] > 0:
            raise conflict(f"{usd(t['paid_and_not_yet_cleared'])} is issued on {claim_id} and has not cleared. Nothing was changed.")
        if body.outcome == "paid_in_full" and t["paid_indemnity"] <= 0:
            if t["paid_expense"] > 0:
                raise conflict(f"No indemnity was paid on {claim_id}, so it cannot close as paid_in_full: an expense payment, such "
                               "as a loss adjuster's fee, does not pay the claim. Nothing was changed.")
            raise conflict(f"Nothing was paid on {claim_id}, so it cannot close as paid_in_full. Nothing was changed.")
        with st.lock:
            ledger = ledger_of(claim_id, create=True)
            claim["status"] = "closed"
            by = {"name": body.closed_by}
            post(ledger, "claim_closed", None, 0.0, today(), by, f"Closed: {body.outcome}.")
            ledger["closed"] = {"outcome": body.outcome, "closed_on": today(), "closed_by": by}
            st.save()
        return {"applied": True, "kind": "change", "claim_id": claim_id, "status": "closed", "outcome": body.outcome,
                "message": f"{claim_id} is closed on {long_date(today())}."}

    @reg(app, "post", "/claims/{claim_id}/reopen", "reopen_claim", "Reopen a closed claim (change)",
         "Reopen a closed claim, with the reason and a note. This is a change and needs the name of the person who reopens it. "
         "The claim goes back to in_assessment, so that a reserve can be set, a further payment issued or a recovery recorded. "
         "Refused with 409 when the claim is not closed.")
    def reopen_claim(body: ReopenClaim, claim_id: str = clm_p):
        claim = claim_or_404(claim_id)
        if claim["status"] != "closed":
            raise conflict(f"{claim_id} is {claim['status']}, not closed. Nothing was changed.")
        with st.lock:
            ledger = ledger_of(claim_id, create=True)
            claim["status"] = "in_assessment"
            by = {"name": body.reopened_by}
            post(ledger, "claim_reopened", None, 0.0, today(), by, f"{body.reason}: {body.note}")
            ledger.pop("closed", None)
            st.save()
        return {"applied": True, "kind": "change", "claim_id": claim_id, "status": "in_assessment",
                "message": f"{claim_id} is reopened on {long_date(today())}."}
