"""Seed of the declarations part of the compliance system: the declaration rules RX-GC-1 to RX-GC-4, the customer list
RXCU-1 to RXCU-3, the live tenders RXTN-1 and RXTN-2 with their bidders, the gift, hospitality and conflict
declarations RXGD-1 to RXGD-14, and the weekly reviews RXGW-9101 to RXGW-9106. The week RXGW-9106, with RXGD-10 to
RXGD-14, holds the cases of the change decide_declaration (systems/compliance_decisions.py), and no agent's tests read it.

Staff declare the gifts and hospitality they give or receive and any conflict of interest. Each week the compliance
officer reviews the week's declarations against the thresholds, the vendor and customer lists and the live tenders:
those over a threshold, those missing the manager's approval, and those that name a bidder in a live tender. Gifts and
Conflicts Declaration Review reads one week with every declaration measured. It reaches no view about the person who
made a declaration.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

THRESHOLDS = {"gift": 100, "hospitality": 250}

RULES = [
    ("RX-GC-1", "Threshold", f"A gift over USD {THRESHOLDS['gift']} or hospitality over USD {THRESHOLDS['hospitality']}, "
     "given or received, is over threshold. A value at the threshold is not over it."),
    ("RX-GC-2", "Approval", "A declaration over threshold, and every conflict of interest, needs the approval of the "
     "declarant's manager on file."),
    ("RX-GC-3", "Live tender", "A declaration that names a bidder in a live tender is listed, whatever its value."),
    ("RX-GC-4", "No view of the person", "The review lists declarations. It reaches no view about the person who made "
     "one."),
]

CUSTOMERS = [("RXCU-1", "Brackenford Building Supplies"), ("RXCU-2", "Ellery Construction"),
             ("RXCU-3", "Northgate Housing Trust")]

# tender, title, bidders (third parties), closes (days before the company date; negative: still open)
TENDERS = [
    ("RXTN-1", "Galvanising of fittings, 2027 to 2029", ["RXV-6"], -20),
    ("RXTN-2", "Office cleaning at Northgate, 2026", ["RXV-5"], 90),
]

# declaration, declarant, kind, given or received, the other party (an id of a list, or a name), value in USD (None for
# a conflict), approved by (None: no approval on file), days before the company date, what was declared
DECLARATIONS = [
    ("RXGD-1", "EMP-3021", "gift", "received", "RXV-1", 60, None, 3, "A bottle of wine at the year-end visit."),
    ("RXGD-2", "EMP-3300", "hospitality", "received", "RXV-6", 180, None, 4,
     "Dinner after a site visit to the galvanising works."),
    ("RXGD-3", "EMP-3040", "hospitality", "given", "RXCU-1", 400, "EMP-3039", 2,
     "Tickets and dinner at the trade show for the customer's buyers."),
    ("RXGD-4", "EMP-3036", "gift", "received", "RXV-4", 150, None, 5, "A hamper from the haulier."),
    ("RXGD-5", "EMP-3019", "conflict", "", "RXV-3", None, None, 3,
     "A member of the declarant's family works at the data centre provider."),
    ("RXGD-6", "EMP-3029", "gift", "received", "Holloway Quay Traders", 40, None, 1, "A desk calendar and pens."),
    ("RXGD-7", "EMP-3017", "hospitality", "received", "RXV-2", 250, None, 2, "Lunch at the payroll bureau's seminar."),
    ("RXGD-8", "EMP-3041", "gift", "received", "RXCU-2", 30, None, 4, "A box of chocolates."),
    ("RXGD-9", "EMP-3301", "gift", "received", "RXV-5", 500, "EMP-3020", 6,
     "A voucher from the cleaning contractor, after its tender closed."),
    ("RXGD-10", "EMP-3048", "hospitality", "given", "RXCU-2", 300, None, 2,
     "Dinner for the customer's site team at the end of a job."),
    ("RXGD-11", "EMP-3047", "hospitality", "received", "RXV-6", 120, None, 2, "Lunch at the galvanising works."),
    ("RXGD-12", "EMP-3048", "gift", "received", "Holloway Quay Traders", 120, None, 1, "A shop voucher at the end of a job."),
    ("RXGD-13", "EMP-3047", "conflict", "", "RXV-4", None, None, 1, "The declarant's brother drives for the haulier."),
    ("RXGD-14", "EMP-3048", "hospitality", "received", "RXCU-3", 250, None, 1, "Tickets to a match."),
]
# The declarations the compliance team recorded as cash or a cash equivalent, such as a voucher.
CASH_EQUIVALENTS = ("RXGD-12",)

# week, the declarations of the week
WEEKS = [
    ("RXGW-9101", ["RXGD-1", "RXGD-2"]),
    ("RXGW-9102", ["RXGD-3", "RXGD-4"]),
    ("RXGW-9103", ["RXGD-5"]),
    ("RXGW-9104", ["RXGD-6", "RXGD-7", "RXGD-9"]),
    ("RXGW-9105", ["RXGD-8"]),
    ("RXGW-9106", ["RXGD-10", "RXGD-11", "RXGD-12", "RXGD-13", "RXGD-14"]),
]
STATUS = "awaiting the compliance officer"
ARRIVALS = [0, 1]


def week_record(today: date, wid, declarations) -> dict:
    return {"id": wid, "week_ending": today.isoformat(), "declaration_ids": list(declarations), "status": STATUS}


def build(today: date) -> dict:
    return {
        "cp_declaration_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "cp_customers": {c: {"id": c, "name": n} for c, n in CUSTOMERS},
        "cp_tenders": {t: {"id": t, "title": n, "bidder_ids": list(b), "closes_on": d_ago(today, c)}
                       for t, n, b, c in TENDERS},
        "cp_declarations": {
            g: {"id": g, "declarant_id": e, "kind": k, "direction": dr, "party": p, "value_usd": v, "approved_by": a,
                "declared_on": d_ago(today, n), "what": w, **({"cash_equivalent": True} if g in CASH_EQUIVALENTS else {})}
            for g, e, k, dr, p, v, a, n, w in DECLARATIONS},
        "cp_declaration_weeks": {w[0]: week_record(today, *w) for w in WEEKS},
    }


def counts(d: dict) -> dict:
    return {"declarations": len(d.get("cp_declarations", {})), "declaration weeks": len(d.get("cp_declaration_weeks", {}))}


def _arrive(store, n: int):
    """A new week: the declarations of a week on file, reviewed again."""
    row = WEEKS[ARRIVALS[n % len(ARRIVALS)]]
    wid = f"RXGW-{9901 + n}"
    store.data["cp_declaration_weeks"][wid] = week_record(store.settings.company_today, wid, row[1])
    return wid, f"The week's declarations, {wid}, were gathered for review. They await the compliance officer."


EVENTS = {"declaration-week": _arrive}
