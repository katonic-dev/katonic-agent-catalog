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
                 "for the supplier's answer. A difference that its latest saved match shows is settled first, by the supplier's "
                 "answer to a query or a claim.",
         "how_to_test": "status is approved; query is empty or query_answer is filled; no delivery note of the same po_number has "
                        "the status claim_sent; and no line of the latest match shows a difference that neither answer covers."},
        {"rule_id": "AP-2", "applies_to": "payment",
         "text": f"The payment is the invoice total less every agreed difference, with the {TAX_PERCENT} percent tax on that "
                 "difference.",
         "how_to_test": "total, less the amount of each debit note on the order's deliveries, less the amount of the credit in "
                        "query_answer. A debit note that came off an earlier payment is not taken off again."},
        {"rule_id": "AP-3", "applies_to": "payment",
         "text": f"The payment is scheduled for the due date, {PAYMENT_TERMS_DAYS} days from the invoice date, not earlier.",
         "how_to_test": "scheduled_for is the due_date of the invoice."},
        {"rule_id": "AP-4", "applies_to": "claim and query",
         "text": "A difference is taken off once: by a debit note from a claim or by a credit from a query, never both.",
         "how_to_test": "A credit and a debit note on the same order can both stand only when the credit is no more than the "
                        "differences on the invoice that the claim does not ask for, such as a price or a charge."},
        {"rule_id": "AP-5", "applies_to": "claim and query",
         "text": "A supplier may accept a claim or a query in full, in part or not at all. The amount agreed is never more than "
                 "the amount asked for.",
         "how_to_test": "A claim asks for total_claimed of the version that was sent. A query asks for the sum of net_difference "
                        "in the lines of the latest saved match that charge too much. Both are net of tax."},
    ],
    "what_the_rules_do_not_decide": "The rules do not say whether a claim or a query is right. The supplier answers it, and a "
                                    "person in accounts payable decides what to do with the answer.",
}
