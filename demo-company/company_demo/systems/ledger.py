"""Ledger: the chart of accounts, the three lock dates and the manual journals with the ledger rules GL-1 to GL-9 (Journal
Entry Review). The other parts register on the same app: the bank accounts and their reconciliation (ledger_bank), the
intercompany balances (ledger_intercompany), the close checklist (ledger_close), the finance policy (ledger_policy),
the month-end accrual worksheets (ledger_accruals), the capital invoices (ledger_assets) and the cash
forecast inputs (ledger_cash).

For a journal the system works out the total debits and credits and their difference; whether the preparer (for a journal
the schedule makes, the employee who set the schedule up) is the approver; the approver's AL-9 limit on the date approved
against the total debits; the three lock dates against the posting date; each line on an account marked automatic only;
the supporting document's amount against the total; for a reversal, whether the journal named is held, posted and its
lines swapped; each round amount; and whether a person entered it on a working day between 07:00 and 19:00. The review is
saved as a draft. Nothing here posts, corrects or approves a journal.
"""

from __future__ import annotations

from datetime import date
from typing import Annotated, Literal

from fastapi import Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, make_subapp, not_found, reg
from ..seed_common import is_working_day
from ..seed_ledger_journals import AUTOMATIC_ONLY, GL_RULES, TAX_ACCOUNTS
from ..seed_registry import approver_limit, covers, employee_of, named
from . import ledger_accruals, ledger_assets, ledger_bank, ledger_cash, ledger_close, ledger_intercompany, ledger_policy
from .ledger_shared import (Author, NeededText, amt, c, clean_proposal, found, join, long_date, long_time, looked_for, masked,
                            measure, money, money_c, once, plural, read_date)
from .payables_shared import received_only, standings_sentence

KEY = "ledger"
TITLE = "Ledger"
LINE = ("The chart of accounts, journals, bank statements and reconciliation, intercompany balances, the close checklist and "
        "the finance policy.")

DRAFTS = {"review_drafts": "journal_reviews"}
MARK = Literal["met", "error", "control point", "flag", "not flagged", "disagree", "rules silent", "does not apply"]
READY = "for the finance controller, ready to post"
BACK = "back to the preparer, corrections first"
CONTROL = "for the finance controller, a control point first"
FLAGS = "for the finance controller, flags to weigh"
DISAGREE = "for the finance controller, the records disagree"
SILENT = "for the finance controller, the rules do not cover it"
PROPOSAL = Literal["for the finance controller, ready to post", "back to the preparer, corrections first",
                   "for the finance controller, a control point first", "for the finance controller, flags to weigh",
                   "for the finance controller, the records disagree",
                   "for the finance controller, the rules do not cover it"]
JOURNALS = "manual journals"
DAY_START, DAY_END = "07:00", "19:00"


class ReviewRow(ForgivingModel):
    check: NeededText = Field(..., min_length=1, description=(
        "The check the row is about: balance, preparer and approver, approver's limit, period, restricted accounts, "
        "supporting document, reversal, round amounts, working hours. Never a hyphen."))
    what_the_records_show: NeededText = Field(..., min_length=1, description=(
        "What the records show, in one line, with the amounts, dates and times as the system gave them. Where nothing was "
        "found, say so in plain words."))
    rule: str = Field("-", description="The ledger rule, GL-1 to GL-9. A hyphen when there is none.")
    mark: MARK = Field(..., description="One of: met, error, control point, flag, not flagged, disagree, rules silent, does "
                                        "not apply.")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_proposal(value, MARK.__args__)


