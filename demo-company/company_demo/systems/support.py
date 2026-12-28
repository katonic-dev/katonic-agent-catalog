"""Support: the customer service pack's own system, record sets starting su_ (customer-service/spec/00-company-and-rules.md).

This file makes the app and lets each part register its operations on it:
- support_contacts (group 1): the contacts desk, Email Triage, Ticket Triage, Customer Context and Call Summary, with the
  plain reads of tickets, emails and orders.
- support_resolutions (group 2): the resolutions desk, Reply Drafting, Escalation Preparation, Complaint Response Drafting
  (with the one change, send_complaint_response) and Refund Eligibility Check.
- support_quality (group 3): the quality and knowledge desk, Conversation Review, Knowledge Gap and Feedback Theme, and the
  help centre articles Self-Service Answer reads.
- support_service (group 4): the service desk's later agents, each with records of its own.
The rules of every part are listed by one read here. Nothing in this system sends a reply, refunds, credits, assigns,
merges, reopens or closes a ticket, or publishes an article, except the one change for a named person.
"""

from __future__ import annotations

from fastapi import Query

from ..common import Ctx, make_subapp, reg
from . import support_contacts, support_quality, support_resolutions, support_service
from .support_shared import any_word, found, looked_for, upper

KEY = "support"
TITLE = "Support"
LINE = "Customer service: emails, tickets, calls, replies, escalations, complaints, refunds, quality and the help centre."

PARTS = [support_contacts, support_resolutions, support_quality, support_service]


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The support system of the simulated Tarnwell Group, the customer service team's records. It holds the service "
        "profile of each customer with its authorised contacts, the customer contacts, the customers' orders as the service "
        "desk holds them, the five service teams with their routing words, inbound emails, tickets with their messages, "
        "history and promised updates, calls and chats with their transcripts and events, refund requests, complaints, the "
        "help centre articles KB-1 to KB-40, the contact topics, the weekly review samples, the survey comments and their "
        "themes, the end-of-day queues, the contact log, goodwill credits, conversations read for a vulnerability flag, "
        "reply template sets with the policy values in force, shift handovers, and the service rules (SV-, EM-, TR-, CX-, "
        "CN-, RD-, ES-, CM-, RF-, QR-, KG-, FB-, SLB-, RPC-, GW-, VF-, TPA- and HN-). It reads the "
        "register. For each case one read works out every rule; each review is saved as a draft. One change, for a named "
        "person: the complaints handler's record of a final response as sent, after approval. Nothing here sends a reply, "
        "refunds, credits, assigns, merges, reopens or closes a ticket, or publishes an article."))
    st = ctx.store

    @reg(app, "get", "/rules", "list_support_rules", "List the service rules",
         "List the service rules as held, each with its id and text: the service levels SV-1 to SV-4, the email triage rules "
         "EM-1 to EM-9, the ticket triage rules TR-1 to TR-9, the customer context rules CX-1 to CX-9, the call note rules "
         "CN-1 to CN-9, the reply rules RD-1 to RD-9, the escalation rules ES-1 to ES-9, the complaint rules CM-1 to CM-9, "
         "the refund rules RF-1 to RF-9, the quality checklist QR-1 to QR-9, the knowledge gap rules KG-1 to KG-9, the "
         "feedback rules FB-1 to FB-9, the service level breach rules SLB-1 to SLB-6, the repeat contact rules RPC-1 to "
         "RPC-6, the goodwill credit rules GW-1 to GW-6, the vulnerable customer flag rules VF-1 to VF-6, the template "
         "audit rules TPA-1 to TPA-6 and the handover rules HN-1 to HN-6. Filters, all optional: a prefix (SV, EM, TR and "
         "so on) and words (a rule matches when any word is in its text). It reads only.")
    def list_support_rules(prefix: str | None = Query(None, description="Only the rules with this prefix, for example RF."),
                           words: str | None = Query(None, description="Words to look for; a rule matches when any word is found.")):
        items = sorted((x for x in st.data.get("su_rules", {}).values()
                        if (not prefix or x["id"].split("-")[0] == upper(prefix).rstrip("-")) and any_word(words, x["text"])),
                       key=lambda x: (x["id"].split("-")[0], int(x["id"].split("-")[1])))
        return found(items, looked_for(words, prefix=prefix), "rule")

    for part in PARTS:
        part.register(app, ctx)
    return app


__all__ = ["build", "KEY", "TITLE", "LINE"]
