"""Documents and delivery: what was sent to a customer, by which channel, whether it arrived and whether it was signed."""

from __future__ import annotations

from ..company import C

import copy
from datetime import date
from typing import Literal

from fastapi import Path, Query
from pydantic import Field

from ..common import Ctx, ForgivingModel, conflict, make_subapp, not_found, paged, reg
from ..seed_documents import EMAIL_WAIT_DAYS, POST_DAYS, SIGNATURE_DAYS

KEY = "documents"
TITLE = "Documents and delivery"
LINE = ("Each document sent to a customer: the channel, whether it was delivered, bounced or returned, the signature where one "
        "was asked for, and the next step the delivery rules give.")

LIMIT = Query(50, ge=1, le=200, description="How many rows to return in one page, from 1 to 200.")
OFFSET = Query(0, ge=0, description="How many rows to skip. Use next_offset of the last answer.")
NEXT = Literal["none", "wait", "resend_by_post", "check_the_address_then_resend", "resend_for_signature", "refer_to_the_handler"]


class DeliveryReview(ForgivingModel):
    finding: str = Field(..., min_length=1, description="What the record shows, with the dates and the ids read.")
    rule_id: str | None = Field(None, description="The delivery rule the finding rests on, for example DR-3.")
    proposal: NEXT = Field(..., description="The next step proposed. The system gives the step the rules give in get_outbound_document.")
    tell: str = Field("", description="Who else must be told and why, for example the billing team for an undelivered notice of cancellation.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")


class Outcome(ForgivingModel):
    outcome: Literal["delivered", "bounced", "returned"] = Field(..., description="What became of the document.")
    detail: str = Field("", description="What the mail system or the post said. Needed for bounced and returned.")
    recorded_by: str = Field(..., min_length=1, description="The person who records it.")


class Resend(ForgivingModel):
    channel: Literal["email", "post"] = Field(..., description="How the document goes out again.")
    address_confirmed_with_the_customer: bool = Field(False, description="true when the customer has confirmed the address. Needed "
                                                                         "after a letter came back.")
    sent_by: str = Field(..., min_length=1, description="The person who sends it again.")


