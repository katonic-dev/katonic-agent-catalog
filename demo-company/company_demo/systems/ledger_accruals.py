"""Ledger, part 6: the month-end accrual worksheets and the accrual rules AC-1 to AC-6 (Accrual Review), registered on the
ledger app.

For a month the system works out, per open purchase order line, the quantity received by the month's last day from the
goods receipts or signed service confirmations dated on or before it (one dated after it is left out and named), the
quantity invoiced by then, the accrual (received, never more than ordered, less invoiced, at the order's price), a line the
requester recorded as received with no support and its value at the order's price, a quantity received over the order, and
a line whose order holds no price, which cannot be valued. Then the accruals added up, by entity. The review is saved as a
draft. Nothing here books an accrual or posts a journal.
"""

from __future__ import annotations

from typing import Annotated, Literal

from fastapi import HTTPException, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, reg
from ..seed_ledger_accruals import AC_RULES
from ..seed_ledger_intercompany import month_back
from ..seed_registry import named
from .ledger_shared import (Author, NeededText, amt, c, clean_proposal, long_date, measure, money_c, month_label, once, plural,
                            read_month)

MARK = Literal["to accrue", "nothing to accrue", "no support", "over the order", "cannot tell", "worked out"]
READY = "for the management accountant, ready to book"
NO_SUPPORT = "for the management accountant, lines with no support first"
OVER = "for the management accountant, receipts over the order first"
CANNOT_TELL = "for the management accountant, lines that cannot be told first"
PROPOSAL = Literal["for the management accountant, ready to book",
                   "for the management accountant, lines with no support first",
                   "for the management accountant, receipts over the order first",
                   "for the management accountant, lines that cannot be told first"]
DRAFTS = "review_drafts"


class AccrualRow(ForgivingModel):
    order_line: NeededText = Field(..., min_length=1, description=(
        "The worksheet line with its order and item (ACL-6101, PO-7801 line 1, steel bar lengths), or for the last row "
        "'Accruals to book'. Never a hyphen."))
    what_the_records_show: NeededText = Field(..., min_length=1, description=(
        "What the records show, in one line, with the quantities, dates and amounts as the system gave them."))
    rule: str = Field("-", description="The accrual rules, AC-1 to AC-6, separated by semicolons. A hyphen when there is none.")
    mark: MARK = Field(..., description="One of: to accrue, nothing to accrue, no support, over the order, cannot tell, "
                                        "worked out.")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_proposal(value, MARK.__args__)


