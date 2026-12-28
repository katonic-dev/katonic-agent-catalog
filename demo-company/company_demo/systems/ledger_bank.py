"""Ledger, part 2: the bank accounts with their statements and the bank rules BR-1 to BR-9 (Bank Reconciliation
Exceptions), registered on the ledger app.

For one bank account and one statement date the system works out, per unmatched bank line, the one ledger item with an
identical reference (the only candidate it offers) with the amount and date differences, or that no ledger item holds the
reference; for a fee line, whether any ledger entry holds its reference; per ledger item still open, its last day to clear
in working days, whether a later statement shows it clearing and on which line, and within days or overdue with the
working days past; per transfer between own accounts, the other side's bank line or that none is held; per match a person
made, both amounts and the difference; the closing balance worked out and its difference from the printed one; and the
unexplained difference with its side. The review is saved as a draft. Nothing here matches, enters or posts an item, and
nothing says whose a receipt is. Only the last four digits of an account are given.
"""

from __future__ import annotations

from datetime import date
from typing import Annotated, Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, reg
from ..seed_common import working_days_after
from ..seed_ledger_bank import (BANK_ACCOUNTS, CLEAR_DAYS, clearing_line, last_day_to_clear, matches_of_line, open_items_at,
                                person_matches_up_to, signed, statement_id, unmatched_lines_on, worked_out_closing)
from ..seed_registry import named
from .ledger_shared import (Author, NeededText, amt, c, clean_proposal, ending, long_date, long_time, measure, money, money_c,
                            once, plural, read_date)

MARK = Literal["candidate", "entry needed", "unknown receipt", "within days", "overdue", "one side only", "amounts differ",
               "zero", "unexplained", "disagree", "rules silent"]
RECONCILED = "for the treasury accountant, reconciled"
TO_CLEAR = "for the treasury accountant, items to clear"
TO_FIND = "for the treasury accountant, an unexplained difference to find"
CONTROL = "for the treasury accountant, a control point first"
DISAGREE = "for the treasury accountant, the records disagree"
SILENT = "for the treasury accountant, the rules do not cover it"
PROPOSAL = Literal["for the treasury accountant, reconciled", "for the treasury accountant, items to clear",
                   "for the treasury accountant, an unexplained difference to find",
                   "for the treasury accountant, a control point first", "for the treasury accountant, the records disagree",
                   "for the treasury accountant, the rules do not cover it"]
AUTO_WITHIN_WORKING_DAYS = 5


class ReconRow(ForgivingModel):
    item: NeededText = Field(..., min_length=1, description=(
        "The bank line, ledger item, transfer, match or balance the row is about (BSL-8202, CHQ-004402, JE-8121, the "
        "closing balance, the unexplained difference). Never a hyphen."))
    what_the_records_show: NeededText = Field(..., min_length=1, description=(
        "What the records show, in one line, with amounts, dates and working days as the system gave them, an amount as "
        "'a payment of' or 'a receipt of' and never with a minus sign. Where nothing was found, say so in plain words."))
    rule: str = Field("-", description="The bank rule, BR-1 to BR-9. A hyphen when there is none.")
    mark: MARK = Field(..., description="One of: candidate, entry needed, unknown receipt, within days, overdue, one side "
                                        "only, amounts differ, zero, unexplained, disagree, rules silent.")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_proposal(value, MARK.__args__)


