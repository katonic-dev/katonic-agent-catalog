"""What the billing system and the policy system share: the sums of an account, the measure of a delinquency, and the
two changes that cross from one system to the other (a cancellation and a reinstatement).

Everything here reads and writes the record sets directly, so both systems give the same figures.
"""

from __future__ import annotations

from .company import C

from datetime import date, timedelta

from .seed_billing import (NOTICE_AFTER_DAYS, NOTICE_PERIOD_DAYS, REINSTATEMENT_WINDOW_DAYS, REMINDER_AFTER_DAYS,
                           RETURNED_PAYMENT_FEE, credit_a_lower_premium)
from .seed_policy import annual_premium, endorsement_premiums, long_date, return_premium, schedule_on


def usd(amount: float) -> str:
    return f"{C.money(amount, 2)}"


def days_word(n: int) -> str:
    return f"{n} day{'' if n == 1 else 's'}"


# ---------------------------------------------------------------- invoices

def amount_due(invoice: dict) -> float:
    if invoice["voided"]:
        return 0.0
    return round(invoice["total"] - invoice["amount_paid"] - invoice["written_off"], 2)


def invoice_status(invoice: dict, today: date) -> str:
    """planned (not billed yet), billed (billed and not yet past due), past_due, paid, written_off or void. An invoice
    that a return premium took to 0.00 has nothing due and reads paid."""
    if invoice["voided"]:
        return "void"
    if amount_due(invoice) <= 0:
        return "written_off" if invoice["written_off"] > 0 and invoice["amount_paid"] < invoice["total"] else "paid"
    if date.fromisoformat(invoice["bill_date"]) > today:
        return "planned"
    return "past_due" if date.fromisoformat(invoice["due_date"]) < today else "billed"


def invoice_view(invoice: dict, today: date) -> dict:
    status = invoice_status(invoice, today)
    out = {**invoice, "status": status, "amount_due": amount_due(invoice)}
    out["days_past_due"] = (today - date.fromisoformat(invoice["due_date"])).days if status == "past_due" else 0
    return out


def invoices_of(data: dict, account_id: str) -> list[dict]:
    rows = [i for i in data["bl_invoices"].values() if i["account_id"] == account_id]
    return sorted(rows, key=lambda i: (i["due_date"], i["invoice_id"]))


# ---------------------------------------------------------------- the account

def position(data: dict, account: dict, today: date) -> dict:
    """Where an account stands on the insurer date: what is billed, paid, past due and unapplied, with the day count."""
    rows = [invoice_view(i, today) for i in invoices_of(data, account["account_id"])]
    past = [r for r in rows if r["status"] == "past_due"]
    billed = [r for r in rows if r["status"] == "billed"]
    planned = [r for r in rows if r["status"] == "planned"]
    past_due = round(sum(r["amount_due"] for r in past), 2)
    out = {"account_id": account["account_id"], "on": today.isoformat(), "currency": C.currency,
           "past_due_amount": past_due, "past_due_invoices": [r["invoice_id"] for r in past],
           "oldest_past_due_invoice": past[0]["invoice_id"] if past else None,
           "days_past_due": past[0]["days_past_due"] if past else 0,
           "billed_not_yet_due_amount": round(sum(r["amount_due"] for r in billed), 2),
           "next_due_invoice": billed[0]["invoice_id"] if billed else None,
           "next_due_date": billed[0]["due_date"] if billed else None,
           "planned_amount": round(sum(r["amount_due"] for r in planned), 2),
           "paid_amount": round(sum(r["amount_paid"] for r in rows if not r["voided"]), 2),
           "unapplied_amount": account["unapplied_amount"]}
    if past:
        out["sentence"] = (f"{usd(past_due)} is past due on {len(past)} invoice{'' if len(past) == 1 else 's'}. The oldest, "
                           f"{past[0]['invoice_id']}, fell due on {long_date(past[0]['due_date'])}, {days_word(past[0]['days_past_due'])} "
                           f"before {long_date(today.isoformat())}.")
    else:
        out["sentence"] = "Nothing is past due."
    if account["unapplied_amount"] > 0:
        out["sentence"] += f" {usd(account['unapplied_amount'])} is held unapplied on the account."
    return out


def open_delinquency(data: dict, account_id: str) -> dict | None:
    return next((q for q in data["bl_delinquencies"].values() if q["account_id"] == account_id and q["status"] == "open"), None)


