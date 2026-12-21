"""Customer records: one view of a person across the policy, claims, billing and conduct systems."""

from __future__ import annotations

from ..company import C

from fastapi import Path, Query
from pydantic import Field

from ..common import Ctx, ForgivingModel, make_subapp, not_found, paged, reg
from ..lifecycle import open_delinquency, position

KEY = "customers"
TITLE = "Customer records"
LINE = ("One record for each person who holds a policy: how to reach them, what they agreed to, the contacts on file, and one "
        "view of their policies, claims, billing accounts and complaints in the other systems.")

LIMIT = Query(50, ge=1, le=200, description="How many rows to return in one page, from 1 to 200.")
OFFSET = Query(0, ge=0, description="How many rows to skip. Use next_offset of the last answer.")


class ContactNote(ForgivingModel):
    channel: str = Field(..., min_length=1, description="How the contact happened or should happen: telephone, email, post or chat.")
    summary: str = Field(..., min_length=1, description="What was asked and what was said, in plain words, with the ids of the records read.")
    follow_up: str = Field("", description="What a person should do next, if anything.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE,
                      description=f"Simulated. The customer records of {C.name}. A service agent starts here "
                                  "when it has a person and not a policy number. The record holds how to reach the person and "
                                  "what they agreed to; the view of their policies, claims, billing and complaints is read from "
                                  "the other systems at the time of the call. The one save is a draft note of a contact.")
    st = ctx.store
    d = lambda: st.data
    today = lambda: ctx.settings.insurer_today

    def customer_or_404(customer_id: str) -> dict:
        c = d()["cu_customers"].get(customer_id)
        if not c:
            raise not_found("customer", customer_id, "Use search_customers with a name, an address or a policy id to find ids.")
        return c

    def policies_of(c: dict) -> list:
        return sorted((p for p in d()["policies"].values() if p["holder"] == c["name"]), key=lambda p: p["policy_id"])

    @reg(app, "get", "/customers", "search_customers", "Find customers by name, address, email or policy id",
         "Find customer records. The text is matched, whatever the case, against the name, the address, the email, the customer "
         "id and the ids of the policies the person holds. Each row gives the customer id, the name, the address and the count "
         "of policies. Two people can share a name and one person can hold several policies: read the address and the policies "
         "before you take a row as the person you mean, and ask when you cannot tell. The list is paged: the answer gives count, "
         "total, limit, offset and next_offset, which is empty on the last page.")
    def search_customers(text: str | None = Query(None, description="Part of a name, an address or an email, or a customer or policy id."),
                         limit: int = LIMIT, offset: int = OFFSET):
        rows = []
        for c in sorted(d()["cu_customers"].values(), key=lambda c: c["customer_id"]):
            held = policies_of(c)
            hay = " ".join([c["customer_id"], c["name"], c["address"], c["email"], *[p["policy_id"] for p in held]]).lower()
            if text and text.strip().lower() not in hay:
                continue
            rows.append({"customer_id": c["customer_id"], "name": c["name"], "address": c["address"], "policies": len(held)})
        return paged(rows, limit, offset)

    @reg(app, "get", "/customers/{customer_id}", "get_customer", "Get one customer with everything the insurer holds on them",
         "Read one customer in one view. From the record: name, address, year of birth, email, telephone, the preferred way to "
         "be contacted, and consents (paperless documents, marketing). From the other systems, read at the time of the call: "
         "each policy with its product and status; each claim on those policies with its type and status; each billing account "
         "with what is past due, the days past due and any open delinquency; each complaint with its status; and whether the "
         "conduct system records the person as vulnerable, with the reason and how they wish to be contacted. It ends with "
         "things_to_know: plain sentences on what a person serving this customer must not miss. Use the ids to read a record "
         "in full in its own system. Contacts on file are only counted: list_customer_contacts reads them.")
    def get_customer(customer_id: str = Path(..., description="Customer id, for example CUS-6001.")):
        c = customer_or_404(customer_id)
        data = d()
        held = policies_of(c)
        ids = {p["policy_id"] for p in held}
        claims = [{"claim_id": x["claim_id"], "policy_id": x["policy_id"], "claim_type": x["claim_type"], "status": x["status"],
                   "loss_date": x["loss_date"]} for x in data["claims"].values() if x["policy_id"] in ids]
        accounts = []
        for a in data["bl_accounts"].values():
            if a["policy_id"] in ids:
                pos = position(data, a, today())
                dlq = open_delinquency(data, a["account_id"])
                accounts.append({"account_id": a["account_id"], "policy_id": a["policy_id"], "past_due_amount": pos["past_due_amount"],
                                 "days_past_due": pos["days_past_due"], "unapplied_amount": pos["unapplied_amount"],
                                 "open_delinquency_id": dlq["delinquency_id"] if dlq else None})
        complaints = [{"complaint_id": x["complaint_id"], "status": x["status"], "received": x["received"], "policy_id": x["policy_id"]}
                      for x in data["cd_complaints"].values() if x["customer"] == c["name"] or x.get("policy_id") in ids]
        care = data["cd_customer_care"].get(c["name"])
        know = []
        if care and care.get("vulnerable"):
            know.append(f"Recorded as vulnerable on {care['recorded_on']}: {care['reason']} Preferred contact: {care['preferred_contact']}.")
        if len(held) > 1:
            know.append(f"Holds {len(held)} policies: {', '.join(p['policy_id'] for p in held)}. Say which one is meant.")
        for p in held:
            if p["status"] != "in_force":
                know.append(f"{p['policy_id']} is {p['status']}.")
        for a in accounts:
            if a["past_due_amount"] > 0:
                know.append(f"{C.currency} {a['past_due_amount']:,.2f} is past due on {a['account_id']}, {a['days_past_due']} days.")
        if any(x["status"] != "closed" for x in complaints):
            know.append("A complaint is open.")
        if not c["consents"]["paperless_documents"]:
            know.append("Has not agreed to paperless documents: documents go by post.")
        return {**{k: v for k, v in c.items() if k not in ("contacts", "note_drafts")}, "policies":
                [{"policy_id": p["policy_id"], "product": p["product"], "status": p["status"], "period_end": p["period_end"]} for p in held],
                "claims": sorted(claims, key=lambda x: x["claim_id"]), "billing_accounts": accounts, "complaints": complaints,
                "vulnerable": bool(care and care.get("vulnerable")), "care_record": care, "things_to_know": know,
                "contacts_on_file": len(c["contacts"]), "note_drafts_on_file": len(c["note_drafts"]), "read_on": today().isoformat()}

    @reg(app, "get", "/customers/{customer_id}/contacts", "list_customer_contacts", "List the contacts on file for a customer",
         "List the contacts the insurer has had with one customer, newest first: the date, the channel, whether it came in or "
         "went out, and what was said. Read them before you answer a customer, so that you do not ask again what they have "
         "already told the insurer. The list is paged. Saved draft notes are not contacts: they are listed apart, under note_drafts.")
    def list_customer_contacts(customer_id: str = Path(..., description="Customer id, for example CUS-6001."),
                               limit: int = LIMIT, offset: int = OFFSET):
        c = customer_or_404(customer_id)
        rows = sorted(c["contacts"], key=lambda x: (x["on"], x["contact_id"]), reverse=True)
        return paged(rows, limit, offset, customer_id=customer_id, note_drafts=c["note_drafts"])

    @reg(app, "post", "/customers/{customer_id}/contact-notes", "save_customer_contact_note", "Save a note of a contact with a customer (draft)",
         "Save a note of a contact with a customer: the channel, a summary and what a person should do next. This is a draft: "
         "stored with who wrote it, a time and a version number, earlier versions kept. It is not added to the contacts on file, "
         "it sends nothing to the customer and it changes no policy, claim or account.")
    def save_customer_contact_note(body: ContactNote, customer_id: str = Path(..., description="Customer id, for example CUS-6001.")):
        with st.lock:
            c = customer_or_404(customer_id)
            v = st.add_draft(c, "note_drafts", body.model_dump(exclude={"drafted_by"}), body.drafted_by)
        return {"applied": True, "kind": "draft", "draft": v}

    return app
