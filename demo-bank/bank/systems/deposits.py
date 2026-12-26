"""Account servicing: deposit products, balances by type, holds, standing orders, direct debits, statements and interest."""

from __future__ import annotations

import re
from datetime import date, timedelta
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import BaseModel, Field

from ..common import Ctx, conflict, listing, make_subapp, not_found, reg
from ..fields import DraftVersion, FiniteNumber, NameOrAgent, PersonName, ReadableText
from ..store import now_iso
from .authority import credit_account, draft_named, require, signed
from .core_checks import fee_kind, fee_sums

KEY = "deposits"
TITLE = "Account servicing"
LINE = ("Deposit products, an account's balances by type, holds, standing orders, direct debit mandates and collections, "
        "statements, interest, and a check of all of them against the booked entries.")

DAYS_HELD = 90  # the core system gives the booked entries of the last 90 days
MONTHLY_FEE = "Monthly account fee"  # the kind of fee the terms of the current account give a ground to pay back
REFUND_RULE = "MTB-AUTH-01"


class ReleaseHold(BaseModel):
    released_by: PersonName = Field(..., description="The person who releases the hold.")
    reason: str = Field(..., min_length=1, description="Why the hold is released, in a sentence.")


class CancelInstruction(BaseModel):
    requested_by: PersonName = Field(..., description="The person who cancels it for the customer.")
    note: str = Field("", description="Optional. What the customer asked for, in plain sentences.")


class RefundClaim(BaseModel):
    collection_ids: list[str] = Field(..., min_length=1, description="The collections the claim is for, for example DDC-5004. "
                                      "Each must be a collected collection of this mandate.")
    reason: Literal["collected_after_cancellation", "amount_above_mandate_limit", "collected_twice", "not_authorised"] = Field(
        ..., description="Why the customer should have the money back.")
    amount_claimed: FiniteNumber = Field(..., gt=0, description="The amount claimed. It must equal the total the bank works out for the reason: "
                                  "the whole collections, or for amount_above_mandate_limit the part above the limit.")
    explanation: str = Field(..., min_length=1, description="The facts the claim rests on, with the ids and the dates, in plain sentences.")
    drafted_by: NameOrAgent = Field("agent", description="Who wrote the draft. Free text. Default is agent.")


class FeeRefund(BaseModel):
    transaction_id: str = Field(..., min_length=1, description="The fee to pay back, the id of its booked entry, for example TXN-100901-0019.")
    ground: Literal["second_fee_in_month", "fee_waived"] = Field(
        ..., description="second_fee_in_month: more than one monthly account fee stands in the calendar month. fee_waived: enough was paid "
                         "in during the month before.")
    approved_by: PersonName = Field(..., description="The person who approves the refund, by name or staff id as list_bank_staff gives it.")
    reason: ReadableText = Field(..., description="Why the fee is paid back, in a sentence.")


class PaymentRefund(BaseModel):
    transaction_id: str = Field(..., min_length=1, description="The payment made in error, the id of its booked entry, for example TXN-101401-0013.")
    approved_by: PersonName = Field(..., description="The person who approves the refund, by name or staff id as list_bank_staff gives it.")
    reason: ReadableText = Field(..., description="Why the payment is paid back, in a sentence.")


class ClaimDecision(BaseModel):
    draft_version: DraftVersion = Field(..., description="The version of the saved claim that is decided, as list_direct_debit_refund_claims gives it.")
    decision: Literal["pay", "reject"] = Field(..., description="pay credits the amount claimed to the account. reject pays nothing.")
    decided_by: PersonName = Field(..., description="The person who decides, by name or staff id as list_bank_staff gives it.")
    reason: ReadableText = Field(..., description="Why the claim is paid or rejected, in a sentence.")


def money(x: float, ccy: str = "USD") -> str:
    return f"{ccy} {x:,.2f}"


def closing_balance(data: dict, account: dict, day: str) -> float:
    """The booked balance at the end of a day: the balance now, less every entry booked after that day."""
    later = sum(t["amount"] if t["direction"] == "credit" else -t["amount"]
                for t in data["transactions"].values() if t["account_id"] == account["account_id"] and t["date"] > day)
    return round(account["balance"] - later, 2)


def product_of(data: dict, account: dict) -> dict | None:
    return next((p for p in data["dep_products"].values() if p["name"] == account["product"]), None)


def interest_for_a_day(balance: float, tiers: list) -> list[float]:
    """The interest of one day on each tier, not rounded."""
    out, floor = [], 0.0
    for tier in tiers:
        top = tier["balance_up_to"]
        part = max(0.0, (balance if top is None else min(balance, top)) - floor)
        out.append(part * tier["rate_percent_a_year"] / 100 / 365)
        if top is None:
            break
        floor = top
    return out


def names_entry(text: str, transaction_id: str) -> bool:
    return re.search(rf"(?<![\w-]){re.escape(transaction_id)}(?![\w-])", text) is not None


def paid_back_by(data: dict, account_id: str, transaction_id: str) -> str:
    """The id of the first credit on the account that names this entry, whichever system booked it, or an empty text."""
    return min((t["transaction_id"] for t in data["transactions"].values() if t["account_id"] == account_id
                and t["direction"] == "credit" and names_entry(t["narrative"], transaction_id)), default="")


def complaint_with_redress(data: dict, transaction_id: str) -> dict | None:
    """The answered complaint that credited a redress and names this entry, in its linked records or in what was sent. Its
    redress may be the refund, and the entry of a redress need not name what it pays back."""
    for c in sorted(data["complaints"].values(), key=lambda c: c["complaint_id"]):
        sent = c.get("sent") or {}
        if sent.get("redress_amount", 0) > 0:
            said = " ".join(sent.get(k) or "" for k in ("response_text", "log_entry", "redress_description"))
            if transaction_id in (c.get("linked") or {}).get("transaction_ids", []) or names_entry(said, transaction_id):
                return c
    return None


def fee_ground(sums: dict, product: dict, fee: dict, ground: str) -> tuple[bool, str]:
    """Whether a ground to pay a monthly account fee back holds on the records, and the sentence that says so with the figures.
    The figures are those of work_out_account_fees."""
    month, terms = fee["date"][:7], product["terms_document"]
    if ground == "second_fee_in_month":
        fees = [f for f in sums["fees"] if f["kind"] == MONTHLY_FEE and f["date"][:7] == month]
        standing = [f["transaction_id"] for f in fees if not f["refunded_by"]]
        text = (f"{len(fees)} monthly account fee{'' if len(fees) == 1 else 's'} {'was' if len(fees) == 1 else 'were'} charged in {month} and "
                f"{len(standing)} {'has' if len(standing) == 1 else 'have'} not been refunded ({', '.join(standing)}). {terms} clause 2.3 allows one.")
        return len(standing) > 1, text
    before = (date.fromisoformat(f"{month}-01") - timedelta(days=1)).isoformat()[:7]
    row = next((m for m in sums["by_month"] if m["month"] == before), None)
    paid, least = row["paid_in_counted"] if row else 0.0, product["fee_waived_from"]
    text = (f"{terms} clause 2.2 waives the fee of {month} when at least {money(least)} was paid in during {before}, the customer's own "
            f"accounts not counted, and the records show {money(paid)}.")
    if paid >= least:  # a month the records hold only in part is enough once the part reaches it
        return True, text
    if not (row and row["whole_month_in_records"]):
        return False, text + (f" The records begin on {sums['records_from']} and do not cover the whole of {before}, so whether the fee was "
                              "waived is not known.")
    return False, text + " The fee was due."


