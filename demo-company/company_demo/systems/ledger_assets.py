"""Ledger, part 7: the capital invoices and the capitalisation rules FA-1 to FA-6 (Fixed Asset Addition Check), registered
on the ledger app.

For a capital invoice the system works out, per line, the cost that counts (the line's own, or the lines of one asset
reference added up), whether it is a repair, the useful life given, how the rules say it should be coded (capitalised to
1700 or expensed) against how it is coded, and a line with no useful life, which cannot be told. The check is saved as a
draft. Nothing here recodes, posts or capitalises anything.
"""

from __future__ import annotations

from typing import Annotated, Literal

from fastapi import Path
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, not_found, reg
from ..seed_ledger_assets import FA_RULES
from ..seed_registry import named
from .ledger_shared import Author, NeededText, c, clean_proposal, long_date, money_c, once, plural

MARK = Literal["capitalised rightly", "expensed rightly", "should be capitalised", "should be expensed", "cannot tell"]
RIGHT = "for the financial accountant, coded rightly"
RECODE = "for the financial accountant, recode before posting"
CANNOT_TELL = "for the financial accountant, lines that cannot be told first"
PROPOSAL = Literal["for the financial accountant, coded rightly", "for the financial accountant, recode before posting",
                   "for the financial accountant, lines that cannot be told first"]
ASSET_ACCOUNT = "1700"
THRESHOLD = 500000  # cents
DRAFTS = "check_drafts"


class AssetRow(ForgivingModel):
    invoice_line: NeededText = Field(..., min_length=1, description="The invoice line with what it is (Line 1, rack server for the "
                                                             "plant network). Never a hyphen.")
    what_the_records_show: NeededText = Field(..., min_length=1, description=(
        "What the records show, in one line, with the cost, the useful life and the coding as the system gave them."))
    rule: str = Field("-", description="The capitalisation rules, FA-1 to FA-6, separated by semicolons. A hyphen when there "
                                       "is none.")
    mark: MARK = Field(..., description="One of: capitalised rightly, expensed rightly, should be capitalised, should be "
                                        "expensed, cannot tell.")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_proposal(value, MARK.__args__)


