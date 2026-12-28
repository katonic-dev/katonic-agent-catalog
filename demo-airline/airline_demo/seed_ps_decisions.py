"""Seed of the passenger system, the part of the decisions and the payments on claims: the passenger desk's own rules,
PDA-1 to PDA-6, with the figures they set, and the ledger of the payments made to passengers (TPY-7701 onward).

The charter's rules (CE-1 to CE-6, BG-1 to BG-5) say what a passenger is owed. These say who may decide, how much, and
how a payment is made and voided. The ledger starts with the one payment the bookings record, CPA-77012 on BKG-5101. It
was made for no claim the system holds and its payer is not recorded, so both are left empty.
"""

from __future__ import annotations

from datetime import date

from .seed_common import rules_by_id
from .seed_passenger import BAGGAGE_LIMIT, RECEIPT_ABOVE, booking_records

OFFICER_LIMIT = 750

DESK_RULES = [
    ("PDA-1", "Authority to accept a claim",
     f"A claims officer and a baggage claims officer accept up to USD {OFFICER_LIMIT} on one claim; exactly USD "
     f"{OFFICER_LIMIT} is within it. Above it the claims manager accepts a compensation claim and the baggage claims manager "
     "a baggage claim. Either role may decline a claim of its own desk, except one with every rule of the charter met and an "
     "amount to accept. While a rule of the charter cannot be told, a claim is neither accepted nor declined. A claim is "
     "decided once.",
     {"compensation_levels": [{"role": "claims officer", "limit_usd": OFFICER_LIMIT},
                              {"role": "claims manager", "limit_usd": None}],
      "baggage_levels": [{"role": "baggage claims officer", "limit_usd": OFFICER_LIMIT},
                         {"role": "baggage claims manager", "limit_usd": None}]}),
    ("PDA-2", "What counts on a baggage claim",
     f"An item counts when a receipt is held for it, or when it is claimed at USD {RECEIPT_ABOVE} or less. One claim is "
     f"accepted for at most USD {BAGGAGE_LIMIT:,}. A claim that meets BG-1, BG-2 and BG-3 may be accepted for the items that "
     "count, up to that limit, when BG-4 or BG-5 is not met.",
     {"no_receipt_up_to_usd": RECEIPT_ABOVE, "claim_limit_usd": BAGGAGE_LIMIT}),
    ("PDA-3", "One limit for one bag",
     f"The claims accepted on one bag's tag come to at most USD {BAGGAGE_LIMIT:,} together, and an item counted on one of "
     "them is not counted again on another.", {"tag_limit_usd": BAGGAGE_LIMIT}),
    ("PDA-4", "Paying a claim",
     "A claim is paid once, only when it is accepted, for the amount decided, and by someone other than the person who "
     "decided it."),
    ("PDA-5", "Voiding a payment",
     "A payment is voided once, with a reason, by the claims manager, whichever desk decided the claim. The claim is then to "
     "be paid again.", {"roles": ["claims manager"]}),
    ("PDA-6", "Accepted once for one flight",
     "Compensation is accepted on one claim only for one flight of one booking. A second claim for the same booking and "
     "flight may be declined while the first is accepted."),
]


def payments(today: date) -> list[dict]:
    """The payments the bookings record, as rows of the ledger, so the two agree at the start."""
    out = []
    for b in booking_records(today):
        for p in b["compensation_paid"]:
            out.append({"id": f"TPY-{7701 + len(out)}", "kind": "compensation", "claim_id": None, "booking_id": b["id"],
                        "flight_id": p["flight_id"], "paid_to": b["lead_passenger"], "amount_usd": p["amount_usd"],
                        "reference": p["reference"], "status": "paid", "paid_by": None, "paid_on": p["paid_on"], "void": None})
    return out


def build_decisions(today: date) -> dict:
    return {"ps_desk_rules": rules_by_id(DESK_RULES), "ps_payments": {p["id"]: p for p in payments(today)}}
