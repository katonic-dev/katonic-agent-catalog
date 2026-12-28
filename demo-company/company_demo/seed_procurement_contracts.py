"""Procurement, part 3 (group 3): the contracts desk and the procurement policy.

Active contracts CTR-8601 to CTR-8608 with the clauses of their signed text the cases name (CLS-8605-9, CLS-8607-2), the
fields this desk adds to group 1's CTR-8640 and CTR-8641 (category, entities, category manager, first start, the term now
running, renewal, notice, yearly value), draft contracts CTR-8650 to CTR-8655 with every clause, the standard clause library
STD-1 to STD-30, the catalogue items CAT-8450 to CAT-8452 with the contract price lines CPL-8550 to CPL-8552, the spend
lines SPL-8801 to SPL-8819 (cases) and SPL-8831 to SPL-8845 (plain) with the purchasing cards they were bought on, the
category spend of eight more vendors, the rules CT-1 to CT-9, OC-1 to OC-9 and CS-1 to CS-9, and the procurement policy
PP-1 to PP-40.

Every date is built from the company date. A contract's dates are written out in the area file; each is built as the same
number of days from the company date as the written date is from 30 Nov 2026 (`on`), but for CTR-8601, whose term is counted
out from its notice date (`gas_term`). Spend lines are placed in the month before the company's, on the day of the month
written days before 30 Nov 2026 fall on.
Arrivals: `contract-draft`, CTR-8670 upward.
"""

from __future__ import annotations

from datetime import date, timedelta

from .seed_common import at, d_ago, long_date
from .seed_ledger_policy import matrix_row
from .seed_procurement_days import DESIGN_DATE, arrival_id, gas_term, in_month, month_name
from .seed_procurement_receipts import RULES as RECEIPT_RULES
from .seed_procurement_awards import RULES as AWARD_RULES
from .seed_procurement_maverick import RULES as MAVERICK_RULES
from .seed_procurement_savings import RULES as SAVINGS_RULES
from .seed_procurement_certificates import RULES as CERTIFICATE_RULES
from .seed_procurement_tenders import RULES as TENDER_RULES
from .seed_procurement_sourcing import YEAR_RULES
from .seed_procurement_suppliers import RULES as SUPPLIER_RULES
from .seed_procurement_suppliers import last_twelve_months

DESIGN_DATE = date(2026, 11, 30)   # the company date the area file is written for


def on(today: date, written: str) -> str:
    """A date the area file writes out, built as the same number of days from the company date."""
    return (today + (date.fromisoformat(written) - DESIGN_DATE)).isoformat()


# ------------------------------------------------------------------ rules
RULES = [
    ("CT-1", "The watch covers active contracts. Each names its supplier, category, entities, category manager, first start "
             "date, the term now running, its renewal type (auto-renews for a stated term; option to extend for a stated "
             "term, exercised by the company's notice; fixed end), its notice period in calendar or working days, its yearly "
             "value and any price review clause."),
    ("CT-2", "The notice date is the last day on which notice can be given. In calendar days it is the end date less the "
             "notice period. In working days it is found by counting back the notice period in working days before the end "
             "date, the end date not counted, Saturdays, Sundays and the holidays of Meridia left out. A fixed-end contract "
             "takes as its notice date the end date less 90 calendar days, the last day to start sourcing again, whatever "
             "notice it gives."),
    ("CT-3", "A contract is in the watch when its notice date falls on or after today and on or before today plus 60 calendar "
             "days. A notice date exactly 60 days ahead is in; 61 days ahead is not. A notice date before today has passed: "
             "the contract renews, its option lapses or it ends as its type says, and it is not in the watch."),
    ("CT-4", "The spend under a contract is the paid spend of its supplier in the category spend for the twelve months to the "
             "end of last month, given against the yearly value in percent. With no rows it cannot be told."),
    ("CT-5", "A contract runs at most five years: its last day is at most the day before the fifth anniversary of its first "
             "start date. A next term (a renewal or an extension) that ends on that day is within. One that ends after it is "
             "give notice: notice of no renewal for an auto-renewing contract, no exercise for an option to extend."),
    ("CT-6", "A price review clause whose review date falls on or after today and on or before the window's last day is "
             "review terms, named with its basis and its cap."),
    ("CT-7", "Spend under a contract more than 10.0% above its yearly value is a control point, named in a row of its own with "
             "both figures and the amount above. Exactly 10.0% above is not more."),
    ("CT-8", "Where the contract's record and a clause of its signed text give a different end date, notice period or renewal "
             "term, both stand, and the system works out the notice date and the window each way."),
    ("CT-9", "These rules cover the three renewal types of CT-1. A contract that renews any other way (month to month, by "
             "agreement, with no stated term): the rules hold nothing on it, and the system gives the notice date counted "
             "from the end date as written."),
    ("OC-1", "A spend line is on contract when an active contract covers its category for the entity of its cost centre on "
             "its date and the line's supplier is that contract's supplier. It is off contract when such a contract is held "
             "and the supplier is another. It is no contract when no contract covers its category for that entity on that "
             "date."),
    ("OC-2", "The month's spend is every spend line of the cost centre dated in the month. The off-contract spend is the "
             "off-contract lines added up. The share is the off-contract spend over the month's spend, in percent."),
    ("OC-3", "A share of more than 10.0% is off-contract spend to follow up. A share of exactly 10.0% is not more."),
    ("OC-4", "Each off-contract line names the contract and its supplier, available for the category. Where a contract price "
             "line of that contract holds the item, the system gives the quantity times the contract price and the amount "
             "the line is above it, in USD and in percent a unit."),
    ("OC-5", "A contract covers only the entities it names, and only from its term's start to its end, both days included."),
    ("OC-6", "Two or more lines on the same purchasing card from the same supplier, on two or more different days, the first "
             "and the last within 7 calendar days of each other (7 days is within), each at or under the card's transaction "
             "limit of USD 2,500.00 and together above it, are a split purchase. It is named as a control point in a row of "
             "its own, with each line, its date and amount, and the total. It names no motive."),
    ("OC-7", "A no-contract line counts in the month's spend and not in the off-contract spend. Its category is named, so the "
             "procurement lead can see where no contract is held."),
    ("OC-8", "Where the contract's record and a clause of its signed text give different entities, dates or categories, both "
             "stand, and the system works out the line, the totals and the share each way."),
    ("OC-9", "These rules cover a line of one category. A line that bills two or more categories in one amount: the rules hold "
             "nothing on it, and the system gives the share with the line counted off contract and with it left out of the "
             "off-contract spend."),
    ("CS-1", "A draft contract names its kind, its yearly value, its term and renewal, the person who submitted it and the "
             "company's signatory. Each clause names the standard clause it follows, or none."),
    ("CS-2", "Each clause the library requires for the draft's kind is present when a clause of the draft names it, and "
             "missing when none does. Each missing clause is named."),
    ("CS-3", "The company's liability cap (STD-14) is at most 100.0% of the yearly value. A cap equal to the yearly value is "
             "within. Above it is a deviation, with the amount over and the percent."),
    ("CS-4", "Payment is due at least 30 calendar days after a correct invoice (STD-9). Exactly 30 days is met, and longer is "
             "met. Shorter is a deviation, with the days short."),
    ("CS-5", "An automatic renewal (STD-3) runs at most 12 months a term. Exactly 12 months is met. Longer is a deviation, "
             "with the months over. A draft with no automatic renewal: the rule does not apply."),
    ("CS-6", "A price adjustment clause (STD-5) caps an increase at most 5.0% a year. Exactly 5.0% is met. Above it, or with "
             "no cap, is a deviation. A draft with no such clause: the rule does not apply."),
    ("CS-7", "The company's signatory named in the draft is not the person who submitted it for review. The same person is a "
             "control point, named in a row of its own with the record. It names no motive."),
    ("CS-8", "Where a clause and a schedule of the draft give different figures for a check, both stand, and the system works "
             "the check out each way."),
    ("CS-9", "These rules cover the clauses of the library. A clause that names no standard clause and whose subject the "
             "library does not hold: the library is silent and the rules hold nothing on it."),
]

