"""Purchasing: the rules a payment to a supplier keeps. Data only."""

from __future__ import annotations

from .seed_base import VAT_RATE
from .seed_purch import PAYMENT_TERMS_DAYS

TAX_PERCENT = round(VAT_RATE * 100)

PAYMENT_RULES = {
    "document": "Supplier Payment Rules", "version": "1.0", "owner": "Head of Finance",
    "notice": "Rowanmere Group is simulated, and so are these rules. They are not the rules of any real retailer.",
    "payment_terms_days": PAYMENT_TERMS_DAYS, "tax_percent": TAX_PERCENT,
    "rules": [
        {"rule_id": "AP-1", "applies_to": "payment",
         "text": "An invoice is paid only when it is approved, and when no query on it and no claim on its delivery is waiting "
                 "for the supplier's answer."},
        {"rule_id": "AP-2", "applies_to": "payment",
         "text": f"The payment is the invoice total less every agreed difference, with the {TAX_PERCENT} percent tax on that "
                 "difference."},
        {"rule_id": "AP-3", "applies_to": "payment",
         "text": f"The payment is scheduled for the due date, {PAYMENT_TERMS_DAYS} days from the invoice date, not earlier."},
        {"rule_id": "AP-4", "applies_to": "claim and query",
         "text": "A difference is taken off once: by a debit note from a claim or by a credit from a query, never both."},
        {"rule_id": "AP-5", "applies_to": "claim and query",
         "text": "A supplier may accept a claim or a query in full, in part or not at all. The amount agreed is never more than "
                 "the amount asked for."},
    ],
    "what_the_rules_do_not_decide": "The rules do not say whether a claim or a query is right. The supplier answers it, and a "
                                    "person in accounts payable decides what to do with the answer.",
}