def claim_fault(data: dict, m: dict, rows: list, reason: str) -> str:
    """Why the reason of a refund claim does not hold on the records, or an empty text when it holds for every collection."""
    mid = m["mandate_id"]
    for c in rows:
        cid, due = c["collection_id"], c["due_date"]
        after = bool(m["cancelled_on"]) and due > m["cancelled_on"]
        if reason == "collected_after_cancellation" and not after:
            return (f"Mandate {mid} was cancelled on {m['cancelled_on']}, and collection {cid} was debited on {due}, not after it."
                    if m["cancelled_on"] else f"Mandate {mid} is active, so collection {cid} of {due} was not taken after a cancellation.")
        if reason == "amount_above_mandate_limit" and not (m["maximum_amount"] is not None and c["amount"] > m["maximum_amount"]):
            return (f"Mandate {mid} has no limit." if m["maximum_amount"] is None else
                    f"Collection {cid} of {money(c['amount'], c['currency'])} is not above the limit of "
                    f"{money(m['maximum_amount'], c['currency'])} on mandate {mid}.")
        if reason == "not_authorised" and m["signed_on"] <= due and not after:
            return f"Mandate {mid} was signed on {m['signed_on']} and in force on {due}, so the records show that collection {cid} was authorised."
        if reason == "collected_twice":
            same = [x for x in data["dep_collections"].values() if x["mandate_id"] == mid and x["status"] == "collected"
                    and not x.get("refund_transaction_id") and (x["due_date"], x["amount"]) == (due, c["amount"])]
            asked = sum(1 for x in rows if (x["due_date"], x["amount"]) == (due, c["amount"]))
            if len(same) <= asked:
                return (f"The records show {len(same)} collection{'' if len(same) == 1 else 's'} of {money(c['amount'], c['currency'])} on {due} "
                        f"under mandate {mid} that {'is' if len(same) == 1 else 'are'} not paid back, and one of them is owed.")
    return ""