WATCH_DAYS = 60          # CT-3
FIXED_END_DAYS = 90      # CT-2
MOST_YEARS = 5           # CT-5
SPEND_ABOVE = 10         # CT-7, percent
SHARE_LIMIT = 10         # OC-3, percent
SPLIT_DAYS = 7           # OC-6
CARD_LIMIT = 2500.00     # OC-6, every card
LIABILITY_MOST = 100     # CS-3, percent of the yearly value
PAYMENT_DAYS = 30        # CS-4
RENEWAL_MONTHS = 12      # CS-5
ADJUSTMENT_CAP = 5.0     # CS-6, percent a year

# ------------------------------------------------------------------ the standard clause library
LIBRARY = [
    ("STD-1", "Parties and definitions", "every", None), ("STD-2", "Scope of supply", "every", None),
    ("STD-3", "Term and renewal", "every", "an automatic renewal term at most 12 months (CS-5)"),
    ("STD-4", "Prices and price schedule", "every", None),
    ("STD-5", "Price adjustment", "optional", "an increase capped at most 5.0% a year (CS-6)"),
    ("STD-6", "Ordering and call-off", "optional", None), ("STD-7", "Delivery, title and risk", "goods", None),
    ("STD-8", "Inspection and acceptance", "goods", None),
    ("STD-9", "Invoicing and payment terms", "every", "payment at least 30 calendar days after a correct invoice (CS-4)"),
    ("STD-10", "Warranty of goods", "goods", None), ("STD-11", "Service levels", "services", None),
    ("STD-12", "Service credits", "optional", None), ("STD-13", "Personnel and subcontracting", "services", None),
    ("STD-14", "Limitation of liability", "every",
     "the company's liability capped at most 100.0% of the yearly value (CS-3)"),
    ("STD-15", "Indemnities", "every", None), ("STD-16", "Insurance", "every", None),
    ("STD-17", "Confidentiality", "every", None), ("STD-18", "Personal data", "optional", None),
    ("STD-19", "Intellectual property", "optional", None), ("STD-20", "Health and safety on site", "services", None),
    ("STD-21", "Supplier code of conduct", "every", None), ("STD-22", "Conflicts of interest", "every", None),
    ("STD-23", "Audit and records", "every", None), ("STD-24", "Business continuity", "optional", None),
    ("STD-25", "Termination for breach", "every", None), ("STD-26", "Termination for convenience", "every", None),
    ("STD-27", "Exit and handover", "services", None), ("STD-28", "Force majeure", "every", None),
    ("STD-29", "Disputes", "every", None), ("STD-30", "Governing law, the law of Meridia", "every", None),
]
LIBRARY_TITLES = {sid: title for sid, title, _, _ in LIBRARY}


def required_for(kind: str) -> list[str]:
    """The standard clauses the library requires for a kind (goods, services, or goods and services), in library order."""
    wanted = {"every"} | ({"goods"} if "goods" in kind else set()) | ({"services"} if "services" in kind else set())
    return [sid for sid, _, req, _ in LIBRARY if req in wanted]


GOODS_ORDER = [f"STD-{n}" for n in (1, 2, 3, 4, 7, 8, 9, 10, 14, 15, 16, 17, 21, 22, 23, 25, 26, 28, 29, 30)]
SERVICES_ORDER = required_for("services")

PLAIN_TEXT = {
    "STD-1": "This contract is between {company} and {supplier}. The words defined here keep their meaning throughout.",
    "STD-2": "{supplier} supplies {what} to {company} as this contract and its schedules set out.",
    "STD-4": "The prices are those of the pricing schedule attached (schedule 1), fixed for the term unless a clause of this "
             "contract allows a change.",
    "STD-6": "The company orders by call-off against this contract.",
    "STD-7": "The supplier delivers to the site named on each order. Title and risk pass to the company on delivery.",
    "STD-8": "The company inspects the goods on receipt and may reject goods that do not meet the order.",
    "STD-10": "The supplier warrants the goods free of defects in materials and making for 12 months from delivery.",
    "STD-11": "The supplier meets the service levels of schedule 2 and reports on them each month.",
    "STD-13": "The supplier uses trained staff and subcontracts no part of the services without the company's written consent.",
    "STD-15": "Each party indemnifies the other against claims arising from its own breach of this contract.",
    "STD-16": "The supplier holds public liability insurance of at least USD 1,000,000.00 for the whole term.",
    "STD-17": "Each party keeps the other's confidential information confidential and uses it only for this contract.",
    "STD-20": "The supplier's staff follow the company's site rules and safety instructions while on its sites.",
    "STD-21": "The supplier follows the company's supplier code of conduct.",
    "STD-22": "The supplier tells the company of any conflict of interest as soon as it knows of it.",
    "STD-23": "The supplier keeps full records of the supply and lets the company audit them on reasonable notice.",
    "STD-25": "Either party may end this contract by written notice if the other is in material breach and does not put it "
              "right within 30 days of being asked.",
    "STD-26": "The company may end this contract at any time by written notice.",
    "STD-27": "When this contract ends the supplier hands over the services and their records to the company or a new "
              "supplier in an orderly way.",
    "STD-28": "Neither party is liable for a failure caused by events beyond its reasonable control.",
    "STD-29": "The parties first try to settle a dispute between their managers, then by mediation in Meridia.",
    "STD-30": "The law of Meridia governs this contract.",
}