def step_done(dlq: dict, step: str) -> str | None:
    return next((s["done_on"] for s in dlq["steps"] if s["step"] == step), None)


def measure_delinquency(data: dict, dlq: dict, today: date) -> dict:
    """A delinquency set against the billing rules: the day counts, what has been sent, and the step the rules give next."""
    account = data["bl_accounts"][dlq["account_id"]]
    pos = position(data, account, today)
    reminder, notice = step_done(dlq, "reminder"), step_done(dlq, "notice_of_cancellation")
    days, owed = pos["days_past_due"], pos["past_due_amount"]
    out = {"days_past_due": days, "past_due_amount": owed, "past_due_invoices": pos["past_due_invoices"],
           "unapplied_amount": account["unapplied_amount"], "reminder_sent_on": reminder, "notice_of_cancellation_sent_on": notice,
           "cancellation_date_in_the_notice": dlq["cancellation_date"]}
    if dlq["status"] != "open":
        step, rule = "none", None
        why = {"settled": f"The delinquency was settled on {long_date(dlq['settled_on'])}: nothing past due was left unpaid "
                          "then." if dlq.get("settled_on") else "The delinquency is settled.",
               "policy_cancelled": "The delinquency ended with the cancellation of the policy for non-payment."}[dlq["status"]]
    elif account["billing_method"] == "agency_bill":
        step, rule = "refer_to_the_broker_accounts_team", "BR-10"
        why = (f"This is an agency bill account: {account['broker']} collects the premium. No reminder and no notice of "
               "cancellation goes to the policyholder. The past due amount is referred to the broker accounts team.")
    elif owed <= 0:
        step, rule, why = "none", None, "Nothing is past due on the account."
    elif account["unapplied_amount"] >= owed:
        step, rule = "apply_the_unapplied_payment", "BR-3"
        why = (f"{usd(account['unapplied_amount'])} is held unapplied on the account and covers the {usd(owed)} past due. It is "
               "applied before any notice is sent.")
    elif not reminder:
        if days >= REMINDER_AFTER_DAYS:
            step, rule = "send_reminder", "BR-5"
            why = f"The oldest unpaid invoice is {days_word(days)} past due, which is {REMINDER_AFTER_DAYS} days or more, and no reminder has been sent."
        else:
            step, rule = "wait", "BR-5"
            why = (f"The oldest unpaid invoice is {days_word(days)} past due. A reminder is sent at {REMINDER_AFTER_DAYS} days, "
                   f"in {days_word(REMINDER_AFTER_DAYS - days)}.")
    elif not notice:
        if days >= NOTICE_AFTER_DAYS:
            step, rule = "send_notice_of_cancellation", "BR-6"
            would = (today + timedelta(days=NOTICE_PERIOD_DAYS)).isoformat()
            out["cancellation_date_if_the_notice_is_sent_on_the_insurer_date"] = would
            why = (f"The oldest unpaid invoice is {days_word(days)} past due, which is {NOTICE_AFTER_DAYS} days or more, and a reminder was "
                   f"sent on {long_date(reminder)}. A notice sent on {long_date(today.isoformat())} gives the cancellation date {long_date(would)}.")
        else:
            step, rule = "wait", "BR-6"
            why = (f"A reminder was sent on {long_date(reminder)}. The oldest unpaid invoice is {days_word(days)} past due. A notice of "
                   f"cancellation is sent at {NOTICE_AFTER_DAYS} days, in {days_word(NOTICE_AFTER_DAYS - days)}.")
    else:
        left = (date.fromisoformat(dlq["cancellation_date"]) - today).days
        if left <= 0:
            step, rule = "cancel_for_non_payment", "BR-7"
            when = "is the insurer date" if left == 0 else f"passed {days_word(-left)} before the insurer date"
            why = (f"The notice of cancellation was sent on {long_date(notice)}. Its cancellation date, {long_date(dlq['cancellation_date'])}, "
                   f"{when}, and {usd(owed)} is still past due. The policy may be cancelled with effect from that date.")
        else:
            step, rule = "wait_for_the_notice_period", "BR-7"
            why = (f"The notice of cancellation was sent on {long_date(notice)}. Its cancellation date, {long_date(dlq['cancellation_date'])}, "
                   f"is {days_word(left)} after the insurer date. Until then the policy stays in force and payment in full ends the delinquency.")
    return {**out, "next_step": step, "rule": rule, "reason": why}


