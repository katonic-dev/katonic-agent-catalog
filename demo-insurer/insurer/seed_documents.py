"""Seed data, documents and delivery: each document the insurer has sent to a customer, how it went out and what became of it.

The other systems decide what is written. This one holds the sending: the channel, whether it arrived, and a signature
where one was asked for. Every record is simulated.
"""

from __future__ import annotations

from datetime import date

from .seed_policy import d_ago

SIGNATURE_DAYS = 14
EMAIL_WAIT_DAYS = 2
POST_DAYS = 5

DELIVERY_RULES = {
    "rules_id": "TMI-DOC-DR-1", "title": "Document delivery rules", "version": "1",
    "rules": [
        {"rule_id": "DR-1", "text": "A document goes by email only to a customer who has agreed to paperless documents. To any other customer it goes by post."},
        {"rule_id": "DR-2", "text": f"An email is delivered or it bounces. An email with neither after {EMAIL_WAIT_DAYS} days is sent again by post. A bounced email is sent again by post."},
        {"rule_id": "DR-3", "text": f"A letter by post is taken as delivered {POST_DAYS} days after it is sent, unless it comes back. A letter that comes back is not delivered: the address is checked with the customer before it is sent again."},
        {"rule_id": "DR-4", "text": "A notice of cancellation that was not delivered gives no notice. The billing team is told before the policy is cancelled, and the notice is sent again."},
        {"rule_id": "DR-5", "text": f"A document sent for signature is open for {SIGNATURE_DAYS} days. Unsigned after that it has expired and is sent again. A declined signature goes to the handler of the record."},
        {"rule_id": "DR-6", "text": "A document that was delivered, or signed, is not sent again."},
    ],
}

#  number, holder, policy, kind, about, channel, sent_ago, outcome, outcome_ago, detail, signature (None or (status, ago))
SENT = [
    (9901, "Corwin Ashgrove", "POL-2001", "policy_schedule", "POL-2001", "post", 150, "delivered", 145, "", None),
    (9902, "Henrietta Quillby", "POL-2006", "billing_reminder", "DLQ-9304", "email", 26, "delivered", 26, "", None),
    (9903, "Henrietta Quillby", "POL-2006", "notice_of_cancellation", "DLQ-9304", "email", 21, "delivered", 21, "", None),
    (9904, "Teodor Brackwell", "POL-2009", "notice_of_cancellation", "DLQ-9305", "email", 15, "delivered", 15, "", None),
    (9905, "Caspian Holloway", "POL-2016", "notice_of_cancellation", "DLQ-9306", "post", 14, "returned", 6, "Returned by the post: addressee not known at this address.", None),
    (9906, "Aldous Pennicott", "POL-2007", "claim_letter", "CLM-4007", "email", 2, "delivered", 2, "", None),
    (9907, "Ludovic Harrowell", "POL-2013", "cancellation_confirmation", "PTX-5015", "email", 40, "bounced", 40, "The mailbox does not accept mail.", None),
    (9908, "Teodor Brackwell", "POL-2009", "settlement_acceptance_form", "CLM-4009", "email", 16, "delivered", 16, "", ("viewed", 15)),
    (9909, "Ottoline Pembrey", "POL-2017", "settlement_acceptance_form", "CLM-4013", "email", 5, "delivered", 5, "", ("signed", 4)),
    (9910, "Rufus Tregarth", "POL-2018", "settlement_acceptance_form", "CLM-4014", "email", 3, "delivered", 3, "", ("sent", 3)),
    (9911, "Isolde Farrowmere", "POL-2015", "settlement_acceptance_form", "CLM-4011", "email", 6, "delivered", 6, "", ("declined", 2)),
    (9912, "Odalys Fenwright", "POL-2004", "billing_reminder", "DLQ-9301", "email", 7, "sent", None, "", None),
    (9913, "Ansel Whitlocke", "POL-2014", "billing_reminder", "DLQ-9308", "post", 3, "sent", None, "", None),
    (9914, "Yvaine Corrimond", "POL-2010", "claim_letter", "CLM-4010", "post", 9, "sent", None, "", None),
]


def build_documents(today: date, customers: dict) -> dict:
    by_name = {c["name"]: c for c in customers.values()}
    docs = {}
    for number, holder, policy_id, kind, about, channel, sent_ago, outcome, outcome_ago, detail, signature in SENT:
        doc_id = f"OUT-{number}"
        docs[doc_id] = {
            "document_id": doc_id, "kind": kind, "customer_id": by_name[holder]["customer_id"], "customer": holder,
            "policy_id": policy_id, "about": about, "channel": channel, "sent_on": d_ago(today, sent_ago),
            "sent_to": by_name[holder]["email"] if channel == "email" else by_name[holder]["address"],
            "outcome": outcome, "outcome_on": d_ago(today, outcome_ago) if outcome_ago is not None else None,
            "outcome_detail": detail,
            "signature": ({"asked": True, "status": signature[0], "status_on": d_ago(today, signature[1])} if signature else None),
            "replaces": None, "replaced_by": None, "review_drafts": []}
    return {"dc_rules": {DELIVERY_RULES["rules_id"]: DELIVERY_RULES}, "dc_documents": docs}
