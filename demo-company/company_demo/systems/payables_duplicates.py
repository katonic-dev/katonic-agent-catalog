"""Payables, part 5: the payment record and the duplicate payment rules DP-1 to DP-6 (Duplicate Payment Check), registered
on the payables app.

For an invoice in the payment record the system works out, against every other paid or proposed invoice of the same
vendor, the same vendor invoice number with the same amount (a duplicate), the same number written another way (spaces,
dashes, slashes, full stops and leading zeros taken out), the same amount on the same date or within 7 calendar days under
a different number (likely duplicates), and an invoice with no number, whose number checks cannot be told. The check is
saved as a draft. Nothing here holds, rejects or pays an invoice.
"""

from __future__ import annotations

import re
from typing import Literal

from fastapi import Path
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, not_found, reg
from ..seed_common import days_between
from ..seed_payables_duplicates import DP_RULES
from ..seed_registry import named
from .payables_shared import Author, NeededText, clean_proposal, long_date, money, plural

MARK = Literal["nothing found", "duplicate", "likely duplicate", "cannot tell"]
CLEAR = "for the accounts payable officer, no duplicate found"
DUPLICATE = "for the accounts payable officer, a duplicate first"
LIKELY = "for the accounts payable officer, likely duplicates first"
CANNOT_TELL = "for the accounts payable officer, the invoice number is missing"
PROPOSAL = Literal["for the accounts payable officer, no duplicate found", "for the accounts payable officer, a duplicate first",
                   "for the accounts payable officer, likely duplicates first",
                   "for the accounts payable officer, the invoice number is missing"]
WINDOW = 7
DRAFTS = "check_drafts"


class DuplicateRow(ForgivingModel):
    check: NeededText = Field(..., min_length=1, description="The check or the invoice found (Duplicate PYI-6312, Likely duplicate "
                                                      "PYI-6322, Duplicates, Vendor invoice number). Never a hyphen.")
    what_the_records_show: NeededText = Field(..., min_length=1, description=(
        "What the records show, in one line, with the numbers, amounts and dates as the system gave them."))
    rule: str = Field("-", description="The duplicate payment rules, DP-1 to DP-6. A hyphen when there is none.")
    mark: MARK = Field(..., description="One of: nothing found, duplicate, likely duplicate, cannot tell.")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_proposal(value, MARK.__args__)


