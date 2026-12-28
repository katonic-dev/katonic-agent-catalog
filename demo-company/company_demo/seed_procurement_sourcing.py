"""Procurement, part 1 (group 1): the requisitions and sourcing desk.

Purchase requisitions (PRQ-) with the purchasing budget of each cost centre (PB-<cost centre>-<year>), the catalogue items
and contract price lines the requisitions read (CAT-8440 to CAT-8447, CPL-8540 to CPL-8542 under CTR-8640 and CTR-8641),
requests for quotation (RFQ-) with their quotes (QTE-), sole-source requests (SSR-), purchase order change requests (POC-)
with the vendor's delivery note one of them needs, and the rules PU-1 to PU-9, SO-1 to SO-9, SS-1 to SS-9 and CO-1 to CO-9.

Cases: PRQ-7601 to PRQ-7605, RFQ-7701 to RFQ-7706, SSR-7901 to SSR-7906, POC-8001 to POC-8006; the ids ending in 99 are
not held. Plain records: PRQ-7611 to PRQ-7625, RFQ-7711 with QTE-7831 to QTE-7833, SSR-7911 and SSR-7912, POC-8011.
The purchase orders, receipts and invoices of the change cases are payables records (seed_payables_procurement). Every
date is a day counted back from the company date. Arrivals take ids from 70 upward.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at, d_ago, d_ahead, long_date
from .seed_procurement_days import arrival_id

YEAR_RULES = [
    ("PU-1", "A line priced from a catalogue item or a contract price line is at most that price. A price equal to it is met; "
             "a price above it is not met, and the difference is named in USD a unit, in percent and on the line. A line "
             "with no catalogue item or contract price line held for its item is priced by quote, and the rule does not "
             "apply to it."),
    ("PU-2", "An item held on a contract price line is bought from that contract's supplier. A requisition for a contracted "
             "item from another supplier is not met."),
    ("PU-3", "The requisition total is at most the budget left on the cost centre for the year. A total equal to the budget "
             "left is within. Above it, the amount over is named."),
    ("PU-4", "The lines priced by quote, added up, need written quotes held on the requisition: up to and including USD "
             "5,000.00, one quote; above USD 5,000.00 up to and including USD 25,000.00, three quotes; above USD 25,000.00, a "
             "request for quotation run by a buyer under the SO rules. Lines priced from the catalogue or a contract need no "
             "quote."),
    ("PU-5", "The approver named holds, on the date submitted, a purchase order limit (AL-1 to AL-6, AL-8) of at least the "
             "requisition total. Above it, the amount over is named."),
    ("PU-6", "The approver named is not the requester and is in the requester's management line (the manager or above). An "
             "approver who is the requester, or who is outside the management line, is named as a control point."),
    ("PU-7", "Two or more requisitions from the same cost centre to the same supplier, submitted in the 14 calendar days up "
             "to and including this one's date (this one included), each USD 5,000.00 or less and together above USD "
             "5,000.00, are a split requisition. It is named as a control point, with each requisition and the total "
             "together."),
    ("PU-8", "The supplier proposed is a vendor in the register. A supplier not held goes to the supplier desk before a "
             "purchase order is raised."),
    ("PU-9", "These rules cover a purchase priced in full on the requisition. A charge that recurs (a subscription or hire by "
             "the month): the rules hold nothing on whether one period or the whole term counts, and the system gives every "
             "figure both ways."),
    ("SO-1", "A quote is in time when it is received by the closing date and time. A quote received exactly at the closing "
             "time is in time. A quote received after it is not scored and is named as a control point, with its time, the "
             "minutes after the closing time and its total."),
    ("SO-2", "A quote is compliant when it quotes every line of the request in the full quantity and meets each mandatory "
             "requirement the request names. A quote that is not compliant is not scored; the line or requirement it misses "
             "is named."),
    ("SO-3", "An award needs the number of compliant quotes in time the request names (three unless it names another). "
             "Exactly that number is reached. Fewer: no award, and the request goes back to the buyer to invite more "
             "suppliers."),
    ("SO-4", "Price score: the lowest total of the compliant quotes in time, divided by the quote's total, times 100."),
    ("SO-5", "Delivery score: the shortest lead time of the compliant quotes in time, divided by the quote's lead time, times "
             "100. Quality and any other criterion: the panel's score from 0 to 100 as recorded on the evaluation sheet."),
    ("SO-6", "Weighted score: each criterion's score, rounded to two decimals, times its weight, divided by 100, added up and "
             "rounded to two decimals. The award recommended is the compliant quote in time with the highest weighted "
             "score; a tie goes to the lower total."),
    ("SO-7", "A quote is scored only from a vendor in the register or a prospective supplier whose onboarding check is "
             "passed."),
    ("SO-8", "Where two records of a quote give different figures (the supplier portal entry and the quote document), both "
             "stand, and the system works out every score each way."),
    ("SO-9", "These rules cover a fixed price for the request's lines. A quote whose price may change after the award (tied "
             "to an index, or left open), or that offers another item: the rules hold nothing on scoring it, and the system "
             "works out the scores with it at its price today and without it."),
    ("SS-1", "A sole-source request gives one of four reasons: the supplier is the sole maker or holds the rights; the goods "
             "must fit equipment already installed; an urgent need; continuation of work under way with the same supplier."),
    ("SS-2", "Each reason needs its evidence. Sole maker or rights: the maker's letter naming the supplier as the only source, "
             "dated 365 days or fewer before the request (365 days is within). Fit: the equipment named and the maker's "
             "statement that only those parts fit. Urgent need: an incident record (a breakdown, damage or a safety order) "
             "dated 10 calendar days or fewer before the request (10 days is within). Continuation: a purchase order or "
             "contract held with the same supplier for the earlier stage, open, with its work not yet received in full."),
    ("SS-3", "Every reason except an urgent need needs a market check recorded by a buyer: at least two other suppliers "
             "asked, by name, each with its answer, and the date."),
    ("SS-4", "The value over the whole term is at most USD 100,000.00; for an urgent need, at most USD 25,000.00. A value "
             "equal to the limit is within. Above it, the purchase goes to a request for quotation under the SO rules, and "
             "the amount over is named."),
    ("SS-5", "The market check is recorded by a buyer who is not the requester, and the requester is not the category "
             "manager who decides. Either is named as a control point."),
    ("SS-6", "Where a sole source to the same supplier was approved in the 24 months up to the request, the earlier ones and "
             "this one are added up. Together above USD 100,000.00 is named as a control point, with each request, its date "
             "and its value. A total equal to USD 100,000.00 is not above."),
    ("SS-7", "The supplier is a vendor in the register, or a prospective supplier whose onboarding check is passed. Any other "
             "supplier goes to the supplier desk first."),
    ("SS-8", "Where two records give the value or a date a rule turns on, both stand, and the system works out the rule each "
             "way."),
    ("SS-9", "These rules cover the four reasons of SS-1. Any other reason: the rules hold nothing, and the evidence of SS-2 "
             "cannot be applied."),
    ("CO-1", "A change request names lines of the order and, for each, a new unit price, a new quantity, a new delivery date, "
             "or a new line. The system works out each line's value before and after and the order's total after the "
             "change."),
    ("CO-2", "The cumulative change is the order's total after this change, less its total as first approved, in USD and in "
             "percent of the total as first approved. Changes already approved count; changes not yet decided do not. A "
             "delivery date counts nothing."),
    ("CO-3", "A cumulative increase of more than 10.0%, or of more than USD 10,000.00, needs re-approval by the approver "
             "named, who holds a purchase order limit (AL-1 to AL-6, AL-8) of at least the order's total after the change. "
             "Exactly 10.0%, or exactly USD 10,000.00, is not more. At or under both, the buyer decides. A decrease never "
             "needs re-approval."),
    ("CO-4", "A quantity is not set below the quantity received on the line. A new unit price applies only to the quantity "
             "not yet received; a price change on a quantity already received or invoiced is not met, and a return or a "
             "credit note is the route."),
    ("CO-5", "The person who decides the change (the buyer at or under the threshold, the approver named above it) is not the "
             "person who requested it. A change requested by the person who decides it is named as a control point."),
    ("CO-6", "On an order raised from an award, a change that takes the order's total above the total of the next-ranked "
             "compliant quote in time is named as a control point, with both figures."),
    ("CO-7", "On a line priced from a contract price line, a new unit price above the contract price is not met."),
    ("CO-8", "Where two records give a line's quantity received (the goods receipt and the vendor's delivery note), both "
             "stand, and the system works out CO-4 each way."),
    ("CO-9", "These rules cover a change of unit price, quantity, delivery date or a new line. A change of anything else (the "
             "vendor, the entity, the currency, a cancellation charge): the rules hold nothing."),
]


# ------------------------------------------------------------------ catalogue, contracts, budgets
def catalogue(today: date) -> tuple[dict, dict, dict]:
    contracts = {
        "CTR-8640": {"id": "CTR-8640", "title": "Lubricants supply", "vendor_id": "VEN-513", "starts_on": d_ago(today, 884),
                     "renewed_on": None, "ends_on": d_ahead(today, 210), "owner_id": "EMP-3300"},
        "CTR-8641": {"id": "CTR-8641", "title": "Installation spares", "vendor_id": "VEN-537", "starts_on": d_ago(today, 750),
                     "renewed_on": d_ago(today, 20), "ends_on": d_ahead(today, 345), "owner_id": "EMP-3300"},
    }
    cpl = {}
    for lid, ctr, item, unit, price in (("CPL-8540", "CTR-8640", "hydraulic oil ISO 46, 20 litre drum", "drum", 86.00),
                                        ("CPL-8541", "CTR-8640", "grease cartridge, 400 g", "cartridge", 6.50),
                                        ("CPL-8542", "CTR-8641", "isolation valve 22 mm", "valve", 13.60)):
        c = contracts[ctr]
        since = c["renewed_on"] or d_ago(today, 155)  # the day the price in force was agreed
        cpl[lid] = {"id": lid, "contract_id": ctr, "item": item, "vendor_id": c["vendor_id"], "price": price, "unit": unit,
                    "valid_from": since, "valid_to": c["ends_on"], "created_on": since, "created_by": "EMP-3300" if ctr == "CTR-8640" else "EMP-3301"}
    cat = {}
    for cid, item, vendor, unit, price in (("CAT-8440", "beam lock pins, box of 50", "VEN-517", "box", 18.00),
                                           ("CAT-8441", "isolation valve 22 mm", "VEN-537", "valve", 14.20),
                                           ("CAT-8445", "copier paper, box of 5 reams", "VEN-525", "box", 24.00),
                                           ("CAT-8446", "torque wrench 40 to 200 Nm", "VEN-539", "wrench", 140.00),
                                           ("CAT-8447", "lifting sling 2 t, 2 m", "VEN-538", "sling", 36.00)):
        cat[cid] = {"id": cid, "item": item, "vendor_id": vendor, "price": price, "unit": unit}
    return cat, cpl, contracts


CASE_BUDGETS = {"CC-113": (180000.00, 21500.00, 153500.00), "CC-115": (240000.00, 38400.00, 186250.00),
                "CC-109": (160000.00, 12300.00, 131900.00), "CC-123": (120000.00, 18000.00, 88600.00),
                "CC-105": (150000.00, 22000.00, 117400.00)}


def budgets(today: date, oldest: str) -> dict:
    """The budgets of the company's year and, in the first weeks of a year, of the year of the oldest requisition held."""
    out = {}
    for year in range(int(oldest[:4]), today.year + 1):
        for n in range(101, 131):
            cc = f"CC-{n}"
            budget, committed, spent = CASE_BUDGETS.get(cc, (90000.00 + 5000.00 * (n % 7), 6000.00 + 750.00 * (n % 5),
                                                              52000.00 + 1500.00 * (n % 9)))
            bid = f"PB-{cc}-{year}"
            out[bid] = {"id": bid, "cost_centre_id": cc, "year": year, "budget": budget, "committed": committed,
                        "spent": spent, "spent_means": "invoiced",
                        "committed_means": "open purchase orders not yet invoiced, and approved requisitions not yet ordered"}
    return out


