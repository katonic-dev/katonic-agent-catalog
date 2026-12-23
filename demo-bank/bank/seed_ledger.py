"""Seed data, general ledger: the chart of accounts, the posting rules, the accounting periods and the journals.

Nothing here adds or changes an account, an entry, a loan, a repayment or a receipt. The journals are built from the
records the other systems already hold: every booked entry of the core system, every loan drawn, every repayment and
every receipt of the last 89 days is posted by rule, one journal for each product system, day and currency. The
balances brought forward on the control accounts are worked out from the same records, so the ledger agrees with them
except where it is wrong on purpose, each for a case of SCENARIOS.md. Every record is simulated.

The rules and the sums live here, where both the seed and the system read them, so the system works the batches out
again from the records as they are now.
"""

from __future__ import annotations

from datetime import date, timedelta

HELD_DAYS = 89            # the ledger holds journals from this many days before the bank's date
SUSPENSE_LIMIT_DAYS = 7   # an item is to leave a suspense account within this many days
CLOSE_DAY = 5             # a month is closed on this day of the month after it
RUN = "End of day run"

DEPOSITS, LOANS, MANUAL = "deposits_interface", "loans_interface", "manual"
SOURCE_WORDS = {DEPOSITS: "Account servicing", LOANS: "Loan servicing", MANUAL: "A journal entered by a person"}
BATCH_CODE = {DEPOSITS: "DEP", LOANS: "LNS"}

# code, name, type, role, what it is set against, brought forward in USD (None: worked out from the records), note
ACCOUNTS = (
    ("1010", "Cash and balances at the central bank", "asset", "general", "", 96400.00,
     "Notes and coin in the branches and the cash machines. Cash paid in and cash taken out post here."),
    ("1100", "Settlement balances with other banks", "asset", "general", "", 262000.00,
     "What other banks owe the bank and the bank owes them for transfers, salaries and card payments. The reconciliation "
     "system checks the nostro accounts inside this total against the other banks' statements."),
    ("1400", "Loans to customers, control account", "asset", "control",
     "The sum of the principal outstanding on every loan in loan servicing.", None,
     "Only the loan servicing run posts here."),
    ("1700", "Premises and equipment", "asset", "general", "", 85000.00, "No product system posts here."),
    ("2100", "Customer deposits, control account", "liability", "control",
     "The sum of the balances of every customer account in the core system, currency by currency.", None,
     "Only the account servicing run posts here."),
    ("2200", "Loan repayments in clearing", "liability", "clearing",
     "Nil once both runs have posted: account servicing credits it when a repayment is taken from a customer's account, "
     "and loan servicing debits it when the repayment reaches the loan.", 0.00,
     "A balance here is a repayment one of the two runs has not posted."),
    ("2300", "Loan receipts in suspense", "liability", "suspense",
     "The sum of the receipts in loan servicing that no loan has been found for.", 0.00,
     "Money received for a loan that the run could allocate to no loan waits here until a person allocates it."),
    ("3000", "Share capital", "equity", "general", "", 200000.00, "No product system posts here."),
    ("3100", "Reserves", "equity", "general", "", None, "What the bank has earned and kept in earlier periods."),
    ("4100", "Interest income on loans", "income", "general", "", 41870.25,
     "The interest part of each loan repayment, booked when the repayment is received."),
    ("4200", "Fee income", "income", "general", "", 3412.00, "Fees charged to customer accounts, less fees given back."),
)
NORMAL_SIDE = {"asset": "debit", "expense": "debit", "liability": "credit", "equity": "credit", "income": "credit"}

