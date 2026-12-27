"""Seed data, billing: the billing rules, billing accounts, invoices, payments and delinquencies.

Every account bills one policy of the policy system. The dates are counted from the insurer date, so the same date gives
the same data. The first thirteen accounts are each planted for one case of SCENARIOS.md; the comment above it says which. Every other
policy has a plain account that is up to date, built at the end of build_billing and numbered after the highest case number.
The build stops when two accounts have one number, two invoices have one number, two delinquencies have one number or two
accounts bill one policy.
"""

from __future__ import annotations

from .company import C

import copy

from datetime import date, timedelta

from .seed_policy import annual_premium, endorsement_premiums
from .seed_producers import BROKERS, PLACED_BY

INSTALMENTS = {"annual": 1, "quarterly": 4, "monthly": 12}
DAYS_BETWEEN = {"annual": 365, "quarterly": 91, "monthly": 30}
INSTALMENT_FEE = 3.0
RETURNED_PAYMENT_FEE = 25.0
BILLED_DAYS_BEFORE_DUE = 20
REMINDER_AFTER_DAYS = 5
NOTICE_AFTER_DAYS = 10
NOTICE_PERIOD_DAYS = 15
REINSTATEMENT_WINDOW_DAYS = 30
REFUND_CLERK_LIMIT = 500.0
WRITE_OFF_CLERK_LIMIT = 10.0

BILLING_RULES = {
    "rules_id": "TMI-BIL-BR-1", "title": "Billing and collections rules", "version": "2",
    "how_to_apply": "The rules are applied to one billing account at a time. The system counts every day and adds every amount: "
                    "use its figures. A number of days exactly on a limit meets the limit.",
    "rules": [
        {"rule_id": "BR-1", "name": "Payment plans",
         "text": "A policy is paid on one of three plans. Annual: one invoice. Quarterly: four invoices, 91 days apart. Monthly: "
                 f"twelve invoices, 30 days apart, each with an instalment fee of {C.money(3, 2)}. An endorsement that raises "
                 "the premium in the middle of the period is billed in one more invoice, on its effective date, with no "
                 "instalment fee. An endorsement that lowers the premium is no invoice: the return premium is spread evenly "
                 "over the invoices not yet paid, as a credit on each. Only what they cannot take was paid too much, and that "
                 "part is held on the account as unapplied money. Before the endorsement takes effect, only the invoices "
                 "that fall due on or after its effective date are credited, and what they cannot take is not returned until "
                 "that date."},
        {"rule_id": "BR-2", "name": "Billing and due dates",
         "text": "An invoice is billed 20 days before its due date, and no earlier than the first day of the policy period. "
                 "It is past due from the day after its due date while any of it is unpaid."},
        {"rule_id": "BR-3", "name": "Applying a payment",
         "text": "A payment is applied to the oldest invoice that is billed and not paid in full, then to the next. Money that "
                 "is more than the billed invoices need, or that arrives on an account whose policy is cancelled, is held on "
                 "the account as unapplied. Unapplied money that covers what is past due is applied before any notice is sent."},
        {"rule_id": "BR-4", "name": "Returned payment",
         "text": "When the bank returns a payment, the payment is reversed, the invoices it paid are unpaid again from their own "
                 f"due dates, and a returned payment fee of {C.money(25, 2)} is added to the oldest of them."},
        {"rule_id": "BR-5", "name": "Reminder",
         "text": "When the oldest unpaid invoice is 5 days or more past due, a reminder is sent to the policyholder."},
        {"rule_id": "BR-6", "name": "Notice of cancellation",
         "text": "When the oldest unpaid invoice is 10 days or more past due and a reminder has been sent, a notice of "
                 "cancellation is sent. It gives 15 days of notice: the cancellation date in the notice is the day 15 days "
                 "after the notice is sent."},
        {"rule_id": "BR-7", "name": "Cancellation for non-payment",
         "text": "On or after the cancellation date in the notice, when any past due amount is still unpaid, the policy is "
                 "cancelled for non-payment with effect from that cancellation date. Payment of everything past due before the "
                 "policy is cancelled ends the delinquency and the policy stays in force. A credit for a lower premium that "
                 "leaves nothing past due ends it in the same way, on the day the lower premium takes effect, and no earlier "
                 "than the day of a reminder or a notice already sent on it."},
        {"rule_id": "BR-8", "name": "Reinstatement",
         "text": "A policy cancelled for non-payment is reinstated without a gap in cover when three things hold: the money "
                 "held on the account covers everything that was past due, fees included; it is 30 days or less since the "
                 "cancellation date; and no loss is reported with a date on or after the cancellation date. When any of the "
                 "three fails, an underwriter decides, and the money held is refunded if the policy is not reinstated."},
        {"rule_id": "BR-9", "name": "Refunds and write-offs",
         "text": "Unapplied money on an account with nothing due is refunded to the payer. A billing clerk approves a refund up "
                 f"to {C.money(500, 2)}; a larger refund needs the billing supervisor. A billing clerk may write off an unpaid amount "
                 f"of up to {C.money(10, 2)} on one invoice; a larger write-off needs the billing supervisor."},
        {"rule_id": "BR-10", "name": "Agency bill",
         "text": "On an agency bill account the broker collects the premium and pays the insurer. No reminder and no notice of "
                 "cancellation is sent to the policyholder: a past due amount is referred to the broker accounts team."},
    ],
}


