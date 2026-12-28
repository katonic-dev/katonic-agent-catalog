"""Seed of the ledger system: the chart of accounts, the lock dates, the currency rates and the manual journals with GL-1
to GL-9 (seed_ledger_journals); the bank accounts, statements, statement lines, ledger items and matches with BR-1 to BR-9
(seed_ledger_bank); the intercompany balances and journals with IR-1 to IR-7 (seed_ledger_intercompany); the close
checklists with CL-1 to CL-20 and CK-1 to CK-8 (seed_ledger_close); and the finance policy FP-1 to FP-40
(seed_ledger_policy); the month-end accrual worksheets with AC-1 to AC-6 (seed_ledger_accruals); the capital
invoices with FA-1 to FA-6 (seed_ledger_assets); and the cash forecast inputs with FC-1 to FC-7 (seed_ledger_cash). Each part
places its records on the days of seed_ledger_days. This file joins the parts."""

from __future__ import annotations

import json
from datetime import date

from . import seed_ledger_accruals as accruals
from . import seed_ledger_assets as assets
from . import seed_ledger_bank as bank
from . import seed_ledger_cash as cash
from . import seed_ledger_close as close
from . import seed_ledger_intercompany as intercompany
from . import seed_ledger_journals as journals
from . import seed_ledger_policy as policy
from .seed_ledger_days import last_month_closed


def build_ledger(today: date) -> dict:
    ic = intercompany.build_intercompany(today)
    j = journals.build_journals(today)
    j.update(ic.pop("journals"))
    closes = close.build_close(today)
    lock = closes["gl_close_tasks"][f"CLK-{last_month_closed(today)}"]["lock_date_set"]  # set by CL-20
    data = {"gl_accounts": journals.build_chart(today), "gl_journals": dict(sorted(j.items())),
            "gl_lock_dates": journals.build_lock_dates(today, lock), "gl_rates": journals.build_rates(today),
            "gl_ledger_rules": {rid: {"id": rid, "text": text} for rid, text in journals.GL_RULES},
            **bank.build_bank(today), **ic, **closes, **policy.build_policy(today),
            **accruals.build_accruals(today), **assets.build_assets(today),
            **cash.build_cash(today)}
    data["gl_bank_accounts"] = {a: {"id": a, "name": x["name"], "entity_id": x["entity_id"], "bank": x["bank"],
                                    "account_number": x["account_number"]}
                                for a, x in data["gl_accounts"].items() if x["kind"] == "bank"}
    return json.loads(json.dumps(data))  # no record shares an object with another


def counts(d: dict) -> dict:
    return {"journals awaiting posting": sum(1 for j in d.get("gl_journals", {}).values() if j.get("state") == "submitted"),
            "bank statements": len(d.get("gl_statements", {})),
            "finance policy sections": len(d.get("gl_policy", {}))}


EVENTS = {"manual-journal": journals.manual_journal}