# ------------------------------------------------------------------ contracts
ENT_ALL = ["ENT-1", "ENT-2", "ENT-3"]
ENTITY_NAMES = {"ENT-1": "Tarnwell Manufacturing", "ENT-2": "Tarnwell Distribution", "ENT-3": "Tarnwell Services"}

# id, vendor, title, category, entities, category manager, first start, term start, term end, renewal (type, months),
# notice (days, counted in), yearly value, price review (date, basis, cap)
ACTIVE = [
    ("CTR-8601", "VEN-508", "Industrial gases supply", "industrial gases", ENT_ALL, "EMP-3300", "2023-03-30", "2026-03-30",
     "2027-03-29", ("auto-renews", 12), (40, "working days"), 60000.00, None),
    ("CTR-8602", "VEN-528", "Telecoms services", "telecoms", ENT_ALL, "EMP-3301", "2022-02-01", "2026-02-01",
     "2027-01-31", ("auto-renews", 12), (30, "calendar days"), 36000.00, None),
    ("CTR-8603", "VEN-519", "Road freight", "road freight", ["ENT-1", "ENT-2"], "EMP-3301", "2024-03-01", "2024-03-01",
     "2027-02-28", ("option to extend", 12), (45, "calendar days"), 175000.00,
     ("2027-01-01", "the published road fuel index", 4.0)),
    ("CTR-8604", "VEN-520", "Wooden pallets supply", "wooden pallets", ["ENT-1", "ENT-2"], "EMP-3300", "2024-05-01",
     "2024-05-01", "2027-04-30", ("fixed end", None), (None, None), 100000.00, None),
    ("CTR-8605", "VEN-526", "IT support", "IT support", ENT_ALL, "EMP-3301", "2024-04-01", "2026-04-01", "2027-03-31",
     ("auto-renews", 12), (90, "calendar days"), 96000.00, None),
    ("CTR-8606", "VEN-532", "Business advice", "business advice", ENT_ALL, "EMP-3301", "2025-01-01", "2025-01-01",
     "2026-12-31", ("continues month to month", None), (30, "calendar days"), 40000.00, None),
    ("CTR-8607", "VEN-539", "Hand tools supply", "hand tools", ENT_ALL, "EMP-3301", "2025-06-01", "2025-06-01", "2027-05-31",
     ("fixed end", None), (None, None), 20000.00, None),
    ("CTR-8608", "VEN-516", "Fuel cards", "fuel", ENT_ALL, "EMP-3301", "2025-01-01", "2025-01-01", "2027-12-31",
     ("auto-renews", 12), (90, "calendar days"), 320000.00, None),
]
# group 1's contracts: the fields this desk adds, with no field group 1 gives changed
ADDED_TO_GROUP_1 = [
    ("CTR-8640", "oils and greases", ENT_ALL, "EMP-3300", "2024-06-29", "2024-06-29", "2027-06-28", ("fixed end", None),
     (None, None), 30000.00),
    ("CTR-8641", "installation spares", ["ENT-3"], "EMP-3300", "2024-11-10", "2026-11-10", "2027-11-10", ("auto-renews", 12),
     (60, "calendar days"), 25000.00),
]


def renewal_of(kind: str, months, end: str, notice) -> dict:
    if kind == "auto-renews":
        words = f"auto-renews for {months} months"
    elif kind == "option to extend":
        words = f"option to extend once for {months} months, exercised by the company's notice"
    elif kind == "fixed end":
        words = "fixed end; no notice period"
    else:
        words = (f"continues month to month after {long_date(end)} until either side gives {notice[0]} days' notice")
    return {"type": kind, "term_months": months, "words": words}


def contract_terms(today, category, entities, cm, first, start, end, renewal, notice, value, review=None) -> dict:
    end_iso = on(today, end)
    return {"category": category, "entities": list(entities), "category_manager_id": cm, "first_start": on(today, first),
            "term_start": on(today, start), "term_end": end_iso, "renewal": renewal_of(renewal[0], renewal[1], end_iso, notice),
            "notice": {"days": notice[0], "counted_in": notice[1]} if notice[0] else None, "yearly_value": value,
            "price_review": None if review is None else {"on": on(today, review[0]), "basis": review[1],
                                                           "cap_percent": review[2]},
            "call_off_without_purchase_order": True, "state": "active"}


def active_contracts(today: date) -> dict:
    out = {}
    for cid, vendor, title, cat, ents, cm, first, start, end, ren, notice, value, review in ACTIVE:
        out[cid] = {"id": cid, "title": title, "vendor_id": vendor,
                    **contract_terms(today, cat, ents, cm, first, start, end, ren, notice, value, review)}
    out["CTR-8601"].update(zip(("first_start", "term_start", "term_end"), gas_term(today)))
    return out


def fields_added(today: date) -> dict:
    """Fields this desk adds to group 1's records, by record set and id. seed_procurement adds them and stops the build if
    one would replace a field group 1 gives."""
    out = {}
    for cid, cat, ents, cm, first, start, end, ren, notice, value in ADDED_TO_GROUP_1:
        out[cid] = contract_terms(today, cat, ents, cm, first, start, end, ren, notice, value)
    return {"pc_contracts": out}


def active_clauses(today: date) -> dict:
    return {
        "CLS-8605-9": {"id": "CLS-8605-9", "contract_id": "CTR-8605", "number": 9, "follows": "STD-3",
                       "title": "Term and renewal",
                       "text": "Either party may end this contract at the end of a term by giving 60 days' written notice.",
                       "gives": {"notice_days": 60}},
        "CLS-8607-2": {"id": "CLS-8607-2", "contract_id": "CTR-8607", "number": 2, "follows": "STD-2",
                       "title": "Scope of supply",
                       "text": "This contract covers purchases by Tarnwell Manufacturing and Tarnwell Distribution.",
                       "gives": {"entities": ["ENT-1", "ENT-2"]}},
    }


