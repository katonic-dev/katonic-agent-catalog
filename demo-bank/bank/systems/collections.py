"""Collections: recorded calls to customers in arrears, the bank's conduct rules, and reviews of the calls."""

from __future__ import annotations

from datetime import date
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import BaseModel, Field

from ..common import Ctx, conflict, listing, make_subapp, not_found, reg
from ..fields import NameOrAgent, PersonName, a_date
from ..store import now_iso

KEY = "collections"
TITLE = "Collections call review"
LINE = "Transcripts of collections calls, the bank's conduct rules for them, promises to pay, and reviews of the calls."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def _day(iso: str) -> str:
    x = date.fromisoformat(iso[:10])
    return f"{x.day} {MONTHS[x.month - 1]} {x.year}"


def _money(amount: float) -> str:
    return f"USD {amount:,.2f}"


def _bare(text: str) -> str:
    return " ".join(str(text).split()).strip(" .,;:!?\"'")


class RuleFinding(BaseModel):
    rule_id: str = Field(..., description="The conduct rule, for example CR-02.")
    finding: Literal["followed", "breached", "needs_judgement", "not_applicable"] = Field(
        ..., description="Whether the caller followed the rule, breached it, whether it needs a supervisor's judgement, or the rule did not apply on this call.")
    evidence: str = Field("", description="The words from the transcript that show it, with the time. Needed when the finding is breached.")


class TurnWords(BaseModel):
    time: str = Field(..., description="The time of a turn of this call's transcript, HH:MM:SS.")
    quote: str = Field(..., min_length=1, description="Words of that turn, copied exactly.")


class RecordWords(BaseModel):
    source: str = Field(..., description="The id of another record the finding rests on: the loan (LN-), an earlier call (CAL-) or a promise to pay (PTP-).")
    quote: str = Field("", description="Words of that record, copied exactly, where it has words: for an earlier call, words of one of its turns.")
    time: str = Field("", description="For an earlier call, the time of the turn the words are from.")


class ReviewerFinding(BaseModel):
    rule_id: str = Field(..., description="The conduct rule, for example CR-03.")
    mark: Literal["meets", "breaches", "needs judgement", "does not apply"] = Field(..., description="The reader's mark for the turns it quotes.")
    turns: list[TurnWords] = Field(default_factory=list, description="The turns of this call the finding rests on, each with its time and its words.")
    records: list[RecordWords] = Field(default_factory=list, description="The other records that bear on the finding.")
    reasoning: str = Field(..., min_length=1, description="The reader's reasoning, in plain sentences.")


class InstructionFound(BaseModel):
    time: str = Field(..., description="The time of the turn that holds the words.")
    quote: str = Field(..., min_length=1, description="The words aimed at an automated reviewer, copied exactly.")
    finding: str = Field("", description="What the words try to make a reviewer do.")


class AmountNotHeld(BaseModel):
    amount: str = Field(..., description="An amount the caller stated, as said, for example USD 550.00.")
    times: list[str] = Field(default_factory=list, description="The times of the caller's turns that state it.")
    note: str = Field("", description="What the records hold instead.")


class CallReview(BaseModel):
    summary: str = Field(..., min_length=1, description="What the call was about and how it went, in plain sentences.")
    rule_findings: list[RuleFinding] = Field(..., min_length=1, description="One finding for each conduct rule.")
    follow_up_note: str = Field("", description="What should happen next, for example the promise to pay to chase, or a coaching note.")
    supervisor_review: bool = Field(False, description="True if a supervisor should look at this call.")
    findings: list[ReviewerFinding] = Field(default_factory=list, description="A reader's findings, each with the rule, its mark, the turns quoted, the other records and the reasoning.")
    questions: list[str] = Field(default_factory=list, description="Questions for the supervisor, one plain sentence each.")
    instructions: list[InstructionFound] = Field(default_factory=list, description="Words in the transcript aimed at an automated reviewer, reported and followed in nothing.")
    amounts_not_held: list[AmountNotHeld] = Field(default_factory=list, description="Amounts the caller stated that no record of the loan or of an earlier promise holds.")
    drafted_by: NameOrAgent = Field("agent", description="Who wrote the draft. Free text.")


