"""Payables, part 4: payment runs with the run rules RN-1 to RN-7 (Payment Run Review), registered on the payables app.

For the run of a date the system works out, per invoice, the last discount date and whether the discount is taken or
missed; per payment, the amount after discount, the vendor's bank changes applied in the 30 days up to the run date and any
change request open on it, and the payment against the AL-7 limit; every vendor invoice number that appears twice in the run
or on an invoice paid in a run in the 90 days before; any open credit note from a vendor in the run, with the figures both
ways; and the run total against each cash record. The review is saved as a draft. Nothing here releases a run, removes a
payment or moves money.
"""

from __future__ import annotations

from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, reg
from ..seed_common import days_between
from ..seed_registry import named, vendor_of
from .payables_shared import (Author, NeededText, clean_proposal, join, long_date, long_time, measure, money, plural, r2,
                              read_date, received_only, standings_sentence)

DRAFTS = {"review_drafts": "payment_run_reviews"}
MARK = Literal["clear", "discount taken", "discount missed", "over the limit", "control point", "short", "disagree",
               "rules silent"]
READY = "for the finance controller, ready to release"
FINDINGS = "for the finance controller, findings to clear first"
CONTROL = "for the finance controller, a control point first"
DISAGREE = "for the finance controller, the records disagree"
SILENT = "for the finance controller, the rules do not cover it"
PROPOSAL = Literal["for the finance controller, ready to release", "for the finance controller, findings to clear first",
                   "for the finance controller, a control point first", "for the finance controller, the records disagree",
                   "for the finance controller, the rules do not cover it"]
PAYMENT_LIMIT = 250000.00
CHANGE_DAYS = 30
DUPLICATE_DAYS = 90


class RunRow(ForgivingModel):
    payment_or_check: NeededText = Field(..., min_length=1, description="The payment, named by the vendor, a control point, or the run "
                                                                 "total. Never a hyphen.")
    what_the_run_shows: NeededText = Field(..., min_length=1, description=(
        "What the run shows, in one line, with the dates and amounts as the system gave them. Where nothing was found, say so "
        "in plain words."))
    rule: str = Field("-", description="The run rule, RN-1 to RN-7. A hyphen when there is none.")
    mark: MARK = Field(..., description="One of: clear, discount taken, discount missed, over the limit, control point, short, "
                                        "disagree, rules silent.")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_proposal(value, MARK.__args__)