# The accounts that are no case of the billing desk (see the end of build_billing).
PLAN_PATTERN = ("annual", "quarterly", "annual", "monthly")
METHOD_PATTERN = ("bank_debit", "card", "bank_transfer")
ANNUAL_ONLY = {"POL-2019": "annual"}   # paid for the year: the receipt in suspense (seed_ledger) matches nothing on it
FIRST_ACCOUNT_NUMBER = 9101             # where the numbering starts when no case is built


def _iso(today: date, days_ago: int) -> str:
    return (today - timedelta(days=days_ago)).isoformat()


def _account(today, policies, number, policy_id, plan, first_due_ago, paid, *, method="bank_debit", billing_method="direct_bill",
             broker_id=None):
    """One account with its invoices, and a payment for each of the first `paid` instalments, received on the due date.
    An invoice is billed 20 days before it falls due and never before the first day of the period, the day the policy
    system wrote the policy (BR-2)."""
    policy = policies[policy_id]
    names = {bid: name for bid, name, *_ in BROKERS}
    if broker_id and broker_id not in names:
        raise ValueError(f"Account BA-{number} for {policy_id} is billed through {broker_id}, which is not one of the brokers "
                         f"({', '.join(names)}). In this book an agency bill account is collected by a broker.")
    if (billing_method == "agency_bill") != bool(broker_id):
        raise ValueError(f"Account BA-{number} for {policy_id} is {billing_method} with "
                         f"{'broker ' + broker_id if broker_id else 'no broker'}. An agency bill account names the broker who "
                         "collects it, and a direct bill account names none.")
    if broker_id and broker_id != PLACED_BY.get(policy_id):
        raise ValueError(f"Account BA-{number} for {policy_id} is billed through {broker_id}, but the register gives "
                         f"{PLACED_BY.get(policy_id) or 'no broker'} as the broker who placed it. An agency bill account is "
                         "collected by the broker of record.")
    broker = names[broker_id] if broker_id else None   # the name on the register
    premium = annual_premium(policy)
    count = INSTALMENTS[plan]
    each = round(premium / count, 2)
    account_id = f"BA-{number}"
    account = {"account_id": account_id, "account_number": f"TMI-{number}-{policy_id[-4:]}", "holder": policy["holder"],
               "policy_id": policy_id, "billing_method": billing_method, "broker": broker, "broker_id": broker_id, "payment_plan": plan,
               "payment_method": method, "annual_premium": premium, "unapplied_amount": 0.0, "currency": C.currency,
               "notes": [], "review_drafts": [], "refund_request_drafts": []}
    invoices, payments = {}, {}
    for i in range(count):
        due_ago = first_due_ago - DAYS_BETWEEN[plan] * i
        amount = each if i < count - 1 else round(premium - each * (count - 1), 2)
        items = [{"charge_category": "premium", "description": f"Premium, instalment {i + 1} of {count}", "amount": amount}]
        if plan == "monthly":
            items.append({"charge_category": "fee", "description": "Instalment fee (BR-1)", "amount": INSTALMENT_FEE})
        total = round(sum(x["amount"] for x in items), 2)
        invoice_id = f"INV-{number}-{i + 1:02d}"
        invoices[invoice_id] = {"invoice_id": invoice_id, "account_id": account_id, "policy_id": policy_id, "instalment": i + 1,
                                "of": count, "for_endorsement": None,
                                "bill_date": max(_iso(today, due_ago + BILLED_DAYS_BEFORE_DUE), policy["period_start"]),
                                "due_date": _iso(today, due_ago), "items": items, "total": total, "amount_paid": 0.0,
                                "written_off": 0.0, "voided": False, "void_reason": "", "currency": C.currency}
        if i < paid:
            _pay(account, invoices, payments, due_ago, total, method, applied=[(invoice_id, total)])
    return account, invoices, payments