# ------------------------------------------------------------------ requisitions
def rq_line(no, item, quantity, unit, unit_price, catalogue_item_id=None, contract_price_line_id=None, recurring=None) -> dict:
    return {"line": no, "item": item, "catalogue_item_id": catalogue_item_id, "contract_price_line_id": contract_price_line_id,
            "quantity": quantity, "unit": unit, "unit_price": unit_price, "recurring": recurring}


def requisition(today, rid, requester, cc, entity, submitted, approver, supplier, reason, lines, quotes=(), state="submitted",
                approved_by=None, approved_day=None, po_id=None, rfq_id=None) -> dict:
    return {"id": rid, "requester_id": requester, "cost_centre_id": cc, "entity_id": entity,
            "submitted_at": at(today, *submitted), "approver_id": approver, "supplier_id": supplier, "reason": reason,
            "lines": lines, "quotes": [{"reference": r, "supplier_id": s, "dated": d_ago(today, day)} for r, s, day in quotes],
            "state": state, "approved_by": approved_by,
            "approved_on": d_ago(today, approved_day) if approved_day is not None else None, "po_id": po_id, "rfq_id": rfq_id}


# plain requisitions approved and ordered, each on a plain purchase order of finance: id, order, cost centre
PLAIN_ORDERED = [("PRQ-7611", "PO-7118", "CC-113"), ("PRQ-7612", "PO-7122", "CC-115"), ("PRQ-7614", "PO-7129", "CC-111"),
                 ("PRQ-7615", "PO-7130", "CC-105"), ("PRQ-7616", "PO-7123", "CC-107"), ("PRQ-7617", "PO-7126", "CC-129"),
                 ("PRQ-7618", "PO-7127", "CC-107"), ("PRQ-7619", "PO-7128", "CC-117"), ("PRQ-7620", "PO-7116", "CC-117")]
