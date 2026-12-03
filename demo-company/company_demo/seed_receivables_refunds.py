"""Receivables, part 4: the customer refund requests RFR-67xx with the receipts CRC-67xx and credit notes CRN-67xx they
name, and the refund rules RV-1 to RV-6 (Customer Refund Review).

A refund request holds the customer, the entity, the amount, the day it was asked, the last four digits of the bank
account the refund is to be paid to, the receipt and the credit note it names (either may be missing) and the approval
recorded on it (who and when, or none). A receipt holds the customer, the day received, the amount, the last four digits
of the account it came from and the amount already refunded on it. A credit note holds the customer, the day issued and the
amount.

Cases: RFR-6701 (every check matched, USD 5,000.00 approved by the credit controller, exactly at the limit), RFR-6702 (the
refund is more than the credit note and is to be paid to another account than the receipt came from: mismatch), RFR-6703
(no approval recorded), RFR-6704 (approved by the credit controller above the limit), RFR-6706 (no credit note named:
cannot tell). RFR-6799 is not held.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at, d_ago

RV_RULES = [
    ("RV-1", "A refund is paid only against a credit note issued to the same customer, and the refund is the credit note's "
             "amount."),
    ("RV-2", "A refund is never more than the cash received on the receipt it names, less any amount already refunded on "
             "that receipt."),
    ("RV-3", "A refund is paid to the bank account the receipt came from."),
    ("RV-4", "The credit controller approves a refund up to and including USD 5,000.00, and the finance controller any "
             "refund. A refund with no approval, or approved by someone whose limit it is above, waits for an approval "
             "within the limit."),
    ("RV-5", "The receipt and the credit note a request names are the same customer's as the request."),
    ("RV-6", "A request that names no receipt, or no credit note, cannot be checked against it: that check cannot be told."),
]

RECEIPTS = [  # id, customer, days before, amount, from account ending, already refunded
    ("CRC-6701", "CUS-605", 40, 7500.00, "4418", 0.00),
    ("CRC-6702", "CUS-602", 33, 4200.00, "2257", 0.00),
    ("CRC-6703", "CUS-609", 29, 3150.00, "6610", 0.00),
    ("CRC-6704", "CUS-612", 26, 9800.00, "3072", 0.00),
    ("CRC-6706", "CUS-615", 21, 2600.00, "5149", 0.00),
]
CREDIT_NOTES = [  # id, customer, days before, amount
    ("CRN-6701", "CUS-605", 12, 5000.00),
    ("CRN-6702", "CUS-602", 10, 1980.00),
    ("CRN-6703", "CUS-609", 9, 3150.00),
    ("CRN-6704", "CUS-612", 8, 6400.00),
]
REQUESTS = [  # id, customer, entity, amount, days before, pay to ending, receipt, credit note, approved by, approved days before
    ("RFR-6701", "CUS-605", "ENT-2", 5000.00, 7, "4418", "CRC-6701", "CRN-6701", "EMP-3012", 5),
    ("RFR-6702", "CUS-602", "ENT-2", 2180.00, 6, "9031", "CRC-6702", "CRN-6702", "EMP-3012", 4),
    ("RFR-6703", "CUS-609", "ENT-2", 3150.00, 5, "6610", "CRC-6703", "CRN-6703", None, None),
    ("RFR-6704", "CUS-612", "ENT-3", 6400.00, 5, "3072", "CRC-6704", "CRN-6704", "EMP-3012", 3),
    ("RFR-6706", "CUS-615", "ENT-2", 1150.00, 4, "5149", "CRC-6706", None, "EMP-3012", 2),
]


def build_refunds(today: date) -> dict:
    receipts = {r[0]: {"id": r[0], "customer_id": r[1], "received_on": d_ago(today, r[2]), "amount": r[3],
                       "from_account_ending": r[4], "already_refunded": r[5]} for r in RECEIPTS}
    notes = {n[0]: {"id": n[0], "customer_id": n[1], "issued_on": d_ago(today, n[2]), "amount": n[3],
                    "state": "issued"} for n in CREDIT_NOTES}
    requests = {}
    for rid, cus, ent, amount, days, ending, receipt, note, by, when in REQUESTS:
        requests[rid] = {"id": rid, "customer_id": cus, "entity_id": ent, "amount": amount, "requested_on": d_ago(today, days),
                         "pay_to_account_ending": ending, "receipt_id": receipt, "credit_note_id": note,
                         "approved_by": by, "approved_at": at(today, when, "11:20") if by else None,
                         "state": "waiting for payment"}
    return {"ar_refund_requests": requests, "ar_refund_receipts": receipts, "ar_refund_credit_notes": notes}
