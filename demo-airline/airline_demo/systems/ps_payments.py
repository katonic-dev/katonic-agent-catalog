"""Passenger, the payments on claims: an accepted compensation or baggage claim is paid once, by someone other than the
person who decided it, and a payment is voided once, by the claims manager; the read of the ledger.

A payment is a row of the ledger. For compensation it is also an entry on the booking, which CE-5 reads. Voiding takes
that entry off, puts the claim back to be paid and keeps the row, marked void.
"""

from __future__ import annotations

from typing import Literal

from fastapi import Path, Query
from pydantic import Field

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_passenger import baggage_claim_of, booking_of, compensation_claim_of
from .decisions import StaffName, WrittenText, applied, check_role, refuse, same_person, stamp, taken_before
from .ps_baggage import usd
from .ps_decisions import PAID, TO_PAY
from .shared import plural

UNPAID = "Nothing was paid."


class PassengerPayment(ForgivingModel):
    claim_id: WrittenText = Field(..., description="The id of the accepted claim, for example CMC-5101 or BGC-5201.")
    paid_by: StaffName = Field(..., description="The name of the member of staff who pays: not the person who decided the claim.")


class PassengerPaymentVoid(ForgivingModel):
    reason: WrittenText = Field(..., description="The reason the payment is voided.")
    voided_by: StaffName = Field(..., description="The name of the member of staff who voids the payment.")
    role: Literal["claims officer", "claims manager"] = Field(
        ..., description="The role the person acts in: claims officer or claims manager. PDA-5 asks for the claims manager.")


def claim_of(d: dict, cid: str) -> dict | None:
    return compensation_claim_of(d, cid) or baggage_claim_of(d, cid)