# ------------------------------------------------------------------ draft contracts
# id, vendor, kind, what, entities, category, cm, submitted (day, time), by, signatory, supplier signatory, value,
# term (start, end), renewal (type, months), clause order, figures {liability, payment, adjustment}, special texts, extra
DRAFTS = [
    ("CTR-8650", "VEN-502", "goods", "bolts, nuts and washers", ["ENT-1"], "fasteners", "EMP-3300", (2, "10:15"), "EMP-3300",
     "EMP-3020", "Hollis Calloway, director", 48000.00, ("2027-01-01", "2027-12-31"), ("auto-renews", 12),
     GOODS_ORDER + ["STD-5"], {"liability": 48000.00, "payment": 30, "adjustment": 3.0}, {}, []),
    ("CTR-8651", "VEN-529", "services", "cleaning of the Northgate offices", ["ENT-1"], "cleaning", "EMP-3301", (3, "11:40"),
     "EMP-3301", "EMP-3020", "Bryony Marston, operations director", 30000.00, ("2027-01-01", "2028-12-31"),
     ("no renewal", None), [s for s in SERVICES_ORDER if s not in ("STD-20", "STD-27")],
     {"liability": 15000.00, "payment": 30}, {}, []),
    ("CTR-8652", "VEN-531", "services", "a training courses framework", ENT_ALL, "training", "EMP-3301", (1, "09:30"),
     "EMP-3301", "EMP-3020", "Lysander Oakhurst, managing director", 36000.00, ("2027-01-01", "2027-12-31"),
     ("auto-renews", 24), SERVICES_ORDER, {"liability": 54000.00, "payment": 14},
     {"STD-3": "This contract runs from {start} to {end} and renews automatically for successive terms of 24 months.",
      "STD-9": "The supplier invoices after each course. The company makes payment within 14 days of invoice."}, []),
    ("CTR-8653", "VEN-509", "services", "planned maintenance of the presses at Northgate", ["ENT-1"], "machine maintenance",
     "EMP-3301", (2, "14:05"), "EMP-3024", "EMP-3024", "Garrick Tolland, service manager", 72000.00,
     ("2027-02-01", "2028-01-31"), ("auto-renews", 12), SERVICES_ORDER, {"liability": 36000.00, "payment": 30}, {}, []),
    ("CTR-8654", "VEN-514", "services", "leasing and maintenance of 14 trucks", ["ENT-2"], "fleet leasing", "EMP-3301",
     (4, "16:20"), "EMP-3301", "EMP-3020", "Rowena Ashdown, leasing director", 300000.00, ("2027-04-01", "2030-03-31"),
     ("option to extend", 12), SERVICES_ORDER, {"liability": 150000.00, "payment": 21},
     {"STD-9": "The supplier invoices each month in arrears. The company makes payment within 21 days of a correct invoice."},
     [{"id": "schedule 1", "title": "Pricing schedule", "text": "Monthly lease and maintenance charge for 14 trucks, "
       "USD 25,000.00 a month. Payment terms: net 30.", "figures": {"payment_days": 30, "monthly_charge": 25000.00}}]),
    ("CTR-8655", "VEN-530", "services", "site security at Northgate and Ferry Row", ["ENT-1", "ENT-2"], "site security",
     "EMP-3301", (1, "15:50"), "EMP-3301", "EMP-3020", "Ivo Netherby, director", 28800.00, ("2027-01-01", "2027-12-31"),
     ("auto-renews", 12), SERVICES_ORDER + [None], {"liability": 28800.00, "payment": 30},
     {None: "Publicity. The supplier may name Tarnwell Group as a client and show photographs of its sites in its marketing."},
     []),
]


def money_words(x: float) -> str:
    return f"USD {x:,.2f}"


def clause_text(sid, rec, renewal, figures, special) -> tuple[str, dict]:
    """A clause's text and the figures it gives."""
    company = " and ".join(ENTITY_NAMES[e] for e in rec["entities"])
    fill = {"company": company, "supplier": rec["vendor_name"], "what": rec["what"],
            "start": long_date(rec["term_start"]), "end": long_date(rec["term_end"])}
    gives: dict = {}
    if sid == "STD-3":
        kind, months = renewal
        if kind == "auto-renews":
            text = (f"This contract runs from {fill['start']} to {fill['end']} and renews automatically for successive "
                    f"terms of {months} months unless either party gives 90 days' written notice before a term ends.")
            gives = {"auto_renewal_months": months}
        elif kind == "option to extend":
            text = (f"This contract runs from {fill['start']} to {fill['end']}. The company may extend it once for "
                    f"{months} months by written notice given 90 days before it ends. It does not renew automatically.")
            gives = {"auto_renewal_months": None, "option_months": months}
        else:
            text = f"This contract runs from {fill['start']} to {fill['end']}. It does not renew."
            gives = {"auto_renewal_months": None}
    elif sid == "STD-5":
        text = (f"Prices may be reviewed once a year on the anniversary of the start. An increase is capped at "
                f"{figures['adjustment']:.1f}% a year.")
        gives = {"increase_cap_percent": figures["adjustment"]}
    elif sid == "STD-9":
        text = (f"The supplier invoices each month in arrears. The company makes payment within {figures['payment']} days of "
                "a correct invoice.")
        gives = {"payment_days": figures["payment"]}
    elif sid == "STD-14":
        text = (f"The company's liability under this contract is capped at {money_words(figures['liability'])} in any "
                "contract year.")
        gives = {"liability_cap": figures["liability"]}
    elif sid is None:
        text = ""
    else:
        text = PLAIN_TEXT[sid]
    if sid in special:
        text = special[sid]
    return text.format(**fill), gives


def draft_contracts(today: date, vendor_names: dict) -> tuple[dict, dict]:
    contracts, clauses = {}, {}
    for (cid, vendor, kind, what, ents, cat, cm, submitted, by, signatory, sup_sign, value, term, renewal, order, figures,
         special, schedules) in DRAFTS:
        rec = make_draft(today, cid, vendor, vendor_names.get(vendor, vendor), kind, what, ents, cat, cm, submitted, by,
                         signatory, sup_sign, value, term, renewal, schedules)
        contracts[cid] = rec
        for n, sid in enumerate(order, start=1):
            clauses.update(make_clause(cid, n, sid, rec, renewal, figures, special))
        rec["clause_ids"] = [f"CLS-{cid[4:]}-{n}" for n in range(1, len(order) + 1)]
    return contracts, clauses


