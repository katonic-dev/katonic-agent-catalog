"""Airport, the credit notes to the terminal's tenants: a change made in the name of the property accountant or the property
manager, on a saved billing check, and the read of its rules CNA-1 to CNA-3.

The credit is worked out from the invoice line, the lease, the meter reading and the turnover statement as they stand; the
caller gives no amount. The invoice stays as issued: the credit notes are a record set of their own, and the billing check
shows those of the invoice next to its lines.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Literal

from fastapi import HTTPException, Path
from pydantic import Field

from ..common import Ctx, ForgivingModel, reg
from ..seed_ap_credit import ACCOUNTANT, FIRST_NOTE, MANAGER
from .ap_billing import cents, invoice_or_404, measure, notes_on
from .decisions import (DraftVersion, StaffName, WrittenText, applied, check_authority, refuse, register_rules, saved_draft,
                        stamp, taken_before)
from .shared import flat, join, money

NOTHING = "Nothing was credited."


class TenantCreditNote(ForgivingModel):
    charge: WrittenText = Field(..., description="The charge to credit, as the invoice names it, for example electricity.")
    draft_version: DraftVersion = Field(..., description=(
        "The version of the tenant billing check the credit stands on, as list_tenant_billing_checks gives it."))
    issued_by: StaffName = Field(..., description="The name of the member of staff who issues the credit note.")
    role: Literal[ACCOUNTANT, MANAGER] = Field(..., description=(  # type: ignore[valid-type]
        f"The role the person acts in. One of: {ACCOUNTANT}; {MANAGER}."))


def credit_of(inv: dict, r: dict) -> Decimal:
    """What CNA-1 gives for one measured line, or the refusal that says why it gives nothing."""
    name = f"{r['item']} on {inv['id']}"
    if r["standing"] == "not in the lease":
        return cents(r["facts"]["billed"])
    if r["standing"] == "cannot tell":
        raise refuse(f"{name} cannot be credited under CNA-1, because the amount due cannot be told. {r['sentence']}", NOTHING)
    if r["standing"] == "agrees":
        raise refuse(f"{name} agrees with the lease, so there is nothing to credit under CNA-1. {r['sentence']}", NOTHING)
    over = cents(r["facts"]["billed"]) - cents(r["facts"]["due"])
    if over < 0:
        raise refuse(f"{name} is billed {money(-over)} under the amount due, which is a re-bill and not a credit under CNA-1",
                     NOTHING)
    return over


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    @reg(app, "post", "/tenant-invoices/{invoice_id}/credit-notes", "issue_tenant_credit_note",
         "Issue a credit note for one charge of a tenant invoice (change)",
         "Issue the credit note for one charge of one tenant invoice, on a saved billing check and in the name of the "
         "person who issues it. The system works the amount out from the records as they stand (CNA-1, "
         "list_tenant_credit_rules): what was billed over the amount the lease gives, or the whole of a charge the lease "
         "does not allow. The caller sends no amount. The answer gives the credit note with its number, the credit notes "
         "of the invoice in all and how the total stands to the role's limit. The invoice and its lines stay as issued; "
         "get_tenant_billing_check shows the credit note next to the line. It moves no money. Answers 404 when the invoice "
         "is not held. Refused with 422 when the invoice has no such charge, the role is another one, or a field is "
         "missing or blank. Refused with 409, and nothing credited, when: the charge was credited before (CNA-3), with the "
         "credit note; the billing check version is not saved; the charge agrees with the lease, cannot be told, or was "
         "billed under the amount due, which is a re-bill; or the credit notes on the invoice, with this one, come to more "
         "than a property accountant may issue (CNA-2, USD 1,000, exactly that included), which needs the property manager.")
    def issue_tenant_credit_note(body: TenantCreditNote,
                                 invoice_id: str = Path(..., description="The invoice's id, for example TBI-7102.")):
        with st.lock:
            d = st.data
            inv = invoice_or_404(d, invoice_id)
            line = next((x for x in inv["lines"] if flat(x["charge"]) == flat(body.charge)), None)
            if line is None:
                raise HTTPException(422, f"{inv['id']} has no charge named {body.charge}: it bills "
                                         f"{join([x['charge'] for x in inv['lines']])}. {NOTHING}")
            before = notes_on(d, inv["id"])
            same = next((n for n in before if n["charge"] == line["charge"]), None)
            if same:
                raise taken_before(f"The {line['charge']} on {inv['id']} was credited with {same['id']}, "
                                   f"{money(same['amount'])},", same, f"A charge is credited once under CNA-3. {NOTHING}")
            saved_draft(inv, "check_drafts", body.draft_version, "tenant billing check", NOTHING)
            r = measure(d, inv, d["ap_leases"][inv["lease_id"]], line)
            amount = credit_of(inv, r)
            total = sum((cents(n["amount"]) for n in before), amount)
            what = f"The credit for the {line['charge']} on {inv['id']}"
            if before:
                what += f", {money(amount)}, with {money(total - amount)} credited on the invoice before,"
            rule = d["ap_credit_rules"]["CNA-2"]
            standing = check_authority(total, body.role, rule["levels"], rule, what, NOTHING, may="issue")
            notes = d["ap_credit_notes"]
            nid = st.next_free("tenant-credit-note", FIRST_NOTE, notes, lambda n: f"TCN-{n}")
            notes[nid] = {"id": nid, "invoice_id": inv["id"], "lease_id": inv["lease_id"],
                          "tenant_id": d["ap_leases"][inv["lease_id"]]["tenant_id"], "charge": line["charge"],
                          "amount": float(amount), "why": r["sentence"],
                          **stamp(ctx, body.issued_by, body.role, draft_version=body.draft_version)}
            st.save()
            return applied(nid, f"{nid} credits {money(amount)} for the {line['charge']} on {inv['id']}. {standing}",
                           credit_note=dict(notes[nid]), credited_on_the_invoice=float(total))

    register_rules(app, ctx, path="/tenant-credit-rules", op="list_tenant_credit_rules", record_set="ap_credit_rules",
                   title="tenant credit rules", about="what is credited to a tenant, by whom and how often.")