def totals(items: list[dict]) -> dict:
    return {"paid_usd": sum(p["amount_usd"] for p in items if p["status"] == "paid"),
            "voided_usd": sum(p["amount_usd"] for p in items if p["status"] == "void")}


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/payments", "list_passenger_payments", "List the payments made to passengers",
         "List the ledger of the payments made on claims: id, kind (compensation or baggage), claim_id, booking_id, "
         "flight_id, paid_to, amount_usd, reference (the booking's payment reference, for compensation), status (paid or "
         "void), paid_by, paid_on and void (who voided it, when and why). claim_id and paid_by are empty where the record "
         "names none. paid_usd is the sum of the rows with status paid and voided_usd of the rows with status void, so a "
         "claim paid, voided and paid again counts once in paid_usd. A filter by claim is optional; one that finds nothing "
         "answers 200 with an empty list. It reads only.")
    def list_passenger_payments(claim_id: str | None = Query(None, description="Only the payments of this claim, for example CMC-5101.")):
        want = (claim_id or "").strip().upper()
        items = [p for p in d().get("ps_payments", {}).values() if not want or p["claim_id"] == want]
        t = totals(items)
        return listing(items, **t, sentence=f"Found {plural(len(items), 'payment')}: {usd(t['paid_usd'])} paid and "
                                            f"{usd(t['voided_usd'])} voided.")

    @reg(app, "post", "/payments", "pay_passenger_claim", "Pay an accepted compensation or baggage claim (change)",
         "Pay one accepted compensation or baggage claim the amount its decision gives. No amount is sent. It adds a row to "
         "the ledger (TPY-7702 onward), and for compensation an entry on the booking with the next payment reference (CPA) "
         "and the claim's id, and the claim's status becomes paid. Rule PDA-4: a claim is paid once, only when it is "
         "accepted, and by someone other than the person who decided it. A claim the system does not hold answers 404. "
         "Refused with 409, and nothing paid: a claim not decided; a claim declined; a claim paid before, with the payment "
         "named; a payer who decided the claim. A blank name answers 422.")
    def pay_passenger_claim(body: PassengerPayment):
        with st.lock:
            cid = body.claim_id.upper()
            c = claim_of(d(), cid)
            if c is None:
                raise not_found("compensation or baggage claim", cid, f"The passenger system holds no claim with that id. {UNPAID}")
            step, ledger = c.get("decision"), d().setdefault("ps_payments", {})
            if step is None:
                raise refuse(f"{c['id']} is not decided: its status is {c['status']}. Only an accepted claim is paid (PDA-4)", UNPAID)
            if step["decision"] != "accepted":
                raise taken_before(f"Only an accepted claim is paid (PDA-4), and {c['id']} was {step['decision']}", step, UNPAID)
            if c.get("payment_id"):
                p = ledger[c["payment_id"]]
                raise taken_before(f"A claim is paid once (PDA-4), and {c['id']} was paid {usd(p['amount_usd'])} with {p['id']}",
                                   {"by": p["paid_by"], "on": p["paid_on"]}, UNPAID)
            if same_person(body.paid_by, step["by"]):
                raise refuse(f"{step['by']} decided {c['id']}, and a claim is paid by someone other than the person who decided "
                             "it (PDA-4)", UNPAID)
            compensation = c["id"] in d()["ps_compensation_claims"]
            today, amount = st.settings.airline_today.isoformat(), step["amount_usd"]
            ref = None
            if compensation:
                used = {p["reference"] for p in ledger.values()}
                ref = st.next_free("compensation-payment", 77013, used, lambda k: f"CPA-{k}")
            pid = st.next_free("passenger-payment", 7702, ledger, lambda k: f"TPY-{k}")
            row = {"id": pid, "kind": "compensation" if compensation else "baggage", "claim_id": c["id"],
                   "booking_id": c["booking_id"], "flight_id": c["flight_id"], "paid_to": c["claimant"], "amount_usd": amount,
                   "reference": ref, "status": "paid", "paid_by": body.paid_by, "paid_on": today, "void": None}
            ledger[pid] = row
            if compensation:
                booking_of(d(), c["booking_id"])["compensation_paid"].append(
                    {"flight_id": c["flight_id"], "amount_usd": amount, "paid_on": today, "reference": ref, "claim_id": c["id"]})
            c["status"], c["payment_id"] = PAID, pid
            st.save()
            entry = f" The payment is on {c['booking_id']} as {ref}." if ref else ""
            return applied(pid, f"{c['id']} is paid: {usd(amount)} to {c['claimant']}, payment {pid}.{entry}", payment=row,
                           claim_status=c["status"])

    @reg(app, "post", "/payments/{payment_id}/void", "void_passenger_payment", "Void a payment made to a passenger (change)",
         "Void one payment of the ledger, with a reason. The row stays in the ledger with status void, who voided it, when "
         "and why. For compensation the entry comes off the booking, so CE-5 does not count it. The claim it paid goes back to "
         "accepted, to be paid, and can be paid again. Rule PDA-5: a payment is voided once, by the claims manager, for "
         "either desk. A payment the system does not hold answers 404. Refused with 409, and nothing changed: a payment void "
         "already; a role other than claims manager. A blank name or reason answers 422.")
    def void_passenger_payment(body: PassengerPaymentVoid,
                               payment_id: str = Path(..., description="The payment's id, for example TPY-7701.")):
        with st.lock:
            pid = payment_id.strip().upper()
            p = d().get("ps_payments", {}).get(pid)
            if p is None:
                raise not_found("payment", pid, "The passenger system holds no payment with that id. Nothing was changed.")
            if p["void"]:
                raise taken_before(f"A payment is voided once under PDA-5, and {pid} was voided", p["void"])
            rule = d()["ps_desk_rules"]["PDA-5"]
            check_role(body.role, rule["roles"], rule, "Voiding a payment")
            p["status"], p["void"] = "void", stamp(ctx, body.voided_by, body.role, reason=body.reason)
            said = ""
            if p["reference"]:
                b = booking_of(d(), p["booking_id"])
                b["compensation_paid"] = [x for x in b["compensation_paid"] if x["reference"] != p["reference"]]
                said += f" {p['reference']} is off {b['id']}."
            c = claim_of(d(), p["claim_id"]) if p["claim_id"] else None
            if c:
                c["status"] = TO_PAY
                c.pop("payment_id", None)
                said += f" {c['id']} is accepted, to be paid."
            st.save()
            return applied(pid, f"{pid} is void: {usd(p['amount_usd'])}.{said}", payment=p,
                           claim_status=c["status"] if c else None)
