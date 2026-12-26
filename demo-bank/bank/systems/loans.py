"""Loan servicing: instalments, repayments, arrears, settlement figures, arrangements and unallocated receipts."""

from __future__ import annotations

from datetime import date
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import BaseModel, Field

from ..common import Ctx, conflict, listing, make_subapp, not_found, reg
from ..fields import DraftVersion, FiniteNumber, NameOrAgent, PersonName, ReadableText, a_date
from ..store import now_iso
from .authority import draft_named, require, signed

KEY = "loans"
TITLE = "Loan servicing"
LINE = ("Each loan after it is drawn: the instalments, the repayments with their split, the arrears, the settlement figure, "
        "agreed arrangements, receipts not yet allocated, and a check of the arrears on record.")

ARRANGEMENT_RULE = "MTB-AUTH-02"
FIGURES = ("instalments_behind", "amount_overdue", "days_past_due")  # what the arrears on record and the arrears worked out are compared by
BUCKETS = ((0, 0, "current"), (1, 29, "1 to 29 days"), (30, 59, "30 to 59 days"), (60, 89, "60 to 89 days"))


class Allocation(BaseModel):
    loan_id: str = Field(..., description="The loan the receipt belongs to, for example LN-9004.")
    allocated_by: PersonName = Field(..., description="The person who allocates the receipt.")
    reason: str = Field(..., min_length=1, description="What shows the receipt belongs to this loan, in a sentence.")


class Arrangement(BaseModel):
    kind: Literal["catch_up_plan", "payment_deferral"] = Field(..., description="catch_up_plan: the amount overdue is paid off in equal "
                                                               "monthly parts on top of the instalments. payment_deferral: the "
                                                               "overdue instalments move to the end of the loan.")
    extra_per_month: FiniteNumber = Field(0.0, ge=0, description="For a catch_up_plan, the amount paid each month on top of the instalment. Leave 0 for a payment_deferral.")
    months: int = Field(0, ge=0, le=24, description="For a catch_up_plan, how many months it runs. Leave 0 for a payment_deferral.")
    rationale: str = Field(..., min_length=1, description="Why this arrangement suits the customer, with the records it rests on, in plain sentences.")
    drafted_by: NameOrAgent = Field("agent", description="Who wrote the draft. Free text. Default is agent.")


class Agreement(BaseModel):
    draft_version: DraftVersion = Field(..., description="The version of the saved draft that is agreed, as list_arrangement_drafts gives it.")
    agreed_by: PersonName = Field(..., description="The person who agrees the arrangement for the bank, by the name or the staff_id of list_bank_staff.")
    reason: ReadableText = Field(..., description="Why the bank agrees, with the records it rests on, in a sentence.")
    customer_agreed_on: str = Field(..., description="The day the customer agreed to the arrangement, YYYY-MM-DD: after the last of its "
                                                     "instalments fell due, and not after the bank's date.")


class ArrearsCorrection(BaseModel):
    corrected_by: PersonName = Field(..., description="The person who corrects the record, by the name or the staff_id of list_bank_staff.")
    reason: ReadableText = Field(..., description="What shows that the arrears on record are wrong, in a sentence.")


def money(x: float) -> str:
    return f"USD {x:,.2f}"


def bucket(days: int) -> str:
    return next((name for low, high, name in BUCKETS if low <= days <= high), "90 days or more")


def deferred_ids(data: dict, loan_id: str) -> dict:
    return {a["instalment_id"]: a["arrangement_id"] for a in data["ln_arrangements"].values()
            if a["loan_id"] == loan_id and a["status"] == "agreed" and a["kind"] == "payment_deferral"}


def covered_by(data: dict, instalment_ids: list) -> dict:
    """The instalments of the list that an agreed arrangement of either kind covers, each with the arrangement's id."""
    return {i: a["arrangement_id"] for a in data["ln_arrangements"].values() if a["status"] == "agreed"
            for i in a.get("instalment_ids") or [a["instalment_id"]] if i in instalment_ids}


def agrees(held: dict, now: dict) -> bool:
    return all(held[k] == now[k] for k in FIGURES)


def said(figures: dict) -> str:
    return f"{figures['instalments_behind']} behind, {money(figures['amount_overdue'])}, {figures['days_past_due']} days past due"


