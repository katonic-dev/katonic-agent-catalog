"""The changes of the orders system that rest on a rule, and a valid call of each. change_tables.py says what each
table holds and joins them for the tests of the whole service."""
from conftest import H

OPERATIONS = {"orders": {"record_refund_payment": "change", "record_order_cancellation": "change"}}
CALLS = {
    "record_refund_payment": ("post", "/orders/orders/RM-58143/refunds/pay", {
        "request_id": "RR-2611-05", "draft_version": 1, "amount": 39.45, "paid_by": "P. Clerk"}),
    "record_order_cancellation": ("post", "/orders/orders/RM-58190/cancel", {
        "asked_at": "2026-11-24T12:45", "cancelled_by": "C. Agent", "reason": "The customer ordered the wrong size."}),
}
PEOPLE = {"paid_by", "cancelled_by"}
WORDS = {"reason"}
DECIMALS = [("record_refund_payment", "amount")]
WHOLE = [("record_refund_payment", "draft_version")]


def first(client):
    """Save or change what the calls of this file rest on."""
    for step, body in (("assessment", {"conditions": [{"condition": "5.2", "result": "met"}], "proposed_decision": "approve",
                                       "refund_amount": 34.5}),
                       ("approve", {"approved_by": "G. Leader"})):
        r = client.post(f"/orders/returns/RR-2611-05/{step}", json=body, headers=H)
        assert r.status_code == 200, r.text[:300]
