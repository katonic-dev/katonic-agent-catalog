"""Builds the whole starting data set. The same insurer date gives the same data."""

from __future__ import annotations

import copy
from datetime import date

from .seed_claim_money import build_claim_money
from .seed_claims import CHECKLISTS, HANDLING_GUIDE, LETTER_TEMPLATES, build_claims, build_loss_reports
from .seed_conduct import build_conduct
from .seed_health import build_health
from .seed_investigations import build_investigations, people_on_record
from .seed_billing import build_billing
from .seed_customers import build_customers
from .seed_data_services import build_data_services
from .seed_documents import build_documents
from .seed_ledger import build_ledger
from .seed_policy import WORDINGS, build_policies, build_policy_transactions
from .seed_portfolio import build_portfolio
from .seed_producers import build_producers
from .seed_quotes import build_quotes
from .seed_reinsurance import build_reinsurance
from .seed_reserving import build_reserving
from .seed_returns import build_returns
from .seed_servicing import build_servicing
from .seed_underwriting import build_underwriting


def build_all(today: date) -> dict:
    policies = build_policies(today)
    claims = build_claims(today)
    investigations = build_investigations(today, policies)
    # A party of the investigations desk who holds a policy is a customer: the customer record takes the year of birth and
    # the telephone number the desk holds, so the two never differ.
    customers = build_customers(today, policies, people_on_record(investigations, policies))
    billing = build_billing(today, policies)
    money = build_claim_money(today, claims)
    transactions = build_policy_transactions(today, policies)
    return {
        **build_producers(today, policies, transactions),
        **build_reserving(today),
        **build_quotes(today),
        **build_returns(today, {"policies": policies, "policy_transactions": transactions, "claims": claims, "claim_money": money}),
        **build_ledger(today, billing["bl_payments"], money),
        **build_documents(today, customers),
        "wordings": copy.deepcopy(WORDINGS),
        "policies": policies,
        "policy_transactions": transactions,
        **billing,
        # The registers outside the insurer hold what happened whichever desk has the claim: a stolen car carries its marker,
        # and the weather record holds the weather a claim names.
        **build_data_services(today, policies, {**claims, **investigations["investigation_claims"],
                                                **investigations["leakage_claims"]}),
        "cu_customers": customers,
        "claims": claims,
        "claim_money": money,
        "loss_reports": build_loss_reports(today),
        "claim_checklists": copy.deepcopy(CHECKLISTS),
        "handling_guide": copy.deepcopy(HANDLING_GUIDE),
        "letter_templates": copy.deepcopy(LETTER_TEMPLATES),
        **build_health(today),
        **build_underwriting(today),
        **investigations,
        **build_servicing(today),
        **build_conduct(today),
        **build_reinsurance(today),
        **build_portfolio(today),
    }
