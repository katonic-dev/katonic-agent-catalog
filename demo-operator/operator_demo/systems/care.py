"""Care: complaints with their dates under the complaints code, the code itself, draft responses, and call-back requests."""

from __future__ import annotations

import re
from datetime import date, timedelta
from typing import Any, Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator, model_validator

from ..common import Ctx, ForgivingModel, conflict, listing, make_subapp, not_found, reg
from ..named import Name
from ..seed_care import (ACK_WORKING_DAYS, ANSWERED, CATEGORIES, CLOSED, CONTACT_DAYS, FINAL_DAYS, OMBUDSMAN, OMBUDSMAN_DAYS,
                         call_back)
from ..seed_common import MERIDIA_HOLIDAYS, MONTHS, add_working_days, days_between, long_date, usd, working_days_after
from ..seed_customer import VULNERABLE_PROCEDURE, account_whole, contacts_of, is_vulnerable
from ..store import now_iso

KEY = "care"
TITLE = "Care"
LINE = ("Complaints with every date the complaints code sets, the complaints code CC-1 to CC-9 with the public holidays, "
        "draft responses for the complaints officer, and call-back requests.")

DRAFT_SETS = ("response_drafts",)
MARK = Literal["recorded", "in time", "not yet due", "due today", "late", "applies", "disagree", "missing", "code silent",
               "not a complaint", "recorded as vulnerable"]
VULNERABLE = "recorded as vulnerable"
NOT_A_COMPLAINT = "not a complaint, for the care team"
# A proposal for a customer the customer record says is recorded as vulnerable names the operator's procedure for
# vulnerable customers, after the proposal's own words, so that a desk matching a proposal by its first words reads it
# as the same step.
WITH_PROCEDURE = ", with " + VULNERABLE_PROCEDURE
PROPOSALS = ("for the complaints officer to check and send", "for the senior complaints officer",
             "for the complaints officer, with a point the code does not cover", "not a complaint, for the care team")
PROPOSAL = Literal[PROPOSALS + tuple(p + WITH_PROCEDURE for p in PROPOSALS)]
NO_CATEGORY = ("", "-", "none", "no category", "not a complaint", "does not apply")


def _n(count: int, one: str, many: str | None = None) -> str:
    """A count with its word, in the singular for one: 1 working day, 2 working days, 1,200 days."""
    return f"{count:,} {one if count == 1 else (many or one + 's')}"


def _flat(text: str) -> str:
    return " ".join(str(text or "").strip().lower().replace("_", " ").replace("-", " ").split())


def _words(text: str) -> list[str]:
    return [w for w in "".join(c.lower() if c.isalnum() or c in "-+" else " " for c in text).split() if w]


def _clean_proposal(value, choices):
    """A proposal may arrive as it stands in a reply: with the word Proposal in front, or a full stop at the end."""
    if not isinstance(value, str):
        return value
    text = value.strip()
    if text.lower().startswith("proposal:"):
        text = text[len("proposal:"):].strip()
    text = text.rstrip(".").strip()
    for choice in choices:
        if _flat(choice) == _flat(text):
            return choice
    return text


def _category(value: Any) -> str:
    """A category as the code writes it, whatever the case, the hyphens or a clause number in front. Empty for none."""
    text = _flat(value)
    text = re.sub(r"^cc 2[:,]?\s*", "", text)
    if text in NO_CATEGORY:
        return ""
    for choice in CATEGORIES:
        if _flat(choice) == text:
            return choice
    return str(value).strip()


def _day(value: str | None, what: str) -> str | None:
    """A day sent as 2026-11-26 or as 26 Nov 2026, as 2026-11-26. None when nothing was sent. Refused when it is no date."""
    text = " ".join(str(value or "").split())
    if not text or text.lower() in ("none", "no", "-", "not acknowledged", "not given", "none given"):
        return None
    try:
        return date.fromisoformat(text[:10]).isoformat()
    except ValueError:
        pass
    hit = re.fullmatch(r"(\d{1,2}) ([A-Za-z]{3})[a-z]* (\d{4})", text)
    months = [m.lower() for m in MONTHS]
    if hit and hit.group(2).lower() in months:
        try:
            return date(int(hit.group(3)), months.index(hit.group(2).lower()) + 1, int(hit.group(1))).isoformat()
        except ValueError:
            pass
    raise HTTPException(422, f"{what} could not be read as a date: {text}. Send a date as 2026-11-26 or as 26 Nov 2026. "
                             "Nothing was worked out.")


def _plus(iso: str, days: int) -> str:
    return (date.fromisoformat(iso[:10]) + timedelta(days=days)).isoformat()


def holidays_passed_over(first: str, last: str) -> list[dict]:
    """The public holidays of Meridia after the first day, up to and including the last, that fall on a day of the working
    week: the ones a count of working days passes over. A holiday that falls on a weekend changes no count."""
    day, end, found = date.fromisoformat(first[:10]), date.fromisoformat(last[:10]), []
    while day < end:
        day += timedelta(days=1)
        if day.weekday() < 5 and (day.month, day.day) in MERIDIA_HOLIDAYS:
            found.append({"name": MERIDIA_HOLIDAYS[(day.month, day.day)], "date": day.isoformat()})
    return found