# the two more quotes of a plain requisition above USD 5,000.00 (PU-4)
MORE_QUOTES = {"PRQ-7618": ("VEN-503", "VEN-537"), "PRQ-7620": ("VEN-536", "VEN-562")}

# requisitions passed to a buyer for a request for quotation: id, requester, cost centre, entity, approver, day, item, qty,
# unit, estimated unit price, request
PLAIN_FOR_RFQ = [
    ("PRQ-7621", "EMP-3025", "CC-109", "ENT-1", "EMP-3024", 22, "bright mild steel bar, 25 mm", 40, "tonne", 1150.00, "RFQ-7701"),
    ("PRQ-7622", "EMP-3034", "CC-115", "ENT-2", "EMP-3032", 25, "counterbalance forklift truck, hire for 12 months", 6, "truck",
     8000.00, "RFQ-7702"),
    ("PRQ-7623", "EMP-3035", "CC-116", "ENT-2", "EMP-3032", 26, "double-wall cartons, three sizes", 60000, "carton", 0.78,
     "RFQ-7703"),
    ("PRQ-7624", "EMP-3025", "CC-109", "ENT-1", "EMP-3024", 23, "coveralls, set", 1500, "set", 22.00, "RFQ-7704"),
    ("PRQ-7625", "EMP-3025", "CC-109", "ENT-1", "EMP-3023", 29, "forged brackets", 12000, "bracket", 15.80, "RFQ-7705"),
]


def requisitions(today: date) -> dict:
    from .seed_payables_invoices import case_records

    out = {}

    def add(rec):
        out[rec["id"]] = rec

    add(requisition(today, "PRQ-7601", "EMP-3031", "CC-113", "ENT-1", (1, "09:10"), "EMP-3030", "VEN-513",
                    "Hydraulic oil and grease for the plant maintenance stock.",
                    [rq_line(1, "hydraulic oil ISO 46, 20 litre drum", 40, "drum", 86.00, contract_price_line_id="CPL-8540"),
                     rq_line(2, "grease cartridge, 400 g", 240, "cartridge", 6.50, contract_price_line_id="CPL-8541")]))
    add(requisition(today, "PRQ-7602", "EMP-3034", "CC-115", "ENT-2", (2, "10:30"), "EMP-3033", "VEN-517",
                    "Racking for the new returns aisle at Ferry Row.",
                    [rq_line(1, "pallet racking bay, 3 m beam, 4 levels", 6, "bay", 1450.00),
                     rq_line(2, "beam lock pins, box of 50", 4, "box", 22.50, catalogue_item_id="CAT-8440")],
                    quotes=[("DR-Q-5512", "VEN-517", 9)]))
    add(requisition(today, "PRQ-7603", "EMP-3025", "CC-109", "ENT-1", (2, "11:15"), "EMP-3025", "VEN-510",
                    "Gloves and safety glasses for the press shop.",
                    [rq_line(1, "cut-resistant gloves, pair", 600, "pair", 4.80),
                     rq_line(2, "safety glasses, pair", 160, "pair", 12.00)],
                    quotes=[("UW-Q-2231", "VEN-510", 4)]))
    add(requisition(today, "PRQ-7604", "EMP-3047", "CC-123", "ENT-3", (1, "13:40"), "EMP-3046", "VEN-537",
                    "Isolation valves for the installation crews' van stock.",
                    [rq_line(1, "isolation valve 22 mm", 300, "valve", 14.00, catalogue_item_id="CAT-8441")]))
    add(requisition(today, "PRQ-7605", "EMP-3019", "CC-105", "ENT-1", (3, "15:05"), "EMP-3018", "VEN-527",
                    "Remote support software for the IT service desk.",
                    [rq_line(1, "remote support software, 40 users, monthly subscription for 24 months", 40, "user a month",
                             22.50, recurring={"period": "month", "term_months": 24})],
                    quotes=[("KS-Q-0871", "VEN-527", 6)]))
    add(requisition(today, "PRQ-7613", "EMP-3025", "CC-109", "ENT-1", (6, "14:20"), "EMP-3024", "VEN-510",
                    "Gloves and hi-vis vests for the press shop.",
                    [rq_line(1, "cut-resistant gloves, pair", 500, "pair", 4.80),
                     rq_line(2, "hi-vis vest", 125, "vest", 18.00)],
                    quotes=[("UW-Q-2198", "VEN-510", 8)], state="approved", approved_by="EMP-3024", approved_day=5))
    pos = case_records(today)[0]
    for rid, pid, cc in PLAIN_ORDERED:
        o = pos[pid]
        raised = (today - date.fromisoformat(o["raised_on"])).days
        add(requisition(today, rid, o["requester_id"], cc, o["entity_id"], (raised + 3, "10:00"), o["approver_id"],
                        o["vendor_id"], f"{o['lines'][0]['item'].capitalize()}.",
                        [rq_line(1, o["lines"][0]["item"], 1, "lot", o["lines"][0]["unit_price"])],
                        quotes=[(f"{v[4:]}-Q-{rid[4:]}", v, raised + 6)
                                for v in (o["vendor_id"], *MORE_QUOTES.get(rid, ()))], state="ordered",
                        approved_by=o["approver_id"], approved_day=raised + 1, po_id=pid))
    for rid, requester, cc, ent, approver, day, item, qty, unit, price, rfq in PLAIN_FOR_RFQ:
        add(requisition(today, rid, requester, cc, ent, (day, "09:30"), approver, None,
                        "Above USD 25,000.00: passed to a buyer for a request for quotation.",
                        [rq_line(1, item, qty, unit, price)], state="passed to a buyer", approved_by=approver,
                        approved_day=day - 1, rfq_id=rfq))
    return out


