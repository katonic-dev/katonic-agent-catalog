"""Seed of the receivables system: customer invoices, receipts, sales orders, payment history, credit records and credit
limit requests with CR-1 to CR-9 (seed_receivables_invoices); dunning letters with DN-1 to DN-9 (seed_receivables_dunning);
budget lines with BV-1 to BV-7 (seed_receivables_budgets); refund requests with RV-1 to RV-6
(seed_receivables_refunds). The rules' texts are in seed_receivables_rules. This file joins
the parts."""

from __future__ import annotations

import json
from datetime import date

from . import seed_receivables_budgets as budgets
from . import seed_receivables_dunning as dunning
from . import seed_receivables_invoices as invoices
from . import seed_receivables_refunds as refunds
from .seed_receivables_refunds import RV_RULES
from .seed_receivables_rules import BV_RULES, CR_RULES, DN_RULES


def build_receivables(today: date) -> dict:
    data = {**invoices.build_invoices(today), **dunning.build_dunning(today), **budgets.build_budgets(today),
            **refunds.build_refunds(today),
            "ar_rules": {rid: {"id": rid, "text": text} for rid, text in CR_RULES + DN_RULES + BV_RULES + RV_RULES}}
    return json.loads(json.dumps(data))  # no record shares an object with another


def counts(d: dict) -> dict:
    return {"customer invoices open": sum(1 for x in d.get("ar_invoices", {}).values()
                                          if x.get("kind") == "invoice" and x.get("balance", 0) > 0),
            "credit limit requests open": sum(1 for x in d.get("ar_credit_requests", {}).values() if x.get("state") == "open"),
            "budget lines": len(d.get("ar_budgets", {}))}


EVENTS = {"credit-limit-request": invoices.credit_limit_request}