def deadlines(received: str, acknowledged: str | None, final_given: str | None, today: str, subject: str) -> dict:
    """Every date and count the complaints code sets for one day received. The day received is day 0."""
    # CC-3: the acknowledgement
    ack_due = add_working_days(received, ACK_WORKING_DAYS)
    over = None
    if acknowledged:
        elapsed, left, counted_to = working_days_after(received, acknowledged), None, acknowledged
        if acknowledged <= ack_due:
            status = "acknowledged in time"
            tail = (f"It was acknowledged on {long_date(acknowledged)}, {_n(elapsed, 'working day')} after the day received. "
                    + ("An acknowledgement on the second working day is in time. " if elapsed == ACK_WORKING_DAYS else "")
                    + "It was acknowledged in time and is not late.")
        else:
            status, over = "acknowledged late", working_days_after(ack_due, acknowledged)
            tail = (f"It was acknowledged on {long_date(acknowledged)}, {_n(elapsed, 'working day')} after the day received. "
                    f"That is {_n(over, 'working day')} after the last day: it was acknowledged late.")
    else:
        elapsed, counted_to = working_days_after(received, today), today
        gone = f"{_n(elapsed, 'working day')} {'has' if elapsed == 1 else 'have'} elapsed"
        if today < ack_due:
            status, left = "not yet due", working_days_after(today, ack_due)
            tail = (f"It is not acknowledged. On the operator date, {long_date(today)}, {gone} and {left} "
                    f"{'is' if left == 1 else 'are'} left. The acknowledgement is not yet due and is not late.")
        elif today == ack_due:
            status, left = "due today", 0
            tail = (f"It is not acknowledged. On the operator date, {long_date(today)}, {gone} and 0 are left. The "
                    "acknowledgement is due today. On the second working day it is still in time: it is not late.")
        else:
            status, left, over = "late", 0, working_days_after(ack_due, today)
            tail = (f"It is not acknowledged. On the operator date, {long_date(today)}, {gone}. The acknowledgement is late "
                    f"by {_n(over, 'working day')}.")
    passed = holidays_passed_over(received, max(ack_due, counted_to))
    passed_sentence = ("Public holidays passed over in the count: "
                       + ", ".join(f"{h['name']} ({long_date(h['date'])})" for h in passed) + "." if passed
                       else "No public holiday falls in the count.")
    ack = {"clause": "CC-3", "working_days_allowed": ACK_WORKING_DAYS, "last_day": ack_due, "acknowledged_on": acknowledged,
           "working_days_elapsed": elapsed, "working_days_left": left, "working_days_over": over,
           "holidays_passed_over": passed, "status": status,
           "sentence": (f"{subject} was received on {long_date(received)}. Under CC-3 it is acknowledged in writing within "
                        f"{ACK_WORKING_DAYS} working days after the day received, so the last day to acknowledge is "
                        f"{long_date(ack_due)}. {passed_sentence} {tail}")}

    # CC-4: the final response
    final_due = _plus(received, FINAL_DAYS)
    start = (f"Under CC-4 the final response is given within {FINAL_DAYS} days after the day received, weekends and public "
             f"holidays counted, so the last day is {long_date(final_due)}. ")
    f_over = None
    if final_given:
        f_elapsed, f_left = days_between(received, final_given), None
        if final_given <= final_due:
            f_status = "given in time"
            f_tail = (f"The final response was given on {long_date(final_given)}, {_n(f_elapsed, 'day')} after the day received. "
                      + (f"On day {FINAL_DAYS} it is in time. " if f_elapsed == FINAL_DAYS else "") + "It was given in time and is not late.")
        else:
            f_status, f_over = "given late", days_between(final_due, final_given)
            f_tail = (f"The final response was given on {long_date(final_given)}, {_n(f_elapsed, 'day')} after the day received. "
                      f"That is {_n(f_over, 'day')} after the last day: it was given late.")
    else:
        f_elapsed = days_between(received, today)
        f_left = max(0, FINAL_DAYS - f_elapsed)
        gone = f"{_n(f_elapsed, 'day')} {'has' if f_elapsed == 1 else 'have'} elapsed"
        if today < final_due:
            f_status = "not yet due"
            f_tail = (f"No final response has been given. On the operator date, {long_date(today)}, {gone} and {f_left} "
                      f"{'is' if f_left == 1 else 'are'} left. The final response is not yet due and is not late.")
        elif today == final_due:
            f_status = "due today"
            f_tail = (f"No final response has been given. On the operator date, {long_date(today)}, {gone} and 0 are left. "
                      f"The final response is due today. On day {FINAL_DAYS} it is due and not late.")
        else:
            f_status, f_over = "late", days_between(final_due, today)
            f_tail = (f"No final response has been given. On the operator date, {long_date(today)}, {gone}. The final "
                      f"response is late by {_n(f_over, 'day')}.")
    final = {"clause": "CC-4", "days_allowed": FINAL_DAYS, "last_day": final_due, "given_on": final_given,
             "days_elapsed": f_elapsed, "days_left": f_left, "days_over": f_over, "status": f_status, "sentence": start + f_tail}

    # CC-6: the ombudsman
    day_56 = _plus(received, OMBUDSMAN_DAYS)
    rule = (f"Under CC-6 the customer may go to the {OMBUDSMAN} once they have the final response, or from the day "
            f"{OMBUDSMAN_DAYS} days after the day received where no final response was given. ")
    if final_given and final_given <= day_56:
        first, why = final_given, f"The final response was given on {long_date(final_given)}, so the first day is that day. "
    elif final_given:
        first, why = day_56, (f"No final response was given by {long_date(day_56)}, the day {OMBUDSMAN_DAYS} days after the day "
                              "received, so the first day is that day. ")
    else:
        first, why = day_56, (f"No final response has been given, so the first day is {long_date(day_56)}, the day "
                              f"{OMBUDSMAN_DAYS} days after the day received. A final response given before then brings the "
                              "first day forward to the day it is given. ")
    may_now = today >= first
    now = ("On the operator date that day has not come." if today < first
           else "That day is the operator date: the customer may go from today." if today == first
           else f"That day has passed: on the operator date, {long_date(today)}, the customer may go to the ombudsman.")
    ombudsman = {"clause": "CC-6", "first_day": first, "day_56_after_the_day_received": day_56, "may_go_on_the_operator_date": may_now,
                 "sentence": rule + why + now}

    return {"operator_date": today, "day_received": received, "acknowledgement": ack, "final_response": final,
            "ombudsman": ombudsman,
            "sentence": ("The day received is day 0. Working days pass over the sixth and the seventh day of the week and the "
                         "public holidays of Meridia. The system counts these dates for any day received. It does not say "
                         "whether a record is a complaint under CC-1.")}


# ------------------------------------------------------------------ what is sent

class ResponseRow(ForgivingModel):
    point: str = Field(..., min_length=1, description="What the row is about, in a few words: the category, an entry of the "
                       "timeline with its date written as 3 Nov 2026, the acknowledgement, the final response, the ombudsman, "
                       "a clause of the complaints code, or a finding.")
    what_the_records_show: str = Field(..., min_length=1, description="What the complaint, the contacts and the system's dates "
                                       "show for this point, in one line. For the acknowledgement, the final response and the "
                                       "ombudsman: the system's sentence in full. Where nothing was found, say so in plain "
                                       "words, for example: no contact of that date is held on the account.")
    source: str = Field("-", description="Where the fact comes from: the id of the complaint, of a contact or of a bill, or the "
                        "clause of the complaints code. A hyphen when there is no source to name.")
    mark: MARK = Field(..., description="recorded for a fact as a record gives it. in time, not yet due, due today or late for "
                       "the acknowledgement and the final response, as the system's status says (acknowledged in time and "
                       "given in time are in time; acknowledged late and given late are late). applies for a clause that bears "
                       "on this complaint. disagree when two records say different things. missing when something the response "
                       "needs is not held. code silent when the complaints code does not cover the point. not a complaint when "
                       "the record is not a complaint under CC-1. recorded as vulnerable for the row that gives the customer "
                       "record's marker, on a complaint whose customer the record says is recorded as vulnerable, and on no other.")