# ------------------------------------------------------------------ requests for quotation and quotes
def rfq(today, rid, entity, prq, title, cm, buyer, issued, closes, invited, lines, mandatory, criteria, needed=3,
        state="closed") -> dict:
    return {"id": rid, "entity_id": entity, "requisition_id": prq, "title": title, "category_manager_id": cm,
            "buyer_id": buyer, "issued_on": d_ago(today, issued), "closes_at": at(today, *closes), "suppliers_invited": invited,
            "lines": [{"line": i + 1, "item": item, "quantity": qty, "unit": unit} for i, (item, qty, unit) in enumerate(lines)],
            "mandatory_requirements": mandatory, "criteria": [{"criterion": k, "weight": w} for k, w in criteria],
            "compliant_quotes_needed": needed, "state": state, "award": None, "po_id": None}


def quote(today, qid, rid, vendor, received, lines, total, lead=None, quality=None, met=None, basis="fixed",
          price_terms=None, records=None, offers_other_item=False) -> dict:
    return {"id": qid, "rfq_id": rid, "vendor_id": vendor, "received_at": at(today, *received),
            "lines": [{"line": n, "quantity": q, "unit_price": p} for n, q, p in lines], "total": total,
            "lead_time_days": lead, "price_basis": basis, "price_terms": price_terms or "a fixed price for the lines quoted",
            "offers_another_item": offers_other_item, "requirements_met": met or {},
            "panel_scores": ({"quality": quality} if quality is not None else {}), "records": records or []}