# ---------------------------------------------------------------- payments

def apply_money(data: dict, account: dict, amount: float, today: date) -> list[dict]:
    """Apply an amount to the account's billed invoices, oldest first (BR-3). Returns what went where; the rest is not applied.
    Nothing is applied on an account whose policy is cancelled."""
    policy = data["policies"].get(account["policy_id"])
    if policy and policy["status"] == "cancelled":
        return []
    applied, left = [], round(amount, 2)
    for invoice in invoices_of(data, account["account_id"]):
        if left <= 0:
            break
        if invoice_status(invoice, today) not in ("past_due", "billed"):
            continue
        part = min(left, amount_due(invoice))
        invoice["amount_paid"] = round(invoice["amount_paid"] + part, 2)
        left = round(left - part, 2)
        applied.append({"invoice_id": invoice["invoice_id"], "amount": part})
    return applied


def settle_if_paid(data: dict, account: dict, today: date) -> dict | None:
    """End the open delinquency of an account when nothing is past due any more (BR-7)."""
    dlq = open_delinquency(data, account["account_id"])
    if dlq and position(data, account, today)["past_due_amount"] <= 0:
        dlq["status"], dlq["settled_on"] = "settled", today.isoformat()
        return dlq
    return None


def return_payment(data: dict, payment: dict, reason: str, today: date, next_dlq_id) -> dict:
    """Reverse a payment the bank returned (BR-4): its invoices are unpaid again, the fee goes on the oldest of them, and a
    delinquency is opened when one of them is past due and none is open."""
    account = data["bl_accounts"][payment["account_id"]]
    touched = []
    for part in payment["applied_to"]:
        invoice = data["bl_invoices"][part["invoice_id"]]
        invoice["amount_paid"] = round(invoice["amount_paid"] - part["amount"], 2)
        touched.append(invoice)
    account["unapplied_amount"] = round(max(0.0, account["unapplied_amount"] - payment["unapplied_amount"]), 2)
    payment.update(status="returned", returned_on=today.isoformat(), return_reason=reason, applied_to=[], unapplied_amount=0.0)
    fee_on = None
    if touched:
        oldest = sorted(touched, key=lambda i: i["due_date"])[0]
        oldest["items"].append({"charge_category": "fee", "description": "Returned payment fee (BR-4)", "amount": RETURNED_PAYMENT_FEE})
        oldest["total"] = round(oldest["total"] + RETURNED_PAYMENT_FEE, 2)
        fee_on = oldest["invoice_id"]
    opened = None
    past = [i for i in touched if invoice_status(i, today) == "past_due"]
    if past and not open_delinquency(data, account["account_id"]):
        first = sorted(past, key=lambda i: i["due_date"])[0]
        opened = next_dlq_id()
        data["bl_delinquencies"][opened] = {
            "delinquency_id": opened, "account_id": account["account_id"], "policy_id": account["policy_id"], "reason": "past_due",
            "status": "open", "opened_on": today.isoformat(), "oldest_unpaid_invoice": first["invoice_id"], "steps": [],
            "cancellation_date": None, "settled_on": None}
    return {"fee_added_to": fee_on, "invoices_unpaid_again": [i["invoice_id"] for i in touched], "delinquency_opened": opened}


# ---------------------------------------------------------------- the two changes that cross systems

CANCELLATION_REASONS = {
    "non_payment": "Cancelled for non-payment of the premium.",
    "insured_request": "Cancelled at the policyholder's request.",
    "underwriting_reasons": "Cancelled by the insurer for underwriting reasons.",
    "misrepresentation": "Cancelled by the insurer for misrepresentation.",
    "risk_no_longer_exists": "Cancelled because the insured item was sold or no longer exists.",
}


def interested_parties(policy: dict, on_iso: str) -> list[str]:
    """A lender or another party the schedule names on a date. It must be told of a cancellation. The company holds no notice
    period for such a party and records no notice to it: a cancellation takes effect on its date, and the answer names the
    party so that a person tells it."""
    return list(schedule_on(policy, on_iso).get("interested_parties", []))


def told_to(parties: list[str]) -> str:
    """The sentence a cancellation adds when the schedule names a party who must be told of it; empty when none."""
    if not parties:
        return ""
    return (f" {' and '.join(parties)} {'is' if len(parties) == 1 else 'are'} named on the schedule as an interested party "
            "and must be told of the cancellation.")