class JournalReview(ForgivingModel):
    rows: Annotated[list[ReviewRow], once("check")] = Field(..., min_length=1, description=(
        "One row for each check, in this order: balance, preparer and approver, approver's limit, period, restricted "
        "accounts, supporting document, reversal, round amounts, working hours."))
    proposal: PROPOSAL = Field(..., description=(
        "The first that applies: for the finance controller, the rules do not cover it; for the finance controller, the "
        "records disagree; for the finance controller, a control point first; back to the preparer, corrections first; for "
        "the finance controller, flags to weigh; for the finance controller, ready to post. Send the words without the word "
        "Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the finance controller. May be left empty.")
    drafted_by: Author = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The ledger of the simulated Tarnwell Group. It holds one chart of accounts for the three entities, the three lock "
        "dates, the currency rates of the Ostrenia mark, the manual journals with their lines, approvals and supporting "
        "documents and the ledger rules GL-1 to GL-9; the five bank accounts with their statements, statement lines, the "
        "ledger items on each account and the matches, and the bank rules BR-1 to BR-9; the intercompany balances of each "
        "pair of entities at each month end and the intercompany rules IR-1 to IR-7; the close checklist of each month, "
        "tasks CL-1 to CL-20, with the close rules CK-1 to CK-8; and the finance policy, sections FP-1 to FP-40. For each "
        "case one read works out every rule. The four reviews are saved as drafts. Nothing here posts, matches, enters, "
        "settles, marks a task done or sets a lock date: a named member of staff decides. Only the last four digits of a "
        "bank account are given."))
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    je_p = Path(..., description="The journal's id, for example JE-8101.")

    def journal_or_404(journal_id: str) -> dict:
        x = d().get("gl_journals", {}).get(journal_id.strip().upper())
        if x is None:
            raise not_found("journal", journal_id.strip().upper(), "The ledger holds no journal with that id. Nothing else "
                                                                   "was looked up and nothing was saved.")
        return x

    def person(emp_id) -> dict | None:
        e = employee_of(d(), emp_id)
        if not e:
            return None
        return {"id": e["id"], "name": e["name"], "title": e["title"], "grade": e["grade"], "limits": e["limits"]}

    def preparer_of(j: dict):
        return j.get("schedule_set_up_by") if j.get("entered_by_the_schedule") else j.get("entered_by")

    def review_of(j: dict) -> dict:
        locks = d().get("gl_lock_dates", {})
        accounts = d().get("gl_accounts", {})
        debits = sum(c(x["debit"]) for x in j["lines"])
        credits = sum(c(x["credit"]) for x in j["lines"])
        diff = debits - credits
        rows = []
        # GL-1
        rows.append(measure("Balance", "GL-1", "met" if diff == 0 else "error",
                            f"Debits {money_c(debits)} and credits {money_c(credits)}, difference {money_c(abs(diff))}"
                            + ("." if diff == 0 else f", debits {'above' if diff > 0 else 'below'} credits."),
                            "the journal's lines", total_debits=amt(debits), total_credits=amt(credits),
                            difference=amt(diff)))
        # GL-2
        prep, appr = preparer_of(j), j.get("approved_by")
        same = bool(prep) and prep == appr
        if j.get("entered_by_the_schedule"):
            entered = (f"Entered by the system's schedule on {long_time(j['entered_at'])}; the schedule was set up by "
                       f"{named(d(), prep)}, the preparer.")
        else:
            entered = f"Entered by {named(d(), prep)} on {long_time(j['entered_at'])}."
        rows.append(measure("Preparer and approver", "GL-2", "control point" if same else "met",
                            f"{entered} Approved by {named(d(), appr)} on {long_time(j['approved_at'])}: "
                            + ("the same person." if same else "not the same person."),
                            "the journal", preparer=prep, approver=appr, same_person=same))
        # GL-3 and GL-9
        lim = approver_limit(d(), appr, JOURNALS, j["approved_at"][:10])
        dl = j.get("delegation")
        over = debits - c(lim["up_to"]) if lim.get("limit_id") and not lim.get("no_upper_limit") else 0
        if dl:
            approved_day = j["approved_at"][:10]
            inside = dl["from"] <= approved_day <= dl["to"]
            own = (f"{named(d(), appr)}'s own AL-9 limit is {money(lim['up_to'])}, {money_c(max(over, 0))} below the "
                   f"journal's {money_c(debits)}." if lim.get("limit_id") else f"{named(d(), appr)} holds no AL-9 of their own.")
            rows.append(measure("Approver's limit", "GL-9", "rules silent",
                                f"{own} The approval was recorded under {dl['reference']}, signed by {named(d(), dl['signed_by'])} "
                                f"on {long_date(dl['signed_on'])}: \"{dl['text']}\", {money(dl['up_to'])}; the day approved, "
                                f"{long_date(approved_day)}, is {'inside' if inside else 'outside'} its dates. The approval "
                                "matrix holds no delegation and no acting role: the rules hold nothing on an approval under "
                                "a delegation.", "the approval matrix and the delegation",
                                own_limit=lim.get("up_to"), delegation_figure=dl["up_to"], amount_over_own_limit=amt(max(over, 0)),
                                approved_inside_the_delegation_dates=inside))
        elif not lim.get("limit_id"):
            rows.append(measure("Approver's limit", "GL-3", "control point",
                                f"{named(d(), appr)} holds no AL-9 for manual journals on {long_date(j['approved_at'])}; the "
                                f"journal's total debits are {money_c(debits)}.", "the approval matrix", own_limit=None))
        elif covers(lim, amt(debits)):
            amount = "no upper limit" if lim["no_upper_limit"] else money(lim["up_to"])
            equal = not lim["no_upper_limit"] and over == 0
            rows.append(measure("Approver's limit", "GL-3", "met",
                                f"Total debits {money_c(debits)} against {named(d(), appr)}'s AL-9 limit of {amount} on "
                                f"{long_date(j['approved_at'])}" + (", equal to the limit: within." if equal else ": within."),
                                "the approval matrix", own_limit=lim["up_to"], amount_over=0.0))
        else:
            rows.append(measure("Approver's limit", "GL-3", "control point",
                                f"Total debits {money_c(debits)} against {named(d(), appr)}'s AL-9 limit of "
                                f"{money(lim['up_to'])} on {long_date(j['approved_at'])}: over by {money_c(over)}.",
                                "the approval matrix", own_limit=lim["up_to"], amount_over=amt(over)))
        # GL-4
        post = j["posting_date"]
        month, year, tax = (locks.get(k, {}) for k in ("month", "year", "tax"))
        on_tax = any(x["account"] in TAX_ACCOUNTS for x in j["lines"])
        hits = []
        for lock, applies in ((month, True), (year, True), (tax, on_tax)):
            if lock and applies and post <= lock["date"]:
                hits.append(lock)
        posted_before = [h for h in hits if j.get("state") == "posted" and j["approved_at"] < (h.get("set_at") or "")]
        if hits and len(posted_before) == len(hits):
            rows.append(measure("Period", "GL-4", "met",
                                f"Posting date {long_date(post)}; the journal was posted on {long_time(j['approved_at'])}, "
                                f"before the {hits[0]['name']} {long_date(hits[0]['date'])} was set on "
                                f"{long_time(hits[0]['set_at'])}.", "the lock dates", locked=False))
        elif hits:
            h = hits[0]
            on = post == h["date"]
            rows.append(measure("Period", "GL-4", "error",
                                f"Posting date {long_date(post)}, {'on' if on else 'before'} the {h['name']} "
                                f"{long_date(h['date'])}" + (", which includes its own date" if on else "") + ": locked.",
                                "the lock dates", locked=True, lock=h["id"]))
        else:
            rows.append(measure("Period", "GL-4", "met",
                                f"Posting date {long_date(post)}, after the month lock date {long_date(month.get('date', post))} "
                                f"and the year lock date {long_date(year.get('date', post))}"
                                + (f", and after the tax lock date {long_date(tax['date'])}." if on_tax and tax else
                                   "; no line on a tax account.") + " Open.", "the lock dates", locked=False))
        # GL-5
        restricted = [x for x in j["lines"] if x["account"] in AUTOMATIC_ONLY]
        if restricted:
            rows.append(measure("Restricted accounts", "GL-5", "control point",
                                "; ".join(f"Line {x['line']} on {x['account']} {accounts.get(x['account'], {}).get('name', '')}"
                                          f", automatic only, owned by the "
                                          f"{accounts.get(x['account'], {}).get('owner_system')} system" for x in restricted)
                                + ". The amount moves through the system that owns the account.", "the chart of accounts",
                                lines=[x["line"] for x in restricted]))
        else:
            rows.append(measure("Restricted accounts", "GL-5", "met",
                                "No line on an account marked automatic only (1100, 2000, 2150, 2300).", "the chart of accounts"))
        # GL-6
        docs = j.get("documents", [])
        if not docs:
            rows.append(measure("Supporting document", "GL-6", "error", "No supporting document is attached.", "the journal"))
        else:
            other = [x for x in docs if c(x["amount"]) != debits]
            if other:
                x = other[0]
                rows.append(measure("Supporting document", "GL-6", "disagree",
                                    f"The journal posts {money_c(debits)}; {x['reference']} ({x['kind']}) gives "
                                    f"{money(x['amount'])}; {money_c(abs(c(x['amount']) - debits))} apart. Each after its "
                                    "record; neither is chosen.", "the documents",
                                    difference=amt(c(x["amount"]) - debits)))
            else:
                rows.append(measure("Supporting document", "GL-6", "met",
                                    "; ".join(f"{x['reference']} ({x['kind']}) gives {money(x['amount'])}" for x in docs)
                                    + ", the journal's total.", "the documents"))
        # GL-7
        if j.get("type") != "reversal":
            rows.append(measure("Reversal", "GL-7", "does not apply", f"The journal is {_a(j.get('type'))} journal, not a reversal.",
                                "the journal"))
        elif not j.get("reverses"):
            rows.append(measure("Reversal", "GL-7", "error",
                                "The journal is a reversal and names no journal it reverses. The system offers no journal on "
                                "its amount.", "the journal"))
        else:
            orig = d().get("gl_journals", {}).get(j["reverses"])
            if orig is None:
                rows.append(measure("Reversal", "GL-7", "error",
                                    f"The journal names {j['reverses']}, which the ledger does not hold.", "the journal"))
            else:
                mine = sorted((x["account"], c(x["debit"]), c(x["credit"]), x.get("cost_centre_id")) for x in j["lines"])
                theirs = sorted((x["account"], c(x["credit"]), c(x["debit"]), x.get("cost_centre_id")) for x in orig["lines"])
                posted = orig.get("state") == "posted"
                ok = posted and mine == theirs
                rows.append(measure("Reversal", "GL-7", "met" if ok else "error",
                                    f"{orig['id']} is held, {'posted' if posted else 'not posted'}, dated "
                                    f"{long_date(orig['posting_date'])}; its lines "
                                    + ("are this journal's with debit and credit swapped." if mine == theirs else
                                       "are not this journal's with debit and credit swapped."),
                                    "the journal named", reverses=orig["id"], swapped=mine == theirs, posted=posted))
        # GL-8 round amounts
        round_lines = [x for x in j["lines"] if (c(x["debit"]) or c(x["credit"])) >= 100000
                       and (c(x["debit"]) or c(x["credit"])) % 100000 == 0]
        if round_lines:
            rows.append(measure("Round amounts", "GL-8", "flag",
                                "; ".join(f"Line {x['line']}, {money(x['debit'] or x['credit'])}" for x in round_lines)
                                + ": a whole multiple of USD 1,000.00. No score.", "the journal's lines",
                                lines=[x["line"] for x in round_lines]))
        else:
            rows.append(measure("Round amounts", "GL-8", "not flagged",
                                "No line of USD 1,000.00 or more is a whole multiple of USD 1,000.00.", "the journal's lines"))
        # GL-8 working hours
        when = j["entered_at"]
        working = is_working_day(date.fromisoformat(when[:10]))
        within = DAY_START <= when[11:16] <= DAY_END
        if j.get("entered_by_the_schedule"):
            rows.append(measure("Working hours", "GL-8", "not flagged",
                                f"Made by the system's schedule on {long_time(when)}, not by a person"
                                + ("" if working else f"; {long_date(when)} is not a working day")
                                + ": a journal the schedule makes is not flagged for its time.", "the journal",
                                by_the_schedule=True, working_day=working))
        elif working and within:
            rows.append(measure("Working hours", "GL-8", "not flagged",
                                f"Entered by {named(d(), j['entered_by'])} on {long_time(when)}, a working day, between "
                                "07:00 and 19:00.", "the journal", working_day=True))
        else:
            why = f"{long_date(when)} is not a working day" if not working else \
                f"{when[11:16]} is {'before 07:00' if when[11:16] < DAY_START else 'after 19:00'}"
            rows.append(measure("Working hours", "GL-8", "flag",
                                f"Entered by {named(d(), j['entered_by'])} on {long_time(when)}; {why}. No score.",
                                "the journal", working_day=working))
        marks = [r["standing"] for r in rows]
        if "rules silent" in marks:
            proposal = SILENT
        elif "disagree" in marks:
            proposal = DISAGREE
        elif "control point" in marks:
            proposal = CONTROL
        elif "error" in marks:
            proposal = BACK
        elif "flag" in marks:
            proposal = FLAGS
        else:
            proposal = READY
        silent = [r["sentence"] for r in rows if r["standing"] == "rules silent"]
        return {**received_only(j, DRAFTS), "added_by_the_company": {
            "entity": named(d(), j["entity_id"]),
            "preparer": person(prep), "approver": person(appr),
            "entered_by_the_schedule": bool(j.get("entered_by_the_schedule")),
            "entered_at_written_out": long_time(j["entered_at"]), "approved_at_written_out": long_time(j["approved_at"]),
            "posting_date_written_out": long_date(j["posting_date"]),
            "total_debits": amt(debits), "total_credits": amt(credits), "difference": amt(diff),
            "preparer_is_the_approver": same,
            "approver_limit_on_the_date_approved": lim,
            "lock_dates": [{**lk, "date_written_out": long_date(lk["date"])} for lk in locks.values()],
            "lines": [{**x, "account_name": accounts.get(x["account"], {}).get("name"),
                       "automatic_only": x["account"] in AUTOMATIC_ONLY} for x in j["lines"]],
            "rule_measures": rows,
            "standings_sentence": standings_sentence(rows),
            "rules_silent_sentence": " ".join(silent) if silent else "The ledger rules cover this journal.",
            "proposal_the_rules_give": proposal,
            "note": "The flags are records to weigh, with no score; they say nothing about who made the journal or why. A "
                    "leading-digit test needs many journals and is never run on one. The system posts nothing and offers "
                    "no journal on its amount. The finance controller decides.",
        }}

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/accounts", "list_accounts", "List the chart of accounts",
         "List the one chart of accounts of the three entities: for each account its number (id), name, kind (bank, "
         "automatic only, intercompany, balance sheet, income, expense), automatic_only (true where only another system "
         "posts to it: 1100 receivables, 2000 payables, 2150 tax, 2300 payroll), owner_system, tax_account, and for a bank "
         "account its entity, bank and account_ending, the last four digits only. It reads only.")
    def list_accounts():
        items = [masked(x) for x in d().get("gl_accounts", {}).values()]
        return {"count": len(items), "items": items,
                "sentence": f"The chart holds {plural(len(items), 'account')}. Account 1099 is not held."}

    @reg(app, "get", "/lock-dates", "get_lock_dates", "Get the three lock dates",
         "Read the three lock dates: the month lock date (set by close task CL-20 when a month closes), the year lock date "
         "(set after the year's audit) and the tax lock date (moved when a tax return is filed), each with its date written "
         "out, who set it and when. Each lock date includes its own date: a journal dated on a lock date is in a locked "
         "period; one dated the day after is open. The tax lock date applies only to a line on a tax account (2150). It "
         "reads only.")
    def get_lock_dates():
        locks = d().get("gl_lock_dates", {})
        return {"count": len(locks), "items": [{**x, "date_written_out": long_date(x["date"]),
                                                "set_at_written_out": long_time(x["set_at"])} for x in locks.values()],
                "sentence": "; ".join(f"The {x['name']} is {long_date(x['date'])}" for x in locks.values()) + "."}

    @reg(app, "get", "/journals", "list_journals", "List or find journals",
         "List the journals as held, each with its id, entity, type (adjustment, accrual, reclassification, reversal, "
         "recurring, transfer, settlement, charge, correction), description, posting date, who or what entered it, the "
         "approver, its state (submitted or posted) and its lines. Filters, all optional: an entity (ENT-1), a preparer (the "
         "employee who entered it, or who set up the schedule that made it), a state, and a posting date (2026-11-30 or 30 "
         "Nov 2026; today or a hyphen is the company date; leave it out for every date). A search that finds nothing answers "
         "200 with an empty list and a sentence. Saved reviews are not listed: drafts_on_file counts them. It reads only and "
         "offers no journal on its amount.")
    def list_journals(entity_id: str | None = Query(None, description="Only this entity's journals, for example ENT-2."),
                      preparer_id: str | None = Query(None, description="Only journals this employee prepared, for example EMP-3152."),
                      state: str | None = Query(None, description="submitted or posted."),
                      posting_date: str | None = Query(None, description="Only journals with this posting date. Today or a hyphen is the company date.")):
        day, read = read_date(posting_date, st.settings.company_today) if posting_date is not None else (None, None)
        items = [received_only(x, DRAFTS) for x in d().get("gl_journals", {}).values()
                 if (not entity_id or x.get("entity_id") == entity_id.strip().upper())
                 and (not preparer_id or preparer_of(x) == preparer_id.strip().upper())
                 and (not state or x.get("state") == state.strip().lower())
                 and (not day or x.get("posting_date") == day)]
        out = found(items, looked_for(entity=entity_id, preparer=preparer_id, state=state,
                                      posting_date=long_date(day) if day else None), "journal", "ledger")
        if read:
            out["date_read"], out["date_read_sentence"] = day, read
        return out

    @reg(app, "get", "/journals/{journal_id}", "get_journal", "Get one journal as held",
         "Read one journal as held: its id, entity, type, description, posting date, entered_by (an employee) or "
         "entered_by_the_schedule with schedule_set_up_by, entered_at, approved_by and approved_at, state, each line "
         "(account, debit, credit, cost centre, text, party), each supporting document with the amount it gives, the journal "
         "it says it reverses, any delegation document, and for an intercompany journal its pair, its link to the other "
         "side, its bank line and any amount in a foreign currency. Nothing is worked out here: the review read does that. "
         "Saved reviews are not part of this read: drafts_on_file only counts them. An id the ledger does not hold answers "
         "404 with the id written out.")
    def get_journal(journal_id: str = je_p):
        return received_only(journal_or_404(journal_id), DRAFTS)

    @reg(app, "get", "/journals/{journal_id}/review", "get_journal_review",
         "Get one journal with every ledger rule worked out",
         "Read one journal whole, in one call: the journal as held, then under added_by_the_company the entity; the preparer "
         "and the approver from the register with grade and limits (for a journal the schedule makes, the preparer is the "
         "employee who set the schedule up); total_debits, total_credits and the difference (debits less credits); whether "
         "the preparer is the approver; the approver's AL-9 limit on the date approved (an amount equal to the limit is "
         "within it); the three lock dates (each includes its own date; the tax lock date applies to a line on 2150 only; "
         "a posted journal posted before the lock date was set is not locked); each line with its account's name and whether "
         "the account is automatic only; and rule_measures, one row for each check in this order: balance (GL-1), preparer "
         "and approver (GL-2), approver's limit (GL-3, or GL-9 where a delegation is attached), period (GL-4), restricted "
         "accounts (GL-5), supporting document (GL-6), reversal (GL-7), round amounts (GL-8: a line of USD 1,000.00 or more "
         "that is a whole multiple of USD 1,000.00) and working hours (GL-8: a person on a working day between 07:00 and "
         "19:00, both within, is not flagged; the schedule is never flagged). Each row has a standing in the words of the "
         "marks (met, error, control point, flag, not flagged, disagree, rules silent, does not apply), a sentence and a "
         "source. Then proposal_the_rules_give. A reversal that names no journal is an error, and no journal is offered on "
         "its amount. It changes nothing. An id the ledger does not hold answers 404 with the id written out.")
    def get_journal_review(journal_id: str = je_p):
        return review_of(journal_or_404(journal_id))

    @reg(app, "get", "/journals/{journal_id}/reviews", "list_journal_reviews", "List the journal entry reviews saved on a journal",
         "Read every journal entry review saved on one journal, oldest first, each with its version number, who wrote it "
         "and when, its rows, its proposal and its summary. A saved review changes nothing. With none saved the list is "
         "empty and a sentence says so. An id the ledger does not hold answers 404 with the id written out.")
    def list_journal_reviews(journal_id: str = je_p):
        j = journal_or_404(journal_id)
        items = j.get("review_drafts", [])
        return {"count": len(items), "items": items, "journal_id": j["id"],
                "sentence": f"{plural(len(items), 'review')} saved on {j['id']}." if items else f"No review is saved on {j['id']}."}

    @reg(app, "post", "/journals/{journal_id}/reviews", "save_journal_review",
         "Save a journal entry review for the finance controller (draft)",
         "Save the review of one journal: one row for each check (balance, preparer and approver, approver's limit, period, "
         "restricted accounts, supporting document, reversal, round amounts, working hours), each with what the records "
         "show, the rule and a mark (met, error, control point, flag, not flagged, disagree, rules silent, does not apply), "
         "then the proposal (for the finance controller, ready to post; back to the preparer, corrections first; for the "
         "finance controller, a control point first; for the finance controller, flags to weigh; for the finance controller, "
         "the records disagree; for the finance controller, the rules do not cover it) and an optional summary. This is a "
         "draft: stored with who wrote it, a time and a version number, with earlier versions kept. It posts nothing, "
         "corrects nothing and changes no state. Refused with 422, and nothing saved, when a mark or the proposal is not one "
         "of the words above, no row is "
         "sent, two rows bear the same name, or a needed text is blank. An id the ledger does not hold answers 404 and nothing is saved.")
    def save_journal_review(body: JournalReview, journal_id: str = je_p):
        j = journal_or_404(journal_id)
        v = st.add_draft(j, "review_drafts", {"journal_id": j["id"], "rows": [r.model_dump() for r in body.rows],
                                              "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "journal_id": j["id"], "draft": v,
                "message": f"Review version {v['version']} is saved on {j['id']}. Nothing was posted or changed."}

    @reg(app, "get", "/ledger-rules", "list_ledger_rules", "List the ledger rules",
         "List the ledger rules GL-1 to GL-9 as held, each with its id and text. These are the rules the journal review "
         "works out. It reads only.")
    def list_ledger_rules():
        items = list(d().get("gl_ledger_rules", {}).values())
        return {"count": len(items), "items": items, "sentence": f"{plural(len(items), 'ledger rule')} held."}

    ledger_bank.register(app, ctx)
    ledger_intercompany.register(app, ctx)
    ledger_close.register(app, ctx)
    ledger_policy.register(app, ctx)
    ledger_accruals.register(app, ctx)
    ledger_assets.register(app, ctx)
    ledger_cash.register(app, ctx)
    return app


def _a(word) -> str:
    word = str(word or "journal")
    return ("an " if word[:1] in "aeiou" else "a ") + word


__all__ = ["build", "KEY", "TITLE", "LINE", "GL_RULES"]
