"""Airport, the part of Airport Tenant Billing Check: one read of a tenant invoice with each line measured against the
lease, the meter reading and the turnover statement, and the drafts of the check.

Base rent and service charge agree when they are the lease's monthly amounts. Electricity agrees when it is the units
the meter reading shows times the lease's rate. Turnover rent agrees when it is the lease's percentage of the month's
turnover above the threshold; with no turnover statement for the month it cannot be told. A charge the lease does not
allow is not in the lease. Amounts are compared to the cent. The check shows the credit notes issued on the invoice
(ap_credit) next to its lines; a credited line keeps its standing. Nothing here bills, credits or changes an invoice.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_airport_billing import POWER, RENT, SERVICE, TURNOVER
from ..seed_common import long_date, long_month
from .shared import as_received, join, money, plural, register_drafts, row, tally

OWN = {"check_drafts": "billing_checks"}
MARKS = ("agrees", "differs", "cannot tell", "not in the lease")
PROPOSALS = ("for the property accountant, an invoice line that differs",
             "for the property accountant, a charge not in the lease",
             "for the property accountant, a tenant record to complete",
             "for the property accountant, every line agrees with the lease")
CENT = Decimal("0.01")


def invoice_or_404(d: dict, invoice_id: str) -> dict:
    x = d.get("ap_invoices", {}).get((invoice_id or "").strip().upper())
    if x is None:
        raise not_found("invoice", invoice_id.strip().upper(), "The airport system holds no tenant invoice with that id. "
                                                               "Nothing else was looked up and nothing was saved.")
    return x


def notes_on(d: dict, invoice_id: str) -> list[dict]:
    """The credit notes issued on one invoice, in the order they were issued."""
    return [n for n in d.get("ap_credit_notes", {}).values() if n["invoice_id"] == invoice_id]


def cents(v) -> Decimal:
    return Decimal(str(v)).quantize(CENT, rounding=ROUND_HALF_UP)


def compared(item: str, billed: Decimal, due: Decimal, how: str, source: str, **facts) -> dict:
    facts = dict(billed=float(billed), due=float(due), **facts)
    if billed == due:
        return row(item, "agrees", f"Billed {money(billed)}. {how}: {money(due)}. It agrees.", source, **facts)
    gap = billed - due
    side = "more" if gap > 0 else "less"
    return row(item, "differs", f"Billed {money(billed)}. {how}: {money(due)}. It differs by {money(abs(gap))}, "
                                f"{side} than the lease gives.", source, difference=float(gap), **facts)


def measure(d: dict, inv: dict, lease: dict, line: dict) -> dict:
    charge, billed = line["charge"], cents(line["amount"])
    item = charge[0].upper() + charge[1:]
    if charge not in lease["charges_allowed"]:
        return row(item, "not in the lease", f"Billed {money(billed)}. {lease['id']} allows {join(lease['charges_allowed'])}; "
                                             f"it does not allow a {charge}.", lease["id"], billed=float(billed))
    if charge == RENT:
        return compared(item, billed, cents(lease["base_rent_monthly"]), f"The monthly base rent in {lease['id']}",
                        lease["id"])
    if charge == SERVICE:
        return compared(item, billed, cents(lease["service_charge_monthly"]), f"The monthly service charge in {lease['id']}",
                        lease["id"])
    if charge == POWER:
        m = next((x for x in d.get("ap_meter_readings", []) if x["lease_id"] == lease["id"] and x["period"] == inv["period"]),
                 None)
        if m is None:
            return row(item, "cannot tell", f"Billed {money(billed)}. No meter reading is held for the month, so the "
                                            "electricity cannot be checked.", lease["id"], billed=float(billed))
        units = m["closing_kwh"] - m["opening_kwh"]
        rate = Decimal(str(lease["electricity_rate_per_kwh"]))
        return compared(item, billed, cents(units * rate),
                        f"{m['id']} shows {units:,} kWh ({m['opening_kwh']:,} to {m['closing_kwh']:,}) at {money(rate)} a kWh",
                        f"{m['id']}, {lease['id']}", kwh=units)
    if charge == TURNOVER:
        t = lease["turnover_rent"]
        s = next((x for x in d.get("ap_turnover_statements", []) if x["lease_id"] == lease["id"]
                  and x["period"] == inv["period"]), None)
        if s is None:
            return row(item, "cannot tell", f"Billed {money(billed)}. No turnover statement is held for "
                                            f"{long_month(inv['period'])}, so the turnover rent of {t['percent']}% above "
                                            f"{money(t['above'])} cannot be checked.", lease["id"], billed=float(billed))
        over = max(Decimal("0"), cents(s["turnover"]) - cents(t["above"]))
        return compared(item, billed, cents(over * Decimal(t["percent"]) / 100),
                        f"{s['id']} gives a turnover of {money(s['turnover'])}; {t['percent']}% of the "
                        f"{money(over)} above {money(t['above'])}", f"{s['id']}, {lease['id']}",
                        turnover=float(s["turnover"]))
    return row(item, "cannot tell", f"Billed {money(billed)}. The system has no rule for this charge.", lease["id"])


def with_credit(r: dict, note: dict | None) -> dict:
    """A measured line with the credit note issued for it, where there is one. Its standing stays."""
    if note is None:
        return r
    return {**r, "sentence": f"{r['sentence']} {note['id']} of {long_date(note['on'])} credits {money(note['amount'])}.",
            "facts": {**r["facts"], "credited": {"credit_note": note["id"], "amount": note["amount"], "on": note["on"]}}}


def whole(d: dict, inv: dict, today: str) -> dict:
    lease = d["ap_leases"][inv["lease_id"]]
    tenant = d["ap_tenants"][lease["tenant_id"]]
    notes = notes_on(d, inv["id"])
    credited = {n["charge"]: n for n in notes}
    rows = [with_credit(measure(d, inv, lease, line), credited.get(line["charge"])) for line in inv["lines"]]
    total = sum(cents(x["amount"]) for x in inv["lines"])
    return {**as_received(inv, OWN), "added_by_the_system": {
        "day_of_the_review": long_date(today),
        "headline": (f"{inv['id']} to {tenant['id']} {tenant['name']}, {tenant['unit']}, for {long_month(inv['period'])}, "
                     f"issued {long_date(inv['issued'])}: {plural(len(rows), 'line')}, {money(total)} in all."),
        "detail": (f"Lease {lease['id']}: base rent {money(lease['base_rent_monthly'])} and service charge "
                   f"{money(lease['service_charge_monthly'])} a month, electricity at "
                   f"{money(lease['electricity_rate_per_kwh'])} a kWh"
                   + (f", turnover rent {lease['turnover_rent']['percent']}% above {money(lease['turnover_rent']['above'])}"
                      if lease["turnover_rent"] else ", no turnover rent") + "."),
        "rows": rows,
        "standing_by_item": {r["item"]: r["standing"] for r in rows},
        "standings_sentence": tally(rows),
        "credit_notes": [dict(n) for n in notes],
        "credited_in_all": float(sum(cents(n["amount"]) for n in notes)),
        "note": "This read bills, credits and changes nothing: the property accountant decides."}}


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/tenants", "list_tenants", "List the terminal's tenants",
         "List the tenants of the terminal: id, name and unit, with the lease of each. It reads only.")
    def list_tenants():
        leases = {x["tenant_id"]: x["id"] for x in d().get("ap_leases", {}).values()}
        items = [{**t, "lease_id": leases.get(t["id"])} for t in d().get("ap_tenants", {}).values()]
        return listing(items, sentence=f"The airport system holds {plural(len(items), 'tenant')}.")

    @reg(app, "get", "/tenant-invoices/{invoice_id}/billing-check", "get_tenant_billing_check",
         "Get a tenant invoice with each line measured against the lease",
         "Read one tenant invoice for its billing check, in one call. First the invoice as issued. Then, under "
         "added_by_the_system: a headline (the invoice, the tenant, the unit, the month, the lines and the total), the "
         "lease's terms, and rows: one for each invoice line in the invoice's order, each with a standing (agrees, "
         "differs, cannot tell, not in the lease), a sentence with the amount billed and the amount the lease gives, its "
         "source (the lease, the meter reading or the turnover statement) and the facts. Electricity is the units the "
         "meter reading shows times the rate; turnover rent is the lease's percentage of the turnover above the threshold, "
         "and with no statement for the month it cannot be told. Amounts are compared to the cent. standing_by_item gives "
         "the standing of each line. credit_notes gives the credit notes issued on the invoice and credited_in_all their "
         "total; a credited line keeps its standing, and its sentence and its credited fact name the credit note. "
         "An id the system does not hold answers 404 with the id written out.")
    def get_tenant_billing_check(invoice_id: str = Path(..., description="The invoice's id, for example TBI-7101.")):
        return whole(d(), invoice_or_404(d(), invoice_id), st.settings.airline_today.isoformat())

    register_drafts(app, ctx, path="/tenant-invoices/{invoice_id}/billing-checks", find=lambda i: invoice_or_404(d(), i),
                    field="check_drafts", noun="tenant billing check", list_op="list_tenant_billing_checks",
                    save_op="save_tenant_billing_check", id_name="invoice", id_param="invoice_id",
                    id_desc="The invoice's id, for example TBI-7101.", marks=MARKS, proposals=PROPOSALS,
                    row_desc="The invoice line, by its charge, for example: Base rent.",
                    who="the property accountant",
                    unchanged="The invoice and the lease stay as they were, and nothing is billed or credited.")
