"""Ledger, part 3: the intercompany balances and the intercompany rules IR-1 to IR-7 (Intercompany Reconciliation),
registered on the ledger app.

For a month the system works out, for each pair of the three entities, the difference between the receivable one holds on
1200 and the payable the other holds on 2200, and the side that is higher; each item that explains it (a settlement in
transit, a charge booked in a different month by each side, a currency difference at the ledger's own rates) with its
amount; the amount left unexplained against the tolerance of USD 100.00; each journal on 1200 or 2200 with no link; where two
records give different facts about an item, the figures each way; and where the rules hold nothing, the figures with the
item set aside and counted. The reconciliation is saved as a draft. Nothing here posts or settles anything.
"""

from __future__ import annotations

from datetime import date
from typing import Annotated, Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, reg
from ..seed_common import add_working_days
from ..seed_ledger_intercompany import FIRST_MONTH_BACK, PAIRS, TOLERANCE, month_back
from ..seed_registry import named
from .ledger_shared import (Author, NeededText, amt, c, clean_proposal, long_date, long_time, measure, money, money_c,
                            month_label, once, plural, read_month)

MARK = Literal["agree", "explained", "within tolerance", "unexplained", "control point", "disagree", "rules silent"]
AGREE = "for the group reporting accountant, the balances agree"
EXPLAINED = "for the group reporting accountant, differences explained"
UNEXPLAINED = "for the group reporting accountant, an unexplained difference"
CONTROL = "for the group reporting accountant, a control point first"
DISAGREE = "for the group reporting accountant, the records disagree"
SILENT = "for the group reporting accountant, the rules do not cover it"
PROPOSAL = Literal["for the group reporting accountant, the balances agree",
                   "for the group reporting accountant, differences explained",
                   "for the group reporting accountant, an unexplained difference",
                   "for the group reporting accountant, a control point first",
                   "for the group reporting accountant, the records disagree",
                   "for the group reporting accountant, the rules do not cover it"]
IC_ACCOUNTS = ("1200", "2200")


class PairRow(ForgivingModel):
    pair: NeededText = Field(..., min_length=1, description=(
        "Both entities and the record id (ENT-1 and ENT-2, IC-2026-10-12), or for a control point row the journal. Never a "
        "hyphen."))
    balances_and_items: NeededText = Field(..., min_length=1, description=(
        "The balance each side holds, the difference with its side, and each item with its amount, as the system gave "
        "them. Where nothing was found, say so in plain words."))
    unexplained: str = Field("-", description="none; the amount with its side (USD 100.00, ENT-1's side higher); or "
                                              "cannot be told.")
    mark: MARK = Field(..., description="One of: agree, explained, within tolerance, unexplained, control point, disagree, "
                                        "rules silent.")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_proposal(value, MARK.__args__)