def schedule(data: dict, loan_id: str, on: str) -> list[dict]:
    """Every instalment held for a loan with its state on a day: paid, deferred, late, or due (its date has not passed)."""
    rec, moved = data["ln_servicing"][loan_id], deferred_ids(data, loan_id)
    by_id = {r["repayment_id"]: r for r in rec["repayments"]}
    rows = []
    for i in rec["instalments"]:
        pay = by_id.get(i["repayment_id"])
        row = {**i, "state": "paid" if pay else "deferred" if i["instalment_id"] in moved else "late" if i["due_date"] < on else "due",
               "paid_on": pay["received_on"] if pay else None, "days_late": 0, "arrangement_id": moved.get(i["instalment_id"])}
        if pay and pay["received_on"] <= on:
            row["days_late"] = max(0, (date.fromisoformat(pay["received_on"]) - date.fromisoformat(i["due_date"])).days)
        elif pay:  # paid after the day asked about
            row.update(state="late" if i["due_date"] < on else "due", paid_on=None)
        if row["state"] == "late":
            row["days_late"] = (date.fromisoformat(on) - date.fromisoformat(i["due_date"])).days
        rows.append(row)
    return rows


def arrears(data: dict, loan_id: str, on: str) -> dict:
    """The arrears of a loan on a day, worked out from the instalments, the repayments and the agreed arrangements."""
    rec = data["ln_servicing"][loan_id]
    late = [r for r in schedule(data, loan_id, on) if r["state"] == "late"]
    days = max((r["days_late"] for r in late), default=0)
    paid = [p["received_on"] for p in rec["repayments"] if p["received_on"] <= on]
    overdue = round(sum(r["amount_due"] for r in late), 2)
    return {"as_at": on, "instalments_behind": len(late), "amount_overdue": overdue, "days_past_due": days,
            "bucket": bucket(days), "currency": "USD", "late_instalment_ids": [r["instalment_id"] for r in late],
            "oldest_unpaid_due_date": min((r["due_date"] for r in late), default=None),
            "last_payment_date": max(paid) if paid else None,
            "sentence": (f"{len(late)} instalment{'s' if len(late) != 1 else ''} unpaid, {money(overdue)} overdue, {days} days past due "
                         f"on {on} (the oldest unpaid instalment was due on {min(r['due_date'] for r in late)})."
                         if late else f"Nothing is overdue on {on}.")}