def measure(data: dict, doc: dict, today: date) -> dict:
    """The one next step the delivery rules give for a document, with the rule and the reason."""
    customer = data["cu_customers"][doc["customer_id"]]
    paperless = customer["consents"]["paperless_documents"]
    days = (today - date.fromisoformat(doc["sent_on"])).days
    sig = doc["signature"]
    out = {"days_since_sent": days, "customer_agreed_to_paperless": paperless, "delivered": doc["outcome"] == "delivered",
           "tell_the_billing_team": False}

    def step(name, rule, reason):
        return {**out, "next_step": name, "rule": rule, "reason": reason}

    if doc["replaced_by"]:
        return step("none", "DR-6", f"Sent again as {doc['replaced_by']}. Read that document.")
    undelivered_notice = doc["kind"] == "notice_of_cancellation" and doc["outcome"] in ("bounced", "returned")
    out["tell_the_billing_team"] = undelivered_notice
    extra = " It is a notice of cancellation: it gave no notice, and the billing team is told before the policy is cancelled (DR-4)." if undelivered_notice else ""
    if doc["channel"] == "email" and not paperless and doc["outcome"] != "delivered":
        return step("resend_by_post", "DR-1", "The customer has not agreed to paperless documents, and this went by email." + extra)
    if doc["outcome"] == "bounced":
        return step("resend_by_post", "DR-2", f"The email bounced: {doc['outcome_detail']}" + extra)
    if doc["outcome"] == "returned":
        return step("check_the_address_then_resend", "DR-3", f"The letter came back: {doc['outcome_detail']} It was not delivered." + extra)
    if doc["outcome"] == "sent":
        if doc["channel"] == "email":
            if days > EMAIL_WAIT_DAYS:
                return step("resend_by_post", "DR-2", f"The email was sent {days} days ago and is neither delivered nor bounced. The wait is {EMAIL_WAIT_DAYS} days.")
            return step("wait", "DR-2", f"The email was sent {days} days ago. The wait is {EMAIL_WAIT_DAYS} days.")
        if days >= POST_DAYS:
            out["delivered"] = True
            return step("none", "DR-3", f"The letter was sent {days} days ago and has not come back: it is taken as delivered at {POST_DAYS} days.")
        return step("wait", "DR-3", f"The letter was sent {days} days ago. It is taken as delivered at {POST_DAYS} days.")
    if sig:
        if sig["status"] == "signed":
            return step("none", "DR-6", f"Signed on {sig['status_on']}.")
        if sig["status"] == "declined":
            return step("refer_to_the_handler", "DR-5", f"The customer declined to sign on {sig['status_on']}.")
        if days > SIGNATURE_DAYS:
            return step("resend_for_signature", "DR-5", f"Sent for signature {days} days ago and not signed. It was open for {SIGNATURE_DAYS} days and has expired.")
        return step("wait", "DR-5", f"Sent for signature {days} days ago; open for {SIGNATURE_DAYS} days.")
    return step("none", "DR-6", "Delivered.")


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE,
                      description=f"Simulated. The sending of documents at {C.name}. The other systems decide "
                                  "what is written; this one holds how each document went out, whether it arrived and whether "
                                  "it was signed. The system counts the days and gives the one next step the delivery rules "
                                  "give. Sending a document again and recording an outcome are changes for a named person.")
    st = ctx.store
    d = lambda: st.data
    today = lambda: ctx.settings.insurer_today

    def doc_or_404(document_id: str) -> dict:
        doc = d()["dc_documents"].get(document_id)
        if not doc:
            raise not_found("document", document_id, "Use list_outbound_documents to find ids.")
        return doc

    def view(doc: dict) -> dict:
        return {**{k: v for k, v in doc.items() if k != "review_drafts"}, "measured": measure(d(), doc, today()),
                "review_drafts_on_file": len(doc["review_drafts"]), "read_on": today().isoformat()}

    @reg(app, "get", "/rules", "get_delivery_rules", "Get the document delivery rules",
         "Read the delivery rules, DR-1 to DR-6: which channel a customer's documents go by, how long an email and a letter are "
         "waited for, what happens to a bounced email and a returned letter, what an undelivered notice of cancellation means, "
         "and how long a document stays open for signature. Quote a rule by its id.")
    def get_delivery_rules():
        return next(iter(d()["dc_rules"].values()))

    @reg(app, "get", "/documents", "list_outbound_documents", "List the documents sent to customers",
         "List the documents sent to customers, newest first. Each row gives the document id, the kind (for example "
         "notice_of_cancellation or settlement_acceptance_form), the customer, the record it is about, the channel, the outcome "
         "(sent, delivered, bounced or returned), the signature status when one was asked for, and the next step the rules give. "
         "Filter by customer, by the record it is about, or with needs_action for the documents whose next step is not none and "
         "not wait. The list is paged: the answer gives count, total, limit, offset and next_offset, which is empty on the last page.")
    def list_outbound_documents(customer_id: str | None = Query(None, description="Only this customer's documents, for example CUS-6007."),
                                about: str | None = Query(None, description="Only documents about this record: a claim, a policy, a delinquency."),
                                needs_action: bool = Query(False, description="true for only the documents that need a step now."),
                                limit: int = LIMIT, offset: int = OFFSET):
        rows = []
        for doc in sorted(d()["dc_documents"].values(), key=lambda x: (x["sent_on"], x["document_id"]), reverse=True):
            m = measure(d(), doc, today())
            if (customer_id and doc["customer_id"] != customer_id) or (about and about not in (doc["about"], doc["policy_id"])):
                continue
            if needs_action and m["next_step"] in ("none", "wait"):
                continue
            rows.append({"document_id": doc["document_id"], "kind": doc["kind"], "customer_id": doc["customer_id"],
                         "customer": doc["customer"], "about": doc["about"], "channel": doc["channel"], "sent_on": doc["sent_on"],
                         "outcome": doc["outcome"], "signature_status": doc["signature"]["status"] if doc["signature"] else None,
                         "next_step": m["next_step"]})
        return paged(rows, limit, offset)

    @reg(app, "get", "/documents/{document_id}", "get_outbound_document", "Get one sent document with its delivery, measured",
         "Read one sent document: the kind, the customer, the record it is about, the channel, where it was sent, the outcome with "
         "its date and what the mail system or the post said, and the signature status when one was asked for. Under measured the "
         "system gives the days since it was sent, whether the customer agreed to paperless documents, whether the document counts "
         "as delivered, the one next step the delivery rules give (none, wait, resend_by_post, check_the_address_then_resend, "
         "resend_for_signature or refer_to_the_handler) with the rule and the reason, and whether the billing team must be told. "
         "Use these and count no days yourself. The text of the document is in the system that wrote it.")
    def get_outbound_document(document_id: str = Path(..., description="Document id, for example OUT-9905.")):
        return view(doc_or_404(document_id))

    @reg(app, "get", "/documents/{document_id}/drafts", "list_delivery_review_drafts", "List the delivery reviews saved on a document",
         "Read every delivery review saved on a document, each with its version number, who wrote it and when. A review is "
         "somebody's draft and changes nothing.")
    def list_delivery_review_drafts(document_id: str = Path(..., description="Document id, for example OUT-9905.")):
        drafts = doc_or_404(document_id)["review_drafts"]
        return {"count": len(drafts), "items": drafts, "document_id": document_id}

    @reg(app, "post", "/documents/{document_id}/reviews", "save_delivery_review", "Save a review of a document's delivery (draft)",
         "Save a review of one document's delivery: the finding, the rule, the next step proposed and who else must be told. This "
         "is a draft: stored with who wrote it, a time and a version number, earlier versions kept. It sends nothing and records "
         "no outcome.")
    def save_delivery_review(body: DeliveryReview, document_id: str = Path(..., description="Document id, for example OUT-9905.")):
        with st.lock:
            v = st.add_draft(doc_or_404(document_id), "review_drafts", body.model_dump(exclude={"drafted_by"}), body.drafted_by)
        return {"applied": True, "kind": "draft", "draft": v}

    @reg(app, "post", "/documents/{document_id}/outcome", "record_delivery_outcome", "Record what became of a sent document (change)",
         "Record that a document was delivered, that its email bounced or that its letter came back. This is a change and needs "
         "the name of the person who records it. Refused with 409 when an outcome is already recorded, when bounced is recorded "
         "on a letter or returned on an email, or when bounced or returned gives no detail.")
    def record_delivery_outcome(body: Outcome, document_id: str = Path(..., description="Document id, for example OUT-9912.")):
        doc = doc_or_404(document_id)
        if doc["outcome"] != "sent":
            raise conflict(f"{document_id} already has the outcome {doc['outcome']}. Nothing was changed.")
        if (body.outcome == "bounced") != (doc["channel"] == "email") and body.outcome != "delivered":
            raise conflict(f"{document_id} went by {doc['channel']}: an email bounces and a letter is returned. Nothing was changed.")
        if body.outcome != "delivered" and not body.detail.strip():
            raise conflict(f"An outcome of {body.outcome} needs what the mail system or the post said. Nothing was changed.")
        with st.lock:
            doc.update(outcome=body.outcome, outcome_on=today().isoformat(), outcome_detail=body.detail)
            st.save()
        return {"applied": True, "kind": "change", "document": view(doc)}

    @reg(app, "post", "/documents/{document_id}/resend", "resend_document", "Send a document again (change)",
         "Send a document again as a new document that replaces it. This is a change and needs the name of the person who sends "
         "it. Refused with 409 when the rules give no resend for the document (it was delivered or signed, it is still within "
         "its wait, it was already sent again, or a declined signature goes to the handler), when email is asked for a customer "
         "who has not agreed to paperless documents, when the rules give post and email is asked, or when a letter came back and "
         "the address is not confirmed with the customer. The new document starts with the outcome sent; a document for "
         "signature is open again from the insurer date.")
    def resend_document(body: Resend, document_id: str = Path(..., description="Document id, for example OUT-9905.")):
        doc = doc_or_404(document_id)
        m = measure(d(), doc, today())
        if m["next_step"] not in ("resend_by_post", "check_the_address_then_resend", "resend_for_signature"):
            raise conflict(f"The delivery rules give no resend for {document_id}: the next step is {m['next_step']}. {m['reason']} Nothing was sent.")
        if body.channel == "email" and not m["customer_agreed_to_paperless"]:
            raise conflict(f"{doc['customer']} has not agreed to paperless documents (DR-1). Send it by post. Nothing was sent.")
        if body.channel == "email" and m["next_step"] != "resend_for_signature":
            raise conflict(f"The rules give post for {document_id} ({m['rule']}). Nothing was sent.")
        if m["next_step"] == "check_the_address_then_resend" and not body.address_confirmed_with_the_customer:
            raise conflict(f"The letter {document_id} came back. The address is confirmed with the customer before it is sent again (DR-3). Nothing was sent.")
        with st.lock:
            new_id = st.next_free("outbound", 9951, d()["dc_documents"], lambda k: f"OUT-{k}")
            customer = d()["cu_customers"][doc["customer_id"]]
            new = copy.deepcopy({k: v for k, v in doc.items() if k != "review_drafts"})
            new.update(document_id=new_id, channel=body.channel, sent_on=today().isoformat(), outcome="sent", outcome_on=None,
                       outcome_detail="", sent_to=customer["email"] if body.channel == "email" else customer["address"],
                       replaces=document_id, replaced_by=None, review_drafts=[], sent_by={"name": body.sent_by},
                       signature={"asked": True, "status": "sent", "status_on": today().isoformat()} if doc["signature"] else None)
            d()["dc_documents"][new_id] = new
            doc["replaced_by"] = new_id
            st.save()
        return {"applied": True, "kind": "change", "document": view(new), "replaces": document_id,
                "tell_the_billing_team": m["tell_the_billing_team"]}

    return app
