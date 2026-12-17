"""Version 1.5: one valid call for each operation of the cash office and payments systems.

test_operations.py adds them to its table so that every operation of the service is called once, in an order in
which each change comes after what it needs. test_version_1_5.py uses the same bodies.
"""

SESSION = "TS-S104-1123-T5"
SLIP = "DS-S104-1123-03"
TILL_NOTE = {
    "outcome": "explained",
    "findings": [{"kind": "drop_differs_from_the_safe_count", "amount": -48.00,
                  "record_ids": ["CM-S104-T5-01", SLIP, "SF-S104-1123-03"],
                  "what_the_records_show": "The drop is keyed as 202.00 and the safe log counted 250.00 for the same slip."}],
    "unexplained_amount": 0.0, "proposed_next_steps": ["correct_the_drop"],
    "summary": "The till closed 48.00 short. The drop slip was keyed 48.00 low. The safe count explains all of it (CO-4).",
    "drafted_by": "a test"}
DROP_CORRECTION = {"amount": 250.00, "corrected_by": "C. Officer", "note": "Corrected to the safe count."}
CASH_SALE = "TX-R031-T2-0830"
TENDER_CORRECTION = {"authorisation_code": "3031291", "corrected_by": "C. Officer", "note": "The terminal took 35.00 at 18:13."}
FLOAT_SESSION = "TS-R014-1123-T1"
FLOAT_CORRECTION = {"amount": 104.50, "corrected_by": "C. Officer", "note": "The last close left 104.50."}

SETTLEMENT_NOTE = {
    "breaks": [
        {"kind": "payment_not_settled", "amount": -46.95, "record_ids": ["PAY-58139-1", "RM-58139"],
         "what_the_records_show": "Captured for 46.95 and in no settlement 13 days after capture."},
        {"kind": "payment_settled_twice", "amount": 58.95, "record_ids": ["PAY-58125-1", "STL-261104", "STL-261105"],
         "what_the_records_show": "One payment of 58.95 is in two settlements."},
        {"kind": "settlement_line_for_an_unknown_payment", "amount": 37.40, "record_ids": ["PAY-57904-1", "STL-261116"],
         "what_the_records_show": "The settlement pays 37.40 for a payment the system does not hold."}],
    "unexplained_amount": 0.0, "proposed_next_steps": ["raise_with_the_card_company", "issue_the_refund"],
    "summary": "Three of the breaks, with the settlements they are in.", "drafted_by": "a test"}
DISPUTE = "DSP-7101"
DISPUTE_RESPONSE = {
    "proposed_response": "challenge",
    "evidence": [{"record": "delivery_scan", "record_id": "RM-58140",
                  "what_it_shows": "The carrier's last scan on 2026-11-15 says the parcel was handed to the customer at the door."},
                 {"record": "return_request", "record_id": "RR-2611-04",
                  "what_it_shows": "The customer asked to return an item of this order after the delivery date."}],
    "explanation": "Product not received, and the last scan says the parcel was handed to the customer (PY-8). The evidence "
                   "date is the retailer date, which is in time (PY-7).",
    "drafted_by": "a test"}
REFUND_PAYMENT = "PAY-58118-1"
REFUND = {"amount": 28.00, "reason": "approved_refund_on_the_order", "issued_by": "P. Desk",
          "note": "Approved on 2026-11-12 and overdue."}

CALLS_1_5 = {
    "get_cash_office_rules": ("get", "/cashoffice/rules", None),
    "list_till_sessions": ("get", "/cashoffice/sessions", None),
    "get_till_session": ("get", f"/cashoffice/sessions/{SESSION}", None),
    "list_till_transactions": ("get", f"/cashoffice/transactions?session_id={SESSION}", None),
    "get_till_transaction": ("get", f"/cashoffice/transactions/{CASH_SALE}", None),
    "list_safe_entries": ("get", "/cashoffice/safe", None),
    "get_till_reconciliation": ("get", f"/cashoffice/sessions/{SESSION}/reconciliation", None),
    "get_trading_day_summary": ("get", "/cashoffice/sites/R-058/trading-day", None),
    "list_till_reconciliation_notes": ("get", "/cashoffice/notes", None),
    "save_till_reconciliation_note": ("post", f"/cashoffice/sessions/{SESSION}/notes", TILL_NOTE),
    "record_drop_correction": ("post", f"/cashoffice/sessions/{SESSION}/drops/{SLIP}/correction", DROP_CORRECTION),
    "record_tender_correction": ("post", f"/cashoffice/transactions/{CASH_SALE}/tender-correction", TENDER_CORRECTION),
    "record_float_correction": ("post", f"/cashoffice/sessions/{FLOAT_SESSION}/float-correction", FLOAT_CORRECTION),
    "get_payment_rules": ("get", "/payments/rules", None),
    "list_card_payments": ("get", "/payments/payments?order_number=RM-58156", None),
    "get_card_payment": ("get", f"/payments/payments/{REFUND_PAYMENT}", None),
    "list_card_refunds": ("get", "/payments/refunds", None),
    "list_settlements": ("get", "/payments/settlements", None),
    "get_settlement": ("get", "/payments/settlements/STL-261118", None),
    "get_settlement_reconciliation": ("get", "/payments/reconciliation", None),
    "list_settlement_reconciliation_notes": ("get", "/payments/reconciliation/notes", None),
    "save_settlement_reconciliation_note": ("post", "/payments/reconciliation/notes", SETTLEMENT_NOTE),
    "list_card_disputes": ("get", "/payments/disputes", None),
    "get_card_dispute": ("get", f"/payments/disputes/{DISPUTE}", None),
    "save_dispute_response": ("post", f"/payments/disputes/{DISPUTE}/response", DISPUTE_RESPONSE),
    "send_dispute_response": ("post", f"/payments/disputes/{DISPUTE}/send", {"sent_by": "P. Desk"}),
    "issue_refund": ("post", f"/payments/payments/{REFUND_PAYMENT}/refunds", REFUND),
}