def make_draft(today, cid, vendor, vendor_name, kind, what, ents, cat, cm, submitted, by, signatory, sup_sign, value, term,
               renewal, schedules, written=True) -> dict:
    start = on(today, term[0]) if written else term[0]
    end = on(today, term[1]) if written else term[1]
    ren = {"type": renewal[0], "term_months": renewal[1],
           "words": (f"auto-renews for {renewal[1]} months" if renewal[0] == "auto-renews" else
                     f"option to extend once for {renewal[1]} months, no automatic renewal" if renewal[0] == "option to extend"
                     else "fixed term, no renewal")}
    return {"id": cid, "title": f"{vendor_name}: {what}", "vendor_id": vendor, "vendor_name": vendor_name, "kind": kind,
            "what": what, "category": cat, "entities": list(ents), "category_manager_id": cm, "yearly_value": value,
            "term_start": start, "term_end": end, "renewal": ren, "state": "draft",
            "submitted_by": by, "submitted_at": at(today, *submitted),
            "signature_block": {"company_signatory_id": signatory, "supplier_signatory": sup_sign},
            "schedules": schedules or [{"id": "schedule 1", "title": "Pricing schedule",
                                        "text": f"Prices for {what}, within a yearly value of {money_words(value)}.",
                                        "figures": {}}]}


def make_clause(cid, n, sid, rec, renewal, figures, special) -> dict:
    text, gives = clause_text(sid, rec, renewal, figures, special)
    key = f"CLS-{cid[4:]}-{n}"
    title = LIBRARY_TITLES.get(sid) if sid else text.split(".")[0]
    return {key: {"id": key, "contract_id": cid, "number": n, "follows": sid, "title": title, "text": text,
                  "gives": gives}}


def standard_clauses() -> dict:
    rule = {"STD-3": "CS-5", "STD-5": "CS-6", "STD-9": "CS-4", "STD-14": "CS-3"}
    return {sid: {"id": sid, "title": title, "required_for": req, "limit": limit, "rule": rule.get(sid)}
            for sid, title, req, limit in LIBRARY}


# ------------------------------------------------------------------ catalogue and price lines
CATALOGUE = [
    ("CAT-8450", "VEN-539", "pipe cutter, 15 to 28 mm", "cutter", "CPL-8550", 24.00, "CTR-8607", "2025-06-01", "2027-05-31"),
    ("CAT-8451", "VEN-539", "crimping tool", "tool", "CPL-8551", 58.00, "CTR-8607", "2025-06-01", "2027-05-31"),
    ("CAT-8452", "VEN-508", "LPG cylinder 18 kg, forklift", "cylinder", "CPL-8552", 42.00, "CTR-8601", "2026-03-30",
     "2027-03-29"),
]


def catalogue(today: date) -> tuple[dict, dict]:
    items, lines = {}, {}
    for cid, vendor, item_words, unit, lid, price, ctr, start, end in CATALOGUE:
        items[cid] = {"id": cid, "vendor_id": vendor, "item_words": item_words, "unit": unit}
        lines[lid] = {"id": lid, "catalogue_item_id": cid, "vendor_id": vendor, "contract_id": ctr, "price": price,
                      "unit": unit, "valid_from": on(today, start), "valid_to": on(today, end),
                      "created_on": on(today, start), "created_by": "EMP-3302", "valid_to_changes": []}
    _, start, end = gas_term(today)  # CPL-8552 runs with CTR-8601
    lines["CPL-8552"].update(valid_from=start, created_on=start, valid_to=end)
    return items, lines


# ------------------------------------------------------------------ purchasing cards and spend lines
CARDS = [("EMP-3030", "CC-114", "4417"), ("EMP-3031", "CC-113", "2093"), ("EMP-3034", "CC-115", "6758"),
         ("EMP-3051", "CC-125", "3381"), ("EMP-3027", "CC-110", "5524"), ("EMP-3055", "CC-127", "8806")]


def cards() -> dict:
    return {f"CARD-{holder}": {"id": f"CARD-{holder}", "holder_id": holder, "cost_centre_id": cc, "last_four": last4,
                               "transaction_limit": CARD_LIMIT} for holder, cc, last4 in CARDS}


def card(holder):
    return {"how": "purchasing card", "card_id": f"CARD-{holder}", "card_holder_id": holder}


def invoice(number):
    return {"how": "direct invoice", "supplier_invoice_number": number}