class ComplaintResponseDraft(ForgivingModel):
    category: str = Field("", description="The main category under CC-2: billing, service quality, sales and contract, customer "
                          "service, or privacy. Leave empty, or send a hyphen, only where the record is not a complaint.")
    second_category: str = Field("", description="A second category under CC-2, from the same five, where the complaint has one. "
                                 "Leave empty where it has none.")
    rows: list[ResponseRow] = Field(..., min_length=1, description="The table of the draft, one row for each point, in this "
                                    "order: the category; one row for each entry of the timeline, by date; the acknowledgement; "
                                    "the final response; the ombudsman date; any clause that applies; any finding. Where the "
                                    "record is not a complaint, one row that says so. The same rows may be sent under the name "
                                    "timeline.")
    response: str = Field("", description="The draft response to the customer, as text. It holds what CC-5 asks for and leaves "
                          "the decision on a point as a line for the complaints officer to complete where the records do not "
                          "settle it. Leave empty where the record is not a complaint.")
    log_entry: str = Field("", description="The entry for the complaints log, as text. May be left empty.")
    proposal: PROPOSAL = Field(..., description="for the complaints officer to check and send: the usual case. for the senior "
                               "complaints officer: CC-8 applies. for the complaints officer, with a point the code does not "
                               "cover: the code is silent on something the customer asks for. not a complaint, for the care "
                               "team: the record is not a complaint under CC-1. Where the customer record says the customer is "
                               "recorded as vulnerable, the proposal is followed by: , with the operator's procedure for "
                               "vulnerable customers. Send the words without the word Proposal in front.")
    summary: str = Field("", description="The few lines of summary. May be left empty.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")

    @model_validator(mode="before")
    @classmethod
    def _other_names(cls, data: Any) -> Any:
        """The rows are also read under the name timeline, and the categories as a list."""
        if not isinstance(data, dict):
            return data
        out = dict(data)
        if "rows" not in out and isinstance(out.get("timeline"), list):
            out["rows"] = out["timeline"]
        cats = out.get("categories")
        if isinstance(cats, str):
            cats = [c for c in re.split(r"[,;]| and ", cats) if c.strip()] if _flat(cats) not in [_flat(c) for c in CATEGORIES] else [cats]
        if isinstance(cats, list):
            if cats and "category" not in out:
                out["category"] = cats[0]
            if len(cats) > 1 and "second_category" not in out:
                out["second_category"] = cats[1]
        return out

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return _clean_proposal(value, PROPOSAL.__args__)

    @field_validator("category", "second_category", mode="before")
    @classmethod
    def _text(cls, value):
        return "" if value is None else str(value)


class SendResponse(ForgivingModel):
    sent_by: Name = Field(..., min_length=1, description="The name of the complaints officer who sends the response. Required. "
                         "Never an agent.")
    draft_version: int | None = Field(None, ge=1, description="The version of the saved draft whose response is sent. The latest "
                                      "version when left out.")


class GivenOnComplaint(ForgivingModel):
    decided_by: Name = Field(..., min_length=1, description="The name of the complaints officer who decided. Required. Never an agent.")
    what_is_given: str = Field(..., min_length=1, description="What the complaints officer decided to give, in a sentence: a "
                               "refund of a charge billed in error, a credit, an apology in writing, a repair.")
    amount: float | None = Field(None, ge=0, description="The amount in USD, where money is given. Leave empty where none is.")
    clause: str = Field("", description="The clause of the complaints code the decision rests on, for example CC-9. May be left empty.")


class CallBackRequest(ForgivingModel):
    what_is_asked: str = Field(..., min_length=1, description="What the customer asks for, in the customer's own words. The only "
                               "field that is needed.")
    time_given: str = Field("none given", description="The time the customer gave for the call, as they said it, for example "
                            "after 17:00 on 30 Nov 2026. The words none given when the customer gave no time. Never a time the "
                            "customer did not say.")
    asked_by: str = Field("the customer", description="Who asked for the call back: the customer, or the name or role of "
                          "another person who asked for them.")
    about: str = Field("", description="The matter in a few words, for example a charge on a bill. May be left empty.")
    customer_id: str | None = Field(None, description="The customer's id, where a record gave it, for example CUS-1021.")
    account_id: str | None = Field(None, description="The account's id, where a record gave it.")
    line_id: str | None = Field(None, description="The line's id, where a record gave it.")
    bill_id: str | None = Field(None, description="The id of the bill the matter is about, where there is one.")
    drafted_by: str = Field("agent", description="Who noted the request. Free text.")

    @field_validator("time_given", mode="before")
    @classmethod
    def _no_time(cls, value):
        return "none given" if value is None or not str(value).strip() or str(value).strip() == "-" else value


# ------------------------------------------------------------------ the system

