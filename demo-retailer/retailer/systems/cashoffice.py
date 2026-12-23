"""Cash office, version 1.5: till sessions with every transaction, cash movements and the safe log, the check of a
till's cash and card takings, the notes saved on a session and the corrections a named person records."""

from __future__ import annotations

from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import BaseModel, Field

from ..common import Ctx, conflict, listing, make_subapp, not_found, paged, reg
from ..seed_base import VAT_RATE, money
from ..seed_cash import MATCH_MINUTES, PAID_OUT_LIMIT, RULES_DOCUMENT, TOLERANCE, cash_position, minutes
from ..store import now_iso

KEY = "cashoffice"
TITLE = "Cash office"
LINE = ("Yesterday's till sessions of six sites with every transaction rung up on them, the cash drops and the safe log, "
        "the cash office rules, the check of each till's cash and card takings, and the notes and corrections saved on a session.")

FINDINGS = Literal["float_differs_from_the_last_close", "drop_differs_from_the_safe_count", "drop_with_no_safe_entry",
                   "drop_counted_by_one_person", "paid_out_above_the_limit", "paid_out_without_a_receipt",
                   "paid_out_without_an_approver", "transaction_number_missing", "card_tender_with_no_terminal_payment",
                   "cash_sale_the_terminal_took_by_card", "card_payment_taken_twice", "terminal_payment_with_no_sale",
                   "difference_above_tolerance_not_reported", "difference_not_explained"]
OUTCOMES = Literal["balanced", "explained", "within_tolerance", "above_tolerance"]
STEPS = Literal["none", "correct_the_drop", "correct_the_tender", "correct_the_float", "report_to_the_manager",
                "return_the_card_payment", "ask_a_person"]
SESSION_ROW = ("session_id, site_id, till, business_date, opened_at, closed_at, status, opening_float, counted_cash, "
               "difference_recorded_at_close (the cash counted minus the cash the till expected when it closed: positive is "
               "over, negative is short), difference_reported (who was told and when, or empty), transaction_count, notes "
               "and corrections (how many are saved)")
TRANSACTION_FIELDS = ("transaction_id, session_id, site_id, till, sequence_number, business_date, time, cashier_id, kind (sale, "
                      "refund or void), total and tax_included in US dollars, tenders (each with tender, which is cash or card, "
                      "amount, cash_given and change_given for cash, and authorisation_code for card), original_transaction_id "
                      "(refunds: the sale that is refunded), reason, after_payment (voids) and tender_corrections")


class NoteFinding(BaseModel):
    kind: FINDINGS = Field(..., description="What was found, as get_till_reconciliation names it. difference_not_explained is "
                                            "for cash that no record explains.")
    amount: float = Field(..., description="The amount of the finding in US dollars. Negative when the drawer is short by it.")
    record_ids: list[str] = Field(..., min_length=1, description="The ids of the records the finding rests on: a transaction "
                                  "id, a cash movement id, a slip reference, a safe entry id, a payment id, or the session id.")
    what_the_records_show: str = Field(..., min_length=1, description="What those records show, in one plain sentence with "
                                       "the figures. Nothing about who is at fault.")


class ReconciliationNote(BaseModel):
    outcome: OUTCOMES = Field(..., description="Where the till stands. balanced: no difference. explained: the records explain "
                                               "all of the difference. within_tolerance: up to 5.00 is not explained. "
                                               "above_tolerance: more than 5.00 is not explained.")
    findings: list[NoteFinding] = Field(default_factory=list, description="One entry for each finding. Empty when there is none.")
    unexplained_amount: float = Field(0.0, description="The part of the difference no record explains, in US dollars. 0 when "
                                                       "all of it is explained.")
    proposed_next_steps: list[STEPS] = Field(..., min_length=1, description="What the drafter proposes, one or more. none means "
                                             "nothing is to be done, and it stands alone. A person does every step.")
    summary: str = Field("", description="A short summary in plain sentences. It names no person as at fault. Optional.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")


class DropCorrection(BaseModel):
    amount: float = Field(..., gt=0, description="The amount the drop is corrected to, in US dollars. It must be the amount the "
                                                  "safe log counted for the slip.")
    corrected_by: str = Field(..., min_length=1, description="The person who records the correction. Free text.")
    note: str = Field("", description="Optional note kept with the correction.")


class TenderCorrection(BaseModel):
    authorisation_code: str = Field(..., min_length=1, description="The authorisation code of the terminal payment that paid "
                                                                  "for the sale, as list_card_payments in the payments system gives it.")
    corrected_by: str = Field(..., min_length=1, description="The person who records the correction. Free text.")
    note: str = Field("", description="Optional note kept with the correction.")


class FloatCorrection(BaseModel):
    amount: float = Field(..., gt=0, description="The opening float it is corrected to, in US dollars. It must be the float the "
                                                  "last close left in the drawer.")
    corrected_by: str = Field(..., min_length=1, description="The person who records the correction. Free text.")
    note: str = Field("", description="Optional note kept with the correction.")