def cancel_policy(data: dict, policy: dict, *, effective: str, reason: str, source: str, refund_method: str, by: str, role: str,
                  today: date, transaction_id: str) -> dict:
    """Cancel a policy: the policy record, the transaction on it, and the invoices that fall due on or after the date."""
    figures = return_premium(policy, effective, refund_method)
    parties = interested_parties(policy, effective)
    policy.update(status="cancelled", cancelled_on=effective, status_note=CANCELLATION_REASONS[reason])
    tx = {"transaction_id": transaction_id, "policy_id": policy["policy_id"], "type": "cancellation", "status": "issued",
          "effective_date": effective, "created_on": today.isoformat(), "term": 1,
          "premium_change": -figures["return_premium"] + 0.0, "annual_premium_after": figures["annual_premium"], "reason": reason,
          "source": source, "refund_method": refund_method, "note": CANCELLATION_REASONS[reason],
          "by": {"name": by, "role": role}, "currency": C.currency}
    if parties:   # only the cancellation of a policy with a lender or another named party says so
        tx["interested_parties_to_notify"] = parties
    data["policy_transactions"][transaction_id] = tx
    account = account_of_policy(data, policy["policy_id"])
    if account:   # an endorsement the cancellation overtook never took effect, so the account shows the premium without it
        account["annual_premium"] = annual_premium(policy, today.isoformat())
    voided = []
    for invoice in data["bl_invoices"].values():
        if invoice["policy_id"] == policy["policy_id"] and not invoice["voided"] and invoice["due_date"] >= effective \
                and amount_due(invoice) > 0 and invoice["amount_paid"] == 0:
            invoice.update(voided=True, void_reason=CANCELLATION_REASONS[reason])
            voided.append(invoice["invoice_id"])
    return {"transaction": tx, "figures": figures, "invoices_voided": voided, "interested_parties_to_notify": parties}


def account_of_policy(data: dict, policy_id: str) -> dict | None:
    return next((a for a in data["bl_accounts"].values() if a["policy_id"] == policy_id), None)


def losses_on_or_after(data: dict, policy_id: str, on_iso: str) -> list[dict]:
    """Losses reported on a policy with a date on or after a date: registered claims, and loss reports that give the policy number."""
    found = [{"record": c["claim_id"], "kind": "claim", "loss_date": c["loss_date"]} for c in data["claims"].values()
             if c["policy_id"] == policy_id and c["loss_date"] >= on_iso]
    for r in data["loss_reports"].values():
        if r.get("policy_number_given") == policy_id and not r.get("claim_id") and r["received"] >= on_iso:
            found.append({"record": r["loss_report_id"], "kind": "loss report", "received": r["received"]})
    return found


def reinstatement_position(data: dict, policy: dict, today: date) -> dict:
    """Whether a policy cancelled for non-payment meets the three conditions of BR-8, each measured, with the reason."""
    account = account_of_policy(data, policy["policy_id"])
    cancelled_on = policy.get("cancelled_on")
    last = next((t for t in sorted(data["policy_transactions"].values(), key=lambda t: t["transaction_id"], reverse=True)
                 if t["policy_id"] == policy["policy_id"] and t["type"] == "cancellation" and t["status"] == "issued"), None)
    out = {"policy_id": policy["policy_id"], "policy_status": policy["status"], "cancelled_on": cancelled_on,
           "cancellation_reason": last["reason"] if last else None, "rule": "BR-8", "on": today.isoformat()}
    if policy["status"] != "cancelled" or not last or last["reason"] != "non_payment" or not account:
        why = ("The policy is not cancelled." if policy["status"] != "cancelled" else
               "The policy was not cancelled for non-payment, so BR-8 does not apply: an underwriter decides." if last and last["reason"] != "non_payment"
               else "No billing account or cancellation transaction is held for the policy.")
        return {**out, "applies": False, "meets_the_rule": False, "conditions": [], "reason": why}
    owed = round(sum(i["total"] - i["amount_paid"] - i["written_off"] for i in invoices_of(data, account["account_id"])
                     if not i["voided"] and i["due_date"] < cancelled_on), 2)
    held = account["unapplied_amount"]
    days = (today - date.fromisoformat(cancelled_on)).days
    losses = losses_on_or_after(data, policy["policy_id"], cancelled_on)
    conditions = [
        {"condition": "the money held covers everything that was past due", "met": held >= owed,
         "measured": f"{usd(held)} is held unapplied; {usd(owed)} was past due, fees included."},
        {"condition": f"{REINSTATEMENT_WINDOW_DAYS} days or less since the cancellation date", "met": days <= REINSTATEMENT_WINDOW_DAYS,
         "measured": f"{long_date(today.isoformat())} is {days_word(days)} after the cancellation date, {long_date(cancelled_on)}."},
        {"condition": "no loss reported with a date on or after the cancellation date", "met": not losses,
         "measured": ("None is held." if not losses else "Held: " + "; ".join(
             f"{x['record']} ({x['kind']}, " + (f"loss on {long_date(x['loss_date'])})" if "loss_date" in x else
                                                f"received {long_date(x['received'])})") for x in losses))},
    ]
    ok = all(c["met"] for c in conditions)
    failed = [c["condition"] for c in conditions if not c["met"]]
    why = ("All three conditions of BR-8 hold: the policy may be reinstated without a gap in cover." if ok else
           "BR-8 is not met (" + "; ".join(failed) + "): an underwriter decides, and the money held is refunded if the policy is not reinstated.")
    return {**out, "applies": True, "meets_the_rule": ok, "account_id": account["account_id"], "amount_that_was_past_due": owed,
            "amount_held_unapplied": held, "days_since_the_cancellation_date": days, "losses_reported": losses,
            "conditions": conditions, "reason": why}


