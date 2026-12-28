"""Payables, part 3: the expense policy EX-1 to EX-8 with its limits by category and grade band, expense claims with their
lines and receipts, company card lines, and the arrival of an expense claim.

Cases (agent 3): EXP-7501 to EXP-7505, with EXP-7513 beside EXP-7503. Plain records: EXP-7511,
EXP-7512, EXP-7514 and EXP-7515, approved by the claimant's manager and paid. Company card lines exist only where a case
names one.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at, d_ago
from .seed_ledger_journals import month_name

EX_RULES = [
    ("EX-1", "Limits by category and grade band (G1 to G3, G4 to G5, G6 to G7). An amount equal to a limit is within it."),
    ("EX-2", "A receipt is held for every line of USD 25.00 or more. A line of exactly USD 25.00 needs one."),
    ("EX-3", "The meal lines of one day are added up and compared with the daily meal limit for the grade."),
    ("EX-4", "Mileage is paid at USD 0.45 a km. The claim's amount is compared with the kilometres times the rate."),
    ("EX-5", "The approver is the claimant's manager in the register, is not the claimant, and holds an expense limit of at "
             "least the claim total. A claim over USD 1,000.00 also needs a countersign by grade G6 or above in the claimant's "
             "management line. An approver who is not the manager, or who is the claimant, is named as a control point."),
    ("EX-6", "Two or more claims by the same claimant submitted on the same day, each USD 1,000.00 or less and together over "
             "USD 1,000.00, are a split claim. It is named as a control point."),
    ("EX-7", "Each line is submitted within 60 calendar days of its expense date. A line submitted on the 60th day is in time."),
    ("EX-8", "A category not in the EX-1 table: the policy holds nothing for it."),
]

BANDS = ("G1 to G3", "G4 to G5", "G6 to G7")
# category in the policy, how the limit counts, the limit by band (None: actual cost), the words of the line categories
POLICY = [
    ("hotel", "per night", (160.0, 200.0, 260.0), ("hotel night",)),
    ("meals (breakfast, lunch, dinner)", "per day", (60.0, 75.0, 90.0), ("breakfast", "lunch", "dinner")),
    ("taxi", "per trip", (50.0, 50.0, 50.0), ("taxi",)),
    ("rail and air fares", "actual cost, standard class", None, ("rail fare", "air fare")),
    ("mileage in a private car", "USD 0.45 a km", None, ("mileage",)),
    ("parking and tolls", "actual cost", None, ("parking", "tolls")),
    ("training courses and conferences", "actual cost", None, ("training course", "conference")),
    ("phone and internet at home", "a month", (40.0, 40.0, 40.0), ("phone and internet at home",)),
]
MILEAGE_RATE = 0.45
RECEIPT_FROM = 25.00
MEAL_WORDS = ("breakfast", "lunch", "dinner")
SPLIT_LIMIT = 1000.00
LATE_AFTER_DAYS = 60


def band_of(grade: str | None) -> int | None:
    n = int(str(grade or "G0")[1:] or 0)
    return None if not n else (0 if n <= 3 else 1 if n <= 5 else 2)


def policy_of(category: str) -> tuple | None:
    return next((p for p in POLICY if category in p[3]), None)


def ln(today, no, category, day, amount, receipt=None, *, km=None, description="", card=None) -> dict:
    """receipt: None for no receipt, True for one giving the line's amount, or the amount it gives."""
    held = receipt is not None
    return {"line": no, "category": category, "description": description or category, "expense_date": d_ago(today, day),
            "amount": amount, "km": km,
            "receipt": {"held": held, "amount": (amount if receipt is True else receipt) if held else None},
            "card_line_id": card}


def claim(today, cid, claimant, submitted, approver, lines, *, state="submitted", purpose="", approved=None, paid=None) -> dict:
    return {"id": cid, "claimant_id": claimant, "submitted_at": at(today, *submitted), "approver_id": approver,
            "purpose": purpose, "lines": lines, "state": state, "countersigned_by": None,
            "approved_on": d_ago(today, approved) if approved is not None else None,
            "paid_on": d_ago(today, paid) if paid is not None else None}