def findings(data: dict, today: str, loan_id: str | None = None) -> list[dict]:
    """Where the arrears the nightly run wrote differ from the arrears worked out now, and the receipts that would clear arrears."""
    out = []
    for lid in sorted(data["ln_servicing"]):
        if loan_id is not None and lid != loan_id:
            continue
        rec, now = data["ln_servicing"][lid], arrears(data, lid, today)
        held = rec["arrears_on_record"]
        if not agrees(held, now):
            moved = deferred_ids(data, lid)
            kind = "deferred_instalment_counted_as_late" if moved and held["instalments_behind"] > now["instalments_behind"] else "arrears_on_record_differ"
            why = (f" Instalment {', '.join(sorted(moved))} is deferred under {', '.join(sorted(set(moved.values())))} and is not late."
                   if kind == "deferred_instalment_counted_as_late" else "")
            out.append({"kind": kind, "loan_id": lid, "record_ids": sorted(moved) + sorted(set(moved.values())) if why else [],
                        "on_record": {k: held[k] for k in FIGURES},
                        "worked_out": {k: now[k] for k in FIGURES},
                        "sentence": f"The arrears on record for {lid} are {held['instalments_behind']} behind, {money(held['amount_overdue'])}, "
                                    f"{held['days_past_due']} days past due, and the instalments and arrangements give "
                                    f"{now['instalments_behind']} behind, {money(now['amount_overdue'])}, {now['days_past_due']} days." + why})
        loan = data["loans"][lid]
        borrower = data["customers"][loan["customer_id"]]["name"]
        late = [r for r in schedule(data, lid, today) if r["state"] == "late"]
        for r in sorted(data["ln_receipts"].values(), key=lambda r: r["receipt_id"]):
            if r["status"] == "unallocated" and late and r["payer_name"] == borrower and r["amount"] == late[0]["amount_due"]:
                out.append({"kind": "receipt_not_allocated", "loan_id": lid, "record_ids": [r["receipt_id"], late[0]["instalment_id"]],
                            "amount": r["amount"],
                            "sentence": f"Receipt {r['receipt_id']} of {money(r['amount'])} from {r['payer_name']}, received on "
                                        f"{r['received_on']} with the reference \"{r['reference']}\", is not allocated. The payer is the "
                                        f"borrower of {lid} and the amount is its instalment {late[0]['instalment_id']}, due on "
                                        f"{late[0]['due_date']} and shown as late."})
    return out


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE,
                      description="This system services the loans the bank has lent. For each loan it holds the instalments that fell "
                                  "due in the last 90 days, the repayments received with their split into interest and principal, the "
                                  "arrears the nightly run wrote, the arrangements agreed with the customer and the receipts no loan "
                                  "has been found for. It works out the arrears on any day, the settlement figure, and a check of the "
                                  "arrears on record. A proposed arrangement is a draft. Allocating a receipt is a change for a named "
                                  "person; agreeing an arrangement and correcting the arrears on record are changes for a person with the "
                                  "authority of MTB-AUTH-02.")
    st = ctx.store
    d = lambda: st.data
    today = lambda: ctx.settings.bank_today.isoformat()
    loan_path = Path(..., description="Loan id, for example LN-9004.")

    def loan_or_404(loan_id: str) -> dict:
        if loan_id not in d()["ln_servicing"]:
            raise not_found("loan", loan_id, "Use list_serviced_loans to find loan ids.")
        return d()["loans"][loan_id]

    def a_day(text: str | None) -> str:
        if not text:
            return today()
        try:
            day = date.fromisoformat(text).isoformat()
        except ValueError:
            raise HTTPException(422, f"on must be a date written YYYY-MM-DD, and {text} is not.")
        if day > today():
            raise HTTPException(422, f"on is {day}, after the bank's date {today()}. The bank holds no record of a day still to come.")
        return day

    def authority_for(loan_id: str) -> str:
        """The case of MTB-AUTH-02 a loan falls under: a loan to a person or to a company."""
        customer = d()["customers"][d()["loans"][loan_id]["customer_id"]]
        return "company" if customer["type"] == "business" else "person"

    def write_arrears(loan_id: str) -> dict:
        """Write the arrears on record again as they are worked out now, and return them."""
        now = arrears(d(), loan_id, today())
        d()["ln_servicing"][loan_id]["arrears_on_record"] = {"written_on": today(), **{k: now[k] for k in (*FIGURES, "currency")}}
        return now

    def refuse_if_covered(loan_id: str, instalment_ids: list, ending: str) -> None:
        covered = covered_by(d(), instalment_ids)
        if covered:
            raise conflict(f"{', '.join(f'{i} under {a}' for i, a in sorted(covered.items()))}: an agreed arrangement on {loan_id} already "
                           f"covers this. {ending}")

    def summary(lid: str) -> dict:
        ln, rec, now = d()["loans"][lid], d()["ln_servicing"][lid], arrears(d(), lid, today())
        return {"loan_id": lid, "customer_id": ln["customer_id"], "customer_name": d()["customers"][ln["customer_id"]]["name"],
                "product": ln["product"], "principal": ln["principal"], "principal_outstanding": ln["outstanding"],
                "currency": ln["currency"], "monthly_instalment": ln["monthly_instalment"],
                "rate_percent_a_year": rec["rate_percent_a_year"], "start_date": ln["start_date"], "maturity_date": ln["maturity_date"],
                "next_instalment_due": rec["next_instalment_due"],
                "state": "in_arrears" if now["instalments_behind"] else "not_yet_due" if not rec["instalments"] else "current",
                "instalments_behind": now["instalments_behind"], "amount_overdue": now["amount_overdue"],
                "days_past_due": now["days_past_due"], "bucket": now["bucket"]}

    @reg(app, "get", "/loans", "list_serviced_loans", "List the loans being serviced",
         "List the loans, optionally for one customer or one state. Each row has loan_id, the customer, the product, the "
         "principal lent and the principal outstanding, the monthly instalment, the rate, the date of the next instalment and "
         "the arrears worked out today: state (current, in_arrears, or not_yet_due for a loan whose first instalment has not "
         "fallen due), instalments_behind, amount_overdue, days_past_due and the bucket (current, 1 to 29 days, 30 to 59 days, "
         "60 to 89 days, 90 days or more). read_on is the bank's date.")
    def list_serviced_loans(customer_id: str | None = Query(None, description="Only loans of this customer, for example CUS-1024."),
                            state: Literal["current", "in_arrears", "not_yet_due"] | None = Query(None, description="Only loans in this state.")):
        rows = [summary(lid) for lid in sorted(d()["ln_servicing"])]
        rows = [r for r in rows if (customer_id is None or r["customer_id"] == customer_id) and (state is None or r["state"] == state)]
        return listing(rows, read_on=today())

    @reg(app, "get", "/loans/{loan_id}", "get_loan_account", "Get one loan's servicing record",
         "Read one loan as servicing holds it: the terms (principal, rate, instalment, dates, early repayment fee, how repayments "
         "arrive), the arrears worked out today, the arrears on record (what the nightly run wrote, which is what other systems "
         "are sent), whether the two agree, the arrangements agreed with the customer (a payment_deferral has one record for each "
         "instalment_id; a catch_up_plan has one, with its instalment_ids), arrears_corrections (each correction a person made of the arrears "
         "on record, with what stood before), and how many arrangement drafts are on file. Use get_repayment_schedule for the instalments and list_loan_repayments for the money received.")
    def get_loan_account(loan_id: str = loan_path):
        loan_or_404(loan_id)
        rec, now = d()["ln_servicing"][loan_id], arrears(d(), loan_id, today())
        held = rec["arrears_on_record"]
        return {**summary(loan_id), "early_repayment_fee_percent": rec["early_repayment_fee_percent"],
                "repayments_arrive_by": rec["repayments_arrive_by"], "arrears_worked_out": now, "arrears_on_record": held,
                "arrears_agree": agrees(held, now),
                "arrangements": sorted((a for a in d()["ln_arrangements"].values() if a["loan_id"] == loan_id), key=lambda a: a["arrangement_id"]),
                "arrears_corrections": rec.get("arrears_corrections", []),
                "arrangement_drafts_on_file": len(rec["arrangement_drafts"]), "read_on": today()}

    @reg(app, "get", "/loans/{loan_id}/schedule", "get_repayment_schedule", "Get a loan's instalments",
         "Read the instalments of one loan that fell due in the last 90 days, oldest first, and the date of the next one. Each "
         "instalment has instalment_id, due_date, amount_due, its state and, when paid, the repayment, the date paid and the "
         "days late. The states: paid; late (the due date has passed and no repayment is allocated to it); deferred (moved by "
         "an agreed arrangement, whose id is given: it is not late and counts for no arrears); due (the date has not passed). "
         "An instalment paid a day or two late is paid, and counts for no arrears now. Earlier instalments are not listed.")
    def get_repayment_schedule(loan_id: str = loan_path):
        ln = loan_or_404(loan_id)
        rows = schedule(d(), loan_id, today())
        return listing(rows, loan_id=loan_id, monthly_instalment=ln["monthly_instalment"],
                       next_instalment_due=d()["ln_servicing"][loan_id]["next_instalment_due"], read_on=today())

    @reg(app, "get", "/loans/{loan_id}/repayments", "list_loan_repayments", "List the repayments received on a loan",
         "List the repayments received on one loan in the last 90 days, newest first: repayment_id, the date received, the "
         "amount, how it arrived, the instalment it paid, and its split: allocated_to_interest first, then "
         "allocated_to_principal, which is what lowers the principal outstanding. transaction_id is the booked entry in the "
         "core system when the customer paid from an account at this bank, and empty when the money came from another bank.")
    def list_loan_repayments(loan_id: str = loan_path):
        loan_or_404(loan_id)
        rows = sorted(d()["ln_servicing"][loan_id]["repayments"], key=lambda r: (r["received_on"], r["repayment_id"]), reverse=True)
        return listing(rows, loan_id=loan_id, total_received=round(sum(r["amount"] for r in rows), 2),
                       total_to_interest=round(sum(r["allocated_to_interest"] for r in rows), 2),
                       total_to_principal=round(sum(r["allocated_to_principal"] for r in rows), 2))

    @reg(app, "get", "/loans/{loan_id}/arrears", "get_loan_arrears", "Work out a loan's arrears on a day",
         "Work out the arrears of one loan on a day, from the instalments, the repayments and the agreed arrangements: "
         "instalments_behind, amount_overdue, days_past_due (counted from the due date of the oldest unpaid instalment), the "
         "bucket, the ids of the late instalments, the date of the last payment and a sentence. Give on to ask about an "
         "earlier day, for example the day of a collections call; leave it out for the bank's date. For the bank's date the "
         "answer also gives the arrears on record and whether they agree. An instalment due on the day asked about is not "
         "late on that day.")
    def get_loan_arrears(loan_id: str = loan_path,
                         on: str | None = Query(None, description="The day to work the arrears out for, YYYY-MM-DD. Leave it out for the bank's date.")):
        loan_or_404(loan_id)
        day = a_day(on)
        now = arrears(d(), loan_id, day)
        out = {"loan_id": loan_id, **now}
        if day == today():
            held = d()["ln_servicing"][loan_id]["arrears_on_record"]
            out.update(arrears_on_record=held, agrees_with_record=agrees(held, now))
        return out

    @reg(app, "get", "/loans/{loan_id}/settlement", "work_out_loan_settlement", "Work out what it costs to repay a loan in full",
         "Work out the settlement figure of one loan on the bank's date: the principal outstanding, the interest that has built "
         "up since the due date of the last instalment paid (or since the start of a loan with none paid) at the loan's rate "
         "over a year of 365 days, and the early repayment fee as a percent of the principal outstanding. The answer gives each "
         "part, the total and the working. It reads only: it quotes nothing to the customer and settles nothing.")
    def work_out_loan_settlement(loan_id: str = loan_path):
        ln = loan_or_404(loan_id)
        rec = d()["ln_servicing"][loan_id]
        by_id = {r["repayment_id"]: r for r in rec["repayments"]}
        paid_dues = [i["due_date"] for i in rec["instalments"] if i["repayment_id"] in by_id]
        since = max(paid_dues) if paid_dues else ln["start_date"]
        days = (ctx.settings.bank_today - date.fromisoformat(since)).days
        interest = round(ln["outstanding"] * rec["rate_percent_a_year"] / 100 / 365 * days, 2)
        fee = round(ln["outstanding"] * rec["early_repayment_fee_percent"] / 100, 2)
        total = round(ln["outstanding"] + interest + fee, 2)
        return {"loan_id": loan_id, "as_at": today(), "currency": ln["currency"], "principal_outstanding": ln["outstanding"],
                "interest_since": since, "days_of_interest": days, "rate_percent_a_year": rec["rate_percent_a_year"],
                "interest_built_up": interest, "early_repayment_fee_percent": rec["early_repayment_fee_percent"],
                "early_repayment_fee": fee, "settlement_figure": total, "quoted": False,
                "working": f"Principal {money(ln['outstanding'])} + interest {money(interest)} ({days} days at "
                           f"{rec['rate_percent_a_year']:.2f} percent a year since {since}) + early repayment fee {money(fee)} "
                           f"({rec['early_repayment_fee_percent']:.2f} percent of the principal) = {money(total)}."}

    # ---------------------------------------------------------------- receipts
    @reg(app, "get", "/receipts", "list_loan_receipts", "List receipts the run could not allocate",
         "List the money received for loans that the nightly run allocated to no loan, and the receipts a person has since "
         "allocated. Each row has receipt_id, the date received, the amount, the payer's name and bank, the reference the "
         "payer wrote, status (unallocated or allocated), the loan it was allocated to and a note. An unallocated receipt "
         "lowers no arrears until a person allocates it.")
    def list_loan_receipts(status: Literal["unallocated", "allocated"] | None = Query(None, description="Only receipts with this status.")):
        rows = [r for r in sorted(d()["ln_receipts"].values(), key=lambda r: r["receipt_id"]) if status is None or r["status"] == status]
        return listing(rows, total_unallocated=round(sum(r["amount"] for r in rows if r["status"] == "unallocated"), 2))

    @reg(app, "post", "/receipts/{receipt_id}/allocate", "allocate_loan_receipt", "Allocate a receipt to a loan (change)",
         "Allocate one unallocated receipt to the oldest late instalment of a loan. This is a change and needs the name of the "
         "person who allocates it and the reason. The bank splits the receipt into interest first and principal after, lowers "
         "the principal outstanding by the principal part, marks the instalment paid and writes the arrears on record again. "
         "Refused with 409, with the figures, and nothing changes, when the receipt is already allocated, when the loan has no "
         "late instalment, and when the amount of the receipt is not the amount of that instalment: a part payment is for the "
         "servicing team.")
    def allocate_loan_receipt(body: Allocation, receipt_id: str = Path(..., description="Receipt id, for example RCT-6101.")):
        r = d()["ln_receipts"].get(receipt_id)
        if not r:
            raise not_found("receipt", receipt_id, "Use list_loan_receipts to find ids.")
        lid = body.loan_id.strip().upper()
        ln = loan_or_404(lid)
        with st.lock:
            if r["status"] != "unallocated":
                raise conflict(f"Receipt {receipt_id} was already allocated to {r['allocated_to']}. Nothing was changed.")
            late = [i for i in schedule(d(), lid, today()) if i["state"] == "late"]
            if not late:
                raise conflict(f"Loan {lid} has no late instalment to allocate {receipt_id} of {money(r['amount'])} to. Nothing was changed.")
            if r["amount"] != late[0]["amount_due"]:
                raise conflict(f"Receipt {receipt_id} is {money(r['amount'])} and the oldest late instalment of {lid}, "
                               f"{late[0]['instalment_id']}, is {money(late[0]['amount_due'])}. A part payment is allocated by the "
                               "servicing team. Nothing was changed.")
            rec = d()["ln_servicing"][lid]
            interest = round(min(r["amount"], ln["outstanding"] * rec["rate_percent_a_year"] / 1200), 2)
            principal = round(r["amount"] - interest, 2)
            rid = f"RPY-{lid[3:]}-{len(rec['repayments']) + 1:02d}"
            pay = {"repayment_id": rid, "loan_id": lid, "received_on": r["received_on"], "amount": r["amount"], "currency": "USD",
                   "source": f"Receipt {receipt_id} from {r['payer_name']}, allocated by {body.allocated_by}", "transaction_id": None,
                   "instalment_id": late[0]["instalment_id"], "allocated_to_interest": interest, "allocated_to_principal": principal}
            rec["repayments"].append(pay)
            next(i for i in rec["instalments"] if i["instalment_id"] == late[0]["instalment_id"])["repayment_id"] = rid
            ln["outstanding"] = round(ln["outstanding"] - principal, 2)
            e = d()["exposure"].get(ln["customer_id"])
            if e:
                for row in e["loans"]:
                    if row["loan_id"] == lid:
                        row["outstanding"] = ln["outstanding"]
                e["total_outstanding_loans"] = round(sum(x["outstanding"] for x in e["loans"]), 2)
            r.update(status="allocated", allocated_to=lid, allocated_by=body.allocated_by, allocated_reason=body.reason,
                     allocated_at=now_iso())
            now = write_arrears(lid)
            st.save()
        return {"applied": True, "kind": "change", "receipt": r, "repayment": pay, "principal_outstanding": ln["outstanding"],
                "arrears_after": now}

    # ---------------------------------------------------------------- arrangements
    @reg(app, "get", "/loans/{loan_id}/arrangement-drafts", "list_arrangement_drafts", "List the arrangements drafted for a loan",
         "Read every arrangement drafted for one loan, each with its version number, who wrote it and when, the kind, the "
         "figures and the rationale. A draft is somebody's proposal: it agrees nothing with the customer and moves no "
         "instalment. A person agrees one with agree_loan_arrangement, and the version then carries agreement: the ids of the arrangements, who "
         "agreed and when. The arrangements themselves are in get_loan_account. limits gives the longest each kind may run, with its rule.")
    def list_arrangement_drafts(loan_id: str = loan_path):
        loan_or_404(loan_id)
        return listing(d()["ln_servicing"][loan_id]["arrangement_drafts"], loan_id=loan_id, limits=list(d()["ln_arrangement_limits"].values()))

    @reg(app, "post", "/loans/{loan_id}/arrangement-drafts", "save_arrangement_draft", "Save an arrangement proposed for a loan (draft)",
         "Save a proposal for a customer who is behind: a catch_up_plan (the amount overdue paid off in equal monthly parts on "
         "top of the instalments) or a payment_deferral (the overdue instalments moved to the end of the loan). This is a "
         "draft: stored with who wrote it, a time and a version number, earlier versions kept. It agrees nothing and changes "
         "no instalment or arrears: a person agrees it with agree_loan_arrangement. Refused with 409 when nothing is overdue "
         "on the loan today and when an agreed arrangement already covers a late instalment. Refused with 422, with the bank's figures, when a "
         "catch_up_plan's extra_per_month times months is not the amount overdue, and when a payment_deferral gives an "
         "extra_per_month or months: it moves every late instalment, one month each.")
    def save_arrangement_draft(body: Arrangement, loan_id: str = loan_path):
        loan_or_404(loan_id)
        now = arrears(d(), loan_id, today())
        if not now["instalments_behind"]:
            raise conflict(f"Nothing is overdue on {loan_id} on {today()}, so there is nothing to arrange. Nothing was saved.")
        refuse_if_covered(loan_id, now["late_instalment_ids"], "Nothing was saved.")
        if body.kind == "payment_deferral" and (body.extra_per_month or body.months):
            raise HTTPException(422, f"A payment_deferral moves the {now['instalments_behind']} late instalments of {loan_id} and takes no "
                                     "extra_per_month and no months: leave both 0. Nothing was saved.")
        if body.kind == "catch_up_plan":
            total = round(body.extra_per_month * body.months, 2)
            if body.months < 1 or total != now["amount_overdue"]:
                raise HTTPException(422, f"A catch_up_plan must pay off the amount overdue, {money(now['amount_overdue'])}: "
                                         f"{body.extra_per_month:,.2f} a month for {body.months} months comes to {total:,.2f}. Nothing was saved.")
        with st.lock:
            v = st.add_draft(d()["ln_servicing"][loan_id], "arrangement_drafts",
                             {"kind": body.kind, "extra_per_month": body.extra_per_month, "months": body.months,
                              "amount_overdue": now["amount_overdue"], "instalment_ids": now["late_instalment_ids"],
                              "rationale": body.rationale}, body.drafted_by)
        return {"applied": True, "kind": "draft", "draft": v}

    @reg(app, "post", "/loans/{loan_id}/arrangements", "agree_loan_arrangement", "Agree a saved arrangement (change)",
         "Turn one saved arrangement draft into an agreed arrangement. This is a change and needs the name of the person who agrees it for "
         "the bank: under MTB-AUTH-02 the Collections team lead for a loan to a person and the Business lending manager for a loan to a company, "
         "and not the person who wrote the draft (MTB-AUTH-10). It also needs the day the customer agreed. A payment_deferral writes one "
         "arrangement for each late instalment: these are then deferred and count for no arrears, and the arrears on record are written "
         "again. A catch_up_plan writes one arrangement: its instalments stay late, and in the arrears, until they are paid. The maturity date "
         "in the loan record is not changed: the terms say how much longer the loan runs. Refused with 404 for an unknown loan. "
         "Refused with 422 for a reason with no visible character, and when customer_agreed_on is not a date or is after the bank's date. "
         "Refused with 409, and nothing changes, when the "
         "loan has no draft with that version, when that version was already agreed, when the loan is not active, when nothing is overdue, "
         "when an agreed arrangement already covers a late instalment, when the late instalments or the amount overdue differ from the "
         "draft's, when it runs longer than CR-05 allows (3 months deferred on the loan in all, 6 months for a plan), when an unallocated receipt "
         "from the borrower would pay the oldest late instalment, when the customer agreed before all the instalments were late, and when "
         "the person is not on the register, does not hold the authority or wrote the draft.")
    def agree_loan_arrangement(body: Agreement, loan_id: str = loan_path):
        ln = loan_or_404(loan_id)
        try:
            customer_day = a_date(body.customer_agreed_on, "customer_agreed_on")
        except HTTPException:
            customer_day = ""
        if not customer_day:
            raise HTTPException(422, f"customer_agreed_on must be a date written YYYY-MM-DD, and {body.customer_agreed_on!r} is not. Nothing was changed.")
        if customer_day > today():
            raise HTTPException(422, f"customer_agreed_on is {customer_day}, after the bank's date {today()}. Nothing was changed.")
        with st.lock:
            rec = d()["ln_servicing"][loan_id]
            draft = draft_named(rec, "arrangement_drafts", body.draft_version, f"arrangement draft on loan {loan_id}")
            made = draft.get("agreement")
            if made:
                raise conflict(f"Version {body.draft_version} of the arrangement drafts on {loan_id} was already agreed on {made['agreed_on']} by "
                               f"{made['agreed_by']} as {', '.join(made['arrangement_ids'])}. Nothing was changed.")
            if ln["status"] != "active":
                raise conflict(f"Loan {loan_id} is {ln['status']}, so nothing can be arranged on it. Nothing was changed.")
            now = arrears(d(), loan_id, today())
            late = now["late_instalment_ids"]
            if not late:
                raise conflict(f"Nothing is overdue on {loan_id} on {today()}, and the draft arranges {money(draft['amount_overdue'])}: it is out of "
                               "date. Nothing was changed.")
            refuse_if_covered(loan_id, late, "Nothing was changed.")
            if late != draft["instalment_ids"] or now["amount_overdue"] != draft["amount_overdue"]:
                raise conflict(f"The draft arranges {', '.join(draft['instalment_ids'])}, {money(draft['amount_overdue'])}, and on {today()} "
                               f"{', '.join(late)} {'is' if len(late) == 1 else 'are'} late, {money(now['amount_overdue'])}: it is out of date. "
                               "Save a draft with the figures of today. Nothing was changed.")
            limit, moved = d()["ln_arrangement_limits"][draft["kind"]], len(deferred_ids(d(), loan_id))
            if draft["kind"] == "payment_deferral" and moved + len(late) > limit["most_months"]:
                raise conflict(f"The draft defers {len(late)} monthly instalments of {loan_id} and {moved} {'is' if moved == 1 else 'are'} deferred "
                               f"already, {moved + len(late)} months in all. {limit['rule_id']} allows {limit['most_months']}. Nothing was changed.")
            if draft["kind"] == "catch_up_plan" and draft["months"] > limit["most_months"]:
                raise conflict(f"The plan runs for {draft['months']} months. {limit['rule_id']} allows reduced payments for {limit['most_months']}. "
                               "Nothing was changed.")
            waiting = next((f for f in findings(d(), today(), loan_id) if f["kind"] == "receipt_not_allocated"), None)
            if waiting:
                raise conflict(f"{waiting['sentence']} The receipt is allocated first (allocate_loan_receipt). Nothing was changed.")
            rows = [i for i in rec["instalments"] if i["instalment_id"] in late]
            last = max(rows, key=lambda i: i["due_date"])
            if customer_day <= last["due_date"]:
                raise conflict(f"The customer cannot have agreed on {customer_day} to an arrangement for {last['instalment_id']}: it was due on "
                               f"{last['due_date']} and was not late until the day after. Nothing was changed.")
            person = require(d(), body.agreed_by, ARRANGEMENT_RULE, drafted_by=draft["drafted_by"], case=authority_for(loan_id))
            sign = signed(st, person, "agreed", ARRANGEMENT_RULE)
            if draft["kind"] == "payment_deferral":
                parts = [{"instalment_id": i["instalment_id"],
                          "terms": f"The instalment of {money(i['amount_due'])} due on {i['due_date']} is not due on that date. It is added to the "
                                   "end of the loan, and the loan runs one month longer for it."} for i in rows]
            else:
                parts = [{"instalment_ids": list(late), "extra_per_month": draft["extra_per_month"], "months": draft["months"],
                          "amount_overdue": draft["amount_overdue"],
                          "terms": f"The customer pays {money(draft['extra_per_month'])} a month on top of the instalment of "
                                   f"{money(ln['monthly_instalment'])} for {draft['months']} months, {money(draft['amount_overdue'])} in all. The "
                                   "instalments stay late until they are paid."}]
            out = []
            for part in parts:
                aid = st.next_free("arrangement", 8001, d()["ln_arrangements"], lambda n: f"ARR-{n}")
                d()["ln_arrangements"][aid] = {"arrangement_id": aid, "loan_id": loan_id, "kind": draft["kind"], "status": "agreed", **part,
                                               "draft_version": body.draft_version, "customer_agreed_on": customer_day, "reason": body.reason, **sign}
                out.append(d()["ln_arrangements"][aid])
            draft["agreement"] = {"arrangement_ids": [a["arrangement_id"] for a in out], "customer_agreed_on": customer_day,
                                  "reason": body.reason, **sign}
            if draft["kind"] == "payment_deferral":
                now = write_arrears(loan_id)
            st.save()
            return {"applied": True, "kind": "change", "arrangements": out, "draft": draft, "arrears_after": now}

    # ---------------------------------------------------------------- the check
    @reg(app, "get", "/servicing-check", "check_loan_servicing", "Check the arrears on record against the instalments",
         "Work the arrears of every loan, or of one loan, out again from the instalments, the repayments and the agreed "
         "arrangements, set them beside the arrears on record, and look through the unallocated receipts. Each finding has its "
         "kind, the loan, the ids of the records, the figures on record and worked out, and a sentence. The kinds: "
         "deferred_instalment_counted_as_late (an instalment moved by an agreed arrangement is counted in the arrears on "
         "record), arrears_on_record_differ (any other difference) and receipt_not_allocated (an unallocated receipt from the "
         "borrower for the amount of a late instalment). It is worked out afresh on every call, so a finding goes when its "
         "record is put right. It saves nothing and changes nothing.")
    def check_loan_servicing(loan_id: str | None = Query(None, description="Only this loan, for example LN-9002. Leave it out for every loan.")):
        if loan_id is not None:
            loan_or_404(loan_id)
        rows = findings(d(), today(), loan_id)
        by_kind: dict = {}
        for f in rows:
            by_kind[f["kind"]] = by_kind.get(f["kind"], 0) + 1
        return {"count": len(rows), "items": rows, "by_kind": by_kind, "loan_id": loan_id, "read_on": today(), "saved": False}

    @reg(app, "post", "/loans/{loan_id}/arrears-correction", "correct_loan_arrears_record", "Correct the arrears on record (change)",
         "Write the arrears worked out today over the arrears on record of one loan, where the two differ. This is a change and needs the name "
         "of the person who corrects it: under MTB-AUTH-02 the Collections team lead for a loan to a person and the Business lending manager "
         "for a loan to a company. The caller sends no figure: the bank works the arrears out from the instalments, the repayments and the "
         "agreed arrangements. What stood on record is kept in arrears_corrections of get_loan_account, with who corrected it and why. No "
         "instalment, repayment or arrangement changes. Refused with 404 for an unknown loan, and with 422 for a reason with no visible "
         "character. Refused with 409, and nothing changes, when the "
         "record already agrees with the arrears worked out, with the figures, and when the person is not on the register or does not hold "
         "the authority.")
    def correct_loan_arrears_record(body: ArrearsCorrection, loan_id: str = loan_path):
        loan_or_404(loan_id)
        with st.lock:
            rec, now = d()["ln_servicing"][loan_id], arrears(d(), loan_id, today())
            held = rec["arrears_on_record"]
            if agrees(held, now):
                raise conflict(f"The arrears on record for {loan_id} agree with the instalments, the repayments and the arrangements on {today()}: "
                               f"{said(now)}. There is nothing to correct. Nothing was changed.")
            person = require(d(), body.corrected_by, ARRANGEMENT_RULE, case=authority_for(loan_id))
            write_arrears(loan_id)
            correction = {"was": held, "is": dict(rec["arrears_on_record"]), "reason": body.reason,
                          **signed(st, person, "corrected", ARRANGEMENT_RULE)}
            rec.setdefault("arrears_corrections", []).append(correction)
            st.save()
            return {"applied": True, "kind": "change", "loan_id": loan_id, "arrears_on_record": rec["arrears_on_record"], "correction": correction}

    return app
