"""Procurement, part 2 (group 2): the supplier desk.

Prospective suppliers (SUP-) with their onboarding checks (SOB-), declarations of interest (DOI-), the delivery promises,
receipt inspections and invoice returns kept beside the payables records, the supplier risk register (SRK-), the vendors'
procurement categories with twelve months of paid spend by category, the catalogue items (CAT-8401 to CAT-8411) with their
contract price lines (CPL-8501 to CPL-8513), and the rules OB-1 to OB-9, SP-1 to SP-9, SR-1 to SR-9 and CP-1 to CP-9.

Cases: SOB-8201 to SOB-8205; the scorecards of VEN-504, VEN-507, VEN-511, VEN-537, VEN-512 and VEN-501 for the last
complete quarter; the risk reviews of VEN-504, VEN-520, VEN-503, VEN-501, VEN-507 and VEN-511; the catalogue price checks of
VEN-525, VEN-538, VEN-540, VEN-537, VEN-518 and VEN-512 for the current month. SOB-8299 and VEN-599 are not held. The
purchase orders, receipts and invoices are payables records (seed_payables_procurement_suppliers). Every date is a day
counted back from the company date, but for those the scorecards and the price checks read: the promises and the returns are
placed in the last complete quarter, and CPL-8506 to CPL-8509 by the company's month (seed_procurement_days). Arrivals take SUP-8170 and SOB-8270 upward.

A catalogue item here names its words in `item_words`, not `item`, so the requisition check of group 1 (which matches a
catalogue item's `item` to a requisition line) reads none of these items.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at, d_ago, d_ahead
from .seed_payables_bank import account, account_number
from .seed_procurement_days import arrival_id, in_last_quarter, in_month, in_this_month

RULES = [
    ("OB-1", "Four documents are held: a certificate of registration, a tax registration certificate, a public liability "
             "insurance certificate and the supplier's signed acceptance of the supplier code of conduct. Each one missing is "
             "not met."),
    ("OB-2", "Each document with an expiry date is in date on the 30th calendar day after today. A document expiring exactly "
             "on the 30th day meets the rule; one expiring earlier does not."),
    ("OB-3", "The public liability cover is at least USD 1,000,000.00. Cover of exactly USD 1,000,000.00 meets the rule."),
    ("OB-4", "A screening record from the screening service is held, run in the 30 days up to today, the day it was run "
             "counted: a record run on the 30th day before today meets the rule, one run on the 31st day before it does not. "
             "A result of \"no match\" meets "
             "the rule. A result of \"possible match\" or \"match\" is a control point, given in the service's words; the "
             "agent does not say whether it is right."),
    ("OB-5", "The supplier's bank has confirmed the account by letter: the holder is the supplier's legal name and the "
             "account is the one on the onboarding form."),
    ("OB-6", "A bank account on the form that is already held by a vendor in the register or by another prospective "
             "supplier is a control point. It is named with the record that holds it."),
    ("OB-7", "A declaration of interest by an employee that names an owner of the supplier, or its registered address, is a "
             "control point. It is named with the declaration, and nothing is said of the employee beyond what the "
             "declaration records."),
    ("OB-8", "Where two records of the check (the onboarding form, the registration extract, the bank's letter) give "
             "different details, both stand."),
    ("OB-9", "These rules cover a company registered in Meridia, Ostrenia or Calvaro. For a company registered elsewhere, the "
             "rules hold nothing."),
    ("SP-1", "A scorecard covers one vendor and one calendar quarter. It counts the goods receipt lines with a receipt date "
             "in the quarter and the vendor's invoices with an invoice date in the quarter; credit notes are left out."),
    ("SP-2", "On-time delivery: a receipt line is on time when its receipt date is on or before the promised date of its PO "
             "line. A line received on the promised date is on time. The rate is the lines on time over all lines. The "
             "target is 95.0% or more."),
    ("SP-3", "Quality: the accepted rate is the quantity received less the quantity rejected on receipt, over the quantity "
             "received, all lines together. The target is 98.0% or more; exactly 98.0% meets it."),
    ("SP-4", "Invoice accuracy: an invoice is matched first time when it was approved for payment without being returned to "
             "the vendor. The rate is the invoices matched first time over all invoices. The target is 90.0% or more."),
    ("SP-5", "The weighted score is 40% of the on-time rate, 30% of the accepted rate and 30% of the invoice accuracy rate, "
             "each rate to one decimal, the score to one decimal."),
    ("SP-6", "Bands: a score of 90.0 or more is \"keep as approved\"; 75.0 to 89.9 is \"review with the supplier\"; below "
             "75.0 is \"an improvement plan\". A score exactly on 90.0 or 75.0 falls in the higher band. The band follows "
             "the score alone; a rate below its target is named in its row."),
    ("SP-7", "A goods receipt recorded by the employee who raised or approved the PO is a control point, named in a row of "
             "its own. It does not change the figures."),
    ("SP-8", "Where two records give a receipt's date or quantity (the goods receipt, the vendor's delivery note signed at "
             "the site), both stand, and the system gives the rates, score and band each way."),
    ("SP-9", "These rules measure delivery against the promised date. Where the company itself recorded a change to a "
             "promised date, the rules hold nothing on which date counts, and the system gives the figures both ways."),
    ("SR-1", "A certificate or insurance entry that has expired, or expires within 30 calendar days after today (the 30th "
             "day included), is act. One expiring from the 31st to the 60th day, both included, is watch. One expiring on "
             "the 61st day or later is clear."),
    ("SR-2", "The vendor's share of its category's spend in the twelve months to the end of last month, worked out by the "
             "system, above 70.0% is watch. A share of exactly 70.0% is clear."),
    ("SR-3", "A change to the vendor's payment terms asked or applied, or a bank detail change applied, in the 90 days up to "
             "today (the day counted) is watch. A bank change applied on the 90th day before today counts; one applied on "
             "the 91st day before it does not."),
    ("SR-4", "An open quality incident is watch; one open more than 30 days is act. A closed incident is not marked."),
    ("SR-5", "The latest credit rating, as the rating service recorded it: A or B is clear, C is watch, D or E is act."),
    ("SR-6", "Where two records give one entry different figures (a certificate on file and the insurer's letter), both "
             "stand, and the system gives the level and the band each way."),
    ("SR-7", "The band: any act, or three or more watch, is \"act now\"; one or two watch is \"watch\"; none is \"no "
             "action\"."),
    ("SR-8", "These rules cover the kinds in SR-1 to SR-5 and SR-9. An entry of another kind: the rules hold nothing on it."),
    ("SR-9", "A bank change request for the vendor in payables, received and not yet decided, is a control point, named in a "
             "row of its own with its record."),
    ("CP-1", "The check covers the vendor's invoice lines dated in the month, and the lines of its purchase orders approved "
             "in the month that no invoice line in the month covers. A line's date is the invoice date, or the PO's "
             "approval date."),
    ("CP-2", "A line is matched to a catalogue item of the vendor by its item words, whole words, ignoring case. A line that "
             "matches no item is not in the catalogue and is named; its price is not checked."),
    ("CP-3", "The price in force is the item's contract price line whose valid-from and valid-to include the line's date, "
             "both days included."),
    ("CP-4", "A unit price at most 1.0% above the price in force is within tolerance. Exactly 1.0% above is within; any "
             "price below is within."),
    ("CP-5", "For a line over tolerance, the overcharge is the unit price less the price in force, times the quantity, to "
             "the cent. The month's overcharge is the sum of the lines' overcharges."),
    ("CP-6", "An item whose last price line ended before the line's date, with none in force, has an expired price line. It "
             "is named, and the system gives the difference against the last price."),
    ("CP-7", "A contract price line created after the date of a line it prices, with a valid-from on or before that date, is "
             "a control point, named in a row of its own. The system gives the line against the price line that was in "
             "force on the line's date before it was created."),
    ("CP-8", "Where two price lines for the item are in force on the line's date at different prices, both stand, and the "
             "system gives the figures against each."),
    ("CP-9", "These rules cover the unit prices of catalogue items. A surcharge or index adjustment line: the rules hold "
             "nothing on it, and it is not counted as not in the catalogue."),
]

REQUIRED_DOCUMENTS = ("certificate of registration", "tax registration certificate",
                      "public liability insurance certificate", "code of conduct acceptance")
SCREENING_SERVICE = "the screening service"
LISTS_CHECKED = ["the restricted-parties list of Meridia", "the regional restricted-parties list"]


# ------------------------------------------------------------------ prospective suppliers and onboarding checks
def prospective(today, sid, name, country, reg_no, address, owners, supplies, sponsor, domain, bank, ending,
                number=None) -> dict:
    acct = account(bank, sid, ending, name, None if bank in ("Marrowgate Bank", "Kesterby Bank") else
                   {"Ostrenia Union Bank": "Ostrenia", "Calvaro Commerce Bank": "Calvaro"}[bank])
    if number:
        acct["account_number"] = number
    return {"id": sid, "legal_name": name, "country_of_registration": country, "registration_number": reg_no,
            "registered_address": address, "owners": owners, "supplies": supplies, "sponsor_id": sponsor,
            "email_domain": domain, "bank_account_on_form": acct}


def doc(today, kind, issuer, issued, expires=None, cover=None) -> dict:
    """A document of an onboarding check. Its expiry is held as the end of its last day (23:59)."""
    out = {"kind": kind, "issuer": issuer, "issued_on": d_ago(today, issued),
           "valid_until": at(today, expires, "23:59") if expires is not None else None}
    if cover is not None:
        out["cover"] = cover
    return out


def check(today, cid, sup, submitted, by, docs, screened, result, letter_bank, letter_day, letter_holder, letter_number,
          extract=None) -> dict:
    return {"id": cid, "supplier_id": sup["id"], "submitted_by": by, "submitted_at": at(today, *submitted),
            "state": "submitted", "documents": docs,
            "registration_extract": extract or {"legal_name": sup["legal_name"], "owners": list(sup["owners"]),
                                                "registered_address": sup["registered_address"],
                                                "registration_number": sup["registration_number"]},
            "screening": {"service": SCREENING_SERVICE, "run_on": d_ago(today, screened), "lists_checked": LISTS_CHECKED,
                          "result": result},
            "bank_letter": None if letter_bank is None else {
                "bank": letter_bank, "dated": d_ago(today, letter_day), "holder": letter_holder,
                "account_number": letter_number}}


def four_documents(today, tax_issued, tax_expires, cover, cover_expires, code_signed, insurer="Harbourline Assurance",
                   registry="the companies registry of Meridia", revenue="the revenue office of Meridia") -> list:
    out = [doc(today, "certificate of registration", registry, 900),
           doc(today, "tax registration certificate", revenue, tax_issued, tax_expires),
           doc(today, "public liability insurance certificate", insurer, 365 + cover_expires, cover_expires, cover)]
    if code_signed is not None:
        out.append(doc(today, "code of conduct acceptance", "signed by the supplier", code_signed))
    return out


def onboarding(today: date, vendor_529_number: str) -> tuple[dict, dict]:
    sups, checks = {}, {}
    s = prospective(today, "SUP-8101", "Ashbury Abrasives", "Meridia", "MR-448120", "4 Tanyard Lane, Northgate",
                    ["Corwen Ashbury"], "grinding and cutting discs", "EMP-3021", "ashbury-abrasives.example",
                    "Kesterby Bank", "6624")
    sups[s["id"]] = s
    checks["SOB-8201"] = check(today, "SOB-8201", s, (3, "14:20"), "EMP-3325",
                               four_documents(today, 157, -210, 1000000.00, -30, 5), 30, "no match", "Kesterby Bank", 6,
                               "Ashbury Abrasives", s["bank_account_on_form"]["account_number"])
    s = prospective(today, "SUP-8102", "Dunsford Workwear", "Meridia", "MR-512077", "17 Carder Street, Port Ilvane",
                    ["Maud Dunsford"], "protective clothing", "EMP-3022", "dunsford-workwear.example", "Marrowgate Bank",
                    "4093")
    sups[s["id"]] = s
    checks["SOB-8202"] = check(today, "SOB-8202", s, (2, "10:05"), "EMP-3325",
                               four_documents(today, 338, -12, 750000.00, -300, None), 31, "no match", "Marrowgate Bank", 4,
                               "Dunsford Workwear", s["bank_account_on_form"]["account_number"])
    s = prospective(today, "SUP-8103", "Fairholme Facility Cleaning", "Meridia", "MR-530914",
                    "Unit 9, Wharf Street, Ferry Row", ["Edric Fairholme"], "site cleaning", "EMP-3022",
                    "fairholme-cleaning.example", "Marrowgate Bank", "9151", number=vendor_529_number)
    sups[s["id"]] = s
    checks["SOB-8203"] = check(today, "SOB-8203", s, (1, "11:30"), "EMP-3325",
                               four_documents(today, 326, -400, 2000000.00, -180, 4), 3, "no match", "Marrowgate Bank", 4,
                               "Fairholme Facility Cleaning", vendor_529_number)
    s = prospective(today, "SUP-8104", "Penhallow Fixings", "Meridia", "MR-387260", "3 Foundry Yard, Northgate",
                    ["Jessamy Penhallow"], "fasteners", "EMP-3021", "penhallow-fixings.example", "Kesterby Bank", "3370")
    sups[s["id"]] = s
    checks["SOB-8204"] = check(today, "SOB-8204", s, (2, "15:40"), "EMP-3325",
                               four_documents(today, 118, -250, 1500000.00, -90, 6), 10, "no match", "Kesterby Bank", 3,
                               "Penhallow Fixings", account_number("Kesterby Bank", "SUP-8104", "3307"))
    s = prospective(today, "SUP-8105", "Varnholt Precision", "Duvessa", "DV-20418", "41 Mill Quay, Brannock, Duvessa",
                    ["Anselm Varnholt"], "precision bearings", "EMP-3021", "varnholt-precision.example",
                    "Ostrenia Union Bank", "7712")
    sups[s["id"]] = s
    checks["SOB-8205"] = check(today, "SOB-8205", s, (1, "09:15"), "EMP-3325",
                               four_documents(today, 212, -150, 1200000.00, -200, 2,
                                              registry="the companies registry of Duvessa",
                                              revenue="the revenue office of Duvessa"), 7,
                               "possible match: the company's name is close to an entry on a restricted-parties list; the "
                               "service's own review is open", "Ostrenia Union Bank", 5, "Varnholt Precision",
                               s["bank_account_on_form"]["account_number"])
    return sups, checks


def declarations(today: date) -> dict:
    return {
        "DOI-8701": {"id": "DOI-8701", "employee_id": "EMP-3033", "declared_on": d_ago(today, 120),
                     "person_named": "Edric Fairholme", "business_named": "a cleaning business in Ferry Row",
                     "address_named": None, "relation": "a close relative",
                     "words": "A close relative, Edric Fairholme, owns a cleaning business in Ferry Row."},
        "DOI-8702": {"id": "DOI-8702", "employee_id": "EMP-3029", "declared_on": d_ago(today, 200),
                     "person_named": "Corwen Ashby", "business_named": None, "address_named": None,
                     "relation": "a close relative",
                     "words": "A close relative, Corwen Ashby, works as a sales agent for engineering suppliers."},
    }


# ------------------------------------------------------------------ beside the payables records
# PO -> (line -> promised day, and for a line the company moved: (moved to day, recorded by, recorded day, why))
PROMISES = {
    "PO-7140": {1: 120, 2: 120, 3: 90, 4: 90},
    "PO-7141": {1: 125, 2: 125, 3: 95, 4: 98},
    "PO-7142": {1: 130, 2: 130, 3: 100, 4: 100},
    "PO-7143": {1: 110, 2: 110, 3: 80, 4: 80},
    "PO-7144": {1: 120, 2: 120, 3: 90, 4: 90},
    "PO-7145": {1: 125, 2: 125, 3: 92, 4: 100},
}
PROMISE_CHANGES = {("PO-7145", 4): (92, "EMP-3024", 104, "the company asked the vendor to deliver on another date in place "
                                                         "of the promised date, the press shop store being full")}
# goods receipt -> {line: quantity rejected}
REJECTED = {"GR-7240": {1: 12, 2: 8}, "GR-7241": {3: 10, 4: 0}, "GR-7242": {1: 0, 2: 0}, "GR-7243": {3: 0, 4: 0},
            "GR-7244": {1: 4, 2: 0}, "GR-7245": {3: 6, 4: 0}, "GR-7246": {1: 0, 2: 0}, "GR-7247": {3: 0, 4: 0},
            "GR-7248": {1: 0, 2: 8}, "GR-7249": {3: 12, 4: 0}, "GR-7250": {1: 5, 2: 0}, "GR-7251": {3: 0, 4: 0}}
INSPECTORS = {"GR-7242": "EMP-3035", "GR-7243": "EMP-3035", "GR-7246": "EMP-3326", "GR-7247": "EMP-3326"}
# invoice -> (returned day, reason, corrected copy day, the first copy's lines that differ)
RETURNS = {
    "INV-7349": (90, "line 3 at USD 9.40 against the purchase order's USD 9.00",
                 86, [{"po_line": 3, "item": "pallet wrap rolls", "quantity": 200, "unit_price": 9.40}]),
    "INV-7351": (89, "it invoiced the 6 control relays rejected on receipt: line 3 for 50 where 44 were accepted",
                 80, [{"po_line": 3, "item": "control relays", "quantity": 50, "unit_price": 21.00}]),
}


def beside_payables(today: date) -> tuple[dict, dict, dict]:
    promises = {}
    for po_id, lines in PROMISES.items():
        for ln, day in lines.items():
            key = f"{po_id}-{ln}"
            changes = []
            if (po_id, ln) in PROMISE_CHANGES:
                to, by, rec, why = PROMISE_CHANGES[(po_id, ln)]
                changes.append({"to_date": d_ago(today, in_last_quarter(today, to)), "recorded_by": by,
                                "recorded_on": d_ago(today, in_last_quarter(today, rec)),
                                "why": why})
            promises[key] = {"id": key, "po_id": po_id, "po_line": ln, "promised_on": d_ago(today, in_last_quarter(today, day)),
                             "company_changes": changes}
    inspections = {}
    for gr_id, lines in REJECTED.items():
        for ln, rejected in lines.items():
            key = f"{gr_id}-{ln}"
            inspections[key] = {"id": key, "gr_id": gr_id, "po_line": ln, "quantity_rejected": rejected,
                                "inspected_by": INSPECTORS.get(gr_id, "EMP-3029")}
    returns = {}
    for inv, (back, reason, corrected, first) in RETURNS.items():
        returns[f"RET-{inv}"] = {"id": f"RET-{inv}", "invoice_id": inv,
                        "returns": [{"returned_on": d_ago(today, in_last_quarter(today, back)), "returned_by": "EMP-3004", "reason": reason,
                                     "corrected_copy_received_on": d_ago(today, in_last_quarter(today, corrected))}],
                        "first_copy_lines_that_differ": first}
    return promises, inspections, returns


# ------------------------------------------------------------------ the risk register
def risk(today, rid, vendor, kind, records, source, by, day, state="open", closed=None, documents=None, **extra) -> dict:
    return {"id": rid, "vendor_id": vendor, "kind": kind, "records": records, "source": source, "recorded_by": by,
            "recorded_on": d_ago(today, day), "state": state, "closed_on": d_ago(today, closed) if closed is not None else None,
            "documents": documents or [], **extra}


def rating(today, rid, vendor, grade, day) -> dict:
    return risk(today, rid, vendor, "credit rating", f"Credit rating {grade}, as the rating service recorded it.",
                "the rating service", "the rating service", day, rating=grade)


def insurance(today, rid, vendor, expires, recorded, documents=None) -> dict:
    return risk(today, rid, vendor, "public liability insurance",
                "Public liability insurance certificate on file, with its expiry date.", "a certificate", "EMP-3327",
                recorded, documents=documents, expires_on=d_ago(today, expires))


def risk_entries(today: date) -> dict:
    out = {}
    for r in (
        insurance(today, "SRK-8301", "VEN-504", -61, 200),
        rating(today, "SRK-8302", "VEN-504", "B", 40),
        risk(today, "SRK-8313", "VEN-504", "quality incident",
             "Cracked flange castings found on a receipt at Northgate.", "a receipt", "EMP-3326", 95, state="closed",
             closed=70),
        risk(today, "SRK-8303", "VEN-520", "quality incident",
             "40 of 400 pallets with broken boards on a receipt at Ferry Row.", "a receipt", "EMP-3326", 12),
        risk(today, "SRK-8304", "VEN-520", "payment terms change",
             "The vendor asked to change its terms from 2% 10, net 30 to net 15. Not decided.", "a letter", "EMP-3327", 14,
             terms_from="2% 10, net 30", terms_to="net 15", asked_on=d_ago(today, 14), applied_on=None),
        rating(today, "SRK-8305", "VEN-520", "B", 33),
        insurance(today, "SRK-8306", "VEN-503", -20, 150),
        rating(today, "SRK-8307", "VEN-503", "A", 60),
        rating(today, "SRK-8308", "VEN-501", "B", 25),
        insurance(today, "SRK-8309", "VEN-507", -45, 160,
                  documents=[{"kind": "insurer's letter", "from": "Harbourline Assurance", "received_on": d_ago(today, 6),
                              "states": "The public liability cover ends on the date given.",
                              "cover_ends_on": d_ago(today, -15)}]),
        rating(today, "SRK-8310", "VEN-507", "A", 50),
        risk(today, "SRK-8311", "VEN-511", "change of owner",
             "The vendor's letter says the business has been bought by another group.", "a letter", "EMP-3327", 8,
             documents=[{"kind": "vendor's letter", "from": "Varley Electrical Wholesale", "received_on": d_ago(today, 9),
                         "states": "The business has been bought by another group."}]),
        rating(today, "SRK-8312", "VEN-511", "C", 9),
    ):
        out[r["id"]] = r
    return out


# ------------------------------------------------------------------ categories and spend
CATEGORY_SPEND = [
    ("castings and forgings", "VEN-504", 840000.00), ("castings and forgings", "VEN-512", 360000.00),
    ("packaging", "VEN-507", 144000.00), ("packaging", "VEN-520", 96000.00),
    ("pipe and fittings", "VEN-503", 540000.00),
    ("steel", "VEN-501", 720000.00),
    ("electrical and instruments", "VEN-511", 180000.00), ("electrical and instruments", "VEN-540", 120000.00),
]


def last_twelve_months(today: date) -> list[str]:
    """The twelve months to the end of last month, oldest first, as YYYY-MM."""
    out = []
    y, m = today.year, today.month
    for _ in range(12):
        m -= 1
        if m == 0:
            y, m = y - 1, 12
        out.append(f"{y:04d}-{m:02d}")
    return out[::-1]


def categories(today: date) -> tuple[dict, dict]:
    cats, spend = {}, {}
    for cat, vendor, total in CATEGORY_SPEND:
        cats[f"VC-{vendor}"] = {"id": f"VC-{vendor}", "vendor_id": vendor, "category": cat}
        each = round(total / 12, 2)
        for month in last_twelve_months(today):
            key = f"CSP-{vendor}-{month}"
            spend[key] = {"id": key, "category": cat, "vendor_id": vendor, "month": month, "paid_net": each,
                          "refreshed_from": "payables, at the month end"}
    return cats, spend


# ------------------------------------------------------------------ catalogue and price lines
# item, vendor, words, unit, [(line, price, valid from day, valid to day, extra)]
CATALOGUE = [
    ("CAT-8401", "VEN-525", "copier paper A4, box", "box", [("CPL-8501", 25.00, 200, -165)]),
    ("CAT-8402", "VEN-525", "toner cartridge, black", "cartridge", [("CPL-8502", 64.00, 200, -165)]),
    ("CAT-8403", "VEN-525", "ring binders", "binder", [("CPL-8503", 1.80, 200, -165)]),
    ("CAT-8404", "VEN-538", "chain sling 2 t", "sling", [("CPL-8504", 80.00, 250, -115)]),
    ("CAT-8405", "VEN-538", "shackle 3.25 t", "shackle", [("CPL-8505", 7.20, 250, -115)]),
    ("CAT-8406", "VEN-540", "digital caliper 150 mm", "caliper", [("CPL-8506", 112.00, 395, 30)]),
    ("CAT-8407", "VEN-540", "micrometer 25 mm", "micrometer", [("CPL-8507", 140.00, 29, -335)]),
    ("CAT-8408", "VEN-537", "valve seals", "seal", [("CPL-8508", 3.50, 300, 46), ("CPL-8509", 3.85, 45, -320)]),
    ("CAT-8409", "VEN-537", "mounting brackets", "bracket", [("CPL-8510", 4.75, 300, -65)]),
    ("CAT-8410", "VEN-518", "forklift hire, counterbalance 2.5 t, per week", "week",
     [("CPL-8511", 410.00, 200, -165), ("CPL-8512", 380.00, 40, -325)]),
    ("CAT-8411", "VEN-512", "forged brackets", "bracket", [("CPL-8513", 15.50, 200, -165)]),
]


def catalogue(today: date) -> tuple[dict, dict]:
    items, lines = {}, {}
    for cid, vendor, item_words, unit, price_lines in CATALOGUE:
        items[cid] = {"id": cid, "vendor_id": vendor, "item_words": item_words, "unit": unit}
        for lid, price, start, end in price_lines:
            lines[lid] = {"id": lid, "catalogue_item_id": cid, "vendor_id": vendor, "contract_id": None, "price": price,
                          "unit": unit, "valid_from": d_ago(today, start), "valid_to": d_ago(today, end),
                          "created_on": d_ago(today, start), "created_by": "EMP-3328", "valid_to_changes": []}
    # CPL-8506 ended with the month before the company's and CPL-8507 starts with the company's month
    lines["CPL-8506"]["valid_to"] = in_month(today, 1, 31)
    lines["CPL-8507"]["valid_from"] = lines["CPL-8507"]["created_on"] = in_month(today, 0, 1)
    # on the 24th, or on the company date before it, CPL-8508's valid-to was set (it ran to day -65 before) and CPL-8509 was
    # created, after PO-7149 was approved
    late = d_ago(today, in_this_month(today, 24))
    lines["CPL-8508"]["valid_to_changes"] = [{"changed_on": late, "changed_by": "EMP-3328",
                                              "valid_to_before": d_ahead(today, 65), "valid_to_after": d_ago(today, 46)}]
    lines["CPL-8509"]["created_on"] = late
    return items, lines


# ------------------------------------------------------------------ the whole part
def rule_key(rid: str) -> str:
    """The key of a rule in pc_rules. The people system already keys its own OB-1 to OB-9 (HR onboarding), and an id is
    held in one record set only, so procurement's onboarding rules are keyed PC-OB-1 to PC-OB-9; each keeps its id OB-n."""
    return f"PC-{rid}" if rid.startswith("OB-") else rid