class DuplicateCheck(ForgivingModel):
    rows: list[DuplicateRow] = Field(..., min_length=1, description="The number check where it cannot be told, then one row "
                                                                    "for each invoice found, or one row when none is found.")
    proposal: PROPOSAL = Field(..., description=(
        "The first that applies: for the accounts payable officer, the invoice number is missing; a duplicate first; likely "
        "duplicates first; no duplicate found (each after 'for the accounts payable officer, '). Send the words without "
        "the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the accounts payable officer. May be left empty.")
    drafted_by: Author = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


def normalised(number) -> str:
    """The number with spaces, dashes, slashes and full stops taken out, and the leading zeros of each run of digits."""
    text = re.sub(r"[\s\-/.]", "", str(number or "").upper())
    return re.sub(r"(?<![0-9])0+(?=[0-9])", "", text)


def _state(o: dict) -> str:
    if o["state"] == "paid":
        return f"paid on {long_date(o['paid_on'])}"
    return f"proposed for payment on {long_date(o['proposed_for'])}"


def _row(item, rule, standing, sentence, **facts) -> dict:
    return {"item": item, "rule": rule, "standing": standing, "sentence": sentence, "source": "the payment record",
            "facts": facts}


def check_of(d: dict, x: dict) -> dict:
    others = sorted((o for o in d.get("ap_payment_items", {}).values()
                     if o["id"] != x["id"] and o["vendor_id"] == x["vendor_id"]), key=lambda o: o["id"])
    number = x.get("vendor_invoice_number")
    rows = []
    if not number:
        rows.append(_row("Vendor invoice number", "DP-6", "cannot tell",
                         f"{x['id']} gives no vendor invoice number, so DP-2 and DP-3 cannot be told; DP-4 and DP-5 are "
                         "applied (DP-6)."))
    found = []
    for o in others:
        same_amount = round(o["amount"], 2) == round(x["amount"], 2)
        apart = abs(days_between(o["invoice_date"], x["invoice_date"]))
        base = f"{o['id']} holds the same vendor ({o['vendor_id']})"
        if number and o.get("vendor_invoice_number") == number and same_amount:
            found.append(_row(f"Duplicate {o['id']}", "DP-2", "duplicate",
                              f"{base}, the same vendor invoice number {number} and the same amount {money(o['amount'])}, "
                              f"dated {long_date(o['invoice_date'])}; state {_state(o)} (DP-2).", invoice_id=o["id"]))
        elif number and o.get("vendor_invoice_number") and normalised(o["vendor_invoice_number"]) == normalised(number) \
                and same_amount:
            found.append(_row(f"Likely duplicate {o['id']}", "DP-3", "likely duplicate",
                              f"{base}, the vendor invoice number {o['vendor_invoice_number']}, which is "
                              f"{normalised(number)} with the spaces, dashes, slashes, full stops and leading zeros taken "
                              f"out, as is {number}, and the same amount {money(o['amount'])}, dated "
                              f"{long_date(o['invoice_date'])}; state {_state(o)} (DP-3).", invoice_id=o["id"]))
        elif same_amount and apart == 0:
            found.append(_row(f"Likely duplicate {o['id']}", "DP-4", "likely duplicate",
                              f"{base}, the same amount {money(o['amount'])} and the same invoice date "
                              f"{long_date(o['invoice_date'])} under a different number, "
                              f"{o.get('vendor_invoice_number') or 'none given'}; state {_state(o)} (DP-4).",
                              invoice_id=o["id"]))
        elif same_amount and apart <= WINDOW:
            found.append(_row(f"Likely duplicate {o['id']}", "DP-5", "likely duplicate",
                              f"{base}, the same amount {money(o['amount'])}, dated {long_date(o['invoice_date'])}, "
                              f"{plural(apart, 'calendar day')} from this invoice's date, under a different number, "
                              f"{o.get('vendor_invoice_number') or 'none given'}; state {_state(o)} (DP-5).",
                              invoice_id=o["id"], days_apart=apart))
    rows += found
    if not found:
        far = [o for o in others if round(o["amount"], 2) == round(x["amount"], 2)]
        text = (f"No other paid or proposed invoice of {named(d, x['vendor_id'])} holds "
                + (f"the number {number}, the same number written another way, " if number else "")
                + f"or the same amount {money(x['amount'])} within {WINDOW} calendar days of "
                f"{long_date(x['invoice_date'])}; {plural(len(others), 'other invoice')} of the vendor checked.")
        for o in far:
            text += (f" {o['id']} holds the same amount, dated {long_date(o['invoice_date'])}, "
                     f"{plural(abs(days_between(o['invoice_date'], x['invoice_date'])), 'calendar day')} apart, which DP-5 "
                     "does not reach.")
        rows.append(_row("Duplicates", "DP-2; DP-3; DP-4; DP-5" if number else "DP-4; DP-5", "nothing found", text))
    marks = [r["standing"] for r in rows]
    if "cannot tell" in marks:
        proposal = CANNOT_TELL
    elif "duplicate" in marks:
        proposal = DUPLICATE
    elif "likely duplicate" in marks:
        proposal = LIKELY
    else:
        proposal = CLEAR
    return {"rows": rows, "proposal": proposal, "checked": len(others)}


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    item_p = Path(..., description="The invoice's id in the payment record, for example PYI-6311.")

    def item_or_404(item_id: str) -> dict:
        x = d().get("ap_payment_items", {}).get(item_id.strip().upper())
        if x is None:
            raise not_found("invoice in the payment record", item_id.strip().upper(),
                            "The payables system holds no invoice with that id in its payment record. Nothing else was "
                            "looked up and nothing was saved.")
        return x

    @reg(app, "get", "/payment-items/{item_id}/duplicate-check", "get_duplicate_payment_check",
         "Get one invoice of the payment record with every duplicate rule worked out",
         "Read one invoice of the payment record whole, in one call: the vendor, the vendor's invoice number or none, the "
         "invoice date, the entity, the amount and the state (paid with the day paid, or proposed with the day of the "
         "payment it is proposed for). Then under added_by_the_company: the vendor and the dates written out, a head "
         "sentence, the other paid and proposed invoices of the same vendor, and rule_measures: a row where the number "
         "cannot be checked (no vendor invoice number), one row for each other invoice found (the same number and amount, "
         "a duplicate; the same number written another way with spaces, dashes, slashes, full stops and leading zeros "
         "taken out, the same amount on the same date, or the same amount within 7 calendar days under a different number, "
         "a likely duplicate), or one row when none is found, naming any invoice of the same amount 8 or more days apart. "
         "Each row has a standing in the words of the marks (nothing found, duplicate, likely duplicate, cannot tell), a "
         "rule, a sentence and a source; then proposal_the_rules_give. An id the system does not hold answers 404 with "
         "the id written out. It holds, rejects and pays nothing.")
    def get_duplicate_payment_check(item_id: str = item_p):
        x = item_or_404(item_id)
        r = check_of(d(), x)
        others = [o for o in d().get("ap_payment_items", {}).values() if o["id"] != x["id"] and o["vendor_id"] == x["vendor_id"]]
        return {**{k: v for k, v in x.items() if k != DRAFTS},
                "drafts_on_file": {"duplicate_payment_checks": len(x.get(DRAFTS, []))},
                "added_by_the_company": {
                    "vendor": named(d(), x["vendor_id"]), "invoice_date_written_out": long_date(x["invoice_date"]),
                    "head_sentence": f"{x['id']} from {named(d(), x['vendor_id'])}, vendor invoice "
                                     f"{x.get('vendor_invoice_number') or 'number not given'} dated "
                                     f"{long_date(x['invoice_date'])}, for {named(d(), x['entity_id'])}, "
                                     f"{money(x['amount'])}, {_state(x)}. Checked against "
                                     f"{plural(r['checked'], 'other paid or proposed invoice')} of the vendor.",
                    "other_invoices_of_the_vendor": [{k: o[k] for k in ("id", "vendor_invoice_number", "invoice_date",
                                                                        "amount", "state")} for o in others],
                    "rule_measures": r["rows"], "proposal_the_rules_give": r["proposal"],
                    "note": "The system holds, rejects and pays nothing. The accounts payable officer decides whether the "
                            "invoice is held from the payment."}}

    @reg(app, "get", "/payment-items/{item_id}/duplicate-checks", "list_duplicate_payment_checks",
         "List the duplicate payment checks saved on an invoice",
         "Read every duplicate payment check saved on one invoice of the payment record, oldest first, each with its "
         "version number, who wrote it and when, its rows, its proposal and its summary. A saved check holds nothing back. "
         "With none saved the list is empty and a sentence says so. An id the system does not hold answers 404.")
    def list_duplicate_payment_checks(item_id: str = item_p):
        x = item_or_404(item_id)
        items = x.get(DRAFTS, [])
        return {"count": len(items), "items": items, "item_id": x["id"],
                "sentence": f"{plural(len(items), 'check')} saved on {x['id']}." if items else f"No check is saved on {x['id']}."}

    @reg(app, "post", "/payment-items/{item_id}/duplicate-checks", "save_duplicate_payment_check",
         "Save a duplicate payment check for the accounts payable officer (draft)",
         "Save the duplicate check of one invoice: the rows (the check or the invoice found, what the records show, the "
         "rule and a mark: nothing found, duplicate, likely duplicate, cannot tell), the proposal (for the accounts payable "
         "officer, no duplicate found; a duplicate first; likely duplicates first; the invoice number is missing) and an "
         "optional summary. This is a draft, kept on the invoice with who wrote it, a time and a version number, earlier "
         "versions kept. It holds, rejects and pays nothing. Refused with 422, and nothing saved, when a mark or the "
         "proposal is not one of the words above, no row is sent or "
         "a text a row needs is blank or a hyphen; 404 for an id the system does not hold.")
    def save_duplicate_payment_check(body: DuplicateCheck, item_id: str = item_p):
        x = item_or_404(item_id)
        v = st.add_draft(x, DRAFTS, {"item_id": x["id"], "rows": [r.model_dump() for r in body.rows],
                                     "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "item_id": x["id"], "draft": v,
                "message": f"Duplicate payment check version {v['version']} is saved on {x['id']}. Nothing was held or paid."}


__all__ = ["register", "check_of", "DP_RULES", "normalised"]
