"""Account servicing: deposit products, balances by type, holds, standing orders, direct debits, statements and interest."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import BaseModel, Field

from ..common import Ctx, conflict, listing, make_subapp, not_found, reg
from ..fields import FiniteNumber, NameOrAgent, PersonName
from ..store import now_iso

KEY = "deposits"
TITLE = "Account servicing"
LINE = ("Deposit products, an account's balances by type, holds, standing orders, direct debit mandates and collections, "
        "statements, interest, and a check of all of them against the booked entries.")

DAYS_HELD = 90  # the core system gives the booked entries of the last 90 days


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
                out.append({"kind": "standing_order_paid_after_cancellation", "account_id": o["account_id"],
                            "record_ids": [o["order_id"], run["transaction_id"]], "amount": run["amount"],
                            "currency": o["currency"],
                            "sentence": f"Standing order {o['order_id']} was cancelled on {o['cancelled_on']}, and "
                                        f"{run['transaction_id']} of {money(run['amount'], o['currency'])} was paid on {run['date']}, "
                                        f"{late} days later."})
    seen = {}
    for c in sorted(data["dep_collections"].values(), key=lambda c: c["collection_id"]):
        if not mine(c) or c["status"] != "collected":
            continue
        m = data["dep_mandates"][c["mandate_id"]]
        if m["cancelled_on"] and c["due_date"] > m["cancelled_on"]:
            late = (date.fromisoformat(c["due_date"]) - date.fromisoformat(m["cancelled_on"])).days
            out.append({"kind": "collection_after_cancellation", "account_id": c["account_id"],
                        "record_ids": [m["mandate_id"], c["collection_id"], c["transaction_id"]], "amount": c["amount"],
                        "currency": c["currency"],
                        "sentence": f"Mandate {m['mandate_id']} was cancelled on {m['cancelled_on']}, and collection "
                                    f"{c['collection_id']} of {money(c['amount'], c['currency'])} was debited on {c['due_date']}, "
                                    f"{late} days later ({c['transaction_id']})."})
        cap = m["maximum_amount"]
        if cap is not None and c["amount"] > cap:
            over = round(c["amount"] - cap, 2)
            out.append({"kind": "collection_above_mandate_limit", "account_id": c["account_id"],
                        "record_ids": [m["mandate_id"], c["collection_id"], c["transaction_id"]], "amount": over,
                        "currency": c["currency"],
                        "sentence": f"Collection {c['collection_id']} of {money(c['amount'], c['currency'])} on {c['due_date']} is "
                                    f"{money(over, c['currency'])} above the limit of {money(cap, c['currency'])} on mandate "
                                    f"{m['mandate_id']} ({c['transaction_id']})."})
        first = seen.setdefault((c["mandate_id"], c["due_date"], c["amount"]), c["collection_id"])
        if first != c["collection_id"]:
            out.append({"kind": "collection_taken_twice", "account_id": c["account_id"],
                        "record_ids": [m["mandate_id"], first, c["collection_id"]], "amount": c["amount"], "currency": c["currency"],
                        "sentence": f"Collections {first} and {c['collection_id']} under mandate {m['mandate_id']} are both of "
                                    f"{money(c['amount'], c['currency'])} on {c['due_date']}."})
    return out


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE,
                      description="This system services the deposit accounts the core system holds. It gives the terms of each "
                                  "product, an account's balances by type (booked, held, arranged overdraft, available), the holds, "
                                  "the standing orders with each payment made, the direct debit mandates with each collection, a "
                                  "statement for a month and the interest of a period, and it does every sum. Its check sets these "
                                  "records beside the booked entries and names each difference. A refund claim is a draft; releasing "
                                  "a hold and cancelling a standing order or a mandate are changes for a named person.")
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

    # ---------------------------------------------------------------- products
    @reg(app, "get", "/products", "list_deposit_products", "List the deposit products",
         "List the deposit products the bank sells: product_id, name (the same words as the product of an account in the core "
         "system), kind (current or savings), currency, monthly fee, the interest tiers with the rate of each, the days of notice "
         "a withdrawal needs, the code of the terms document where the policy library holds one, and how many accounts are on it.")
    def list_deposit_products():
        return listing(sorted(d()["dep_products"].values(), key=lambda p: p["product_id"]))

    @reg(app, "get", "/products/{product_id}", "get_deposit_product", "Get one deposit product",
         "Read the terms of one deposit product: its fee, its interest tiers (each with the top of the tier and the rate in "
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
         "already paid says so, and gives the id of the entry that reversed it when there is one.")
    def get_standing_order(order_id: str = Path(..., description="Standing order id, for example SO-3014.")):
        return one("dep_standing_orders", "standing order", order_id, "Use list_standing_orders to find ids.")

    @reg(app, "post", "/standing-orders/{order_id}/cancel", "cancel_standing_order", "Cancel a standing order (change)",
         "Cancel one standing order, so no further payment is made under it. This is a change and needs the name of the person "
         "who cancels it for the customer. Refused with 409, with the date, when it is already cancelled. Payments already made "
         "are not touched: a payment made in error is a matter for a refund, which a person decides.")
    def cancel_standing_order(body: CancelInstruction, order_id: str = Path(..., description="Standing order id, for example SO-3003.")):
        o = one("dep_standing_orders", "standing order", order_id, "Use list_standing_orders to find ids.")
        with st.lock:
            if o["status"] == "cancelled":
                raise conflict(f"Standing order {order_id} was already cancelled on {o['cancelled_on']}. Nothing was changed.")
            o.update(status="cancelled", cancelled_on=today(), cancelled_by=body.requested_by, cancel_note=body.note, next_due=None)
            st.save()
        return {"applied": True, "kind": "change", "standing_order": o}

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
         "returned (debited and paid back). The answer also gives the total collected and the drafts of refund claims on file.")
    def get_direct_debit_mandate(mandate_id: str = Path(..., description="Mandate id, for example DDM-4002.")):
        m = one("dep_mandates", "direct debit mandate", mandate_id, "Use list_direct_debit_mandates to find ids.")
        rows = sorted((c for c in d()["dep_collections"].values() if c["mandate_id"] == mandate_id),
                      key=lambda c: (c["due_date"], c["collection_id"]))
        return {**m, "collections": rows,
                "total_collected": round(sum(c["amount"] for c in rows if c["status"] == "collected"), 2),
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
         "already debited are not touched: getting one back is a refund claim, which is a draft here and a person decides.")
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
         "collection. A person decides it.")
    def list_direct_debit_refund_claims(mandate_id: str = Path(..., description="Mandate id, for example DDM-4002.")):
        one("dep_mandates", "direct debit mandate", mandate_id, "Use list_direct_debit_mandates to find ids.")
        drafts = d()["dep_refund_claims"].get(mandate_id, {}).get("drafts", [])
        return listing(drafts, mandate_id=mandate_id)

    @reg(app, "post", "/mandates/{mandate_id}/refund-claims", "save_direct_debit_refund_claim", "Save a refund claim on a mandate (draft)",
         "Save a claim that the customer should have one or more collections back: the collections, the reason, the amount and "
         "the facts. This is a draft: stored with who wrote it, a time and a version number, earlier versions kept. It pays "
         "nothing back and changes no collection or mandate. Refused with 422, and nothing is saved, when a collection is not a "
         "collected collection of this mandate, when a collection is given twice, when the reason is amount_above_mandate_limit and the mandate has no limit, and "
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
            if c["status"] != "collected":
                raise HTTPException(422, f"Collection {cid} is {c['status']}: nothing was debited for it, so there is nothing to claim back. Nothing was saved.")
            rows.append(c)
        if body.reason == "amount_above_mandate_limit" and m["maximum_amount"] is None:
            raise HTTPException(422, f"Mandate {mandate_id} has no limit, so no collection can be above it. Nothing was saved.")
        total = claim_total(m, rows, body.reason)
        if round(body.amount_claimed, 2) != total:
            raise HTTPException(422, f"amount_claimed is {body.amount_claimed:,.2f} and the bank's sum for {', '.join(ids)} with the reason "
                                     f"{body.reason} is {total:,.2f}. Nothing was saved.")
        with st.lock:
            holder = d()["dep_refund_claims"].setdefault(mandate_id, {"mandate_id": mandate_id, "drafts": []})
            v = st.add_draft(holder, "drafts", {"collection_ids": ids, "reason": body.reason, "amount_claimed": total,
                                                "currency": m["currency"], "explanation": body.explanation}, body.drafted_by)
        return {"applied": True, "kind": "draft", "draft": v}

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
         "amount and a sentence. The kinds: hold_past_expiry (an active hold whose expiry has passed), standing_order_paid_twice "
         "(with corrected true when the bank has reversed the second payment), standing_order_paid_after_cancellation, "
         "collection_after_cancellation, collection_above_mandate_limit (the amount is the part above the limit) and "
         "collection_taken_twice. The answer gives the count by kind. It is worked out afresh on every call, so a finding goes "
         "when its record is put right. It saves nothing and changes nothing: a person decides each refund.")
    def check_account_servicing(account_id: str | None = Query(None, description="Only this account, for example ACC-1022-02. Leave it out for every account.")):
        if account_id is not None:
            account_or_404(account_id)
        rows = findings(d(), today(), account_id)
        by_kind: dict = {}
        for f in rows:
            by_kind[f["kind"]] = by_kind.get(f["kind"], 0) + 1
        return {"count": len(rows), "items": rows, "by_kind": by_kind, "account_id": account_id, "read_on": today(), "saved": False}

    return app