def sourcing_requests(today: date) -> tuple[dict, dict]:
    rfqs, quotes = {}, {}

    def add_r(rec):
        rfqs[rec["id"]] = rec

    def add_q(rec):
        quotes[rec["id"]] = rec

    cert = "a mill certificate with each lot"
    add_r(rfq(today, "RFQ-7701", "ENT-1", "PRQ-7621", "bright mild steel bar, 25 mm, 40 tonnes", "EMP-3300", "EMP-3021", 17,
              (3, "12:00"), ["VEN-501", "VEN-560", "VEN-561"], [("bright mild steel bar, 25 mm", 40, "tonne")], [cert],
              [("price", 60), ("delivery", 20), ("quality", 20)]))
    add_q(quote(today, "QTE-7803", "RFQ-7701", "VEN-561", (5, "09:45"), [(1, 40, 1130.00)], 45200.00, 8, 75, {cert: True}))
    add_q(quote(today, "QTE-7801", "RFQ-7701", "VEN-501", (4, "15:20"), [(1, 40, 1160.00)], 46400.00, 10, 80, {cert: True}))
    add_q(quote(today, "QTE-7802", "RFQ-7701", "VEN-560", (3, "12:00"), [(1, 40, 1100.00)], 44000.00, 14, 70, {cert: True}))

    exam = "a current thorough examination certificate for each truck"
    add_r(rfq(today, "RFQ-7702", "ENT-2", "PRQ-7622", "forklift hire, 6 counterbalance trucks for 12 months", "EMP-3301",
              "EMP-3302", 20, (6, "12:00"), ["VEN-518", "VEN-562", "VEN-563"],
              [("counterbalance forklift truck, hire for 12 months", 6, "truck")], [exam], [("price", 70), ("quality", 30)]))
    month = "a fixed price a truck a month for 12 months"
    add_q(quote(today, "QTE-7806", "RFQ-7702", "VEN-563", (6, "11:05"), [(1, 6, 687.50)], 49500.00, None, 85, {exam: True},
                price_terms=month))
    add_q(quote(today, "QTE-7805", "RFQ-7702", "VEN-562", (7, "16:30"), [(1, 5, 756.00)], 45360.00, None, 80, {exam: True},
                price_terms=month))
    add_q(quote(today, "QTE-7804", "RFQ-7702", "VEN-518", (8, "10:00"), [(1, 6, 660.00)], 47520.00, None, 72, {exam: True},
                price_terms=month))

    add_r(rfq(today, "RFQ-7703", "ENT-2", "PRQ-7623", "double-wall cartons, three sizes, 60,000 for the year", "EMP-3300",
              "EMP-3021", 21, (7, "12:00"), ["VEN-507", "VEN-564", "VEN-565", "VEN-566"],
              [("double-wall carton, small", 30000, "carton"), ("double-wall carton, medium", 20000, "carton"),
               ("double-wall carton, large", 10000, "carton")], [], [("price", 70), ("quality", 30)]))
    add_q(quote(today, "QTE-7809", "RFQ-7703", "VEN-565", (7, "11:50"), [(1, 30000, 0.62), (2, 20000, 0.81), (3, 10000, 1.29)],
                47700.00, None, 80))
    add_q(quote(today, "QTE-7808", "RFQ-7703", "VEN-564", (8, "09:30"), [(1, 30000, 0.58), (2, 20000, 0.75), (3, 10000, 1.20)],
                44400.00, None, 74))
    add_q(quote(today, "QTE-7807", "RFQ-7703", "VEN-507", (9, "14:10"), [(1, 30000, 0.60), (2, 20000, 0.80), (3, 10000, 1.28)],
                46800.00, None, 78))
    add_q(quote(today, "QTE-7810", "RFQ-7703", "VEN-566", (7, "12:40"), [(1, 30000, 0.55), (2, 20000, 0.70), (3, 10000, 1.14)],
                41900.00, None, None))

    add_r(rfq(today, "RFQ-7704", "ENT-1", "PRQ-7624", "coveralls, 1,500 sets", "EMP-3301", "EMP-3302", 18, (4, "12:00"),
              ["VEN-510", "VEN-567", "VEN-568"], [("coveralls, set", 1500, "set")], [],
              [("price", 60), ("delivery", 10), ("quality", 30)]))
    add_q(quote(today, "QTE-7812", "RFQ-7704", "VEN-567", (4, "09:15"), [(1, 1500, 21.00)], 31500.00, 12, 86,
                records=[{"record": "the supplier portal entry", "unit_price": 21.00, "total": 31500.00},
                         {"record": "the quote document attached", "unit_price": 21.80, "total": 32700.00}]))
    add_q(quote(today, "QTE-7811", "RFQ-7704", "VEN-510", (5, "10:20"), [(1, 1500, 22.00)], 33000.00, 10, 82))
    add_q(quote(today, "QTE-7813", "RFQ-7704", "VEN-568", (6, "15:00"), [(1, 1500, 23.00)], 34500.00, 7, 84))

    add_r(rfq(today, "RFQ-7705", "ENT-1", "PRQ-7625", "forged brackets, 12,000 for the year", "EMP-3300", "EMP-3022", 24,
              (10, "12:00"), ["VEN-512", "VEN-569", "VEN-570"], [("forged bracket", 12000, "bracket")], [],
              [("price", 70), ("quality", 30)]))
    add_q(quote(today, "QTE-7815", "RFQ-7705", "VEN-569", (11, "14:00"), [(1, 12000, 15.90)], 190800.00, None, 84,
                price_terms="USD 15.90 each, fixed"))
    add_q(quote(today, "QTE-7814", "RFQ-7705", "VEN-512", (12, "10:30"), [(1, 12000, 15.50)], 186000.00, None, 76,
                price_terms="USD 15.50 each, fixed"))
    add_q(quote(today, "QTE-7816", "RFQ-7705", "VEN-570", (13, "16:00"), [(1, 12000, 14.80)], 177600.00, None, 80,
                basis="tied to an index",
                price_terms="USD 14.80 each, adjusted each quarter by the published steel bar index"))

    add_r(rfq(today, "RFQ-7706", "ENT-3", None, "safety harnesses, 120", "EMP-3301", "EMP-3302", 6, (-3, "12:00"),
              ["VEN-510", "VEN-538", "VEN-568"], [("safety harness, full body", 120, "harness")], [],
              [("price", 70), ("quality", 30)], state="open"))

    # the plain award behind PO-7163
    r = rfq(today, "RFQ-7711", "ENT-1", None, "steel pipe blanks 80 mm, 2,000", "EMP-3300", "EMP-3021", 90, (75, "12:00"),
            ["VEN-501", "VEN-503", "VEN-560"], [("steel pipe blank 80 mm", 2000, "blank")], [], [("price", 70), ("quality", 30)],
            state="awarded")
    r["award"] = {"quote_id": "QTE-7831", "vendor_id": "VEN-503", "value": 62000.00, "awarded_by": "Imelda Garrow",
                  "awarded_by_id": "EMP-3300", "awarded_on": d_ago(today, 60), "from_draft_version": None,
                  "notice": {"sent_on": d_ago(today, 60), "sent_by": "Imelda Garrow",
                             "text": f"Tarnwell Manufacturing, Northgate. {long_date(d_ago(today, 60))}. To Hesketh Pipe and "
                                     "Fitting (VEN-503). Award of request for quotation RFQ-7711: steel pipe blanks 80 mm, "
                                     "2,000, at USD 62,000.00, as your quote QTE-7831 states. Category manager, Tarnwell "
                                     "Manufacturing."}}
    r["po_id"] = "PO-7163"
    add_r(r)
    add_q(quote(today, "QTE-7831", "RFQ-7711", "VEN-503", (77, "10:00"), [(1, 2000, 31.00)], 62000.00, 14, 80))
    add_q(quote(today, "QTE-7832", "RFQ-7711", "VEN-501", (78, "11:00"), [(1, 2000, 31.70)], 63400.00, 14, 80))
    add_q(quote(today, "QTE-7833", "RFQ-7711", "VEN-560", (76, "09:00"), [(1, 2000, 33.05)], 66100.00, 14, 80))
    return rfqs, quotes


# ------------------------------------------------------------------ sole-source requests
REASONS = ("sole maker or rights", "fit with equipment installed", "urgent need", "continuation of work under way")


