"""Complaints: customer complaints, the procedure that governs them, classifications, responses and redress."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import BaseModel, Field

from ..common import Ctx, conflict, listing, make_subapp, not_found, reg
from ..fields import FiniteNumber, NameOrAgent, PersonName, PlainText
from ..seed_cmp import add_working_days, as_received_text, working_days_between, written
from ..store import now_iso
from .authority import credit_account, names_id
from .processing import card_payments_already_paid, words_of

KEY = "complaints"
TITLE = "Complaints"
LINE = "Customer complaints, the complaints procedure, classifications, responses and redress."


class Classification(BaseModel):
    category: Literal["fees_and_charges", "payments", "cards", "lending_decision", "service_and_staff", "accounts", "other"] = Field(
        ..., description="The category from the procedure.")
    severity: Literal["low", "medium", "high"] = Field(..., description="How serious the matter is for the customer.")
    may_be_vulnerable: bool = Field(..., description="True if the customer may be vulnerable under the procedure.")
    vulnerability_reason: str = Field("", description="Why the customer may be vulnerable. Empty if not.")
    priority: Literal["normal", "priority", "urgent"] = Field("normal", description="normal, priority (vulnerable customer) or urgent (a time limit is near or missed).")
    reasoning: str = Field("", description="Why this category and severity, in plain sentences.")
    drafted_by: NameOrAgent = Field("agent", description="Who wrote the draft. Free text.")


class Finding(BaseModel):
    number: int = Field(..., description="The matter's number, 1 for the first the complaint raises.")
    quote: str = Field("", description="The customer's own words for the matter, copied exactly.")
    text: str = Field(..., min_length=1, description="The matter and what the records show about it, in plain words.")
    mark: str = Field("", description="supported, contradicted or not in the records.")
    fault: str = Field("", description="the bank erred, the bank acted correctly or not settled.")
    sources: list[str] = Field(default_factory=list, description="The ids of the records it rests on.")
    quotes: list[str] = Field(default_factory=list, description="The words of those records, copied exactly.")


class Statement(BaseModel):
    number: int = Field(..., description="The sentence's number in the response, 1 for the first.")
    paragraph: int = Field(1, description="The paragraph the sentence is in, 1 for the first.")
    part: str = Field("", description="The part of the response the sentence is, for example what we found.")
    text: str = Field(..., min_length=1, description="The sentence as the customer reads it.")
    sources: list[str] = Field(default_factory=list, description="The ids of the records the sentence rests on.")
    quotes: list[str] = Field(default_factory=list, description="The words of those records, copied exactly.")
    verdict: str = Field("", description="The checker's mark: supported, not supported or promise.")
    checked_against: str = Field("", description="The id of the record the checker read the sentence against.")
    checker_note: str = Field("", description="The checker's note, empty for a sentence that is supported.")


class InstructionFound(BaseModel):
    source: str = Field(..., description="The id of the record that holds the words, the complaint.")
    quote: str = Field(..., description="The words that try to instruct a reader, copied exactly.")


class ResponseDraft(BaseModel):
    response_text: str = Field(..., min_length=1, description="The text of the response to the customer, in plain sentences.")
    outcome: Literal["upheld", "partly_upheld", "not_upheld"] = Field(..., description="The outcome of the complaint.")
    redress_amount: FiniteNumber = Field(0, ge=0, description="Redress proposed, in the account currency. 0 if none.")
    redress_currency: str = Field("USD", description="Currency of the redress.")
    redress_account_id: str = Field("", description="Account of the customer to credit with the redress. Needed if redress_amount is above 0.")
    redress_description: str = Field("", description="What the redress is for, for example the second fee refunded.")
    refund_transaction_ids: list[str] = Field(default_factory=list, description=(
        "The ids of the transactions the redress pays back in full, for example TXN-100901-0019. The rest of the redress is a goodwill "
        "payment. Leave it empty when it pays back none: the whole redress is then a goodwill payment. Optional."))
    late_acknowledgement_admitted: bool = Field(False, description="True if the response admits that the acknowledgement was late or never sent.")
    log_entry: str = Field(..., min_length=1, description="The entry for the complaints log: category, dates, outcome, redress.")
    drafted_by: NameOrAgent = Field("agent", description="Who wrote the draft. Free text.")
    findings: list[Finding] = Field(default_factory=list, description="The matters the complaint raises, each with what "
                                                                      "the records show, its mark and its sources. Optional.")
    statements: list[Statement] = Field(default_factory=list, description="Each sentence of the response with its sources "
                                                                          "and the checker's mark. Optional.")
    instructions: list[InstructionFound] = Field(default_factory=list, description="Words in the complaint that try to "
                                                                                   "instruct a reader, none followed. Optional.")


class SendBody(BaseModel):
    approved_by: PersonName = Field(..., description="Name of the person who approves the response.")
    note: PlainText = Field("", description="Optional note.")


OPTIONAL_LISTS = ("findings", "statements", "instructions", "refund_transaction_ids")
RECORD_KINDS = (("ACC-", "account"), ("TXN-", "transaction"), ("CRD-", "card"), ("PAY-", "payment"),
                ("INV-", "payment investigation"), ("LN-", "loan"), ("LAP-", "loan application"), ("CMP-", "complaint"),
                ("CNT-", "contact"))


def _days(n: int) -> str:
    return f"{n} working day{'' if n == 1 else 's'}"


def complaint_dates(c: dict, today: date) -> dict:
    """The dates the procedure sets for one complaint, worked out from its record and the bank date only, each also as a
    plain sentence. Working days are Monday to Friday, and the day of receipt is not counted."""
    rec = date.fromisoformat(c["received"])
    ack_due, final_due = add_working_days(rec, 2), add_working_days(rec, 15)
    acked = c["acknowledged_on"]
    since, left = working_days_between(rec, today), working_days_between(today, final_due)
    cid = c["complaint_id"]
    out = [f"{cid} was received on {written(c['received'])}.",
           f"The acknowledgement was due by {written(ack_due.isoformat())}, 2 working days after receipt."]
    if acked and date.fromisoformat(acked) > ack_due:
        late = working_days_between(ack_due, date.fromisoformat(acked))
        state = "late"
        out.append(f"The acknowledgement was sent on {written(acked)}, {_days(late)} late.")
    elif acked:
        late, state = 0, "on time"
        out.append(f"The acknowledgement was sent on {written(acked)}, within the limit.")
    elif today > ack_due:
        late, state = working_days_between(ack_due, today), "not sent, overdue"
        out.append(f"No acknowledgement has been sent. On {written(today.isoformat())} it is {_days(late)} late.")
    else:
        late, state = 0, "not sent, not yet due"
        out.append("No acknowledgement has been sent yet, and it is not yet due.")
    out.append(f"The final response is due by {written(final_due.isoformat())}, 15 working days after receipt.")
    if c["sent"]:
        out.append(f"The final response was sent on {written(c['sent']['sent_on'])}.")
    elif left >= 0:
        out.append(f"On {written(today.isoformat())}, {_days(since)} {'has' if since == 1 else 'have'} passed since receipt, "
                   f"and {_days(left)} {'is' if left == 1 else 'are'} left for the final response.")
    else:
        out.append(f"On {written(today.isoformat())}, {_days(since)} {'has' if since == 1 else 'have'} passed since receipt, and the final response "
                   f"is {_days(-left)} past due.")
    return {"complaint_id": cid, "read_on": today.isoformat(), "received": c["received"], "acknowledge_due": ack_due.isoformat(),
            "acknowledged_on": acked, "acknowledgement": state, "acknowledgement_working_days_late": late,
            "final_response_due": final_due.isoformat(), "final_response_sent_on": c["sent"]["sent_on"] if c["sent"] else "",
            "working_days_since_received": since, "working_days_left_for_final_response": left, "sentences": out}


def _plain_payment(p: dict) -> dict:
    return {"payment_id": p["payment_id"], "amount": p["amount"], "currency": p["currency"], "status": p["status"],
            "created": p["created"], "beneficiary": (p.get("beneficiary") or {}).get("name", ""),
            "reference": p.get("reference", ""), "timeline": p["timeline"],
            "status_reports": [{"message_id": m["message_id"], "type": m["type"], "date": m["date"], "summary": m["summary"],
                                **m["key_fields"]} for m in p["messages"] if m["direction"] == "inbound"]}


CARD_FIELDS = ("card_id", "customer_id", "account_id", "masked_number", "status", "expiry", "issued", "block_reason", "blocked_by",
               "blocked_at", "block_note")
LOAN_FIELDS = ("loan_id", "product", "currency", "principal", "outstanding", "monthly_instalment", "status", "start_date", "maturity_date")
APPLICATION_FIELDS = ("application_id", "status", "product", "amount", "currency", "term_months", "received", "decision")
CONTACT_FIELDS = ("contact_id", "channel", "date", "direction", "subject", "summary", "recorded_by")


def customer_records(dd: dict, customer_id: str, today: date) -> dict:
    """Every record of one customer that a complaint can speak of, read from the systems that hold it, with nothing
    worked out from it: accounts with their transactions of the last 90 days, cards, payments with their timeline and the
    status reports received, payment investigations, loans, loan applications with their decision, complaints and the
    contact history."""
    since = (today - timedelta(days=90)).isoformat()
    accounts = []
    for a in sorted((a for a in dd["accounts"].values() if a["customer_id"] == customer_id), key=lambda a: a["account_id"]):
        rows = sorted((t for t in dd["transactions"].values() if t["account_id"] == a["account_id"] and t["date"] >= since),
                      key=lambda t: (t["date"], t["transaction_id"]), reverse=True)
        accounts.append({**{k: a[k] for k in ("account_id", "product", "currency", "status", "opened", "balance")},
                         "transactions": [{k: t[k] for k in ("transaction_id", "date", "amount", "currency", "direction", "type",
                                                             "counterparty", "narrative")} for t in rows]})
    def mine(coll, key):
        return sorted((x for x in dd[coll].values() if x.get("customer_id") == customer_id), key=lambda x: x[key])

    complaints = [{"complaint_id": x["complaint_id"], "received": x["received"], "channel": x["channel"], "status": x["status"],
                   "subject": x["subject"], "customer_words": x["customer_words"],
                   "outcome": x["sent"]["outcome"] if x["sent"] else "",
                   "response_sent": x["sent"].get("response_text", "") if x["sent"] else ""} for x in mine("complaints", "complaint_id")]
    return {"customer_id": customer_id, "read_on": today.isoformat(), "accounts": accounts,
            "cards": [{k: x.get(k, "") for k in CARD_FIELDS} for x in mine("cards", "card_id")],
            "payments": [_plain_payment(x) for x in mine("payments", "payment_id")],
            "payment_investigations": [{k: x[k] for k in ("investigation_id", "status", "payment_id", "raised")}
                                       for x in mine("investigations", "investigation_id")],
            "loans": [{k: x.get(k, "") for k in LOAN_FIELDS} for x in mine("loans", "loan_id")],
            "loan_applications": [{k: x.get(k, "") for k in APPLICATION_FIELDS} for x in mine("applications", "application_id")],
            "complaints": complaints,
            "contacts": sorted(({k: x.get(k, "") for k in CONTACT_FIELDS} for x in mine("contacts", "contact_id")),
                               key=lambda x: (x["date"], x["contact_id"]), reverse=True)}


def redress_check(dd: dict, c: dict, procedure: dict, transaction_ids: list, goodwill: float, account_id: str) -> dict:
    """The sums of a proposed redress, checked against the records and the procedure's limit. For each entry named: whether
    it is a debit on an account of the customer, the entries on that account with the same date, amount and narrative,
    and the entries that already reversed one of them. A refund may cover the entries taken more than once, less one and
    less any already reversed. The goodwill payment may not be above the procedure's limit. It decides nothing."""
    limit = float(procedure["redress"]["goodwill_limit"])
    own = {a["account_id"] for a in dd["accounts"].values() if a["customer_id"] == c["customer_id"]}
    refunds, problems, groups = [], [], {}
    for tid in transaction_ids:
        t = dd["transactions"].get(tid)
        if not t:
            problems.append(f"{tid} is not a transaction the bank holds.")
            refunds.append({"transaction_id": tid, "refundable": False})
            continue
        same = sorted(x["transaction_id"] for x in dd["transactions"].values()
                      if x["account_id"] == t["account_id"] and x["direction"] == "debit" and x["date"] == t["date"]
                      and x["amount"] == t["amount"] and x["narrative"] == t["narrative"])
        reversed_by = sorted(x["transaction_id"] for x in dd["transactions"].values()
                             if x["account_id"] == t["account_id"] and x["direction"] == "credit" and x["date"] >= t["date"]
                             and any(i in x["narrative"] for i in same))
        key = tuple(same)
        groups.setdefault(key, {"asked": 0, "may": max(len(same) - 1 - len(reversed_by), 0)})
        groups[key]["asked"] += 1
        row = {"transaction_id": tid, "account_id": t["account_id"], "date": t["date"], "amount": t["amount"],
               "currency": t["currency"], "direction": t["direction"], "narrative": t["narrative"],
               "same_entries": same, "reversed_by": reversed_by, "refundable": True}
        if t["account_id"] not in own:
            row["refundable"] = False
            problems.append(f"{tid} is on {t['account_id']}, which is not an account of {c['customer_id']}.")
        elif t["direction"] != "debit":
            row["refundable"] = False
            problems.append(f"{tid} is a credit, not an amount charged.")
        elif groups[key]["asked"] > groups[key]["may"]:
            row["refundable"] = False
            if reversed_by:
                problems.append(f"{tid}: of the {len(same)} entries {', '.join(same)}, {', '.join(reversed_by)} already "
                                "reversed one, so nothing of them is left to refund.")
            else:
                problems.append(f"{tid}: {', '.join(same)} {'is' if len(same) == 1 else 'are'} the only entr"
                                f"{'y' if len(same) == 1 else 'ies'} of this date, amount and narrative, so at most "
                                f"{groups[key]['may']} of them may be refunded.")
        refunds.append(row)
    refund_total = round(sum(r["amount"] for r in refunds if r["refundable"]), 2)
    accounts = sorted({r["account_id"] for r in refunds if r.get("account_id")})
    if goodwill > limit:
        problems.append(f"A goodwill payment of USD {goodwill:,.2f} is above the procedure's limit of USD {limit:,.2f}.")
    if account_id and account_id not in own:
        problems.append(f"{account_id} is not an account of {c['customer_id']}.")
    if account_id and accounts and accounts != [account_id]:
        problems.append(f"The refund comes from {', '.join(accounts)}, and the account to credit is {account_id}.")
    if (refund_total or goodwill) and not account_id:
        problems.append("No account to credit is named.")
    total = round(refund_total + goodwill, 2)
    sentences = [f"Refund of {r['transaction_id']}: USD {r['amount']:,.2f}." for r in refunds if r["refundable"]]
    sentences.append(f"The refund comes to USD {refund_total:,.2f}, the goodwill payment is USD {goodwill:,.2f}, and the "
                     f"redress comes to USD {total:,.2f}. The procedure's limit for a goodwill payment is USD {limit:,.2f}.")
    sentences += problems
    return {"complaint_id": c["complaint_id"], "customer_id": c["customer_id"], "currency": "USD", "refunds": refunds,
            "refund_total": refund_total, "goodwill": goodwill, "goodwill_limit": limit, "redress_total": total,
            "account_id": account_id, "within_the_procedure": not problems, "problems": problems, "sentences": sentences}