class AccrualReview(ForgivingModel):
    rows: Annotated[list[AccrualRow], once("order_line", r"ACL-[0-9]+")] = Field(..., min_length=1, description="One row per worksheet line in its order; the last row "
                                                                  "is the accruals to book.")
    proposal: PROPOSAL = Field(..., description=(
        "The first that applies: for the management accountant, lines that cannot be told first; lines with no support "
        "first; receipts over the order first; ready to book (each after 'for the management accountant, '). Send the "
        "words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the management accountant. May be left empty.")
    drafted_by: Author = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


def _qty(n) -> str:
    return f"{n:,}"


def line_measure(d: dict, w: dict, ln: dict) -> dict:
    end = w["month_end"]
    end_text = long_date(end)
    label = f"{ln['id']}, {ln['po_id']} line {ln['po_line']}, {ln['item']}"
    price = ln.get("unit_price")
    price_text = money_c(c(price)) if price is not None else "no price"
    head = (f"{ln['po_id']} line {ln['po_line']}, {_qty(ln['quantity_ordered'])} {ln['item']} at {price_text} from "
            f"{named(d, ln['vendor_id'])} for {named(d, ln['entity_id'])}")
    kept = [g for g in ln["goods_receipts"] if g["received_on"] <= end]
    later = [g for g in ln["goods_receipts"] if g["received_on"] > end]
    signed = [s for s in ln["service_confirmations"] if s["confirmed_on"] <= end and s.get("signed_by")]
    unsigned = [s for s in ln["service_confirmations"] if s["confirmed_on"] <= end and not s.get("signed_by")]
    s_later = [s for s in ln["service_confirmations"] if s["confirmed_on"] > end]
    invoiced = ln["quantity_invoiced_by_the_month_end"]
    if ln["kind"] == "services":
        received = ln["quantity_ordered"] if signed else 0
        support = "; ".join(f"delivered by the service confirmation {s['id']}, signed by {named(d, s['signed_by'])} on "
                            f"{long_date(s['confirmed_on'])}" for s in signed)
    else:
        received = sum(g["quantity"] for g in kept)
        support = "; ".join(f"{_qty(g['quantity'])} received by {g['id']} on {long_date(g['received_on'])}" for g in kept)
    parts = [f"{_qty(ln['quantity_ordered'])} ordered"]
    if support:
        parts.append(support)
    parts.append(f"{_qty(invoiced)} invoiced by {end_text}")
    text = f"{head}: " + "; ".join(parts) + "."
    for g in later:
        text += (f" {g['id']} received {_qty(g['quantity'])} on {long_date(g['received_on'])}, after the month's end, and "
                 f"counts for {month_label(g['received_on'][:7])} (AC-3).")
    for s in s_later:
        text += (f" The service confirmation {s['id']} is dated {long_date(s['confirmed_on'])}, after the month's end, and "
                 f"counts for {month_label(s['confirmed_on'][:7])} (AC-3).")
    facts = {"line_id": ln["id"], "entity_id": ln["entity_id"], "quantity_received": received, "quantity_invoiced": invoiced}
    if received == 0:
        if ln["requester_recorded_as_received"]:
            value = c(price) * (ln["quantity_ordered"] - invoiced) if price is not None else None
            why = ("the service confirmation " + ", ".join(s["id"] for s in unsigned) + " is not signed"
                   if unsigned else "no goods receipt or signed service confirmation dated on or before " + end_text
                   + " is held")
            value_text = f"; {money_c(value)} at the order's price" if value is not None else ""
            text += (f" {named(d, ln['requester_id'])}, the requester, recorded it as received by {end_text}, and {why}. "
                     f"No support: not accrued{value_text} (AC-2).")
            return measure(label, "AC-2", "no support", text, "the accrual worksheet", **facts,
                           value_at_the_order_price=amt(value) if value is not None else None)
        text += f" Nothing received by {end_text}: nothing to accrue (AC-1)."
        return measure(label, "AC-1; AC-3" if later or s_later else "AC-1", "nothing to accrue", text,
                       "the accrual worksheet", **facts, accrual=0.0)
    if price is None:
        text += (f" The order holds no price, and AC-1 prices an accrual at the order's price: the accrual cannot be "
                 "told.")
        return measure(label, "AC-1", "cannot tell", text, "the accrual worksheet", **facts, accrual=None)
    counted = min(received, ln["quantity_ordered"])
    over = received - counted
    qty = counted - invoiced
    if qty <= 0:
        text += " Invoiced in full: nothing to accrue (AC-5)."
        return measure(label, "AC-5", "nothing to accrue", text, "the accrual worksheet", **facts, accrual=0.0)
    accrual = c(price) * qty
    text += f" Accrue {_qty(qty)} at {money_c(c(price))}, {money_c(accrual)}"
    if over:
        text += (f"; {_qty(over)} received over the order {'are' if over != 1 else 'is'} not accrued and "
                 f"{'are' if over != 1 else 'is'} named for the buyer (AC-1; AC-4).")
        return measure(label, "AC-1; AC-4", "over the order", text, "the accrual worksheet", **facts, accrual=amt(accrual),
                       quantity_over_the_order=over)
    text += " (AC-1; AC-2)."
    return measure(label, "AC-1; AC-2", "to accrue", text, "the accrual worksheet", **facts, accrual=amt(accrual))


def review_of(d: dict, w: dict) -> dict:
    rows = [line_measure(d, w, ln) for ln in w["lines"]]
    booked = [r for r in rows if r["facts"].get("accrual")]
    by_entity: dict = {}
    for r in booked:
        by_entity[r["facts"]["entity_id"]] = by_entity.get(r["facts"]["entity_id"], 0) + c(r["facts"]["accrual"])
    total = sum(by_entity.values())
    text = f"{plural(len(booked), 'line')} to accrue, {money_c(total)}"
    if by_entity:
        text += ": " + "; ".join(f"{named(d, e)} {money_c(v)}" for e, v in sorted(by_entity.items()))
    text += "."
    unsupported = [r for r in rows if r["standing"] == "no support"]
    if unsupported:
        value = sum(c(r["facts"]["value_at_the_order_price"] or 0) for r in unsupported)
        text += f" {plural(len(unsupported), 'line')} with no support, {money_c(value)} at the order's price, not accrued."
    untold = [r for r in rows if r["standing"] == "cannot tell"]
    if untold:
        text += f" {plural(len(untold), 'line')} that cannot be told, not in the total."
    rows.append(measure("Accruals to book", "AC-1; AC-6", "worked out", text, "worked out", total=amt(total),
                        by_entity={e: amt(v) for e, v in sorted(by_entity.items())}))
    marks = [r["standing"] for r in rows]
    if "cannot tell" in marks:
        proposal = CANNOT_TELL
    elif "no support" in marks:
        proposal = NO_SUPPORT
    elif "over the order" in marks:
        proposal = OVER
    else:
        proposal = READY
    return {"rows": rows, "proposal": proposal, "total": total}


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def worksheet_or_404(month) -> tuple[dict, str]:
        if str(month or "").strip().lower() in ("", "today", "-"):
            period = month_back(st.settings.company_today, 1)
            read = f"Read the last month ended, {month_label(period)}, from {str(month or '').strip() or 'an empty value'!r}."
        else:
            raw = str(month).strip()
            raw = raw[4:] if raw.upper().startswith("ACW-") else raw
            period, read = read_month(raw, st.settings.company_today)
        w = d().get("gl_accrual_worksheets", {}).get(f"ACW-{period}")
        if w is None:
            raise HTTPException(404, f"No accrual worksheet is held for {month_label(period)}. {read} Nothing else was "
                                     "looked up and nothing was saved.")
        return w, read

    month_q = Query(None, description="The month, October 2026 or 2026-10. Empty, today or a hyphen is the last month ended.")

    @reg(app, "get", "/accruals/review", "get_accrual_review",
         "Get a month's open purchase order lines with every accrual rule worked out",
         "Read one month's accrual worksheet ACW-<period> whole, in one call: each purchase order line still open at the "
         "month's last day, with its order and line, vendor, entity, item, goods or services, the quantity ordered and the "
         "order's price, the requester and whether the requester recorded it as received by the month's end, the goods "
         "receipts and service confirmations held on it with their dates, and the quantity invoiced by the month's end. "
         "Then under added_by_the_company: the month and its last day written out, a head sentence, and rule_measures, one "
         "row per line in the worksheet's order (the quantity received by the month's last day from receipts dated on or "
         "before it and confirmations signed and dated on or before it; a receipt dated after it named and left out; the "
         "accrual, received but never more than ordered, less invoiced, at the order's price; no support for a line the "
         "requester recorded as received with neither, with its value at the order's price; over the order for a quantity "
         "received above the order; cannot tell for a line whose order holds no price; nothing to accrue for a line "
         "invoiced in full or with nothing received), then the accruals to book added up, by entity. Each row has a "
         "standing in the words of the marks (to accrue, nothing to accrue, no support, over the order, cannot tell, "
         "worked out), a rule, a sentence and a source; then proposal_the_rules_give. The month is October 2026 or "
         "2026-10; empty, today or a hyphen is the last month ended. A month with no worksheet answers 404 with the month "
         "written out. It books nothing.")
    def get_accrual_review(month: str | None = month_q):
        w, read = worksheet_or_404(month)
        r = review_of(d(), w)
        return {**{k: v for k, v in w.items() if k != DRAFTS}, "date_read_sentence": read,
                "drafts_on_file": {"accrual_reviews": len(w.get(DRAFTS, []))},
                "added_by_the_company": {
                    "month_written_out": month_label(w["period"]), "month_end_written_out": long_date(w["month_end"]),
                    "head_sentence": f"The accrual worksheet {w['id']} for {month_label(w['period'])}, at "
                                     f"{long_date(w['month_end'])}: {plural(len(w['lines']), 'open purchase order line')}.",
                    "rule_measures": r["rows"], "proposal_the_rules_give": r["proposal"],
                    "note": "The system books no accrual and posts no journal. The management accountant books the "
                            "accruals and settles the lines with no support with the requester."}}

    @reg(app, "get", "/accruals/reviews", "list_accrual_reviews", "List the accrual reviews saved for a month",
         "Read every accrual review saved on one month's worksheet, oldest first, each with its version number, who wrote "
         "it and when, its rows, its proposal and its summary. A saved review books nothing. With none saved the list is "
         "empty and a sentence says so. A month with no worksheet answers 404.")
    def list_accrual_reviews(month: str | None = month_q):
        w, _ = worksheet_or_404(month)
        items = w.get(DRAFTS, [])
        return {"count": len(items), "items": items, "worksheet_id": w["id"],
                "sentence": f"{plural(len(items), 'review')} saved on {w['id']}." if items else f"No review is saved on {w['id']}."}

    @reg(app, "post", "/accruals/reviews", "save_accrual_review",
         "Save an accrual review for the management accountant (draft)",
         "Save the review of one month's accrual worksheet: one row per worksheet line, then the accruals to book, each "
         "with the order line, what the records show, the rule and a mark (to accrue, nothing to accrue, no support, over "
         "the order, cannot tell, worked out), then the proposal (for the management accountant, ready to book; lines with "
         "no support first; receipts over the order first; lines that cannot be told first) and an optional summary. This "
         "is a draft, kept on the worksheet with who wrote it, a time and a version number, earlier versions kept. It "
         "books nothing and posts nothing. Refused with 422, and nothing saved, when a mark or the proposal is not one of "
         "the words above, no row is "
         "sent, two rows are about the same thing, or a needed text is blank; 404 for a month with no worksheet.")
    def save_accrual_review(body: AccrualReview, month: str | None = month_q):
        w, _ = worksheet_or_404(month)
        v = st.add_draft(w, DRAFTS, {"worksheet_id": w["id"], "rows": [r.model_dump() for r in body.rows],
                                     "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "worksheet_id": w["id"], "draft": v,
                "message": f"Accrual review version {v['version']} is saved on {w['id']}. No accrual was booked."}


__all__ = ["register", "review_of", "AC_RULES"]