def sole_source(today, sid, requester, cc, submitted, cm, vendor, what, term, value, reason_kind, reason_given, evidence,
                market_check=None, value_records=None, state="submitted", approved_day=None) -> dict:
    return {"id": sid, "requester_id": requester, "cost_centre_id": cc, "submitted_at": at(today, *submitted),
            "category_manager_id": cm, "vendor_id": vendor, "what": what, "term": term, "value": value,
            "reason_ticked": reason_kind, "reason_given": reason_given, "evidence": evidence,
            "value_records": value_records or [{"record": "the request form", "value": value}],
            "market_check": market_check, "state": state,
            "approved_by": cm if state != "submitted" else None,
            "approved_on": d_ago(today, approved_day) if approved_day is not None else None}


def evidence(today, kind, reference, day=None, states="", **extra) -> dict:
    return {"kind": kind, "reference": reference, "dated": d_ago(today, day) if day is not None else None, "states": states,
            **extra}


def market_check(today, by, day, asked) -> dict:
    return {"recorded_by": by, "recorded_on": d_ago(today, day), "asked": [{"supplier": s, "answer": a} for s, a in asked]}


def sole_sources(today: date) -> dict:
    out = {}

    def add(rec):
        out[rec["id"]] = rec

    add(sole_source(today, "SSR-7901", "EMP-3030", "CC-114", (0, "08:40"), "EMP-3300", "VEN-506",
                    "rebuild of progressive press die PD-14 to its original drawings", "one-off", 100000.00,
                    "sole maker or rights", "Quarrington Tooling holds the drawings and rights of die PD-14.",
                    [evidence(today, "maker's letter", "QT-L-2025-118", 365,
                              "Quarrington Tooling holds the drawings and rights of die PD-14 and is the only source of its "
                              "rebuild.")],
                    market_check(today, "EMP-3022", 9, [("Ellerby Toolmakers", "declined, holds no drawings of die PD-14"),
                                                        ("Grantham Die Works", "declined, holds no drawings of die PD-14")])))
    add(sole_source(today, "SSR-7902", "EMP-3050", "CC-125", (3, "10:00"), "EMP-3301", "VEN-540",
                    "calibration gas kits and sensor heads for 14 Castleton CI-400 gas analysers", "12 months", 18600.00,
                    "fit with equipment installed", "Only Castleton parts fit the CI-400 analysers installed on site.",
                    [evidence(today, "equipment list", "FM-EQ-114", 4,
                              "14 CI-400 gas analysers with their serial numbers, CI4-20817 to CI4-20830.")]))
    add(sole_source(today, "SSR-7903", "EMP-3018", "CC-106", (2, "09:30"), "EMP-3301", "VEN-526",
                    "warehouse system project, stage 3: handheld scanner rollout at Ferry Row", "8 months", 164000.00,
                    "continuation of work under way", "Ingleby IT Services built stages 1 and 2 of the warehouse system.",
                    [evidence(today, "purchase order", "PO-7124", None, "the warehouse system project, milestone 2",
                              po_id="PO-7124")],
                    market_check(today, "EMP-3021", 6,
                                 [("Corbridge Systems", "declined to quote for a stage of another firm's system"),
                                  ("Halewood Data", "declined to quote for a stage of another firm's system")])))
    add(sole_source(today, "SSR-7904", "EMP-3033", "CC-115", (1, "08:15"), "EMP-3301", "VEN-517",
                    "repair of racking bays 14 to 16 after a forklift struck them", "one-off", 24800.00, "urgent need",
                    "The bays are taped off and unloaded until they are repaired.",
                    [evidence(today, "incident record", "WH-INC-0412", 5,
                              "A forklift struck racking bays 14 to 16. The bays are taped off and unloaded.")]))
    add(sole_source(today, "SSR-7905", "EMP-3024", "CC-109", (1, "11:20"), "EMP-3300", "VEN-509",
                    "rebuild of the press 2 clutch after it failed", "one-off", 23500.00, "urgent need",
                    "Press 2 is stopped until its clutch is rebuilt.",
                    [evidence(today, "incident record", "PB-2207", 2, "Breakdown report: the press 2 clutch failed.")],
                    value_records=[{"record": "the request form", "value": 23500.00},
                                   {"record": "the supplier's quote TMS-Q-3318", "value": 26320.00,
                                    "states": "the rebuild, parts and call-out"}]))
    add(sole_source(today, "SSR-7906", "EMP-3046", "CC-124", (2, "14:00"), "EMP-3301", "VEN-571",
                    "thermostatic radiator valves for the Orchard Lane Schools Trust (CUS-614) installation", "one-off",
                    31400.00, None, "the customer's contract names Pellow valves",
                    [evidence(today, "contract clause", "the customer's contract with CUS-614, clause 7.3", None,
                              "Radiator valves are to be of the Pellow make.")],
                    market_check(today, "EMP-3302", 3, [("Rosewarne Heating Supplies", "can supply an equivalent valve"),
                                                        ("Tregony Valves", "can supply an equivalent valve")])))
    add(sole_source(today, "SSR-7911", "EMP-3033", "CC-115", (213, "09:00"), "EMP-3301", "VEN-517",
                    "urgent repair of racking bays 3 and 4", "one-off", 38500.00, "urgent need",
                    "The bays were unloaded until they were repaired.",
                    [evidence(today, "incident record", "WH-INC-0288", 214, "Racking bays 3 and 4 were damaged.")],
                    state="ordered and received", approved_day=210))
    add(sole_source(today, "SSR-7912", "EMP-3033", "CC-115", (98, "09:00"), "EMP-3301", "VEN-517",
                    "beams and frames to fit the installed racking of aisle 6", "one-off", 41200.00,
                    "fit with equipment installed", "Only Dunmore parts fit the racking installed in aisle 6.",
                    [evidence(today, "equipment list", "WH-RK-06", 100, "The racking of aisle 6."),
                     evidence(today, "maker's statement", "DR-S-0631", 99, "Only Dunmore beams and frames fit this racking.")],
                    market_check(today, "EMP-3022", 97, [("Ashlar Storage", "cannot supply parts for this racking"),
                                                         ("Tenby Shelving", "cannot supply parts for this racking")]),
                    state="ordered and received", approved_day=95))
    return out


