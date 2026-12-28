"""Payables, part 6: the incoming tax invoices, the vendors' sales tax registrations and the tax invoice rules TX-1 to
TX-6 (Tax Invoice Check), registered on the payables app.

For a tax invoice the system works out, per line, the tax the vendor's registration gives (12% of the net rounded to the
cent on a standard-rated line from a registered vendor, 0% on a zero-rated line, none from a vendor not registered)
against the tax charged, and the tax of the lines added up against the invoice's tax. With no registration on file the
tax cannot be told. The check is saved as a draft. Nothing here pays, rejects or writes to the vendor.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

from fastapi import Path
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, not_found, reg
from ..seed_payables_tax import TX_RULES
from ..seed_registry import named
from .payables_shared import Author, NeededText, clean_proposal, long_date, money, plural

MARK = Literal["correct", "missing tax", "wrong tax", "cannot tell", "worked out"]
RIGHT = "for the accounts payable officer, the tax is right"
BACK = "back to the vendor for a corrected tax invoice"
CANNOT_TELL = "for the accounts payable officer, the vendor's registration first"
PROPOSAL = Literal["for the accounts payable officer, the tax is right", "back to the vendor for a corrected tax invoice",
                   "for the accounts payable officer, the vendor's registration first"]
RATE = Decimal("0.12")
DRAFTS = "check_drafts"


class TaxRow(ForgivingModel):
    line: NeededText = Field(..., min_length=1, description="The invoice line (Line 1, steel sheet, 2 mm) or 'Tax total'. Never a "
                                                     "hyphen.")
    what_the_records_show: NeededText = Field(..., min_length=1, description=(
        "What the records show, in one line, with the net, the rate and the tax as the system gave them."))
    rule: str = Field("-", description="The tax invoice rules, TX-1 to TX-6. A hyphen when there is none.")
    mark: MARK = Field(..., description="One of: correct, missing tax, wrong tax, cannot tell, worked out.")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_proposal(value, MARK.__args__)


class TaxCheck(ForgivingModel):
    rows: list[TaxRow] = Field(..., min_length=1, description="One row per invoice line, then the tax total.")
    proposal: PROPOSAL = Field(..., description=(
        "The first that applies: for the accounts payable officer, the vendor's registration first; back to the vendor "
        "for a corrected tax invoice; for the accounts payable officer, the tax is right. Send the words without the word "
        "Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the accounts payable officer. May be left empty.")
    drafted_by: Author = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


def _cents(x) -> int:
    return int((Decimal(str(x)) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def _row(item, rule, standing, sentence, **facts) -> dict:
    return {"item": item, "rule": rule, "standing": standing, "sentence": sentence, "source": "the tax invoice",
            "facts": facts}


def registration_of(d: dict, vendor_id: str) -> dict | None:
    return next((r for r in d.get("ap_tax_registrations", {}).values() if r["vendor_id"] == vendor_id), None)


def check_of(d: dict, x: dict) -> dict:
    regn = registration_of(d, x["vendor_id"])
    rows, expected_total = [], 0
    for ln in x["lines"]:
        label = f"Line {ln['line']}, {ln['description']}"
        charged = _cents(ln["tax_charged"])
        head = (f"Net {money(ln['net'])}, " + ("zero-rated" if ln["zero_rated"] else "standard-rated")
                + f", rate printed {ln['rate_printed']:.1f}%, tax charged {money(ln['tax_charged'])}")
        if regn is None:
            rows.append(_row(label, "TX-6", "cannot tell",
                             f"{head}. The payables system holds no sales tax registration for {named(d, x['vendor_id'])}, "
                             "so the tax this line should carry cannot be told (TX-6).", tax_charged=ln["tax_charged"]))
            continue
        if not regn["registered_in_meridia"]:
            want, rule, why = 0, "TX-3", f"{named(d, x['vendor_id'])} is not registered for sales tax in Meridia, so it charges no tax"
        elif ln["zero_rated"]:
            want, rule, why = 0, "TX-2", "the line is zero-rated, so it carries tax at 0%"
        else:
            want = int((Decimal(_cents(ln["net"])) * RATE).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
            rule, why = "TX-1", f"{named(d, x['vendor_id'])} is registered ({regn['registration_number']}), so the line carries 12%, {money(want / 100)}"
        expected_total += want
        if charged == want:
            rows.append(_row(label, rule, "correct", f"{head}. {why[0].upper()}{why[1:]}: correct ({rule}).",
                             tax_due=want / 100, tax_charged=charged / 100))
        elif charged == 0:
            rows.append(_row(label, f"{rule}; TX-5", "missing tax",
                             f"{head}. {why[0].upper()}{why[1:]}: the tax line is missing, {money((want - charged) / 100)} "
                             f"short (TX-5).", tax_due=want / 100, tax_charged=0.0))
        else:
            rows.append(_row(label, f"{rule}; TX-5", "wrong tax",
                             f"{head}. {why[0].upper()}{why[1:]}: the tax charged is wrong by "
                             f"{money(abs(charged - want) / 100)} (TX-5).", tax_due=want / 100, tax_charged=charged / 100))
    on_invoice = _cents(x["tax"])
    if regn is None:
        rows.append(_row("Tax total", "TX-4; TX-6", "cannot tell",
                         f"The invoice gives tax of {money(x['tax'])}; with no registration on file the tax due cannot be "
                         "told (TX-6)."))
    else:
        diff = on_invoice - expected_total
        rows.append(_row("Tax total", "TX-4", "worked out",
                         f"The tax due on the lines adds up to {money(expected_total / 100)}; the invoice gives "
                         f"{money(x['tax'])}" + ("." if diff == 0 else f", a difference of {money(abs(diff) / 100)}."),
                         tax_due=expected_total / 100, tax_on_the_invoice=x["tax"]))
    marks = [r["standing"] for r in rows]
    if "cannot tell" in marks:
        proposal = CANNOT_TELL
    elif "missing tax" in marks or "wrong tax" in marks:
        proposal = BACK
    else:
        proposal = RIGHT
    return {"rows": rows, "proposal": proposal, "registration": regn}


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    inv_p = Path(..., description="The tax invoice's id, for example TXI-6601.")

    def invoice_or_404(invoice_id: str) -> dict:
        x = d().get("ap_tax_invoices", {}).get(invoice_id.strip().upper())
        if x is None:
            raise not_found("tax invoice", invoice_id.strip().upper(),
                            "The payables system holds no tax invoice with that id. Nothing else was looked up and nothing "
                            "was saved.")
        return x

    def registration_sentence(x: dict, regn) -> str:
        if regn is None:
            return "no sales tax registration on file"
        if regn["registered_in_meridia"]:
            return f"registered for sales tax in Meridia, {regn['registration_number']}"
        return "not registered for sales tax in Meridia"

    @reg(app, "get", "/tax-invoices/{invoice_id}/check", "get_tax_invoice_check",
         "Get one incoming tax invoice with every tax rule worked out",
         "Read one incoming tax invoice whole, in one call: the vendor, the vendor's invoice number and date, the entity, "
         "the registration number printed on it or none, and each line with what it is, whether it is zero-rated, its "
         "net, the rate printed and the tax charged; the net, tax and gross. Then under added_by_the_company: the vendor "
         "and the invoice date written out, the vendor's sales tax registration as the payables system holds it "
         "(registered with its number, not registered, or none on file), a head sentence and rule_measures, one row per "
         "line (12% of the net rounded to the cent on a standard-rated line from a registered vendor, 0% on a zero-rated "
         "line, no tax from a vendor not registered, against the tax charged: correct, missing tax or wrong tax; cannot "
         "tell with no registration on file), then the tax total. Each row has a standing in the words of the marks "
         "(correct, missing tax, wrong tax, cannot tell, worked out), a rule, a sentence and a source; then "
         "proposal_the_rules_give. An id the system does not hold answers 404 with the id written out. It pays, rejects "
         "and sends nothing.")
    def get_tax_invoice_check(invoice_id: str = inv_p):
        x = invoice_or_404(invoice_id)
        r = check_of(d(), x)
        return {**{k: v for k, v in x.items() if k != DRAFTS}, "drafts_on_file": {"tax_invoice_checks": len(x.get(DRAFTS, []))},
                "added_by_the_company": {
                    "vendor": named(d(), x["vendor_id"]), "invoice_date_written_out": long_date(x["invoice_date"]),
                    "registration": r["registration"],
                    "head_sentence": f"{x['id']} from {named(d(), x['vendor_id'])}, {registration_sentence(x, r['registration'])}, "
                                     f"vendor invoice {x['vendor_invoice_number']} dated {long_date(x['invoice_date'])}, "
                                     f"addressed to {named(d(), x['entity_id'])}: {plural(len(x['lines']), 'line')}, net "
                                     f"{money(x['net'])}, tax {money(x['tax'])}, gross {money(x['gross'])}.",
                    "rule_measures": r["rows"], "proposal_the_rules_give": r["proposal"],
                    "note": "The system pays, rejects and sends nothing. The accounts payable officer decides whether the "
                            "invoice goes back to the vendor."}}

    @reg(app, "get", "/tax-invoices/{invoice_id}/checks", "list_tax_invoice_checks",
         "List the tax invoice checks saved on a tax invoice",
         "Read every tax invoice check saved on one invoice, oldest first, each with its version number, who wrote it and "
         "when, its rows, its proposal and its summary. A saved check changes nothing. With none saved the list is empty "
         "and a sentence says so. An id the system does not hold answers 404.")
    def list_tax_invoice_checks(invoice_id: str = inv_p):
        x = invoice_or_404(invoice_id)
        items = x.get(DRAFTS, [])
        return {"count": len(items), "items": items, "invoice_id": x["id"],
                "sentence": f"{plural(len(items), 'check')} saved on {x['id']}." if items else f"No check is saved on {x['id']}."}

    @reg(app, "post", "/tax-invoices/{invoice_id}/checks", "save_tax_invoice_check",
         "Save a tax invoice check for the accounts payable officer (draft)",
         "Save the check of one tax invoice: one row per line, then the tax total, each with the line, what the records "
         "show, the rule and a mark (correct, missing tax, wrong tax, cannot tell, worked out), then the proposal (for the "
         "accounts payable officer, the tax is right; back to the vendor for a corrected tax invoice; for the accounts "
         "payable officer, the vendor's registration first) and an optional summary. This is a draft, kept on the invoice "
         "with who wrote it, a time and a version number, earlier versions kept. It pays, rejects and sends nothing. "
         "Refused with 422, and nothing saved, when a mark or the proposal is not one of the words above, no row is "
         "sent or a text a row needs is blank or a hyphen; 404 for an id the system does not hold.")
    def save_tax_invoice_check(body: TaxCheck, invoice_id: str = inv_p):
        x = invoice_or_404(invoice_id)
        v = st.add_draft(x, DRAFTS, {"invoice_id": x["id"], "rows": [r.model_dump() for r in body.rows],
                                     "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "invoice_id": x["id"], "draft": v,
                "message": f"Tax invoice check version {v['version']} is saved on {x['id']}. Nothing was paid or sent."}


__all__ = ["register", "check_of", "TX_RULES"]