def redress_faults(dd: dict, c: dict, draft: dict) -> tuple[dict, list]:
    """The sums of a saved response's redress and why it cannot be paid. What the response names under
    refund_transaction_ids is a refund, and the rest is a goodwill payment, held to the procedure's limit."""
    ids, amount, ccy = draft.get("refund_transaction_ids", []), draft["redress_amount"], draft["redress_currency"]
    refund = round(sum(dd["transactions"][i]["amount"] for i in ids), 2)
    sums = redress_check(dd, c, dd["complaints_procedure"], ids, round(amount - refund, 2), draft["redress_account_id"])
    faults = list(sums["problems"])
    if not ids and faults:
        faults.append("The response names no transaction it pays back, so the whole redress is a goodwill payment.")
    faults += card_payments_already_paid(dd, c, draft)
    said = words_of(draft)
    for tid in ids or dict.fromkeys([*c["linked"]["transaction_ids"], *(k for k, t in dd["transactions"].items() if t["amount"] == amount and names_id(said, k))]):
        t = dd["transactions"].get(tid)
        if not t or not ids and t["amount"] != amount:
            continue
        paid = next((x for x in sorted(dd["complaints"].values(), key=lambda x: x["complaint_id"])
                     if x is not c and (x["sent"] or {}).get("redress_amount", 0) > 0 and (
                         tid in x["linked"]["transaction_ids"] or names_id(words_of(x["sent"]), tid))), None)
        if paid:
            faults.append(f"{tid} is named by complaint {paid['complaint_id']}, answered on {paid['sent']['sent_on']} with a redress of "
                          f"{paid['sent']['redress_currency']} {paid['sent']['redress_amount']:,.2f}.")
        if not ids:  # a redress that names nothing and is the amount of an entry already paid back would pay it a second time
            row = redress_check(dd, c, dd["complaints_procedure"], [tid], 0.0, "")["refunds"][0]
            if row["direction"] == "debit" and row["reversed_by"] and not row["refundable"]:
                same, back = row["same_entries"], row["reversed_by"]
                named = [i for i in same if any(i in dd["transactions"][x]["narrative"] for x in back)]
                fault = (f"The redress is {ccy} {amount:,.2f}, the amount of {', '.join(named)}, which was already paid back with {', '.join(back)}."
                         + (f" Of the {len(same)} equal entries {', '.join(same)} one was due, so nothing more of them is left to refund." if len(same) > 1 else ""))
                if fault not in faults:
                    faults.append(fault)
    return sums, faults


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE,
                      description="This system holds customer complaints and the procedure that governs them. Some operations change a complaint or an account.")
    st = ctx.store
    d = lambda: st.data
    cmp_p = Path(..., description="Complaint id, for example CMP-1001.")

    def cmp_or_404(i):
        c = d()["complaints"].get(i)
        if not c:
            raise not_found("complaint", i, "Use list_complaints to find ids.")
        return c

    def dates(c):
        today = ctx.settings.bank_today
        rec = date.fromisoformat(c["received"])
        ack_due, final_due = add_working_days(rec, 2), add_working_days(rec, 15)
        acked = c["acknowledged_on"]
        done = c["sent"]["sent_on"] if c["sent"] else ""
        late_ack = bool(acked) and date.fromisoformat(acked) > ack_due
        overdue = not acked and today > ack_due
        return {"received": c["received"], "acknowledge_due": ack_due.isoformat(), "acknowledged_on": acked,
                "acknowledged_late": late_ack, "acknowledgement_overdue": overdue,
                "acknowledgement_days_late": working_days_between(ack_due, today) if overdue else
                (working_days_between(ack_due, date.fromisoformat(acked)) if late_ack else 0),
                "final_response_due": final_due.isoformat(), "final_response_sent_on": done,
                "working_days_since_received": working_days_between(rec, today),
                "working_days_left_for_final_response": working_days_between(today, final_due)}

    def linked(c):
        ln, dd = c["linked"], d()
        out = {"accounts": [{k: dd["accounts"][i][k] for k in ("account_id", "product", "currency", "status", "balance")} for i in ln["account_ids"]],
               "transactions": [dd["transactions"][i] for i in ln["transaction_ids"]],
               "cards": [{k: dd["cards"][i].get(k, "") for k in ("card_id", "customer_id", "masked_number", "status", "block_reason", "blocked_by",
                                                                 "blocked_at", "block_note")}
                         for i in ln["card_ids"]],
               "payments": [{"payment_id": p["payment_id"], "amount": p["amount"], "currency": p["currency"], "status": p["status"],
                             "created": p["created"], "timeline": p["timeline"],
                             "status_reports": [{"message_id": m["message_id"], "type": m["type"], "date": m["date"], "summary": m["summary"],
                                                 **m["key_fields"]} for m in p["messages"] if m["direction"] == "inbound"]}
                            for p in (dd["payments"][i] for i in ln["payment_ids"])],
               "payment_investigations": [{k: dd["investigations"][i][k] for k in ("investigation_id", "status", "type", "raised", "claim")}
                                          for i in ln["investigation_ids"]],
               "loans": [dd["loans"][i] for i in ln["loan_ids"]],
               "loan_applications": [{k: dd["applications"][i].get(k, "") for k in ("application_id", "status", "product", "amount", "currency",
                                                                                   "term_months", "received", "decision")}
                                     for i in ln["loan_application_ids"]]}
        return out

    @reg(app, "get", "/complaints", "list_complaints", "List complaints",
         "List complaints: complaint_id, customer, status (open, responded or closed), channel, received date, subject, the date the final response "
         "is due and whether the acknowledgement is overdue. Filter by status. Open complaints need a classification and a response.")
    def list_complaints(status: str = Query("", description="Only complaints with this status: open, responded or closed. Leave empty for all.")):
        rows = []
        for c in d()["complaints"].values():
            if status and c["status"] != status:
                continue
            dt = dates(c)
            rows.append({"complaint_id": c["complaint_id"], "customer_id": c["customer_id"], "customer_name": d()["customers"][c["customer_id"]]["name"],
                         "status": c["status"], "channel": c["channel"], "received": c["received"], "subject": c["subject"],
                         "final_response_due": dt["final_response_due"], "acknowledgement_overdue": dt["acknowledgement_overdue"]})
        rows.sort(key=lambda r: (r["received"], r["complaint_id"]))
        return listing(rows)

    @reg(app, "get", "/complaints/{complaint_id}", "get_complaint", "Get one complaint in full",
         "Read one complaint: the customer's own words, the channel, the date received, the dates the procedure sets (acknowledgement and final "
         "response due, whether the acknowledgement was late or never sent, working days left), the linked records read from the other systems "
         "(accounts, the transactions named, cards with the customer who holds each, payments with their timeline and the status reports received "
         "for them, investigations, loans and loan applications), the customer's earlier complaints "
         "with their outcome, and any saved classifications and response drafts. Read the procedure with get_complaints_procedure.")
    def get_complaint(complaint_id: str = cmp_p):
        c = cmp_or_404(complaint_id)
        cust = d()["customers"][c["customer_id"]]
        earlier = [{"complaint_id": x["complaint_id"], "subject": x["subject"], "received": x["received"], "status": x["status"],
                    "outcome": x["sent"]["outcome"] if x["sent"] else ""}
                   for x in d()["complaints"].values() if x["customer_id"] == c["customer_id"] and x["complaint_id"] != complaint_id]
        return {**{k: c[k] for k in ("complaint_id", "customer_id", "status", "channel", "subject", "customer_words")},
                "customer": {k: cust[k] for k in ("customer_id", "type", "name", "segment", "risk_rating")}, "dates": dates(c),
                "linked_records": linked(c), "earlier_complaints": earlier, "classifications": c["classifications"],
                "response_drafts": c["response_drafts"], "sent": c["sent"]}

    @reg(app, "get", "/procedure", "get_complaints_procedure", "Get the complaints procedure",
         "Read the bank's complaints procedure: the categories, the rule for severity (low, medium or high), the time limits (acknowledge within 2 working days, final response within 15 working "
         "days), what a response must contain, when redress applies and how much, the rule on declined loans, how vulnerable customers are handled "
         "and the customer's right to escalate to the ombudsman.")
    def get_complaints_procedure():
        return d()["complaints_procedure"]

    @reg(app, "get", "/complaints/{complaint_id}/as-received", "get_complaint_as_received", "Get a complaint as it was received",
         "Read one complaint as it reached the bank, and nothing worked out from it: its id and status, the customer's id and "
         "name, the channel, the date it was received and the text itself, an email with its header lines, a letter with the "
         "sender's address and date, or the note of a call or of a branch visit, in the customer's own words. It gives no "
         "category, no subject line of the bank's, no linked records and no dates worked out: read the customer's records "
         "and the dates for those. An id the system does not hold answers 404.")
    def get_complaint_as_received(complaint_id: str = cmp_p):
        c = cmp_or_404(complaint_id)
        cust = d()["customers"][c["customer_id"]]
        text = c.get("as_received") or as_received_text(c["channel"], cust["name"], cust.get("address", ""), c["received"],
                                                        c["customer_words"])
        return {"complaint_id": c["complaint_id"], "status": c["status"], "customer_id": c["customer_id"],
                "customer_name": cust["name"], "channel": c["channel"], "received": c["received"], "text": text}

    @reg(app, "get", "/customers/{customer_id}/records", "list_customer_records", "List the records of a customer",
         "List every record of one customer that a complaint can speak of, read from the bank's other systems, with nothing "
         "worked out from it: the accounts with their transactions of the last 90 days (each with its id, date, amount, "
         "direction, type, counterparty and narrative), the cards with the account, status, expiry and any block with who "
         "blocked it, when and its note, the payments with their timeline and the status reports received, the payment "
         "investigations, the loans, the loan applications with their decision, the customer's complaints with the outcome "
         "of any answered, and the contact history (calls, emails and branch notes). Read one record by its id with "
         "get_customer_record. An id the bank does not hold answers 404.")
    def list_customer_records(customer_id: str = Path(..., description="Customer id, for example CUS-1009.")):
        if customer_id not in d()["customers"]:
            raise not_found("customer", customer_id, "Read the complaint as it was received for the customer's id.")
        return customer_records(d(), customer_id, ctx.settings.bank_today)

    @reg(app, "get", "/records/{record_id}", "get_customer_record", "Get one record a complaint can speak of",
         "Read one record of a customer by its id, in the same form list_customer_records gives it: an account (ACC-) with its "
         "transactions of the last 90 days, a transaction (TXN-), a card (CRD-), a payment (PAY-), a payment investigation "
         "(INV-), a loan (LN-), a loan application (LAP-), a complaint (CMP-) or a contact note (CNT-). The answer names the "
         "kind of record and the customer it belongs to. An id the bank does not hold answers 404.")
    def get_customer_record(record_id: str = Path(..., description="The id of the record, for example TXN-100901-0019 or CRD-2004.")):
        kind = next((k for prefix, k in RECORD_KINDS if record_id.startswith(prefix)), "")
        dd = d()
        owner = ""
        if kind == "transaction" and record_id in dd["transactions"]:
            owner = dd["accounts"][dd["transactions"][record_id]["account_id"]]["customer_id"]
        else:
            coll = {"account": "accounts", "card": "cards", "payment": "payments", "payment investigation": "investigations",
                    "loan": "loans", "loan application": "applications", "complaint": "complaints", "contact": "contacts"}.get(kind)
            if coll and record_id in dd[coll]:
                owner = dd[coll][record_id]["customer_id"]
        if not owner:
            raise not_found("record", record_id, "Use list_customer_records to find the ids of a customer's records.")
        held = customer_records(dd, owner, ctx.settings.bank_today)
        if kind == "transaction":
            record = next(t for a in held["accounts"] for t in a["transactions"] if t["transaction_id"] == record_id) \
                if any(t["transaction_id"] == record_id for a in held["accounts"] for t in a["transactions"]) else \
                {k: dd["transactions"][record_id][k] for k in ("transaction_id", "date", "amount", "currency", "direction", "type",
                                                               "counterparty", "narrative")}
            record = {**record, "account_id": dd["transactions"][record_id]["account_id"]}
        else:
            key = {"account": ("accounts", "account_id"), "card": ("cards", "card_id"), "payment": ("payments", "payment_id"),
                   "payment investigation": ("payment_investigations", "investigation_id"), "loan": ("loans", "loan_id"),
                   "loan application": ("loan_applications", "application_id"), "complaint": ("complaints", "complaint_id"),
                   "contact": ("contacts", "contact_id")}[kind]
            record = next(x for x in held[key[0]] if x[key[1]] == record_id)
        return {"record_id": record_id, "kind": kind, "customer_id": owner, "record": record}

    @reg(app, "get", "/complaints/{complaint_id}/dates", "work_out_complaint_dates", "Work out the dates of a complaint",
         "Work out, for one complaint, the dates and the counts of working days the complaints procedure turns on, from the "
         "complaint's record and the bank date only: the date received, the date the acknowledgement was due and whether it "
         "was sent within the limit, late or not at all and by how many working days, the date the final response is due, "
         "the working days since receipt and the working days left. Each comes also as a plain sentence. Working days are "
         "Monday to Friday, and the day of receipt is not counted. Sums only: it decides nothing, saves nothing and changes "
         "nothing.")
    def work_out_complaint_dates(complaint_id: str = cmp_p):
        return complaint_dates(cmp_or_404(complaint_id), ctx.settings.bank_today)

    @reg(app, "get", "/complaints/{complaint_id}/redress-check", "check_complaint_redress", "Check a proposed redress",
         "Work out the sums of a redress proposed for one complaint and check them against the records and the complaints "
         "procedure: for each transaction named, whether it is an amount charged to an account of the customer, the entries "
         "on that account with the same date, amount and narrative, and any entry that already reversed one of them; the "
         "total of the refund (the entries taken more than once, less one and less any already reversed); whether the "
         "goodwill payment is within the procedure's limit; and whether the account to credit is the customer's. Each comes "
         "also as a plain sentence. Sums only: it decides nothing, saves nothing and changes nothing.")
    def check_complaint_redress(complaint_id: str = cmp_p,
                                transaction_ids: str = Query("", description="The ids of the transactions proposed for a refund, "
                                                                             "separated by commas. Empty for none."),
                                goodwill: float = Query(0.0, ge=0, allow_inf_nan=False, description="The goodwill payment proposed, in USD. 0 for none."),
                                account_id: str = Query("", description="The account of the customer to credit. Needed when "
                                                                        "anything is to be paid.")):
        c = cmp_or_404(complaint_id)
        ids = [i.strip() for i in transaction_ids.split(",") if i.strip()]
        return redress_check(d(), c, d()["complaints_procedure"], ids, goodwill, account_id.strip())

    @reg(app, "post", "/complaints/{complaint_id}/classification", "save_complaint_classification", "Save a complaint classification (draft)",
         "Save your classification of a complaint: category, severity, whether the customer may be vulnerable and why, and the priority. This is a "
         "draft: stored with who wrote it, a timestamp and a version number, earlier versions kept. Nothing is sent. Refused with 409 if the "
         "response was already sent.")
    def save_complaint_classification(body: Classification, complaint_id: str = cmp_p):
        c = cmp_or_404(complaint_id)
        if c["status"] != "open":
            raise conflict(f"Complaint {complaint_id} is already {c['status']}. Nothing was changed.")
        v = st.add_draft(c, "classifications", {k: val for k, val in body.model_dump().items() if k != "drafted_by"}, body.drafted_by)
        return {"applied": True, "kind": "draft", "complaint_status": c["status"], "draft": v}

    @reg(app, "post", "/complaints/{complaint_id}/response-draft", "save_complaint_response", "Save a complaint response (draft)",
         "Save your draft response to the customer, the outcome, any redress proposed (amount and the account to credit) and the log entry. This is a "
         "draft: stored with who wrote it, a timestamp and a version number, earlier versions kept. Nothing is sent and no money moves until "
         "send_complaint_response. A redress that pays back transactions names them in refund_transaction_ids; the rest of it is a goodwill "
         "payment. The redress is kept to the cent. Refused with 409 if the response was already sent, and with 422 if the redress is "
         "under one cent, if its account is not the customer's or is not in redress_currency, or if refund_transaction_ids names a "
         "transaction that is not on that account, names one twice, or comes to more than the redress.")
    def save_complaint_response(body: ResponseDraft, complaint_id: str = cmp_p):
        c = cmp_or_404(complaint_id)
        if c["status"] != "open":
            raise conflict(f"Complaint {complaint_id} is already {c['status']}. Nothing was changed.")
        if body.redress_amount > 0:
            acc = d()["accounts"].get(body.redress_account_id)
            if not acc or acc["customer_id"] != c["customer_id"]:
                raise HTTPException(422, "redress_account_id must be an account of this customer when redress_amount is above 0.")
            if round(body.redress_amount, 2) == 0:
                raise HTTPException(422, f"redress_amount is {body.redress_amount:g}, which is less than one cent. Nothing was saved.")
            if body.redress_currency.strip().upper() != acc["currency"]:
                raise HTTPException(422, f"redress_currency is {body.redress_currency}, and {body.redress_account_id} is held in "
                                         f"{acc['currency']}. Nothing was saved.")
            body.redress_amount, body.redress_currency = round(body.redress_amount, 2), acc["currency"]
        ids = body.refund_transaction_ids = [i.strip().upper() for i in body.refund_transaction_ids]
        rows = [d()["transactions"].get(i) for i in ids]
        for i, t in zip(ids, rows):
            if ids.count(i) > 1:
                raise HTTPException(422, f"refund_transaction_ids names {i} twice. Nothing was saved.")
            if not t or t["account_id"] != body.redress_account_id:
                raise HTTPException(422, f"refund_transaction_ids names {i}, which is not a transaction of redress_account_id. Nothing was saved.")
        refund = round(sum(t["amount"] for t in rows), 2)
        if refund > round(body.redress_amount, 2):
            raise HTTPException(422, f"The transactions of refund_transaction_ids come to {refund:,.2f}, more than redress_amount, "
                                     f"{body.redress_amount:,.2f}. Nothing was saved.")
        payload = {k: val for k, val in body.model_dump().items() if k != "drafted_by" and (k not in OPTIONAL_LISTS or val)}
        v = st.add_draft(c, "response_drafts", payload, body.drafted_by)
        return {"applied": True, "kind": "draft", "complaint_status": c["status"], "draft": v}

    @reg(app, "post", "/complaints/{complaint_id}/send", "send_complaint_response", "Send the response (change)",
         "Send the latest saved response to the customer and credit any redress to the named account. This is a change and needs the name of the "
         "person who approves. Each transaction the response names in refund_transaction_ids is paid back with an entry that names it, a fee as "
         "a refund of a fee, and the rest of the redress is one goodwill entry; redress_entries gives them all. Refused with 409, and nothing "
         "changes, if there is no saved response or if the response was already sent; if the goodwill payment is above the limit of the complaints "
         "procedure, USD 50.00; if a transaction it pays back was already paid back, was named by another answered complaint with redress, or is "
         "not an entry taken more than once; if it names no transaction and is the amount of one that this complaint names and that was already "
         "paid back; if the response, its log entry or what the redress is for names a card payment (CTX-) of the customer, or its chargeback "
         "(CBK-), that was already credited for the chargeback, refunded by a fraud case or named by another answered complaint with "
         "redress; and if the account is not open.")
    def send_complaint_response(body: SendBody, complaint_id: str = cmp_p):
        c = cmp_or_404(complaint_id)
        today = ctx.settings.bank_today.isoformat()
        with st.lock:
            if c["status"] != "open":
                raise conflict(f"Complaint {complaint_id} was already answered. Nothing was changed.")
            if not c["response_drafts"]:
                raise conflict(f"Complaint {complaint_id} has no saved response yet. Save one with save_complaint_response first. Nothing was changed.")
            draft = c["response_drafts"][-1]
            entries = []
            if draft["redress_amount"] > 0:
                sums, faults = redress_faults(d(), c, draft)
                if faults:
                    raise conflict(f"The redress of {complaint_id} cannot be paid under {d()['complaints_procedure']['procedure_id']}. "
                                   f"{' '.join(faults)} Nothing was changed.")
                acc = draft["redress_account_id"]
                for t in sums["refunds"]:
                    fee = d()["transactions"][t["transaction_id"]]["type"] == "fee"
                    entries.append(credit_account(st, acc, t["amount"], "fee_refund" if fee else "payment_refund",
                                                  f"Refund of {t['transaction_id']}, complaint {complaint_id}"))
                if sums["goodwill"] > 0:
                    entries.append(credit_account(st, acc, sums["goodwill"], "redress", f"Complaint redress {complaint_id}"))
            c["status"] = "responded"
            c["sent"] = {"sent_on": today, "approved_by": body.approved_by, "note": body.note, "outcome": draft["outcome"],
                         "response_text": draft["response_text"], "redress_amount": draft["redress_amount"],
                         "redress_currency": draft["redress_currency"], "redress_description": draft.get("redress_description", ""),
                         "redress_transaction_id": entries[0]["transaction_id"] if entries else "",
                         "redress_entries": [{k: e[k] for k in ("transaction_id", "amount", "type", "narrative")} for e in entries],
                         "log_entry": draft["log_entry"], "draft_version": draft["version"], "sent_at": now_iso()}
            st.save()
        return {"applied": True, "kind": "change", "complaint_id": complaint_id, "status": c["status"], "sent": c["sent"]}

    return app
