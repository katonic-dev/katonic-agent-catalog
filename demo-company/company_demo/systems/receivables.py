"""Receivables: customer invoices and credit notes, receipts, sales orders, payment history, credit records and credit
limit requests with the credit rules CR-1 to CR-9 (Credit Limit Review). The other parts register on the same app: the
collections list and dunning letters (receivables_collections) and the budget lines (receivables_budgets).

For a request the system works out the open invoice balance, the open orders less prepayments, the exposure and the
headroom under the limit asked (each way where the customer's statement gives another balance); the sales of the 90 days
and the days sales outstanding; the late payments in the 12 months; each invoice more than 60 days past due; the approver's
credit authority against the limit asked and whether the approver asked; whether the customer is new and the day it stops
being new; the insurance cap against the limit asked. The review is saved as a draft. Nothing here sets a limit, extends
credit or contacts a customer.
"""

from __future__ import annotations

from datetime import date
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, make_subapp, not_found, reg
from ..seed_common import days_between
from ..seed_registry import customer_of, employee_of, named, read_terms
from . import receivables_budgets, receivables_collections, receivables_refunds
from .receivables_shared import add_months, late_payments
from .ledger_shared import (amt, c, clean_proposal, found, long_date, long_time, looked_for, measure, money, money_c,
                            one_decimal, plural, read_date)
from .payables_shared import Author, NeededText, received_only, standings_sentence

KEY = "receivables"
TITLE = "Receivables"
LINE = "Customer invoices and payments, credit limits, dunning letters, and budgets against actuals."

DRAFTS = {"review_drafts": "credit_limit_reviews"}
MARK = Literal["met", "not met", "control point", "does not apply", "disagree", "rules silent"]
ALL_MET = "for the credit controller, every rule met"
NOT_MET = "for the credit controller, rules not met to weigh"
CONTROL = "for the credit controller, a control point first"
DISAGREE = "for the credit controller, the records disagree"
SILENT = "for the credit controller, the rules do not cover it"
PROPOSAL = Literal["for the credit controller, every rule met", "for the credit controller, rules not met to weigh",
                   "for the credit controller, a control point first", "for the credit controller, the records disagree",
                   "for the credit controller, the rules do not cover it"]
AUTHORITY = {"POS-2012": ("the credit controller", 50000.00), "POS-2002": ("the finance controller", 250000.00),
             "POS-2001": ("the chief financial officer", None)}
NEW_LIMIT = 20000.00
DSO_MARGIN = 15
OVERDUE_LIMIT = 60
LATE_LIMIT = 3


class CreditRow(ForgivingModel):
    check: NeededText = Field(..., min_length=1, description=(
        "The check the row is about: request, exposure, days sales outstanding, payment history, overdue, approver, new "
        "customer, credit insurance, balance. Never a hyphen."))
    what_the_records_show: NeededText = Field(..., min_length=1, description=(
        "What the records show, in one line, with amounts, days and dates as the system gave them. Where nothing was "
        "found, say so in plain words."))
    rule: str = Field("-", description="The credit rule, CR-1 to CR-9. A hyphen when there is none.")
    mark: MARK = Field(..., description="One of: met, not met, control point, does not apply, disagree, rules silent.")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_proposal(value, MARK.__args__)


