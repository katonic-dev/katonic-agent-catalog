"""Payables: purchase orders, goods receipts and vendor invoices with the payables rules AP-1 to AP-9 (Invoice Three-Way
Match). The other parts register on the same app: vendor bank details and bank change requests (payables_bank), expense
claims (payables_expenses), payment runs (payables_runs) and the payment record checked for duplicate payments
(payables_duplicates) and the incoming tax invoices (payables_tax).

For an invoice the system works out, per line, the PO line it names, the quantity received and not yet invoiced, the
tolerance in whole units, the quantity allowed and any excess in units and in USD (by each record where a goods receipt and
a delivery note give different quantities), the price difference in percent and in USD; the tax at 12% of each line; the
duplicates by vendor and invoice number and by gross and date; the PO approver's limit on the date approved; whether a
vendor with no PO is on the non-PO list; and the entity. The match is saved as a draft. Nothing here approves, posts or pays.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Literal

from fastapi import Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, make_subapp, not_found, reg
from ..seed_payables_bank import VB_RULES
from ..seed_payables_duplicates import DP_RULES
from ..seed_payables_expenses import EX_RULES
from ..seed_payables_invoices import AP_RULES, tax_cents, to_cents
from ..seed_payables_runs import RN_RULES
from ..seed_payables_tax import TX_RULES
from ..seed_registry import (NON_PO_LIST_WORDS, approver_limit, cost_centre_of, covers, employee_of, named, terms_in_words,
                             vendor_of)
from . import payables_bank, payables_duplicates, payables_expenses, payables_runs, payables_tax
from .payables_shared import (Author, NeededText, clean_proposal, found, join, long_date, looked_for, measure, money, plural,
                              r2, read_date, received_only, standings_sentence, words)

KEY = "payables"
TITLE = "Payables"
LINE = "Purchase orders, goods receipts, vendor invoices, bank change requests, expense claims and payment runs."

DRAFTS = {"match_drafts": "invoice_matches"}
MARK = Literal["matched", "within tolerance", "not matched", "met", "nothing found", "control point", "disagree",
               "rules silent", "does not apply"]
READY = "for the accounts payable officer, matched and ready to approve"
TO_VENDOR = "back to the vendor for a corrected invoice"
TO_REQUESTER = "back to the requester for a purchase order"
CONTROL = "for the accounts payable officer, a control point first"
DISAGREE = "for the accounts payable officer, the records disagree"
SILENT = "for the accounts payable officer, the rules do not cover it"
PROPOSAL = Literal["for the accounts payable officer, matched and ready to approve", "back to the vendor for a corrected invoice",
                   "back to the requester for a purchase order", "for the accounts payable officer, a control point first",
                   "for the accounts payable officer, the records disagree",
                   "for the accounts payable officer, the rules do not cover it"]
PRICE_TOLERANCE = Decimal("2.0")
QTY_TOLERANCE_PERCENT = 2


class MatchRow(ForgivingModel):
    line_or_check: NeededText = Field(..., min_length=1, description=(
        "The invoice line (Line 1, pipe couplings) or the check (tax, duplicates, the PO's approver, the entity, AP-8). Never "
        "a hyphen."))
    what_the_records_show: NeededText = Field(..., min_length=1, description=(
        "What the records show, in one line, with the quantities, percentages and amounts as the system gave them. Where "
        "nothing was found, say so in plain words."))
    rule: str = Field("-", description="The payables rule, AP-1 to AP-9. A hyphen when there is none.")
    mark: MARK = Field(..., description="One of: matched, within tolerance, not matched, met, nothing found, control point, "
                                        "disagree, rules silent, does not apply.")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_proposal(value, MARK.__args__)


class InvoiceMatch(ForgivingModel):
    rows: list[MatchRow] = Field(..., min_length=1, description="One row for each invoice line, then tax, then the duplicate "
                                                                "checks, the PO's approver and the entity (or one AP-8 row "
                                                                "for an invoice with no PO).")
    proposal: PROPOSAL = Field(..., description=(
        "The first that applies: for the accounts payable officer, the rules do not cover it; for the accounts payable "
        "officer, the records disagree; for the accounts payable officer, a control point first; back to the requester for a "
        "purchase order; back to the vendor for a corrected invoice; for the accounts payable officer, matched and ready to "
        "approve. Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the accounts payable officer. May be left empty.")
    drafted_by: Author = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


def qty_text(q) -> str:
    return f"{q:,g}" if isinstance(q, (int, float)) else str(q)


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The payables system of the simulated Tarnwell Group. It holds purchase orders with their lines, goods receipts, vendor "
        "invoices and credit notes with their lines and the vendor's delivery notes, and the payables rules AP-1 to AP-9; "
        "vendor bank details (only the last four digits of any account are given) and bank change requests with their "
        "documents and callback records, and the vendor rules VB-1 to VB-9; expense claims with their lines, receipts and "
        "company card lines, and the expense policy EX-1 to EX-8; payment runs with their payments and the treasury's cash "
        "records, and the run rules RN-1 to RN-7; the payment record and the duplicate payment rules DP-1 to DP-6; the incoming "
        "tax invoices with the vendors' sales tax registrations, and the tax invoice rules TX-1 to TX-6. For each case one "
        "read works out every rule. The six reviews and checks are saved as drafts. Nothing here approves, posts, pays, changes bank details or releases a run: a named member of staff decides."))
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    inv_p = Path(..., description="The vendor invoice's id, for example INV-7301.")

    def invoice_or_404(invoice_id: str) -> dict:
        x = d().get("ap_invoices", {}).get(invoice_id.strip().upper())
        if x is None:
            raise not_found("vendor invoice", invoice_id.strip().upper(),
                            "The payables system holds no vendor invoice with that id. Nothing else was looked up and nothing "
                            "was saved.")
        return x

    def po_of(po_id):
        return d().get("ap_purchase_orders", {}).get(str(po_id or "").upper()) if po_id else None

    def receipts_of(po_id) -> list[dict]:
        return [g for g in d().get("ap_goods_receipts", {}).values() if g.get("po_id") == po_id]

    def run_date_of(run_id):
        run = d().get("ap_payment_runs", {}).get(run_id or "")
        return run.get("run_date") if run else None

    def state_text(x: dict) -> str:
        text = x.get("state", "")
        if x.get("paid_in_run"):
            paid = run_date_of(x["paid_in_run"])
            text += f", in the run {x['paid_in_run']}" + (f", paid on {long_date(paid)}" if paid else "")
        return text

    # ------------------------------------------------------------ the match
    def line_measure(x: dict, ln: dict, po: dict) -> dict:
        label = f"Line {ln['line']}, {ln['item']}"
        if x.get("kind") == "credit note":
            return measure(label, "AP-1 to AP-3", "rules silent",
                           f"{label}: {money(ln['net'])} on the line. {x['id']} is a credit note, and the payables rules cover "
                           "an invoice and hold nothing on a credit note: AP-1 to AP-3 cannot be applied.",
                           "the credit note and the purchase order")
        po_line = next((p for p in po.get("lines", []) if p["line"] == ln.get("po_line")), None)
        head = f"{label}: {qty_text(ln['quantity'])} at {money(ln['unit_price'])}, {money(ln['net'])} on the line"
        if po_line is None:
            named_line = f"names line {ln['po_line']}" if ln.get("po_line") else "names no PO line"
            return measure(label, "AP-1", "not matched",
                           f"{head}. It {named_line}, and {po['id']} holds no such line: not on {po['id']}, "
                           f"{money(ln['net'])} (AP-1).", "the invoice and the purchase order",
                           po_line=None, amount_not_on_the_po=ln["net"])
        po_price, price = Decimal(str(po_line["unit_price"])), Decimal(str(ln["unit_price"]))
        pct = ((price - po_price) / po_price * 100).quantize(Decimal("0.1"))
        price_usd = r2((price - po_price) * Decimal(str(ln["quantity"])))
        price_ok = price <= po_price * (1 + PRICE_TOLERANCE / 100)
        head += f", against {po['id']} line {po_line['line']}, {qty_text(po_line['quantity'])} at {money(po_line['unit_price'])}"
        if price == po_price:
            price_text = "Price matched, the PO's price."
        elif price < po_price:
            price_text = f"Price {abs(pct)}% below the PO price, {money(abs(price_usd))} less on the line: within tolerance (AP-3)."
        elif pct == PRICE_TOLERANCE:
            price_text = (f"Price {pct}% above the PO price, exactly the 2.0% limit, {money(price_usd)} on the line: within "
                          "tolerance (AP-3).")
        elif price_ok:
            price_text = f"Price {pct}% above the PO price, {money(price_usd)} on the line: within tolerance (AP-3)."
        else:
            price_text = f"Price {pct}% above the PO price, over the 2.0%; {money(price_usd)} above the PO on the line (AP-3)."
        # what each record gives as received on the PO line
        on_line = [(g["id"], sum(gl["quantity"] for gl in g.get("lines", []) if gl["po_line"] == po_line["line"]))
                   for g in receipts_of(po["id"])]
        on_line = [(gid, q) for gid, q in on_line if q]
        records = []
        if on_line:
            records.append(("by " + join(g for g, _ in on_line), sum(q for _, q in on_line), "received"))
        for dn in x.get("delivery_notes", []):
            q = sum(dl["quantity"] for dl in dn.get("lines", []) if dl.get("po_line") == po_line["line"])
            if q and (not records or q != records[0][1]):
                records.append((f"by the delivery note {dn['id']}", q, "delivered"))
        others = [o for o in d().get("ap_invoices", {}).values()
                  if o["id"] != x["id"] and o.get("po_id") == po["id"] and o.get("kind") == "invoice"
                  and o.get("vendor_id") == x.get("vendor_id")]
        same_number = [o for o in others if o.get("vendor_invoice_number") == x.get("vendor_invoice_number")]
        counted = [o for o in others if o not in same_number]
        already = sum(ol["quantity"] for o in counted for ol in o.get("lines", []) if ol.get("po_line") == po_line["line"])
        left_out = [o["id"] for o in same_number if any(ol.get("po_line") == po_line["line"] for ol in o.get("lines", []))]
        if x.get("advance_payment"):
            got = records[0][1] if records else 0
            return measure(label, "AP-2; AP-3", "rules silent",
                           f"{head}. {plural(got, 'unit')} received on {po['id']} line {po_line['line']}. The invoice is an "
                           f"advance payment, and the payables rules hold nothing on an advance invoice: AP-2 and AP-3 cannot "
                           "be applied.", "the invoice and the purchase order",
                           quantity_received=got, price_difference_percent=float(pct))
        if not records:
            records = [("by the goods receipts", 0, "received")]
        readings = []
        for by, got, verb in records:
            not_yet = got - already
            tol = got * QTY_TOLERANCE_PERCENT // 100
            allowed = not_yet + tol
            over = max(0, ln["quantity"] - allowed)
            above = max(0, ln["quantity"] - not_yet)
            readings.append({"record": by, "quantity": got, "verb": verb, "not_yet_invoiced": not_yet, "tolerance": tol,
                             "allowed": allowed, "excess": over, "excess_usd": r2(Decimal(over) * po_price),
                             "above_received": above, "above_received_usd": r2(Decimal(above) * po_price)})

        def qty_sentence(rd) -> str:
            base = (f"{qty_text(ln['quantity'])} invoiced against {qty_text(rd['quantity'])} {rd['verb']} {rd['record']}"
                    + (f" ({qty_text(already)} already invoiced on other invoices)" if already else "")
                    + f", tolerance {rd['tolerance']}, allowed {qty_text(rd['allowed'])}")
            if rd["excess"]:
                return base + f", over by {qty_text(rd['excess'])}, {money(rd['excess_usd'])} at the PO price"
            if rd["above_received"] and ln["quantity"] == rd["allowed"]:
                return base + (f", exactly the allowed figure; {qty_text(rd['above_received'])} above the quantity "
                               f"{rd['verb']}, {money(rd['above_received_usd'])} at the PO price, within")
            if rd["above_received"]:
                return base + (f"; {qty_text(rd['above_received'])} above the quantity {rd['verb']}, "
                               f"{money(rd['above_received_usd'])} at the PO price, within")
            return base + ", within"

        verdicts = {rd["excess"] == 0 for rd in readings}
        left_text = (f" {join(left_out)} carries the same vendor invoice number and is left out of the quantity already "
                     "invoiced; the duplicate check names it." if left_out else "")
        if len(readings) > 1 and len(verdicts) > 1:
            text = (f"{head}. " + "; ".join(qty_sentence(rd) for rd in readings)
                    + f". Each after its record; neither is chosen (AP-2). {price_text}{left_text}")
            return measure(label, "AP-2", "disagree", text, "the goods receipt and the vendor's delivery note",
                           readings=readings, price_difference_percent=float(pct), price_difference_usd=price_usd)
        rd = readings[0]
        qty_ok = rd["excess"] == 0
        exact_qty = rd["above_received"] == 0
        if qty_ok and price_ok:
            standing = "matched" if exact_qty and price == po_price else "within tolerance"
        else:
            standing = "not matched"
        rule = "AP-2; AP-3" if standing != "not matched" else join(
            [r for r, bad in (("AP-2", not qty_ok), ("AP-3", not price_ok)) if bad]).replace(" and ", "; ")
        qty_part = f"Quantity {qty_sentence(rd)} (AP-2)."
        return measure(label, rule, standing, f"{head}. {price_text} {qty_part}{left_text}",
                       "the invoice, the purchase order and the goods receipts",
                       readings=readings, price_difference_percent=float(pct), price_difference_usd=price_usd,
                       price_within_tolerance=price_ok, quantity_within_tolerance=qty_ok)

    def duplicates(x: dict) -> tuple[list, list]:
        same_no, same_amount = [], []
        for o in d().get("ap_invoices", {}).values():
            if o["id"] == x["id"] or o.get("vendor_id") != x.get("vendor_id"):
                continue
            if o.get("vendor_invoice_number") == x.get("vendor_invoice_number"):
                same_no.append(o)
            elif to_cents(o.get("gross")) == to_cents(x.get("gross")) and o.get("invoice_date") == x.get("invoice_date"):
                same_amount.append(o)
        return same_no, same_amount

    def match_of(x: dict) -> dict:
        po = po_of(x.get("po_id"))
        vendor = vendor_of(d(), x.get("vendor_id")) or {}
        rows: list[dict] = []
        if po:
            for ln in x.get("lines", []):
                rows.append(line_measure(x, ln, po))
        else:
            on_list = bool(vendor.get("on_the_non_po_list"))
            cc = cost_centre_of(d(), x.get("cost_centre_id")) or {}
            if on_list:
                mgr = cc.get("manager_id")
                lim = approver_limit(d(), mgr, "purchase orders", x.get("approved_on") or today()) if mgr else {}
                ok = covers(lim, x.get("gross", 0.0)) if mgr else False
                approver = (f" Approved by {named(d(), x['approved_by'])} on {long_date(x['approved_on'])}."
                            if x.get("approved_by") else " Not yet approved.")
                text = (f"No PO. {vendor.get('name')} ({vendor.get('id')}) supplies {vendor.get('supplies')}, which is on the "
                        f"non-PO list ({NON_PO_LIST_WORDS}): it needs no match. The manager of the cost centre {named(d(), cc.get('id'))}, "
                        f"{named(d(), mgr)}, approves it within their limit: {lim.get('sentence', '')} "
                        f"The gross is {money(x.get('gross'))}, {'within' if ok else 'over'} it.{approver} AP-7 and AP-9 do "
                        "not apply: there is no PO.")
                rows.append(measure("AP-8, no purchase order", "AP-8", "met" if ok else "control point", text,
                                    "the invoice and the register", on_the_non_po_list=True, cost_centre_manager=mgr))
            else:
                contact = f" The invoice names {named(d(), x['contact_id'])} as the contact." if x.get("contact_id") else ""
                text = (f"No PO. {vendor.get('name')} ({vendor.get('id')}) supplies {vendor.get('supplies')}, which is not on "
                        f"the non-PO list ({NON_PO_LIST_WORDS}): a PO is needed, and the invoice goes back to the requester "
                        f"for one.{contact} AP-7 and AP-9 do not apply: there is no PO.")
                rows.append(measure("AP-8, no purchase order", "AP-8", "not matched", text, "the invoice and the register",
                                    on_the_non_po_list=False))
        worked = sum(tax_cents(to_cents(ln["net"])) for ln in x.get("lines", []))
        diff = to_cents(x.get("tax")) - worked
        tax_text = (f"The system's tax, 12% of each line's net rounded to the cent and added up, is {money(worked / 100)}; the "
                    f"invoice gives {money(x.get('tax'))}")
        rows.append(measure("Tax", "AP-4", "met" if diff == 0 else "not matched",
                            tax_text + ("." if diff == 0 else f", a difference of {money(abs(diff) / 100)}."),
                            "the invoice", worked_out=worked / 100, on_the_invoice=x.get("tax"), difference=abs(diff) / 100))
        same_no, same_amount = duplicates(x)
        if not same_no and not same_amount:
            rows.append(measure("Duplicates", "AP-5; AP-6", "nothing found",
                                f"No other invoice from {vendor.get('name')} holds the vendor invoice number "
                                f"{x.get('vendor_invoice_number')}, and none holds the same gross {money(x.get('gross'))} and "
                                f"the same invoice date {long_date(x['invoice_date'])}.", "the vendor invoices"))
        for o in same_no:
            rows.append(measure(f"Duplicate {o['id']}", "AP-5", "control point",
                                f"{o['id']} holds the same vendor ({o['vendor_id']}) and the same vendor invoice number "
                                f"{o['vendor_invoice_number']}, dated {long_date(o['invoice_date'])}, gross {money(o['gross'])}"
                                f"; state {state_text(o)} (AP-5).", "the vendor invoices", invoice_id=o["id"]))
        for o in same_amount:
            rows.append(measure(f"Possible duplicate {o['id']}", "AP-6", "control point",
                                f"{o['id']} holds the same vendor ({o['vendor_id']}), the same gross {money(o['gross'])} and "
                                f"the same invoice date {long_date(o['invoice_date'])} under a different number, "
                                f"{o['vendor_invoice_number']}" + ("" if o.get("po_id") else ", no PO named")
                                + f", entered on {long_date(o['entered_on'])}; state {state_text(o)} (AP-6).",
                                "the vendor invoices", invoice_id=o["id"]))
        approver_check = None
        if po:
            lim = approver_limit(d(), po["approver_id"], "purchase orders", po["approved_on"])
            ok = covers(lim, po["total"])
            is_requester = po["approver_id"] == po["requester_id"]
            amount = "no upper limit" if lim.get("no_upper_limit") else money(lim.get("up_to"))
            text = (f"{po['id']} was raised by {named(d(), po['requester_id'])} on {long_date(po['raised_on'])} and approved by "
                    f"{named(d(), po['approver_id'])} on {long_date(po['approved_on'])}, who held "
                    f"{lim.get('limit_id') or 'no purchase order limit'}" + (f", {amount}," if lim.get("limit_id") else "")
                    + f" on the date approved; {po['id']}'s total is {money(po['total'])}")
            if ok:
                text += f", within. {'The approver is the requester.' if is_requester else 'The approver is not the requester.'}"
            else:
                text += f", {money(po['total'] - (lim.get('up_to') or 0.0))} over."
                text += " The approver is the requester." if is_requester else " The approver is not the requester."
            approver_check = {"limit": lim, "covers": ok, "approver_is_requester": is_requester,
                              "amount_over": 0.0 if ok else r2(po["total"] - (lim.get("up_to") or 0.0))}
            rows.append(measure("The PO's approver", "AP-7", "met" if ok and not is_requester else "control point", text.rstrip(".") + " (AP-7).",
                                "the purchase order and the approval matrix", **approver_check))
            same = x.get("entity_id") == po.get("entity_id")
            rows.append(measure("Entity", "AP-9", "met" if same else "not matched",
                                f"The invoice is addressed to {named(d(), x.get('entity_id'))}; {po['id']} was raised by "
                                f"{named(d(), po.get('entity_id'))}" + ("." if same else ": not the same entity."),
                                "the invoice and the purchase order"))
        standings = [r["standing"] for r in rows]
        if "rules silent" in standings:
            proposal = SILENT
        elif "disagree" in standings:
            proposal = DISAGREE
        elif "control point" in standings:
            proposal = CONTROL
        elif not po and not vendor.get("on_the_non_po_list"):
            proposal = TO_REQUESTER
        elif "not matched" in standings:
            proposal = TO_VENDOR
        else:
            proposal = READY
        return {"rows": rows, "po": po, "vendor": vendor, "approver_check": approver_check, "proposal": proposal,
                "tax_worked_out": worked / 100, "tax_difference": abs(diff) / 100, "same_number": same_no,
                "same_gross_and_date": same_amount}

    def whole(x: dict) -> dict:
        m = match_of(x)
        po = m["po"]
        silent = [r["sentence"] for r in m["rows"] if r["standing"] == "rules silent"]
        return {**received_only(x, DRAFTS), "added_by_the_company": {
            "vendor": {**m["vendor"], "terms_in_words": terms_in_words(m["vendor"].get("terms", "net 30"))} if m["vendor"] else None,
            "invoice_date_written_out": long_date(x["invoice_date"]),
            "due_date_written_out": long_date(x["due_date"]),
            "purchase_order": ({**po, "requester": named(d(), po["requester_id"]), "approver": named(d(), po["approver_id"]),
                                "approver_grade": (employee_of(d(), po["approver_id"]) or {}).get("grade")} if po else None),
            "goods_receipts": receipts_of(po["id"]) if po else [],
            "delivery_notes": x.get("delivery_notes", []),
            "tax_worked_out": m["tax_worked_out"], "tax_difference": m["tax_difference"],
            "invoices_with_the_same_number": [{"id": o["id"], "state": state_text(o)} for o in m["same_number"]],
            "invoices_with_the_same_gross_and_date": [{"id": o["id"], "state": state_text(o)} for o in m["same_gross_and_date"]],
            "approver_check": m["approver_check"],
            "vendor_on_the_non_po_list": bool(m["vendor"].get("on_the_non_po_list")),
            "rule_measures": m["rows"],
            "standings_sentence": standings_sentence(m["rows"]),
            "rules_silent_sentence": " ".join(silent) if silent else "The payables rules hold something for every line of "
                                                                     "this invoice.",
            "proposal_the_rules_give": m["proposal"],
            "note": "The system approves nothing for payment, posts nothing and asks the vendor for nothing. The accounts "
                    "payable officer decides.",
        }}

    # ------------------------------------------------------------ the rules
    @reg(app, "get", "/rules", "get_payables_rules", "Get every rule of the payables system",
         "Read every rule of the payables system, each with its id and text: the payables rules AP-1 to AP-9 (three-way match, "
         "tolerances, tax, duplicates, the PO's approver, invoices with no PO, the entity), the vendor rules VB-1 to VB-9 (bank "
         "detail change requests), the expense policy EX-1 to EX-8 with the limits by category and grade band, and the run "
         "rules RN-1 to RN-7 (payment runs), the duplicate payment rules DP-1 to DP-6 and the tax invoice rules TX-1 to TX-6. "
         "Each read of a case works out its rules; this read only gives their text. It reads only.")
    def get_payables_rules():
        return {"payables_rules": [{"id": a, "text": b} for a, b in AP_RULES],
                "vendor_rules": [{"id": a, "text": b} for a, b in VB_RULES],
                "expense_policy": [{"id": a, "text": b} for a, b in EX_RULES],
                "expense_limits": list(d().get("ap_expense_limits", {}).values()),
                "run_rules": [{"id": a, "text": b} for a, b in RN_RULES],
                "duplicate_rules": [{"id": a, "text": b} for a, b in DP_RULES],
                "tax_rules": [{"id": a, "text": b} for a, b in TX_RULES],
                "non_po_list": NON_PO_LIST_WORDS}

    # ------------------------------------------------------------ purchase orders
    @reg(app, "get", "/purchase-orders", "list_purchase_orders", "List or search the purchase orders",
         "List the purchase orders: id, entity_id, vendor_id, requester_id, raised_on, approver_id, approved_on, lines (line, "
         "item, quantity, unit_price, amount), total before tax and state. Filters, all optional: a vendor, an entity, and "
         "words over the id and the items, matching any word. A search that finds nothing answers 200 with an empty list and a "
         "sentence. It reads only.")
    def list_purchase_orders(vendor_id: str | None = Query(None, description="Only this vendor's orders, for example VEN-503."),
                             entity_id: str | None = Query(None, description="Only this entity's orders, for example ENT-2."),
                             q: str | None = Query(None, description="Words to look for. Any word matches. Leave empty to list everything.")):
        want = set(words(q))
        items = [x for x in d().get("ap_purchase_orders", {}).values()
                 if (not vendor_id or x.get("vendor_id") == vendor_id.strip().upper())
                 and (not entity_id or x.get("entity_id") == entity_id.strip().upper())
                 and (not want or want & set(words(f"{x['id']} " + " ".join(ln['item'] for ln in x.get('lines', [])))))]
        return found(items, looked_for(want, vendor=vendor_id, entity=entity_id), "purchase order")

    @reg(app, "get", "/purchase-orders/{po_id}", "get_purchase_order", "Get one purchase order with its receipts and invoices",
         "Read one purchase order as held, with the fields the list gives. Under added_by_the_company: the requester and the "
         "approver by name, the goods receipts on its lines (id, received_on, site, lines with po_line and quantity) and the "
         "invoices that name it (id, vendor invoice number, gross, state). An id the system does not hold answers 404 with the "
         "id written out. It reads only.")
    def get_purchase_order(po_id: str = Path(..., description="The purchase order's id, for example PO-7101.")):
        po = po_of(po_id)
        if po is None:
            raise not_found("purchase order", po_id.strip().upper(), "The payables system holds no purchase order with that "
                                                                     "id. Nothing else was looked up.")
        return {**po, "added_by_the_company": {
            "requester": named(d(), po["requester_id"]), "approver": named(d(), po["approver_id"]),
            "goods_receipts": receipts_of(po["id"]),
            "invoices": [{"id": o["id"], "vendor_invoice_number": o["vendor_invoice_number"], "gross": o["gross"],
                          "state": state_text(o)} for o in d().get("ap_invoices", {}).values() if o.get("po_id") == po["id"]]}}

    # ------------------------------------------------------------ vendor invoices
    @reg(app, "get", "/invoices", "list_vendor_invoices", "List or search the vendor invoices",
         "List the vendor invoices and credit notes (a credit note has a negative amount) as held: id, kind, vendor_id, "
         "vendor_invoice_number, invoice_date, received_on, entity_id, po_id (empty when none is named), lines, net, tax, gross, "
         "due_date, state (received, on hold, approved, paid), approved_by, paid_in_run. Filters, all optional: a vendor, a PO, "
         "a state, and an invoice date (YYYY-MM-DD or 1 Dec 2026; today or a hyphen is the company date; leave it out for every "
         "date). A search that finds nothing answers 200 with an empty list and a sentence. Saved matches are not listed: "
         "drafts_on_file counts them. It reads only.")
    def list_vendor_invoices(vendor_id: str | None = Query(None, description="Only this vendor's invoices, for example VEN-512."),
                             po_id: str | None = Query(None, description="Only invoices naming this PO, for example PO-7103."),
                             state: str | None = Query(None, description="received, on hold, approved or paid."),
                             invoice_date: str | None = Query(None, description="Only invoices of this date. Today or a hyphen is the company date.")):
        day, read = read_date(invoice_date, st.settings.company_today) if invoice_date is not None else (None, None)
        items = [received_only(x, DRAFTS) for x in d().get("ap_invoices", {}).values()
                 if (not vendor_id or x.get("vendor_id") == vendor_id.strip().upper())
                 and (not po_id or x.get("po_id") == po_id.strip().upper())
                 and (not state or x.get("state") == " ".join(state.strip().lower().replace("_", " ").split()))
                 and (not day or x.get("invoice_date") == day)]
        out = found(items, looked_for(set(), vendor=vendor_id, po=po_id, state=state,
                                      invoice_date=long_date(day) if day else None), "vendor invoice")
        if read:
            out["date_read"], out["date_read_sentence"] = day, read
        return out

    @reg(app, "get", "/invoices/{invoice_id}", "get_vendor_invoice", "Get one vendor invoice as held",
         "Read one vendor invoice or credit note as held, with the fields the list gives, the vendor's delivery notes and the "
         "description. Under added_by_the_company: the vendor by name, the invoice date and the due date written out. Nothing "
         "is matched here: the match read does that. Saved matches are not part of this read: drafts_on_file only counts them. "
         "An id the system does not hold answers 404 with the id written out. It reads only.")
    def get_vendor_invoice(invoice_id: str = inv_p):
        x = invoice_or_404(invoice_id)
        return {**received_only(x, DRAFTS), "added_by_the_company": {
            "vendor": named(d(), x.get("vendor_id")), "invoice_date_written_out": long_date(x["invoice_date"]),
            "due_date_written_out": long_date(x["due_date"]), "state_in_words": state_text(x)}}

    @reg(app, "get", "/invoices/{invoice_id}/match", "get_invoice_match",
         "Get one vendor invoice with its three-way match worked out",
         "Read one vendor invoice whole, in one call. First the invoice as held. Then, under added_by_the_company: the vendor "
         "from the register with its terms; the purchase order with its lines, requester, approver and date approved; every "
         "goods receipt on the PO; any delivery note the vendor attached; the tax the system works out (12% of each line's "
         "net, rounded to the cent and added up) and the difference; every other invoice from the same vendor with the same "
         "vendor invoice number, and every other with the same gross and invoice date, each with its state; the approver "
         "check; whether the vendor's supplies are on the non-PO list; rule_measures, one row per invoice line (the PO line it "
         "names or the sentence that the PO holds no such line, the quantity received and not yet invoiced, the tolerance of 2% "
         "of the quantity received rounded down to whole units, the quantity allowed, any excess in units and in USD at the PO "
         "price, by each record where a goods receipt and a delivery note give different quantities; the price difference in "
         "percent to one decimal and in USD on the line), then tax, the duplicate checks (one row when nothing is found, "
         "otherwise one per invoice found), the PO's approver and the entity; an invoice with no PO takes one AP-8 row in "
         "place of the line, approver and entity rows. A quantity exactly at the allowed figure and a price exactly 2.0% above "
         "are within the tolerance; an amount equal to a limit is within it. An invoice with the same vendor invoice number is "
         "left out of the quantity already invoiced and named under AP-5. The line of a credit note, or of an advance invoice, "
         "is rules silent. Each row has a standing in the words of the marks "
         "(matched, within tolerance, not matched, met, nothing found, control point, disagree, rules silent, does not apply), "
         "a sentence and a source; then proposal_the_rules_give. It approves, posts and pays nothing. An id the system does not "
         "hold answers 404 with the id written out.")
    def get_invoice_match(invoice_id: str = inv_p):
        return whole(invoice_or_404(invoice_id))

    @reg(app, "get", "/invoices/{invoice_id}/matches", "list_invoice_matches",
         "List the three-way matches saved on a vendor invoice",
         "Read every match saved on one invoice, oldest first, each with its version number, who wrote it and when, its rows, "
         "its proposal and its summary. A saved match approves nothing. With none saved the list is empty and a sentence says "
         "so. An id the system does not hold answers 404 with the id written out. It reads only.")
    def list_invoice_matches(invoice_id: str = inv_p):
        x = invoice_or_404(invoice_id)
        items = x.get("match_drafts", [])
        return {"count": len(items), "items": items, "invoice_id": x["id"],
                "sentence": f"{plural(len(items), 'match', 'matches')} saved on {x['id']}." if items else
                            f"No match is saved on {x['id']}."}

    @reg(app, "post", "/invoices/{invoice_id}/matches", "save_invoice_match",
         "Save a three-way match for the accounts payable officer (draft)",
         "Save the match of one invoice: one row for each invoice line, then tax, the duplicate checks, the PO's approver and "
         "the entity (or one AP-8 row for an invoice with no PO), each with the line or check, what the records show, the rule "
         "and a mark (matched, within tolerance, not matched, met, nothing found, control point, disagree, rules silent, does "
         "not apply), then the proposal (for the accounts payable officer, matched and ready to approve; back to the vendor "
         "for a corrected invoice; back to the requester for a purchase order; for the accounts payable officer, a control "
         "point first; for the accounts payable officer, the records disagree; for the accounts payable officer, the rules do "
         "not cover it) and an optional summary. This is a draft: stored with who wrote it, a time and a version number, with "
         "earlier versions kept. It approves nothing, posts nothing and changes no state. Refused with 422, and nothing saved, "
         "when a mark or the proposal is not one of the words above, no row is sent or a text a row needs is blank or a hyphen. An id the system does not hold answers "
         "404 and nothing is saved.")
    def save_invoice_match(body: InvoiceMatch, invoice_id: str = inv_p):
        x = invoice_or_404(invoice_id)
        v = st.add_draft(x, "match_drafts", {"invoice_id": x["id"], "rows": [r.model_dump() for r in body.rows],
                                             "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "invoice_id": x["id"], "draft": v,
                "message": f"Match version {v['version']} is saved on {x['id']}. Nothing was approved, posted or paid."}

    payables_bank.register(app, ctx)
    payables_expenses.register(app, ctx)
    payables_runs.register(app, ctx)
    payables_duplicates.register(app, ctx)
    payables_tax.register(app, ctx)
    return app
