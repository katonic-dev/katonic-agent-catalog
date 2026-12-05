"""Legal: the legal pack's own system, record sets starting lg_ (legal/spec/00-company-and-rules.md).

This file makes the app and lets each part register its operations on it:
- legal_contracts (group 1): NDA Review, Contract Markup, Signature Packet Check, Obligation Register.
- legal_matters (group 2): Dispute File Summary, Privilege Review Check, Outside Counsel Invoice Review (with the one
  change, record_invoice_approval), Matter Budget Report.
- legal_front and legal_policy (group 3): Legal Request Triage, Data Subject Request Preparation, IP Renewal Check, and the
  legal policy.
- legal_notices, legal_holds, legal_boards, legal_regulatory, legal_powers and legal_vendor_terms (group 4), one for
  each agent: Contract Expiry and Notice Watch, Litigation Hold Check, Board Resolution Preparation, Regulatory Change
  Impact Note, Power of Attorney Check and Vendor Data Processing Agreement Check.
The rules of every part are listed by one read here. Nothing in this system gives legal advice as final, accepts a term,
signs, sends, releases, files, answers a person, renews a right, or pays.
"""

from __future__ import annotations

from fastapi import Query

from ..common import Ctx, make_subapp, reg
from . import (legal_boards, legal_contracts, legal_front, legal_holds, legal_matters, legal_notices, legal_policy,
               legal_powers, legal_regulatory, legal_vendor_terms)
from .legal_shared import any_word, plural, upper

KEY = "legal"
TITLE = "Legal"
LINE = ("Requests to legal, NDAs and markups, signature packets, obligations, matters, law firm invoices, personal data "
        "requests and IP.")

PARTS = [legal_contracts, legal_matters, legal_front, legal_policy, legal_notices, legal_holds, legal_boards,
         legal_regulatory, legal_powers, legal_vendor_terms]


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The legal system of the simulated Tarnwell Group, for its in-house legal team. It holds the requests to legal, "
        "the NDAs received, the company's customer agreements and the counterparties' markups, the signature packets "
        "with the signing authority, the obligations register, the matters with their files and budgets, the review "
        "batches, the law firms' engagements and invoices, the requests for personal data, the register of trade "
        "marks, patents, designs and domain names, the term contracts with their notice dates, the legal hold notices, "
        "the decisions requested of the boards, the rule changes and the policy register, the powers of attorney and "
        "their register, the vendors' data terms with the required data clauses, the legal playbook LPB-1 to LPB-12, "
        "the legal rules (TG-, NR-, MK-, SG-, OG-, DF-, PV-, BG-, MB-, DS-, IP-, CE-, LH-, BD-, RG-, PA- and DP-) and "
        "the legal policy LGP-1 to LGP-40. It reads the register, the procurement contracts and the ledger's currency "
        "rates. For each case one read works out every rule; each review is saved as a draft. One change, for a named "
        "person: the responsible lawyer's record of a law firm invoice approved for payment. Nothing here gives legal "
        "advice as final, signs, sends, releases or pays."))
    st = ctx.store

    @reg(app, "get", "/rules", "list_legal_rules", "List the legal rules",
         "List the legal rules as held, each with its id and text: triage TG-, NDA review NR-, markups MK-, signing "
         "authority SA-, signature packets SG-, obligations OG-, dispute files DF-, privilege PV-, billing guidelines "
         "BG-, matter budgets MB-, personal data requests DS-, IP renewals IP-, contract notices CE-, legal holds LH-, "
         "board decisions BD-, regulatory changes RG-, powers of attorney PA- and vendors' data terms DP-. Filters, "
         "both optional: a prefix (NR, BG and so on) and words (a rule matches when any word is in its text). It reads "
         "only.")
    def list_legal_rules(prefix: str | None = Query(None, description="Only the rules with this prefix, for example BG."),
                         words: str | None = Query(None, description="Words to look for; any word matches.")):
        items = [x for x in st.data.get("lg_rules", {}).values()
                 if (not prefix or x["id"].split("-")[0] == upper(prefix).rstrip("-")) and any_word(words, x["text"])]
        return {"count": len(items), "items": items,
                "sentence": f"Found {plural(len(items), 'rule')}." if items else "No legal rule matches."}

    for part in PARTS:
        part.register(app, ctx)
    return app


__all__ = ["build", "KEY", "TITLE", "LINE"]
