"""Seed of the guidance part of the compliance system: the compliance guidance pages CPG-1 to CPG-5, which say what to
do, beside the clauses of the compliance policies RXPO-1 to RXPO-5 (seed_compliance_policies.py), which say what the
rules are.

Compliance Policy Q&A answers staff questions from the policy clauses and these pages only. Kept on purpose and never
corrected: clause 2.1 of the gifts and hospitality policy says a gift worth more than USD 100 is declared, and CPG-1
says a gift worth more than USD 50. No page says anything of a charity or a donation, or of a body outside the company.
"""

from __future__ import annotations

from datetime import date

# page, title, words
PAGES = [
    ("CPG-1", "How to declare a gift or hospitality",
     "Open the declarations register on the staff portal and choose New declaration. Give what was offered, who offered "
     "it, its value in USD and the day it was offered. Say whether you accepted it or declined it. Declare any gift worth "
     "more than USD 50 within 10 working days of the offer."),
    ("CPG-2", "How to declare a conflict of interest",
     "Open the declarations register on the staff portal and choose New conflict. Name the interest and the decisions it "
     "could touch. Your line manager reads the declaration and agrees with you how you stand aside from those "
     "decisions. Declare again whenever your circumstances change."),
    ("CPG-3", "How to raise a concern",
     "Call the speak-up line on extension 4900, at any hour, or use the speak-up web form on the staff portal. You may "
     "leave your name out. Say what happened, when and where, and who was involved, by their job. The ethics and "
     "investigations lead acknowledges your report within 7 days."),
    ("CPG-4", "How to engage an agent or intermediary",
     "Before you engage an agent or intermediary, ask the compliance officer for the agent check, and wait for it to "
     "pass. Agree the work in a written contract. Pay the agent only against an invoice for work the contract sets out. "
     "The check is repeated each two years."),
    ("CPG-5", "How to complete your yearly code of conduct attestation",
     "Each year the compliance team opens the code of conduct attestation on the staff portal. Read the code of conduct, "
     "then choose I have read and will follow the code. Complete it within 30 days of the day the attestation opens."),
]


def build(today: date) -> dict:
    return {"cp_guidance": {p: {"id": p, "kind": "guidance page", "title": t, "text": w} for p, t, w in PAGES}}


def counts(d: dict) -> dict:
    return {"compliance guidance pages": len(d.get("cp_guidance", {}))}


EVENTS: dict = {}
