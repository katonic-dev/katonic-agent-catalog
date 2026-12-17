"""General ledger: the chart of accounts, the journals the product systems post, the trial balance, the control accounts
set against the customer balances, the loans and the receipts, and a check that works every batch out again."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import BaseModel, Field

from ..common import Ctx, conflict, listing, make_subapp, not_found, reg
from ..seed_ledger import (DEPOSITS, LOANS, MANUAL, RULES, SOURCE_WORDS, SUSPENSE_LIMIT_DAYS, balances, batch_rows,
                           build_batches, by_account, held_days, live_journals, subledger_balance)
from ..store import now_iso

KEY = "ledger"
TITLE = "General ledger"
LINE = ("The bank's own books at the level of a posting: the journals the product systems post each night, the trial "
        "balance, the control accounts set against the customer balances, the loans and the receipts, and a check of "
        "every batch.")

RECENT_DAYS = 14
Source = Literal["deposits_interface", "loans_interface", "manual"]
BatchState = Literal["posted", "not_posted", "posted_twice", "differs"]
KINDS = {"not_posted": "interface_batch_not_posted", "posted_twice": "interface_batch_posted_twice",
         "differs": "interface_journal_differs_from_entries"}
RUN_WORDS = {DEPOSITS: "the account servicing run", LOANS: "the loan servicing run"}


class Line(BaseModel):
    account_code: str = Field(..., min_length=1, description="The ledger account, for example 4200.")
    debit: float = Field(0.0, ge=0, description="The amount to debit. Leave 0 on a credit line.")
    credit: float = Field(0.0, ge=0, description="The amount to credit. Leave 0 on a debit line.")
    description: str = Field("", description="What the line is, in a few words.")


class JournalDraft(BaseModel):
    description: str = Field(..., min_length=1, description="What the journal is for, in one line.")
    accounting_date: str | None = Field(None, description="The day the journal is dated, YYYY-MM-DD. It must be in an open period and not "
                                                          "after the bank's date. Leave it out for the bank's date.")
    currency: Literal["USD", "EUR"] = Field("USD", description="The currency of every line. Default USD.")
    lines: list[Line] = Field(..., min_length=2, description="The lines. Each is a debit or a credit, and the debits must equal the credits.")
    reason: str = Field(..., min_length=1, description="Why the journal is needed, with the records it rests on, in plain sentences.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text. Default is agent.")


class Approval(BaseModel):
    approved_by: str = Field(..., min_length=1, description="The person who approves and posts the journal. It cannot be the person who wrote the draft.")


class Reversal(BaseModel):
    reversed_by: str = Field(..., min_length=1, description="The person who reverses the journal.")
    reason: str = Field(..., min_length=1, description="Why the journal is wrong, with the records that show it, in a sentence.")


class LatePosting(BaseModel):
    posted_by: str = Field(..., min_length=1, description="The person who has the batch posted.")
    reason: str = Field(..., min_length=1, description="What shows the batch is missing from the ledger, in a sentence.")


def money(x: float, currency: str = "USD") -> str:
    return f"{currency} {x:,.2f}"


def normal(account: dict, signed: float) -> float:
    """A balance on the account's own side: debits less credits for an asset, credits less debits for the rest."""
    return round(signed if account["normal_side"] == "debit" else -signed, 2) + 0.0  # never a minus nought


def sides(signed: float) -> dict:
    return {"side": "debit" if signed >= 0 else "credit", "amount": round(abs(signed), 2)}


def totals(j: dict) -> dict:
    return {"lines": len(j["lines"]), "total_debits": round(sum(l["debit"] for l in j["lines"]), 2),
            "total_credits": round(sum(l["credit"] for l in j["lines"]), 2)}


def header(j: dict) -> dict:
    return {**{k: v for k, v in j.items() if k != "lines"}, **totals(j)}


def effects(data: dict, effect: dict, currency: str) -> list[dict]:
    """What a wrong or missing posting does to each account: too_high or too_low on the account's own side, and by how much."""
    rows = []
    for code, signed in sorted(effect.items()):
        a = data["gl_accounts"][code]
        off = normal(a, signed)
        if not off:
            continue
        rows.append({"account_code": code, "account_name": a["name"], "role": a["role"], "currency": currency,
                     "ledger_is": "too_high" if off > 0 else "too_low", "by": abs(off)})
    return rows


def _because(rows: list[dict]) -> str:
    watched = [e for e in rows if e["role"] != "general"]
    if not watched:
        return ""
    parts = [f"account {e['account_code']} is {money(e['by'], e['currency'])} {e['ledger_is'].replace('_', ' ')}" for e in watched]
    return " Because of it " + " and ".join(parts) + "."


def suspense_items(data: dict, today: date) -> list[dict]:
    """The receipts in the suspense account at the close of the last day posted, with the days each has waited."""
    _, last = held_days(today)
    posted = {l_["record_id"]: bid for bid, b in build_batches(data, *held_days(today)).items() for l_ in b["entries"]}
    rows = []
    for r in sorted(data["ln_receipts"].values(), key=lambda r: r["receipt_id"]):
        if r["received_on"] > last:
            continue
        days = (today - date.fromisoformat(r["received_on"])).days
        waiting = r["status"] == "unallocated"
        rows.append({"item_id": r["receipt_id"], "account_code": "2300", "amount": r["amount"], "currency": r["currency"],
                     "received_on": r["received_on"], "days_in_suspense": days, "limit_days": SUSPENSE_LIMIT_DAYS,
                     "state": "waiting" if waiting else "allocated", "past_the_limit": waiting and days > SUSPENSE_LIMIT_DAYS,
                     "batch_id": posted.get(r["receipt_id"]), "payer_name": r["payer_name"], "reference": r["reference"],
                     "allocated_to": r["allocated_to"],
                     "note": r["note"] if waiting else f"Allocated to {r['allocated_to']} in loan servicing. The next run takes it out of suspense."})
    return rows