# rule, source, event, when, lines as (side, account, part of the entry)
RULES = (
    ("PR-01", DEPOSITS, "transfer_in", "A transfer from another bank is added to a customer's account.", (("debit", "1100", "amount"), ("credit", "2100", "amount"))),
    ("PR-02", DEPOSITS, "salary", "A salary is added to a customer's account.", (("debit", "1100", "amount"), ("credit", "2100", "amount"))),
    ("PR-03", DEPOSITS, "cash_deposit", "Cash is paid in to a customer's account.", (("debit", "1010", "amount"), ("credit", "2100", "amount"))),
    ("PR-04", DEPOSITS, "transfer_out", "A transfer to another bank is taken from a customer's account.", (("debit", "2100", "amount"), ("credit", "1100", "amount"))),
    ("PR-05", DEPOSITS, "payroll", "A business pays its staff from its account.", (("debit", "2100", "amount"), ("credit", "1100", "amount"))),
    ("PR-06", DEPOSITS, "card_purchase", "A card payment is taken from a customer's account.", (("debit", "2100", "amount"), ("credit", "1100", "amount"))),
    ("PR-07", DEPOSITS, "atm_withdrawal", "Cash is taken out at a cash machine.", (("debit", "2100", "amount"), ("credit", "1010", "amount"))),
    ("PR-08", DEPOSITS, "fee", "A fee is charged to a customer's account.", (("debit", "2100", "amount"), ("credit", "4200", "amount"))),
    ("PR-09", DEPOSITS, "fee_refund", "A fee is given back to a customer's account.", (("debit", "4200", "amount"), ("credit", "2100", "amount"))),
    ("PR-10", DEPOSITS, "loan_repayment", "A loan repayment is taken from a customer's account at this bank.", (("debit", "2100", "amount"), ("credit", "2200", "amount"))),
    ("PR-11", DEPOSITS, "other_credit", "Any other entry that adds to a customer's account.", (("debit", "1100", "amount"), ("credit", "2100", "amount"))),
    ("PR-12", DEPOSITS, "other_debit", "Any other entry that takes from a customer's account.", (("debit", "2100", "amount"), ("credit", "1100", "amount"))),
    ("PR-13", LOANS, "loan_drawn", "A loan is paid out.", (("debit", "1400", "principal"), ("credit", "1100", "principal"))),
    ("PR-14", LOANS, "repayment_from_account", "A repayment taken from the borrower's account at this bank reaches the loan.",
     (("debit", "2200", "amount"), ("credit", "4100", "interest"), ("credit", "1400", "principal"))),
    ("PR-15", LOANS, "repayment_from_another_bank", "A repayment arrives from another bank and is allocated to its loan.",
     (("debit", "1100", "amount"), ("credit", "4100", "interest"), ("credit", "1400", "principal"))),
    ("PR-16", LOANS, "receipt_not_allocated", "Money arrives for a loan and the run finds no loan for it.", (("debit", "1100", "amount"), ("credit", "2300", "amount"))),
    ("PR-17", LOANS, "receipt_allocated", "A person allocates a receipt to a loan. The run after the allocation posts it.",
     (("debit", "2300", "amount"), ("credit", "4100", "interest"), ("credit", "1400", "principal"))),
)
RULE_OF = {(r[1], r[2]): r for r in RULES}

# The three journals that are wrong on purpose, by days before the bank's date.
POSTED_TWICE = (DEPOSITS, 6, "USD")   # the account servicing batch of that day is in the ledger twice
NOT_POSTED = (LOANS, 50)              # the loan servicing batch of that day never reached the ledger
BY_HAND_DAY, BY_HAND_AMOUNT = 4, 500.00
PREPARER, APPROVER = "Barnaby Thistlewood, finance operations", "Henrietta Losberne, financial control"


def held_days(today: date) -> tuple[str, str]:
    """The first day the ledger holds and the last day posted: the day before the bank's date."""
    return (today - timedelta(days=HELD_DAYS)).isoformat(), (today - timedelta(days=1)).isoformat()


def batch_id(source: str, day: str, currency: str) -> str:
    return f"GLB-{BATCH_CODE[source]}-{day.replace('-', '')}" + ("" if currency == "USD" else f"-{currency}")


def from_a_receipt(data: dict) -> set:
    """The repayments a person made by allocating a receipt. The run that posts them comes after the allocation."""
    out = set()
    for r in data["ln_receipts"].values():
        if r["status"] == "allocated" and r.get("allocated_to") in data["ln_servicing"]:
            for p in data["ln_servicing"][r["allocated_to"]]["repayments"]:
                if p["source"].startswith(f"Receipt {r['receipt_id']} "):
                    out.add(p["repayment_id"])
    return out