# ------------------------------------------------------------------ purchase order change requests
def change(today, cid, po_id, by, requested, reason, changes, approver=None, state="logged", decided_by=None,
           decided_day=None) -> dict:
    return {"id": cid, "po_id": po_id, "requested_by": by, "requested_at": at(today, *requested), "reason": reason,
            "approver_named": approver, "changes": changes, "state": state, "decided_by": decided_by,
            "decided_on": d_ago(today, decided_day) if decided_day is not None else None}


def po_changes(today: date) -> tuple[dict, dict]:
    out = {}

    def add(rec):
        out[rec["id"]] = rec

    add(change(today, "POC-8001", "PO-7160", "EMP-3031", (1, "10:00"), "The press line uses more bolts and nuts than planned.",
               [{"kind": "quantity", "line": 1, "new_quantity": 22000},
                {"kind": "quantity", "line": 2, "new_quantity": 22000},
                {"kind": "delivery date", "line": None, "what": "what remains of lines 1 and 2",
                 "from_date": d_ahead(today, 10), "to_date": d_ahead(today, 24)}]))
    add(change(today, "POC-8011", "PO-7161", "EMP-3022", (31, "11:00"), "4,000 more parts for a customer order.",
               [{"kind": "quantity", "line": 1, "new_quantity": 44000}], state="approved", decided_by="EMP-3021",
               decided_day=30))
    add(change(today, "POC-8002", "PO-7161", "EMP-3022", (2, "09:40"), "The vendor's surcharge notice PCN-118.",
               [{"kind": "unit price", "line": 1, "new_unit_price": 0.38, "applies_to_quantity": 24000}],
               approver="EMP-3024"))
    add(change(today, "POC-8003", "PO-7162", "EMP-3047", (1, "15:30"), "The vendor agreed a lower price after late delivery; "
               "10 sets not needed.",
               [{"kind": "unit price", "line": 1, "new_unit_price": 132.00, "applies_to_quantity": 30,
                 "reason": "the vendor agreed a lower price after late delivery"},
                {"kind": "quantity", "line": 2, "new_quantity": 20, "reason": "10 sets not needed"}]))
    add(change(today, "POC-8004", "PO-7163", "EMP-3021", (3, "14:10"), "The vendor's price notice.",
               [{"kind": "unit price", "line": 1, "new_unit_price": 32.50, "applies_to_quantity": 1200}]))
    add(change(today, "POC-8005", "PO-7164", "EMP-3036", (1, "08:50"), "Two trucks taken off the road.",
               [{"kind": "quantity", "line": 1, "new_quantity": 28}]))
    add(change(today, "POC-8006", "PO-7165", "EMP-3054", (2, "16:00"),
               f"The depot passes to Distribution on {long_date(d_ahead(today, 32))}.",
               [{"kind": "entity", "line": 1, "what": "the 4 months that remain", "quantity": 4, "amount": 8600.00,
                 "from_entity_id": "ENT-3", "to_entity_id": "ENT-2"}]))
    notes = {"BT-DN-7731": {"id": "BT-DN-7731", "po_id": "PO-7164", "vendor_id": "VEN-515", "signed_on": d_ago(today, 12),
                            "signed_for": "the warehouse at Ferry Row", "site": "Ferry Row",
                            "lines": [{"po_line": 1, "item": "truck tyres 315/80", "quantity": 30}]}}
    return out, notes


# ------------------------------------------------------------------ the whole part
def build_sourcing(today: date) -> dict:
    cat, cpl, contracts = catalogue(today)
    rfqs, quotes = sourcing_requests(today)
    changes, notes = po_changes(today)
    reqs = requisitions(today)
    return {"pc_rules": {rid: {"id": rid, "text": text} for rid, text in YEAR_RULES},
            "pc_budgets": budgets(today, min(r["submitted_at"] for r in reqs.values())), "pc_catalogue_items": cat, "pc_contract_price_lines": cpl,
            "pc_contracts": contracts, "pc_requisitions": reqs, "pc_rfqs": rfqs, "pc_quotes": quotes,
            "pc_sole_source_requests": sole_sources(today), "pc_po_changes": changes, "pc_delivery_notes": notes}


def counts(d: dict) -> dict:
    return {"purchase requisitions submitted": sum(1 for r in d.get("pc_requisitions", {}).values() if r.get("state") == "submitted"),
            "requests for quotation closed": sum(1 for r in d.get("pc_rfqs", {}).values() if r.get("state") == "closed"),
            "sole-source requests submitted": sum(1 for r in d.get("pc_sole_source_requests", {}).values()
                                                  if r.get("state") == "submitted"),
            "purchase order change requests logged": sum(1 for r in d.get("pc_po_changes", {}).values()
                                                         if r.get("state") == "logged")}


# ------------------------------------------------------------------ arrivals
ARRIVAL_REQUESTERS = [("EMP-3029", "CC-111", "ENT-1", "EMP-3028"), ("EMP-3042", "CC-119", "ENT-2", "EMP-3039"),
                      ("EMP-3053", "CC-125", "ENT-3", "EMP-3050"), ("EMP-3055", "CC-127", "ENT-3", "EMP-3054")]
ARRIVAL_ITEMS = [("CAT-8445", 10), ("CAT-8446", 2), ("CAT-8447", 6)]


def purchase_requisition(store, n: int):
    """A requisition submitted: one catalogue line at the catalogue price (ready to approve), or 10.0% above it."""
    today = store.settings.company_today
    d = store.data
    reqs = d.setdefault("pc_requisitions", {})
    requester, cc, ent, approver = ARRIVAL_REQUESTERS[n % len(ARRIVAL_REQUESTERS)]
    cid, qty = ARRIVAL_ITEMS[n % len(ARRIVAL_ITEMS)]
    item = d.get("pc_catalogue_items", {}).get(cid) or catalogue(today)[0][cid]
    price = item["price"] if n % 2 == 0 else round(item["price"] * 1.1, 2)
    rid = store.next_free("purchase-requisition", 7670, reqs, arrival_id("PRQ", 7600))
    reqs[rid] = requisition(today, rid, requester, cc, ent, (0, "09:00"), approver, item["vendor_id"],
                            f"Stock of {item['item']} for the team.",
                            [rq_line(1, item["item"], qty, item["unit"], price, catalogue_item_id=cid)])
    return rid, f"A purchase requisition was submitted: {rid} from {requester} to {item['vendor_id']}. Check purchase requisition {rid}."