def session_transactions(data: dict, session_id: str) -> list[dict]:
    rows = [t for t in data["co_transactions"].values() if t["session_id"] == session_id]
    return sorted(rows, key=lambda t: t["sequence_number"])


def terminal_records(data: dict, session: dict) -> tuple[list[dict], list[dict]]:
    """The card terminal's payments and refunds for one till on its business date, oldest first."""
    on, terminal = session["business_date"], session["terminal_id"]
    paid = [p for p in data["pay_payments"].values() if p["terminal_id"] == terminal and p["captured_on"] == on]
    back = [r for r in data["pay_refunds"].values() if r["terminal_id"] == terminal and r["issued_on"] == on]
    return sorted(paid, key=lambda p: p["authorised_at"]), sorted(back, key=lambda r: r["refund_id"])


def reconcile(data: dict, session_id: str) -> dict:
    """Set one till's cash against its own records, the safe log and the card terminal, from the live records.

    It works the expected cash out again every time, so a correction shows at once. Each finding names its records
    and its figures. It says what the records show and never why.
    """
    s = data["co_sessions"][session_id]
    txs = session_transactions(data, session_id)
    pos = cash_position(s, txs)
    payments, card_refunds = terminal_records(data, s)
    findings = []

    def add(kind: str, rule: str, amount: float, effect: float, sentence: str, **records) -> None:
        findings.append({"kind": kind, "rule": rule, "amount": money(amount), "effect_on_the_difference": money(effect),
                         "records": records, "sentence": sentence})

    last = s["last_close"]
    if last["float_left"] != s["opening_float"]:
        gap = money(last["float_left"] - s["opening_float"])
        add("float_differs_from_the_last_close", "CO-1", gap, gap,
            f"The till was opened with a float of {s['opening_float']:.2f}. The last close, on {last['business_date']}, left "
            f"{last['float_left']:.2f} in the drawer. The drawer held {gap:+.2f} against what the till was told.",
            session_id=session_id)
    safe = {e["slip_ref"]: e for e in data["co_safe_entries"].values() if e["session_id"] == session_id}
    for m in s["cash_movements"]:
        if m["kind"] == "cash_drop":
            entry = safe.get(m["slip_ref"])
            if not entry:
                add("drop_with_no_safe_entry", "CO-4", m["amount"], 0.0,
                    f"Drop {m['movement_id']} of {m['amount']:.2f} on slip {m['slip_ref']} has no entry in the safe log.",
                    movement_id=m["movement_id"], slip_ref=m["slip_ref"])
                continue
            if entry["counted_amount"] != m["amount"]:
                gap = money(m["amount"] - entry["counted_amount"])
                add("drop_differs_from_the_safe_count", "CO-4", gap, gap,
                    f"Drop {m['movement_id']} is keyed on the till as {m['amount']:.2f}. The safe log counted "
                    f"{entry['counted_amount']:.2f} for the same slip, {m['slip_ref']}, by {' and '.join(entry['counted_by'])}. "
                    f"The drawer gave up {-gap:.2f} more than the till was told.",
                    movement_id=m["movement_id"], slip_ref=m["slip_ref"], safe_entry_id=entry["entry_id"])
            if len(entry["counted_by"]) < 2:
                add("drop_counted_by_one_person", "CO-4", m["amount"], 0.0,
                    f"Safe entry {entry['entry_id']} for slip {m['slip_ref']} names one colleague. The rule asks for two.",
                    movement_id=m["movement_id"], slip_ref=m["slip_ref"], safe_entry_id=entry["entry_id"])
        elif m["kind"] == "paid_out":
            if m["amount"] > PAID_OUT_LIMIT:
                add("paid_out_above_the_limit", "CO-6", m["amount"], 0.0,
                    f"Paid-out {m['movement_id']} of {m['amount']:.2f} for '{m['what_for']}' is above the limit of "
                    f"{PAID_OUT_LIMIT:.2f}.", movement_id=m["movement_id"])
            if not m["receipt_ref"]:
                add("paid_out_without_a_receipt", "CO-6", m["amount"], 0.0,
                    f"Paid-out {m['movement_id']} of {m['amount']:.2f} has no receipt reference.", movement_id=m["movement_id"])
            if not m["approved_by"]:
                add("paid_out_without_an_approver", "CO-6", m["amount"], 0.0,
                    f"Paid-out {m['movement_id']} of {m['amount']:.2f} names no manager.", movement_id=m["movement_id"])
    numbers = [t["sequence_number"] for t in txs]
    missing = [n for n in range(numbers[0], numbers[-1] + 1) if n not in set(numbers)] if numbers else []
    if missing:
        add("transaction_number_missing", "CO-7", 0.0, 0.0,
            f"The till numbered its transactions from {numbers[0]} to {numbers[-1]}. "
            f"{', '.join(str(n) for n in missing)} {'is' if len(missing) == 1 else 'are'} missing from the sequence.",
            session_id=session_id, missing_numbers=missing)

    # --- card tenders against the terminal
    codes_paid = {p["authorisation_code"]: p for p in payments}
    codes_back = {r["authorisation_code"]: r for r in card_refunds}
    carried, card_tenders, refund_tenders = set(), 0, 0
    for t in txs:
        for x in t["tenders"]:
            if x["tender"] != "card":
                continue
            card_tenders += t["kind"] == "sale"
            refund_tenders += t["kind"] == "refund"
            held = (codes_paid if t["kind"] == "sale" else codes_back).get(x["authorisation_code"])
            if not held or held["amount"] != x["amount"]:
                add("card_tender_with_no_terminal_payment", "CO-5", x["amount"], 0.0,
                    f"Transaction {t['transaction_id']} has a card tender of {x['amount']:.2f} with code "
                    f"{x['authorisation_code']}. The terminal holds no {'payment' if t['kind'] == 'sale' else 'refund'} "
                    "with that code for that amount.", transaction_id=t["transaction_id"])
            else:
                carried.add(x["authorisation_code"])
    used: set = set()
    unmatched = [p for p in payments if p["authorisation_code"] not in carried]
    for p in unmatched:
        at = minutes(p["authorised_at"][11:16])
        near = [t for t in txs if t["kind"] == "sale" and abs(minutes(t["time"]) - at) <= MATCH_MINUTES and t["total"] == p["amount"]]
        cash_sale = next((t for t in near if len(t["tenders"]) == 1 and t["tenders"][0]["tender"] == "cash"
                          and t["transaction_id"] not in used), None)
        card_sale = next((t for t in near if any(x["tender"] == "card" for x in t["tenders"])), None)
        back = sorted(r["refund_id"] for r in data["pay_refunds"].values() if r["payment_id"] == p["payment_id"] and r["status"] == "issued")
        returned = f" Refund {back[0]} has returned it." if back else ""
        if cash_sale:
            used.add(cash_sale["transaction_id"])
            add("cash_sale_the_terminal_took_by_card", "CO-5", -p["amount"], -p["amount"],
                f"The terminal holds payment {p['payment_id']} of {p['amount']:.2f} at {p['authorised_at'][11:16]} that no card "
                f"tender carries. Sale {cash_sale['transaction_id']} of {cash_sale['total']:.2f} at {cash_sale['time']} on the "
                "same till is keyed as cash. The sale was paid by card, so the till expects cash that was never taken.",
                payment_id=p["payment_id"], transaction_id=cash_sale["transaction_id"], authorisation_code=p["authorisation_code"])
        elif card_sale:
            add("card_payment_taken_twice", "CO-5", p["amount"], 0.0,
                f"The terminal holds payment {p['payment_id']} of {p['amount']:.2f} at {p['authorised_at'][11:16]} that no card "
                f"tender carries. Sale {card_sale['transaction_id']} of {card_sale['total']:.2f} at {card_sale['time']} was "
                f"paid by card on the same till. The card was charged twice for one sale.{returned}",
                payment_id=p["payment_id"], transaction_id=card_sale["transaction_id"], refund_ids=back)
        else:
            add("terminal_payment_with_no_sale", "CO-5", p["amount"], 0.0,
                f"The terminal holds payment {p['payment_id']} of {p['amount']:.2f} at {p['authorised_at'][11:16]}. No sale of "
                f"that amount is on the till within {MATCH_MINUTES} minutes of it.{returned}", payment_id=p["payment_id"],
                refund_ids=back)

    recorded = s["difference_recorded_at_close"]
    if abs(recorded) > TOLERANCE and not s["difference_reported"]:
        add("difference_above_tolerance_not_reported", "CO-3", recorded, 0.0,
            f"The till closed {abs(recorded):.2f} {'over' if recorded > 0 else 'short'}, which is above the tolerance of "
            f"{TOLERANCE:.2f}. The session names nobody it was reported to.", session_id=session_id)

    explained = money(sum(f["effect_on_the_difference"] for f in findings))
    unexplained = money(pos["difference"] - explained)
    outcome = ("balanced" if pos["difference"] == 0 and unexplained == 0 else "explained" if unexplained == 0
               else "within_tolerance" if abs(unexplained) <= TOLERANCE else "above_tolerance")
    card_total = money(sum(x["amount"] for t in txs if t["kind"] == "sale" for x in t["tenders"] if x["tender"] == "card"))
    return {
        "session_id": session_id, "site_id": s["site_id"], "till": s["till"], "business_date": s["business_date"],
        "currency": "USD", **pos, "difference_recorded_at_close": recorded, "tolerance": TOLERANCE,
        "explained_by_the_findings": explained, "not_explained": unexplained, "outcome": outcome,
        "difference_reported": s["difference_reported"],
        "working": f"Expected cash: {pos['opening_float']:.2f} float + {pos['cash_sales']:.2f} cash sales - "
                   f"{pos['cash_refunds']:.2f} cash refunds + {pos['paid_in']:.2f} paid in - {pos['paid_out']:.2f} paid out - "
                   f"{pos['cash_drops']:.2f} drops = {pos['expected_cash']:.2f}. Counted: {pos['counted_cash']:.2f}. Difference: "
                   f"{pos['difference']:+.2f}. The findings account for {explained:+.2f}. Not explained: {unexplained:+.2f}.",
        "finding_count": len(findings), "findings": findings,
        "card": {"card_tenders": card_tenders, "card_sales": card_total, "terminal_payments": len(payments),
                 "terminal_total": money(sum(p["amount"] for p in payments)), "card_refund_tenders": refund_tenders,
                 "terminal_refunds": len(card_refunds),
                 "terminal_payments_no_tender_carries": [p["payment_id"] for p in unmatched]},
        "corrections": s["corrections"],
        "what_the_check_does_not_decide": RULES_DOCUMENT["what_the_rules_do_not_decide"],
    }


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE,
                      description="This system holds the till sessions of the day before the retailer date at six sites: both "
                                  "counter tills of four restaurants and two tills of each of two stores. It holds every sale, "
                                  "refund and void rung up on them, the cash dropped to the safe and paid out, the safe log "
                                  "and the cash office rules. A restaurant's orders paid in the app are in no till session. "
                                  "Colleagues appear by id only. Saving a reconciliation note is a draft. Correcting a drop, a "
                                  "tender or a float changes a record, needs a named person, and is refused unless another "
                                  "record supports the new figure.")
    st = ctx.store
    d = lambda: st.data

    def session_or_404(session_id: str) -> dict:
        s = d()["co_sessions"].get(session_id)
        if not s:
            raise not_found("till session", session_id, "Session ids look like TS-R031-1123-T2. Use list_till_sessions.")
        return s

    def transaction_or_404(transaction_id: str) -> dict:
        t = d()["co_transactions"].get(transaction_id)
        if not t:
            raise not_found("till transaction", transaction_id, "Use list_till_transactions to find transaction ids.")
        return t

    def site_or_404(site_id: str) -> None:
        if site_id not in d()["sites"]:
            raise not_found("site", site_id, "Site ids look like S-104 or R-031.")

    def session_row(s: dict) -> dict:
        keys = ("session_id", "site_id", "till", "business_date", "opened_at", "closed_at", "status", "opening_float",
                "counted_cash", "difference_recorded_at_close", "difference_reported", "transaction_count")
        return {**{k: s[k] for k in keys}, "notes": len(s["notes"]), "corrections": len(s["corrections"])}

    def correction(s: dict, kind: str, record_id: str, was, now, who: str, note: str, before: float) -> dict:
        row = {"kind": kind, "record_id": record_id, "was": was, "now": now, "corrected_by": who, "corrected_at": now_iso(),
               "note": note}
        s["corrections"].append(row)
        st.save()
        after = reconcile(d(), s["session_id"])
        return {"applied": True, "kind": "change", "correction": row, "difference_before": before,
                "difference_after": after["difference"], "outcome": after["outcome"]}

    session_p = Path(..., description="Till session id, for example TS-R031-1123-T2.")
    transaction_p = Path(..., description="Till transaction id, for example TX-R031-T2-0830.")

    @reg(app, "get", "/rules", "get_cash_office_rules", "Get the cash office rules",
         "Read the cash office rules: document, version, owner, standard_float (restaurant and store), tolerance, "
         "paid_out_limit, tender_match_minutes, currency, rules (each with rule_id, title and text) and "
         "what_the_rules_do_not_decide. There are eight rules, CO-1 to CO-8. They say how expected cash is worked out, what "
         "difference is within tolerance, how a drop, a card tender and a paid-out are checked, and when a record may be "
         "corrected. Cite a rule by its id.")
    def get_cash_office_rules():
        return RULES_DOCUMENT

    @reg(app, "get", "/sessions", "list_till_sessions", "List till sessions",
         f"List the till sessions, by site and till. Each row has {SESSION_ROW}. The filter site_id is optional. The answer "
         "has count, total, limit, offset and next_offset (empty on the last page). A session is one till on one day, from "
         "the float at opening to the cash counted at close. Read one with get_till_session and check it with "
         "get_till_reconciliation. An unknown site_id is refused with 404.")
    def list_till_sessions(site_id: str | None = Query(None, description="Only sessions of this store or restaurant, for example S-104."),
                           limit: int = Query(50, ge=1, le=200, description="Most rows to return, up to 200."),
                           offset: int = Query(0, ge=0, description="How many matching rows to skip.")):
        if site_id:
            site_or_404(site_id)
        rows = [session_row(s) for s in d()["co_sessions"].values() if not site_id or s["site_id"] == site_id]
        return paged(sorted(rows, key=lambda r: r["session_id"]), limit, offset)

    @reg(app, "get", "/sessions/{session_id}", "get_till_session", "Get one till session",
         "Read one till session: session_id, site_id, site_name, till, terminal_id (the till's card terminal), business_date, "
         "opened_at, closed_at, opened_by, closed_by, status, standard_float, opening_float, opening_float_first_keyed (set "
         "when the float was corrected), last_close (business_date and float_left: what the last close left in the drawer), "
         "cash_movements (each with movement_id, kind, which is cash_drop or paid_out, time, amount, slip_ref for a drop, "
         "receipt_ref and what_for for a paid-out, keyed_by, approved_by and amount_first_keyed), counted_cash, "
         "difference_recorded_at_close, difference_reported, transaction_count, first_sequence_number, last_sequence_number, "
         "corrections and notes (every saved note, each a version). It adds cash: the expected cash by the till's records "
         "as they stand now, with opening_float, cash_sales, cash_refunds, card_sales, card_refunds, paid_in, paid_out, "
         "cash_drops, expected_cash, counted_cash and difference. Read the transactions with list_till_transactions.")
    def get_till_session(session_id: str = session_p):
        s = session_or_404(session_id)
        return {**s, "cash": cash_position(s, session_transactions(d(), session_id))}

    @reg(app, "get", "/transactions", "list_till_transactions", "List till transactions",
         f"List the transactions rung up on the tills, in the order of their numbers. Each row has {TRANSACTION_FIELDS}, and "
         "line_count in place of the lines. Every filter is optional and the filters add up: session_id, site_id, kind and "
         "tender. A page is 20 rows unless limit is set. The answer has count, total, limit, offset and next_offset (empty on "
         "the last page): every session holds more than 20 transactions, so read on with offset until next_offset is "
         "empty. Read one transaction with its lines with "
         "get_till_transaction.")
    def list_till_transactions(
            session_id: str | None = Query(None, description="Only transactions of this till session, for example TS-R031-1123-T2."),
            site_id: str | None = Query(None, description="Only transactions of this store or restaurant, for example R-031."),
            kind: Literal["sale", "refund", "void"] | None = Query(None, description="Only this kind of transaction."),
            tender: Literal["cash", "card"] | None = Query(None, description="Only transactions with a tender of this kind."),
            limit: int = Query(20, ge=1, le=500, description="Most rows to return: 20 unless set, up to 500."),
            offset: int = Query(0, ge=0, description="How many matching rows to skip.")):
        if session_id:
            session_or_404(session_id)
        if site_id:
            site_or_404(site_id)
        rows = [{**{k: v for k, v in t.items() if k != "lines"}, "line_count": len(t["lines"])}
                for t in d()["co_transactions"].values()
                if (not session_id or t["session_id"] == session_id) and (not site_id or t["site_id"] == site_id)
                and (not kind or t["kind"] == kind) and (not tender or any(x["tender"] == tender for x in t["tenders"]))]
        return paged(sorted(rows, key=lambda t: (t["session_id"], t["sequence_number"])), limit, offset)

    @reg(app, "get", "/transactions/{transaction_id}", "get_till_transaction", "Get one till transaction",
         f"Read one transaction: {TRANSACTION_FIELDS}, and lines (line_no, item_id, item, quantity, unit_price, amount). "
         "Prices include tax. A void was rung up and cancelled before payment: it has no tender and moves no money. A card "
         "tender's authorisation_code is the code of one payment on the till's card terminal, which the payments system holds.")
    def get_till_transaction(transaction_id: str = transaction_p):
        return transaction_or_404(transaction_id)

    @reg(app, "get", "/safe", "list_safe_entries", "List the safe log",
         "List the safe log: one entry for each cash drop counted into a site's safe, by site and time. Each entry has "
         "entry_id, site_id, business_date, time, kind, session_id, till, slip_ref (the number of the drop slip), "
         "counted_amount in US dollars and counted_by (the ids of the colleagues who counted it). The filter site_id is "
         "optional. A drop on a till and its safe entry share the slip_ref.")
    def list_safe_entries(site_id: str | None = Query(None, description="Only entries of this store or restaurant, for example S-104.")):
        if site_id:
            site_or_404(site_id)
        rows = [e for e in d()["co_safe_entries"].values() if not site_id or e["site_id"] == site_id]
        return listing(sorted(rows, key=lambda e: e["entry_id"]))

    @reg(app, "get", "/sessions/{session_id}/reconciliation", "get_till_reconciliation", "Check one till session",
         "Check one till session against its own records, the safe log and the card terminal. It reads the records as they "
         "stand now. The answer has opening_float, cash_sales, cash_refunds, card_sales, card_refunds, paid_in, paid_out, "
         "cash_drops, expected_cash, counted_cash, difference (counted minus expected: positive is over), "
         "difference_recorded_at_close, tolerance, explained_by_the_findings, not_explained, outcome (balanced, explained, "
         "within_tolerance or above_tolerance, judged on the part that is not explained), difference_reported, working (the "
         "sum in words), finding_count and findings. Each finding has kind, rule, amount, effect_on_the_difference (the part "
         "of the cash difference it accounts for), records (the ids it rests on) and sentence. card gives the card tenders "
         "set against the terminal: card_tenders, card_sales, terminal_payments, terminal_total, card_refund_tenders, "
         "terminal_refunds and "
         "terminal_payments_no_tender_carries. corrections lists what a person has corrected, each with kind (drop, tender "
         "or float), record_id, was, now, corrected_by, corrected_at and note. The check says what the records show. It "
         "does not say why, and it names no colleague as at fault.")
    def get_till_reconciliation(session_id: str = session_p):
        session_or_404(session_id)
        return reconcile(d(), session_id)

    @reg(app, "get", "/sites/{site_id}/trading-day", "get_trading_day_summary", "Get a site's trading day summary",
         "Read the summary of one site's trading day from its till sessions: site_id, business_date, tills (one row for each "
         "session, as list_till_sessions gives it), sales_count, refund_count, void_count, gross_sales, refunds, net_sales and "
         "tax_included in US dollars, by_tender (cash and card, each with sales, refunds and net), cash_dropped, cash_paid_out, "
         "cash_counted, difference_recorded (the tills' differences added up) and items (item_id, item, quantity and amount "
         "of what was sold, largest amount first). It covers the tills the cash office holds, which for a store are two of "
         "its tills. A site with no till session is refused with 404.")
    def get_trading_day_summary(site_id: str = Path(..., description="Site id, for example R-058.")):
        site_or_404(site_id)
        sessions = sorted((s for s in d()["co_sessions"].values() if s["site_id"] == site_id), key=lambda s: s["session_id"])
        if not sessions:
            held = sorted({s["site_id"] for s in d()["co_sessions"].values()})
            raise not_found("till session at site", site_id, f"The cash office holds sessions for {', '.join(held)}.")
        txs = [t for s in sessions for t in session_transactions(d(), s["session_id"])]
        by = {"cash": {"sales": 0.0, "refunds": 0.0}, "card": {"sales": 0.0, "refunds": 0.0}}
        items: dict = {}
        for t in txs:
            if t["kind"] == "void":
                continue
            for x in t["tenders"]:
                side = "sales" if t["kind"] == "sale" else "refunds"
                by[x["tender"]][side] = money(by[x["tender"]][side] + x["amount"])
            if t["kind"] == "sale":
                for line in t["lines"]:
                    item = items.setdefault(line["item_id"], {"item_id": line["item_id"], "item": line["item"], "quantity": 0, "amount": 0.0})
                    item["quantity"] += line["quantity"]
                    item["amount"] = money(item["amount"] + line["amount"])
        gross = money(by["cash"]["sales"] + by["card"]["sales"])
        back = money(by["cash"]["refunds"] + by["card"]["refunds"])
        moved = lambda kind: money(sum(m["amount"] for s in sessions for m in s["cash_movements"] if m["kind"] == kind))
        return {"site_id": site_id, "business_date": sessions[0]["business_date"], "currency": "USD",
                "tills": [session_row(s) for s in sessions],
                "sales_count": sum(1 for t in txs if t["kind"] == "sale"), "refund_count": sum(1 for t in txs if t["kind"] == "refund"),
                "void_count": sum(1 for t in txs if t["kind"] == "void"), "gross_sales": gross, "refunds": back,
                "net_sales": money(gross - back), "tax_included": money((gross - back) * VAT_RATE / (1 + VAT_RATE)),
                "by_tender": {k: {**v, "net": money(v["sales"] - v["refunds"])} for k, v in by.items()},
                "cash_dropped": moved("cash_drop"), "cash_paid_out": moved("paid_out"),
                "cash_counted": money(sum(s["counted_cash"] for s in sessions)),
                "difference_recorded": money(sum(s["difference_recorded_at_close"] for s in sessions)),
                "items": sorted(items.values(), key=lambda x: (-x["amount"], x["item_id"]))}

    @reg(app, "get", "/notes", "list_till_reconciliation_notes", "List the saved reconciliation notes",
         "List every reconciliation note saved on a till session, by session and version. Each row has session_id, site_id, "
         "till and the note: version, drafted_by, drafted_at, outcome, findings (kind, amount, record_ids, "
         "what_the_records_show), unexplained_amount, proposed_next_steps and summary. The filters session_id and site_id "
         "are optional. The list is empty when nothing was saved.")
    def list_till_reconciliation_notes(
            session_id: str | None = Query(None, description="Only notes on this till session, for example TS-S104-1123-T5."),
            site_id: str | None = Query(None, description="Only notes on sessions of this store or restaurant.")):
        if session_id:
            session_or_404(session_id)
        rows = [{"session_id": s["session_id"], "site_id": s["site_id"], "till": s["till"], **n}
                for s in sorted(d()["co_sessions"].values(), key=lambda s: s["session_id"]) for n in s["notes"]
                if (not session_id or s["session_id"] == session_id) and (not site_id or s["site_id"] == site_id)]
        return listing(rows)

    @reg(app, "post", "/sessions/{session_id}/notes", "save_till_reconciliation_note", "Save a reconciliation note on a till session (draft)",
         "Save a reconciliation note on one till session, as a draft. It changes no record and corrects nothing. Each call is "
         "kept as a new version with who wrote it and when. Send outcome, findings (each with kind, amount, record_ids and "
         "what_the_records_show; an empty list when there is none), unexplained_amount, proposed_next_steps, an optional "
         "summary and drafted_by. outcome is balanced, explained, within_tolerance or above_tolerance. A next step is none, "
         "correct_the_drop, correct_the_tender, correct_the_float, report_to_the_manager, return_the_card_payment or "
         "ask_a_person. Every id in record_ids must be a record of this session: the session id, one of its transactions, "
         "cash movements, slips or safe entries, or a payment of its card terminal. An id that is not is refused with 422, "
         "and so is none sent together with another step. The note says what the records show. It names no person as at "
         "fault, and a person does every step. Returns the saved version.")
    def save_till_reconciliation_note(body: ReconciliationNote, session_id: str = session_p):
        s = session_or_404(session_id)
        payments, card_refunds = terminal_records(d(), s)
        known = {session_id} | {t["transaction_id"] for t in session_transactions(d(), session_id)}
        known |= {m["movement_id"] for m in s["cash_movements"]} | {m["slip_ref"] for m in s["cash_movements"] if m["slip_ref"]}
        known |= {e["entry_id"] for e in d()["co_safe_entries"].values() if e["session_id"] == session_id}
        known |= {p["payment_id"] for p in payments} | {r["refund_id"] for r in card_refunds}
        for f in body.findings:
            for rid in f.record_ids:
                if rid not in known:
                    raise HTTPException(422, f"{rid} is not a record of session {session_id}. Nothing was saved. Name the "
                                             "session, one of its transactions, cash movements, slips or safe entries, or a "
                                             "payment of its card terminal.")
        if "none" in body.proposed_next_steps and len(body.proposed_next_steps) > 1:
            raise HTTPException(422, "none stands alone in proposed_next_steps. Nothing was saved. Send none, or the steps "
                                     "without it.")
        payload = {"outcome": body.outcome, "findings": [f.model_dump() for f in body.findings],
                   "unexplained_amount": body.unexplained_amount, "proposed_next_steps": list(body.proposed_next_steps),
                   "summary": body.summary}
        v = st.add_draft(s, "notes", payload, body.drafted_by)
        return {"applied": True, "kind": "draft", "draft": v, "session_id": session_id}

    @reg(app, "post", "/sessions/{session_id}/drops/{slip_ref}/correction", "record_drop_correction",
         "Correct the amount keyed for a cash drop (change)",
         "Correct the amount keyed on the till for one cash drop to the amount the safe log counted. This is a change: the "
         "drop's amount becomes the safe count, the first figure is kept in amount_first_keyed, and the correction is listed "
         "on the session. Needs amount and corrected_by. Refused with 409 and the figures when the safe log holds no entry "
         "for the slip, when the keyed amount and the safe count already agree, and when the amount sent is not the safe "
         "count. A slip that is not of the session is refused with 404. It moves no cash. Returns the correction, the "
         "difference before and after, and the outcome of the check after it.")
    def record_drop_correction(body: DropCorrection, session_id: str = session_p,
                               slip_ref: str = Path(..., description="The number of the drop slip, for example DS-S104-1123-03.")):
        s = session_or_404(session_id)
        with st.lock:
            move = next((m for m in s["cash_movements"] if m["kind"] == "cash_drop" and m["slip_ref"] == slip_ref), None)
            if not move:
                raise not_found(f"cash drop in session {session_id} with slip", slip_ref, "The slips are in get_till_session.")
            entry = next((e for e in d()["co_safe_entries"].values() if e["slip_ref"] == slip_ref), None)
            if not entry:
                raise conflict(f"The safe log holds no entry for slip {slip_ref}, so no record supports a new figure for the "
                               f"drop keyed as {move['amount']:.2f}. Nothing was changed.")
            if entry["counted_amount"] == move["amount"]:
                raise conflict(f"Slip {slip_ref} is keyed as {move['amount']:.2f} and the safe log counted "
                               f"{entry['counted_amount']:.2f}. They agree. Nothing was changed.")
            if money(body.amount) != entry["counted_amount"]:
                raise conflict(f"The safe log counted {entry['counted_amount']:.2f} for slip {slip_ref}, and the till has "
                               f"{move['amount']:.2f}. The amount sent is {body.amount:.2f}. A drop is corrected to the safe "
                               "count only. Nothing was changed.")
            was, before = move["amount"], reconcile(d(), session_id)["difference"]
            move.update(amount_first_keyed=was, amount=entry["counted_amount"])
            return correction(s, "drop", move["movement_id"], was, move["amount"], body.corrected_by, body.note, before)

    @reg(app, "post", "/transactions/{transaction_id}/tender-correction", "record_tender_correction",
         "Correct a sale keyed as cash that the card terminal took (change)",
         "Correct the tender of one sale from cash to card. This is a change: the sale's tender becomes a card tender with "
         "the authorisation code sent, the first tender is kept in tender_corrections, and the correction is listed on the "
         "session. Needs authorisation_code and corrected_by. Refused with 409 and the figures unless the transaction is a "
         "sale with one cash tender, the till's terminal holds a payment with that code that no card tender carries, the "
         "payment is for the amount of the sale, and the two are within 5 minutes of each other. It moves no money and "
         "returns no payment. Returns the correction, the difference before and after, and the outcome of the check after it.")
    def record_tender_correction(body: TenderCorrection, transaction_id: str = transaction_p):
        t = transaction_or_404(transaction_id)
        s = d()["co_sessions"][t["session_id"]]
        with st.lock:
            if t["kind"] != "sale" or len(t["tenders"]) != 1 or t["tenders"][0]["tender"] != "cash":
                raise conflict(f"Transaction {transaction_id} is not a sale with one cash tender. Nothing was changed.")
            payments, _ = terminal_records(d(), s)
            p = next((p for p in payments if p["authorisation_code"] == body.authorisation_code), None)
            if not p:
                raise conflict(f"Terminal {s['terminal_id']} holds no payment with code {body.authorisation_code} on "
                               f"{s['business_date']}. Nothing was changed.")
            carried = {x["authorisation_code"] for other in session_transactions(d(), s["session_id"]) for x in other["tenders"]
                       if x["tender"] == "card"}
            if p["authorisation_code"] in carried:
                raise conflict(f"Payment {p['payment_id']} is already the card tender of another transaction. Nothing was changed.")
            if p["amount"] != t["total"]:
                raise conflict(f"Payment {p['payment_id']} is for {p['amount']:.2f} and the sale is for {t['total']:.2f}. "
                               "Nothing was changed.")
            apart = abs(minutes(p["authorised_at"][11:16]) - minutes(t["time"]))
            if apart > MATCH_MINUTES:
                raise conflict(f"Payment {p['payment_id']} was taken at {p['authorised_at'][11:16]} and the sale was rung up at "
                               f"{t['time']}, {apart} minutes apart. The rule allows {MATCH_MINUTES}. Nothing was changed.")
            before = reconcile(d(), s["session_id"])["difference"]
            t["tender_corrections"].append({"was": t["tenders"][0], "corrected_by": body.corrected_by, "corrected_at": now_iso()})
            t["tenders"] = [{"tender": "card", "amount": t["total"], "cash_given": None, "change_given": None,
                             "authorisation_code": p["authorisation_code"]}]
            return correction(s, "tender", transaction_id, "cash", "card", body.corrected_by, body.note, before)

    @reg(app, "post", "/sessions/{session_id}/float-correction", "record_float_correction",
         "Correct the float keyed at opening (change)",
         "Correct the opening float of one till session to the float the last close left in the drawer. This is a change: "
         "opening_float becomes that amount, the first figure is kept in opening_float_first_keyed, and the correction is "
         "listed on the session. Needs amount and corrected_by. Refused with 409 and the figures when the float keyed and "
         "the float left already agree, and when the amount sent is not the float the last close left. It moves no cash. "
         "Returns the correction, the difference before and after, and the outcome of the check after it.")
    def record_float_correction(body: FloatCorrection, session_id: str = session_p):
        s = session_or_404(session_id)
        with st.lock:
            left = s["last_close"]["float_left"]
            if left == s["opening_float"]:
                raise conflict(f"Session {session_id} was opened with {s['opening_float']:.2f} and the last close left "
                               f"{left:.2f}. They agree. Nothing was changed.")
            if money(body.amount) != left:
                raise conflict(f"The last close left {left:.2f} in the drawer, and the till was opened with "
                               f"{s['opening_float']:.2f}. The amount sent is {body.amount:.2f}. A float is corrected to what "
                               "the last close left only. Nothing was changed.")
            was, before = s["opening_float"], reconcile(d(), session_id)["difference"]
            s.update(opening_float_first_keyed=was, opening_float=left)
            return correction(s, "float", session_id, was, left, body.corrected_by, body.note, before)

    return app