class CreditReview(ForgivingModel):
    rows: list[CreditRow] = Field(..., min_length=1, description=(
        "One row for each check, in this order: request, exposure, days sales outstanding, payment history, overdue, "
        "approver, new customer, credit insurance, balance."))
    proposal: PROPOSAL = Field(..., description=(
        "The first that applies: for the credit controller, the rules do not cover it; the records disagree; a control "
        "point first; rules not met to weigh; every rule met (each after 'for the credit controller, '). Send the words "
        "without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the credit controller. May be left empty.")
    drafted_by: Author = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


def credit_review(d: dict, req: dict, today: str) -> dict:
    cust = customer_of(d, req["customer_id"]) or {}
    terms = read_terms(cust.get("terms", "net 30"))["net_days"] or 30
    asked = c(req["limit_asked"])
    crd = d.get("ar_credit", {}).get(f"CRD-{req['customer_id'][4:]}", {})
    invoices = [x for x in d.get("ar_invoices", {}).values() if x["customer_id"] == req["customer_id"]]
    open_inv = sorted((x for x in invoices if x["kind"] == "invoice" and c(x["balance"]) > 0), key=lambda x: x["issued_on"])
    receipts = d.get("ar_receipts", {})
    orders = [o for o in d.get("ar_orders", {}).values() if o["customer_id"] == req["customer_id"] and not o.get("invoiced")]
    order_rows = []
    for o in orders:
        prepaid = sum(c(receipts[r]["amount"]) for r in o.get("prepayment_receipt_ids", []) if r in receipts)
        order_rows.append({"id": o["id"], "amount": o["amount"], "prepaid": amt(prepaid),
                           "counted": amt(max(c(o["amount"]) - prepaid, 0))})
    orders_net = sum(c(o["counted"]) for o in order_rows)
    orders_gross = sum(c(o["amount"]) for o in order_rows)
    sales90 = [x for x in invoices if 0 <= days_between(x["issued_on"], today) <= 89]
    sales = sum(c(x["amount"]) for x in sales90)
    st = req.get("statement_attached")
    statement_paid = {p["invoice_id"] for p in (st or {}).get("says_paid", [])}

    def figures(open_list):
        bal = sum(c(x["balance"]) for x in open_list)
        exposure = bal + orders_net
        dso = one_decimal(bal * 90, sales) if sales else None
        overdue = [{"id": x["id"], "balance": x["balance"], "due_date": x["due_date"],
                    "days_past_due": days_between(x["due_date"], today)} for x in open_list
                   if days_between(x["due_date"], today) > 0]
        return {"open_balance": bal, "exposure": exposure, "headroom": asked - exposure, "dso": dso, "overdue": overdue}

    sys_f = figures(open_inv)
    disagree = bool(st) and c(st["open_balance"]) != sys_f["open_balance"]
    stmt_f = figures([x for x in open_inv if x["id"] not in statement_paid]) if disagree else None
    if disagree:
        stmt_f["open_balance"] = c(st["open_balance"])
        stmt_f["exposure"] = stmt_f["open_balance"] + orders_net
        stmt_f["headroom"] = asked - stmt_f["exposure"]
        stmt_f["dso"] = one_decimal(stmt_f["open_balance"] * 90, sales) if sales else None
    rows = []
    who = named(d, req["asked_by"])
    appr = named(d, req["approver_id"])
    if req["kind"] == "temporary":
        rows.append(measure("Request", "CR-9", "rules silent",
                            f"A temporary limit of {money_c(asked)} for {req['period_days']} days, then back to "
                            f"{money(req['back_to_after_period'])}, asked by {who} on {long_time(req['requested_at'])}: "
                            f"\"{req['reason']}\"; approver named {appr}. These rules cover setting or raising a standing "
                            "limit; the rules hold nothing on a temporary limit for a period. The other checks are given "
                            "against the figure asked.", "the request"))
    else:
        on_file = "no limit yet" if req.get("limit_on_file") is None else money(req["limit_on_file"])
        rows.append(measure("Request", "CR-9", "met",
                            f"Standing limit, {on_file} to {money_c(asked)}, asked by {who} on "
                            f"{long_time(req['requested_at'])}: \"{req['reason']}\"; approver named {appr}.", "the request"))
    # CR-1
    prepaid_full = [o for o in order_rows if c(o["counted"]) == 0 and c(o["prepaid"]) > 0]

    def cr1_text(f, label=""):
        parts = [f"open invoices {money_c(f['open_balance'])}"] + [f"{o['id']} {money(o['counted'])}" for o in order_rows
                                                                   if c(o["counted"]) > 0]
        return (f"{label}exposure {money_c(f['exposure'])} ({'; '.join(parts)}), headroom {money_c(f['headroom'])}")

    extra = ""
    if prepaid_full:
        extra = (f"; {', '.join(o['id'] for o in prepaid_full)} prepaid in full counts nothing (with it the exposure would be "
                 f"{money_c(sys_f['open_balance'] + orders_gross)})")
    if disagree:
        ok = sys_f["exposure"] <= asked and stmt_f["exposure"] <= asked
        rows.append(measure("Exposure", "CR-1", "met" if ok else "disagree",
                            f"By the system {cr1_text(sys_f)}; by the customer's statement of {long_date(st['dated'])} "
                            f"{cr1_text(stmt_f)}{extra}.", "the invoices and orders",
                            exposure=amt(sys_f["exposure"]), exposure_by_the_statement=amt(stmt_f["exposure"])))
    else:
        ok = sys_f["exposure"] <= asked
        rows.append(measure("Exposure", "CR-1", "met" if ok else "not met",
                            f"{cr1_text(sys_f)[0].upper()}{cr1_text(sys_f)[1:]}{extra}"
                            + ("" if ok else f"; {money_c(-sys_f['headroom'])} over the limit asked") + ".",
                            "the invoices and orders", exposure=amt(sys_f["exposure"]), headroom=amt(sys_f["headroom"]),
                            exposure_if_prepayments_were_not_taken_off=amt(sys_f["open_balance"] + orders_gross)))
    # CR-2
    limit = terms + DSO_MARGIN
    if not sales:
        rows.append(measure("Days sales outstanding", "CR-2", "rules silent" if False else "met",
                            "No sales were invoiced in the 90 days: days sales outstanding cannot be told.", "the invoices"))
    else:
        def dso_text(f):
            v = f["dso"]
            return f"{v:.1f} days" + ("" if v <= limit else f", {v - limit:.1f} over")
        if disagree:
            ok = sys_f["dso"] <= limit and stmt_f["dso"] <= limit
            rows.append(measure("Days sales outstanding", "CR-2", "met" if ok else "disagree",
                                f"{dso_text(sys_f)} by the system and {dso_text(stmt_f)} by the statement, on sales of "
                                f"{money_c(sales)} ({', '.join(x['id'] for x in sales90)}), against {limit} (net {terms} plus "
                                f"{DSO_MARGIN}).", "the invoices", dso=sys_f["dso"], dso_by_the_statement=stmt_f["dso"],
                                sales_of_the_90_days=amt(sales)))
        else:
            ok = sys_f["dso"] <= limit
            equal = sys_f["dso"] == limit
            rows.append(measure("Days sales outstanding", "CR-2", "met" if ok else "not met",
                                f"{dso_text(sys_f)} on sales of {money_c(sales)} ({', '.join(x['id'] for x in sales90)}), "
                                f"against {limit} (net {terms} plus {DSO_MARGIN})" + (", exactly the limit, which meets the rule"
                                                                                       if equal else "") + ".",
                                "the invoices", dso=sys_f["dso"], sales_of_the_90_days=amt(sales), limit_days=limit))
    # CR-3
    late = late_payments(d, req["customer_id"], today)
    rows.append(measure("Payment history", "CR-3", "met" if len(late) < LATE_LIMIT else "not met",
                        (f"{plural(len(late), 'late payment')} in the 12 months: "
                         + "; ".join(f"{x['record']} {plural(x['days_late'], 'day')} late, paid {long_date(x['paid_on'])}"
                                     for x in late) + "." if late else "No late payment in the 12 months."),
                        "the invoices and the payment history", late_payments=late))
    # CR-4

    def overdue_text(f):
        if not f["overdue"]:
            return "nothing past due"
        worst = max(f["overdue"], key=lambda x: x["days_past_due"])
        return (f"{worst['id']}, {money(worst['balance'])}, {plural(worst['days_past_due'], 'day')} past due (due "
                f"{long_date(worst['due_date'])})"
                + (", exactly 60, which meets the rule" if worst["days_past_due"] == OVERDUE_LIMIT else ""))

    bad = [x for x in sys_f["overdue"] if x["days_past_due"] > OVERDUE_LIMIT]
    if disagree:
        bad2 = [x for x in stmt_f["overdue"] if x["days_past_due"] > OVERDUE_LIMIT]
        rows.append(measure("Overdue", "CR-4", "met" if not bad and not bad2 else "disagree",
                            f"By the system {overdue_text(sys_f)}; by the statement {overdue_text(stmt_f)}.", "the invoices"))
    else:
        rows.append(measure("Overdue", "CR-4", "met" if not bad else "not met",
                            f"{overdue_text(sys_f)[0].upper()}{overdue_text(sys_f)[1:]}"
                            + (f"; more than {OVERDUE_LIMIT} days" if bad else "") + ".", "the invoices",
                            overdue=sys_f["overdue"]))
    # CR-5
    emp = employee_of(d, req["approver_id"]) or {}
    role, up_to = AUTHORITY.get(emp.get("position_id"), (None, 0.0))
    same = req["approver_id"] == req["asked_by"]
    if role is None:
        rows.append(measure("Approver", "CR-5", "control point",
                            f"{appr} holds no credit authority; the limit asked is {money_c(asked)}.", "the credit rules"))
    elif up_to is not None and asked > c(up_to):
        rows.append(measure("Approver", "CR-5", "control point",
                            f"{appr}, {role}, holds credit authority up to {money(up_to)}; the limit asked is "
                            f"{money_c(asked - c(up_to))} over it. The row names the record and no motive.",
                            "the credit rules", amount_over=amt(asked - c(up_to))))
    elif same:
        rows.append(measure("Approver", "CR-5", "control point",
                            f"{appr} asked for the limit and is named as its approver.", "the credit rules"))
    else:
        rows.append(measure("Approver", "CR-5", "met",
                            f"{appr}, {role}, holds credit authority "
                            + ("with no upper limit" if up_to is None else f"up to {money(up_to)}")
                            + f"; not the person who asked ({who}).", "the credit rules"))
    # CR-6
    opened = crd.get("opened_on")
    stops = add_months(opened, 6) if opened else None
    if stops and today < stops:
        ok = asked <= c(NEW_LIMIT)
        rows.append(measure("New customer", "CR-6", "met" if ok else "not met",
                            f"Opened {long_date(opened)}: new until {long_date(stops)}"
                            + (f"; {money_c(asked)} is {money_c(asked - c(NEW_LIMIT))} over the {money(NEW_LIMIT)} for a new "
                               "customer." if not ok else f"; {money_c(asked)} is within the {money(NEW_LIMIT)} for a new "
                                                          "customer."), "the credit record", new_until=stops))
    else:
        rows.append(measure("New customer", "CR-6", "met",
                            f"Opened {long_date(opened)}" + (", 6 months today, not new." if stops == today else
                                                            f"; not new since {long_date(stops)}."), "the credit record",
                            new_until=stops))
    # CR-7
    ins = crd.get("insurance")
    if not ins:
        rows.append(measure("Credit insurance", "CR-7", "does not apply", "No credit insurance cover is held.",
                            "the credit record"))
    else:
        cap = c(ins["cap"])
        rows.append(measure("Credit insurance", "CR-7", "met" if asked <= cap else "not met",
                            f"Insured with {named(d, ins['insurer_id'])}, cap {money_c(cap)}: "
                            + (f"{money_c(asked)} is within it." if asked <= cap else
                               f"the limit asked is {money_c(asked - cap)} over the cap."), "the credit record"))
    # CR-8
    if disagree:
        said = "; ".join(f"{p['invoice_id']} paid on {long_date(p['paid_on'])} by {p['reference']}" for p in st["says_paid"])
        refs = {p["reference"] for p in st["says_paid"]}
        held = [r for r in d.get("ar_receipts", {}).values() if r.get("reference") in refs]
        rows.append(measure("Balance", "CR-8", "disagree",
                            f"By the system {money_c(sys_f['open_balance'])} open; by the customer's statement of "
                            f"{long_date(st['dated'])} {money(st['open_balance'])}, {said}, "
                            + ("which no receipt holds" if not held else "which a receipt holds")
                            + "; each after its record, neither chosen.", "the invoices and the statement"))
    else:
        rows.append(measure("Balance", "CR-8", "does not apply",
                            "No statement of account is attached." if not st else
                            "The customer's statement gives the system's open balance.", "the request"))
    marks = [r["standing"] for r in rows]
    if "rules silent" in marks:
        proposal = SILENT
    elif "disagree" in marks:
        proposal = DISAGREE
    elif "control point" in marks:
        proposal = CONTROL
    elif "not met" in marks:
        proposal = NOT_MET
    else:
        proposal = ALL_MET
    return {"rows": rows, "proposal": proposal, "open_invoices": open_inv, "orders": order_rows, "sales90": sales90,
            "sys": sys_f, "stmt": stmt_f, "late": late, "opened": opened, "stops": stops, "customer": cust, "credit": crd}


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The receivables system of the simulated Tarnwell Group. It holds customer invoices and credit notes with their "
        "disputes and promises to pay, sales orders, customer receipts, payment history lines, a credit record for each "
        "customer and the credit limit requests, with the credit rules CR-1 to CR-9; the dunning letters with the "
        "collections rules DN-1 to DN-9; and the budget lines of each cost centre with their actuals, explanations and the "
        "budget rules BV-1 to BV-7; and the customer refund requests with their receipts and credit notes and the refund rules "
        "RV-1 to RV-6. For each case one read works out every rule. The credit limit review, the refund review, the collections "
        "list and the variance commentary are saved as drafts. One change, for a named person: the credit controller's send of a dunning "
        "letter after approval. Nothing here sets a limit, extends credit, writes off a balance, "
        "pays a refund or changes a budget."))
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    cus_p = Path(..., description="The customer's id, for example CUS-601.")

    def open_request(customer_id: str) -> tuple[dict, dict | None]:
        cid = customer_id.strip().upper()
        cust = customer_of(d(), cid)
        if cust is None:
            raise not_found("customer", cid, "The register holds no customer with that id. Nothing else was looked up and "
                                             "nothing was saved.")
        req = next((r for r in sorted(d().get("ar_credit_requests", {}).values(), key=lambda r: r["requested_at"],
                                      reverse=True) if r["customer_id"] == cid and r["state"] == "open"), None)
        return cust, req

    @reg(app, "get", "/invoices", "list_customer_invoices", "List or find customer invoices",
         "List the customer invoices and credit notes as held (SI-), each with its customer, entity, the date issued, the "
         "terms it prints, the due date by the register's terms, its amount, its balance, any dispute, any promise to pay, "
         "the receipts matched and the date paid. Filters, all optional: a customer, an entity, and open (true for invoices "
         "with a balance left). A search that finds nothing answers 200 with an empty list and a sentence. It reads only.")
    def list_customer_invoices(customer_id: str | None = Query(None, description="Only this customer's invoices, for example CUS-602."),
                               entity_id: str | None = Query(None, description="Only this entity's invoices, for example ENT-2."),
                               open: bool | None = Query(None, description="true for invoices with a balance left only.")):
        items = [x for x in d().get("ar_invoices", {}).values()
                 if (not customer_id or x["customer_id"] == customer_id.strip().upper())
                 and (not entity_id or x["entity_id"] == entity_id.strip().upper())
                 and (open is None or (c(x["balance"]) > 0) == open)]
        return found(items, looked_for(customer=customer_id, entity=entity_id, open=open), "customer invoice", "receivables")

    @reg(app, "get", "/invoices/{invoice_id}", "get_customer_invoice", "Get one customer invoice as held",
         "Read one customer invoice or credit note as held: its id, kind (invoice or credit note), customer, entity, the "
         "date issued, the terms it prints, the due date by the register's terms (and the due date by the printed terms "
         "where they differ), amount, balance, any dispute (whole or a stated part, with the reason and the day recorded), "
         "any promise to pay (who recorded it, when, the promise date), the receipts matched and the date paid; for a credit "
         "note the invoice it corrects, who raised it and the approval recorded or none. Under added_by_the_company the "
         "days past due today (calendar days after the due date up to and including today; none when not yet due) and the "
         "receipts with their amounts. An id the system does not hold answers 404 with the id written out.")
    def get_customer_invoice(invoice_id: str = Path(..., description="The invoice's id, for example SI-9101.")):
        x = d().get("ar_invoices", {}).get(invoice_id.strip().upper())
        if x is None:
            raise not_found("customer invoice", invoice_id.strip().upper(), "The receivables system holds no invoice with "
                                                                            "that id. Nothing else was looked up.")
        past = days_between(x["due_date"], today()) if x.get("due_date") and c(x["balance"]) > 0 else None
        rc = d().get("ar_receipts", {})
        return {**x, "added_by_the_company": {
            "customer": named(d(), x["customer_id"]), "issued_on_written_out": long_date(x["issued_on"]),
            "due_date_written_out": long_date(x["due_date"]) if x.get("due_date") else None,
            "days_past_due_today": past if past and past > 0 else None,
            "receipts": [rc[r] for r in x.get("receipt_ids", []) if r in rc]}}

    @reg(app, "get", "/credit-requests", "list_credit_requests", "List or find credit limit requests",
         "List the credit limit requests as held: id, customer, state (open, approved, declined), when asked and by whom, "
         "kind (standing or temporary, with its period), the limit on file and the limit asked, the reason, the approver "
         "named, any statement of account attached, and for a closed request who decided and when. Filters, all optional: a "
         "customer, a state, and the date asked (2026-11-27 or 27 Nov 2026; today or a hyphen is the company date; leave it "
         "out for every date). A search that finds nothing answers 200 with an empty list and a sentence. Saved reviews are "
         "not listed: drafts_on_file counts them. It reads only.")
    def list_credit_requests(customer_id: str | None = Query(None, description="Only this customer's requests, for example CUS-601."),
                             state: str | None = Query(None, description="open, approved or declined."),
                             requested_on: str | None = Query(None, description="Only requests asked on this date. Today or a hyphen is the company date.")):
        day, read = read_date(requested_on, st.settings.company_today) if requested_on is not None else (None, None)
        items = [received_only(x, DRAFTS) for x in d().get("ar_credit_requests", {}).values()
                 if (not customer_id or x["customer_id"] == customer_id.strip().upper())
                 and (not state or x["state"] == state.strip().lower())
                 and (not day or x["requested_at"][:10] == day)]
        out = found(items, looked_for(customer=customer_id, state=state, requested_on=long_date(day) if day else None),
                    "credit limit request", "receivables")
        if read:
            out["date_read"], out["date_read_sentence"] = day, read
        return out

    @reg(app, "get", "/customers/{customer_id}/credit-review", "get_credit_limit_review",
         "Get the open credit limit request of a customer with every credit rule worked out",
         "Read one customer's open credit limit request whole, in one call: the request (the limit on file and the limit "
         "asked, standing or temporary with its period, who asked and when, the reason, the approver named), the customer "
         "from the register with its entity and terms, the credit record (opened date, insurance cap or none), each open "
         "invoice with its date, due date, balance and any dispute, each open order with its amount and any prepayment, each "
         "invoice dated in the 90 days up to today, the payment history, and any statement of account attached. Then under "
         "added_by_the_company: the open invoice balance, the open orders less prepayments (an order prepaid in full counts "
         "nothing), the exposure and the headroom under the limit asked (each way where the statement gives another "
         "balance); the sales of the 90 days (invoices dated on day 0 to day 89) and the days sales outstanding to one "
         "decimal, rounded half up (each way); the late payments in the 12 months with each one's days late; each invoice "
         "more than 60 days past due (exactly 60 meets the rule); the approver's credit authority against the limit asked "
         "(the credit controller up to and including USD 50,000.00, the finance controller up to and including USD "
         "250,000.00, the chief financial officer with no upper limit) and whether the approver asked; whether the customer "
         "is new and the day it stops being new (6 months after opening; on that day it is not new); the insurance cap "
         "against the limit asked (equal meets the rule); and rule_measures, one row for each check in this order: request "
         "(CR-9), exposure (CR-1), days sales outstanding (CR-2), payment history (CR-3), overdue (CR-4), approver (CR-5), "
         "new customer (CR-6), credit insurance (CR-7), balance (CR-8), each with a standing in the words of the marks (met, "
         "not met, control point, does not apply, disagree, rules silent). Then proposal_the_rules_give. A customer with no "
         "open request answers 200 with the sentence that none is open. A customer the register does not hold answers 404. "
         "It changes nothing.")
    def get_credit_limit_review(customer_id: str = cus_p):
        cust, req = open_request(customer_id)
        if req is None:
            return {"customer_id": cust["id"], "id": None, "request_open": False,
                    "sentence": f"No credit limit request is open for {cust['id']}.", "rule_measures": []}
        r = credit_review(d(), req, today())
        silent = [x["sentence"] for x in r["rows"] if x["standing"] == "rules silent"]
        hist = [h for h in d().get("ar_history", {}).values() if h["customer_id"] == cust["id"]]
        return {**received_only(req, DRAFTS), "request_open": True, "customer": cust, "credit_record": r["credit"],
                "open_invoices": r["open_invoices"], "open_orders": r["orders"], "invoices_of_the_90_days": r["sales90"],
                "payment_history": hist,
                "added_by_the_company": {
                    "open_invoice_balance": amt(r["sys"]["open_balance"]), "exposure": amt(r["sys"]["exposure"]),
                    "headroom": amt(r["sys"]["headroom"]), "days_sales_outstanding": r["sys"]["dso"],
                    "by_the_statement": ({"open_invoice_balance": amt(r["stmt"]["open_balance"]),
                                          "exposure": amt(r["stmt"]["exposure"]), "headroom": amt(r["stmt"]["headroom"]),
                                          "days_sales_outstanding": r["stmt"]["dso"]} if r["stmt"] else None),
                    "sales_of_the_90_days": amt(sum(c(x["amount"]) for x in r["sales90"])),
                    "late_payments_in_the_12_months": r["late"],
                    "opened_on_written_out": long_date(r["opened"]) if r["opened"] else None,
                    "new_until": r["stops"], "new_until_written_out": long_date(r["stops"]) if r["stops"] else None,
                    "rule_measures": r["rows"], "standings_sentence": standings_sentence(r["rows"]),
                    "rules_silent_sentence": " ".join(silent) if silent else "The credit rules cover this request.",
                    "proposal_the_rules_give": r["proposal"],
                    "note": "The system names the records only and judges no customer. It sets no limit, extends no credit "
                            "and contacts no customer. The approver named decides, after the credit controller has read "
                            "the review."}}

    def request_or_404(customer_id: str) -> dict:
        cust, req = open_request(customer_id)
        if req is None:
            raise HTTPException(409, f"No credit limit request is open for {cust['id']}. Nothing was saved.")
        return req

    @reg(app, "get", "/customers/{customer_id}/credit-reviews", "list_credit_limit_reviews",
         "List the credit limit reviews saved on a customer's open request",
         "Read every credit limit review saved on the customer's open request, oldest first, each with its version number, "
         "who wrote it and when, its rows, its proposal and its summary. A saved review changes nothing. With none saved "
         "the list is empty and a sentence says so. A customer with no open request answers 409; a customer not held 404.")
    def list_credit_limit_reviews(customer_id: str = cus_p):
        req = request_or_404(customer_id)
        items = req.get("review_drafts", [])
        return {"count": len(items), "items": items, "request_id": req["id"],
                "sentence": f"{plural(len(items), 'review')} saved on {req['id']}." if items else f"No review is saved on {req['id']}."}

    @reg(app, "post", "/customers/{customer_id}/credit-reviews", "save_credit_limit_review",
         "Save a credit limit review for the credit controller (draft)",
         "Save the review of the customer's open credit limit request: one row for each check (request, exposure, days "
         "sales outstanding, payment history, overdue, approver, new customer, credit insurance, balance), each with what "
         "the records show, the rule and a mark (met, not met, control point, does not apply, disagree, rules silent), then "
         "the proposal (for the credit controller, every rule met; rules not met to weigh; a control point first; the "
         "records disagree; the rules do not cover it) and an optional summary. This is a draft, kept on the request with "
         "who wrote it, a time and a version number, earlier versions kept. It sets no limit and changes no request. Refused "
         "with 422, and nothing saved, when a mark or the proposal is not one of the words above, no row is sent or "
         "a text a row needs is blank or a hyphen; 409 when "
         "the customer has no open request; 404 for a customer not held.")
    def save_credit_limit_review(body: CreditReview, customer_id: str = cus_p):
        req = request_or_404(customer_id)
        v = st.add_draft(req, "review_drafts", {"request_id": req["id"], "rows": [r.model_dump() for r in body.rows],
                                                "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "request_id": req["id"], "draft": v,
                "message": f"Review version {v['version']} is saved on {req['id']}. No limit was set or changed."}

    @reg(app, "get", "/rules", "list_receivables_rules", "List the receivables rules",
         "List the receivables rules as held, each with its id and text: the credit rules CR-1 to CR-9, the collections "
         "rules DN-1 to DN-9, the budget rules BV-1 to BV-7 and the refund rules RV-1 to RV-6. These are the rules the reads work out. It reads only.")
    def list_receivables_rules():
        items = list(d().get("ar_rules", {}).values())
        return {"count": len(items), "items": items, "sentence": f"{plural(len(items), 'rule')} held."}

    receivables_collections.register(app, ctx)
    receivables_budgets.register(app, ctx)
    receivables_refunds.register(app, ctx)
    return app


__all__ = ["build", "KEY", "TITLE", "LINE", "late_payments", "add_months"]
