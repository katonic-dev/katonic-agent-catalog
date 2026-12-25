"""Builds the whole starting data set. Same bank date and seed give the same data."""

from __future__ import annotations

import random
from datetime import date

from .config import SEED
from .seed_base import (build_accounts, build_background_transactions, build_banks, build_customers,
                        finalise_balances)
from . import seed_deposits, seed_lend, seed_loans, seed_processing, seed_recon, seed_suppliers
from .seed_aud import build_audit
from .seed_authority import build_authority
from .seed_aml_text import add_reader_alerts
from .seed_crm import build_crm
from .seed_deposits import build_deposits
from .seed_finance import build_finance
from .seed_funds import build_funds
from .seed_itops import build_itops
from .seed_legacy import build_legacy
from .seed_rates import build_rates
from .seed_research import build_research
from .seed_cmp import PROCEDURE, add_complaints_for_a_reader, align_accounts, build_complaints
from .seed_col import RULES as CONDUCT_RULES, add_loans, build_calls, build_promises
from .seed_fraud import build_fraud
from .seed_loans import build_loan_servicing
from .seed_lend import POLICY, build_applications, build_approved_loan
from .seed_news import build_news
from .seed_onb import REQUIREMENTS, build_onboarding, build_reviews
from .seed_onb_reviews import build_contacts as build_review_contacts
from .seed_processing import build_processing
from .seed_policy_library import build_policy_library
from .seed_recon import RULES as RECON_RULES, build_recon
from .seed_reg import build_publications
from .seed_pay import PURPOSE_CODES, RULES, build_payments
from .seed_screening_text import build_contacts as build_screening_contacts, build_file_notes
from .seed_suppliers import build_suppliers
from .seed_support import add_fee_questions
from .seed_scen1 import (add_ids, build_aml, build_cards, build_contacts, build_loans_and_exposure,
                         build_screening)


def build_all(today: date) -> dict:
    rng = random.Random(SEED)
    customers = build_customers(today)
    add_ids(customers)
    accounts = build_accounts(customers, rng, today)
    tb = build_background_transactions(customers, accounts, rng, today)
    contacts = build_contacts(customers, today)
    contacts.update(build_screening_contacts(today))
    contacts.update(build_review_contacts(today))
    loans, exposure = build_loans_and_exposure(customers, today)
    cards, card_txns, disputes = build_cards(customers, accounts, today)
    watchlist, scr_alerts = build_screening(customers, today)
    aml_rules, counterparties, tma_alerts, cases, _ = build_aml(customers, accounts, tb, today)
    payments, investigations, repairs = build_payments(customers, accounts, tb, rng, today)
    applications, app_docs = build_applications(customers, today)
    approved_terms, loan_docs = build_approved_loan(today)
    fraud_rules, fraud_cases, fraud_devices = build_fraud(customers, accounts, cards, card_txns, payments, contacts, tb, today)
    recon_accounts, recon_ledger, recon_statement, recon_breaks = build_recon(today)
    add_loans(loans, exposure, today)
    complaints = build_complaints(today, customers, accounts, tb, cards, applications, app_docs)
    align_accounts(tb, accounts, today)
    add_complaints_for_a_reader(today, customers, accounts, tb, complaints)
    onb_apps, onb_docs = build_onboarding(today)
    kyc_reviews, kyc_docs = build_reviews(customers, today)
    add_reader_alerts(accounts, tb, aml_rules, counterparties, tma_alerts, today)  # TMA-3005 and TMA-3006, read by a reader
    finalise_balances(accounts, tb.rows, rng)
    add_fee_questions(today, accounts, tb)
    calls = build_calls(customers, today)
    data = {
        "banks": build_banks(), "customers": customers, "accounts": accounts, "transactions": tb.rows,
        "contacts": contacts, "loans": loans, "exposure": exposure, "cards": cards, "card_transactions": card_txns,
        "disputes": disputes, "card_replacements": {}, "watchlist": watchlist, "screening_alerts": scr_alerts,
        "customer_file_notes": build_file_notes(today),
        "aml_rules": aml_rules, "counterparties": counterparties, "monitoring_alerts": tma_alerts, "cases": cases,
        "payments": payments, "investigations": investigations, "repairs": repairs, "payment_rules": RULES,
        "purpose_codes": PURPOSE_CODES, "applications": applications, "application_docs": app_docs,
        "approved_terms": approved_terms, "loan_docs": loan_docs, "credit_policy": POLICY,
        "document_differences": {},
        "fraud_rules": fraud_rules, "fraud_cases": fraud_cases, "fraud_devices": fraud_devices,
        "recon_accounts": recon_accounts, "recon_rules": RECON_RULES, "recon_ledger": recon_ledger,
        "recon_statement": recon_statement, "recon_breaks": recon_breaks,
        "news_articles": build_news(today), "media_screenings": {},
        "regulator_publications": build_publications(today), "feed_series": {},
        "policy_library": build_policy_library(), "regulatory_digests": {},
        "onb_applications": onb_apps, "onb_documents": onb_docs, "onb_requirements": REQUIREMENTS,
        "kyc_reviews": kyc_reviews, "kyc_documents": kyc_docs,
        "complaints": complaints, "complaints_procedure": PROCEDURE,
        "collections_calls": calls, "conduct_rules": CONDUCT_RULES, "promises_to_pay": build_promises(calls, today),
        **build_audit(today), **build_suppliers(today),
        **build_itops(today), **build_legacy(today), **build_funds(today, customers, accounts, tb.rows),
        **build_crm(today), **build_finance(today), **build_research(today), **build_rates(today),
        **build_deposits(today, accounts, tb.rows), **build_loan_servicing(today, loans, accounts, tb.rows),
        **build_processing(today, cards, card_txns), **build_authority(),
    }
    for seed in (seed_deposits, seed_loans, seed_recon, seed_lend, seed_suppliers, seed_processing):
        seed.add_cases(today, data)
    return data