def build_suppliers(today: date) -> dict:
    vendor_529 = account_number("Marrowgate Bank", "VEN-529", "9151")
    sups, checks = onboarding(today, vendor_529)
    promises, inspections, returns = beside_payables(today)
    cats, spend = categories(today)
    items, lines = catalogue(today)
    return {"pc_rules": {rule_key(rid): {"id": rid, "text": text} for rid, text in RULES},
            "pc_prospective_suppliers": sups, "pc_onboarding_checks": checks,
            "pc_interest_declarations": declarations(today),
            "pc_delivery_promises": promises, "pc_receipt_inspections": inspections, "pc_invoice_returns": returns,
            "pc_risk_entries": risk_entries(today), "pc_vendor_categories": cats, "pc_category_spend": spend,
            "pc_catalogue_items": items, "pc_contract_price_lines": lines,
            "pc_scorecards": {}, "pc_risk_reviews": {}, "pc_price_checks": {}}


def counts(d: dict) -> dict:
    return {"supplier onboarding checks submitted": sum(1 for r in d.get("pc_onboarding_checks", {}).values()
                                                        if r.get("state") == "submitted"),
            "supplier risk entries open": sum(1 for r in d.get("pc_risk_entries", {}).values() if r.get("state") == "open")}


# ------------------------------------------------------------------ arrivals
ARRIVAL_SUPPLIERS = [
    ("Brackenridge Seals", "gaskets and seals", "Wilmot Brackenridge", "12 Ropewalk, Northgate", "EMP-3021"),
    ("Cottesmore Hose", "hydraulic hose", "Perpetua Cottesmore", "6 Lock Street, Ferry Row", "EMP-3022"),
    ("Dimmock Filters", "air and oil filters", "Barnaby Dimmock", "2 Chandlers Row, Port Ilvane", "EMP-3302"),
]