def source_entries(data: dict, first: str, last: str) -> list[dict]:
    """Every record of the product systems that a run posts for the days first to last, with the rule it posts by."""
    rows = []
    for t in data["transactions"].values():
        if first <= t["date"] <= last:
            event = t["type"] if (DEPOSITS, t["type"]) in RULE_OF else "other_credit" if t["direction"] == "credit" else "other_debit"
            rows.append({"source": DEPOSITS, "business_date": t["date"], "currency": t["currency"], "event": event,
                         "record_id": t["transaction_id"], "belongs_to": t["account_id"],
                         "parts": {"amount": t["amount"]}})
    skip = from_a_receipt(data)
    for lid, ln in data["loans"].items():
        if lid in data["ln_servicing"] and first <= ln["start_date"] <= last:
            rows.append({"source": LOANS, "business_date": ln["start_date"], "currency": ln["currency"], "event": "loan_drawn",
                         "record_id": lid, "belongs_to": lid, "parts": {"amount": ln["principal"], "principal": ln["principal"]}})
    for lid, rec in data["ln_servicing"].items():
        for p in rec["repayments"]:
            if p["repayment_id"] not in skip and first <= p["received_on"] <= last:
                rows.append({"source": LOANS, "business_date": p["received_on"], "currency": p["currency"],
                             "event": "repayment_from_account" if p["transaction_id"] else "repayment_from_another_bank",
                             "record_id": p["repayment_id"], "belongs_to": lid,
                             "parts": {"amount": p["amount"], "interest": p["allocated_to_interest"], "principal": p["allocated_to_principal"]}})
    for r in data["ln_receipts"].values():
        if first <= r["received_on"] <= last:
            rows.append({"source": LOANS, "business_date": r["received_on"], "currency": r["currency"], "event": "receipt_not_allocated",
                         "record_id": r["receipt_id"], "belongs_to": "", "parts": {"amount": r["amount"]}})
    return sorted(rows, key=lambda e: (e["business_date"], e["source"], e["currency"], e["record_id"]))


def lines_of(source: str, entries: list[dict]) -> list[dict]:
    """The journal lines of a batch: for each rule that applies, one line for each account it posts to."""
    lines = []
    for rule_id, src, event, _, parts in RULES:
        mine = [e for e in entries if src == source and e["event"] == event]
        if not mine:
            continue
        for side, account, part in parts:
            amount = round(sum(e["parts"][part] for e in mine), 2)
            lines.append({"line": len(lines) + 1, "account_code": account, "debit": amount if side == "debit" else 0.0,
                          "credit": amount if side == "credit" else 0.0, "event": event, "rule_id": rule_id, "entries": len(mine),
                          "description": f"{len(mine)} {'entry' if len(mine) == 1 else 'entries'}: {event}"})
    return lines


def build_batches(data: dict, first: str, last: str) -> dict:
    """What each run should have posted: one batch for each product system, day and currency that has entries."""
    groups: dict = {}
    for e in source_entries(data, first, last):
        groups.setdefault((e["business_date"], e["source"], e["currency"]), []).append(e)
    out = {}
    for (day, source, currency), entries in sorted(groups.items()):
        bid = batch_id(source, day, currency)
        out[bid] = {"batch_id": bid, "source": source, "business_date": day, "currency": currency, "entries": entries,
                    "lines": lines_of(source, entries)}
    return out


def by_account(lines: list[dict]) -> dict:
    """Debits less credits on each account of some journal lines."""
    out: dict = {}
    for l in lines:
        out[l["account_code"]] = round(out.get(l["account_code"], 0.0) + l["debit"] - l["credit"], 2)
    return {k: v for k, v in out.items() if v}


def live_journals(data: dict) -> dict:
    """The journals that count for a batch: posted, not reversed, and not themselves a reversal."""
    out: dict = {}
    for j in data["gl_journals"].values():
        if j["batch_id"] and j["status"] == "posted" and not j["reverses"]:
            out.setdefault(j["batch_id"], []).append(j)
    return {k: sorted(v, key=lambda j: (j["posted_at"], j["journal_id"])) for k, v in out.items()}