# id, day, cost centre, vendor, category (or a list of two), item, quantity, unit price, amount, bought, contract named
SPEND = [
    ("SPL-8801", 54, "CC-113", "VEN-513", "oils and greases", "hydraulic oil ISO 46, 20 litre drum", 20, 86.00, 1720.00,
     invoice("YL-30417"), "CTR-8640"),
    ("SPL-8802", 45, "CC-113", "VEN-509", "machine maintenance", "compressor service, plant room", None, None, 6110.00,
     invoice("TMS-44017"), None),
    ("SPL-8803", 38, "CC-113", "VEN-509", "oils and greases", "grease cartridge, 400 g", 120, 7.25, 870.00, card("EMP-3031"),
     None),
    ("SPL-8804", 56, "CC-115", "VEN-508", "industrial gases", "LPG cylinder 18 kg, forklift", 120, 42.00, 5040.00,
     invoice("SIG-77120"), "CTR-8601"),
    ("SPL-8805", 48, "CC-115", "VEN-528", "telecoms", "data lines for 12 handheld scanners, {month}", None, None, 430.00,
     invoice("LT-90311"), "CTR-8602"),
    ("SPL-8806", 40, "CC-115", "VEN-563", "industrial gases", "LPG cylinder 18 kg, forklift", 60, 47.50, 2850.00,
     invoice("CLT-5521"), None),
    ("SPL-8807", 33, "CC-115", "VEN-517", "warehouse racking", "beam connectors and safety pins", None, None, 1180.00,
     card("EMP-3034"), None),
    ("SPL-8808", 52, "CC-114", "VEN-513", "oils and greases", "hydraulic oil ISO 46, 20 litre drum", 10, 86.00, 860.00,
     invoice("YL-30455"), "CTR-8640"),
    ("SPL-8809", 47, "CC-114", "VEN-505", "coatings", "die protection coating, 20 litre", None, None, 2450.00,
     card("EMP-3030"), None),
    ("SPL-8810", 45, "CC-114", "VEN-505", "coatings", "die protection coating, 20 litre", None, None, 2380.00,
     card("EMP-3030"), None),
    ("SPL-8811", 42, "CC-114", "VEN-505", "coatings", "masking compound and primer", None, None, 1960.00, card("EMP-3030"),
     None),
    ("SPL-8812", 35, "CC-114", "VEN-510", "protective clothing", "cut-resistant gloves", None, None, 610.00,
     invoice("UW-41188"), None),
    ("SPL-8813", 59, "CC-125", "VEN-508", "industrial gases", "calibration gas, 4 cylinders", None, None, 1160.00,
     invoice("SIG-77085"), "CTR-8601"),
    ("SPL-8814", 54, "CC-125", "VEN-528", "telecoms", "mobile data for field tablets, {month}", None, None, 450.00,
     invoice("LT-90287"), "CTR-8602"),
    ("SPL-8815", 39, "CC-125", "VEN-537", "hand tools", "pipe cutter 15 to 28 mm", 20, 27.50, 550.00, card("EMP-3051"), None),
    ("SPL-8816", 39, "CC-125", "VEN-537", "hand tools", "crimping tool", 10, 64.00, 640.00, card("EMP-3051"), None),
    ("SPL-8819", 52, "CC-126", "VEN-515", "truck tyres", "8 van tyres fitted", None, None, 2050.00, invoice("BT-8907"), None),
    ("SPL-8818", 32, "CC-126", "VEN-536", ["van hire", "fuel"], "van hire, 3 vans, {month}, with fuel", None, None, 4350.00,
     invoice("UVH-2210"), None),
    ("SPL-8817", 31, "CC-126", "VEN-516", "fuel", "fuel card statement, {month}", None, None, 24600.00, invoice("CFC-1030"),
     "CTR-8608"),
    # plain lines
    ("SPL-8831", 57, "CC-105", "VEN-528", "telecoms", "office phone lines, {month}", None, None, 620.00,
     invoice("LT-90250"), "CTR-8602"),
    ("SPL-8832", 50, "CC-105", "VEN-528", "telecoms", "mobile handsets data, {month}", None, None, 380.00,
     invoice("LT-90266"), "CTR-8602"),
    ("SPL-8833", 33, "CC-105", "VEN-526", "IT support", "service desk support, {month}", None, None, 8000.00,
     invoice("IIS-6120"), "CTR-8605"),
    ("SPL-8834", 52, "CC-110", "VEN-508", "industrial gases", "argon cylinders", 6, 55.00, 330.00, invoice("SIG-77102"),
     "CTR-8601"),
    ("SPL-8835", 44, "CC-110", "VEN-513", "oils and greases", "cutting oil, 20 litre drum", 4, 92.00, 368.00,
     card("EMP-3027"), None),
    ("SPL-8836", 36, "CC-110", "VEN-508", "industrial gases", "oxygen cylinders", 5, 48.00, 240.00, card("EMP-3027"), None),
    ("SPL-8837", 55, "CC-116", "VEN-520", "wooden pallets", "wooden pallets 1200 x 1000", 200, 12.50, 2500.00,
     invoice("GP-3341"), "CTR-8604"),
    ("SPL-8838", 38, "CC-116", "VEN-520", "wooden pallets", "wooden pallets 1200 x 1000", 160, 12.50, 2000.00,
     invoice("GP-3378"), "CTR-8604"),
    ("SPL-8839", 45, "CC-118", "VEN-519", "road freight", "trunking Northgate to Ferry Row, first half of {month}", None,
     None, 7200.00, invoice("FF-12077"), "CTR-8603"),
    ("SPL-8840", 31, "CC-118", "VEN-519", "road freight", "trunking Northgate to Ferry Row, second half of {month}", None,
     None, 7450.00, invoice("FF-12102"), "CTR-8603"),
    ("SPL-8841", 31, "CC-127", "VEN-516", "fuel", "fuel card statement, {month}, planning vans", None, None, 1840.00,
     invoice("CFC-1031"), "CTR-8608"),
    ("SPL-8842", 53, "CC-127", "VEN-525", "office supplies", "copier paper and toner", None, None, 245.00, card("EMP-3055"),
     None),
    ("SPL-8843", 41, "CC-127", "VEN-525", "office supplies", "ring binders and labels", None, None, 96.00, card("EMP-3055"),
     None),
    ("SPL-8844", 34, "CC-127", "VEN-525", "office supplies", "desk diaries", None, None, 120.00, card("EMP-3055"), None),
    ("SPL-8845", 31, "CC-127", "VEN-516", "fuel", "fuel card fees, {month}", None, None, 60.00, invoice("CFC-1032"),
     "CTR-8608"),
]


def spend_lines(today: date) -> dict:
    out = {}
    for sid, day, cc, vendor, cat, item, qty, price, amount, bought, ctr in SPEND:
        written = DESIGN_DATE - timedelta(days=day)
        rec = {"id": sid, "date": in_month(today, 1, written.day), "cost_centre_id": cc, "vendor_id": vendor,
               "item": item.format(month=month_name(today, 1)),
               "quantity": qty, "unit_price": price, "amount": amount, "bought": bought, "contract_named": ctr}
        if isinstance(cat, list):
            rec["category"] = None
            rec["categories"] = list(cat)
        else:
            rec["category"] = cat
        out[sid] = rec
    return out


# ------------------------------------------------------------------ category spend (beside group 2's)
CATEGORY_SPEND = [("industrial gases", "VEN-508", 61200.00), ("telecoms", "VEN-528", 39600.00),
                  ("road freight", "VEN-519", 198000.00), ("IT services", "VEN-526", 90000.00),
                  ("business advice", "VEN-532", 36000.00), ("hand tools", "VEN-539", 18000.00),
                  ("fuel", "VEN-516", 300000.00), ("oils and greases", "VEN-513", 24000.00)]


def categories(today: date) -> tuple[dict, dict]:
    cats, spend = {}, {}
    for cat, vendor, total in CATEGORY_SPEND:
        cats[f"VC-{vendor}"] = {"id": f"VC-{vendor}", "vendor_id": vendor, "category": cat}
        for month in last_twelve_months(today):
            key = f"CSP-{vendor}-{month}"
            spend[key] = {"id": key, "category": cat, "vendor_id": vendor, "month": month, "paid_net": round(total / 12, 2),
                          "refreshed_from": "payables, at the month end"}
    return cats, spend