def supplier_onboarding(store, n: int):
    """An onboarding check submitted: every rule met, or the insurance cover USD 500,000.00 short of the limit."""
    today = store.settings.company_today
    d = store.data
    sups = d.setdefault("pc_prospective_suppliers", {})
    checks = d.setdefault("pc_onboarding_checks", {})
    sid = store.next_free("supplier-onboarding-supplier", 8170, sups, lambda k: f"SUP-{k}")
    cid = store.next_free("supplier-onboarding", 8270, checks, arrival_id("SOB", 8200))
    name, supplies, owner, address, sponsor = ARRIVAL_SUPPLIERS[n % len(ARRIVAL_SUPPLIERS)]
    ending = f"{(int(sid[4:]) * 13) % 10000:04d}"
    s = prospective(today, sid, name, "Meridia", f"MR-{600000 + int(sid[4:])}", address, [owner], supplies, sponsor,
                    name.lower().replace(" ", "-") + ".example", "Kesterby Bank", ending)
    sups[sid] = s
    cover = 1000000.00 if n % 2 == 0 else 500000.00
    checks[cid] = check(today, cid, s, (0, "09:00"), "EMP-3325", four_documents(today, 64, -300, cover, -200, 1), 0,
                        "no match", "Kesterby Bank", 1, name, s["bank_account_on_form"]["account_number"])
    return cid, (f"A supplier onboarding check was submitted: {cid} for {sid} {name}. "
                 f"Check supplier onboarding {cid}.")


EVENTS = {"supplier-onboarding": supplier_onboarding}