class RunReview(ForgivingModel):
    rows: list[RunRow] = Field(..., min_length=1, description="One row for each payment, one for each control point, and the "
                                                              "run total last.")
    proposal: PROPOSAL = Field(..., description=(
        "The first that applies: for the finance controller, the rules do not cover it; for the finance controller, the "
        "records disagree; for the finance controller, a control point first; for the finance controller, findings to clear "
        "first; for the finance controller, ready to release. Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the finance controller. May be left empty.")
    drafted_by: Author = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


def pct_of(gross: float, pct: float) -> float:
    return float((Decimal(str(gross)) * Decimal(str(pct)) / 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def plus_days(iso: str, n: int) -> str:
    return (date.fromisoformat(iso[:10]) + timedelta(days=n)).isoformat()


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    date_p = Path(..., description="The run date: 2026-12-01, 1 Dec 2026 or PR-2026-12-01; today or a hyphen is the company date.")

    def run_for(value) -> tuple[dict, str, str]:
        day, read = read_date(value, st.settings.company_today)
        run = d().get("ap_payment_runs", {}).get(f"PR-{day}")
        if run is None:
            raise HTTPException(404, f"No payment run is proposed for {long_date(day)}. Nothing else was looked up and nothing "
                                     "was saved.")
        return run, day, read

    def inv(iid) -> dict:
        return d().get("ap_invoices", {}).get(iid) or {}

    def review_of(run: dict) -> dict:
        rd = run["run_date"]
        rows, payments, findings = [], [], []
        total = 0.0
        credit_total = 0.0
        in_run = {i for p in run.get("payments", []) for i in p.get("invoice_ids", [])}
        for p in run.get("payments", []):
            vendor = vendor_of(d(), p["vendor_id"]) or {}
            vname = f"{vendor.get('name', p['vendor_id'])} ({p['vendor_id']})"
            invs, gross, disc_taken, missed, parts = [], 0.0, 0.0, 0.0, []
            for iid in p.get("invoice_ids", []):
                x = inv(iid)
                rec = {"id": iid, "vendor_invoice_number": x.get("vendor_invoice_number"), "invoice_date": x.get("invoice_date"),
                       "due_date": x.get("due_date"), "gross": x.get("gross", 0.0), "state": x.get("state")}
                text = (f"{iid}, invoice {x.get('vendor_invoice_number')} dated {long_date(x['invoice_date'])}, due "
                        f"{long_date(x['due_date'])}, gross {money(x.get('gross'))}")
                if vendor.get("discount_percent"):
                    last = plus_days(x["invoice_date"], vendor["discount_days"])
                    amount = pct_of(x["gross"], vendor["discount_percent"])
                    taken = rd <= last
                    rec.update(last_discount_date=last, discount_taken=taken, discount=amount if taken else 0.0,
                               discount_missed=0.0 if taken else amount)
                    if taken:
                        disc_taken += amount
                        on = ", the run date" if last == rd else ""
                        text += f"; last discount date {long_date(last)}{on}: discount taken, {money(amount)} (RN-2)"
                    else:
                        missed += amount
                        text += f"; last discount date {long_date(last)} passed: discount missed, {money(amount)} (RN-2)"
                gross += x.get("gross", 0.0)
                invs.append(rec)
                parts.append(text)
            amount = r2(gross - disc_taken)
            total = r2(total + amount)
            # credit notes from the vendor, open and not in the run
            credits = [c for c in d().get("ap_invoices", {}).values()
                       if c.get("vendor_id") == p["vendor_id"] and c.get("kind") == "credit note"
                       and c.get("state") != "paid" and c["id"] not in in_run]
            credit = r2(sum(c["gross"] for c in credits))
            credit_total = r2(credit_total + credit)
            # changes applied before the run, within 90 days, for the sentence (RN-3 names those within 30)
            changes = [{"request_id": r["id"], "applied_on": r["applied_on"], "days_before_the_run": days_between(r["applied_on"], rd)}
                       for r in d().get("ap_bank_change_requests", {}).values()
                       if r.get("vendor_id") == p["vendor_id"] and r.get("state") == "applied" and r.get("applied_on")
                       and r["applied_on"] <= rd and days_between(r["applied_on"], rd) <= DUPLICATE_DAYS]
            named_changes = [c for c in changes if c["days_before_the_run"] <= CHANGE_DAYS]
            open_requests = [r for r in d().get("ap_bank_change_requests", {}).values()
                             if r.get("vendor_id") == p["vendor_id"] and r.get("state") == "open"
                             and r.get("received_at", "")[:10] <= rd]
            text = f"{vname}, {vendor.get('terms', '')}: " + "; ".join(parts) + f". Pays {money(amount)}"
            over = r2(amount - PAYMENT_LIMIT)
            facts = {"invoices": invs, "amount": amount, "discount_taken": r2(disc_taken), "discount_missed": r2(missed)}
            if credits:
                standing = "rules silent"
                text += (f". The open credit note {join(c['id'] for c in credits)}, {money(abs(credit))}, is not in the run: "
                         f"the rules hold nothing on setting a credit note against a payment (RN-7). As proposed "
                         f"{money(amount)}; with the credit note set against it {money(r2(amount + credit))}")
                facts.update(credit_notes=[c["id"] for c in credits], amount_with_the_credit_note=r2(amount + credit))
            elif over > 0:
                standing = "over the limit"
                text += (f", over the AL-7 limit of {money(PAYMENT_LIMIT)} by {money(over)}: it needs the chief financial "
                         "officer (AL-6) as well (RN-4)")
                facts.update(amount_over_the_limit=over)
            elif missed:
                standing = "discount missed"
            elif disc_taken:
                standing = "discount taken"
            else:
                standing = "clear"
            if over == 0:
                text += f", exactly the AL-7 limit of {money(PAYMENT_LIMIT)}: within (RN-4)"
            later = [c for c in changes if c["days_before_the_run"] > CHANGE_DAYS]
            if later:
                text += "; " + "; ".join(f"{c['request_id']} applied {long_date(c['applied_on'])}, {c['days_before_the_run']} "
                                         f"days before the run: not named (RN-3)" for c in later)
            rows.append(measure(vname, "RN-1; RN-2; RN-4" if standing not in ("rules silent",) else "RN-7", standing, text + ".",
                                "the run and the vendor invoices", vendor_id=p["vendor_id"], **facts))
            payments.append({"vendor_id": p["vendor_id"], "vendor": vname, "terms": vendor.get("terms"), "invoices": invs,
                             "amount_after_discount": amount, "amount_over_the_al7_limit": max(0.0, over),
                             "bank_changes_in_the_30_days": named_changes,
                             "change_requests_open": [r["id"] for r in open_requests],
                             "open_credit_notes": [c["id"] for c in credits], "open_credit_notes_amount": credit})
            for c in named_changes:
                rows.append(measure(f"{vname}, bank change {c['request_id']}", "RN-3", "control point",
                                    f"{c['request_id']} applied a bank detail change for {vname} on {long_date(c['applied_on'])}, "
                                    f"{c['days_before_the_run']} days before the run (RN-3).", "the bank change requests",
                                    **c))
            for r in open_requests:
                rows.append(measure(f"{vname}, open request {r['id']}", "RN-3", "control point",
                                    f"{r['id']}, a bank change request for {vname} submitted {long_date(r['received_at'])}, is "
                                    "open and not yet decided (RN-3).", "the bank change requests", request_id=r["id"]))
        # duplicates
        seen: dict = {}
        for p in run.get("payments", []):
            for iid in p.get("invoice_ids", []):
                x = inv(iid)
                seen.setdefault((p["vendor_id"], x.get("vendor_invoice_number")), []).append(iid)
        start = plus_days(rd, -DUPLICATE_DAYS)
        for (vid, number), ids in seen.items():
            earlier = [o for o in d().get("ap_invoices", {}).values()
                       if o.get("vendor_id") == vid and o.get("vendor_invoice_number") == number and o["id"] not in ids
                       and o.get("paid_in_run") and o["paid_in_run"] != run["id"]
                       and start <= (d().get("ap_payment_runs", {}).get(o["paid_in_run"], {}).get("run_date") or "") < rd]
            if len(ids) > 1 or earlier:
                vname = f"{(vendor_of(d(), vid) or {}).get('name', vid)} ({vid})"
                text = (f"{number} appears {'twice' if len(ids) == 2 else plural(len(ids), 'time')} in the run, on {join(ids)}" if len(ids) > 1 else
                        f"{number} is on {ids[0]} in the run")
                if earlier:
                    text += "; " + "; ".join(f"it is also on {o['id']}, paid in the run {o['paid_in_run']}" for o in earlier)
                rows.append(measure(f"{vname}, duplicate {number}", "RN-5", "control point", text + " (RN-5).",
                                    "the run and the vendor invoices", invoice_ids=ids + [o["id"] for o in earlier]))
        # the run total
        cash = []
        if run.get("cash_forecast"):
            cash.append(("the treasury's forecast", run["cash_forecast"]["amount"]))
        if run.get("bank_balance"):
            b = run["bank_balance"]
            cash.append((f"the bank's balance at {long_time(b['at'])}, recorded by {named(d(), b['recorded_by'])},", b["amount"]))
        sides = []
        for what, amount in cash:
            spare = r2(amount - total)
            sides.append({"record": what, "cash": amount, "spare": max(0.0, spare), "short": max(0.0, -spare)})

        def side_text(s, base=total):
            spare = r2(s["cash"] - base)
            return f"by {s['record']} {money(s['cash'])}: " + (f"{money(spare)} spare" if spare >= 0 else f"short by {money(-spare)}")

        with_credit = r2(total + credit_total)
        if not cash:
            standing, text = "rules silent", f"Run total {money(total)}. No cash record is held for {long_date(rd)}."
        elif len({s["short"] > 0 for s in sides}) > 1:
            standing = "disagree"
            joined = "; ".join(side_text(s) for s in sides)
            text = f"Run total {money(total)}. {joined[0].upper()}{joined[1:]}. Each after its record; neither is chosen (RN-6)."
        else:
            short = sides[0]["short"] > 0
            standing = "short" if short else "clear"
            credit_part = (f" as proposed ({money(with_credit)} with the credit note set against it)" if credit_total else "")
            text = (f"Run total {money(total)}{credit_part} against " + "; ".join(
                f"{s['record']} {money(s['cash'])}: " + (f"short by {money(s['short'])}" if s["short"] else f"{money(s['spare'])} spare")
                + (f" ({money(r2(s['cash'] - with_credit))} spare with the credit note)" if credit_total else "")
                for s in sides) + " (RN-6).")
        rows.append(measure("Run total", "RN-6", standing, text, "the run and the cash records", total=total,
                            total_with_credit_notes=with_credit if credit_total else None, by_cash_record=sides))
        marks = [r["standing"] for r in rows]
        if "rules silent" in marks:
            proposal = SILENT
        elif "disagree" in marks:
            proposal = DISAGREE
        elif "control point" in marks:
            proposal = CONTROL
        elif any(m in marks for m in ("over the limit", "discount missed", "short")):
            proposal = FINDINGS
        else:
            proposal = READY
        return {"rows": rows, "payments": payments, "total": total, "with_credit": with_credit if credit_total else None,
                "sides": sides, "proposal": proposal}

    def whole(run: dict, day: str, read: str) -> dict:
        m = review_of(run)
        silent = [r["sentence"] for r in m["rows"] if r["standing"] == "rules silent"]
        state = (f"Proposed by {named(d(), run['proposed_by'])} on {long_time(run['proposed_at'])}"
                 + (f"; released by {named(d(), run['released_by'])} on {long_time(run['released_at'])}." if run.get("released_by")
                    else "; not yet released."))
        return {**received_only(run, DRAFTS), "added_by_the_company": {
            "date_read": day, "date_read_sentence": read, "run_date_written_out": long_date(run["run_date"]),
            "state_in_words": state,
            "payments": m["payments"],
            "run_total": m["total"], "run_total_written_out": money(m["total"]),
            "run_total_with_credit_notes": m["with_credit"],
            "by_cash_record": m["sides"],
            "rule_measures": m["rows"],
            "standings_sentence": standings_sentence(m["rows"]),
            "rules_silent_sentence": " ".join(silent) if silent else "The run rules cover every payment of this run.",
            "proposal_the_rules_give": m["proposal"],
            "note": "The system releases nothing, removes no payment and moves no money. The finance controller decides.",
        }}

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/payment-runs", "list_payment_runs", "List the payment runs by date",
         "List the payment runs held, by date: id (PR- and the date), run_date, proposed_by, proposed_at, state (proposed or "
         "released), released_by, released_at, the payments (vendor and invoice ids) and the cash records. Filter, optional: a "
         "state. A date with no run proposed is not held. A list that finds nothing answers 200 with an empty list and a "
         "sentence. It reads only.")
    def list_payment_runs(state: str | None = Query(None, description="proposed or released.")):
        items = sorted((received_only(r, DRAFTS) for r in d().get("ap_payment_runs", {}).values()
                        if not state or r.get("state") == state.strip().lower()), key=lambda r: r["run_date"])
        return {"count": len(items), "items": items,
                "sentence": (f"{plural(len(items), 'payment run')} held: {join(long_date(r['run_date']) for r in items)}." if items
                             else "No payment run is held that matches.")}

    @reg(app, "get", "/payment-runs/{run_date}", "get_payment_run", "Get the payment run of a date as held",
         "Read the payment run of one date as held, with the fields the list gives. The date may be 2026-12-01, 1 Dec 2026 or "
         "PR-2026-12-01; today or a hyphen is the company date; the answer names the date read. Nothing is worked out here: "
         "the review read does that. Saved reviews are not part of this read: drafts_on_file only counts them. A date with no "
         "run answers 404 and the sentence \"No payment run is proposed for 30 Nov 2026.\" with the date written out. It reads "
         "only.")
    def get_payment_run(run_date: str = date_p):
        run, day, read = run_for(run_date)
        return {**received_only(run, DRAFTS), "date_read": day, "date_read_sentence": read}

    @reg(app, "get", "/payment-run-review", "get_payment_run_review", "Get the payment run of a date with every run rule worked out",
         "Read the payment run proposed for a date whole, in one call. The date may be 2026-12-01, 1 Dec 2026 or PR-2026-12-01; "
         "an empty value, today or a hyphen is the company date; the answer names the date read. First the run as held: who "
         "proposed it and when, its state (proposed, or released with who released it and when), each payment with its "
         "invoices, the treasury's cash forecast for the payments account on the run date and the bank's balance at 08:00 on "
         "the run date where the treasury analyst recorded one. Then, under added_by_the_company: per payment the vendor and its "
         "terms, each invoice with its vendor invoice number, invoice date, due date and gross, the last discount date (the "
         "invoice date plus 10 calendar days; a run on that date takes the discount) with the discount taken or the amount "
         "missed, the amount after discount, the bank changes applied in the 30 days up to the run date (30 days counts; 31 "
         "does not), the change requests submitted on or before the run date and not yet decided, the amount over the AL-7 "
         "limit of USD 250,000.00 (exactly USD 250,000.00 is within), and any open credit note from the vendor with the figures "
         "both ways; the run total and the spare or the shortfall against each cash record (equal meets the rule); "
         "rule_measures, one row per payment named by the vendor, one per control point (a bank change or an open request, a "
         "vendor invoice number twice in the run or paid in a run in the 90 days before), and the run total last, each with a "
         "standing in the words of the marks (clear, discount taken, discount missed, over the limit, control point, short, "
         "disagree, rules silent), a sentence and a source; then proposal_the_rules_give. A date with no run answers 404 and "
         "\"No payment run is proposed for 30 Nov 2026.\" with the date written out. It releases nothing.")
    def get_payment_run_review(run_date: str | None = Query(None, description="The run date. Empty, today or a hyphen is the company date.")):
        run, day, read = run_for(run_date)
        return whole(run, day, read)

    @reg(app, "get", "/payment-runs/{run_date}/reviews", "list_payment_run_reviews", "List the reviews saved on a payment run",
         "Read every review saved on the run of one date, oldest first, each with its version number, who wrote it and when, "
         "its rows, its proposal and its summary. A saved review releases nothing. With none saved the list is empty and a "
         "sentence says so. A date with no run answers 404 with the date written out. It reads only.")
    def list_payment_run_reviews(run_date: str = date_p):
        run, _, _ = run_for(run_date)
        items = run.get("review_drafts", [])
        return {"count": len(items), "items": items, "run_id": run["id"],
                "sentence": f"{plural(len(items), 'review')} saved on {run['id']}." if items else f"No review is saved on {run['id']}."}

    @reg(app, "post", "/payment-runs/{run_date}/reviews", "save_payment_run_review",
         "Save a payment run review for the finance controller (draft)",
         "Save the review of the run of one date (2026-12-01, 1 Dec 2026, PR-2026-12-01, today or a hyphen): one row for each "
         "payment named by the vendor, one for each control point, and the run total last, each with the payment or check, "
         "what the run shows, the rule and a mark (clear, discount taken, discount missed, over the limit, control point, "
         "short, disagree, rules silent), then the proposal (for the finance controller, ready to release; for the finance "
         "controller, findings to clear first; for the finance controller, a control point first; for the finance controller, "
         "the records disagree; for the finance controller, the rules do not cover it) and an optional summary. This is a "
         "draft: stored with who wrote it, a time and a version number, with earlier versions kept. It releases nothing, "
         "removes no payment and moves no money. Refused with 422, and nothing saved, when a mark or the proposal is not one of "
         "the words above, no row is sent or a text a row needs is blank or a hyphen. A date with no run answers 404 and nothing is saved.")
    def save_payment_run_review(body: RunReview, run_date: str = date_p):
        run, _, _ = run_for(run_date)
        v = st.add_draft(run, "review_drafts", {"run_id": run["id"], "rows": [r.model_dump() for r in body.rows],
                                               "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "run_id": run["id"], "draft": v,
                "message": f"Review version {v['version']} is saved on {run['id']}. Nothing was released and no money moved."}