def batch_rows(data: dict, today: date) -> list[dict]:
    """Every batch of the days held, with the journals that carry it and whether they agree with the entries."""
    first, last = held_days(today)
    expected, posted = build_batches(data, first, last), live_journals(data)
    rows = []
    for bid in set(expected) | set(posted):
        b, js = expected.get(bid), posted.get(bid, [])
        want = by_account(b["lines"]) if b else {}
        have = by_account([l for j in js for l in j["lines"]])
        effect = {a: round(have.get(a, 0.0) - want.get(a, 0.0), 2) for a in sorted(set(want) | set(have))}
        effect = {a: v for a, v in effect.items() if v}
        state = "not_posted" if not js else "posted_twice" if len(js) > 1 else "differs" if effect else "posted"
        ref = b or js[0]
        rows.append({"batch_id": bid, "source": ref["source"], "business_date": ref["business_date"], "currency": ref["currency"],
                     "entries": len(b["entries"]) if b else 0,
                     "debits_of_the_entries": round(sum(l["debit"] for l in b["lines"]), 2) if b else 0.0,
                     "journal_ids": [j["journal_id"] for j in js], "state": state, "effect": effect})
    return sorted(rows, key=lambda r: (r["business_date"], r["source"], r["currency"]))


def balances(data: dict, as_at: str | None = None) -> dict:
    """For each account and currency: the balance brought forward, the debits and the credits posted, debits as plus."""
    out: dict = {}
    for a in data["gl_accounts"].values():
        for bf in a["brought_forward"]:
            out[(a["account_code"], bf["currency"])] = {"bf": bf["amount"] if bf["side"] == "debit" else -bf["amount"],
                                                        "debits": 0.0, "credits": 0.0}
    for j in data["gl_journals"].values():
        if as_at and j["accounting_date"] > as_at:
            continue
        for l in j["lines"]:
            row = out.setdefault((l["account_code"], j["currency"]), {"bf": 0.0, "debits": 0.0, "credits": 0.0})
            row["debits"], row["credits"] = round(row["debits"] + l["debit"], 2), round(row["credits"] + l["credit"], 2)
    return out


def subledger_balance(data: dict, code: str, currency: str, last: str) -> float | None:
    """What a control, suspense or clearing account is set against, at the close of the last day posted."""
    if code == "2100":
        now = sum(a["balance"] for a in data["accounts"].values() if a["currency"] == currency)
        later = sum(t["amount"] if t["direction"] == "credit" else -t["amount"] for t in data["transactions"].values()
                    if t["currency"] == currency and t["date"] > last)
        return round(now - later, 2)
    if currency != "USD":
        return None
    if code == "1400":
        waiting = from_a_receipt(data)
        total = 0.0
        for lid, ln in data["loans"].items():
            if lid not in data["ln_servicing"] or ln["start_date"] > last:
                continue
            total += ln["outstanding"] + sum(p["allocated_to_principal"] for p in data["ln_servicing"][lid]["repayments"]
                                             if p["repayment_id"] in waiting or p["received_on"] > last)
        return round(total, 2)
    if code == "2300":
        return round(sum(r["amount"] for r in data["ln_receipts"].values() if r["received_on"] <= last), 2)
    if code == "2200":
        return 0.0
    return None


def _journal(source, batch, day, posted_at, currency, description, lines, prepared_by, approved_by=None, reason=""):
    return {"journal_id": "", "source": source, "batch_id": batch, "business_date": day, "accounting_date": day,
            "period": day[:7], "posted_at": posted_at, "currency": currency, "description": description, "status": "posted",
            "reverses": None, "reversed_by": None, "prepared_by": prepared_by, "approved_by": approved_by, "reason": reason,
            "lines": lines}


def build_periods(today: date) -> dict:
    first = today - timedelta(days=HELD_DAYS)
    out, y, m = {}, first.year, first.month
    while (y, m) <= (today.year, today.month):
        after = date(y + (m == 12), m % 12 + 1, 1)
        closes = after.replace(day=CLOSE_DAY)
        closed = today >= closes
        out[f"{y}-{m:02d}"] = {"period": f"{y}-{m:02d}", "first_day": date(y, m, 1).isoformat(),
                               "last_day": (after - timedelta(days=1)).isoformat(), "status": "closed" if closed else "open",
                               "closed_on": closes.isoformat() if closed else None}
        y, m = after.year, after.month
    return out