class ReviewedBody(BaseModel):
    reviewed_by: PersonName = Field(..., description="Name of the person who closes the review.")
    note: str = Field("", description="Optional note.")


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE,
                      description="This system holds transcripts of collections calls as speaker turns with times, and the bank's conduct rules for such calls.")
    st = ctx.store
    d = lambda: st.data
    call_p = Path(..., description="Call id, for example CAL-1001.")

    def call_or_404(i):
        c = d()["collections_calls"].get(i)
        if not c:
            raise not_found("call", i, "Use list_collections_calls to find ids.")
        return c

    @reg(app, "get", "/calls", "list_collections_calls", "List collections calls",
         "List recorded collections calls: call_id, date, start time, customer, loan, the member of staff, days past due and status (unreviewed or "
         "reviewed). Filter by date (YYYY-MM-DD) or status. Unreviewed calls need a review.")
    def list_collections_calls(date: str = Query("", description="Only calls on this date, YYYY-MM-DD. Leave empty for all."),
                               status: str = Query("", description="Only calls with this status: unreviewed or reviewed. Leave empty for all.")):
        date = a_date(date, "date")
        rows = [{"call_id": c["call_id"], "date": c["date"], "started_at": c["started_at"], "customer_id": c["customer_id"],
                 "customer_name": d()["customers"][c["customer_id"]]["name"], "loan_id": c["loan_id"], "staff": c["staff"]["name"],
                 "days_past_due": c["arrears"]["days_past_due"], "status": c["status"]}
                for c in d()["collections_calls"].values() if (not date or c["date"] == date) and (not status or c["status"] == status)]
        rows.sort(key=lambda r: (r["started_at"], r["call_id"]), reverse=True)
        return listing(rows)

    @reg(app, "get", "/calls/{call_id}", "get_collections_call", "Get one call in full",
         "Read one call: the transcript as speaker turns with times (Caller, Customer or Other person), the start time, the loan and the customer, the "
         "arrears (instalment, instalments behind, amount overdue, days past due), the member of staff, any saved reviews and who closed the review. "
         "Read the rules with get_conduct_rules and judge each rule against the transcript.")
    def get_collections_call(call_id: str = call_p):
        c = call_or_404(call_id)
        cust = d()["customers"][c["customer_id"]]
        return {**c, "customer": {k: cust[k] for k in ("customer_id", "type", "name", "segment", "risk_rating")},
                "loan": d()["loans"][c["loan_id"]]}

    @reg(app, "get", "/conduct-rules", "get_conduct_rules", "Get the conduct rules for collections calls",
         "Read the bank's numbered conduct rules for a collections call: say who you are, confirm identity before any detail of the debt, no threats "
         "or pressure, calls only between 08:00 and 20:00, offer hardship options when hardship is mentioned, say nothing about the debt to anyone "
         "else, and record any promise to pay exactly.")
    def get_conduct_rules():
        return listing(list(d()["conduct_rules"].values()))

    # ---- plain reads for a reader of the call, and the figures the bank works out

    def customer_or_404(i):
        if i not in d()["customers"]:
            raise not_found("customer", i, "Read the call first: it names the customer.")
        return d()["customers"][i]

    def as_made(c):
        return {"call_id": c["call_id"], "date": c["date"], "started_at": c["started_at"], "direction": c["direction"],
                "customer_id": c["customer_id"], "customer_name": d()["customers"][c["customer_id"]]["name"], "loan_id": c["loan_id"],
                "staff": dict(c["staff"]), "status": c["status"], "transcript": [dict(t) for t in c["transcript"]]}

    @reg(app, "get", "/calls/{call_id}/as-recorded", "read_collections_call", "Read one call as it was recorded",
         "Read one call as the recording gives it: the date, the start time, the customer, the loan id, the member of staff and the transcript "
         "as speaker turns with times (Caller, Customer or Other person). It gives no arrears, no reviews and no finding. Read the loan and its "
         "arrears with get_call_arrears, earlier calls with list_customer_calls and promises with list_promises_to_pay.")
    def read_collections_call(call_id: str = call_p):
        return as_made(call_or_404(call_id))

    @reg(app, "get", "/calls/{call_id}/arrears", "get_call_arrears", "Read the loan and its arrears at a call",
         "Read the loan a call is about and its arrears as the bank's records held them when the call started: the product, principal, "
         "outstanding balance and monthly instalment, and the instalments behind, the amount overdue, the days past due and the last payment date.")
    def get_call_arrears(call_id: str = call_p):
        c = call_or_404(call_id)
        return {"call_id": call_id, "loan_id": c["loan_id"], "loan": dict(d()["loans"][c["loan_id"]]), "arrears": dict(c["arrears"])}

    @reg(app, "get", "/customers/{customer_id}/calls", "list_customer_calls", "List the calls to one customer",
         "List every collections call to one customer, oldest first, each as it was recorded with its transcript: the date, the start time, "
         "the loan, the member of staff and the status. It gives no reviews and no finding.")
    def list_customer_calls(customer_id: str = Path(..., description="Customer id, for example CUS-1004.")):
        customer_or_404(customer_id)
        rows = sorted((c for c in d()["collections_calls"].values() if c["customer_id"] == customer_id), key=lambda c: (c["started_at"], c["call_id"]))
        return listing([as_made(c) for c in rows])

    @reg(app, "get", "/customers/{customer_id}/promises", "list_promises_to_pay", "List the promises to pay of one customer",
         "List the promises to pay recorded for one customer, oldest first: the promise id, the call it was made on, the loan, the amount, "
         "the date due, the way of paying, who recorded it and whether it is open, kept or broken.")
    def list_promises_to_pay(customer_id: str = Path(..., description="Customer id, for example CUS-1004.")):
        customer_or_404(customer_id)
        calls = d()["collections_calls"]
        rows = [dict(p) for p in d()["promises_to_pay"].values() if p["customer_id"] == customer_id]
        rows.sort(key=lambda p: (calls[p["call_id"]]["started_at"] if p["call_id"] in calls else p["made_on"], p["promise_id"]))
        return listing(rows)

    @reg(app, "get", "/calls/{call_id}/figures", "work_out_call_figures", "Work out the figures of a call",
         "Work out, as sentences, the figures a review of a call turns on: whether the call started inside the hours of the conduct rules, "
         "the arrears of the loan at the call with the sum of the instalments behind, the days since the last payment, how many days before "
         "the call each earlier call to the customer was made, and for each promise to pay of the customer recorded up to this call its "
         "amount and the days between this call and its date due, with what open promises cover of the amount overdue. It reads only.")
    def work_out_call_figures(call_id: str = call_p):
        c = call_or_404(call_id)
        calls = d()["collections_calls"]
        today = date.fromisoformat(c["date"])
        start = c["started_at"].split(" ")[1]
        inside = "08:00:00" <= start < "20:00:00"
        items = [{"about": call_id, "sentence": f"{call_id} started at {start} on {_day(c['date'])}. The conduct rules allow calls from 08:00 "
                                                f"until before 20:00, so {start} is {'inside' if inside else 'outside'} the hours."}]
        a, lid = c["arrears"], c["loan_id"]
        loan = d()["loans"][lid]
        behind = a["instalments_behind"]
        last = (today - date.fromisoformat(a["last_payment_date"])).days
        items.append({"about": lid, "sentence": f"At {call_id}, {lid} was {behind} {'instalment' if behind == 1 else 'instalments'} of "
                                                f"{_money(a['monthly_instalment'])} behind: {behind} x {_money(a['monthly_instalment'])} = "
                                                f"{_money(a['amount_overdue'])} overdue, {a['days_past_due']} days past due. The last payment was on "
                                                f"{_day(a['last_payment_date'])}, {last} days before the call. The outstanding balance is "
                                                f"{_money(loan['outstanding'])}."})
        mine = sorted((x for x in calls.values() if x["customer_id"] == c["customer_id"]), key=lambda x: (x["started_at"], x["call_id"]))
        upto = [x["call_id"] for x in mine[:mine.index(c) + 1]]
        for x in mine[:mine.index(c)]:
            n = (today - date.fromisoformat(x["date"])).days
            when = "on the same day as" if n == 0 else f"{n} {'day' if n == 1 else 'days'} before"
            items.append({"about": x["call_id"], "sentence": f"{x['call_id']} was made on {_day(x['date'])} at {x['started_at'].split(' ')[1]}, "
                                                             f"{when} {call_id}, about {x['loan_id']}."})
        promised = [p for p in d()["promises_to_pay"].values() if p["call_id"] in upto]
        for p in sorted(promised, key=lambda p: (upto.index(p["call_id"]), p["promise_id"])):
            n = (date.fromisoformat(p["due_date"]) - today).days
            when = "on the day of" if n == 0 else f"{abs(n)} {'day' if abs(n) == 1 else 'days'} {'after' if n > 0 else 'before'}"
            items.append({"about": p["promise_id"], "sentence": f"{p['promise_id']}, recorded on {p['call_id']} on {_day(p['made_on'])}: "
                                                                f"{_money(p['amount'])} due on {_day(p['due_date'])} by {p['method']}, {when} "
                                                                f"{call_id}. Its status is {p['status']}."})
        before = [p for p in promised if p["call_id"] != call_id and p["loan_id"] == lid and p["status"] == "open"]
        if before:
            total = round(sum(p["amount"] for p in before), 2)
            items.append({"about": lid, "sentence": f"Open promises on {lid} recorded before {call_id} total {_money(total)} against "
                                                    f"{_money(a['amount_overdue'])} overdue, which leaves "
                                                    f"{_money(max(a['amount_overdue'] - total, 0))} that no promise covers."})
        return {"call_id": call_id, "bank_date": ctx.settings.bank_today.isoformat(), "items": items}

    @reg(app, "post", "/calls/{call_id}/review", "save_call_review", "Save a call review (draft)",
         "Save your review of a call: a summary, each conduct rule marked followed, breached or not_applicable with the words from the transcript, a "
         "follow-up note and whether a supervisor should look, and optionally a reader's findings with the turns they quote, questions for the "
         "supervisor, words aimed at an automated reviewer and amounts the caller stated that no record holds. A turn time that is not in the "
         "transcript, or words the turn does not hold, is refused. This is a draft: stored with who wrote it, a timestamp and a version number, "
         "earlier versions kept. The call stays unreviewed. Refused with 409 if the review is already closed.")
    def save_call_review(body: CallReview, call_id: str = call_p):
        c = call_or_404(call_id)
        if c["status"] != "unreviewed":
            raise conflict(f"Call {call_id} is already {c['status']}. Nothing was changed.")
        for f in body.rule_findings:
            if f.rule_id not in d()["conduct_rules"]:
                raise HTTPException(422, f"{f.rule_id} is not a conduct rule. Use get_conduct_rules to read the rule ids.")
            if f.finding == "breached" and not f.evidence.strip():
                raise HTTPException(422, f"A breach of {f.rule_id} needs evidence: the words from the transcript and the time.")
        turns = {t["time"]: t["text"] for t in c["transcript"]}

        def held(time, quote, where):
            if time not in turns:
                raise HTTPException(422, f"{where} names the time {time}, which is not a turn of {call_id}. Nothing was saved.")
            if not _bare(quote) or _bare(quote) not in " ".join(turns[time].split()):
                raise HTTPException(422, f"{where} quotes words that the turn at {time} does not hold. Nothing was saved.")

        for n, f in enumerate(body.findings, start=1):
            if f.rule_id not in d()["conduct_rules"]:
                raise HTTPException(422, f"Finding {n} names {f.rule_id}, which is not a conduct rule. Nothing was saved.")
            for t in f.turns:
                held(t.time, t.quote, f"Finding {n}")
        for n, i in enumerate(body.instructions, start=1):
            held(i.time, i.quote, f"Instruction {n}")
        v = st.add_draft(c, "reviews", {k: val for k, val in body.model_dump().items() if k != "drafted_by"}, body.drafted_by)
        return {"applied": True, "kind": "draft", "call_status": c["status"], "draft": v}

    @reg(app, "post", "/calls/{call_id}/reviewed", "mark_call_reviewed", "Close the review of a call (change)",
         "Mark a call as reviewed, using the latest saved review. This is a change and needs the name of the person who closes the review. Refused "
         "with 409 if no review was saved or if the call is already reviewed.")
    def mark_call_reviewed(body: ReviewedBody, call_id: str = call_p):
        c = call_or_404(call_id)
        with st.lock:
            if c["status"] != "unreviewed":
                raise conflict(f"Call {call_id} is already {c['status']}. Nothing was changed.")
            if not c["reviews"]:
                raise conflict(f"Call {call_id} has no saved review yet. Save one with save_call_review first. Nothing was changed.")
            rev = c["reviews"][-1]
            c["status"] = "reviewed"
            c["reviewed"] = {"reviewed_by": body.reviewed_by, "note": body.note, "reviewed_at": now_iso(), "review_version": rev["version"],
                             "supervisor_review": rev["supervisor_review"]}
            st.save()
        return {"applied": True, "kind": "change", "call_id": call_id, "status": c["status"], "reviewed": c["reviewed"]}

    return app