def _pay(account, invoices, payments, received_ago, amount, method, *, applied=(), reference=None):
    """Add one payment, received so many days before the insurer date. `applied` lists the invoices it paid; what is left
    of the amount is unapplied on the account."""
    number = account["account_id"][3:]
    payment_id = f"PAY-{number}-{len(payments) + 1:02d}"
    used = round(sum(a for _, a in applied), 2)
    payments[payment_id] = {"payment_id": payment_id, "account_id": account["account_id"], "received_date": None,
                            "_received_ago": received_ago, "amount": float(amount), "method": method,
                            "reference": reference if reference is not None else account["account_number"],
                            "status": "posted", "applied_to": [{"invoice_id": i, "amount": a} for i, a in applied],
                            "unapplied_amount": round(amount - used, 2), "returned_on": None, "return_reason": None,
                            "currency": C.currency}
    for invoice_id, a in applied:
        invoices[invoice_id]["amount_paid"] = round(invoices[invoice_id]["amount_paid"] + a, 2)
    account["unapplied_amount"] = round(account["unapplied_amount"] + amount - used, 2)
    return payments[payment_id]


def _premium_on(invoice: dict) -> float:
    return round(sum(x["amount"] for x in invoice["items"] if x["charge_category"] == "premium"), 2)


def _credit(invoice: dict, amount: float, what: str) -> None:
    invoice["items"].append({"charge_category": "premium", "description": what, "amount": -amount})
    invoice["total"] = round(invoice["total"] - amount, 2)


def credit_a_lower_premium(moved: dict, in_effect: bool, account: dict, invoices: list, payments: list,
                           marked: dict | None = None) -> None:
    """Credit on the invoices of one account the premium one endorsement took off. The build and a reinstatement both use
    it. An account that carries the credit of that endorsement already is left as it is.

    The credit is spread evenly over the invoices not yet paid; before the effective date only over those that fall due on
    or after that date. What they cannot take was paid too much: once the endorsement is in effect that part comes off the
    invoices paid last, and the same part of their payments is money held unapplied on the account. `marked`, when given,
    collects for each invoice the endorsements whose credit took away an amount not yet paid on it."""
    left, what = round(-moved["premium_change"], 2), f"Return premium, endorsement {moved['endorsement_id']}"
    if any(x["description"] == what for i in invoices for x in i["items"]):
        return
    by_due = sorted(invoices, key=lambda i: (i["due_date"], i["invoice_id"]))

    def room(invoice):   # the premium on an invoice that is not paid yet
        return round(min(invoice["total"] - invoice["amount_paid"] - invoice["written_off"], _premium_on(invoice)), 2)

    unpaid = [i for i in by_due if not i["voided"] and room(i) > 0 and not (not in_effect and i["due_date"] < moved["effective"])]
    for evenly in (True, False):   # an even share each, then what a smaller invoice could not take, the earliest first
        for at, invoice in enumerate(unpaid):
            part = round(min(room(invoice), left / (len(unpaid) - at) if evenly else left), 2)
            if part > 0:
                _credit(invoice, part, what)
                left = round(left - part, 2)
                if marked is not None:
                    marked.setdefault(invoice["invoice_id"], set()).add(moved["endorsement_id"])
    if not in_effect:
        return
    for invoice in reversed(by_due):
        for payment in reversed(payments):
            for applied in payment["applied_to"]:
                part = round(min(left, applied["amount"], _premium_on(invoice)), 2)
                if payment["status"] != "posted" or applied["invoice_id"] != invoice["invoice_id"] or part <= 0:
                    continue
                _credit(invoice, part, what)
                invoice["amount_paid"] = round(invoice["amount_paid"] - part, 2)
                applied["amount"] = round(applied["amount"] - part, 2)
                payment["unapplied_amount"] = round(payment["unapplied_amount"] + part, 2)
                account["unapplied_amount"] = round(account["unapplied_amount"] + part, 2)
                left = round(left - part, 2)
            payment["applied_to"] = [a for a in payment["applied_to"] if a["amount"] > 0]