def findings(data: dict, today: date) -> list[dict]:
    """Every difference between the ledger and the records of the product systems, worked out from the records as they are."""
    out = []
    for r in batch_rows(data, today):
        if r["state"] == "posted":
            continue
        days = (today - date.fromisoformat(r["business_date"])).days
        eff = effects(data, r["effect"], r["currency"])
        what = f"the {r['entries']} {'entry' if r['entries'] == 1 else 'entries'} of {SOURCE_WORDS[r['source']].lower()} for {r['business_date']}"
        ids = ", ".join(r["journal_ids"])
        if r["state"] == "not_posted":
            text = (f"Batch {r['batch_id']}, {what}, debits {money(r['debits_of_the_entries'], r['currency'])}, is not in the "
                    f"ledger: no journal carries it. It has been missing for {days} days.")
        elif r["state"] == "posted_twice":
            text = (f"Batch {r['batch_id']}, {what}, debits {money(r['debits_of_the_entries'], r['currency'])}, is in the "
                    f"ledger {len(r['journal_ids'])} times: {ids}.")
        else:
            text = f"Journal {ids} carries batch {r['batch_id']} and does not agree with {what}."
        out.append({"kind": KINDS[r["state"]], "record_ids": [r["batch_id"], *r["journal_ids"]], "batch_id": r["batch_id"],
                    "journal_ids": r["journal_ids"], "since": r["business_date"], "days_outstanding": days, "effects": eff,
                    "sentence": text + _because(eff)})
    for j in sorted(data["gl_journals"].values(), key=lambda j: j["journal_id"]):
        if j["source"] != MANUAL or j["status"] != "posted" or j["reverses"]:
            continue
        hit = sorted({l["account_code"] for l in j["lines"] if data["gl_accounts"][l["account_code"]]["role"] != "general"})
        if not hit:
            continue
        eff = effects(data, by_account(j["lines"]), j["currency"])
        names = " and ".join(f"{c} {data['gl_accounts'][c]['name']}" for c in hit)
        out.append({"kind": "manual_posting_on_control_account", "record_ids": [j["journal_id"]], "batch_id": None,
                    "journal_ids": [j["journal_id"]], "since": j["accounting_date"],
                    "days_outstanding": (today - date.fromisoformat(j["accounting_date"])).days, "effects": eff,
                    "sentence": f"Journal {j['journal_id']}, entered by {j['prepared_by']} and dated {j['accounting_date']}, posts to account "
                                f"{names}. Only a product system's run posts there, and no entry in a product system stands "
                                f"behind this journal." + _because(eff)})
    for s in suspense_items(data, today):
        if s["past_the_limit"]:
            out.append({"kind": "suspense_item_past_limit", "record_ids": [s["item_id"]], "batch_id": s["batch_id"], "journal_ids": [],
                        "since": s["received_on"], "days_outstanding": s["days_in_suspense"], "effects": [],
                        "sentence": f"Receipt {s['item_id']} of {money(s['amount'], s['currency'])}, received on {s['received_on']}, has been in "
                                    f"account 2300 Loan receipts in suspense for {s['days_in_suspense']} days. The limit is "
                                    f"{SUSPENSE_LIMIT_DAYS} days. It is still unallocated in loan servicing."})
    return out


def control_rows(data: dict, today: date) -> list[dict]:
    """One row for each control, suspense and clearing account and currency: the ledger, what it is set against, and why they differ."""
    _, last = held_days(today)
    bal, found, rows = balances(data), findings(data, today), []
    for code, a in sorted(data["gl_accounts"].items()):
        if a["role"] == "general":
            continue
        for cur in sorted({c for (k, c) in bal if k == code}, key=lambda c: (c != "USD", c)):
            sub = subledger_balance(data, code, cur, last)
            if sub is None:
                continue
            v = bal[(code, cur)]
            ledger = normal(a, v["bf"] + v["debits"] - v["credits"])
            why = [{"kind": f["kind"], "record_ids": f["record_ids"], "since": f["since"],
                    "amount": e["by"] if e["ledger_is"] == "too_high" else -e["by"]}
                   for f in found for e in f["effects"] if (e["account_code"], e["currency"]) == (code, cur)]
            diff = round(ledger - sub, 2) + 0.0
            since = min((w["since"] for w in why), default=None)
            rows.append({"account_code": code, "name": a["name"], "role": a["role"], "currency": cur, "set_against": a["set_against"],
                         "ledger_balance": ledger, "subledger_balance": sub, "difference": diff, "agrees": diff == 0,
                         "explained_by": why, "unexplained": round(diff - sum(w["amount"] for w in why), 2) + 0.0,
                         "differs_since": since if diff else None,
                         "days_outstanding": (today - date.fromisoformat(since)).days if diff and since else 0})
    return rows