def build_expenses(today: date) -> dict:
    claims, cards = {}, {}

    def add(rec):
        claims[rec["id"]] = rec

    add(claim(today, "EXP-7501", "EMP-3040", (6, "09:30"), "EMP-3039", [
        ln(today, 1, "rail fare", 13, 64.00, True, description="rail fare to Northgate, standard class"),
        ln(today, 2, "hotel night", 13, 200.00, True, description="hotel night in Northgate"),
        ln(today, 3, "dinner", 13, 48.50, True),
        ln(today, 4, "lunch", 12, 18.00),
        ln(today, 5, "taxi", 12, 25.00, True, description="taxi to a customer's site"),
    ], purpose="visit to key accounts in Northgate"))
    add(claim(today, "EXP-7502", "EMP-3047", (4, "16:05"), "EMP-3046", [
        ln(today, 1, "mileage", 7, 106.00, km=212, description="mileage in a private car to an installation"),
        ln(today, 2, "hotel night", 7, 175.00, True),
        ln(today, 3, "lunch", 7, 22.00),
        ln(today, 4, "dinner", 7, 46.00, True),
        ln(today, 5, "parking", 6, 32.00, description="parking at the installation site"),
    ], purpose="installation at a customer's site"))
    add(claim(today, "EXP-7503", "EMP-3036", (4, "09:12"), "EMP-3036", [
        ln(today, 1, "training course", 10, 980.00, True,
           description="Oakhurst Training (VEN-531), forklift safety refresher for three drivers"),
    ], purpose="forklift safety refresher"))
    add(claim(today, "EXP-7513", "EMP-3036", (4, "09:20"), "EMP-3032", [
        ln(today, 1, "training course", 10, 960.00, True,
           description="Oakhurst Training (VEN-531), forklift safety refresher for three more drivers"),
    ], purpose="forklift safety refresher"))
    cards["CCL-8801"] = {"id": "CCL-8801", "cardholder_id": "EMP-3013", "merchant": "Thornbury Hotels, Port Ilvane",
                         "posted_on": d_ago(today, 9), "amount": 214.00}
    add(claim(today, "EXP-7504", "EMP-3013", (5, "11:40"), "EMP-3002", [
        ln(today, 1, "rail fare", 10, 58.00, True),
        ln(today, 2, "hotel night", 10, 190.00, True, description="hotel night, Thornbury Hotels, Port Ilvane", card="CCL-8801"),
        ln(today, 3, "dinner", 10, 52.00, True),
    ], purpose="budget review at Tarnwell Services"))
    add(claim(today, "EXP-7505", "EMP-3019", (3, "15:25"), "EMP-3018", [
        ln(today, 1, "home working equipment: desk chair", 4, 145.00, True),
        ln(today, 2, "phone and internet at home", 63, 40.00, True, 
           description=f"phone and internet at home, {month_name(d_ago(today, 63))}"),
    ], purpose="home working"))
    # plain claims, approved by the claimant's manager and paid
    add(claim(today, "EXP-7511", "EMP-3025", (20, "10:00"), "EMP-3024", [
        ln(today, 1, "taxi", 24, 32.00, True), ln(today, 2, "lunch", 24, 21.00, True)],
        state="paid", purpose="supplier visit", approved=18, paid=12))
    add(claim(today, "EXP-7512", "EMP-3048", (15, "17:10"), "EMP-3046", [
        ln(today, 1, "mileage", 17, 36.00, km=80), ln(today, 2, "parking", 17, 8.00)],
        state="paid", purpose="survey at a customer's site", approved=14, paid=12))
    add(claim(today, "EXP-7514", "EMP-3056", (25, "12:30"), "EMP-3045", [
        ln(today, 1, "hotel night", 28, 185.00, True), ln(today, 2, "dinner", 28, 40.00, True)],
        state="paid", purpose="service sales meeting", approved=22, paid=19))
    add(claim(today, "EXP-7515", "EMP-3010", (12, "09:05"), "EMP-3002", [
        ln(today, 1, "rail fare", 14, 72.00, True)],
        state="paid", purpose="meeting at Marrowgate Bank", approved=11, paid=5))
    return {"ap_expense_claims": claims, "ap_card_lines": cards,
            "ap_expense_rules": {rid: {"id": rid, "text": text} for rid, text in EX_RULES},
            "ap_expense_limits": {f"EXL-{i + 1}": {"id": f"EXL-{i + 1}", "category": p[0], "counts": p[1],
                                                   "limits_by_band": dict(zip(BANDS, p[2])) if p[2] else
                                                   {b: "actual cost" for b in BANDS},
                                                   "line_categories": list(p[3])} for i, p in enumerate(POLICY)}}


# ------------------------------------------------------------------ the arrival: an expense claim submitted
CLAIMANTS = [("EMP-3041", "EMP-3039"), ("EMP-3042", "EMP-3039"), ("EMP-3048", "EMP-3046"), ("EMP-3052", "EMP-3050"),
             ("EMP-3055", "EMP-3054")]


def expense_claim(store, n: int):
    today = store.settings.company_today
    claims = store.data.setdefault("ap_expense_claims", {})
    claimant, manager = CLAIMANTS[n % len(CLAIMANTS)]
    cid = store.next_free("expense-claim", 7570, claims, lambda k: f"EXP-{k}")
    kind = n % 3
    day = n // 30  # each 30 claims a day earlier, so no claimant's claims of one day pass USD 1,000.00 together (EX-6)
    if kind == 0:  # within policy
        lines = [ln(today, 1, "rail fare", day + 3, 46.00, True), ln(today, 2, "lunch", day + 3, 16.00)]
    elif kind == 1:  # a hotel over the limit for every band
        lines = [ln(today, 1, "hotel night", day + 3, 280.00, True), ln(today, 2, "dinner", day + 3, 30.00, True)]
    else:  # a receipt missing
        lines = [ln(today, 1, "taxi", day + 2, 38.00), ln(today, 2, "parking", day + 2, 12.00)]
    claims[cid] = claim(today, cid, claimant, (day, f"{9 + n % 8:02d}:00"), manager, lines, purpose="site visit")
    return cid, f"An expense claim was submitted: {cid} by {claimant}. Review expense claim {cid}."
