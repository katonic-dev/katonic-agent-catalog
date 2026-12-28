"""Payables, part 1: the payables rules AP-1 to AP-9, purchase orders with their lines, goods receipts, vendor invoices with
their lines and the vendor's delivery notes, and the arrival of a vendor invoice.

Cases (agent 1): INV-7301 to INV-7306 on PO-7101 to PO-7106 (PO-7104 is not held: INV-7304
names no purchase order) with GR-7201 to GR-7205. Plain records: PO-7111 to PO-7130 with GR-7211 to GR-7230, every line
received in full; INV-7311 to INV-7339 and INV-7342 to INV-7345 (INV-7340 and INV-7341 are not held). The invoices of the
payment runs are here; the runs themselves are in seed_payables_runs. Every date is a day counted back from the company date.
"""

from __future__ import annotations

from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

from .seed_common import add_working_days, d_ago, days_between
from .seed_ledger_intercompany import month_back
from .seed_ledger_journals import month_name
from .seed_registry import VENDOR_ROWS, read_terms

TAX_RATE = Decimal("0.12")
TERMS = {v[0]: read_terms(v[5]) for v in VENDOR_ROWS}

AP_RULES = [
    ("AP-1", "Each invoice line names a line of the PO. A line on the invoice that is not on the PO is not matched."),
    ("AP-2", "The quantity invoiced on a line is at most the quantity received on that PO line and not yet invoiced, plus a "
             "tolerance of 2% of the quantity received, rounded down to whole units. A quantity exactly at the allowed figure "
             "is within the tolerance."),
    ("AP-3", "The unit price invoiced is at most the PO's unit price plus 2.0%. A price exactly 2.0% above is within the "
             "tolerance; a price below the PO's is within it."),
    ("AP-4", "Tax is 12% of each line's net, rounded to the cent and added up, whatever the vendor's country. The invoice's "
             "tax differs when it is USD 0.01 or more away from the system's."),
    ("AP-5", "Another invoice held from the same vendor with the same vendor invoice number, in any state, is a duplicate. It "
             "is named as a control point."),
    ("AP-6", "Another invoice held from the same vendor with a different invoice number, the same gross and the same invoice "
             "date is a possible duplicate. It is named as a control point."),
    ("AP-7", "The PO's approver held, on the date approved, a purchase order limit (AL-1 to AL-6, AL-8) of at least the PO "
             "total, and is not the PO's requester. An approver over the limit, or the requester, is named as a control point."),
    ("AP-8", "An invoice with no PO is accepted for approval only from a vendor whose supplies are on the non-PO list: "
             "electricity and water, rent, insurance, local business charges. It needs no match; the cost centre's manager "
             "approves it within their limit. Any other invoice with no PO goes back to the requester for a PO."),
    ("AP-9", "The invoice is addressed to the entity that raised the PO."),
]