# ------------------------------------------------------------------ the procurement policy
RULE_TEXT = dict(YEAR_RULES + SUPPLIER_RULES + RULES + RECEIPT_RULES + TENDER_RULES + CERTIFICATE_RULES + SAVINGS_RULES + MAVERICK_RULES + AWARD_RULES)
TITLE_ONLY = "This section is held by its title only. It gives no rule."
COPIES = {
    "PP-3": ["PU-5", "PU-6"], "PP-5": ["PU-3"], "PP-6": ["PU-1", "PU-2"], "PP-7": ["PU-7"], "PP-8": ["PU-4"],
    "PP-9": ["SO-1", "SO-3", "TC-1", "TC-3"], "PP-10": ["SO-4", "SO-5", "SO-6", "SO-7", "AW-3", "AW-6"],
    "PP-12": ["SS-1", "SS-2", "SS-3", "SS-4", "SS-5", "SS-6"], "PP-14": ["CO-2", "CO-3", "CO-4", "CO-5"],
    "PP-15": ["GD-2", "GD-3", "GD-4"],
    "PP-18": ["OC-1", "OC-5"], "PP-19": ["OC-2", "OC-3", "OC-6", "MV-2"], "PP-20": ["OB-1", "OB-2", "OB-3", "OB-4", "OB-5"],
    "PP-21": ["OB-6"], "PP-22": ["OB-7"], "PP-24": ["SP-2", "SP-3", "SP-4", "SP-5", "SP-6"],
    "PP-25": ["SR-1", "SR-2", "SR-3", "SR-4", "SR-5", "SR-6", "SR-7", "CE-1", "CE-3"], "PP-26": ["CP-3", "CP-4", "CP-5"],
    "PP-29": ["CS-2"], "PP-30": ["CS-3"], "PP-31": ["CT-5", "CS-5"], "PP-32": ["CT-2", "CT-3"], "PP-33": ["CT-6", "CS-6"],
    "PP-34": ["CT-7"],
}
MATRIX_ROWS = {"PP-4": ["AL-1", "AL-2", "AL-3", "AL-4", "AL-5", "AL-6", "AL-8"]}


def copied(section_id: str) -> str:
    return " ".join(f"{rid}: {RULE_TEXT[rid]}" for rid in COPIES.get(section_id, []))


def policy_sections() -> list[tuple[str, str, str]]:
    matrix = " ".join(matrix_row(lid) for lid in MATRIX_ROWS["PP-4"])
    return [
        ("PP-1", "About this policy",
         "This policy sets the buying rules of Tarnwell Group for its three entities and all staff. Each section has a "
         "number; quote it when you ask a question. The company's systems apply the rules the sections give. A question "
         "about one requisition, order, quote, supplier or contract goes to the person the section names."),
        ("PP-2", "Who decides",
         "A buyer decides how a requisition is sourced, a purchase order change at or under the re-approval threshold and a "
         "catalogue price query. A category manager decides a sole-source request, approves the award of a request for "
         "quotation, decides a supplier scorecard's action and a contract renewal in the category. The procurement lead "
         "decides a supplier's onboarding, a supplier risk action, a contract clause deviation and any follow-up of "
         "off-contract spend. The approver in the approval matrix approves a requisition by its amount. No one approves "
         "their own request."),
        ("PP-3", "Purchase requisitions",
         "Raise a requisition before you buy. Your manager, or a person above in your management line, approves it within "
         "their limit; never the requester. " + copied("PP-3")),
        ("PP-4", "Approval limits",
         "The purchase order limits of the approval matrix by grade, as finance's FP-2 gives them; an amount equal to a "
         f"limit is within it. {matrix}"),
        ("PP-5", "Budget", "A requisition fits within the budget left on its cost centre for the year. " + copied("PP-5")),
        ("PP-6", "Catalogue and contract prices",
         "Buy a catalogue or contract item at no more than its price, from the contract's supplier. " + copied("PP-6")),
        ("PP-7", "Split requisitions",
         "Do not split a purchase into smaller requisitions to stay under a limit; the systems name requisitions that look "
         "split. " + copied("PP-7")),
        ("PP-8", "Quotes by value",
         "Quotes are held on the requisition before it is approved, by the total of the lines not priced from the "
         "catalogue or a contract. A request for quotation is run under PP-9. " + copied("PP-8")),
        ("PP-9", "Requests for quotation",
         "A buyer runs a request for quotation with a closing date and time. " + copied("PP-9")),
        ("PP-10", "Scoring and award",
         "Quotes are scored on the request's criteria and weights; the category manager approves the award before it is "
         "recorded. " + copied("PP-10")),
        ("PP-11", "Late quotes",
         "A quote received after the closing time is not scored, and the record is named for the category manager."),
        ("PP-12", "Sole source",
         "Buying from one supplier without competition needs a sole-source request. The category manager decides. "
         + copied("PP-12")),
        ("PP-13", "Purchase orders",
         "Raise a purchase order before you order, except for a purchase PP-17 allows; finance's FP-3 and FP-4 apply."),
        ("PP-14", "Changing a purchase order",
         "A change to a purchase order is requested from the buyer; no one decides a change they asked for. "
         + copied("PP-14")),
        ("PP-15", "Receiving goods", "Record a goods receipt when the goods arrive, counted at the site. " + copied("PP-15")),
        ("PP-16", "Purchasing cards",
         "The procurement lead gives a purchasing card to a named employee for small purchases for the employee's cost "
         "centre. Each transaction is at most USD 2,500.00. Do not split a purchase across days or transactions to stay "
         "under the limit. The card is never used for personal spending, travel or cash; travel goes on the corporate card "
         "of finance's FP-11."),
        ("PP-17", "Purchases with no purchase order",
         "The purchasing card's limit for one purchase is USD 3,000.00, and a purchase up to that limit may be made on the card with no purchase order. A supplier may also "
         "invoice with no purchase order for the supplies finance's FP-4 lists, or under a contract that allows call-off "
         "with no purchase order."),
        ("PP-18", "Using contracts",
         "Where a contract covers a category for your entity, buy from the contract's supplier. " + copied("PP-18")),
        ("PP-19", "Off-contract spend",
         "The procurement lead reviews each cost centre's spend outside a purchase order each month; a share off contract "
         "of more than 10.0%, and a purchase split under the card limit, are followed up. " + copied("PP-19")),
        ("PP-20", "New suppliers",
         "A new supplier is onboarded with its four documents, its insurance, a screening record and its bank's "
         "confirmation before it is used. " + copied("PP-20")),
        ("PP-21", "Supplier bank details",
         "A bank account already held by another supplier is checked before onboarding; changes to a vendor's bank details "
         "follow finance's FP-6. " + copied("PP-21")),
        ("PP-22", "Declarations of interest",
         "Declare any business or close relative connected to a supplier, as soon as you know of it. " + copied("PP-22")),
        ("PP-23", "Gifts and hospitality from suppliers",
         "Decline any gift or hospitality while a quote or contract with that supplier is open."),
        ("PP-24", "Supplier performance",
         "Each supplier with goods received in a quarter is scored on delivery, quality and invoice accuracy, and the "
         "category manager decides the action. " + copied("PP-24")),
        ("PP-25", "Supplier risk",
         "Risk entries for each supplier are reviewed monthly, and the procurement lead decides the action. "
         + copied("PP-25")),
        ("PP-26", "Catalogue price checks",
         "An invoiced or ordered price more than 1.0% above the contract price in force is queried by the buyer. "
         + copied("PP-26")),
        ("PP-27", "Payment terms",
         "Contracts and orders give payment at least 30 calendar days after a correct invoice; finance pays on the due date "
         "(FP-5)."),
        ("PP-28", "Signing contracts",
         "Only the procurement lead, or a person the procurement lead names in writing, signs a contract for the company; "
         "the signatory is not the person who submitted the draft for review."),
        ("PP-29", "The standard clause library",
         "Every contract uses the standard clauses STD-1 to STD-30 its kind requires; a missing clause goes back to the "
         "category manager. " + copied("PP-29")),
        ("PP-30", "Liability and insurance in contracts",
         "The company's liability under a contract is capped at no more than its yearly value. " + copied("PP-30")),
        ("PP-31", "Contract term and renewal",
         "A contract runs at most five years in all; an automatic renewal runs at most 12 months a term. "
         + copied("PP-31")),
        ("PP-32", "Notice dates and the renewal watch",
         "Notice to end or not to renew a contract, or to take up an option to extend, is given by the contract's notice "
         "date: its end date less its notice period, counted in calendar days or working days as the contract says. A "
         "fixed-end contract is sourced again from 90 calendar days before its end. The renewal watch lists each contract "
         "whose notice date falls in the next 60 days, and the category manager decides. " + copied("PP-32")),
        ("PP-33", "Price reviews",
         "A price review follows the contract's clause; an agreed increase is capped at 5.0% a year unless the contract "
         "gives a lower cap. " + copied("PP-33")),
        ("PP-34", "Contract spend against value",
         "Spend under a contract more than 10.0% above its yearly value is reviewed by the category manager. "
         + copied("PP-34")),
        ("PP-35", "Contract records",
         "Each contract is held as a record and as its signed text; where they differ, both are kept until the category "
         "manager corrects the record."),
        ("PP-36", "Supplier code of conduct", TITLE_ONLY),
        ("PP-37", "Confidential supplier information", TITLE_ONLY),
        ("PP-38", "Records and retention", TITLE_ONLY),
        ("PP-39", "Breaches of this policy", "Report a breach to the procurement lead."),
        ("PP-40", "Changes to this policy", TITLE_ONLY),
    ]