def reinstate_policy(data: dict, policy: dict, *, reason: str, by: str, role: str, today: date, transaction_id: str) -> dict:
    """Reinstate a cancelled policy from its cancellation date, so there is no gap: the policy record, the transaction, the
    invoices the cancellation voided, a lower premium the cancellation had overtaken, and the money held on the account.

    An endorsement dated on or after the cancellation date is in effect again. One that lowers the premium was no credit
    while the policy was cancelled, so it is credited now, on the invoices as they stand, unless they carry it already."""
    effective = policy["cancelled_on"]
    cancellation = next((t for t in sorted(data["policy_transactions"].values(), key=lambda t: t["transaction_id"], reverse=True)
                         if t["policy_id"] == policy["policy_id"] and t["type"] == "cancellation"), None)
    policy.update(status="in_force", cancelled_on=None, status_note="")
    tx = {"transaction_id": transaction_id, "policy_id": policy["policy_id"], "type": "reinstatement", "status": "issued",
          "effective_date": effective, "created_on": today.isoformat(), "term": 1,
          "premium_change": -cancellation["premium_change"] + 0.0 if cancellation else 0.0,
          "annual_premium_after": annual_premium(policy, today.isoformat()), "reason": reason, "source": "insurer", "refund_method": None,
          "note": f"Reinstated with effect from {long_date(effective)}, the cancellation date, so there is no gap in cover.",
          "by": {"name": by, "role": role}, "currency": C.currency}
    data["policy_transactions"][transaction_id] = tx
    restored, applied = [], []
    account = account_of_policy(data, policy["policy_id"])
    if account:
        account["annual_premium"] = annual_premium(policy, today.isoformat())   # in force again, with every endorsement in effect
        for invoice in invoices_of(data, account["account_id"]):
            if invoice["voided"]:
                invoice.update(voided=False, void_reason="")
                restored.append(invoice["invoice_id"])
        for moved in endorsement_premiums(policy):
            if moved["premium_change"] < 0 and moved["effective"] >= effective:
                credit_a_lower_premium(moved, moved["effective"] <= today.isoformat(), account, invoices_of(data, account["account_id"]),
                                       [p for p in data["bl_payments"].values() if p["account_id"] == account["account_id"]])
        if account["unapplied_amount"] > 0:
            applied = apply_money(data, account, account["unapplied_amount"], today)
            account["unapplied_amount"] = round(account["unapplied_amount"] - sum(a["amount"] for a in applied), 2)
        for q in data["bl_delinquencies"].values():
            if q["account_id"] == account["account_id"] and q["status"] == "policy_cancelled":
                q["steps"].append({"step": "reinstatement", "done_on": today.isoformat(), "by": {"role": role}})
                if position(data, account, today)["past_due_amount"] <= 0:
                    q["status"], q["settled_on"] = "settled", today.isoformat()
                else:
                    q["status"], q["cancellation_date"] = "open", None
                    q["steps"] = [s for s in q["steps"] if s["step"] == "reinstatement"]
    return {"transaction": tx, "invoices_restored": restored, "held_money_applied": applied}