class AssetCheck(ForgivingModel):
    rows: Annotated[list[AssetRow], once("invoice_line")] = Field(..., min_length=1, description="One row per invoice line, in the invoice's order.")
    proposal: PROPOSAL = Field(..., description=(
        "The first that applies: for the financial accountant, lines that cannot be told first; recode before posting; "
        "coded rightly (each after 'for the financial accountant, '). Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the financial accountant. May be left empty.")
    drafted_by: Author = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


def _account(d: dict, acct: str) -> str:
    name = d.get("gl_accounts", {}).get(acct, {}).get("name", "")
    kind = "the fixed asset account" if acct == ASSET_ACCOUNT else "an expense account"
    return f"{acct} {name.lower()} ({kind})"


def line_measure(d: dict, x: dict, ln: dict) -> dict:
    label = f"Line {ln['line']}, {ln['description']}"
    coded_capital = ln["coded_to"] == ASSET_ACCOUNT
    coded = f"coded to {_account(d, ln['coded_to'])}"
    amount = c(ln["amount"])
    life = ln.get("useful_life_years")
    life_text = (f"a useful life of {plural(life, 'year')}" if life is not None else "no useful life given")
    facts = {"line": ln["line"], "amount": ln["amount"], "coded_to": ln["coded_to"], "useful_life_years": life}
    if ln["nature"] == "repair":
        text = (f"{money_c(amount)}, a repair, {coded}. A repair that keeps an asset working is expensed whatever it costs "
                f"(FA-4)")
        if coded_capital:
            return _row(label, "FA-4", "should be expensed", text + ": should be expensed, to an expense account.", facts)
        return _row(label, "FA-4", "expensed rightly", text + ": expensed rightly.", facts)
    ref = ln.get("asset_reference")
    group = [o for o in x["lines"] if ref and o.get("asset_reference") == ref]
    counted = sum(c(o["amount"]) for o in group) if len(group) > 1 else amount
    rules = ["FA-1", "FA-2"]
    what = "an upgrade" if ln["nature"] == "upgrade" else "an item"
    text = f"{money_c(amount)}, {what} with {life_text}, {coded}."
    if len(group) > 1:
        others = [str(o["line"]) for o in group if o["line"] != ln["line"]]
        text += (f" With line{'s' if len(others) > 1 else ''} {', '.join(others)} it makes the asset '{ref}', together "
                 f"{money_c(counted)} (FA-3).")
        rules.insert(0, "FA-3")
        facts["cost_that_counts"] = counted / 100
    if ln["nature"] == "upgrade":
        rules.append("FA-4")
    if life is None:
        if counted < THRESHOLD:
            text += f" {money_c(counted)} is below USD 5,000.00, so it is expensed whatever its life (FA-2)"
            return _row(label, "; ".join(rules), "expensed rightly" if not coded_capital else "should be expensed",
                        text + (": expensed rightly." if not coded_capital else ": should be expensed."), facts)
        text += (f" {money_c(counted)} is USD 5,000.00 or more, and with no useful life given FA-1 and FA-2 cannot be "
                 "applied (FA-5): cannot tell.")
        return _row(label, "; ".join(rules + ["FA-5"]), "cannot tell", text, facts)
    capital = counted >= THRESHOLD and life > 1
    if counted == THRESHOLD:
        reason = f" {money_c(counted)} is exactly the USD 5,000.00 threshold, which is capitalised, and the life is more than one year"
    elif capital:
        reason = f" {money_c(counted)} is USD 5,000.00 or more and the life is more than one year"
    elif counted < THRESHOLD:
        reason = f" {money_c(counted)} is below USD 5,000.00"
    else:
        reason = " The useful life is one year or less"
    if capital:
        mark = "capitalised rightly" if coded_capital else "should be capitalised"
        tail = ": capitalised rightly." if coded_capital else ": should be capitalised, to 1700 plant and equipment."
        return _row(label, "; ".join(rules), mark, text + reason + " (FA-1)" + tail, facts)
    mark = "expensed rightly" if not coded_capital else "should be expensed"
    tail = ": expensed rightly." if not coded_capital else ": should be expensed, to an expense account."
    return _row(label, "; ".join(rules), mark, text + reason + " (FA-2)" + tail, facts)


def _row(item, rule, standing, sentence, facts) -> dict:
    return {"item": item, "rule": rule, "standing": standing, "sentence": sentence, "source": "the capital invoice",
            "facts": facts}


def check_of(d: dict, x: dict) -> dict:
    rows = [line_measure(d, x, ln) for ln in x["lines"]]
    marks = [r["standing"] for r in rows]
    if "cannot tell" in marks:
        proposal = CANNOT_TELL
    elif "should be capitalised" in marks or "should be expensed" in marks:
        proposal = RECODE
    else:
        proposal = RIGHT
    return {"rows": rows, "proposal": proposal}


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    cap_p = Path(..., description="The capital invoice's id, for example CAP-4101.")

    def invoice_or_404(invoice_id: str) -> dict:
        x = d().get("gl_capital_invoices", {}).get(invoice_id.strip().upper())
        if x is None:
            raise not_found("capital invoice", invoice_id.strip().upper(),
                            "The ledger holds no capital invoice with that id. Nothing else was looked up and nothing was "
                            "saved.")
        return x

    @reg(app, "get", "/capital-invoices/{invoice_id}/check", "get_fixed_asset_check",
         "Get one capital invoice with every capitalisation rule worked out",
         "Read one capital invoice whole, in one call: the vendor, the vendor's invoice number and date, the entity, the "
         "requester and each line with what it is (an item, a repair or an upgrade), its cost before tax, the useful life "
         "the requester gave in years or none, an asset reference where lines make one asset, and the account it is coded "
         "to (1700 plant and equipment, or an expense account). Then under added_by_the_company: the vendor and the "
         "invoice date written out, a head sentence and rule_measures, one row per line (the cost that counts, the lines "
         "of one asset reference added up; a repair expensed whatever it costs; capitalised at USD 5,000.00 or more, "
         "exactly USD 5,000.00 included, with a life of more than one year; how it should be coded against how it is "
         "coded; cannot tell where no useful life is given and the cost is USD 5,000.00 or more). Each row has a standing "
         "in the words of the marks (capitalised rightly, expensed rightly, should be capitalised, should be expensed, "
         "cannot tell), a rule, a sentence and a source; then proposal_the_rules_give. An id the system does not hold "
         "answers 404 with the id written out. It recodes nothing.")
    def get_fixed_asset_check(invoice_id: str = cap_p):
        x = invoice_or_404(invoice_id)
        r = check_of(d(), x)
        return {**{k: v for k, v in x.items() if k != DRAFTS}, "drafts_on_file": {"fixed_asset_checks": len(x.get(DRAFTS, []))},
                "added_by_the_company": {
                    "vendor": named(d(), x["vendor_id"]), "invoice_date_written_out": long_date(x["invoice_date"]),
                    "head_sentence": f"{x['id']} from {named(d(), x['vendor_id'])}, vendor invoice "
                                     f"{x['vendor_invoice_number']} dated {long_date(x['invoice_date'])}, addressed to "
                                     f"{named(d(), x['entity_id'])}, raised by {named(d(), x['requester_id'])}: "
                                     f"{plural(len(x['lines']), 'line')}, {money_c(c(x['net']))} before tax.",
                    "rule_measures": r["rows"], "proposal_the_rules_give": r["proposal"],
                    "note": "The system recodes nothing, posts nothing and capitalises nothing. The financial accountant "
                            "recodes a line before the invoice is posted."}}

    @reg(app, "get", "/capital-invoices/{invoice_id}/checks", "list_fixed_asset_checks",
         "List the fixed asset checks saved on a capital invoice",
         "Read every fixed asset check saved on one capital invoice, oldest first, each with its version number, who wrote "
         "it and when, its rows, its proposal and its summary. A saved check recodes nothing. With none saved the list is "
         "empty and a sentence says so. An id the system does not hold answers 404 with the id written out.")
    def list_fixed_asset_checks(invoice_id: str = cap_p):
        x = invoice_or_404(invoice_id)
        items = x.get(DRAFTS, [])
        return {"count": len(items), "items": items, "invoice_id": x["id"],
                "sentence": f"{plural(len(items), 'check')} saved on {x['id']}." if items else f"No check is saved on {x['id']}."}

    @reg(app, "post", "/capital-invoices/{invoice_id}/checks", "save_fixed_asset_check",
         "Save a fixed asset check for the financial accountant (draft)",
         "Save the check of one capital invoice: one row per invoice line, each with the invoice line, what the records "
         "show, the rule and a mark (capitalised rightly, expensed rightly, should be capitalised, should be expensed, "
         "cannot tell), then the proposal (for the financial accountant, coded rightly; recode before posting; lines that "
         "cannot be told first) and an optional summary. This is a draft, kept on the invoice with who wrote it, a time "
         "and a version number, earlier versions kept. It recodes nothing and posts nothing. Refused with 422, and nothing "
         "saved, when a mark or the proposal is not one of the words above, no row is "
         "sent, two rows bear the same name, or a needed text is blank; 404 for an id the system "
         "does not hold.")
    def save_fixed_asset_check(body: AssetCheck, invoice_id: str = cap_p):
        x = invoice_or_404(invoice_id)
        v = st.add_draft(x, DRAFTS, {"invoice_id": x["id"], "rows": [r.model_dump() for r in body.rows],
                                     "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "invoice_id": x["id"], "draft": v,
                "message": f"Fixed asset check version {v['version']} is saved on {x['id']}. Nothing was recoded or posted."}


__all__ = ["register", "check_of", "FA_RULES"]