# ------------------------------------------------------------------ money
def to_cents(amount) -> int:
    return int((Decimal(str(amount)) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def money(cents: int) -> float:
    return float(Decimal(cents) / 100)


def tax_cents(net_cents: int) -> int:
    """AP-4: 12% of a line's net, rounded to the cent (a half cent up)."""
    return int((Decimal(net_cents) * TAX_RATE).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def net_for_gross(gross: float) -> float:
    """The net of one line whose net and tax add up to the gross."""
    g = to_cents(gross)
    base = round(g / 1.12)
    for n in sorted(range(base - 5, base + 6), key=lambda x: abs(x - base)):
        if n + tax_cents(n) == g:
            return money(n)
    raise ValueError(f"no one-line net gives the gross {gross}")


def line(no, item, quantity, unit_price, po_line=None) -> dict:
    net = to_cents(Decimal(str(quantity)) * Decimal(str(unit_price)))
    return {"line": no, "po_line": po_line, "item": item, "quantity": quantity, "unit_price": unit_price, "net": money(net)}


def due_after(invoice_date: str, vendor_id: str) -> str:
    net_days = TERMS.get(vendor_id, {}).get("net_days") or 30
    return (date.fromisoformat(invoice_date) + timedelta(days=net_days)).isoformat()


# ------------------------------------------------------------------ the records
def po(today, pid, entity, vendor, requester, raised, approver, approved, lines, cost_centre=None) -> dict:
    total = sum(to_cents(x["net"]) for x in lines)
    return {"id": pid, "entity_id": entity, "vendor_id": vendor, "requester_id": requester, "raised_on": d_ago(today, raised),
            "approver_id": approver, "approved_on": d_ago(today, approved), "cost_centre_id": cost_centre,
            "lines": [{"line": x["line"], "item": x["item"], "quantity": x["quantity"], "unit_price": x["unit_price"],
                       "amount": x["net"]} for x in lines], "total": money(total), "state": "approved"}


def gr(today, gid, po_id, day, site, lines, received_by) -> dict:
    return {"id": gid, "po_id": po_id, "received_on": d_ago(today, day), "site": site, "received_by": received_by,
            "lines": [{"po_line": a, "quantity": b} for a, b in lines]}


def invoice(today, iid, vendor, number, dated, entity, po_id, lines, *, received=None, entered=None, tax=None, state="received",
            approved_by=None, approved_day=None, paid_in_run=None, cost_centre=None, contact=None, description="",
            delivery_notes=None, advance=False, kind="invoice") -> dict:
    net = sum(to_cents(x["net"]) for x in lines)
    worked_tax = sum(tax_cents(to_cents(x["net"])) for x in lines)
    tax_c = to_cents(tax) if tax is not None else worked_tax
    inv_date = d_ago(today, dated)
    rec = received if received is not None else max(dated - 1, 0)
    return {"id": iid, "kind": kind, "vendor_id": vendor, "vendor_invoice_number": number, "invoice_date": inv_date,
            "received_on": d_ago(today, rec), "entered_on": d_ago(today, entered if entered is not None else rec),
            "entity_id": entity, "po_id": po_id, "cost_centre_id": cost_centre, "contact_id": contact,
            "description": description, "advance_payment": advance, "lines": lines, "net": money(net), "tax": money(tax_c),
            "gross": money(net + tax_c), "due_date": due_after(inv_date, vendor), "state": state,
            "approved_by": approved_by, "approved_on": d_ago(today, approved_day) if approved_day is not None else None,
            "paid_in_run": paid_in_run, "delivery_notes": delivery_notes or []}


def run_id(today: date, days_ago: int) -> str:
    return f"PR-{d_ago(today, days_ago)}"


# Plain invoices behind the payment runs, each on its own purchase order received in full, or on the non-PO list.
# invoice, vendor, vendor invoice number, invoice day, gross, entity, item, (requester, approver) or None for non-PO,
# purchase order, goods receipt, run (days before today of the run date) or None, cost centre for a non-PO invoice
# In an item, {month} is the month of the invoice date, {before} the month before it and {quarter} its quarter. INV-7325 is
# dated so that it falls due on the 6th working day after the company date: 22 days before 30 Nov 2026.
RUN_INVOICES = [
    ("INV-7321", "VEN-501", "BW-88310", 28, 18240.00, "ENT-1", "steel sheet, 2 mm, mixed lots", ("EMP-3021", "EMP-3020"), "PO-7112", "GR-7212", -1, None),
    ("INV-7322", "VEN-511", "VE-51904", 9, 12500.00, "ENT-1", "control panels and cable", ("EMP-3022", "EMP-3020"), "PO-7113", "GR-7213", -1, None),
    ("INV-7323", "VEN-519", "FF-23077", 31, 7860.00, "ENT-2", "road freight, {month} deliveries", ("EMP-3034", "EMP-3033"), "PO-7114", "GR-7214", -1, None),
    ("INV-7324", "VEN-504", "OC-60115", 44, 286400.00, "ENT-1", "brass valve body castings, annual lot", ("EMP-3021", "EMP-3001"), "PO-7115", "GR-7215", -1, None),
    ("INV-7326", "VEN-514", "AFL-6610", 29, 9450.00, "ENT-2", "truck leasing, {month}", ("EMP-3037", "EMP-3033"), "PO-7116", "GR-7216", -1, None),
    ("INV-7325", "VEN-505", "PC-30412", 22, 9875.00, "ENT-1", "zinc plating, batch 44", ("EMP-3022", "EMP-3020"), "PO-7117", "GR-7217", None, None),
    ("INV-7329", "VEN-509", "TM-11873", 12, 4300.00, "ENT-1", "press maintenance visit", ("EMP-3031", "EMP-3030"), "PO-7118", "GR-7218", None, None),
    ("INV-7330", "VEN-517", "DR-40958", 9, 3960.00, "ENT-2", "racking repair bays", ("EMP-3034", "EMP-3033"), "PO-7119", "GR-7219", None, None),
    ("INV-7328", "VEN-503", "HP-40102", 25, 42000.00, "ENT-1", "pipe blanks, 80 mm, annual lot", ("EMP-3021", "EMP-3023"), "PO-7120", "GR-7220", -3, None),
    ("INV-7331", "VEN-506", "QT-3271", 57, 54000.00, "ENT-1", "blanking die set", ("EMP-3030", "EMP-3023"), "PO-7121", "GR-7221", -3, None),
    ("INV-7332", "VEN-520", "GP-7731", 6, 4400.00, "ENT-2", "wooden pallets, 400", ("EMP-3034", "EMP-3033"), "PO-7122", "GR-7222", -3, None),
    ("INV-7333", "VEN-508", "SG-90561", 27, 3150.00, "ENT-1", "welding gas cylinders", ("EMP-3022", "EMP-3020"), "PO-7123", "GR-7223", -3, None),
    ("INV-7334", "VEN-523", "IM-27118", 4, 98500.00, "ENT-1", "annual insurance of the group", None, None, None, -3, "CC-102"),
    ("INV-7335", "VEN-526", "IIT-7702", 34, 250000.00, "ENT-2", "warehouse system project, milestone 2", ("EMP-3018", "EMP-3001"), "PO-7124", "GR-7224", 4, None),
    ("INV-7336", "VEN-513", "YL-4418", 34, 6720.00, "ENT-1", "press oils and greases", ("EMP-3031", "EMP-3020"), "PO-7125", "GR-7225", 4, None),
    ("INV-7337", "VEN-525", "HO-99102", 34, 1180.00, "ENT-1", "stationery, quarter {quarter}", ("EMP-3057", "EMP-3020"), "PO-7126", "GR-7226", 4, None),
    ("INV-7311", "VEN-512", "WF-10482", 50, 6944.00, "ENT-1", None, None, "PO-7103", None, 6, None),
    ("INV-7314", "VEN-521", "NPW-10-5521", 20, 23016.00, "ENT-1", "electricity, {before}", None, None, None, 6, "CC-109"),
    ("INV-7338", "VEN-502", "CF-77214", 36, 14506.00, "ENT-1", "bolts, nuts and washers, mixed", ("EMP-3021", "EMP-3020"), "PO-7127", "GR-7227", 6, None),
    ("INV-7339", "VEN-522", "FRE-Q4-031", 13, 120000.00, "ENT-2", "warehouse rent, quarter", None, None, None, 6, "CC-115"),
    ("INV-7342", "VEN-515", "BT-3390", 41, 5400.00, "ENT-2", "truck tyres, 12", ("EMP-3037", "EMP-3036"), "PO-7128", "GR-7228", 11, None),
    ("INV-7344", "VEN-510", "UW-6127", 41, 2860.00, "ENT-1", "protective clothing", ("EMP-3029", "EMP-3028"), "PO-7129", "GR-7229", 11, None),
    ("INV-7345", "VEN-528", "LT-80211", 41, 940.00, "ENT-1", "data lines, {month}", ("EMP-3019", "EMP-3018"), "PO-7130", "GR-7230", 11, None),
]
SITES = {"ENT-1": "Northgate", "ENT-2": "Ferry Row", "ENT-3": "Port Ilvane"}
RECEIVERS = {"ENT-1": "EMP-3029", "ENT-2": "EMP-3034", "ENT-3": "EMP-3055"}
NON_PO_APPROVERS = {"CC-102": "EMP-3001", "CC-109": "EMP-3023", "CC-115": "EMP-3032"}


def case_records(today: date) -> tuple[dict, dict, dict]:
    pos, grs, invs = {}, {}, {}

    def add(table, rec):
        table[rec["id"]] = rec

    # INV-7301: a price exactly 2.0% above and a quantity exactly at the allowed figure; neither is over
    add(pos, po(today, "PO-7101", "ENT-1", "VEN-503", "EMP-3021", 30, "EMP-3020", 29,
                [line(1, "pipe couplings 50 mm", 500, 4.00), line(2, "flange plates", 200, 12.50)]))
    add(grs, gr(today, "GR-7201", "PO-7101", 10, "Northgate", [(1, 500), (2, 200)], "EMP-3029"))
    add(invs, invoice(today, "INV-7301", "VEN-503", "HP-40117", 8, "ENT-1", "PO-7101",
                      [line(1, "pipe couplings 50 mm", 500, 4.08, 1), line(2, "flange plates", 204, 12.50, 2)], received=7))
    # INV-7302: a price over, a quantity over, a line not on the PO, the tax short. In the first days of a quarter the goods and
    # the invoice come in on its first day, so that the scorecard of the quarter before does not count them
    into = (today - date(today.year, 3 * ((today.month - 1) // 3) + 1, 1)).days
    add(pos, po(today, "PO-7102", "ENT-2", "VEN-507", "EMP-3034", 25, "EMP-3033", 24,
                [line(1, "cartons", 1200, 1.60), line(2, "rolls of pallet wrap", 300, 9.00)]))
    add(grs, gr(today, "GR-7202", "PO-7102", min(12, into), "Ferry Row", [(1, 1200), (2, 250)], "EMP-3034"))
    add(invs, invoice(today, "INV-7302", "VEN-507", "RP-2209", min(10, into), "ENT-2", "PO-7102",
                      [line(1, "cartons", 1200, 1.64, 1), line(2, "rolls of pallet wrap", 300, 9.00, 2),
                       line(3, "delivery charge", 1, 180.00, None)], received=min(9, into), tax=560.16))
    # INV-7303: the same vendor invoice number already paid, a possible duplicate on hold, an approver over the limit
    add(pos, po(today, "PO-7103", "ENT-1", "VEN-512", "EMP-3022", 70, "EMP-3025", 69, [line(1, "forged brackets", 400, 15.50)]))
    add(grs, gr(today, "GR-7203", "PO-7103", 55, "Northgate", [(1, 400)], "EMP-3029"))
    add(invs, invoice(today, "INV-7303", "VEN-512", "WF-10482", 50, "ENT-1", "PO-7103",
                      [line(1, "forged brackets", 400, 15.50, 1)], received=5))
    add(invs, invoice(today, "INV-7312", "VEN-512", "WF-10428", 50, "ENT-1", None, [line(1, "forged brackets", 400, 15.50)],
                      received=3, entered=3, state="on hold",
                      description="Forged brackets. The invoice names no purchase order."))
    # INV-7304: no purchase order, and business advice is not on the non-PO list
    advice = f"advice on service pricing, {month_name(d_ago(today, 9))}"
    add(invs, invoice(today, "INV-7304", "VEN-532", "PV-0931", 9, "ENT-3", None,
                      [line(1, advice, 1, 8500.00)], received=8, cost_centre="CC-127",
                      contact="EMP-3054", description=advice))
    # INV-7305: the goods receipt and the vendor's delivery note give different quantities
    add(pos, po(today, "PO-7105", "ENT-2", "VEN-520", "EMP-3034", 20, "EMP-3033", 19, [line(1, "pallets", 500, 11.00)]))
    add(grs, gr(today, "GR-7205", "PO-7105", 8, "Ferry Row", [(1, 480)], "EMP-3034"))
    add(invs, invoice(today, "INV-7305", "VEN-520", "GP-7720", 7, "ENT-2", "PO-7105", [line(1, "pallets", 500, 11.00, 1)],
                      received=6, delivery_notes=[{"id": "DN-55812", "signed_for": "the warehouse at Ferry Row",
                                                   "signed_on": d_ago(today, 8), "site": "Ferry Row",
                                                   "lines": [{"po_line": 1, "item": "pallets", "quantity": 500}]}]))
    # INV-7306: an advance invoice, nothing received; the rules hold nothing on it
    add(pos, po(today, "PO-7106", "ENT-1", "VEN-506", "EMP-3030", 15, "EMP-3023", 14,
                [line(1, "progressive press die", 1, 48000.00)]))
    add(invs, invoice(today, "INV-7306", "VEN-506", "QT-3305", 4, "ENT-1", "PO-7106",
                      [line(1, "advance payment, 30% of PO-7106 line 1, as the order confirmation states", 1, 14400.00, 1)],
                      received=3, advance=True,
                      description="advance payment, 30% of PO-7106 line 1, as the order confirmation states"))

    # INV-7313 and INV-7315: matched invoices already approved, on PO-7111, for the month of INV-7315 and the one before
    this_month = f"site security, {month_name(d_ago(today, 2))}"
    month_before = f"site security, {month_name(month_back(today - timedelta(days=2), 1))}"
    add(pos, po(today, "PO-7111", "ENT-1", "VEN-530", "EMP-3057", 40, "EMP-3020", 39,
                [line(1, month_before, 1, 3200.00), line(2, this_month, 1, 3200.00)]))
    add(grs, gr(today, "GR-7211", "PO-7111", 2, "Northgate", [(1, 1), (2, 1)], "EMP-3057"))
    add(invs, invoice(today, "INV-7313", "VEN-530", "NS-2210", 25, "ENT-1", "PO-7111",
                      [line(1, month_before, 1, 3200.00, 1)], state="approved", approved_by="EMP-3004", approved_day=20))
    add(invs, invoice(today, "INV-7315", "VEN-530", "NS-2251", 2, "ENT-1", "PO-7111",
                      [line(1, this_month, 1, 3200.00, 2)], state="approved", approved_by="EMP-3005", approved_day=1))

    # the invoices of the payment runs
    for iid, vendor, number, dated, gross, ent, item, people, po_id, gr_id, run_day, cc in RUN_INVOICES:
        paid = run_day is not None and run_day > 0
        state = "paid" if paid else "approved"
        run = run_id(today, run_day) if paid else None
        if iid == "INV-7311":
            add(invs, invoice(today, iid, vendor, number, dated, ent, po_id, [line(1, "forged brackets", 400, 15.50, 1)],
                              received=dated - 2, state=state, approved_by="EMP-3005", approved_day=10, paid_in_run=run))
            continue
        if iid == "INV-7325":
            dated = TERMS[vendor]["net_days"] - days_between(today.isoformat(), add_working_days(today.isoformat(), 6))
        day = today - timedelta(days=dated)
        item = item.format(month=month_name(day.isoformat()), before=month_name(month_back(day, 1)),
                           quarter=("one", "two", "three", "four")[(day.month - 1) // 3])
        net = net_for_gross(gross)
        if people is None:
            add(invs, invoice(today, iid, vendor, number, dated, ent, None, [line(1, item, 1, net)], state=state,
                              approved_by=NON_PO_APPROVERS[cc], approved_day=max(dated - 3, 1), paid_in_run=run,
                              cost_centre=cc, description=item))
            continue
        requester, approver = people
        add(pos, po(today, po_id, ent, vendor, requester, dated + 16, approver, dated + 15, [line(1, item, 1, net)]))
        add(grs, gr(today, gr_id, po_id, dated + 2, SITES[ent], [(1, 1)], RECEIVERS[ent]))
        add(invs, invoice(today, iid, vendor, number, dated, ent, po_id, [line(1, item, 1, net, 1)], state=state,
                          approved_by="EMP-3004", approved_day=max(dated - 3, 1), paid_in_run=run))
    # INV-7327: the same vendor invoice number entered again from the vendor's reminder, approved, in the run of day -1
    first = invs["INV-7326"]
    add(invs, {**invoice(today, "INV-7327", "VEN-514", "AFL-6610", 29, "ENT-2", "PO-7116",
                         [dict(x) for x in first["lines"]], received=3, entered=3, state="approved", approved_by="EMP-3005",
                         approved_day=2), "description": "entered from the vendor's reminder"})
    # INV-7343: an open credit note from Barrowfield Tyres, not in a run
    cn = net_for_gross(1200.00)
    add(invs, invoice(today, "INV-7343", "VEN-515", "BT-CN-0417", 20, "ENT-2", "PO-7128",
                      [line(1, "credit for two tyres returned", 1, -cn, 1)], state="approved", approved_by="EMP-3004",
                      approved_day=18, kind="credit note", description="credit for two tyres returned"))
    return pos, grs, invs


def build_invoices(today: date) -> dict:
    pos, grs, invs = case_records(today)
    return {"ap_purchase_orders": pos, "ap_goods_receipts": grs, "ap_invoices": invs,
            "ap_rules": {rid: {"id": rid, "text": text} for rid, text in AP_RULES}}


# ------------------------------------------------------------------ the arrival: a vendor invoice received
# vendor, item, quantity, PO unit price, invoiced unit price, an extra line not on the PO (item, amount) or None
INVOICE_TEMPLATES = [
    ("matched", 200, 6.50, 6.50, None),
    ("price over", 120, 25.00, 25.60, None),
    ("line not on the PO", 300, 3.20, 3.20, ("handling charge", 95.00)),
]
ARRIVAL_VENDORS = [("VEN-502", "hex bolts M12"), ("VEN-508", "argon cylinders"), ("VEN-510", "safety boots"),
                   ("VEN-513", "cutting oil drums"), ("VEN-539", "torque wrenches")]


def vendor_invoice(store, n: int):
    today = store.settings.company_today
    d = store.data
    invs = d.setdefault("ap_invoices", {})
    pos = d.setdefault("ap_purchase_orders", {})
    grs = d.setdefault("ap_goods_receipts", {})
    _, qty, po_price, inv_price, extra = INVOICE_TEMPLATES[n % len(INVOICE_TEMPLATES)]
    vendor, item = ARRIVAL_VENDORS[n % len(ARRIVAL_VENDORS)]
    qty += n // (len(INVOICE_TEMPLATES) * len(ARRIVAL_VENDORS))  # one more each round, so no two of a vendor have one gross
    iid = store.next_free("vendor-invoice", 7370, invs, lambda k: f"INV-{k}")
    k = int(iid[4:]) - 7370
    pid = store.next_free("purchase-order", 7170, pos, lambda x: f"PO-{x}")
    gid = store.next_free("goods-receipt", 7270, grs, lambda x: f"GR-{x}")
    pos[pid] = po(today, pid, "ENT-1", vendor, "EMP-3021", 12, "EMP-3020", 11, [line(1, item, qty, po_price)])
    grs[gid] = gr(today, gid, pid, 3, "Northgate", [(1, qty)], "EMP-3029")
    lines = [line(1, item, qty, inv_price, 1)]
    if extra:
        lines.append(line(2, extra[0], 1, extra[1], None))
    invs[iid] = invoice(today, iid, vendor, f"AR-{5100 + k}", 1, "ENT-1", pid, lines, received=0)
    return iid, f"A vendor invoice was received: {iid} from {vendor} on {pid}. Match vendor invoice {iid}."