def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The care system of the simulated operator. It holds the complaints log, the complaints code as nine numbered clauses "
        "CC-1 to CC-9 with the four public holidays of Meridia, the draft responses saved for the complaints officer, and the "
        "requests that a member of the care team rings a customer. The system counts every date the code sets: the last day to "
        "acknowledge in working days, the last day for the final response, and the first day the customer may go to the "
        "ombudsman, each with a sentence. It does not read a complaint's words, does not sort a complaint and does not say "
        "whether a record is a complaint at all. The customer, the account, the line and the contact history come from the "
        "customer system at the time of the read. The words here are the operator's own and follow no public standard."))
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return ctx.settings.operator_today.isoformat()

    cmp_p = Path(..., description="The complaint's id, for example CMP-1501.")

    def complaint_or_404(complaint_id: str) -> dict:
        c = d()["cr_complaints"].get(complaint_id.strip().upper())
        if c is None:
            raise not_found("complaint", complaint_id, "The care system holds no complaint with that id. Nothing else was looked "
                            "up and nothing was saved.")
        return c

    def as_held(c: dict) -> dict:
        """The complaint as it is held, without the draft responses saved on it."""
        return {**{k: v for k, v in c.items() if k not in DRAFT_SETS},
                "drafts_on_file": {"complaint_responses": len(c.get("response_drafts", []))}}

    def its_deadlines(c: dict) -> dict:
        return deadlines(c["received"], c.get("acknowledged"), c.get("final_response_given"), today(), c["id"])

    def outside(c: dict) -> str:
        ext = c.get("external_body")
        if not ext:
            return f"The record of {c['id']} names no outside body."
        return (f"{c['id']} is with {ext['kind']}, the {ext['body']}, since {long_date(ext['date'])}, under the reference "
                f"{ext['reference']}. Under CC-7 the regulatory affairs team handles it from that day, and the care desk drafts "
                "nothing on it.")

    def short(c: dict) -> dict:
        """A complaint in the fields a reader of a list uses."""
        return {"id": c["id"], "status": c["status"], "received": c["received"], "channel": c["channel"], "about": c["about"],
                "line_id": c["line_id"], "acknowledged": c.get("acknowledged"), "final_response_given": c.get("final_response_given"),
                "closed": c.get("closed"), "with_an_outside_body": bool(c.get("external_body"))}

    def whole(c: dict) -> dict:
        acc_whole = account_whole(d(), c["account_id"]) if d().get("cu_accounts") is not None else None
        ln = d().get("cu_lines", {}).get(c["line_id"])
        since = _plus(today(), -CONTACT_DAYS)
        span = f"the {CONTACT_DAYS} days up to the operator date ({long_date(since)} to {long_date(today())})"
        if acc_whole is None:
            cust = acc = None
            contacts, lines_n = [], None
            people = (f"The customer system does not hold the account {c['account_id']}. The customer, the account, the line "
                      f"and the contact history of {c['id']} cannot be told from it.")
            contacts_sentence = f"The contact history cannot be told: the customer system does not hold the account {c['account_id']}."
        else:
            cust = acc_whole["customer"]
            acc = {k: v for k, v in acc_whole.items() if k not in ("customer", "lines", "line_count")}
            lines_n = acc_whole["line_count"]
            contacts = contacts_of(d(), c["account_id"], since)
            people = (f"{c['id']} was made by {cust['name']} ({cust['id']}) on the account {acc['id']}, about the line "
                      f"{c['line_id']}" + (f" ({ln['number']}, {ln['plan_name']})." if ln else ", which the customer system does not hold."))
            contacts_sentence = (f"Contacts on the account in {span}: {len(contacts)}. A contact exactly {CONTACT_DAYS} days "
                                 "before the operator date is listed." if contacts
                                 else f"No contact is held on the account in {span}.")
        earlier = sorted((o for o in d()["cr_complaints"].values()
                          if o["customer_id"] == c["customer_id"] and o["id"] != c["id"] and (o["received"], o["id"]) < (c["received"], c["id"])),
                         key=lambda o: (o["received"], o["id"]))
        earlier_sentence = (f"Earlier complaints by the same customer: {len(earlier)}. Each is given in short. The read of that "
                            "complaint gives it whole." if earlier else "The care system holds no earlier complaint by the same customer.")
        bills = c.get("bill_ids", [])
        return {**as_held(c),
                "added_by_the_operator": {
                    "operator_date": today(),
                    "people_sentence": people,
                    "customer": cust, "account": acc, "line": ln, "lines_on_the_account": lines_n,
                    "contact_history": {"first_day": since, "last_day": today(), "count": len(contacts), "items": contacts,
                                        "sentence": contacts_sentence},
                    "bills_sentence": (f"{c['id']} concerns {_n(len(bills), 'bill')}, given by id only: {', '.join(bills)}. "
                                       "The billing system holds the bill." if bills
                                       else f"The record of {c['id']} names no bill."),
                    "earlier_complaints": [short(o) for o in earlier],
                    "earlier_complaints_sentence": earlier_sentence,
                    "external_body_sentence": outside(c),
                    "deadlines": its_deadlines(c)}}

    # ------------------------------------------------------------ the complaints code
    @reg(app, "get", "/complaints-code", "get_complaints_code", "Get the complaints code CC-1 to CC-9 with the public holidays",
         "Read the complaints code, as nine numbered clauses in order, and the four public holidays of Meridia. Each clause "
         "gives its id (CC-1 to CC-9), a title, the clause as written, how it is judged (what the system counts for it and what "
         "is left to reading), the limit as a figure where the clause has one (2 working days for CC-3, 30 days for CC-4, 56 "
         "days for CC-6) and which way a value exactly on the limit falls: an acknowledgement on the second working day after "
         "the day received is in time; on day 30 the final response is due and not late; the customer may go to the ombudsman "
         "on the day 56 days after the day received. The answer also holds the five categories of CC-2, the holidays (each with "
         "its name, its day of the year, and its date in the operator's year and the year after), what a working day is, and a "
         "sentence on what the code does not speak of. The operation judges no complaint and counts no date: the read of a "
         "complaint gives its dates.")
    def get_complaints_code():
        clauses = list(d()["cr_code"].values())
        holidays = list(d()["cr_holidays"].values())
        return listing(clauses, categories=list(CATEGORIES), holidays=holidays, holiday_count=len(holidays),
                       working_day="A working day is any day that is not the sixth or the seventh day of the week and not a "
                                   "public holiday of Meridia. The day received is day 0.",
                       written_for="A complaint made to Larkstone Telecom by a customer, by any channel.",
                       sentence="The complaints code is the nine clauses CC-1 to CC-9 and nothing else. A matter that none of "
                                "the nine speaks of is for the complaints officer to decide.")

    # ------------------------------------------------------------ complaints
    @reg(app, "get", "/complaints", "search_complaints", "Search the complaints",
         "Find complaints in the complaints log. Three filters, all optional: words, a status (received, acknowledged, final "
         "response given, closed) and a customer's id. The words match any word, never all of them, over the complaint's id, "
         "the customer's id and name, the account, the line, the channel and the few words the log gives for the matter; they "
         "are not looked for in the customer's own text. With nothing sent every complaint is listed, oldest first. Each comes "
         "back as it is held (id, status, customer, account, line, who made it, channel, the day received, the day acknowledged "
         "and the day of the final response where there is one, the matter in a few words, the text as received, the bills it "
         "concerns by id, external_body where it has gone to an outside body, further letters, responses sent and what was "
         "given) and, under added_by_the_operator, the customer's name and the three dates of the complaints code in short: the "
         "last day and the status of the acknowledgement and of the final response, and the first day for the ombudsman. The "
         "read of one complaint gives the whole record with the account, the line, the contact history and the sentences. A "
         "search that finds nothing answers with an empty list and a sentence that says what was looked for. No saved draft is "
         "part of the list: drafts_on_file only counts them. It reads only.")
    def search_complaints(
            q: str | None = Query(None, description="Words to look for. Any word matches. Leave empty to list everything."),
            status: str | None = Query(None, description="Only complaints with this status: received, acknowledged, final response given or closed."),
            customer_id: str | None = Query(None, description="Only complaints by this customer, for example CUS-1021.")):
        words, want, who = _words(q or ""), _flat(status or ""), (customer_id or "").strip().upper()
        customers = d().get("cu_customers", {})
        items = []
        for c in sorted(d()["cr_complaints"].values(), key=lambda c: (c["received"], c["id"])):
            name = customers.get(c["customer_id"], {}).get("name")
            if want and _flat(c["status"]) != want:
                continue
            if who and c["customer_id"] != who:
                continue
            if words:
                hay = set(_words(" ".join(str(x or "") for x in (c["id"], c["customer_id"], name, c["account_id"], c["line_id"],
                                                                c["channel"], c["about"]))))
                if not hay & set(words):
                    continue
            dl = its_deadlines(c)
            items.append({**as_held(c), "added_by_the_operator": {
                "customer_name": name or "cannot be told: the customer system does not hold this customer",
                "acknowledgement": {"last_day": dl["acknowledgement"]["last_day"], "status": dl["acknowledgement"]["status"]},
                "final_response": {"last_day": dl["final_response"]["last_day"], "status": dl["final_response"]["status"]},
                "ombudsman_first_day": dl["ombudsman"]["first_day"]}})
        looked = "; ".join(x for x in (f"any of the words {', '.join(words)}" if words else "",
                                       f"status {want}" if want else "",
                                       f"customer {who}" if who else "") if x) or "every complaint"
        sentence = (f"Looked for: {looked}. Found {len(items)}." if items
                    else f"Looked for: {looked}. The care system holds no complaint that matches.")
        return listing(items, operator_date=today(), sentence=sentence)

    @reg(app, "get", "/complaints/{complaint_id}", "get_complaint",
         "Get one complaint with the customer, the contact history and every date of the complaints code",
         "Read one complaint, whole, in one call. First the complaint as it is held: id, status (received, acknowledged, final "
         "response given, closed), the customer, the account and the line by id, who made it, the channel, the day received, the "
         "day acknowledged if it was, the day of the final response if one was given, the matter in the few words of the log, "
         "the text as the customer wrote it, the bills it concerns by id only (the billing system holds a bill), external_body "
         "with the body, the date and its reference where the complaint has gone to the ombudsman or the regulator, any further "
         "letters, the responses a complaints officer sent and what a complaints officer decided to give. Then, under "
         "added_by_the_operator: the customer, the account and the line as the customer system holds them at the time of the "
         "read; contact_history, every contact on the account in the 180 days up to the operator date, each whole, oldest first "
         "(a contact exactly 180 days before is listed); earlier complaints by the same customer in short; a sentence on the "
         "outside body; and deadlines. Under deadlines, acknowledgement gives the last day to acknowledge (2 working days after "
         "the day received, which is day 0), the working days elapsed and left, the working days over where it is late, the "
         "public holidays passed over by name, a status (acknowledged in time, acknowledged late, not yet due, due today, late) "
         "and a sentence; final_response gives the last day (30 days after the day received, weekends and holidays counted), the "
         "days elapsed and left, a status (given in time, given late, not yet due, due today, late) and a sentence; ombudsman "
         "gives the first day the customer may go to the ombudsman and a sentence. An acknowledgement on the second working day "
         "is in time. On day 30 the final response is due and not late. Where the customer system does not hold the account, the "
         "customer, the account and the line are empty and a sentence says so. The system counts days. It does not read the "
         "complaint's text or a contact's note, does not sort the complaint, and does not say whether it is a complaint at all. "
         "Saved draft responses are not part of this read: drafts_on_file only counts them. An id the system does not hold "
         "answers 404 with the id written out.")
    def get_complaint(complaint_id: str = cmp_p):
        return whole(complaint_or_404(complaint_id))

    @reg(app, "get", "/complaint-deadlines", "calculate_complaint_deadlines", "Work out the dates of the complaints code for a day received",
         "Work out the dates the complaints code sets, for a day received that is sent. It saves nothing and looks up no "
         "complaint: it is for a case where the read of a complaint gave no dates. Send the day received, and where they are "
         "known the day acknowledged and the day the final response was given, each as 2026-11-26 or as 26 Nov 2026. The answer "
         "is the same as deadlines in the read of a complaint, counted for the operator date: acknowledgement (the last day, 2 "
         "working days after the day received, the working days elapsed and left, the working days over where late, the public "
         "holidays passed over by name, a status and a sentence), final_response (the last day, 30 days after the day received, "
         "the days elapsed and left, a status and a sentence) and ombudsman (the first day and a sentence). The day received is "
         "day 0. An acknowledgement on the second working day is in time. On day 30 the final response is due and not late. A "
         "value that is no date, a day received after the operator date, or a day acknowledged or a final response before the "
         "day received answers 422 with a sentence. The operation does not say whether anything is a complaint.")
    def calculate_complaint_deadlines(
            received: str = Query(..., description="The day the complaint was received, as 2026-11-26 or as 26 Nov 2026."),
            acknowledged: str | None = Query(None, description="The day it was acknowledged in writing. Leave empty where it was not."),
            final_response_given: str | None = Query(None, description="The day the final response was given. Leave empty where none was.")):
        got = _day(received, "The day received")
        if got is None:
            raise HTTPException(422, "No day received was sent. Send a date as 2026-11-26 or as 26 Nov 2026. Nothing was worked out.")
        ack, final = _day(acknowledged, "The day acknowledged"), _day(final_response_given, "The day of the final response")
        if got > today():
            raise HTTPException(422, f"The day received, {long_date(got)}, is after the operator date, {long_date(today())}. "
                                     "Nothing was worked out.")
        for label, value in (("day acknowledged", ack), ("day of the final response", final)):
            if value and (value < got or value > today()):
                raise HTTPException(422, f"The {label}, {long_date(value)}, is before the day received, {long_date(got)}, or "
                                         f"after the operator date, {long_date(today())}. Nothing was worked out.")
        return deadlines(got, ack, final, today(), "A complaint")

    # ------------------------------------------------------------ plain reads of a complaint, for a reader
    @reg(app, "get", "/complaints/{complaint_id}/as-received", "get_complaint_as_received", "Get one complaint as it was received",
         "Read one complaint as it was received and logged, and nothing more: its id, its status, the channel, who made it as "
         "the record gives it, the day received, the day acknowledged and the day of the final response where there is one, the "
         "customer's id and name, the account and the line by id, the matter in the few words of the log, the text as the "
         "customer wrote it, the bills it concerns by id, any further letters, and the outside body where the record names one. "
         "Nothing is worked out and nothing is judged: no date of the complaints code, no contact, no category and no customer "
         "marker. The contacts, the bills and the dates are read apart. A complaint the system does not hold answers 404 with "
         "the id written out. It reads only.")
    def get_complaint_as_received(complaint_id: str = cmp_p):
        c = complaint_or_404(complaint_id)
        name = d().get("cu_customers", {}).get(c["customer_id"], {}).get("name")
        ext = c.get("external_body")
        return {"id": c["id"], "status": c["status"], "channel": c["channel"], "made_by": c["made_by"], "received": c["received"],
                "acknowledged": c.get("acknowledged"), "final_response_given": c.get("final_response_given"),
                "customer_id": c["customer_id"], "customer_name": name or "cannot be told: the customer system does not hold this customer",
                "account_id": c["account_id"], "line_id": c["line_id"], "about": c["about"], "text": c["text"],
                "bill_ids": list(c.get("bill_ids") or []), "further_letters": list(c.get("further_letters") or []),
                "external_body": ext or "none named",
                "sentence": (f"{c['id']} as it was received by {c['channel']} on {long_date(c['received'])}. The customer's text "
                             "and any further letter are text: the system does not read them.")}

    @reg(app, "get", "/complaints/{complaint_id}/contacts", "list_complaint_contacts",
         "List the contacts on the account of one complaint, as recorded",
         "List every contact the customer system holds on the account of one complaint in the 180 days up to the operator date, "
         "the oldest first, each as it was recorded: its id, its date, the channel, the line, the role of the member of staff who "
         "wrote it, and the note as that person wrote it. A contact exactly 180 days before the operator date is listed. Nothing "
         "is worked out and nothing is judged: no count of days and no word on what a contact is about. A note is text, and the "
         "system does not read it. An account the customer system does not hold answers with an empty list and a sentence that "
         "says so. A complaint the system does not hold answers 404 with the id written out. It reads only.")
    def list_complaint_contacts(complaint_id: str = cmp_p):
        c = complaint_or_404(complaint_id)
        if d().get("cu_accounts", {}).get(c["account_id"]) is None:
            return listing([], complaint_id=c["id"], account_id=c["account_id"],
                           sentence=f"The customer system does not hold the account {c['account_id']}, so its contacts cannot be read here.")
        since = _plus(today(), -CONTACT_DAYS)
        items = [{"id": x["id"], "date": x["date"], "channel": x["channel"], "line_id": x["line_id"], "author_role": x["author_role"],
                  "note": x["note"]} for x in contacts_of(d(), c["account_id"], since)]
        span = f"from {long_date(since)} to {long_date(today())}"
        return listing(items, complaint_id=c["id"], account_id=c["account_id"],
                       sentence=(f"The contacts on the account {c['account_id']} {span}: {_n(len(items), 'contact')}, the oldest first."
                                 if items else f"No contact is held on the account {c['account_id']} {span}."))

    @reg(app, "get", "/complaints/{complaint_id}/bills", "list_complaint_bills", "List the bills one complaint names, with their lines",
         "List each bill the record of one complaint names, as the billing system holds it: its id, the account, the bill date, "
         "and every line with its number, its description and its amount in USD. Nothing is worked out and nothing is judged: no "
         "total, no tariff and no word on whether a line is right. A bill the billing system does not hold is given by its id with "
         "a sentence that says so. A complaint that names no bill answers with an empty list and a sentence. A complaint the "
         "system does not hold answers 404 with the id written out. It reads only.")
    def list_complaint_bills(complaint_id: str = cmp_p):
        c = complaint_or_404(complaint_id)
        held, items = d().get("bl_bills", {}), []
        for bid in c.get("bill_ids") or []:
            b = held.get(bid)
            if b is None:
                items.append({"id": bid, "sentence": f"The billing system does not hold the bill {bid}."})
                continue
            items.append({"id": b["id"], "account_id": b["account_id"], "bill_date": b["billDate"],
                          "lines": [{"line": ln["line"], "description": ln["description"], "amount": ln["amount"]} for ln in b["lines"]],
                          "sentence": f"{b['id']}, dated {long_date(b['billDate'])}, has {_n(len(b['lines']), 'line')}."})
        return listing(items, complaint_id=c["id"],
                       sentence=(f"{c['id']} names {_n(len(items), 'bill')}." if items else f"The record of {c['id']} names no bill."))

    # ------------------------------------------------------------ draft responses
    @reg(app, "get", "/complaints/{complaint_id}/responses", "list_complaint_responses", "List the draft responses saved on a complaint",
         "Read every draft response saved on one complaint, oldest first, each with its version number, who wrote it and when, "
         "the category and the second category, its rows (point, what the records show, source, mark), the response, the log "
         "entry, the proposal and the summary. A saved draft is somebody's proposal for the complaints officer. It is not a fact "
         "of the complaint, it was not sent to the customer, and it is no decision. With no draft saved the list is empty and a "
         "sentence says so. An id the system does not hold answers 404.")
    def list_complaint_responses(complaint_id: str = cmp_p):
        c = complaint_or_404(complaint_id)
        items = c.get("response_drafts", [])
        return listing(items, complaint_id=c["id"], sentence=(f"Draft responses saved on {c['id']}: {len(items)}." if items
                                                              else f"No draft response is saved on {c['id']}."))

    @reg(app, "post", "/complaints/{complaint_id}/responses", "save_complaint_response",
         "Save a draft response to a complaint for the complaints officer (draft)",
         "Save the draft on one complaint: the main category under CC-2 (billing, service quality, sales and contract, customer "
         "service, privacy) and a second where it has one; the rows of the table (point, what the records show, source, and a "
         "mark: recorded, in time, not yet due, due today, late, applies, disagree, missing, code silent, not a complaint); the "
         "response to the customer as text; the log entry; the proposal (for the complaints officer to check and send; for the "
         "senior complaints officer; for the complaints officer, with a point the code does not cover; not a complaint, for the "
         "care team; each followed by \", with the operator's procedure for vulnerable customers\" where the customer is recorded as "
         "vulnerable) and an optional summary. Where the record is not a complaint, the category and the response are left empty. "
         "This is a draft: stored with who wrote it, a time and a version number, with earlier versions kept. It changes nothing "
         "else: the status of the complaint stays as it was, nothing is sent to the customer, nothing is acknowledged and "
         "nothing is given. Refused with 409, and nothing saved, in three cases: the complaint is with an outside body (CC-7: the "
         "regulatory affairs team has it, and the refusal names the body and the date); a category is not one of the five of "
         "CC-2, which is also the case when the proposal treats the record as a complaint and no main category is sent; or the "
         "draft does not hold the customer record's marker as the record holds it: for a customer recorded as vulnerable, no row "
         "marked recorded as vulnerable or a proposal that does not name the operator's procedure for vulnerable customers, and "
         "for any other customer, such a row or such a proposal. The refusal names the row. A mark "
         "or a proposal that is not one of the fixed choices answers 422.")
    def save_complaint_response(body: ComplaintResponseDraft, complaint_id: str = cmp_p):
        c = complaint_or_404(complaint_id)
        if c.get("external_body"):
            raise conflict(f"{outside(c)} No draft response is saved on it. Nothing was saved.")
        main, second = _category(body.category), _category(body.second_category)
        five = ", ".join(CATEGORIES)
        wrong = [x for x in (main, second) if x and x not in CATEGORIES]
        if wrong:
            raise conflict(f"A category is one of the five of CC-2: {five}. Not one of them: {', '.join(wrong)}. Nothing was saved.")
        if not main and (second or body.proposal != NOT_A_COMPLAINT):
            raise conflict(f"A complaint has one main category under CC-2: {five}. No main category was sent. Only a record that "
                           "is not a complaint is saved without one. Nothing was saved.")
        if second == main:
            second = ""
        acc_whole = account_whole(d(), c["account_id"]) if d().get("cu_accounts") is not None else None
        cust = acc_whole["customer"] if acc_whole else None
        marked = [row.point for row in body.rows if row.mark == VULNERABLE]
        named = body.proposal.endswith(WITH_PROCEDURE)
        if cust and is_vulnerable(cust) and (not marked or not named):
            raise conflict(f"The customer record of {cust['id']} says the customer of {c['id']} is recorded as vulnerable, and the "
                           + ("draft holds no row marked recorded as vulnerable" if not marked else
                              "proposal does not name the operator's procedure for vulnerable customers") + ". The row of the "
                           "marker comes first, and the proposal names the procedure. Nothing was saved.")
        if (not cust or not is_vulnerable(cust)) and (marked or named):
            who = f"the customer record of {cust['id']}" if cust else "the customer system"
            raise conflict((f"The row \"{marked[0]}\" of the draft on {c['id']} is marked recorded as vulnerable" if marked else
                            f"The proposal of the draft on {c['id']} names the operator's procedure for vulnerable customers")
                           + f", and {who} does not record the customer as vulnerable. Only the operator's own record says so. "
                           "Nothing was saved.")
        payload = {"complaint_id": c["id"], "category": main or None, "second_category": second or None,
                   "rows": [row.model_dump() for row in body.rows], "response": body.response, "log_entry": body.log_entry,
                   "proposal": body.proposal, "summary": body.summary}
        v = st.add_draft(c, "response_drafts", payload, body.drafted_by)
        return {"applied": True, "kind": "draft", "complaint_id": c["id"], "draft": v,
                "message": (f"Response version {v['version']} is saved on {c['id']} as a draft for the complaints officer. Nothing "
                            "was sent to the customer and the complaint itself is unchanged.")}

    # ------------------------------------------------------------ the held changes
    def held_back(c: dict, doing: str) -> None:
        if c.get("external_body"):
            raise conflict(f"{outside(c)} {doing} Nothing was changed.")

    @reg(app, "post", "/complaints/{complaint_id}/responses/send", "send_complaint_response",
         "Record that a complaints officer sent the final response to a complaint (change)",
         "Record that the response of a saved draft was sent to the customer as the final response, by a named complaints "
         "officer. This is a change for a named person and is not for an agent. It sets the day of the final response to the "
         "operator date and the status to final response given, and keeps on the complaint which version was sent, by whom, on "
         "what day and the text. The version is the latest saved draft unless one is named. Refused with 409, and nothing "
         "changed, in four cases: the complaint is with an outside body (CC-7); a final response was already given; no draft is "
         "saved on the complaint, or the version named is not held; the draft holds no response text. Refused with 422 when no "
         "name is given. The operator is simulated: this record sends no letter and no email. It gives the customer nothing and "
         "changes no bill.")
    def send_complaint_response(body: SendResponse, complaint_id: str = cmp_p):
        c = complaint_or_404(complaint_id)
        held_back(c, "No response is sent on it by the care desk.")
        if c.get("final_response_given"):
            raise conflict(f"A final response was already given on {c['id']}, on {long_date(c['final_response_given'])}. Its "
                           f"status is {c['status']}. Nothing was changed.")
        drafts = c.get("response_drafts", [])
        if not drafts:
            raise conflict(f"No draft response is saved on {c['id']}, so there is nothing to send. Nothing was changed.")
        version = body.draft_version or drafts[-1]["version"]
        draft = next((v for v in drafts if v["version"] == version), None)
        if draft is None:
            raise conflict(f"{c['id']} holds {_n(len(drafts), 'draft response')}. It holds no version {version}. Nothing was changed.")
        if not draft["response"].strip():
            raise conflict(f"Version {version} of the draft on {c['id']} holds no response text. Its proposal is: "
                           f"{draft['proposal']}. Nothing was changed.")
        with st.lock:
            c["final_response_given"] = today()
            c["status"] = ANSWERED
            c["responses_sent"].append({"draft_version": version, "sent_by": body.sent_by.strip(), "role": "complaints officer",
                                        "sent_on": today(), "recorded_at": now_iso(), "response": draft["response"]})
            st.save()
        return {"applied": True, "kind": "change", "complaint_id": c["id"], "status": c["status"],
                "final_response_given": c["final_response_given"], "sent": c["responses_sent"][-1],
                "message": (f"The response of draft version {version} is recorded as the final response on {c['id']}, sent by "
                            f"{body.sent_by.strip()} on {long_date(today())}. No letter and no email left the simulated operator.")}

    @reg(app, "post", "/complaints/{complaint_id}/remedies", "record_complaint_remedy",
         "Record what a complaints officer decided to give on a complaint (change)",
         "Record what a named complaints officer decided to give on one complaint: what is given, in a sentence, the amount in "
         "USD where money is given, and the clause of the complaints code the decision rests on. This is a change for a named "
         "person and is not for an agent. It is kept on the complaint with the name and the operator date. Refused with 409, and "
         "nothing changed, in three cases: the complaint is with an outside body (CC-7); the complaint is closed; a clause is "
         "named that the code does not have. Refused with 422 when no name or nothing given is sent. It pays nothing, credits no "
         "bill and tells no customer: the billing team does that with its own tools. It reads no saved draft.")
    def record_complaint_remedy(body: GivenOnComplaint, complaint_id: str = cmp_p):
        c = complaint_or_404(complaint_id)
        held_back(c, "Nothing is decided on it by the care desk.")
        if c["status"] == CLOSED:
            raise conflict(f"{c['id']} is closed since {long_date(c['closed'])}. Nothing was changed.")
        clause = body.clause.strip().upper().replace(" ", "-")
        if clause and clause not in d()["cr_code"]:
            raise conflict(f"The complaints code has the nine clauses CC-1 to CC-9. It has no clause named: {body.clause.strip()}. "
                           "Nothing was changed.")
        with st.lock:
            given = {"number": len(c["remedies"]) + 1, "what_is_given": body.what_is_given.strip(), "amount": body.amount,
                     "amount_written": usd(body.amount) if body.amount is not None else None, "clause": clause or None,
                     "decided_by": body.decided_by.strip(), "role": "complaints officer", "decided_on": today(),
                     "recorded_at": now_iso()}
            c["remedies"].append(given)
            st.save()
        money = f", {given['amount_written']}" if given["amount_written"] else ""
        return {"applied": True, "kind": "change", "complaint_id": c["id"], "given": given,
                "message": (f"Recorded on {c['id']} as decided by {given['decided_by']} on {long_date(today())}: "
                            f"{given['what_is_given']}{money}. Nothing was paid and no bill was changed by this record.")}

    # ------------------------------------------------------------ call-back requests
    def call_back_whole(cb: dict) -> dict:
        customers, accounts, lines = d().get("cu_customers", {}), d().get("cu_accounts", {}), d().get("cu_lines", {})
        not_held = [f"{label} {value}" for label, value, held in (("customer", cb.get("customer_id"), customers),
                                                                  ("account", cb.get("account_id"), accounts),
                                                                  ("line", cb.get("line_id"), lines))
                    if value and value not in held]
        name = customers.get(cb.get("customer_id") or "", {}).get("name")
        return {**cb, "added_by_the_operator": {
            "customer_name": name,
            "time_sentence": (f"No time was given for the call. None is set by the system." if cb["time_given"] == "none given"
                              else f"The time the customer gave: {cb['time_given']}. The system books no call and promises no time."),
            "ids_sentence": ("The customer system does not hold: " + ", ".join(not_held) + ". The request is kept as it was sent."
                             if not_held else "Every id on the request that the customer system should hold is held.")}}

    @reg(app, "get", "/call-back-requests", "list_call_back_requests", "List the call-back requests",
         "List the requests that a member of the care team rings a customer, oldest first, each whole: id, status (requested), "
         "the day it was noted, who asked, the customer, the account, the line and the bill by id where they were given, the "
         "matter in a few words, what is asked in the customer's own words, the time the customer gave or the words none given, "
         "and who noted it. Under added_by_the_operator come the customer's name where the customer system holds the id, a "
         "sentence on the time and a sentence on any id the customer system does not hold. Two filters, both optional: words, "
         "which match any word over the ids, the matter and who asked, and a customer's id. A list that finds nothing answers "
         "with an empty list and a sentence. The system books no call and promises no time: the care team works the requests "
         "with its own tools. It reads only.")
    def list_call_back_requests(
            q: str | None = Query(None, description="Words to look for. Any word matches. Leave empty to list everything."),
            customer_id: str | None = Query(None, description="Only requests for this customer, for example CUS-1022.")):
        words, who = _words(q or ""), (customer_id or "").strip().upper()
        items = []
        for cb in sorted(d()["cr_call_backs"].values(), key=lambda cb: (cb["requested_on"], cb["id"])):
            if who and cb.get("customer_id") != who:
                continue
            if words:
                hay = set(_words(" ".join(str(cb.get(k) or "") for k in ("id", "customer_id", "account_id", "line_id", "bill_id",
                                                                         "about", "asked_by"))))
                if not hay & set(words):
                    continue
            items.append(call_back_whole(cb))
        looked = "; ".join(x for x in (f"any of the words {', '.join(words)}" if words else "",
                                       f"customer {who}" if who else "") if x) or "every call-back request"
        sentence = (f"Looked for: {looked}. Found {len(items)}." if items
                    else f"Looked for: {looked}. The care system holds no call-back request that matches.")
        return listing(items, sentence=sentence)

    @reg(app, "post", "/call-back-requests", "save_call_back_request", "Note a request that the care team rings a customer (draft)",
         "Store one request that a member of the care team rings a customer. Only what is asked is needed, in the customer's own "
         "words. The rest is optional: who asked, the matter in a few words, the customer, the account, the line and the bill by "
         "id where a record gave them, and the time the customer gave. Where the customer gave no time, the time is stored as "
         "none given: never send a time the customer did not say. The request gets an id of its own (CB- and a number) and the "
         "status requested, and it is stored with the operator date. It changes nothing else: no call is booked, no time is "
         "promised, nobody is told, and no bill, complaint or account is touched. The care team works the requests with its own "
         "tools. An id the customer system does not hold is kept as sent and a sentence in the answer says so. Refused with 422 "
         "when nothing asked is sent.")
    def save_call_back_request(body: CallBackRequest):
        def ident(value: str | None) -> str | None:
            return value.strip().upper() if value and value.strip() and value.strip() != "-" else None

        with st.lock:
            held = d()["cr_call_backs"]
            cid = st.next_free("call_back_request", 1811, held, lambda k: f"CB-{k}")
            held[cid] = {**call_back(cid, requested_on=today(), what_is_asked=body.what_is_asked.strip(),
                                     time_given=str(body.time_given).strip(), asked_by=body.asked_by.strip() or "the customer",
                                     about=body.about.strip(), customer_id=ident(body.customer_id), account_id=ident(body.account_id),
                                     line_id=ident(body.line_id), bill_id=ident(body.bill_id), noted_by=body.drafted_by or "agent"),
                         "noted_at": now_iso()}
            st.save()
        saved = call_back_whole(held[cid])
        time_part = ("No time was given, and none was set." if saved["time_given"] == "none given"
                     else f"The time the customer gave is kept as said: {saved['time_given']}.")
        return {"applied": True, "kind": "draft", "call_back_request_id": cid, "call_back_request": saved,
                "message": f"Call-back request {cid} is stored for the care team. {time_part} No call was booked and nothing else was changed."}

    return app
