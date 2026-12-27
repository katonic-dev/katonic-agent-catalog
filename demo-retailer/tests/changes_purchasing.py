"""The changes of the purchasing system that rest on a rule, and a valid call of each. change_tables.py says what each
table holds and joins them for the tests of the whole service."""
from conftest import H

OPERATIONS = {"purchasing": {"record_claim_answer": "change", "record_query_answer": "change", "get_payment_rules": "read",
                             "record_invoice_payment": "change"}}
CALLS = {
    "record_claim_answer": ("post", "/purchasing/delivery-notes/DN-4149/claim/answer",
                            {"answer": "part_accepted", "amount_accepted": 200.0, "suppliers_words": "We accept 200.00 of it.",
                             "answered_on": "2026-11-24", "recorded_by": "C. Payer"}),
    "record_query_answer": ("post", "/purchasing/invoices/INV-6417/query/answer",
                            {"answer": "credit", "credit_net": 180.0, "draft_version": 1, "suppliers_words": "We credit the charge.",
                             "answered_on": "2026-11-24", "recorded_by": "C. Payer"}),
    "get_payment_rules": ("get", "/purchasing/payment-rules", None),
    "record_invoice_payment": ("post", "/purchasing/invoices/INV-88214/payment",
                               {"amount": 13409.0, "scheduled_for": "2026-12-30", "scheduled_by": "C. Payer"}),
}
PEOPLE = {"recorded_by", "scheduled_by"}
WORDS = {"suppliers_words"}
DECIMALS = [("record_claim_answer", "amount_accepted"), ("record_query_answer", "credit_net"), ("record_invoice_payment", "amount")]
WHOLE = [("record_query_answer", "draft_version")]


def match_line(field, item, mark, net, invoice_says="as invoiced", order_says="as ordered"):
    return {"field": field, "item": item, "invoice_says": invoice_says, "order_says": order_says, "mark": mark, "net_difference": net}


def first(client):
    """Save or change what the calls of this file rest on."""
    onions = {"kind": "damaged", "item": "Onions, white", "note_says": "800 kg", "received": "680 kg", "quantity_claimed": 120,
              "unit": "kg", "amount_claimed": 336.0}
    for path, body in (
            ("/delivery-notes/DN-4149/claim", {"lines": [onions], "proposed_next_step": "send_claim", "message": "120 kg were crushed."}),
            ("/delivery-notes/DN-4149/claim/send", {"sent_by": "F. Receiver"}),
            ("/invoices/INV-6417/match", {"lines": [match_line("not_on_order", "Delivery charge", "not_on_order", 180.0)],
                                          "proposed_next_step": "query_the_supplier"}),
            ("/invoices/INV-6417/query", {"raised_by": "C. Payer", "message": "The delivery charge is not on the order."}),
            ("/invoices/INV-88214/match", {"lines": [match_line("price", "Mozzarella, shredded", "agrees", 0.0)],
                                           "proposed_next_step": "ready_for_approval"}),
            ("/invoices/INV-88214/approve", {"approved_by": "C. Payer"})):
        r = client.post(f"/purchasing{path}", json=body, headers=H)
        assert r.status_code == 200, (path, r.text[:300])