class ReconReview(ForgivingModel):
    statement_date: str = Field("", description="The statement date, 2026-11-27 or 27 Nov 2026. Empty, today or a hyphen is "
                                                "the latest statement held before the company date.")
    rows: Annotated[list[ReconRow], once("item")] = Field(..., min_length=1, description=(
        "Each unmatched bank line in statement order, then each unmatched ledger item by date, then each transfer's other "
        "side, then each match by a person that holds a difference; the last row is the unexplained difference."))
    proposal: PROPOSAL = Field(..., description=(
        "The first that applies: for the treasury accountant, the rules do not cover it; for the treasury accountant, the "
        "records disagree; for the treasury accountant, a control point first; for the treasury accountant, an unexplained "
        "difference to find; for the treasury accountant, items to clear; for the treasury accountant, reconciled. Send the "
        "words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the treasury accountant. May be left empty.")
    drafted_by: Author = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


def _way(cents: int) -> str:
    return f"a receipt of {money_c(abs(cents))}" if cents > 0 else f"a payment of {money_c(abs(cents))}"


def _side(cents: int) -> str:
    return "none" if cents == 0 else ("the bank above the ledger" if cents > 0 else "the ledger above the bank")


def reconcile(d: dict, account: str, day: str, today: str) -> dict:
    """The whole reconciliation of one account on one statement date. The statement must be held."""
    st = d["gl_statements"][statement_id(account, day)]
    lines = d.get("gl_statement_lines", {})
    items = d.get("gl_ledger_items", {})
    own = [lines[x] for x in st.get("line_ids", []) if x in lines]
    unmatched = unmatched_lines_on(d, account, day)
    open_items = open_items_at(d, account, day)
    rows = []
    offered = set()
    for ln in unmatched:
        amount = c(signed(ln))
        if ln["kind"] not in ("payment", "receipt", "fee", "interest", "transfer"):
            ref_in_text = [x for x in lines.values() if x["id"] != ln["id"] and x["reference"] in ln["reference"]
                           and x["account"] == account]
            named_line = ref_in_text[0] if ref_in_text else None
            extra = ""
            if named_line:
                m = matches_of_line(d, named_line["id"])
                party = items[m[0]["item_ids"][0]]["party_id"] if m and m[0]["item_ids"] else None
                extra = (f" The bank's text names {named_line['reference']}, {_way(c(signed(named_line)))} on "
                         f"{long_date(named_line['date'])} as {named_line['id']}"
                         + (f", matched to the payment to {named(d, party)}" if party else "") + ".")
            rows.append(measure(ln["id"], "BR-9", "rules silent",
                                f"{ln['id']}, {_way(amount)}, {ln['reference']}: the bank marks it a {ln['kind']}. These rules "
                                f"cover payments, receipts, fees, interest and transfers between own accounts; the rules hold "
                                f"nothing on a {ln['kind']}.{extra}", "the statement", line_id=ln["id"],
                                amount=amt(amount), kind=ln["kind"]))
            continue
        same_ref = [x for x in items.values() if x["account"] == account and x["reference"] == ln["reference"]
                    and x in open_items]
        if ln["kind"] in ("fee", "interest"):
            if same_ref:
                cand = same_ref[0]
                offered.add(cand["id"])
                rows.append(measure(ln["id"], "BR-2", "candidate",
                                    f"{ln['id']}, {_way(amount)}, {ln['reference']}: the ledger item with the identical "
                                    f"reference gives {_way(c(cand['amount']))}.", "the statement and the ledger",
                                    candidate=cand["id"]))
            else:
                rows.append(measure(ln["id"], "BR-3", "entry needed",
                                    f"{ln['id']}, a {ln['kind']} of {money_c(abs(amount))}, {ln['reference']}: no ledger entry "
                                    "holds its reference.", "the statement and the ledger", line_id=ln["id"],
                                    amount=amt(amount)))
            continue
        if same_ref:
            cand = same_ref[0]
            offered.add(cand["id"])
            gap = abs(c(cand["amount"]) - amount)
            days_apart = working_days_after(min(cand["date"], ln["date"]), max(cand["date"], ln["date"]))
            parts = []
            if gap:
                parts.append(f"{money_c(abs(c(cand['amount'])))} against {money_c(abs(amount))}, {money_c(gap)} apart")
            parts.append("same date" if days_apart == 0 else f"dated {long_date(cand['date'])}, "
                                                             f"{plural(days_apart, 'working day')} apart")
            rows.append(measure(ln["id"], "BR-2", "candidate",
                                f"{ln['id']}, {_way(amount)}, {ln['reference']}: the ledger item with the identical reference, "
                                f"{cand['kind']} {cand['reference']}" + (f" to {named(d, cand['party_id'])}" if cand['party_id'] else "")
                                + f", {'; '.join(parts)}. It is the only candidate; none is offered on amount, date or party.",
                                "the statement and the ledger", line_id=ln["id"], candidate=cand["id"],
                                amount_difference=amt(gap), working_days_apart=days_apart))
        elif amount > 0:
            rows.append(measure(ln["id"], "BR-4", "unknown receipt",
                                f"{ln['id']}, a receipt of {money_c(amount)}, {ln['reference']}: no ledger item holds the "
                                "reference, and none is offered on amount or party. Whose it is, is not said.",
                                "the statement and the ledger", line_id=ln["id"], amount=amt(amount)))
        else:
            rows.append(measure(ln["id"], "BR-3", "entry needed",
                                f"{ln['id']}, a payment of {money_c(abs(amount))}, {ln['reference']}: no ledger item holds the "
                                "reference.", "the statement and the ledger", line_id=ln["id"], amount=amt(amount)))
    statements = d.get("gl_statements", {})
    for it in open_items:
        if it["id"] in offered:
            continue
        last = last_day_to_clear(it)
        cl = clearing_line(d, it["id"])
        later = cl if cl and day < cl["date"] <= last and cl["date"] < today else None
        held_last = statements.get(statement_id(account, last))
        who = f" to {named(d, it['party_id'])}" if it.get("party_id") and amt(c(it["amount"])) < 0 else \
            (f" from {named(d, it['party_id'])}" if it.get("party_id") else "")
        base = (f"{it['kind'].capitalize()} {it['reference']}{who}, {_way(c(it['amount']))}, dated "
                f"{long_date(it['date'])}; last day {long_date(last)} ({plural(CLEAR_DAYS.get(it['kind'], 1), 'working day')} "
                f"after its date)")
        if last > day or later:
            text = base + (f"; cleared on {long_date(later['date'])} as {later['id']}." if later else
                           "; after the statement date.")
            rows.append(measure(it["reference"], "BR-5", "within days", text, "the ledger and the statements",
                                item_id=it["id"], last_day=last, cleared_by=later["id"] if later else None))
        elif it["kind"] == "transfer":
            rows.append(measure(it["reference"], "BR-6", "one side only",
                                base + f"; not on the statement of {long_date(last)}. One side only: a control point, no "
                                       "reason given.", "the ledger and the statements", item_id=it["id"], last_day=last))
        elif held_last is not None:
            past = working_days_after(last, day)
            rows.append(measure(it["reference"], "BR-5", "overdue",
                                base + f"; not on the statement of that day; {plural(past, 'working day')} past.",
                                "the ledger and the statements", item_id=it["id"], last_day=last, working_days_past=past))
        else:
            rows.append(measure(it["reference"], "BR-5", "overdue",
                                base + f"; no statement of {long_date(last)} is held; whether it cleared that day cannot be "
                                       "told.", "the ledger and the statements", item_id=it["id"], last_day=last))
    # transfers dated on the statement date: the other side
    for it in [x for x in items.values() if x["account"] == account and x["kind"] == "transfer" and x["date"] == day]:
        other = next((x for x in items.values() if x["journal_id"] == it["journal_id"] and x["account"] != account
                      and x["reference"] == it["reference"]), None)
        if other is None or other["account"] not in BANK_ACCOUNTS:
            continue
        last = last_day_to_clear(other)
        cl = clearing_line(d, other["id"])
        if cl and cl["date"] <= last:
            continue
        held = sorted(s["date"] for s in statements.values()
                      if s["account"] == other["account"] and it["date"] <= s["date"] <= last)
        mine_cl = clearing_line(d, it["id"])
        side_text = (f"matched on {account} on {long_date(mine_cl['date'])} as {mine_cl['id']}" if mine_cl else
                     f"not matched on {account}")
        if statements.get(statement_id(other["account"], last)):
            rows.append(measure(it["reference"], "BR-6", "one side only",
                                f"{it['reference']}, a transfer of {money_c(abs(c(it['amount'])))} to {other['account']}: "
                                f"{side_text}; its last day was {long_date(last)}; the statements of {other['account']} for "
                                + " and ".join(long_date(x) for x in held)
                                + f" hold no line for it. One side only: a control point, no reason given.",
                                "the statements of both accounts", journal_id=it["journal_id"],
                                other_account=other["account"], last_day=last))
        else:
            rows.append(measure(it["reference"], "BR-5", "within days",
                                f"{it['reference']}, a transfer of {money_c(abs(c(it['amount'])))} to {other['account']}: "
                                f"{side_text}; its last day on {other['account']} is {long_date(last)}, and no statement of "
                                "that day is held yet.", "the statements of both accounts", journal_id=it["journal_id"]))
    # matches a person made between amounts that differ
    for m in person_matches_up_to(d, account, day):
        ln = lines[m["line_ids"][0]]
        refs = ", ".join(items[x]["reference"] for x in m["item_ids"])
        rows.append(measure(ln["id"], "BR-8", "amounts differ",
                            f"{ln['id']}, {ln['reference']}, matched by {named(d, m['by'])} on {long_time(m['at'])} to the "
                            f"ledger item {refs}: bank {money(abs(m['bank_amount']))}, ledger {money(abs(m['ledger_amount']))}, "
                            f"{money(abs(m['difference']))} apart.", "the matches", match_id=m["id"],
                            bank_amount=abs(m["bank_amount"]), ledger_amount=abs(m["ledger_amount"])))
    printed = c(st["closing_balance_printed"])
    worked = c(worked_out_closing(d, st))
    ledger = c(st["ledger_balance_end_of_day"])
    un_lines = sum(c(signed(x)) for x in unmatched)
    un_items = sum(c(x["amount"]) for x in open_items)
    unexplained = printed - ledger - un_lines + un_items
    unexplained_worked = worked - ledger - un_lines + un_items
    if printed != worked:
        rows.append(measure("Closing balance", "BR-1", "disagree",
                            f"Printed {money_c(printed)}; worked out (opening plus lines) {money_c(worked)}; "
                            f"{money_c(abs(printed - worked))} apart. Each after its record; neither is chosen.",
                            "the statement", printed=amt(printed), worked_out=amt(worked)))
        rows.append(measure("Unexplained difference", "BR-8", "disagree",
                            f"By the printed closing {money_c(abs(unexplained))}, {_side(unexplained)}; by the worked-out "
                            f"closing {money_c(abs(unexplained_worked))}"
                            + (f", {_side(unexplained_worked)}" if unexplained_worked else "")
                            + ". Each after its record; neither is chosen.", "worked out",
                            by_the_printed_closing=amt(unexplained), by_the_worked_out_closing=amt(unexplained_worked)))
    else:
        counted = [x["id"] for x in unmatched if x["kind"] not in ("payment", "receipt", "fee", "interest", "transfer")]
        rows.append(measure("Unexplained difference", "BR-8", "zero" if unexplained == 0 else "unexplained",
                            f"{money_c(abs(unexplained))}" + (f", {_side(unexplained)}" if unexplained else "")
                            + (f", with {', '.join(counted)} counted as unmatched" if counted else "")
                            + (": reconciled." if unexplained == 0 else ": not reconciled."), "worked out",
                            unexplained=amt(unexplained), side=_side(unexplained)))
    marks = [r["standing"] for r in rows]
    if "rules silent" in marks:
        proposal = SILENT
    elif "disagree" in marks:
        proposal = DISAGREE
    elif "one side only" in marks:
        proposal = CONTROL
    elif "unexplained" in marks:
        proposal = TO_FIND
    elif any(m in marks for m in ("candidate", "entry needed", "unknown receipt", "overdue", "amounts differ")):
        proposal = TO_CLEAR
    else:
        proposal = RECONCILED
    matched_here = [x["id"] for x in own if matches_of_line(d, x["id"])]
    return {"statement": st, "lines": own, "unmatched_lines": unmatched, "open_items": open_items, "rows": rows,
            "proposal": proposal, "printed": amt(printed), "worked_out": amt(worked), "ledger": amt(ledger),
            "unexplained": amt(unexplained), "unexplained_by_the_worked_out_closing": amt(unexplained_worked),
            "matched_line_ids": matched_here,
            "matched_count": len(matched_here) + st.get("other_lines_matched", {}).get("count", 0)}


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    acct_p = Path(..., description="The bank account's number in the chart, for example 1010.")

    def account_or_404(account_id: str) -> dict:
        a = str(account_id or "").strip()
        x = d().get("gl_bank_accounts", {}).get(a)
        if x is None:
            raise HTTPException(404, f"The chart holds no bank account {a}. Nothing else was looked up and nothing was saved.")
        return x

    def statement_or_404(acct: dict, value) -> tuple[dict, str, str]:
        if str(value or "").strip().lower() in ("", "today", "-"):
            # A clock run sends no date: it reads the latest statement held before the company date (the day before's).
            prefix = f"ST-{acct['id']}-"
            today_iso = st.settings.company_today.isoformat()
            held = sorted(k[len(prefix):] for k in d().get("gl_statements", {}) if k.startswith(prefix) and k[len(prefix):] < today_iso)
            if held:
                day = held[-1]
                read = (f"Read the latest statement held before the company date, {long_date(day)}, from "
                        f"{str(value or '').strip() or 'an empty value'!r}.")
                return d()["gl_statements"][statement_id(acct["id"], day)], day, read
        day, read = read_date(value, st.settings.company_today)
        s = d().get("gl_statements", {}).get(statement_id(acct["id"], day))
        if s is None:
            raise HTTPException(404, f"No statement is held for account {acct['id']} on {long_date(day)}. {read} Nothing "
                                     "else was looked up and nothing was saved.")
        return s, day, read

    def acct_view(acct: dict) -> dict:
        return {"id": acct["id"], "name": acct["name"], "entity_id": acct["entity_id"], "entity": named(d(), acct["entity_id"]),
                "bank": acct["bank"], "account_ending": ending(acct["account_number"])}

    @reg(app, "get", "/bank-accounts", "list_bank_accounts", "List the five bank accounts",
         "List the company's five bank accounts as the chart holds them: the account number in the chart (1010, 1015, 1030, "
         "1035, 1040), its name, its entity, its bank and account_ending, the last four digits only, with the date of the "
         "latest statement held for it. The clock run of Bank Reconciliation Exceptions starts one run for each. It reads "
         "only.")
    def list_bank_accounts():
        items = []
        for acct in d().get("gl_bank_accounts", {}).values():
            dates = sorted(s["date"] for s in d().get("gl_statements", {}).values() if s["account"] == acct["id"])
            items.append({**acct_view(acct), "latest_statement_date": dates[-1] if dates else None,
                          "latest_statement_written_out": long_date(dates[-1]) if dates else None})
        return {"count": len(items), "items": items,
                "sentence": f"{plural(len(items), 'bank account')} held. No statement is held for a day that is not a "
                            "working day, nor for the company date."}

    @reg(app, "get", "/bank-accounts/{account_id}/statements", "list_bank_statements", "List the statements held for an account",
         "List the statements held for one bank account, oldest first: each statement's id, date written out, opening "
         "balance, the lines named on it, the count and net amount of the other lines the system matched, and the printed "
         "closing balance. Only the last four digits of the account are given. An account the chart does not hold answers "
         "404 with its number written out. It reads only.")
    def list_bank_statements(account_id: str = acct_p):
        acct = account_or_404(account_id)
        items = sorted((s for s in d().get("gl_statements", {}).values() if s["account"] == acct["id"]),
                       key=lambda s: s["date"])
        return {"count": len(items), "account": acct_view(acct),
                "items": [{**{k: v for k, v in s.items() if k not in ("ledger_balance_end_of_day", "review_drafts")},
                           "date_written_out": long_date(s["date"])} for s in items],
                "sentence": f"{plural(len(items), 'statement')} held for {acct['id']}."}

    @reg(app, "get", "/bank-accounts/{account_id}/reconciliation", "get_bank_reconciliation",
         "Get the reconciliation of one bank account on one statement date with every bank rule worked out",
         "Read one bank account on one statement date whole, in one call: the account (entity, bank, account_ending only); "
         "the statement with its opening balance at the start of the day, each line (id, value date, in or out, amount, the "
         "bank's reference and text, kind) and the printed closing balance; the ledger account's balance at the end of the "
         "day; every ledger item on the account dated on or before the date and not yet matched, with its kind (cheque, "
         "payment file, direct debit, receipt, transfer) and reference; every match a person made that holds a difference; "
         "and the statements held after the date. Then under added_by_the_company: rule_measures, one row for each unmatched "
         "bank line in statement order (the ledger item with an identical reference is the only candidate offered, with the "
         "amount and date differences; a fee no entry holds is an entry needed; a receipt no item holds is an unknown "
         "receipt, and nothing is offered on amount or party; a returned payment or any other kind: the rules hold nothing), "
         "then each unmatched ledger item by date (its last day: a cheque 5 working days after issue, anything else 1, the "
         "last day counted; within days when its last day is after the statement date or a later statement shows it "
         "clearing, overdue with the working days past when the statement of its last day is held and shows no line), then "
         "each transfer of the day whose other side shows no line by its last day (one side only), then each match by a "
         "person between amounts that differ, then the closing balance where the printed and worked-out figures differ, and "
         "last the unexplained difference (closing less ledger less unmatched lines plus unmatched items), with its side, "
         "zero only at exactly USD 0.00. Working days leave out Saturdays, Sundays and the holidays of Meridia. Then "
         "matched_count (lines the system matched, which take no row) and proposal_the_rules_give. The date is 2026-11-27 or "
         "27 Nov 2026; empty, today or a hyphen is the latest statement held before the company date, and the answer names the date read. A date with no "
         "statement answers 404 with the sentence that none is held; an account not held answers 404. It changes nothing.")
    def get_bank_reconciliation(account_id: str = acct_p,
                                statement_date: str | None = Query(None, description="The statement date, 2026-11-27 or 27 Nov 2026. Empty, today or a hyphen is the latest statement held before the company date.")):
        acct = account_or_404(account_id)
        s, day, read = statement_or_404(acct, statement_date)
        r = reconcile(d(), acct["id"], day, today())
        later = sorted(x["date"] for x in d().get("gl_statements", {}).values()
                       if x["account"] == acct["id"] and day < x["date"] < today())
        silent = [x["sentence"] for x in r["rows"] if x["standing"] == "rules silent"]
        lines = d().get("gl_statement_lines", {})
        persons = [m for m in person_matches_up_to(d(), acct["id"], day)]
        return {
            "id": s["id"], "account": acct_view(acct), "statement_date": day, "statement_date_written_out": long_date(day),
            "date_read_sentence": read,
            "statement": {"opening_balance": s["opening_balance"], "lines": r["lines"],
                          "other_lines_matched": s["other_lines_matched"], "closing_balance_printed": s["closing_balance_printed"],
                          "received_at_written_out": long_time(s["received_at"])},
            "ledger_balance_end_of_day": s["ledger_balance_end_of_day"],
            "ledger_items_not_matched": r["open_items"],
            "matches_by_a_person_with_a_difference": persons,
            "statements_held_after_the_date": [long_date(x) for x in later],
            "drafts_on_file": {"bank_reconciliation_reviews": len(s.get("review_drafts", []))},
            "added_by_the_company": {
                "closing_balance_worked_out": r["worked_out"],
                "closing_difference_printed_less_worked_out": amt(c(r["printed"]) - c(r["worked_out"])),
                "unexplained_difference": r["unexplained"],
                "unexplained_side": _side(c(r["unexplained"])),
                "unexplained_by_the_worked_out_closing": r["unexplained_by_the_worked_out_closing"],
                "matched_count": r["matched_count"], "lines_matched_by_the_system": r["matched_line_ids"],
                "rule_measures": r["rows"],
                "rules_silent_sentence": " ".join(silent) if silent else "The bank rules cover every line of this statement.",
                "proposal_the_rules_give": r["proposal"],
                "note": "No item is offered on amount, date or party alone. A difference is explained by items, never "
                        "forced. The system matches nothing, enters nothing and says whose a receipt is to no one. The "
                        "treasury accountant decides. Only the last four digits of an account are given.",
            }}

    @reg(app, "get", "/bank-accounts/{account_id}/reviews", "list_bank_reconciliation_reviews",
         "List the bank reconciliation reviews saved on an account",
         "Read every bank reconciliation review saved on one bank account, oldest first, each with its statement date, "
         "version number, who wrote it and when, its rows, its proposal and its summary. A saved review changes nothing. "
         "With none saved the list is empty and a sentence says so. An account the chart does not hold answers 404.")
    def list_bank_reconciliation_reviews(account_id: str = acct_p):
        acct = account_or_404(account_id)
        items = [v for s in sorted(d().get("gl_statements", {}).values(), key=lambda s: s["date"])
                 if s["account"] == acct["id"] for v in s.get("review_drafts", [])]
        return {"count": len(items), "items": items, "account_id": acct["id"],
                "sentence": f"{plural(len(items), 'review')} saved on {acct['id']}." if items else
                f"No review is saved on {acct['id']}."}

    @reg(app, "post", "/bank-accounts/{account_id}/reviews", "save_bank_reconciliation_review",
         "Save a bank reconciliation review for the treasury accountant (draft)",
         "Save the review of one bank account on one statement date: the statement date (empty, today or a hyphen is the "
         "latest statement held before the company date), the rows (item, what the records show with each amount as a payment of or a receipt of, the rule, "
         "and a mark: candidate, entry needed, unknown receipt, within days, overdue, one side only, amounts differ, zero, "
         "unexplained, disagree, rules silent), the proposal (for the treasury accountant, reconciled; items to clear; an "
         "unexplained difference to find; a control point first; the records disagree; the rules do not cover it, each "
         "after 'for the treasury accountant, ') and an optional summary. This is a draft, kept on that day's statement with "
         "who wrote it, a time and a version number, earlier versions kept. It matches nothing, enters nothing and posts "
         "nothing. Refused with 422, and nothing saved, when a mark or the proposal is not one of the words above, no row is "
         "sent, two rows bear the same name, or a needed text is blank; 404 when the account or the statement is not held.")
    def save_bank_reconciliation_review(body: ReconReview, account_id: str = acct_p):
        acct = account_or_404(account_id)
        s, day, read = statement_or_404(acct, body.statement_date)
        v = st.add_draft(s, "review_drafts", {"account_id": acct["id"], "statement_date": day,
                                              "rows": [r.model_dump() for r in body.rows], "proposal": body.proposal,
                                              "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "account_id": acct["id"], "statement_date": day, "draft": v,
                "message": f"Review version {v['version']} is saved on {acct['id']} for {long_date(day)}. Nothing was "
                           "matched or entered."}
