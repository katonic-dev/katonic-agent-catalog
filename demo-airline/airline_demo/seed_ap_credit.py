"""Seed of the airport system, the credit notes to the terminal's tenants: the rules CNA-1 to CNA-3 and the credit notes
issued, none at the start. The first one issued is TCN-7901.
"""

from __future__ import annotations

from .seed_common import rules_by_id

ACCOUNTANT, MANAGER = "property accountant", "property manager"
FIRST_NOTE = 7901

CREDIT_RULES = [
    ("CNA-1", "What is credited",
     "The credit for a charge is what was billed over the amount the lease gives, or the whole of a charge the lease does "
     "not allow. A charge that agrees, that cannot be told or that was billed under the amount due is not credited; one "
     "billed under is a re-bill."),
    ("CNA-2", "Who may issue it",
     "A property accountant issues credit notes that come to at most USD 1,000 on one invoice, exactly USD 1,000 included, "
     "counting those issued on it before. Above that the property manager issues them.",
     {"levels": [{"role": ACCOUNTANT, "limit_usd": 1000}, {"role": MANAGER, "limit_usd": None}]}),
    ("CNA-3", "Once", "One charge of one invoice is credited once."),
]


def build_credit() -> dict:
    return {"ap_credit_rules": rules_by_id(CREDIT_RULES), "ap_credit_notes": {}}