def build_ledger(today: date, accounts: dict, transactions: dict, loans: dict, servicing: dict, receipts: dict) -> dict:
    data = {"accounts": accounts, "transactions": transactions, "loans": loans, "ln_servicing": servicing, "ln_receipts": receipts}
    first, last = held_days(today)
    ago = lambda n: (today - timedelta(days=n)).isoformat()
    journals = []
    for b in build_batches(data, first, last).values():
        day, source, cur = b["business_date"], b["source"], b["currency"]
        if (source, day) == (NOT_POSTED[0], ago(NOT_POSTED[1])):
            continue
        after = (date.fromisoformat(day) + timedelta(days=1)).isoformat()
        text = f"{SOURCE_WORDS[source]} entries of {day}" + ("" if cur == "USD" else f", {cur}")
        journals.append(_journal(source, b["batch_id"], day, f"{after} {'01:10' if source == DEPOSITS else '01:25'}", cur, text,
                                 b["lines"], RUN))
        if (source, day, cur) == (POSTED_TWICE[0], ago(POSTED_TWICE[1]), POSTED_TWICE[2]):
            journals.append(_journal(source, b["batch_id"], day, f"{after} 06:40", cur, text, [dict(l) for l in b["lines"]], RUN))
    day = ago(BY_HAND_DAY)
    journals.append(_journal(MANUAL, None, day, f"{day} 16:20", "USD", "Fees on business accounts, entered in the ledger by hand", [
        {"line": 1, "account_code": "2100", "debit": BY_HAND_AMOUNT, "credit": 0.0, "event": "manual", "rule_id": None, "entries": 0,
         "description": "Fees to take from business accounts"},
        {"line": 2, "account_code": "4200", "debit": 0.0, "credit": BY_HAND_AMOUNT, "event": "manual", "rule_id": None, "entries": 0,
         "description": "Fee income"}], PREPARER, APPROVER,
        "Fees agreed with business customers for the quarter. No entry was booked on any customer's account."))
    journals.sort(key=lambda j: (j["posted_at"], j["source"], j["currency"]))
    for n, j in enumerate(journals, start=10001):
        j["journal_id"] = f"JNL-{n}"

    # The balances brought forward at the close of the day before the first day held. The control accounts come from the
    # records: what the product systems hold now, less everything they booked in the days held.
    bf: dict = {}
    for cur in sorted({a["currency"] for a in accounts.values()}):
        net = sum(t["amount"] if t["direction"] == "credit" else -t["amount"] for t in transactions.values() if t["currency"] == cur)
        bf[("2100", cur)] = round(sum(a["balance"] for a in accounts.values() if a["currency"] == cur) - net, 2)
    drawn = sum(ln["principal"] for lid, ln in loans.items() if lid in servicing and first <= ln["start_date"] <= last)
    repaid = sum(p["allocated_to_principal"] for rec in servicing.values() for p in rec["repayments"] if first <= p["received_on"] <= last)
    bf[("1400", "USD")] = round(sum(ln["outstanding"] for lid, ln in loans.items() if lid in servicing) + repaid - drawn, 2)
    chart = {}
    for code, name, kind, role, against, opening, note in ACCOUNTS:
        side = NORMAL_SIDE[kind]
        rows = [{"currency": "USD", "side": side, "amount": bf.get((code, "USD"), opening)}]
        for cur in sorted(c for (a, c) in bf if a == "2100" and c != "USD"):  # another currency is held at another bank
            if code in ("2100", "1100"):
                rows.append({"currency": cur, "side": side, "amount": bf[("2100", cur)]})
        chart[code] = {"account_code": code, "name": name, "type": kind, "normal_side": side, "role": role,
                       "posting_by_hand": role == "general", "set_against": against, "note": note, "brought_forward": rows}
    usd = lambda side: sum(r["amount"] for a in chart.values() for r in a["brought_forward"]
                           if r["currency"] == "USD" and r["side"] == side and r["amount"] is not None)
    chart["3100"]["brought_forward"][0]["amount"] = round(usd("debit") - usd("credit"), 2)
    rules = {r[0]: {"rule_id": r[0], "source": r[1], "event": r[2], "when": r[3],
                    "lines": [{"side": s, "account_code": a, "amount": part} for s, a, part in r[4]]} for r in RULES}
    return {"gl_accounts": chart, "gl_posting_rules": rules, "gl_periods": build_periods(today),
            "gl_journals": {j["journal_id"]: j for j in journals}, "gl_journal_drafts": {}}