class IcReconciliation(ForgivingModel):
    month: str = Field("", description="The month, October 2026 or 2026-10. Empty, today or a hyphen is the last "
                                       "month ended.")
    rows: Annotated[list[PairRow], once("pair")] = Field(..., min_length=1, description="One row per pair, with a control point row of its own after "
                                                                 "its pair.")
    proposal: PROPOSAL = Field(..., description=(
        "The first that applies: for the group reporting accountant, the rules do not cover it; the records disagree; a "
        "control point first; an unexplained difference; differences explained; the balances agree (each after 'for the "
        "group reporting accountant, '). Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the group reporting accountant. May be left empty.")
    drafted_by: Author = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


def month_end(period: str) -> str:
    y, m = int(period[:4]), int(period[5:7]) + 1
    first = date(y + (m > 12), (m - 1) % 12 + 1, 1)
    return date.fromordinal(first.toordinal() - 1).isoformat()


def run_day(period: str) -> str:
    """The clock's run for a month: its third working day of the next month."""
    return add_working_days(month_end(period), 3)


def _rate(d: dict, day: str) -> float | None:
    r = d.get("gl_rates", {}).get(f"OSM-{day}")
    return r["usd_for_one"] if r else None


def _side_text(cents: int, recv: str, pay: str) -> str:
    return f"{recv}'s side higher" if cents > 0 else f"{pay}'s side higher"


def _amount_side(cents: int, recv: str, pay: str) -> str:
    return "none" if cents == 0 else f"{money_c(abs(cents))}, {_side_text(cents, recv, pay)}"


def reconcile_month(d: dict, period: str) -> dict:
    """Every pair of a month whose records are held: rows, control point rows, the proposal, and per pair the facts."""
    end = month_end(period)
    journals = d.get("gl_journals", {})
    lines = d.get("gl_statement_lines", {})
    pairs_out, rows = [], []
    for pair, (recv, pay) in PAIRS.items():
        bal = d.get("gl_intercompany", {}).get(f"IC-{period}-{pair}")
        if bal is None:
            continue
        diff = c(bal["receivable_balance_1200"]) - c(bal["payable_balance_2200"])
        mine = [j for j in journals.values() if j.get("pair") == pair]
        in_month = [j for j in mine if j["posting_date"][:7] == period
                    or (j.get("link") and journals.get(j["link"], {}).get("posting_date", "")[:7] == period)]
        items, silent, disagree, controls, seen = [], [], [], [], set()
        for j in sorted(in_month, key=lambda x: x["posting_date"]):
            if j["id"] in seen:
                continue
            seen.add(j["id"])
            other = journals.get(j.get("link") or "")
            if other:
                seen.add(other["id"])
            note = j.get("note") or {}
            if note.get("disputes_the_charge"):
                silent.append({"journal": j, "amount": c(j["lines"][0]["debit"]) or c(j["lines"][0]["credit"]),
                               "note": note})
                continue
            if not other:
                controls.append(j)
                continue
            r_side = j if j["entity_id"] == recv else other
            p_side = other if r_side is j else j
            if j["type"] == "settlement":
                payer, receiver = p_side, r_side
                bank = lines.get(payer.get("bank_line_id") or "")
                amount = c(payer["lines"][0]["debit"])
                by_journal = payer["posting_date"] <= end < receiver["posting_date"]
                by_bank = bool(bank) and bank["date"] <= end < receiver["posting_date"]
                if by_journal and by_bank:
                    items.append({"kind": "in transit", "rule": "IR-2", "effect": amount, "amount": amount,
                                  "text": f"in transit {money_c(amount)}: {payer['id']} of {payer['entity_id']} posted on "
                                          f"{long_date(payer['posting_date'])}, left its bank as {bank['id']} on "
                                          f"{long_date(bank['date'])}; {receiver['id']} of {receiver['entity_id']} posted on "
                                          f"{long_date(receiver['posting_date'])} (IR-2)"})
                elif by_journal != by_bank and receiver["posting_date"] > end:
                    disagree.append({"amount": amount, "payer": payer, "receiver": receiver, "bank": bank,
                                     "by_journal": by_journal})
            elif j["type"] == "charge":
                r_in, p_in = r_side["posting_date"] <= end, p_side["posting_date"] <= end
                fx = j.get("foreign_amount")
                if r_in != p_in:
                    amount = c(r_side["lines"][0]["debit"] if r_in else p_side["lines"][-1]["credit"])
                    first, second = (r_side, p_side) if r_in else (p_side, r_side)
                    items.append({"kind": "booked in a different month", "rule": "IR-3",
                                  "effect": amount if r_in else -amount, "amount": amount,
                                  "text": f"booked in a different month {money_c(amount)}: {first['id']} of "
                                          f"{first['entity_id']} on {long_date(first['posting_date'])}, {second['id']} of "
                                          f"{second['entity_id']} on {long_date(second['posting_date'])} (IR-3)"})
                elif r_in and p_in and fx:
                    r_rate, p_rate = _rate(d, r_side["posting_date"]), _rate(d, p_side["posting_date"])
                    if r_rate is not None and p_rate is not None and r_rate != p_rate:
                        r_usd, p_usd = c(fx["amount"] * r_rate), c(fx["amount"] * p_rate)
                        eff = r_usd - p_usd
                        items.append({"kind": "currency difference", "rule": "IR-4", "effect": eff, "amount": abs(eff),
                                      "text": f"currency difference {money_c(abs(eff))} ({fx['currency']} "
                                              f"{fx['amount']:,.2f} at {r_rate:.4f} on {long_date(r_side['posting_date'])} "
                                              f"is {money_c(r_usd)}; at {p_rate:.4f} on {long_date(p_side['posting_date'])} "
                                              f"is {money_c(p_usd)}) (IR-4)",
                                      "rates": {r_side["posting_date"]: r_rate, p_side["posting_date"]: p_rate}})
        explained = sum(x["effect"] for x in items)
        left = diff - explained
        head = (f"{recv} holds {money(bal['receivable_balance_1200'])} due from {pay}; {pay} holds "
                f"{money(bal['payable_balance_2200'])} due to {recv}; difference {money_c(abs(diff))}"
                + (f", {_side_text(diff, recv, pay)}" if diff else ""))
        facts = {"record_id": bal["id"], "difference": amt(abs(diff)), "side_higher": None if diff == 0 else
                 (recv if diff > 0 else pay), "items": items}
        if silent:
            s = silent[0]
            with_it = left
            set_aside = left - s["amount"]
            text = (f"{head}; rules silent: {pay} disputes the charge {s['journal']['id']} ({money_c(s['amount'])}) and has "
                    f"not booked it (note by {named(d, s['note']['recorded_by'])} on {long_date(s['note']['recorded_at'])}: "
                    f"\"{s['note']['text']}\"); the rules hold nothing on a disputed charge (IR-7); left "
                    f"{money_c(abs(set_aside))} with the charge set aside and {money_c(abs(with_it))} with it counted")
            mark, unexplained = "rules silent", "cannot be told"
            facts.update(left_with_the_charge_set_aside=amt(set_aside), left_with_the_charge_counted=amt(with_it))
        elif disagree:
            x = disagree[0]
            way_journal = left - x["amount"]
            text = (f"{head}; disagree (IR-7): by {x['payer']['id']}, paid on {long_date(x['payer']['posting_date'])}, in "
                    f"transit, unexplained {_amount_side(way_journal, recv, pay)}; by {x['bank']['id']}, the money left on "
                    f"{long_date(x['bank']['date'])}, after the month end, not in transit, unexplained "
                    f"{_amount_side(left, recv, pay)}; each after its record, neither chosen")
            mark, unexplained = "disagree", "cannot be told"
            facts.update(unexplained_by_the_journal=amt(way_journal), unexplained_by_the_bank_line=amt(left))
        else:
            parts = [head] + [x["text"] for x in items]
            over = abs(left) - c(TOLERANCE)
            if diff == 0:
                mark = "agree"
            elif left == 0:
                mark = "explained"
            elif over <= 0:
                mark = "within tolerance"
            else:
                mark = "unexplained"
            if left and not items and diff:
                parts.append("no item of IR-2 to IR-4")
            if left:
                parts.append(f"unexplained {_amount_side(left, recv, pay)}"
                             + (", exactly the tolerance, within tolerance (IR-5)" if over == 0 else
                                ", within the tolerance of USD 100.00 (IR-5)" if over < 0 else
                                f", {money_c(over)} over the tolerance (IR-5)"))
            text = "; ".join(parts)
            unexplained = _amount_side(left, recv, pay)
            facts.update(unexplained=amt(abs(left)), unexplained_side=None if left == 0 else (recv if left > 0 else pay),
                         within_tolerance=abs(left) <= c(TOLERANCE))
        rows.append(measure(f"{recv} and {pay}, {bal['id']}", "IR-1 to IR-7", mark, text, "the balances and the journals",
                            unexplained_cell=unexplained, **facts))
        for j in controls:
            amount = c(j["lines"][0]["debit"])
            acct = next((x["account"] for x in j["lines"] if x["account"] in IC_ACCOUNTS), "")
            rows.append(measure(f"{j['id']}, {j['entity_id']}", "IR-6", "control point",
                                f"{j['id']} of {j['entity_id']}, dated {long_date(j['posting_date'])}, on {acct}, "
                                f"{money_c(amount)}, \"{j['description']}\", with no link to its other side. It explains "
                                "nothing; no reason is given.", "the journals", journal_id=j["id"], amount=amt(amount)))
        pairs_out.append({"record": bal, "journals": in_month})
    marks = [r["standing"] for r in rows]
    if "rules silent" in marks:
        proposal = SILENT
    elif "disagree" in marks:
        proposal = DISAGREE
    elif "control point" in marks:
        proposal = CONTROL
    elif "unexplained" in marks:
        proposal = UNEXPLAINED
    elif "within tolerance" in marks or "explained" in marks:
        proposal = EXPLAINED
    else:
        proposal = AGREE
    return {"period": period, "rows": rows, "proposal": proposal, "pairs": pairs_out}


def held_periods(today: date) -> list[str]:
    return [month_back(today, k) for k in range(FIRST_MONTH_BACK, 0, -1)]


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def month_read(value) -> tuple[str, str]:
        """The month read and its sentence. A clock run sends no month: it reads the last month that has ended."""
        if str(value or "").strip().lower() not in ("", "today", "-"):
            return read_month(value, st.settings.company_today)
        period = month_back(st.settings.company_today, 1)
        return period, (f"Read the last month ended, {month_label(period)}, from "
                        f"{str(value or '').strip() or 'an empty value'!r}.")

    def month_or_answer(value) -> tuple[str, str, dict | None]:
        """The month read, its sentence, and the short answer for a month not ended (or None)."""
        period, read = month_read(value)
        first = month_back(st.settings.company_today, FIRST_MONTH_BACK)
        if period < first:
            raise HTTPException(404, f"The intercompany records start with {month_label(first)}. {read} Nothing was looked "
                                     "up and nothing was saved.")
        if month_end(period) >= st.settings.company_today.isoformat():
            rd = run_day(period)
            return period, read, {"month": period, "month_written_out": month_label(period), "date_read_sentence": read,
                                  "month_ended": False,
                                  "sentence": f"The intercompany balances for {month_label(period)} are reconciled once the "
                                              f"month has ended; the run is on {long_date(rd)}.",
                                  "rule_measures": [], "proposal_the_rules_give": None}
        return period, read, None

    @reg(app, "get", "/intercompany/reconciliation", "get_intercompany_reconciliation",
         "Get the intercompany reconciliation of one month with every pair worked out",
         "Read one month whole, in one call. For each pair of entities (ENT-1 and ENT-2, ENT-1 and ENT-3, ENT-2 and ENT-3), "
         "its record IC-<period>-<pair> with the balance each holds at the month end (the receivable side on 1200, the "
         "payable side on 2200), and each journal on 1200 or 2200 dated in the month or linked to one dated in it, with its "
         "entity, date, amount, any amount in a foreign currency, its link or none, its bank line and any note with who "
         "recorded it. Then under added_by_the_company: rule_measures, one row per pair with the difference (the larger "
         "less the smaller) and the side higher, each item (in transit IR-2; booked in a different month IR-3, one journal "
         "on or before the month end and the other after it; currency difference IR-4 at the ledger's rate on each side's "
         "posting date, the foreign amount times the difference in rates, to the cent), the amount left unexplained with "
         "its side (at most USD 100.00 is within the tolerance; exactly USD 100.00 is within it), the figures each way where "
         "two records disagree, and the figures with a disputed charge set aside and counted where the rules hold nothing; "
         "then a control point row for each journal on 1200 or 2200 with no link (IR-6). Each row has unexplained_cell "
         "(none, the amount with its side, or cannot be told) and a standing in the words of the marks (agree, explained, "
         "within tolerance, unexplained, control point, disagree, rules silent). Then proposal_the_rules_give. The month is "
         "October 2026 or 2026-10; empty, today or a hyphen is the last month ended, and the answer names the month read. A "
         "month not yet ended answers 200 with the sentence giving the clock's run day and no rows. A month before the "
         "records start answers 404. It changes nothing.")
    def get_intercompany_reconciliation(month: str | None = Query(None, description="The month, October 2026 or 2026-10. Empty, today or a hyphen is the last month ended.")):
        period, read, short = month_or_answer(month)
        if short:
            return short
        r = reconcile_month(d(), period)
        drafts = d().get("gl_intercompany", {}).get(f"IC-{period}-12", {}).get("reconciliation_drafts", [])
        silent = [x["sentence"] for x in r["rows"] if x["standing"] == "rules silent"]
        return {"id": f"IC-{period}", "month": period, "month_written_out": month_label(period), "date_read_sentence": read,
                "month_ended": True, "month_end": month_end(period), "month_end_written_out": long_date(month_end(period)),
                "pairs": [{"record": {k: v for k, v in p["record"].items() if k != "reconciliation_drafts"},
                           "journals": [{k: v for k, v in j.items() if k != "review_drafts"}
                                        for j in p["journals"]]} for p in r["pairs"]],
                "drafts_on_file": {"intercompany_reconciliations": len(drafts)},
                "added_by_the_company": {
                    "tolerance": TOLERANCE, "rule_measures": r["rows"],
                    "rules_silent_sentence": " ".join(silent) if silent else "The intercompany rules cover every pair.",
                    "proposal_the_rules_give": r["proposal"],
                    "note": "The system names the records only and says no entity made a mistake. It posts nothing and "
                            "settles nothing. The group reporting accountant decides."}}

    @reg(app, "get", "/intercompany/balances/{balance_id}", "get_intercompany_balance", "Get one intercompany balance record",
         "Read one intercompany balance record by its id, IC-<period>-<pair>, for example IC-2026-10-12 (ENT-1 and ENT-2), "
         "IC-2026-10-13 (ENT-1 and ENT-3) or IC-2026-10-23 (ENT-2 and ENT-3): the period, the receivable entity with its "
         "balance on 1200 and the payable entity with its balance on 2200 at the month end, and under added_by_the_company "
         "the difference and the side higher. An id the ledger does not hold answers 404 with the id written out. It reads "
         "only.")
    def get_intercompany_balance(balance_id: str = Path(..., description="The record's id, for example IC-2026-10-12.")):
        b = d().get("gl_intercompany", {}).get(balance_id.strip().upper())
        if b is None:
            raise HTTPException(404, f"No intercompany balance with id {balance_id.strip().upper()}. The intercompany records "
                                     f"start with {month_label(month_back(st.settings.company_today, FIRST_MONTH_BACK))}.")
        diff = c(b["receivable_balance_1200"]) - c(b["payable_balance_2200"])
        return {**{k: v for k, v in b.items() if k != "reconciliation_drafts"},
                "added_by_the_company": {"difference": amt(abs(diff)),
                                         "side_higher": None if diff == 0 else (b["receivable_entity"] if diff > 0 else
                                                                                 b["payable_entity"]),
                                         "month_end_written_out": long_date(month_end(b["period"]))}}

    @reg(app, "get", "/intercompany/reconciliations", "list_intercompany_reconciliations",
         "List the intercompany reconciliations saved for a month",
         "Read every intercompany reconciliation saved for one month, oldest first, each with its version number, who wrote "
         "it and when, its rows, its proposal and its summary. A saved reconciliation changes nothing. With none saved the "
         "list is empty and a sentence says so. The month is October 2026 or 2026-10; empty, today or a hyphen is the "
         "last month ended.")
    def list_intercompany_reconciliations(month: str | None = Query(None, description="The month, October 2026 or 2026-10. Empty, today or a hyphen is the last month ended.")):
        period, read = month_read(month)
        items = d().get("gl_intercompany", {}).get(f"IC-{period}-12", {}).get("reconciliation_drafts", [])
        return {"count": len(items), "items": items, "month": period, "date_read_sentence": read,
                "sentence": f"{plural(len(items), 'reconciliation')} saved for {month_label(period)}." if items else
                f"No reconciliation is saved for {month_label(period)}."}

    @reg(app, "post", "/intercompany/reconciliations", "save_intercompany_reconciliation",
         "Save an intercompany reconciliation for the group reporting accountant (draft)",
         "Save the reconciliation of one ended month: the month, one row per pair (both entities and the record id, the "
         "balances and items, the unexplained amount as none, the amount with its side, or cannot be told, and a mark: "
         "agree, explained, within tolerance, unexplained, control point, disagree, rules silent) with a control point row "
         "of its own where one applies, the proposal (for the group reporting accountant, the balances agree; differences "
         "explained; an unexplained difference; a control point first; the records disagree; the rules do not cover it) and "
         "an optional summary. This is a draft: stored with who wrote it, a time and a version number, earlier versions "
         "kept. It posts nothing and settles nothing. Refused with 422, and nothing saved, when a mark or the proposal is "
         "not one of the words above, no row is "
         "sent, two rows bear the same name, or a needed text is blank; refused with 409, and nothing saved, for a month not yet ended; 404 "
         "for a month before the records start.")
    def save_intercompany_reconciliation(body: IcReconciliation):
        period, read, short = month_or_answer(body.month)
        if short:
            raise HTTPException(409, short["sentence"] + " Nothing was saved.")
        anchor = d().get("gl_intercompany", {}).get(f"IC-{period}-12")
        if anchor is None:
            raise HTTPException(404, f"No intercompany balance is held for {month_label(period)}. Nothing was saved.")
        v = st.add_draft(anchor, "reconciliation_drafts", {"month": period, "rows": [r.model_dump() for r in body.rows],
                                                           "proposal": body.proposal, "summary": body.summary},
                         body.drafted_by)
        return {"applied": True, "kind": "draft", "month": period, "draft": v,
                "message": f"Reconciliation version {v['version']} is saved for {month_label(period)}. Nothing was posted."}