def unexplained(rows: list[dict]) -> list[dict]:
    """A finding for each row of the control report that would still differ once every other finding is put right."""
    out = []
    for r in rows:
        left = r["unexplained"]
        if not left:
            continue
        out.append({"kind": "control_difference_unexplained", "record_ids": [r["account_code"]], "batch_id": None, "journal_ids": [],
                    "since": None, "days_outstanding": 0,
                    "effects": [{"account_code": r["account_code"], "account_name": r["name"], "role": r["role"], "currency": r["currency"],
                                 "ledger_is": "too_high" if left > 0 else "too_low", "by": abs(left)}],
                    "sentence": f"Account {r['account_code']} {r['name']} would still be {money(abs(left), r['currency'])} "
                                f"{'above' if left > 0 else 'below'} the records it is set against once every other finding is put "
                                "right. No batch and no journal explains it: in the product system itself the entries of the days "
                                "held and the balances do not add up to each other. A person has to look at the product system's "
                                "records, and no journal in the ledger is the answer."})
    return out


def trial_balance(data: dict, as_at: str | None = None) -> list[dict]:
    """For each currency, every account with its balance brought forward, the debits and credits posted, and its balance."""
    bal, out = balances(data, as_at), []
    for cur in sorted({c for (_, c) in bal}, key=lambda c: (c != "USD", c)):
        rows = []
        for (code, c), v in sorted(bal.items()):
            if c != cur:
                continue
            a, signed = data["gl_accounts"][code], round(v["bf"] + v["debits"] - v["credits"], 2)
            rows.append({"account_code": code, "name": a["name"], "type": a["type"], "role": a["role"],
                         "brought_forward_debit": max(v["bf"], 0.0), "brought_forward_credit": max(-v["bf"], 0.0),
                         "debits": v["debits"], "credits": v["credits"],
                         "balance_debit": max(signed, 0.0), "balance_credit": max(-signed, 0.0)})
        dr, cr = round(sum(r["balance_debit"] for r in rows), 2), round(sum(r["balance_credit"] for r in rows), 2)
        out.append({"currency": cur, "accounts": rows, "total_debit_balances": dr, "total_credit_balances": cr, "balances": dr == cr})
    return out


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE,
                      description="This system is the bank's general ledger for the last 89 days. Each night a run posts one journal "
                                  "for each product system, day and currency: account servicing posts the booked entries of the core "
                                  "system, loan servicing posts the loans paid out, the repayments and the receipts. A control "
                                  "account should equal the sum of the records it stands for: customer deposits against the "
                                  "customer balances, loans against the principal outstanding, the suspense account against the "
                                  "receipts no loan was found for. The ledger is posted up to the day before the bank's date. It "
                                  "works every batch out again from the records and names each difference. A journal entered by "
                                  "a person is a draft until a second person posts it; reversing a journal and posting a missing "
                                  "batch are changes for a named person.")
    st = ctx.store
    d = lambda: st.data
    day0 = lambda: ctx.settings.bank_today
    today = lambda: day0().isoformat()
    held = lambda: held_days(day0())
    code_path = Path(..., description="Ledger account code, for example 2100.")
    journal_path = Path(..., description="Journal id, for example JNL-10112.")
    batch_path = Path(..., description="Batch id, for example GLB-DEP-20261118.")

    def frame() -> dict:
        return {"first_day_held": held()[0], "posted_through": held()[1], "read_on": today()}

    def account_or_404(code: str) -> dict:
        a = d()["gl_accounts"].get(code.strip())
        if not a:
            raise not_found("ledger account", code, "Use list_ledger_accounts to find the codes.")
        return a

    def a_day(text: str | None, name: str, default: str) -> str:
        if not text:
            return default
        try:
            day = date.fromisoformat(text).isoformat()
        except ValueError:
            raise HTTPException(422, f"{name} must be a date written YYYY-MM-DD, and {text} is not.")
        if day > today():
            raise HTTPException(422, f"{name} is {day}, after the bank's date {today()}. The ledger holds no day still to come.")
        return day

    def window(date_from: str | None, date_to: str | None, everything: bool = False) -> tuple[str, str]:
        """The days asked for. With no date given: the last 14 days, or every day held when a search asks for everything."""
        start = held()[0] if everything else (day0() - timedelta(days=RECENT_DAYS - 1)).isoformat()
        return a_day(date_from, "date_from", start if not date_to else held()[0]), a_day(date_to, "date_to", today())

    def posted_by(code: str) -> list[str]:
        return [r[0] for r in RULES if any(a == code for _, a, _ in r[4])]

    def account_row(a: dict, bal: dict) -> dict:
        rows = []
        for (code, cur), v in sorted(bal.items(), key=lambda kv: (kv[0][1] != "USD", kv[0][1])):
            if code == a["account_code"]:
                rows.append({"currency": cur, "brought_forward": sides(v["bf"]), "debits": v["debits"], "credits": v["credits"],
                             "balance": sides(round(v["bf"] + v["debits"] - v["credits"], 2))})
        return {**{k: v for k, v in a.items() if k != "brought_forward"}, "posting_rules": posted_by(a["account_code"]), "balances": rows}

    def with_names(lines: list[dict]) -> list[dict]:
        return [{**l, "account_name": d()["gl_accounts"][l["account_code"]]["name"]} for l in lines]

    def new_journal_id() -> str:
        return st.next_free("ledger_journal", 20001, d()["gl_journals"], lambda n: f"JNL-{n}")

    def clock() -> str:
        return f"{today()} {now_iso()[11:16]}"

    # ---------------------------------------------------------------- the chart, the periods and the rules
    @reg(app, "get", "/accounts", "list_ledger_accounts", "List the ledger accounts",
         "List the chart of accounts with the balance of each today. Each row has account_code, name, type (asset, liability, "
         "equity, income, expense), normal_side (the side its balance is usually on), role and the balances currency by "
         "currency: the balance brought forward at the start of the days held, the debits and credits posted since, and the "
         "balance. The roles: control (it should equal the sum of the records of a product system, named in set_against), "
         "suspense (money waiting to be allocated), clearing (nil once both runs have posted) and general. posting_by_hand "
         "is false for a control, suspense or clearing account: only a run posts there. posting_rules names the rules that "
         "post to the account.")
    def list_ledger_accounts(role: Literal["control", "suspense", "clearing", "general"] | None = Query(None, description="Only accounts with this role.")):
        bal = balances(d())
        rows = [account_row(a, bal) for _, a in sorted(d()["gl_accounts"].items()) if role is None or a["role"] == role]
        return listing(rows, **frame())

    @reg(app, "get", "/accounts/{account_code}", "get_ledger_account", "Get one ledger account",
         "Read one account: its name, type, role and note, its balances currency by currency, the posting rules that post to "
         "it, and for a control, suspense or clearing account the comparison with what it is set against: ledger_balance, "
         "subledger_balance, difference, the findings that explain the difference and what is left unexplained. Use "
         "list_account_postings for the lines behind the balance.")
    def get_ledger_account(account_code: str = code_path):
        a = account_or_404(account_code)
        rules = [r for r in d()["gl_posting_rules"].values() if any(l["account_code"] == a["account_code"] for l in r["lines"])]
        return {**account_row(a, balances(d())), "rules": rules,
                "control": [r for r in control_rows(d(), day0()) if r["account_code"] == a["account_code"]], **frame()}

    @reg(app, "get", "/accounts/{account_code}/postings", "list_account_postings", "List the postings on a ledger account",
         "List the journal lines posted to one account, oldest first, each with the journal, the batch, the day of the "
         "entries (business_date), the day it is dated in the ledger (accounting_date), the event, the number of entries it "
         "sums, the debit or credit and the balance after it on the account's own side. With no dates it gives the last 14 "
         "days; give date_from and date_to (accounting dates) for other days, back to the first day held. balance_before is "
         "the balance at the start of the first day listed.")
    def list_account_postings(account_code: str = code_path,
                              currency: Literal["USD", "EUR"] = Query("USD", description="The currency of the postings. Default USD."),
                              date_from: str | None = Query(None, description="First accounting date, YYYY-MM-DD. Leave it out for 14 days ago."),
                              date_to: str | None = Query(None, description="Last accounting date, YYYY-MM-DD. Leave it out for the bank's date.")):
        a = account_or_404(account_code)
        first, last = window(date_from, date_to)
        bf = next((r["amount"] if r["side"] == "debit" else -r["amount"] for r in a["brought_forward"] if r["currency"] == currency), 0.0)
        rows, before = [], bf
        for j in sorted(d()["gl_journals"].values(), key=lambda j: (j["accounting_date"], j["posted_at"], j["journal_id"])):
            if j["currency"] != currency or j["accounting_date"] > last:
                continue
            for l in j["lines"]:
                if l["account_code"] != a["account_code"]:
                    continue
                if j["accounting_date"] < first:
                    before = round(before + l["debit"] - l["credit"], 2)
                    continue
                rows.append({"journal_id": j["journal_id"], "line": l["line"], "source": j["source"], "batch_id": j["batch_id"],
                             "business_date": j["business_date"], "accounting_date": j["accounting_date"], "event": l["event"],
                             "entries": l["entries"], "debit": l["debit"], "credit": l["credit"], "description": l["description"],
                             "journal_status": j["status"]})
        running = before
        for r in rows:
            running = round(running + r["debit"] - r["credit"], 2)
            r["balance_after"] = normal(a, running)
        return listing(rows, account_code=a["account_code"], name=a["name"], currency=currency, normal_side=a["normal_side"],
                       date_from=first, date_to=last, balance_before=normal(a, before), balance_after=normal(a, running))

    @reg(app, "get", "/periods", "list_accounting_periods", "List the accounting periods",
         "List the months the ledger holds journals for: period (YYYY-MM), first_day, last_day, status (open or closed), the "
         "day it was closed and the number of journals dated in it. A month is closed on the 5th of the month after it. A "
         "journal entered by a person, a reversal and a batch posted late are all dated in an open period. The answer also "
         "gives first_day_held (the first day the ledger holds) and posted_through (the last day whose batches the nightly "
         "runs have posted, which is the day before the bank's date).")
    def list_accounting_periods():
        count: dict = {}
        for j in d()["gl_journals"].values():
            count[j["period"]] = count.get(j["period"], 0) + 1
        return listing([{**p, "journals": count.get(p["period"], 0)} for _, p in sorted(d()["gl_periods"].items())], **frame())

    @reg(app, "get", "/posting-rules", "get_posting_rules", "Read the posting rules",
         "Read the rules the nightly runs post by. Each rule has rule_id, source (deposits_interface for account servicing, "
         "loans_interface for loan servicing), the event it applies to, when it applies in a sentence, and its lines: the "
         "side, the account and which amount of the entry goes there (amount, or the interest or the principal part of a "
         "loan repayment). An event of account servicing is the type of a booked entry of the core system. Use the rules to "
         "work out what a batch should have posted.")
    def get_posting_rules(source: Literal["deposits_interface", "loans_interface"] | None = Query(None, description="Only the rules of this source.")):
        rows = [{**r, "lines": with_names(r["lines"])} for _, r in sorted(d()["gl_posting_rules"].items()) if source is None or r["source"] == source]
        return listing(rows)

    # ---------------------------------------------------------------- journals
    @reg(app, "get", "/journals", "list_journals", "List the journals",
         "List the journals, oldest first, without their lines: journal_id, source (deposits_interface, loans_interface or "
         "manual), batch_id, business_date (the day of the entries it carries), accounting_date, period, posted_at, "
         "currency, description, status (posted or reversed), reverses and reversed_by (the other journal of a reversal), "
         "who prepared and approved it, the number of lines and the totals. With no dates and no batch_id it gives the last "
         "14 days; give date_from and date_to (accounting dates) or a batch_id for others. Use get_journal for the lines.")
    def list_journals(source: Source | None = Query(None, description="Only journals from this source."),
                      status: Literal["posted", "reversed"] | None = Query(None, description="Only journals with this status."),
                      account_code: str | None = Query(None, description="Only journals with a line on this account, for example 2100."),
                      batch_id: str | None = Query(None, description="Only the journals that carry this batch, for example GLB-DEP-20261118."),
                      date_from: str | None = Query(None, description="First accounting date, YYYY-MM-DD."),
                      date_to: str | None = Query(None, description="Last accounting date, YYYY-MM-DD.")):
        if account_code is not None:
            account_or_404(account_code)
        first, last = window(date_from, date_to, everything=batch_id is not None)
        rows = [header(j) for j in sorted(d()["gl_journals"].values(), key=lambda j: (j["accounting_date"], j["posted_at"], j["journal_id"]))
                if first <= j["accounting_date"] <= last and (source is None or j["source"] == source)
                and (status is None or j["status"] == status) and (batch_id is None or j["batch_id"] == batch_id.strip())
                and (account_code is None or any(l["account_code"] == account_code.strip() for l in j["lines"]))]
        return listing(rows, date_from=first, date_to=last, **frame())

    @reg(app, "get", "/journals/{journal_id}", "get_journal", "Get one journal with its lines",
         "Read one journal: its header and every line with the account, the debit or the credit, the event, the posting "
         "rule and the number of entries the line sums. A journal balances: total_debits equals total_credits. For a journal "
         "of a nightly run the answer also gives the batch it carries and its state: posted (one journal that agrees with "
         "the entries), posted_twice, differs or not_posted. Use get_interface_batch for the entries behind it.")
    def get_journal(journal_id: str = journal_path):
        j = d()["gl_journals"].get(journal_id)
        if not j:
            raise not_found("journal", journal_id, "Use list_journals to find ids.")
        out = {**header(j), "lines": with_names(j["lines"])}
        if j["batch_id"]:
            out["batch"] = next((r for r in batch_rows(d(), day0()) if r["batch_id"] == j["batch_id"]), None)
        return out

    @reg(app, "get", "/trial-balance", "get_trial_balance", "Get the trial balance",
         "Read the trial balance, one part for each currency: every account with its balance brought forward, the debits and "
         "the credits posted, and its balance in the debit or the credit column. total_debit_balances equals "
         "total_credit_balances when the books balance. Give as_at for the balance at the close of an earlier day, by "
         "accounting date; leave it out for everything posted so far. A balanced trial balance does not show that a control "
         "account agrees with its records: use get_control_report for that.")
    def get_trial_balance(as_at: str | None = Query(None, description="The day to read the balances for, YYYY-MM-DD. Leave it out for today.")):
        day = a_day(as_at, "as_at", today())
        if day < held()[0]:
            raise HTTPException(422, f"as_at is {day}, before {held()[0]}, the first day the ledger holds.")
        return {"as_at": day, "currencies": trial_balance(d(), day), **frame()}

    # ---------------------------------------------------------------- control accounts and batches
    @reg(app, "get", "/control-accounts", "get_control_report", "Read the control report",
         "Set each control, suspense and clearing account against the records it stands for, worked out now from those "
         "records at the close of the last day posted. Each row has the account, the currency, ledger_balance, "
         "subledger_balance, difference (ledger less records: above zero means the ledger shows more), agrees, the findings "
         "that explain the difference with the amount each accounts for, what is left unexplained (nil unless the product "
         "system's own entries and balances disagree), the day the oldest "
         "difference began and the days it has been outstanding. What each account is set against: 2100 the balances of the "
         "customer accounts in the core system, 1400 the principal outstanding of the loans, 2300 the receipts no loan was "
         "found for, 2200 nil. Entries booked on the bank's date are not in the ledger yet and are left out of both sides.")
    def get_control_report():
        rows = control_rows(d(), day0())
        return listing(rows, differing=sum(1 for r in rows if not r["agrees"]), **frame())

    @reg(app, "get", "/batches", "list_interface_batches", "List the batches of the nightly runs",
         "List the batches: one for each product system, day and currency that has entries, worked out now from the records "
         "of the product systems. Each row has batch_id, source, business_date, currency, the number of entries, the debits "
         "they come to, the journals that carry it and its state: posted (one journal that agrees with the entries), "
         "not_posted (no journal), posted_twice (more than one journal) or differs (one journal that does not agree). With "
         "no dates and no state it gives the last 14 days; give a state or dates to search every day held.")
    def list_interface_batches(source: Literal["deposits_interface", "loans_interface"] | None = Query(None, description="Only batches of this source."),
                               state: BatchState | None = Query(None, description="Only batches in this state."),
                               date_from: str | None = Query(None, description="First day of entries, YYYY-MM-DD."),
                               date_to: str | None = Query(None, description="Last day of entries, YYYY-MM-DD.")):
        first, last = window(date_from, date_to, everything=state is not None)
        rows = [{k: v for k, v in r.items() if k != "effect"} | {"effects": effects(d(), r["effect"], r["currency"])}
                for r in batch_rows(d(), day0())
                if first <= r["business_date"] <= last and (source is None or r["source"] == source) and (state is None or r["state"] == state)]
        return listing(rows, date_from=first, date_to=last, **frame())

    @reg(app, "get", "/batches/{batch_id}", "get_interface_batch", "Get one batch with the entries behind it",
         "Read one batch: the records of the product system it sums (the booked entries of the core system, or the loans, "
         "repayments and receipts of loan servicing), each with the event and the rule it posts by; the lines those records "
         "come to; the journals that carry the batch; its state; and what the difference does to each account. The records "
         "are read as they are now, so this is what the run should have posted.")
    def get_interface_batch(batch_id: str = batch_path):
        row = next((r for r in batch_rows(d(), day0()) if r["batch_id"] == batch_id), None)
        if not row:
            raise not_found("batch", batch_id, f"Use list_interface_batches to find ids. A batch exists for each day up to {held()[1]} that has entries.")
        b = build_batches(d(), *held()).get(batch_id)
        entries = [{"record_id": e["record_id"], "event": e["event"], "belongs_to": e["belongs_to"], **e["parts"]} for e in (b["entries"] if b else [])]
        return {**{k: v for k, v in row.items() if k != "effect"}, "effects": effects(d(), row["effect"], row["currency"]),
                "records": entries, "lines_of_the_entries": with_names(b["lines"]) if b else [],
                "journals": [{**header(j), "lines": with_names(j["lines"])} for j in live_journals(d()).get(batch_id, [])], **frame()}

    @reg(app, "get", "/suspense-items", "list_suspense_items", "List the items in suspense",
         "List the receipts that sit in account 2300 Loan receipts in suspense: item_id (the receipt id of loan servicing), "
         "the amount, the day received, days_in_suspense, the limit in days, the batch that posted it, the payer and the "
         "reference, and state: waiting (no loan found yet) or allocated (a person allocated it in loan servicing, and the "
         "next run takes it out of suspense). past_the_limit is true for a waiting item older than the limit. An item is "
         "allocated in loan servicing with allocate_loan_receipt, not in the ledger.")
    def list_suspense_items():
        rows = suspense_items(d(), day0())
        return listing(rows, total=round(sum(r["amount"] for r in rows), 2), limit_days=SUSPENSE_LIMIT_DAYS, **frame())

    # ---------------------------------------------------------------- journals entered by a person
    @reg(app, "get", "/journal-drafts", "list_journal_drafts", "List the journal drafts",
         "Read every journal drafted by a person or an agent, each with its versions: who wrote it and when, the date, the "
         "currency, the lines, the totals and the reason. posted_as is the journal a draft became once a second person "
         "posted it, and empty until then. A draft posts nothing.")
    def list_journal_drafts():
        return listing([v for _, v in sorted(d()["gl_journal_drafts"].items())])

    def checked(body: JournalDraft) -> dict:
        day = a_day(body.accounting_date, "accounting_date", today())
        period = d()["gl_periods"].get(day[:7])
        if not period:
            raise HTTPException(422, f"accounting_date is {day}, before {held()[0]}, the first day the ledger holds. Nothing was saved.")
        if period["status"] != "open":
            raise HTTPException(422, f"accounting_date is {day}, in period {period['period']}, which was closed on {period['closed_on']}. "
                                     "A journal is dated in an open period. Nothing was saved.")
        lines = []
        for n, l in enumerate(body.lines, start=1):
            a = d()["gl_accounts"].get(l.account_code.strip())
            if not a:
                raise HTTPException(422, f"Line {n}: there is no account {l.account_code}. Use list_ledger_accounts to find the codes. Nothing was saved.")
            if (l.debit > 0) == (l.credit > 0):
                raise HTTPException(422, f"Line {n}: a line is a debit or a credit, one of the two, and this one has debit "
                                         f"{l.debit:,.2f} and credit {l.credit:,.2f}. Nothing was saved.")
            if not a["posting_by_hand"]:
                raise HTTPException(422, f"Line {n}: account {a['account_code']} {a['name']} is a {a['role']} account. Only a product "
                                         "system's run posts there, so a journal entered by a person cannot. Put the record right in "
                                         "the product system, reverse the journal that is wrong, or have the missing batch posted. "
                                         "Nothing was saved.")
            lines.append({"line": n, "account_code": a["account_code"], "debit": round(l.debit, 2), "credit": round(l.credit, 2),
                          "event": "manual", "rule_id": None, "entries": 0, "description": l.description})
        dr, cr = round(sum(l["debit"] for l in lines), 2), round(sum(l["credit"] for l in lines), 2)
        if dr != cr:
            raise HTTPException(422, f"The debits come to {money(dr, body.currency)} and the credits to {money(cr, body.currency)}: a journal "
                                     f"must balance, and this one is out by {money(abs(round(dr - cr, 2)), body.currency)}. Nothing was saved.")
        return {"description": body.description, "accounting_date": day, "currency": body.currency, "lines": lines,
                "total_debits": dr, "total_credits": cr, "reason": body.reason}

    @reg(app, "post", "/journal-drafts", "save_journal_draft", "Save a journal entered by a person (draft)",
         "Save a journal for a second person to post: the description, the date, the currency, the lines and the reason. "
         "This is a draft: stored with who wrote it, a time and a version number, earlier versions kept (the same "
         "description gives a new version). It posts nothing and changes no balance. Refused with 422, with the figures, "
         "when the debits do not equal the credits, when a line is not a debit or a credit, when an account does not exist, "
         "when the date is in a closed period or after the bank's date, and when a line posts to a control, suspense or "
         "clearing account: only a product system's run posts there.")
    def save_journal_draft(body: JournalDraft):
        payload = checked(body)
        key = " ".join(body.description.lower().split())
        with st.lock:
            drafts = d()["gl_journal_drafts"]
            item = next((x for x in drafts.values() if x["key"] == key and not x["posted_as"]), None)
            if item is None:
                did = st.next_free("ledger_draft", 1001, drafts, lambda n: f"JDR-{n}")
                item = drafts[did] = {"draft_id": did, "key": key, "description": body.description, "versions": [],
                                      "posted_as": None, "approved_by": None}
            v = st.add_draft(item, "versions", {k: val for k, val in payload.items() if k != "description"}, body.drafted_by)
        return {"applied": True, "kind": "draft", "draft_id": item["draft_id"], "draft": v}

    @reg(app, "post", "/journal-drafts/{draft_id}/post", "post_journal_draft", "Post a journal draft (change)",
         "Post the newest version of a journal draft to the ledger. This is a change and needs the name of the person who "
         "approves it. The journal is dated as the draft says and the balances of its accounts change. Refused with 409, and "
         "nothing changes, when the person who approves is the person who wrote the draft (a second person approves a "
         "journal), when the draft was already posted, and when its date has fallen in a closed period.")
    def post_journal_draft(body: Approval, draft_id: str = Path(..., description="Draft id, for example JDR-1001.")):
        with st.lock:
            item = d()["gl_journal_drafts"].get(draft_id)
            if not item:
                raise not_found("journal draft", draft_id, "Use list_journal_drafts to find ids.")
            if item["posted_as"]:
                raise conflict(f"Draft {draft_id} was already posted as {item['posted_as']}, approved by {item['approved_by']}. Nothing was changed.")
            v = item["versions"][-1]
            if " ".join(body.approved_by.lower().split()) == " ".join(v["drafted_by"].lower().split()):
                raise conflict(f"{body.approved_by} wrote draft {draft_id} and cannot approve it: a second person approves a journal "
                               f"of {money(v['total_debits'], v['currency'])}. Nothing was changed.")
            period = d()["gl_periods"][v["accounting_date"][:7]]
            if period["status"] != "open":
                raise conflict(f"Draft {draft_id} is dated {v['accounting_date']}, in period {period['period']}, which was closed on "
                               f"{period['closed_on']}. Nothing was changed.")
            jid = new_journal_id()
            j = {"journal_id": jid, "source": MANUAL, "batch_id": None, "business_date": v["accounting_date"],
                 "accounting_date": v["accounting_date"], "period": v["accounting_date"][:7], "posted_at": clock(),
                 "currency": v["currency"], "description": item["description"], "status": "posted", "reverses": None,
                 "reversed_by": None, "prepared_by": v["drafted_by"], "approved_by": body.approved_by, "reason": v["reason"],
                 "lines": [dict(l) for l in v["lines"]]}
            d()["gl_journals"][jid] = j
            item.update(posted_as=jid, approved_by=body.approved_by)
            st.save()
        return {"applied": True, "kind": "change", "draft_id": draft_id, "journal": {**header(j), "lines": with_names(j["lines"])}}

    # ---------------------------------------------------------------- putting the ledger right
    @reg(app, "post", "/journals/{journal_id}/reverse", "reverse_journal", "Reverse a journal (change)",
         "Reverse one journal: the bank posts a second journal with every debit and credit the other way round, dated the "
         "bank's date, and marks the first as reversed. This is a change and needs the name of the person and the reason. "
         "Use it for a journal that should not be in the ledger: the second journal of a batch posted twice, a journal that "
         "does not agree with its entries, or a journal entered by a person. Refused with 409, with the figures, and nothing "
         "changes, when the journal is already reversed, when it is itself a reversal, and when it is the only journal that "
         "carries its batch and agrees with the entries: reversing that one would take the entries out of the ledger.")
    def reverse_journal(body: Reversal, journal_id: str = journal_path):
        with st.lock:
            j = d()["gl_journals"].get(journal_id)
            if not j:
                raise not_found("journal", journal_id, "Use list_journals to find ids.")
            if j["reverses"]:
                raise conflict(f"Journal {journal_id} is itself the reversal of {j['reverses']}. A reversal is not reversed. Nothing was changed.")
            if j["status"] == "reversed":
                raise conflict(f"Journal {journal_id} was already reversed by {j['reversed_by']}. Nothing was changed.")
            if j["batch_id"]:
                row = next(r for r in batch_rows(d(), day0()) if r["batch_id"] == j["batch_id"])
                if row["state"] == "posted":
                    raise conflict(f"Journal {journal_id} is the only journal that carries batch {j['batch_id']}: the {row['entries']} "
                                   f"entries of {SOURCE_WORDS[j['source']].lower()} for {j['business_date']} come to debits "
                                   f"{money(row['debits_of_the_entries'], j['currency'])}, and the journal agrees with them. Reversing "
                                   "it would take those entries out of the ledger. Nothing was changed.")
            jid = new_journal_id()
            new = {**{k: v for k, v in j.items() if k != "lines"}, "journal_id": jid, "accounting_date": today(), "period": today()[:7],
                   "posted_at": clock(), "description": f"Reversal of {journal_id}: {j['description']}", "status": "posted",
                   "reverses": journal_id, "reversed_by": None, "prepared_by": body.reversed_by, "approved_by": None,
                   "reason": body.reason,
                   "lines": [{**l, "debit": l["credit"], "credit": l["debit"]} for l in j["lines"]]}
            d()["gl_journals"][jid] = new
            j.update(status="reversed", reversed_by=jid)
            st.save()
            touched = {l["account_code"] for l in j["lines"]}
            after = [r for r in control_rows(d(), day0()) if r["account_code"] in touched]
        return {"applied": True, "kind": "change", "reversed": header(j), "journal": {**header(new), "lines": with_names(new["lines"])},
                "control_accounts_after": after}

    @reg(app, "post", "/batches/{batch_id}/post", "post_interface_batch", "Post a batch that is missing from the ledger (change)",
         "Have a batch the nightly run did not post put through now: the bank works the lines out from the records of the "
         "product system as they are, by the posting rules, and posts one journal dated the bank's date, with the day of "
         "the entries kept as business_date. This is a change and needs the name of the person and the reason. Refused with "
         "409, with the journal and its figures, and nothing is posted, when a journal already carries the batch: a batch "
         "that is in the ledger and wrong is reversed first with reverse_journal.")
    def post_interface_batch(body: LatePosting, batch_id: str = batch_path):
        with st.lock:
            b = build_batches(d(), *held()).get(batch_id)
            live = live_journals(d()).get(batch_id, [])
            if live:
                first = live[0]
                raise conflict(f"Batch {batch_id} is already in the ledger: {', '.join(j['journal_id'] for j in live)}, posted at "
                               f"{first['posted_at']}, debits {money(totals(first)['total_debits'], first['currency'])}. Nothing was posted.")
            if not b:
                raise not_found("batch", batch_id, f"Use list_interface_batches to find ids. A batch exists for each day up to {held()[1]} that has entries.")
            jid = new_journal_id()
            j = {"journal_id": jid, "source": b["source"], "batch_id": batch_id, "business_date": b["business_date"],
                 "accounting_date": today(), "period": today()[:7], "posted_at": clock(), "currency": b["currency"],
                 "description": f"{SOURCE_WORDS[b['source']]} entries of {b['business_date']}, posted late", "status": "posted",
                 "reverses": None, "reversed_by": None, "prepared_by": body.posted_by, "approved_by": None, "reason": body.reason,
                 "lines": [dict(l) for l in b["lines"]]}
            d()["gl_journals"][jid] = j
            st.save()
            touched = {l["account_code"] for l in j["lines"]}
            after = [r for r in control_rows(d(), day0()) if r["account_code"] in touched]
        return {"applied": True, "kind": "change", "journal": {**header(j), "lines": with_names(j["lines"])}, "control_accounts_after": after}

    # ---------------------------------------------------------------- the check
    @reg(app, "get", "/ledger-check", "check_general_ledger", "Check the ledger against the records of the product systems",
         "Work every batch of the days held out again from the records of the product systems, set it beside the journals, "
         "and look through the journals entered by people and the items in suspense. Each finding has its kind, the ids of "
         "the records, the batch, the journals, the day it began, the days outstanding, what it does to each account "
         "(too_high or too_low on the account's own side, and by how much) and a sentence. The kinds: "
         "interface_batch_not_posted (entries with no journal), interface_batch_posted_twice (more than one journal for one "
         "batch), interface_journal_differs_from_entries (a journal that does not agree with its entries), "
         "manual_posting_on_control_account (a journal entered by a person posts to a control, suspense or clearing "
         "account), suspense_item_past_limit (a receipt waiting in suspense for more than 7 days) and "
         "control_difference_unexplained (a control account would still differ from its records once every other finding "
         "is put right, so the product system's own entries and balances disagree). It is worked out afresh on every call, "
         "so a finding goes when its record is put right. It saves nothing and changes nothing.")
    def check_general_ledger():
        control = control_rows(d(), day0())
        rows = findings(d(), day0()) + unexplained(control)
        by_kind: dict = {}
        for f in rows:
            by_kind[f["kind"]] = by_kind.get(f["kind"], 0) + 1
        return {"count": len(rows), "items": rows, "by_kind": by_kind, "control_accounts_differing":
                sum(1 for r in control if not r["agrees"]), "saved": False, **frame()}

    return app