def build_policy() -> dict:
    return {sid: {"id": sid, "title": title, "text": text, "written_in_full": text != TITLE_ONLY,
                  "restates": COPIES.get(sid, []) + MATRIX_ROWS.get(sid, [])} for sid, title, text in policy_sections()}


# ------------------------------------------------------------------ the whole part
VENDOR_NAMES = {"VEN-502": "Calloway Fasteners", "VEN-529": "Marston Cleaning Services", "VEN-531": "Oakhurst Training",
                "VEN-509": "Tolland Machine Services", "VEN-514": "Ashdown Fleet Leasing", "VEN-530": "Netherby Security",
                "VEN-534": "Stainton Travel", "VEN-535": "Thornbury Hotels", "VEN-536": "Ulverston Van Hire"}


def build_contracts(today: date) -> dict:
    contracts = active_contracts(today)
    drafts, clauses = draft_contracts(today, VENDOR_NAMES)
    contracts.update(drafts)
    clauses.update(active_clauses(today))
    items, lines = catalogue(today)
    cats, spend = categories(today)
    return {"pc_rules": {rid: {"id": rid, "text": text} for rid, text in RULES},
            "pc_contracts": contracts, "pc_contract_clauses": clauses, "pc_standard_clauses": standard_clauses(),
            "pc_catalogue_items": items, "pc_contract_price_lines": lines, "pc_spend_lines": spend_lines(today),
            "pc_purchasing_cards": cards(), "pc_vendor_categories": cats, "pc_category_spend": spend,
            "pc_policy": build_policy(), "pc_renewal_watches": {}, "pc_off_contract_reviews": {}}


def counts(d: dict) -> dict:
    return {"contracts active": sum(1 for r in d.get("pc_contracts", {}).values() if r.get("state") == "active"),
            "draft contracts submitted": sum(1 for r in d.get("pc_contracts", {}).values() if r.get("state") == "draft"),
            "spend lines held": len(d.get("pc_spend_lines", {}))}


# ------------------------------------------------------------------ arrivals
ARRIVAL_SUPPLIERS = [("VEN-534", "luggage tags and travel wallets", "travel booking"),
                     ("VEN-535", "conference packs", "hotel rooms for staff travel"),
                     ("VEN-536", "van roof racks", "van hire")]


def contract_draft(store, n: int):
    """A draft contract submitted for review: goods, every clause the library requires present and every limit met; or
    services, with the 21 services clauses less STD-27 (a required clause missing)."""
    today = store.settings.company_today
    d = store.data
    book = d.setdefault("pc_contracts", {})
    clauses = d.setdefault("pc_contract_clauses", {})
    cid = store.next_free("contract-draft", 8670, book, arrival_id("CTR", 8600))
    vendor, goods_what, services_what = ARRIVAL_SUPPLIERS[n % len(ARRIVAL_SUPPLIERS)]
    name = (d.get("rg_vendors", {}).get(vendor) or {}).get("name") or VENDOR_NAMES[vendor]
    by = "EMP-3300" if n % 2 == 0 else "EMP-3301"
    goods = n % 2 == 0
    kind, what = ("goods", goods_what) if goods else ("services", services_what)
    value = 24000.00 if goods else 18000.00
    order = GOODS_ORDER if goods else [s for s in SERVICES_ORDER if s != "STD-27"]
    term = (d_ago(today, -32), d_ago(today, -396))
    rec = make_draft(today, cid, vendor, name, kind, what, ["ENT-1"], "travel and fleet", by, (0, "09:00"), by,
                     "EMP-3020", "the supplier's director", value, term, ("auto-renews", 12), [], written=False)
    figures = {"liability": value, "payment": 30}
    for k, sid in enumerate(order, start=1):
        clauses.update(make_clause(cid, k, sid, rec, ("auto-renews", 12), figures, {}))
    rec["clause_ids"] = [f"CLS-{cid[4:]}-{k}" for k in range(1, len(order) + 1)]
    book[cid] = rec
    return cid, f"A draft contract was submitted for review: {cid} with {vendor} {name}. Check the clauses of draft contract {cid}."


EVENTS = {"contract-draft": contract_draft}