def findings(data: dict, today: str, account_id: str | None = None) -> list[dict]:
    """Every record of account servicing that does not agree with the others or with the booked entries, as they stand now."""
    out = []
    mine = lambda rec: account_id is None or rec["account_id"] == account_id
    for h in sorted(data["dep_holds"].values(), key=lambda h: h["hold_id"]):
        if mine(h) and h["status"] == "active" and h["expires_on"] and h["expires_on"] < today:
            late = (date.fromisoformat(today) - date.fromisoformat(h["expires_on"])).days
            out.append({"kind": "hold_past_expiry", "account_id": h["account_id"], "record_ids": [h["hold_id"]],
                        "amount": h["amount"], "currency": h["currency"],
                        "sentence": f"Hold {h['hold_id']} of {money(h['amount'], h['currency'])} expired on {h['expires_on']}, "
                                    f"{late} days before {today}, and is still active, so the available balance is "
                                    f"{money(h['amount'], h['currency'])} lower than it should be."})
    for o in sorted(data["dep_standing_orders"].values(), key=lambda o: o["order_id"]):
        if not mine(o):
            continue
        for run in o["executions"]:
            if run.get("note"):
                back = run.get("reversed_by")
                out.append({"kind": "standing_order_paid_twice", "account_id": o["account_id"],
                            "record_ids": [o["order_id"], run["transaction_id"]] + ([back] if back else []),
                            "amount": run["amount"], "currency": o["currency"], "corrected": bool(back),
                            "sentence": f"Standing order {o['order_id']} was paid twice on {run['date']}: {run['transaction_id']} "
                                        f"of {money(run['amount'], o['currency'])} is the second payment. "
                                        + (f"The bank reversed it with {back}, so nothing is still owed to the customer for it."
                                           if back else "It has not been reversed.")})
            if o["cancelled_on"] and run["date"] > o["cancelled_on"]:
                late = (date.fromisoformat(run["date"]) - date.fromisoformat(o["cancelled_on"])).days
                back = run.get("reversed_by")
                out.append({"kind": "standing_order_paid_after_cancellation", "account_id": o["account_id"],
                            "record_ids": [o["order_id"], run["transaction_id"]] + ([back] if back else []), "amount": run["amount"],
                            "currency": o["currency"], "corrected": bool(back),
                            "sentence": f"Standing order {o['order_id']} was cancelled on {o['cancelled_on']}, and "
                                        f"{run['transaction_id']} of {money(run['amount'], o['currency'])} was paid on {run['date']}, "
                                        f"{late} days later." + (f" The bank paid it back with {back}." if back else "")})
    seen = {}
    for c in sorted(data["dep_collections"].values(), key=lambda c: c["collection_id"]):
        back, paid_back = c.get("refund_transaction_id"), c.get("refunded_amount", 0.0)
        if not mine(c) or (c["status"] != "collected" and not back):
            continue
        ids, told = [back] if back else [], f" The bank paid {money(paid_back, c['currency'])} back with {back}." if back else ""
        m = data["dep_mandates"][c["mandate_id"]]
        if m["cancelled_on"] and c["due_date"] > m["cancelled_on"]:
            late = (date.fromisoformat(c["due_date"]) - date.fromisoformat(m["cancelled_on"])).days
            out.append({"kind": "collection_after_cancellation", "account_id": c["account_id"],
                        "record_ids": [m["mandate_id"], c["collection_id"], c["transaction_id"]] + ids, "amount": c["amount"],
                        "currency": c["currency"], "corrected": paid_back >= c["amount"],
                        "sentence": f"Mandate {m['mandate_id']} was cancelled on {m['cancelled_on']}, and collection "
                                    f"{c['collection_id']} of {money(c['amount'], c['currency'])} was debited on {c['due_date']}, "
                                    f"{late} days later ({c['transaction_id']}).{told}"})
        cap = m["maximum_amount"]
        if cap is not None and c["amount"] > cap:
            over = round(c["amount"] - cap, 2)
            out.append({"kind": "collection_above_mandate_limit", "account_id": c["account_id"],
                        "record_ids": [m["mandate_id"], c["collection_id"], c["transaction_id"]] + ids, "amount": over,
                        "currency": c["currency"], "corrected": paid_back >= over,
                        "sentence": f"Collection {c['collection_id']} of {money(c['amount'], c['currency'])} on {c['due_date']} is "
                                    f"{money(over, c['currency'])} above the limit of {money(cap, c['currency'])} on mandate "
                                    f"{m['mandate_id']} ({c['transaction_id']}).{told}"})
        first = seen.setdefault((c["mandate_id"], c["due_date"], c["amount"]), c["collection_id"])
        if first != c["collection_id"]:
            other = data["dep_collections"][first]
            whole = next((x for x in (c, other) if x.get("refunded_amount", 0.0) >= x["amount"]), None)
            out.append({"kind": "collection_taken_twice", "account_id": c["account_id"],
                        "record_ids": [m["mandate_id"], first, c["collection_id"]] + ([whole["refund_transaction_id"]] if whole else []),
                        "amount": c["amount"], "currency": c["currency"], "corrected": whole is not None,
                        "sentence": f"Collections {first} and {c['collection_id']} under mandate {m['mandate_id']} are both of "
                                    f"{money(c['amount'], c['currency'])} on {c['due_date']}."
                                    + (f" The bank paid {whole['collection_id']} back with {whole['refund_transaction_id']}." if whole else "")})
    return out


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE,
                      description="This system services the deposit accounts the core system holds. It gives the terms of each "
                                  "product, an account's balances by type (booked, held, arranged overdraft, available), the holds, "
                                  "the standing orders with each payment made, the direct debit mandates with each collection, a "
                                  "statement for a month and the interest of a period, and it does every sum. Its check sets these "
                                  "records beside the booked entries and names each difference. A refund claim is a draft. Releasing "
                                  "a hold and cancelling a standing order or a mandate are changes for a named person. Paying back "
                                  "a fee, a standing order payment or a claimed collection is a change for a person with the "
                                  "authority of MTB-AUTH-01, and credits the account.")
    st = ctx.store
    d = lambda: st.data
    today = lambda: ctx.settings.bank_today.isoformat()
    acc_id = Path(..., description="Account id, for example ACC-1003-01.")

    def account_or_404(account_id: str) -> dict:
        a = d()["accounts"].get(account_id)
        if not a:
            raise not_found("account", account_id, "Use list_customer_accounts of the core system to find account ids.")
        return a

    def one(collection: str, kind: str, ident: str, hint: str) -> dict:
        rec = d()[collection].get(ident)
        if not rec:
            raise not_found(kind, ident, hint)
        return rec

    def a_day(text: str, name: str) -> str:
        try:
            return date.fromisoformat(text).isoformat()
        except ValueError:
            raise HTTPException(422, f"{name} must be a date written YYYY-MM-DD, and {text} is not.")

    def refuse_if_paid_back(account_id: str, transaction_id: str) -> None:
        """409 when the records show that the entry was, or may have been, paid back already, by whichever system."""
        back = paid_back_by(d(), account_id, transaction_id)
        if back:
            raise conflict(f"{transaction_id} was already paid back with {back}. Nothing was changed.")
        c = complaint_with_redress(d(), transaction_id)
        if c:
            sent = c["sent"]
            raise conflict(f"Complaint {c['complaint_id']} names {transaction_id} and was answered on {sent['sent_on']} with a redress of "
                           f"{money(sent['redress_amount'], sent['redress_currency'])}. A person looks at what that redress was for before anything "
                           "more is paid. Nothing was changed.")

    def pay_back(account_id: str, transaction_ids: list, amount: float, kind: str, why: str, record: dict) -> dict:
        """Book the refund, with the entries it pays back in its narrative, and keep on it who approved it and why."""
        entry = credit_account(st, account_id, amount, kind, f"Refund of {', '.join(transaction_ids)}, {why}")
        entry.update(refund_of=list(transaction_ids), refund=dict(record))
        return entry

    # ---------------------------------------------------------------- products
    @reg(app, "get", "/products", "list_deposit_products", "List the deposit products",
         "List the deposit products the bank sells: product_id, name (the same words as the product of an account in the core "
         "system), kind (current or savings), currency, monthly fee, fee_waived_from (the amount paid in during the month before from "
         "which the fee is waived, null where the bank holds no such term), the interest tiers with the rate of each, the days of notice "
         "a withdrawal needs, the code of the terms document where the policy library holds one, and how many accounts are on it.")
    def list_deposit_products():
        return listing(sorted(d()["dep_products"].values(), key=lambda p: p["product_id"]))

    @reg(app, "get", "/products/{product_id}", "get_deposit_product", "Get one deposit product",
         "Read the terms of one deposit product: its fee, fee_waived_from (the amount paid in during the month before from which the fee is "
         "waived, null where the bank holds no such term), its interest tiers (each with the top of the tier and the rate in "
         "percent a year; the last tier has no top), how interest is worked out, the notice a withdrawal needs and the terms "
         "document. The terms document is the authority: where it is given, quote it from the policy library.")
    def get_deposit_product(product_id: str = Path(..., description="Product id, for example DEP-SAV-01.")):
        return one("dep_products", "deposit product", product_id, "Use list_deposit_products to find ids.")

    # ---------------------------------------------------------------- balances
    @reg(app, "get", "/accounts/{account_id}/balances", "get_account_balances", "Get an account's balances by type",
         "Read the balances of one account, each with its type: booked (every entry booked so far, the same figure as the balance "
         "in the core system), held (the total of the active holds, with their ids), arranged_overdraft (the limit agreed in "
         "writing, or 0) and available (booked less held plus the arranged overdraft: what the customer can spend now). The "
         "answer gives the working as a sentence, the direct debit collections that are due and not yet debited, and read_on, "
         "the bank's date. A hold lowers the available balance and never the booked one. Use these figures and add up nothing "
         "yourself.")
    def get_account_balances(account_id: str = acc_id):
        a = account_or_404(account_id)
        ccy = a["currency"]
        active = sorted((h for h in d()["dep_holds"].values() if h["account_id"] == account_id and h["status"] == "active"),
                        key=lambda h: h["hold_id"])
        held = round(sum(h["amount"] for h in active), 2)
        limit = d()["dep_overdrafts"].get(account_id, {}).get("arranged_limit", 0.0)
        available = round(a["balance"] - held + limit, 2)
        due = sorted((c for c in d()["dep_collections"].values() if c["account_id"] == account_id and c["status"] == "pending"),
                     key=lambda c: (c["due_date"], c["collection_id"]))
        return {"account_id": account_id, "currency": ccy, "read_on": today(),
                "balances": [{"type": "booked", "amount": a["balance"]},
                             {"type": "held", "amount": held, "hold_ids": [h["hold_id"] for h in active]},
                             {"type": "arranged_overdraft", "amount": limit},
                             {"type": "available", "amount": available}],
                "working": f"Booked {money(a['balance'], ccy)} less held {money(held, ccy)} plus arranged overdraft "
                           f"{money(limit, ccy)} gives available {money(available, ccy)}.",
                "collections_due": [{k: c[k] for k in ("collection_id", "mandate_id", "due_date", "amount")} for c in due],
                "collections_due_total": round(sum(c["amount"] for c in due), 2)}

    # ---------------------------------------------------------------- fees
    @reg(app, "post", "/accounts/{account_id}/fee-refunds", "refund_account_fee", "Refund an account fee (change)",
         "Pay one monthly account fee back to the account. This is a change and needs the name of the person who approves it: a person of "
         "the register whose role covers the amount under MTB-AUTH-01. The bank works the ground out from its records by MTB-PRD-051, "
         "with the figures of work_out_account_fees. second_fee_in_month holds when more than one monthly fee of the calendar month "
         "has not been refunded (clause 2.3). fee_waived holds when at least the product's fee_waived_from was paid in during the "
         "calendar month before, the customer's own accounts not counted (clause 2.2); a month the records hold only in part is "
         "enough once the part reaches it. The caller sends no amount: the fee is paid back whole. Refused with 404 for an account or a "
         "transaction the bank does not hold, and with 422 for a reason with no visible character. Refused with 409, and nothing changes, "
         "when the transaction is not of this account or "
         "is not a fee, when it is another kind of fee or the bank holds no terms for the account's fee (a person reads the tariff), "
         "when the fee was already paid back, with the id of the refund, when an answered complaint with redress names the fee, "
         "when the ground does not hold, with the figures, when the records do not show enough of the month before, when "
         "the account is not open, and when the person is not on the register or the role does not cover the amount. The answer gives the "
         "entry booked and the balance after it.")
    def refund_account_fee(body: FeeRefund, account_id: str = acc_id):
        with st.lock:
            a = account_or_404(account_id)
            tid = body.transaction_id.strip().upper()
            t = one("transactions", "transaction", tid, "Use work_out_account_fees of the core system to find the fees of an account.")
            if t["account_id"] != account_id:
                raise conflict(f"{tid} is an entry of {t['account_id']}, not of {account_id}. Nothing was changed.")
            if t["type"] != "fee" or t["direction"] != "debit":
                raise conflict(f"{tid} is not a fee charged to the account: its entry says {t['narrative']!r}. Nothing was changed.")
            p, kind = product_of(d(), a), fee_kind(t["narrative"])
            if kind != MONTHLY_FEE or not p or p.get("fee_waived_from") is None:
                raise conflict(f"{tid} is a fee of the kind {kind!r} on an account of the product {a['product']}. This operation pays back only a monthly account fee "
                               "under MTB-PRD-051, clauses 2.1 to 2.3. A person reads the tariff for any other. Nothing was changed.")
            refuse_if_paid_back(account_id, tid)
            holds, why = fee_ground(fee_sums(d(), account_id, "", "", today()), p, t, body.ground)
            if not holds:
                raise conflict(f"The ground {body.ground} does not hold for {tid}. {why} Nothing was changed.")
            person = require(d(), body.approved_by, REFUND_RULE, t["amount"], currency=t["currency"])
            record = {"ground": body.ground, "worked_out": why, "reason": body.reason, **signed(st, person, "approved", REFUND_RULE)}
            words = "a second monthly account fee in" if body.ground == "second_fee_in_month" else "monthly account fee waived for"
            entry = pay_back(account_id, [tid], t["amount"], "fee_refund", f"{words} {t['date'][:7]}", record)
            st.save()
            return {"applied": True, "kind": "change", "refund": dict(entry), "balance_after": a["balance"]}

    # ---------------------------------------------------------------- holds
    @reg(app, "get", "/holds", "list_account_holds", "List holds",
         "List the holds on accounts, newest first, optionally for one account or one status. A hold sets money aside without "
         "booking an entry. Each row has hold_id, account_id, kind (card_authorisation, cheque_clearing or legal_order), amount, "
         "status (active or released), placed_on, expires_on (empty for a hold with no end, such as a legal order) and what it is "
         "for. read_on is the bank's date: an active hold whose expires_on is before read_on should have dropped away.")
    def list_account_holds(account_id: str | None = Query(None, description="Only holds on this account, for example ACC-1003-01."),
                           status: Literal["active", "released"] | None = Query(None, description="Only holds with this status.")):
        rows = [h for h in d()["dep_holds"].values()
                if (account_id is None or h["account_id"] == account_id) and (status is None or h["status"] == status)]
        rows.sort(key=lambda h: (h["placed_on"], h["hold_id"]), reverse=True)
        return listing(rows, read_on=today())

    @reg(app, "get", "/holds/{hold_id}", "get_account_hold", "Get one hold",
         "Read one hold: the account, the kind, the amount, the status, the date placed, the date it expires, what it is for "
         "and, once released, when and by whom.")
    def get_account_hold(hold_id: str = Path(..., description="Hold id, for example HLD-7002.")):
        return one("dep_holds", "hold", hold_id, "Use list_account_holds to find ids.")

    @reg(app, "post", "/holds/{hold_id}/release", "release_account_hold", "Release a hold (change)",
         "Release one hold, so its amount counts as available again. This is a change and needs the name of the person who "
         "releases it and the reason. Refused with 409, and nothing changes, when the hold is already released, and when it is "
         "a legal_order: only the court's own release lifts that, through the legal team. The booked balance does not change. "
         "The answer gives the hold and the account's available balance after the release.")
    def release_account_hold(body: ReleaseHold, hold_id: str = Path(..., description="Hold id, for example HLD-7002.")):
        h = one("dep_holds", "hold", hold_id, "Use list_account_holds to find ids.")
        with st.lock:
            if h["status"] != "active":
                raise conflict(f"Hold {hold_id} was already released on {h['released_on']} by {h['released_by']}. Nothing was changed.")
            if h["kind"] == "legal_order":
                raise conflict(f"Hold {hold_id} of {money(h['amount'], h['currency'])} is held under a legal order and is not released "
                               "here. The legal team lifts it when the court releases the order. Nothing was changed.")
            h.update(status="released", released_on=today(), released_by=body.released_by, release_reason=body.reason,
                     released_at=now_iso())
            st.save()
        return {"applied": True, "kind": "change", "hold": h,
                "available_after": get_account_balances(h["account_id"])["balances"][3]["amount"]}

    # ---------------------------------------------------------------- standing orders
    @reg(app, "get", "/standing-orders", "list_standing_orders", "List standing orders",
         "List standing orders, optionally for one account: order_id, account_id, payee, amount, frequency, reference, status "
         "(active or cancelled), the date of the next payment and how many payments were made. A standing order is the "
         "customer's own instruction to pay a fixed amount to one payee at a regular time. Use get_standing_order for the "
         "payments made.")
    def list_standing_orders(account_id: str | None = Query(None, description="Only standing orders on this account, for example ACC-1014-01.")):
        rows = [{**{k: o[k] for k in ("order_id", "account_id", "payee_name", "amount", "currency", "frequency", "reference",
                                      "status", "next_due", "cancelled_on")}, "payments_made": len(o["executions"])}
                for o in sorted(d()["dep_standing_orders"].values(), key=lambda o: o["order_id"])
                if account_id is None or o["account_id"] == account_id]
        return listing(rows, read_on=today())

    @reg(app, "get", "/standing-orders/{order_id}", "get_standing_order", "Get one standing order",
         "Read one standing order whole: the payee and the payee's account, the amount, the frequency, the status, when it was "
         "cancelled and by whom, the date of the next payment, and every payment made under it with its date, amount and "
         "transaction_id, which is the id of the booked entry in the core system. A payment that was a second one on a date "
         "already paid says so. reversed_by is the id of the entry that paid a payment back, when there is one, and refund says who "
         "approved it.")
    def get_standing_order(order_id: str = Path(..., description="Standing order id, for example SO-3014.")):
        return one("dep_standing_orders", "standing order", order_id, "Use list_standing_orders to find ids.")

    @reg(app, "post", "/standing-orders/{order_id}/cancel", "cancel_standing_order", "Cancel a standing order (change)",
         "Cancel one standing order, so no further payment is made under it. This is a change and needs the name of the person "
         "who cancels it for the customer. Refused with 409, with the date, when it is already cancelled. Payments already made "
         "are not touched: a payment made in error is a matter for refund_standing_order_payment, which a person decides.")
    def cancel_standing_order(body: CancelInstruction, order_id: str = Path(..., description="Standing order id, for example SO-3003.")):
        o = one("dep_standing_orders", "standing order", order_id, "Use list_standing_orders to find ids.")
        with st.lock:
            if o["status"] == "cancelled":
                raise conflict(f"Standing order {order_id} was already cancelled on {o['cancelled_on']}. Nothing was changed.")
            o.update(status="cancelled", cancelled_on=today(), cancelled_by=body.requested_by, cancel_note=body.note, next_due=None)
            st.save()
        return {"applied": True, "kind": "change", "standing_order": o}

    @reg(app, "post", "/standing-orders/{order_id}/refunds", "refund_standing_order_payment", "Refund a standing order paid in error (change)",
         "Pay one payment of a standing order back to the account it left, when the bank made it in error: after the date the order was "
         "cancelled, or a second time on a date already paid. This is a change and needs the name of the person who approves it: a "
         "person of the register whose role covers the amount under MTB-AUTH-01. The caller sends no amount: the payment is paid back "
         "whole. The payee is not debited here. Refused with 404 for a standing order or a transaction the bank does not hold, and with 422 "
         "for a reason with no visible character. Refused with 409, and nothing changes, when the transaction is not a payment of this "
         "order, when it was already paid back, with the id "
         "of the entry, when an answered complaint with redress names it, when it was not made in error (on or before the "
         "cancellation, with the two dates, or under an active order), when the account is not open, and when the person is not on the "
         "register or the role does not cover the amount. The payment then carries reversed_by, and check_account_servicing "
         "marks its finding corrected.")
    def refund_standing_order_payment(body: PaymentRefund, order_id: str = Path(..., description="Standing order id, for example SO-3014.")):
        with st.lock:
            o = one("dep_standing_orders", "standing order", order_id, "Use list_standing_orders to find ids.")
            tid = body.transaction_id.strip().upper()
            one("transactions", "transaction", tid, "Use get_standing_order to see the payments of a standing order.")
            run = next((r for r in o["executions"] if r["transaction_id"] == tid), None)
            if run is None:
                raise conflict(f"{tid} is not a payment of standing order {order_id}. Nothing was changed.")
            if run.get("reversed_by"):
                raise conflict(f"{tid} was already paid back with {run['reversed_by']}. Nothing was changed.")
            refuse_if_paid_back(o["account_id"], tid)
            late = bool(o["cancelled_on"]) and run["date"] > o["cancelled_on"]
            if not late and not run.get("note"):
                raise conflict(f"{tid} was paid on {run['date']}, and standing order {order_id} "
                               + (f"was cancelled on {o['cancelled_on']}, not before it" if o["cancelled_on"] else "is active")
                               + ", so the payment was the customer's own instruction and was not made in error. Nothing was changed.")
            person = require(d(), body.approved_by, REFUND_RULE, run["amount"], currency=o["currency"])
            why = (f"standing order {order_id} paid on {run['date']} after its cancellation on {o['cancelled_on']}" if late
                   else f"standing order {order_id} paid twice on {run['date']}")
            record = {"reason": body.reason, **signed(st, person, "approved", REFUND_RULE)}
            entry = pay_back(o["account_id"], [tid], run["amount"], "payment_refund", why, record)
            run.update(reversed_by=entry["transaction_id"], refund=dict(record))
            st.save()
            return {"applied": True, "kind": "change", "standing_order": o, "refund": dict(entry),
                    "balance_after": d()["accounts"][o["account_id"]]["balance"]}

    # ---------------------------------------------------------------- direct debits
    @reg(app, "get", "/mandates", "list_direct_debit_mandates", "List direct debit mandates",
         "List direct debit mandates, optionally for one account: mandate_id, account_id, creditor name and creditor id, the "
         "mandate reference, the date signed, status (active or cancelled), the date cancelled and the most the creditor may "
         "collect at once, where the customer set a limit. A mandate is the customer's permission for one creditor to collect "
         "from the account; the creditor, not the customer, sets each amount.")
    def list_direct_debit_mandates(account_id: str | None = Query(None, description="Only mandates on this account, for example ACC-1022-02.")):
        rows = [m for m in sorted(d()["dep_mandates"].values(), key=lambda m: m["mandate_id"])
                if account_id is None or m["account_id"] == account_id]
        return listing(rows, read_on=today())

    @reg(app, "get", "/mandates/{mandate_id}", "get_direct_debit_mandate", "Get one direct debit mandate",
         "Read one mandate whole, with every collection under it, oldest first. Each collection has collection_id, due_date, "
         "amount, status and reason. Status is collected (debited: transaction_id is the booked entry in the core system), "
         "pending (notified by the creditor and not yet due), refused (the bank did not pay, and nothing was debited) or "
         "returned (debited and paid back). A collection the bank paid back in whole or in part gives refunded_amount and "
         "refund_transaction_id; one paid back in part stays collected. The answer also gives total_collected, which is what was "
         "collected less what was paid back, and the number of drafts of refund claims on file.")
    def get_direct_debit_mandate(mandate_id: str = Path(..., description="Mandate id, for example DDM-4002.")):
        m = one("dep_mandates", "direct debit mandate", mandate_id, "Use list_direct_debit_mandates to find ids.")
        rows = sorted((c for c in d()["dep_collections"].values() if c["mandate_id"] == mandate_id),
                      key=lambda c: (c["due_date"], c["collection_id"]))
        return {**m, "collections": rows,
                "total_collected": round(sum(c["amount"] - c.get("refunded_amount", 0.0) for c in rows if c["status"] == "collected"), 2),
                "refund_claim_drafts_on_file": len(d()["dep_refund_claims"].get(mandate_id, {}).get("drafts", []))}

    @reg(app, "get", "/collections", "list_direct_debit_collections", "List direct debit collections",
         "List direct debit collections, newest first, optionally for one account, one mandate or one status (collected, pending, "
         "refused or returned). Each row has collection_id, mandate_id, account_id, due_date, amount, status, the transaction_id "
         "of the booked entry when it was debited, and the reason when it was not.")
    def list_direct_debit_collections(
            account_id: str | None = Query(None, description="Only collections from this account, for example ACC-1019-02."),
            mandate_id: str | None = Query(None, description="Only collections under this mandate, for example DDM-4001."),
            status: Literal["collected", "pending", "refused", "returned"] | None = Query(None, description="Only collections with this status."),
            limit: int = Query(50, ge=1, le=200, description="Most rows to return.")):
        rows = [c for c in d()["dep_collections"].values()
                if (account_id is None or c["account_id"] == account_id) and (mandate_id is None or c["mandate_id"] == mandate_id)
                and (status is None or c["status"] == status)]
        rows.sort(key=lambda c: (c["due_date"], c["collection_id"]), reverse=True)
        return listing(rows[:limit], total_matches=len(rows), read_on=today())

    @reg(app, "post", "/mandates/{mandate_id}/cancel", "cancel_direct_debit_mandate", "Cancel a direct debit mandate (change)",
         "Cancel one mandate, so the bank refuses every later collection under it. This is a change and needs the name of the "
         "person who cancels it for the customer. Refused with 409, with the date, when it is already cancelled. Collections "
         "notified and not yet debited are refused at once, with their ids in collections_refused. Collections "
         "already debited are not touched: getting one back is a refund claim, which is a draft that a person decides.")
    def cancel_direct_debit_mandate(body: CancelInstruction, mandate_id: str = Path(..., description="Mandate id, for example DDM-4006.")):
        m = one("dep_mandates", "direct debit mandate", mandate_id, "Use list_direct_debit_mandates to find ids.")
        with st.lock:
            if m["status"] == "cancelled":
                raise conflict(f"Mandate {mandate_id} was already cancelled on {m['cancelled_on']}. Nothing was changed.")
            m.update(status="cancelled", cancelled_on=today(), cancelled_by=body.requested_by, cancel_note=body.note)
            stopped = sorted((c for c in d()["dep_collections"].values() if c["mandate_id"] == mandate_id and c["status"] == "pending"),
                             key=lambda c: c["collection_id"])
            for c in stopped:
                c.update(status="refused", reason="The mandate was cancelled, so the bank refused the collection and nothing was debited.")
            st.save()
        return {"applied": True, "kind": "change", "mandate": m, "collections_refused": [c["collection_id"] for c in stopped]}

    def claim_total(m: dict, rows: list, reason: str) -> float:
        if reason == "amount_above_mandate_limit":
            cap = m["maximum_amount"]
            return round(sum(max(0.0, c["amount"] - cap) for c in rows), 2) if cap is not None else 0.0
        return round(sum(c["amount"] for c in rows), 2)

    @reg(app, "get", "/mandates/{mandate_id}/refund-claims", "list_direct_debit_refund_claims", "List the refund claims drafted on a mandate",
         "Read every refund claim drafted on one mandate, each with its version number, who wrote it and when, the collections, "
         "the reason, the amount and the explanation. A claim is somebody's draft: it pays nothing back and changes no "
         "collection. A person decides it with decide_direct_debit_refund_claim, and the version then carries decision: pay or reject, "
         "who decided, when and why, and the entry that paid it.")
    def list_direct_debit_refund_claims(mandate_id: str = Path(..., description="Mandate id, for example DDM-4002.")):
        one("dep_mandates", "direct debit mandate", mandate_id, "Use list_direct_debit_mandates to find ids.")
        drafts = d()["dep_refund_claims"].get(mandate_id, {}).get("drafts", [])
        return listing(drafts, mandate_id=mandate_id)

    @reg(app, "post", "/mandates/{mandate_id}/refund-claims", "save_direct_debit_refund_claim", "Save a refund claim on a mandate (draft)",
         "Save a claim that the customer should have one or more collections back: the collections, the reason, the amount and "
         "the facts. This is a draft: stored with who wrote it, a time and a version number, earlier versions kept. It pays "
         "nothing back and changes no collection or mandate. Refused with 422, and nothing is saved, when a collection is not a "
         "collected collection of this mandate, when it was already paid back in whole or in part, when a collection is given twice, when the "
         "reason is amount_above_mandate_limit and the mandate has no limit, when it is collected_after_cancellation and the mandate is active, and "
         "when amount_claimed differs from the bank's own sum, which the refusal gives.")
    def save_direct_debit_refund_claim(body: RefundClaim, mandate_id: str = Path(..., description="Mandate id, for example DDM-4002.")):
        m = one("dep_mandates", "direct debit mandate", mandate_id, "Use list_direct_debit_mandates to find ids.")
        ids = [x.strip().upper() for x in body.collection_ids]
        rows = []
        for cid in ids:
            if ids.count(cid) > 1:
                raise HTTPException(422, f"Collection {cid} is given twice. Name each collection once. Nothing was saved.")
            c = d()["dep_collections"].get(cid)
            if not c or c["mandate_id"] != mandate_id:
                raise HTTPException(422, f"{cid} is not a collection of mandate {mandate_id}. Use get_direct_debit_mandate to see its collections. Nothing was saved.")
            if c.get("refund_transaction_id"):
                raise HTTPException(422, f"Collection {cid} was already paid back with {c['refund_transaction_id']}: "
                                         f"{money(c['refunded_amount'], c['currency'])}. Nothing was saved.")
            if c["status"] != "collected":
                raise HTTPException(422, f"Collection {cid} is {c['status']}: nothing was debited for it, so there is nothing to claim back. Nothing was saved.")
            rows.append(c)
        if body.reason == "amount_above_mandate_limit" and m["maximum_amount"] is None:
            raise HTTPException(422, f"Mandate {mandate_id} has no limit, so no collection can be above it. Nothing was saved.")
        if body.reason == "collected_after_cancellation" and not m["cancelled_on"]:
            raise HTTPException(422, f"Mandate {mandate_id} is active, so no collection under it was taken after a cancellation. Nothing was saved.")
        total = claim_total(m, rows, body.reason)
        if round(body.amount_claimed, 2) != total:
            raise HTTPException(422, f"amount_claimed is {body.amount_claimed:,.2f} and the bank's sum for {', '.join(ids)} with the reason "
                                     f"{body.reason} is {total:,.2f}. Nothing was saved.")
        with st.lock:
            holder = d()["dep_refund_claims"].setdefault(mandate_id, {"mandate_id": mandate_id, "drafts": []})
            v = st.add_draft(holder, "drafts", {"collection_ids": ids, "reason": body.reason, "amount_claimed": total,
                                                "currency": m["currency"], "explanation": body.explanation}, body.drafted_by)
        return {"applied": True, "kind": "draft", "draft": v}

    @reg(app, "post", "/mandates/{mandate_id}/refund-claims/decision", "decide_direct_debit_refund_claim", "Decide a direct debit refund claim (change)",
         "Pay or reject one saved refund claim on a mandate. This is a change and needs the name of the person who decides: a person of the "
         "register whose role covers the amount claimed under MTB-AUTH-01, for a rejection too, and who did not write the claim "
         "(MTB-AUTH-10). To pay, the bank works the reason and the amount out again from its records. collected_after_cancellation holds for "
         "a collection due after the day the mandate was cancelled; amount_above_mandate_limit for one above the limit; collected_twice when "
         "another collection of the same date and amount has not been paid back; not_authorised for one due before the mandate was signed "
         "or after it was cancelled. Paying credits the account with one entry; a collection paid back whole becomes returned, and one paid "
         "back above the limit stays collected with refunded_amount. Rejecting pays nothing and changes no collection. Refused with 404 for "
         "an unknown mandate, and with 422 for a reason with no visible character. Refused with 409, and nothing changes, when the mandate "
         "has no claim with that version, when that version was "
         "already decided, when the person is not on the register, when the role does not cover the amount and when the person wrote the "
         "claim; and, to pay, when a collection was already paid back or an answered complaint with redress names its entry, when a "
         "collection is no longer collected, when the reason does not hold on the records, when the amount differs from the bank's sum and "
         "when the account is not open.")
    def decide_direct_debit_refund_claim(body: ClaimDecision, mandate_id: str = Path(..., description="Mandate id, for example DDM-4001.")):
        with st.lock:
            m = one("dep_mandates", "direct debit mandate", mandate_id, "Use list_direct_debit_mandates to find ids.")
            claim = draft_named(d()["dep_refund_claims"].get(mandate_id), "drafts", body.draft_version, f"refund claim on mandate {mandate_id}")
            made = claim.get("decision")
            if made:
                raise conflict(f"Version {body.draft_version} of the refund claim on mandate {mandate_id} was already decided on "
                               f"{made['decided_on']} by {made['decided_by']}: {made['decision']}. Nothing was changed.")
            rows = [d()["dep_collections"][cid] for cid in claim["collection_ids"]]
            amount, ccy = claim["amount_claimed"], claim["currency"]
            if body.decision == "pay":
                for c in rows:
                    cid = c["collection_id"]
                    if c.get("refund_transaction_id"):
                        raise conflict(f"Collection {cid} was already paid back with {c['refund_transaction_id']}: "
                                       f"{money(c['refunded_amount'], ccy)}. Nothing was changed.")
                    if c["status"] != "collected":
                        raise conflict(f"Collection {cid} is {c['status']}, so there is nothing to pay back. Nothing was changed.")
                    refuse_if_paid_back(c["account_id"], c["transaction_id"])
                fault = claim_fault(d(), m, rows, claim["reason"])
                if fault:
                    raise conflict(f"The reason {claim['reason']} does not hold. {fault} The claim can be rejected. Nothing was changed.")
                total = claim_total(m, rows, claim["reason"])
                if total != amount:
                    raise conflict(f"The claim is for {money(amount, ccy)} and the bank's sum is {money(total, ccy)}. Nothing was changed.")
            person = require(d(), body.decided_by, REFUND_RULE, amount, drafted_by=claim["drafted_by"], currency=ccy)
            decision = {"decision": body.decision, "reason": body.reason, **signed(st, person, "decided", REFUND_RULE),
                        "amount_paid": 0.0, "transaction_id": None}
            entry = None
            if body.decision == "pay":
                entry = pay_back(m["account_id"], [c["transaction_id"] for c in rows], amount, "payment_refund",
                                 f"direct debit, claim {body.draft_version} on mandate {mandate_id}", {
                                     "claim_reason": claim["reason"], "reason": body.reason, **signed(st, person, "decided", REFUND_RULE)})
                decision.update(amount_paid=amount, transaction_id=entry["transaction_id"])
                for c in rows:
                    c.update(refunded_amount=claim_total(m, [c], claim["reason"]), refund_transaction_id=entry["transaction_id"])
                    if c["refunded_amount"] >= c["amount"]:
                        c.update(status="returned", reason=f"The bank paid it back with {entry['transaction_id']}.")
            claim["decision"] = decision
            st.save()
            return {"applied": True, "kind": "change", "claim": claim, "collections": rows, "refund": dict(entry) if entry else None,
                    "balance_after": d()["accounts"][m["account_id"]]["balance"]}

    # ---------------------------------------------------------------- statement and interest
    @reg(app, "get", "/accounts/{account_id}/statement", "get_account_statement", "Get an account's statement for a month",
         "Read the statement of one account for one calendar month: the opening balance, every booked entry in date order with "
         "the balance after it, the totals paid in and paid out, and the closing balance. The bank works each balance out from "
         "the balance now and the booked entries, so the figures agree with the core system. The core system holds the entries "
         "of the last 90 days: a month that starts before that is given from the first day held and says so (complete false). "
         "The month of the bank's date runs to that date and is marked interim. A month after it is refused with 422. Holds "
         "and pending collections are not on a statement, because they are not booked.")
    def get_account_statement(account_id: str = acc_id,
                              period: str = Query(..., description="The month, written YYYY-MM, for example 2026-10.")):
        a = account_or_404(account_id)
        try:
            first = date.fromisoformat(period + "-01")
        except ValueError:
            raise HTTPException(422, f"period must be a month written YYYY-MM, and {period} is not.")
        now = ctx.settings.bank_today
        if first > now:
            raise HTTPException(422, f"{period} is after the bank's date, {now.isoformat()}. There is no statement for it yet.")
        last = min((first.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1), now)
        held_from = now - timedelta(days=DAYS_HELD - 1)
        if last < held_from:
            raise HTTPException(422, f"The core system holds booked entries from {held_from.isoformat()}, and {period} ends before "
                                     "that. There is no statement for it here.")
        start = max(first, held_from)
        opening = closing_balance(d(), a, (start - timedelta(days=1)).isoformat())
        rows, running = [], opening
        for t in sorted((t for t in d()["transactions"].values() if t["account_id"] == account_id
                         and start.isoformat() <= t["date"] <= last.isoformat()), key=lambda t: (t["date"], t["transaction_id"])):
            running = round(running + (t["amount"] if t["direction"] == "credit" else -t["amount"]), 2)
            rows.append({"date": t["date"], "transaction_id": t["transaction_id"], "narrative": t["narrative"],
                         "counterparty": t["counterparty"], "paid_in": t["amount"] if t["direction"] == "credit" else 0.0,
                         "paid_out": t["amount"] if t["direction"] == "debit" else 0.0, "balance_after": running})
        paid_in, paid_out = round(sum(r["paid_in"] for r in rows), 2), round(sum(r["paid_out"] for r in rows), 2)
        ccy = a["currency"]
        return {"account_id": account_id, "period": period, "from": start.isoformat(), "to": last.isoformat(), "currency": ccy,
                "complete": start == first, "interim": last == now and period == now.strftime("%Y-%m"),
                "opening_balance": opening, "entries": rows, "count": len(rows), "total_paid_in": paid_in,
                "total_paid_out": paid_out, "closing_balance": running,
                "working": f"Opening {money(opening, ccy)} plus paid in {money(paid_in, ccy)} less paid out {money(paid_out, ccy)} "
                           f"gives closing {money(running, ccy)}."}

    @reg(app, "get", "/accounts/{account_id}/interest", "work_out_account_interest", "Work out the interest of an account over a period",
         "Work out the interest one account earns from date_from to date_to, both days included, by the terms of its product: "
         "the closing booked balance of each day, split across the tiers, each part at its tier's rate over a year of 365 days. "
         "The answer gives the days, the stretches of days with one balance (from, to, days, balance and interest), the "
         "interest by tier, the total rounded to the cent at the end, and the working. A product that pays no interest gives a "
         "total of 0 and says so. The period must lie within the last 90 days and end on or before the bank's date, or the "
         "call is refused with 422. It reads only: no interest is posted.")
    def work_out_account_interest(account_id: str = acc_id,
                                  date_from: str = Query(..., description="First day, YYYY-MM-DD."),
                                  date_to: str = Query(..., description="Last day, YYYY-MM-DD.")):
        a = account_or_404(account_id)
        start, end = date.fromisoformat(a_day(date_from, "date_from")), date.fromisoformat(a_day(date_to, "date_to"))
        now = ctx.settings.bank_today
        held_from = now - timedelta(days=DAYS_HELD - 1)
        if start > end:
            raise HTTPException(422, f"date_from {date_from} is after date_to {date_to}.")
        if end > now or start < held_from:
            raise HTTPException(422, f"The period must lie between {held_from.isoformat()} and {now.isoformat()}: the bank holds the "
                                     "booked entries of the last 90 days and has no balance for a day still to come.")
        p = product_of(d(), a)
        tiers = p["interest_tiers"] if p else []
        ccy = a["currency"]
        if not tiers:
            return {"account_id": account_id, "product": a["product"], "date_from": date_from, "date_to": date_to, "currency": ccy,
                    "days": (end - start).days + 1, "interest": 0.0, "stretches": [], "by_tier": [],
                    "working": f"{a['product']} pays no interest, so the interest of the period is {money(0.0, ccy)}."}
        by_tier = [0.0] * len(tiers)
        stretches, day = [], start
        while day <= end:
            balance = closing_balance(d(), a, day.isoformat())
            parts = interest_for_a_day(max(balance, 0.0), tiers)
            for i, x in enumerate(parts):
                by_tier[i] += x
            if stretches and stretches[-1]["balance"] == balance:
                stretches[-1].update(to=day.isoformat(), days=stretches[-1]["days"] + 1, raw=stretches[-1]["raw"] + sum(parts))
            else:
                stretches.append({"from": day.isoformat(), "to": day.isoformat(), "days": 1, "balance": balance, "raw": sum(parts)})
            day += timedelta(days=1)
        total = round(sum(by_tier), 2)
        for s in stretches:
            s["interest"] = round(s.pop("raw"), 4)
        tier_rows = [{"balance_up_to": t["balance_up_to"], "rate_percent_a_year": t["rate_percent_a_year"], "interest": round(x, 4)}
                     for t, x in zip(tiers, by_tier)]
        return {"account_id": account_id, "product": a["product"], "product_id": p["product_id"], "date_from": date_from,
                "date_to": date_to, "currency": ccy, "days": (end - start).days + 1, "interest": total, "stretches": stretches,
                "by_tier": tier_rows, "posted": False,
                "working": " + ".join(f"{r['interest']:,.4f} at {r['rate_percent_a_year']:.2f} percent" for r in tier_rows)
                           + f" = {money(total, ccy)} for {(end - start).days + 1} days, rounded to the cent at the end."}

    # ---------------------------------------------------------------- the check
    @reg(app, "get", "/servicing-check", "check_account_servicing", "Check account servicing against the booked entries",
         "Set the holds, the standing orders and the direct debit collections beside the booked entries as they stand now, for "
         "one account or for every account, and list each finding with its kind, the account, the ids of the records, the "
         "amount and a sentence. The kinds: hold_past_expiry (an active hold whose expiry has passed), standing_order_paid_twice, "
         "standing_order_paid_after_cancellation, collection_after_cancellation, collection_above_mandate_limit (the amount is the part "
         "above the limit) and collection_taken_twice. The answer gives the count by kind. It is worked out afresh on every call. The "
         "finding of a hold goes when the hold is released. A payment or a collection stays a finding once it is paid back, with corrected true, "
         "the id of the entry that paid it back in record_ids and nothing still owed for it; until then corrected is false. It "
         "saves nothing and changes nothing: a person decides each refund.")
    def check_account_servicing(account_id: str | None = Query(None, description="Only this account, for example ACC-1022-02. Leave it out for every account.")):
        if account_id is not None:
            account_or_404(account_id)
        rows = findings(d(), today(), account_id)
        by_kind: dict = {}
        for f in rows:
            by_kind[f["kind"]] = by_kind.get(f["kind"], 0) + 1
        return {"count": len(rows), "items": rows, "by_kind": by_kind, "account_id": account_id, "read_on": today(), "saved": False}

    return app