ARRIVAL_RFQ_VENDORS = ["VEN-502", "VEN-508", "VEN-513"]


def rfq_closed(store, n: int):
    """A request for quotation closed with three quotes: all three compliant (an award is drafted), or one short (too few)."""
    today = store.settings.company_today
    d = store.data
    rfqs = d.setdefault("pc_rfqs", {})
    quotes = d.setdefault("pc_quotes", {})
    rid = store.next_free("rfq-closed", 7770, rfqs, arrival_id("RFQ", 7700))
    cm, buyer = (("EMP-3300", "EMP-3021"), ("EMP-3301", "EMP-3302"))[n % 2]
    rfqs[rid] = rfq(today, rid, "ENT-1", None, "workshop consumables packs, 500", cm, buyer, 14, (0, "08:00"),
                    list(ARRIVAL_RFQ_VENDORS), [("workshop consumables pack", 500, "pack")], [],
                    [("price", 60), ("delivery", 20), ("quality", 20)])
    short = n % 2 == 1
    for i, (vendor, price, lead, quality) in enumerate(zip(ARRIVAL_RFQ_VENDORS, (52.00, 55.00, 56.20), (10, 8, 12), (78, 80, 75))):
        qid = store.next_free("rfq-closed-quote", 7870, quotes, lambda k: f"QTE-{k}")
        qty = 450 if short and i == 2 else 500
        quotes[qid] = quote(today, qid, rid, vendor, (3 - i, "10:00"), [(1, qty, price)], round(qty * price, 2), lead, quality)
    return rid, f"A request for quotation closed: {rid}, with three quotes. Compare the quotes for {rid}."


ARRIVAL_SOLE_SOURCES = [
    ("VEN-527", "EMP-3018", "CC-106", "design software licences for the drawing office, 12 months", 14500.00,
     [("Ardwell Licensing", "does not sell this software"), ("Brigstock Systems", "does not sell this software")]),
    ("VEN-530", "EMP-3057", "CC-129", "alarm parts for the security system installed at Northgate", 9800.00,
     [("Carrow Alarms", "holds no parts for this system"), ("Dennington Guarding", "holds no parts for this system")]),
    ("VEN-538", "EMP-3046", "CC-123", "spare parts for the lifting frames installed on the vans", 12400.00,
     [("Elmsett Hoists", "holds no parts for these frames"), ("Felsham Rigging", "holds no parts for these frames")]),
]


def sole_source_request(store, n: int):
    """A sole-source request submitted: sole maker with the letter and a market check (complete), or fit with no maker's
    statement (back for evidence)."""
    today = store.settings.company_today
    d = store.data
    book = d.setdefault("pc_sole_source_requests", {})
    vendor, requester, cc, what, value, asked = ARRIVAL_SOLE_SOURCES[n % len(ARRIVAL_SOLE_SOURCES)]
    sid = store.next_free("sole-source-request", 7970, book, arrival_id("SSR", 7900))
    vname = d.get("rg_vendors", {}).get(vendor, {}).get("name", vendor)
    check = market_check(today, "EMP-3022", 1, asked)
    if n % 2 == 0:
        rec = sole_source(today, sid, requester, cc, (0, "09:00"), "EMP-3301", vendor, what, "one-off", value,
                          "sole maker or rights", f"{vname} is the only source.",
                          [evidence(today, "maker's letter", f"ML-{sid[4:]}", 40, f"{vname} is the only source of these.")],
                          check)
    else:
        rec = sole_source(today, sid, requester, cc, (0, "09:00"), "EMP-3301", vendor, what, "one-off", value,
                          "fit with equipment installed", f"Only {vname} parts fit the equipment installed.",
                          [evidence(today, "equipment list", f"EQ-{sid[4:]}", 2, "The equipment installed, with its serial "
                                                                                 "numbers.")], check)
    book[sid] = rec
    return sid, f"A sole-source request was submitted: {sid} for {vendor}. Check sole-source request {sid}."


ARRIVAL_ORDERS = ["PO-7166", "PO-7167", "PO-7168", "PO-7169"]


def po_change_request(store, n: int):
    """A purchase order change request logged: a quantity up 5.0% (within the buyer's authority), or a unit price up 12.0%
    on a line not yet received (re-approval needed)."""
    today = store.settings.company_today
    d = store.data
    book = d.setdefault("pc_po_changes", {})
    po_id = ARRIVAL_ORDERS[n % len(ARRIVAL_ORDERS)]
    order = d.get("ap_purchase_orders", {}).get(po_id, {})
    first = (order.get("lines") or [{"line": 1, "quantity": 100, "unit_price": 1.0}])[0]
    cid = store.next_free("po-change-request", 8070, book, arrival_id("POC", 8000))
    if n % 2 == 0:
        changes = [{"kind": "quantity", "line": first["line"], "new_quantity": round(first["quantity"] * 1.05)}]
        reason = "5% more for a customer order."
    else:
        changes = [{"kind": "unit price", "line": first["line"], "new_unit_price": round(first["unit_price"] * 1.12, 4),
                    "applies_to_quantity": first["quantity"]}]
        reason = "The vendor's price notice."
    book[cid] = change(today, cid, po_id, order.get("requester_id", "EMP-3031"), (0, "09:30"), reason, changes,
                       approver=order.get("approver_id"))
    return cid, f"A purchase order change request was logged: {cid} on {po_id}. Review purchase order change request {cid}."


EVENTS = {"purchase-requisition": purchase_requisition, "rfq-closed": rfq_closed, "sole-source-request": sole_source_request,
          "po-change-request": po_change_request}