def _bill_endorsements(today: date, policy: dict, account: dict, invoices: dict, payments: dict) -> dict:
    """Bill what the endorsements of one policy moved (BR-1), on the account as built so far, and show the annual premium
    as it stands on the insurer date.

    An additional premium is one more invoice, billed on the effective date. One that has fallen due was paid on its due
    date, unless an older invoice was unpaid on that date: a payment goes to the oldest invoice first (BR-3), so it is
    unpaid too. An older invoice that a payment had paid by then counts as paid on that date, also when the bank returned
    the payment later. On a cancelled policy one that falls due on or after the cancellation date is void, like the
    instalments.

    A premium that goes down is no invoice and no money. It is spread evenly over the invoices not yet paid, as a credit
    on the premium of each; before its effective date only over those that fall due on or after that date. What they
    cannot take was paid too much: once the endorsement is in effect that part comes off the invoices paid last, and the
    same part of their payments is money held unapplied on the account (BR-1, BR-3), which BR-9 refunds when nothing is
    due. So the money held on an account is always money that came in, and once every endorsement is in effect the
    premium on the invoices is the premium charged for the period. A reduction that a cancellation overtook is no credit:
    it never took effect, and the invoices it would have lowered fall due after the policy stopped. A reinstatement puts
    it in effect again and credits it then (lifecycle.reinstate_policy). Gives for each invoice the endorsements whose
    credit took away an amount not yet paid on it."""
    marked = {}
    number = account["account_id"][3:]
    account["annual_premium"] = annual_premium(policy, today.isoformat())
    stopped = policy.get("cancelled_on") if policy["status"] == "cancelled" else None
    for moved in endorsement_premiums(policy):
        effective_ago = (today - date.fromisoformat(moved["effective"])).days
        if moved["premium_change"] < 0:
            if stopped and moved["effective"] >= stopped:   # the cancellation overtook it: it never took effect
                continue
            credit_a_lower_premium(moved, effective_ago >= 0, account, list(invoices.values()), list(payments.values()), marked)
            continue
        due_ago = effective_ago - BILLED_DAYS_BEFORE_DUE
        invoice_id = f"INV-{number}-{len(invoices) + 1:02d}"
        invoices[invoice_id] = {"invoice_id": invoice_id, "account_id": account["account_id"], "policy_id": policy["policy_id"],
                                "instalment": None, "of": None, "for_endorsement": moved["endorsement_id"],
                                "bill_date": _iso(today, effective_ago), "due_date": _iso(today, due_ago),
                                "items": [{"charge_category": "premium", "amount": moved["premium_change"],
                                           "description": f"Additional premium, endorsement {moved['endorsement_id']}"}],
                                "total": moved["premium_change"], "amount_paid": 0.0, "written_off": 0.0, "voided": False,
                                "void_reason": "", "currency": C.currency}
        due = invoices[invoice_id]["due_date"]
        # the invoices a payment had paid on that date, where the bank returned the payment only later
        paid_then = {i for p in payments.values() for i in p.get("_had_paid", ())
                     if _iso(today, p["_received_ago"]) <= due < p["returned_on"]}
        if stopped and due >= stopped:
            invoices[invoice_id].update(voided=True, void_reason=policy.get("status_note") or "The policy was cancelled.")
        elif due_ago >= 0 and not any(
                not i["voided"] and i["invoice_id"] not in paid_then and round(i["total"] - i["amount_paid"] - i["written_off"], 2) > 0
                for i in invoices.values() if i["invoice_id"] != invoice_id and i["due_date"] <= due):
            _pay(account, invoices, payments, due_ago, moved["premium_change"], account["payment_method"],
                 applied=[(invoice_id, moved["premium_change"])])
    return marked


def _delinquency(today, number, account, invoice, steps=(), *, status="open", opened_ago=None):
    """A delinquency on an account: opened the day after the oldest unpaid invoice fell due, with the notices sent so far."""
    due = date.fromisoformat(invoice["due_date"])
    opened = _iso(today, opened_ago) if opened_ago is not None else (due + timedelta(days=1)).isoformat()
    done, cancellation_date = [], None
    for step, ago in steps:
        done.append({"step": step, "done_on": _iso(today, ago),
                     "by": {"role": "billing supervisor" if step == "cancellation" else "billing clerk"}})
        if step == "notice_of_cancellation":
            cancellation_date = _iso(today, ago - NOTICE_PERIOD_DAYS)
    return {"delinquency_id": f"DLQ-{number}", "account_id": account["account_id"], "policy_id": account["policy_id"],
            "reason": "past_due", "status": status, "opened_on": opened, "oldest_unpaid_invoice": invoice["invoice_id"],
            "steps": done, "cancellation_date": cancellation_date, "settled_on": None}


def build_billing(today: date, policies: dict) -> dict:
    accounts, invoices, payments, delinquencies = {}, {}, {}, {}

    def add(account, invs, pays, *dlqs):
        marked = _bill_endorsements(today, policies[account["policy_id"]], account, invs, pays)
        for p in pays.values():  # a payment made on a due date carries the days, turned into a date here
            p["received_date"] = _iso(today, p.pop("_received_ago"))
            p.pop("_had_paid", None)
        # No account, invoice, delinquency or policy is written twice: a second one would take the place of the first without
        # a word. A case is added before the plain accounts are built, and each message says so where that is the way out.
        account_id, policy_id = account["account_id"], account["policy_id"]
        if account_id in accounts:
            raise ValueError(f"Account {account_id} for {policy_id} has the number of the account already built for "
                             f"{accounts[account_id]['policy_id']}. Every account has a number of its own. A case is added "
                             "before the loop that builds the plain accounts, with the next number after the highest case "
                             "number.")
        twice = next((a["account_id"] for a in accounts.values() if a["policy_id"] == policy_id), None)
        if twice:
            raise ValueError(f"Account {account_id} bills {policy_id}, which account {twice} bills already. Every policy "
                             "has one billing account. A case is added before the loop that builds the plain accounts, on a "
                             "policy no other case bills.")
        for invoice_id in invs:
            if invoice_id in invoices:
                raise ValueError(f"Invoice {invoice_id} of account {account_id} for {policy_id} has the number of an invoice "
                                 f"already built on account {invoices[invoice_id]['account_id']}. Every invoice has a number "
                                 "of its own: number it after the account it is on.")
        for q in dlqs:
            if q["delinquency_id"] in delinquencies:
                raise ValueError(f"Delinquency {q['delinquency_id']} of account {account_id} for {policy_id} has the number "
                                 f"of the delinquency already built on account "
                                 f"{delinquencies[q['delinquency_id']]['account_id']}. Every delinquency has a number of its "
                                 "own: give it the next number after the highest one.")
        accounts[account_id] = account
        invoices.update(invs)
        payments.update(pays)
        for q in dlqs:
            if q["status"] == "open" and not any(
                    not i["voided"] and i["due_date"] < today.isoformat()
                    and round(i["total"] - i["amount_paid"] - i["written_off"], 2) > 0 for i in invs.values()):
                # A lower premium took away what was past due. The delinquency ends on the day the last such credit took
                # effect (BR-7). Where that is before the day it would have opened, nothing was ever past due: none is held,
                # unless a step (a reminder or a notice of cancellation) has gone on it. That one is kept, because the
                # document of the step names it, and ends no earlier than its last step. A credit is the only thing the
                # build lets take away what was past due; with none to name, the delinquency ends the day it opened. Only a
                # credit on an amount not yet paid counts, not the part of a credit that came off an invoice paid long ago.
                credits = {e for i in invs.values() if not i["voided"] and i["due_date"] < today.isoformat()
                           for e in marked.get(i["invoice_id"], ())}
                took_effect = max((m["effective"] for m in endorsement_premiums(policies[account["policy_id"]])
                                   if m["endorsement_id"] in credits), default=q["opened_on"])
                if took_effect < q["opened_on"] and not q["steps"]:
                    continue
                q.update(status="settled", settled_on=max(took_effect, q["opened_on"], *(s["done_on"] for s in q["steps"])))
            delinquencies[q["delinquency_id"]] = q

    # BA-9101, POL-2001: monthly and up to date. The next invoice is billed and not yet due.
    add(*_account(today, policies, 9101, "POL-2001", "monthly", 205, 7))

    # BA-9102, POL-2004: 12 days past due, reminder sent on day 5. The notice of cancellation is due (BR-6).
    a, i, p = _account(today, policies, 9102, "POL-2004", "monthly", 72, 2)
    add(a, i, p, _delinquency(today, 9301, a, i["INV-9102-03"], [("reminder", 7)]))

    # BA-9103, POL-2005: 4 days past due. Nothing is due yet: a reminder goes at 5 days (BR-5).
    a, i, p = _account(today, policies, 9103, "POL-2005", "monthly", 244, 8)
    add(a, i, p, _delinquency(today, 9302, a, i["INV-9103-09"]))

    # BA-9104, POL-2007: quarterly, exactly 5 days past due, no reminder yet. Exactly on the limit: the reminder is due.
    a, i, p = _account(today, policies, 9104, "POL-2007", "quarterly", 278, 3, method="card")
    add(a, i, p, _delinquency(today, 9303, a, i["INV-9104-04"]))

    # BA-9105, POL-2006: 31 days past due and a second invoice 1 day past due. Reminder on day 5, notice on day 10, and
    # the cancellation date in the notice passed 6 days before the insurer date. Cancellation for non-payment may go (BR-7).
    a, i, p = _account(today, policies, 9105, "POL-2006", "monthly", 91, 2)
    add(a, i, p, _delinquency(today, 9304, a, i["INV-9105-03"], [("reminder", 26), ("notice_of_cancellation", 21)]))

    # BA-9106, POL-2009: the cancellation date in the notice is the insurer date itself. On the date: cancellation may go.
    a, i, p = _account(today, policies, 9106, "POL-2009", "monthly", 205, 6)
    add(a, i, p, _delinquency(today, 9305, a, i["INV-9106-07"], [("reminder", 20), ("notice_of_cancellation", 15)]))

    # BA-9107, POL-2016: the cancellation date in the notice is the day after the insurer date. Not yet.
    a, i, p = _account(today, policies, 9107, "POL-2016", "monthly", 144, 4)
    add(a, i, p, _delinquency(today, 9306, a, i["INV-9107-05"], [("reminder", 19), ("notice_of_cancellation", 14)]))

    # BA-9108, POL-2010: quarterly. The fourth instalment was paid by bank debit on its due date, 9 days before the insurer
    # date, and the bank returned the payment 6 days before it. The invoice is unpaid again from its own due date, with the
    # returned payment fee, and no reminder has gone. A reader of the payments alone takes the account for paid.
    a, i, p = _account(today, policies, 9108, "POL-2010", "quarterly", 282, 4)
    returned = p["PAY-9108-04"]
    returned["_had_paid"] = [part["invoice_id"] for part in returned["applied_to"]]   # paid from the due date to the return
    returned.update(status="returned", returned_on=_iso(today, 6), return_reason="insufficient_funds", applied_to=[])
    inv = i["INV-9108-04"]
    inv["amount_paid"] = 0.0
    inv["items"].append({"charge_category": "fee", "description": "Returned payment fee (BR-4)", "amount": RETURNED_PAYMENT_FEE})
    inv["total"] = round(inv["total"] + RETURNED_PAYMENT_FEE, 2)
    add(a, i, p, _delinquency(today, 9307, a, inv, opened_ago=6))

    # BA-9109, POL-2011: annual, paid twice: by card on the due date and again by bank transfer 3 days later. The second
    # payment is unapplied. A refund is due, and it is over the clerk's limit (BR-9).
    a, i, p = _account(today, policies, 9109, "POL-2011", "annual", 60, 1, method="card")
    _pay(a, i, p, 57, i["INV-9109-01"]["total"], "bank_transfer")
    add(a, i, p)

    # BA-9110, POL-2012: annual, paid in full.
    add(*_account(today, policies, 9110, "POL-2012", "annual", 200, 1, method="bank_transfer"))

    # BA-9111, POL-2014: quarterly, the second instalment 8 days past due on the invoice. The money arrived 10 days before
    # the insurer date by bank transfer with the holder's name as its reference, and sits unapplied. A reminder was sent on
    # day 5. The payment is to be applied (BR-3); no notice of cancellation is due.
    a, i, p = _account(today, policies, 9111, "POL-2014", "quarterly", 99, 1, method="bank_transfer")
    _pay(a, i, p, 10, i["INV-9111-02"]["total"], "bank_transfer", reference="A WHITLOCKE")
    add(a, i, p, _delinquency(today, 9308, a, i["INV-9111-02"], [("reminder", 3)]))

    # BA-9112, POL-2013: the policy the policy system holds as cancelled for non-payment, 40 days before the insurer date.
    # Two instalments were unpaid. Everything past due arrived by bank transfer 5 days before the insurer date, 35 days
    # after the cancellation date, and is held unapplied. The loss report LR-3003 gives a loss after the cancellation date.
    # Reinstatement under BR-8 fails on two counts.
    a, i, p = _account(today, policies, 9112, "POL-2013", "monthly", 170, 3)
    for invoice in i.values():  # the invoices that fell due on or after the cancellation date are void
        if date.fromisoformat(invoice["due_date"]) >= today - timedelta(days=40):
            invoice.update(voided=True, void_reason="The policy was cancelled for non-payment.")
    owed = round(i["INV-9112-04"]["total"] + i["INV-9112-05"]["total"], 2)
    _pay(a, i, p, 5, owed, "bank_transfer")
    add(a, i, p, _delinquency(today, 9309, a, i["INV-9112-04"],
                              [("reminder", 75), ("notice_of_cancellation", 55), ("cancellation", 40)], status="policy_cancelled"))

    # BA-9113, POL-2018: agency bill. The broker collects. An instalment is 20 days past due on the broker's statement.
    # No reminder and no notice go to the policyholder (BR-10).
    a, i, p = _account(today, policies, 9113, "POL-2018", "quarterly", 111, 1, method="broker_statement",
                       billing_method="agency_bill", broker_id=PLACED_BY["POL-2018"])   # the policy's broker on the register
    add(a, i, p, _delinquency(today, 9310, a, i["INV-9113-02"]))

    # Every other policy has an account too: BA-9114 onwards, in the order the policy system lists them (BA-9151 to BA-9180
    # are the thirty of the investigations cases). They are numbered after the highest case number. One more case moves up
    # the accounts of the policies listed before its policy; those listed after it keep their number and take the plan and
    # the way of paying of the place before. These are the accounts
    # nobody has to look at. Each is up to date: every instalment that has fallen due was paid on its due date, and none
    # holds unapplied money, a returned payment or a delinquency. The plan and the way of paying follow a fixed pattern,
    # so the book is a mix of annual, quarterly and monthly payers. What an endorsement moved is billed on every account,
    # these and the thirteen above, when the account is added (see _bill_endorsements).
    billed = {a["policy_id"] for a in accounts.values()}
    number = max((int(a[3:]) for a in accounts), default=FIRST_ACCOUNT_NUMBER - 1)   # after the highest case number
    for index, policy_id in enumerate(p for p in policies if p not in billed):   # in the order the policy system lists them
        number += 1
        plan = ANNUAL_ONLY.get(policy_id) or PLAN_PATTERN[index % len(PLAN_PATTERN)]
        start_ago = (today - date.fromisoformat(policies[policy_id]["period_start"])).days
        fallen_due = sum(1 for i in range(INSTALMENTS[plan]) if start_ago - DAYS_BETWEEN[plan] * i >= 0)
        account, invs, pays = _account(today, policies, number, policy_id, plan, start_ago, fallen_due,
                                       method=METHOD_PATTERN[index % len(METHOD_PATTERN)])
        add(account, invs, pays)

    return {"bl_rules": {BILLING_RULES["rules_id"]: copy.deepcopy(BILLING_RULES)}, "bl_accounts": accounts, "bl_invoices": invoices, "bl_payments": payments,
            "bl_delinquencies": delinquencies, "bl_disbursements": {}}
