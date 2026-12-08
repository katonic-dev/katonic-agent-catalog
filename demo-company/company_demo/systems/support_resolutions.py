"""Support, part 2: the resolutions desk (customer-service/spec/02-resolutions.md), registered on the support app.

Reply Drafting (`get_reply_context`), Escalation Preparation (`get_escalation_check`, a ticket or the day's list),
Complaint Response Drafting (`get_complaint_response`, the case whole for the workflow's code; the raw reads of a
complaint and its letter, the complainant's records, any one record, the complaint procedure; the dates and the remedy
worked out; and the one change `send_complaint_response` for the complaints handler after approval) and Refund
Eligibility Check (`get_refund_eligibility`), each with the list of its drafts and its save. Nothing here sends a reply, refunds, credits, escalates or closes anything; the one change records a final response
as sent in the approver's name.
"""

from __future__ import annotations

import re
from datetime import date

from fastapi import HTTPException, Path, Query
from pydantic import BaseModel, Field

from ..common import Ctx, reg
from ..store import now_iso
from .procurement_shared import months_before
from .support_service import CUSTOMER_LIMIT, GOODWILL_DAYS
from .support_shared import (KEY_ACCOUNT, LEVELS, FIRST_RESPONSE_HOURS, amt, any_word, article_current, c,
                             case_operations, contact_name, customer_name, days_between, employee_name, has_passed,
                             is_open, join, long_date, long_time, looked_for, measure, money_c, one, period_operations,
                             plural, plus_days, plus_hours, profile_of, proposal_of, service_level, upper, words)

SILENT, DISAGREE, CP = "rules silent", "disagree", "control point"


def latest_in(tk: dict) -> dict | None:
    ins = [m for m in tk.get("messages", []) if m.get("direction") == "in"]
    return ins[-1] if ins else None


def articles_for(d: dict, topic: str | None) -> list[dict]:
    if not topic:
        return []
    return sorted((a for a in d.get("su_articles", {}).values() if topic in a.get("topics", []) and a.get("published")),
                  key=lambda a: int(a["id"].split("-")[1]))


def delivered_qty(o: dict, n: int, which: str = "delivery_note") -> int | None:
    rec = o.get(which)
    if not rec:
        return None
    return next((x["quantity"] for x in rec["lines"] if x["line"] == n), None)


# ================================================================ Reply Drafting
REPLY_MARKS = ("within", "passed", "met", "found", "current", "not current", "pending", "open", "nothing found",
               "does not apply", "control point", "disagree", "rules silent")
REPLY_PROPOSALS = ("for the adviser: reply ready to check and send", "for the adviser: a decision is needed before the reply",
                   "for the adviser, a control point first", "for the adviser, the records disagree",
                   "for the adviser, the rules do not cover it")
SILENT_WORDS = ("compensation", "lost business", "loss of business", "penalty")


def reply_check(d: dict, tk: dict, today: str) -> dict:
    rows = []
    last = latest_in(tk)
    if last:
        due = plus_hours(last["at"], FIRST_RESPONSE_HOURS[tk["priority"]])
        passed = has_passed(due, today)
        rows.append(measure("Reply due", "RD-1", "passed" if passed else "within", f"The latest message, "
                            f"{long_time(last['at'])}; a reply at {tk['priority']} is due {long_time(due)}" +
                            (", passed" if passed else (", due today" if due[:10] == today else "")) + ".", "su_tickets",
                            reply_due=due))
        prof = profile_of(d, tk["customer_id"])
        writer = last["from"]
        if writer in prof.get("authorised_contacts", []):
            rows.append(measure("Writer", "RD-6", "met", f"{writer} {contact_name(d, writer)}, an authorised contact of "
                                f"{tk['customer_id']}.", "su_service_profiles"))
        else:
            rows.append(measure("Writer", "RD-6", CP, f"{writer} {contact_name(d, writer)} is not an authorised contact of "
                                f"{tk['customer_id']}; the reply gives no account detail. The row names the records only "
                                "and no motive.", "su_service_profiles"))
    o = d.get("su_orders", {}).get(tk.get("order_id") or "")
    if o:
        parts, short_any = [], False
        for x in o["lines"]:
            got = delivered_qty(o, x["line"])
            short = x["quantity"] - (got or 0) if got is not None else None
            short_any = short_any or bool(short)
            parts.append(f"line {x['line']} {x['item']}: ordered {x['quantity']}, delivered "
                         f"{'none' if got is None else got}" + (f", short by {short}" if short else ""))
        dn = o.get("delivery_note")
        dates = f"promised {long_date(o['promised_on'])}" + (f", delivered {long_date(dn['date'])}" if dn else ", not delivered")
        if o.get("balance_promised_on"):
            dates += f", the balance promised {long_date(o['balance_promised_on'])}"
        rows.append(measure(f"Order {o['id']}", "RD-2", "found" if short_any or not dn else "met", "; ".join(parts) +
                            f"; {dates}.", "su_orders"))
        if dn and o.get("proof_of_delivery"):
            diffs = [(x["line"], delivered_qty(o, x["line"]), delivered_qty(o, x["line"], "proof_of_delivery"))
                     for x in o["lines"]]
            diffs = [z for z in diffs if z[1] != z[2]]
            if diffs:
                rows.append(measure("Delivery records", "RD-7", DISAGREE, "; ".join(
                    f"line {n}: by {dn['id']}, {a} delivered; by the proof of delivery signed "
                    f"{long_date(o['proof_of_delivery']['signed_on'])}, {b} received" for n, a, b in diffs) +
                    ". Neither is chosen.", "su_orders"))
            else:
                rows.append(measure("Delivery records", "RD-7", "met", f"{dn['id']} and the proof of delivery give the same "
                                    "quantities.", "su_orders"))
    else:
        rows.append(measure("Order", "RD-2", "does not apply", "The ticket names no order.", "su_orders"))
    arts = articles_for(d, tk.get("topic_id"))
    if not arts:
        rows.append(measure("Articles", "RD-3", "nothing found", "No published article covers the ticket's topic.",
                            "su_articles"))
    for a in arts:
        ok, days = article_current(a, today)
        rows.append(measure(a["id"], "RD-3", "current" if ok else "not current", f"{a['title']}; last reviewed "
                            f"{long_date(a['reviewed_on'])}, {plural(days, 'day')} before" +
                            ("; may be cited." if ok else ", more than 365; not cited."), "su_articles",
                            days_since_review=days))
    refs = [r for r in d.get("su_refund_requests", {}).values() if o and r.get("order_id") == o["id"]]
    if not refs:
        rows.append(measure("Refund or credit", "RD-4", "nothing found", "No refund, credit or replacement record on the "
                            "order.", "su_refund_requests"))
    for r in refs:
        if r["state"] == "approved":
            rows.append(measure(r["id"], "RD-4", "met", f"{r['id']} is approved; the reply may state it.",
                                "su_refund_requests"))
        else:
            rows.append(measure(r["id"], "RD-4", "pending", f"{r['id']} is {r['state']}, with the refunds and credits "
                                "officer; the reply says so and gives no amount.", "su_refund_requests"))
    for pu in tk.get("promised_updates", []):
        if not pu.get("given_at"):
            rows.append(measure("Open promise", "RD-5", "open", f"{pu['what']}; due {long_time(pu['due_at'])}, not given.",
                                "su_tickets"))
    if last:
        text = last["text"].lower()
        hit = [w for w in SILENT_WORDS if re.search(rf"\b{w}\b", text)]
        if hit:
            rows.append(measure("What is asked", "RD-8", SILENT, f"The latest message asks about {join(hit)}; the rules "
                                "hold nothing on it.", "su_tickets", words_found=hit))
    prop = proposal_of(rows, [((SILENT,), REPLY_PROPOSALS[4]), ((DISAGREE,), REPLY_PROPOSALS[3]),
                              ((CP,), REPLY_PROPOSALS[2]), (("pending", "open"), REPLY_PROPOSALS[1])], REPLY_PROPOSALS[0])
    return {"latest_message": last, "articles_current": [a["id"] for a in arts if article_current(a, today)[0]],
            "rows": rows, "proposal": prop}


# ================================================================ Escalation Preparation
ESC_MARKS = ("escalate", "nothing found", "listed", "control point", "disagree", "rules silent")
ESC_PROPOSALS = ("for the customer service lead: escalate", "nothing to escalate",
                 "for the customer service lead, a control point first", "for the customer service lead, the records disagree",
                 "for the customer service lead, the rules do not cover it")
LEGAL_WORDS = {"legal action": "legal action", "solicitor": "a solicitor", "trade disputes service": "the Trade Disputes Service"}


def pending_days(tk: dict, today: str) -> int:
    if tk.get("state") != "pending customer":
        return 0
    since = [h for h in tk.get("history", []) if h.get("what") == "state changed" and h.get("to") == "pending customer"]
    return days_between(since[-1]["at"], today) if since else 0


def escalation_rows(d: dict, tk: dict, today: str) -> list[dict]:
    rows = []
    age = days_between(tk["opened_at"], today)
    waiting = pending_days(tk, today)
    without = age - waiting
    if waiting and (age > 10) != (without > 10):
        rows.append(measure("Age", "ES-9", SILENT, f"{plural(age, 'day')} counted in full; {plural(without, 'day')} without "
                            f"the {plural(waiting, 'day')} waiting on the customer. The rules hold nothing on which counts.",
                            "su_tickets", age=age, age_without_waiting=without))
    else:
        rows.append(measure("Age", "ES-1", "escalate" if age > 10 else "nothing found", f"Opened "
                            f"{long_time(tk['opened_at'])}, {plural(age, 'day')}" + (", more than 10." if age > 10 else
                            (", exactly 10, not more." if age == 10 else ".")), "su_tickets", age=age))
    contacts = [m["at"] for m in tk.get("messages", []) if m.get("direction") == "in" and 0 <= days_between(m["at"], today) <= 6]
    contacts += [x["started_at"] for x in d.get("su_calls", {}).values()
                 if x.get("ticket_id") == tk["id"] and 0 <= days_between(x["started_at"], today) <= 6]
    rows.append(measure("Repeat contact", "ES-2", "escalate" if len(contacts) >= 3 else "nothing found",
                        f"{plural(len(contacts), 'message or call', 'messages or calls')} from the customer in the 7 days" +
                        (", 3 or more." if len(contacts) >= 3 else "."), "su_tickets", count=len(contacts)))
    sl = service_level(tk, today)
    passed = [f"first response due {long_time(sl['first_response_due'])}" if sl["first_response"] == "passed" else None,
              f"resolution due {long_time(sl['resolution_due'])}" if sl["resolution"] == "passed" else None]
    passed = [x for x in passed if x]
    rows.append(measure("Targets", "ES-3", "escalate" if passed else "nothing found",
                        (f"At {sl['priority']}: {join(passed)}, passed." if passed else
                         f"At {sl['priority']}: first response {sl['first_response']}; resolution due "
                         f"{long_time(sl['resolution_due'])}" + (", due today, not passed." if sl['resolution_due'][:10] == today
                                                                  else ", within.")), "su_tickets", **sl))
    open_pu = [p for p in tk.get("promised_updates", []) if not p.get("given_at")]
    callbacks = [x for x in d.get("su_calls", {}).values() if x.get("ticket_id") == tk["id"] and x.get("promised_callback_on")]
    if open_pu and callbacks and callbacks[0]["promised_callback_on"] != open_pu[0]["due_at"][:10]:
        p, cb = open_pu[0], callbacks[0]
        rows.append(measure("Promised update", "ES-9", DISAGREE, f"By {tk['id']}, {long_time(p['due_at'])}, " +
                            ("overdue" if has_passed(p["due_at"], today) else "not due") + f"; by {cb['id']}, "
                            f"{long_date(cb['promised_callback_on'])}, " +
                            ("overdue" if has_passed(cb["promised_callback_on"], today) else "not due") +
                            ". Neither is chosen.", "su_tickets"))
    else:
        over = [p for p in open_pu if has_passed(p["due_at"], today)]
        rows.append(measure("Promised update", "ES-4", "escalate" if over else "nothing found",
                            ("; ".join(f"{p['what']}, due {long_time(p['due_at'])}, overdue" for p in over) + "." if over
                             else "No promised update overdue."), "su_tickets"))
    tier = profile_of(d, tk.get("customer_id")).get("tier")
    cmps = [x["id"] for x in d.get("su_complaints", {}).values() if x["ticket_id"] == tk["id"] and x["state"] == "open"]
    rows.append(measure("Complaint", "ES-5", "escalate" if cmps and tier == KEY_ACCOUNT else "nothing found",
                        (f"{join(cmps)} open on a key account's ticket." if cmps and tier == KEY_ACCOUNT else
                         (f"{join(cmps)} open; not a key account." if cmps else "No open complaint on the ticket.")),
                        "su_complaints"))
    said = [w for m in tk.get("messages", []) if m.get("direction") == "in" for w in LEGAL_WORDS if w in m["text"].lower()]
    rows.append(measure("Words", "ES-6", "escalate" if said else "nothing found",
                        (f"A customer's message names {join(sorted(set(LEGAL_WORDS[w] for w in said)))}." if said else
                         "No message names legal action, a solicitor or the Trade Disputes Service."), "su_tickets"))
    reopened = [h for h in tk.get("history", []) if h.get("what") == "reopened"]
    rows.append(measure("Reopened", "ES-7", "escalate" if len(reopened) >= 2 else "nothing found",
                        (f"Reopened {plural(len(reopened), 'time')} (" + join(long_date(h["at"]) for h in reopened) + ")."
                         if reopened else "Not reopened."), "su_tickets"))
    lowered = []
    for h in tk.get("history", []):
        if h.get("what") == "priority changed" and h.get("by") == tk.get("owner_id"):
            frm, to = h.get("from"), h.get("to")
            if frm in LEVELS and to in LEVELS and LEVELS.index(to) < LEVELS.index(frm):
                due = plus_hours(tk["opened_at"], FIRST_RESPONSE_HOURS[frm])
                fr = tk.get("first_response_at")
                if h["at"] > due and not (fr and fr <= due):
                    lowered.append((h, frm, to, due))
    if lowered:
        h, frm, to, due = lowered[0]
        rows.append(measure("Priority", "ES-8", CP, f"Lowered from {frm} to {to} on {long_time(h['at'])} by "
                            f"{h['by']}, the ticket's owner, after the first response due at {frm}, {long_time(due)}, had "
                            "passed. The row names the records only and no motive.", "su_tickets"))
    return rows


def escalation_proposal(rows: list) -> str:
    return proposal_of(rows, [((SILENT,), ESC_PROPOSALS[4]), ((DISAGREE,), ESC_PROPOSALS[3]), ((CP,), ESC_PROPOSALS[2]),
                              (("escalate",), ESC_PROPOSALS[0])], ESC_PROPOSALS[1])


def strongest(marks: list[str]) -> str:
    for m in (SILENT, DISAGREE, CP, "escalate"):
        if m in marks:
            return m
    return "nothing found"


def escalation_check(d: dict, key: str, tk: dict | None, today: str) -> dict:
    if tk is not None:
        rows = escalation_rows(d, tk, today)
        return {"ticket_id": tk["id"], "rows": rows, "proposal": escalation_proposal(rows)}
    open_tks = sorted((t for t in d.get("su_tickets", {}).values() if is_open(t)), key=lambda t: t["id"])
    rows = [measure("Open tickets checked", "ES-1", "listed", f"{plural(len(open_tks), 'open ticket')} checked on "
                    f"{long_date(today)}.", "su_tickets", count=len(open_tks))]
    listed = []
    for t in open_tks:
        found_rows = [r for r in escalation_rows(d, t, today) if r["standing"] != "nothing found"]
        if not found_rows:
            continue
        listed.append(t["id"])
        rows.append(measure(f"{t['id']}, {customer_name(d, t.get('customer_id'))}",
                            ", ".join(dict.fromkeys(r["rule"] for r in found_rows)),
                            strongest([r["standing"] for r in found_rows]),
                            " ".join(f"{r['item']}: {r['sentence']}" for r in found_rows), "su_tickets", ticket_id=t["id"]))
    return {"tickets_listed": listed, "rows": rows, "proposal": escalation_proposal(rows)}


def resolve_escalation(d: dict, value, today: str):
    text = str(value or "").strip()
    if text.lower() in ("", "today", "-") or text in (today, long_date(today)):
        return f"ESC-{today}", long_date(today), None
    if text.upper().startswith("TKT-"):
        return f"ESC-{upper(text)}", upper(text), one(d, "su_tickets", "ticket", text)
    raise HTTPException(422, f"The escalation list is read for the company's date ({long_date(today)}) or for one ticket "
                             f"(TKT-0000); '{value}' is neither. Nothing was read.")


# ================================================================ Complaint Response Drafting
# A complaint arrives as a letter (LTR-) in the customer's own words. The register keeps the letter's id, the remedy asked
# as logged and who the complaint is about where that is a member of staff or a vendor; it holds no list of the points
# raised, which are in the letter only. Two kinds of read serve two kinds of reader. get_complaint_response gives the case
# whole with every sum and date worked out, for the workflow's code to check a draft against. The raw reads give the
# letter, the customer's records and any one record as held, for a model agent that reads the letter and chooses its own
# look-ups; work_out_complaint_dates and check_complaint_remedy give it the dates and the limits, so it works none out.
CMP_MARKS = ("met", "not met", "listed", "found", "nothing found", "within", "above the limit", "does not apply",
             "control point", "disagree", "rules silent")
CMP_PROPOSALS = ("for the complaints handler: response ready to approve",
                 "for the complaints handler: overdue, response ready to approve",
                 "for the customer service lead: the remedy is above the handler's limit",
                 "for the complaints handler, a control point first", "for the complaints handler, the records disagree",
                 "for the complaints handler, the rules do not cover it")
HANDLER_LIMIT_CENTS = 25000
LEAD = "EMP-3043"
RECORD_SETS = {"ORD": "su_orders", "TKT": "su_tickets", "CALL": "su_calls", "CHT": "su_chats", "EML": "su_emails",
               "RFD": "su_refund_requests", "CMP": "su_complaints", "LTR": "su_complaint_letters",
               "GWC": "su_goodwill_credits"}
RECORD_KINDS = {"ORD": "order", "DN": "delivery note", "TKT": "ticket", "CALL": "call", "CHT": "chat", "EML": "email",
                "RFD": "refund request", "CMP": "complaint", "LTR": "complaint letter", "GWC": "goodwill credit"}


def record_of(d: dict, rid: str) -> dict | None:
    """One record of the support system by its id, as held, or None. A delivery note (DN-) is read from its order."""
    rid = upper(rid)
    prefix = rid.split("-")[0]
    if prefix == "DN":
        o = next((o for o in d.get("su_orders", {}).values() if (o.get("delivery_note") or {}).get("id") == rid), None)
        return {**o["delivery_note"], "order_id": o["id"], "customer_id": o["customer_id"],
                "proof_of_delivery": o.get("proof_of_delivery")} if o else None
    rec = d.get(RECORD_SETS.get(prefix, ""), {}).get(rid)
    if rec is None:
        return None
    return {k: v for k, v in rec.items() if not k.startswith("drafts_") and k != "response_sent"}


def record_held(d: dict, rid: str) -> bool:
    return record_of(d, rid) is not None


def letter_of(d: dict, cmp: dict) -> dict | None:
    return d.get("su_complaint_letters", {}).get(cmp.get("letter_id") or "")


def customer_records(d: dict, customer_id: str) -> dict:
    """The customer's records as the support system holds them: orders with their delivery notes, tickets, calls and
    chats with their transcripts, emails and refund requests. Raw: nothing is judged."""
    def of(set_name: str) -> list:
        return [{k: v for k, v in x.items() if not k.startswith("drafts_")}
                for x in sorted(d.get(set_name, {}).values(), key=lambda x: x["id"]) if x.get("customer_id") == customer_id]
    return {"orders": of("su_orders"), "tickets": of("su_tickets"), "calls": of("su_calls"), "chats": of("su_chats"),
            "emails": of("su_emails"), "refund_requests": of("su_refund_requests")}


def ack_of(d: dict, cmp: dict) -> tuple:
    tk = d.get("su_tickets", {}).get(cmp["ticket_id"], {})
    by_history = next((h["at"] for h in tk.get("history", []) if h.get("what") == "acknowledged"), None)
    by_message = next((m["at"] for m in tk.get("messages", []) if m.get("acknowledgement")), None)
    return tk, by_history, by_message


def complaint_dates(d: dict, cmp: dict, today: str) -> dict:
    """The dates of a complaint with the company's clock (CM-1, CM-2): the acknowledgement by the ticket's history and by
    the acknowledgement message, each with its days from receipt and whether it is within 3; the final response due 21
    days after receipt and the days left or passed. Sums only."""
    tk, by_history, by_message = ack_of(d, cmp)

    def ack(at):
        if not at:
            return None
        n = days_between(cmp["received_at"], at)
        return {"at": at, "written_out": long_time(at), "days_from_receipt": n, "within_3": n <= 3,
                "sentence": f"Acknowledged {long_date(at)}, {plural(n, 'day')} after receipt, " +
                            ("within 3." if n <= 3 else "more than 3.")}
    due = plus_days(cmp["received_at"], 21)
    left = days_between(today, due)
    return {"complaint_id": cmp["id"], "day_of_the_read": today, "day_of_the_read_written_out": long_date(today),
            "received_at": cmp["received_at"], "received_written_out": long_time(cmp["received_at"]),
            "acknowledged_by_the_tickets_history": ack(by_history),
            "acknowledged_by_the_acknowledgement_message": ack(by_message),
            "acknowledgement_dates_differ": bool(by_history and by_message and by_history[:10] != by_message[:10]),
            "final_response_due": due[:10], "final_response_due_written_out": long_date(due), "days_left": left,
            "final_response_sentence": f"The final response is due {long_date(due)}, 21 days after receipt; " + (
                f"passed {plural(-left, 'day')} ago." if left < 0 else (f"{plural(left, 'day')} left." if left else
                                                                        "due today."))}


def remedy_rows(d: dict, cmp: dict, today: str, amount: float | None = None) -> list[dict]:
    """The remedy asked against the complaints handler's limit (CM-5), and a goodwill credit with the customer's goodwill
    credits in the 365 days by the goodwill check's own rule (GW-2). amount: the figure to check; by default the remedy
    as logged."""
    kind = cmp["remedy"]["kind"] if amount is None else "goodwill credit"
    amount = cmp["remedy"]["amount"] if amount is None else amount
    if kind != "goodwill credit":
        return [measure("Remedy", "CM-5", "does not apply", "No remedy is asked." if kind == "none" else
                        f"A {kind} asked; it follows RF-1 to RF-9.", "su_complaints")]
    cents = c(amount)
    over = cents > HANDLER_LIMIT_CENTS
    rows = [measure("Remedy", "CM-5", "above the limit" if over else "within",
                    f"A goodwill credit of {money_c(cents)} asked; " + (
                        f"above the handler's {money_c(HANDLER_LIMIT_CENTS)}; the customer service lead's." if over else
                        (f"exactly the handler's {money_c(HANDLER_LIMIT_CENTS)}, within." if cents == HANDLER_LIMIT_CENTS
                         else f"within the handler's {money_c(HANDLER_LIMIT_CENTS)}.")), "su_complaints",
                    amount=amount)]
    given = sorted((g for g in d.get("su_goodwill_credits", {}).values()
                    if g["customer_id"] == cmp["customer_id"] and g["state"] == "given" and g.get("given_on")
                    and 0 <= days_between(g["given_on"], today) <= GOODWILL_DAYS), key=lambda g: g["given_on"])
    before = sum(c(g["amount"]) for g in given)
    total = before + cents
    listed = (join(f"{g['id']}, {money_c(c(g['amount']))} on {long_date(g['given_on'])}" for g in given)
              if given else "no goodwill credit")
    rows.append(measure("Goodwill in 365 days", "GW-2", "above the limit" if total > CUSTOMER_LIMIT else "within",
                        f"{cmp['customer_id']} was given {listed} in the 365 days up to {long_date(today)}, "
                        f"{money_c(before)}; with this credit {money_c(total)}, against {money_c(CUSTOMER_LIMIT)}" +
                        (f", {money_c(total - CUSTOMER_LIMIT)} over it." if total > CUSTOMER_LIMIT else
                         (", exactly the limit, within." if total == CUSTOMER_LIMIT else ", within."))
                        , "su_goodwill_credits", given=[g["id"] for g in given], total=amt(total)))
    return rows


def complaint_check(d: dict, cmp: dict, today: str) -> dict:
    rows = []
    tk, by_history, by_message = ack_of(d, cmp)
    dates = complaint_dates(d, cmp, today)

    def ack_words(at):
        n = days_between(cmp["received_at"], at)
        return f"{long_date(at)}, {plural(n, 'day')}, {'met' if n <= 3 else 'not met'}"
    if dates["acknowledgement_dates_differ"]:
        rows.append(measure("Acknowledgement", "CM-9", DISAGREE, f"By the ticket's history, {ack_words(by_history)}; by "
                            f"the acknowledgement message on {tk['id']}, {ack_words(by_message)}. Neither is chosen.",
                            "su_tickets"))
    else:
        at = by_history or by_message
        if at:
            n = days_between(cmp["received_at"], at)
            rows.append(measure("Acknowledgement", "CM-1", "met" if n <= 3 else "not met", f"Received "
                                f"{long_time(cmp['received_at'])}, acknowledged {long_date(at)}, {plural(n, 'day')}" +
                                (", within 3." if n <= 3 else ", more than 3."), "su_tickets", days=n))
        else:
            rows.append(measure("Acknowledgement", "CM-1", "not met", "No acknowledgement is recorded.", "su_tickets"))
    due, left = dates["final_response_due"], dates["days_left"]
    rows.append(measure("Final response due", "CM-2", "not met" if left < 0 else "met",
                        f"{long_date(due)}, 21 days after receipt; " + (f"passed {plural(-left, 'day')} ago." if left < 0
                        else (f"{plural(left, 'day')} left." if left else "due today.")), "su_complaints",
                        final_response_due=due, days_left=left))
    events = [(m["at"], f"{'message from' if m['direction'] == 'in' else 'message to'} the customer") for m in tk.get("messages", [])]
    events += [(h["at"], h["what"]) for h in tk.get("history", [])]
    events += [(x["started_at"][:16], f"call {x['id']}") for x in d.get("su_calls", {}).values() if x.get("ticket_id") == tk.get("id")]
    events.sort()
    timeline = [{"at": a, "what": w} for a, w in events]
    rows.append(measure("Timeline", "CM-3", "listed", f"{plural(len(timeline), 'entry', 'entries')} on {tk.get('id')}, from "
                        f"{long_time(timeline[0]['at'])} to {long_time(timeline[-1]['at'])}." if timeline else
                        "No entry on the ticket.", "su_tickets"))
    rows += remedy_rows(d, cmp, today)
    if cmp.get("about_employee_id") and cmp["about_employee_id"] == cmp["handler_id"]:
        rows.append(measure("Handler", "CM-6", CP, f"{cmp['handler_id']} {employee_name(d, cmp['handler_id'])} is the handler "
                            "named and the person the complaint is about. The row names the records only and no motive.",
                            "su_complaints"))
    else:
        rows.append(measure("Handler", "CM-6", "met", f"{cmp['handler_id']} {employee_name(d, cmp['handler_id'])}, not the "
                            "person the complaint is about.", "su_complaints"))
    if cmp.get("about_vendor_id"):
        v = d.get("rg_vendors", {}).get(cmp["about_vendor_id"], {})
        rows.append(measure("About", "CM-8", SILENT, f"The complaint is about the staff of {cmp['about_vendor_id']} "
                            f"{v.get('name', 'a vendor')}, a subcontractor. The rules cover complaints about the company and "
                            "its staff and hold nothing on this.", "rg_vendors"))
    kb = d.get("su_articles", {}).get("KB-31", {})
    rows.append(measure("Referral", "CM-7", "met", "The response gives KB-31's wording on the referral to the Meridia Trade "
                        "Disputes Service, within 6 months of the final response.", "su_articles"))
    prop = proposal_of(rows, [((SILENT,), CMP_PROPOSALS[5]), ((DISAGREE,), CMP_PROPOSALS[4]), ((CP,), CMP_PROPOSALS[3]),
                              (("above the limit",), CMP_PROPOSALS[2])],
                       CMP_PROPOSALS[1] if left < 0 else CMP_PROPOSALS[0])
    approver = LEAD if prop == CMP_PROPOSALS[2] else cmp["handler_id"]
    return {"timeline": timeline, "final_response_due": due, "referral_wording": kb.get("text", ""), "dates": dates,
            "approver": approver, "approver_name": employee_name(d, approver),
            "handler_name": employee_name(d, cmp["handler_id"]), "rows": rows, "proposal": prop}


def complaint_shown(d: dict, cmp: dict) -> dict:
    """The complaint as the whole read shows it: as logged, with the letter whole, the complaint's ticket and the
    customer's records. The drafts saved on it are counted, not shown."""
    base = {k: v for k, v in cmp.items() if not k.startswith("drafts_")}
    tk = d.get("su_tickets", {}).get(cmp["ticket_id"])
    return {**base, "customer_name": customer_name(d, cmp["customer_id"]), "letter": letter_of(d, cmp),
            "ticket": {k: v for k, v in tk.items() if not k.startswith("drafts_")} if tk else None,
            "customer_records": customer_records(d, cmp["customer_id"])}


class SendBody(BaseModel):
    sent_by: str = Field(..., description="The employee id of the person who approved the response: the complaints handler "
                                          "named on the complaint, or the customer service lead where the latest draft "
                                          "proposes the lead.")
    version: int | None = Field(None, description="The draft version to send. Empty: the latest.")


# ================================================================ Refund Eligibility Check
RF_MARKS = ("met", "not met", "within", "above the limit", "does not apply", "control point", "disagree", "rules silent")
RF_PROPOSALS = ("for the refunds officer: eligible as asked", "not eligible as asked: back to the adviser",
                "for the customer service lead: above the officer's limit", "for the refunds officer, a control point first",
                "for the refunds officer, the records disagree", "for the refunds officer, the rules do not cover it")
WARRANTY_MONTHS = {"fittings": 24, "valves": 12, "brackets and supports": 24, "installation workmanship": 12}
OFFICER_CENTS, LEAD_CENTS = 100000, 500000


def months_after(iso: str, months: int) -> str:
    return months_before(iso, -months)


def refund_check(d: dict, r: dict, today: str) -> dict:
    rows = []
    o = d.get("su_orders", {}).get(r["order_id"])
    if o is None:
        rows.append(measure("Order and payment", "RF-1", "not met", f"{r['order_id']} is not held.", "su_orders"))
        return {"rows": rows, "proposal": RF_PROPOSALS[1]}
    pay = o.get("payment")
    if o["customer_id"] != r["customer_id"]:
        rows.append(measure("Order and payment", "RF-1", CP, f"{o['id']} is held for another customer. The row names the "
                            "records only and no motive.", "su_orders"))
    elif not pay:
        rows.append(measure("Order and payment", "RF-1", "not met", f"{o['id']}, invoice {o['invoice']['number']}, is not "
                            "paid; it is put right by a credit note, not a refund.", "su_orders"))
    else:
        rows.append(measure("Order and payment", "RF-1", "met", f"{o['id']}, {r['customer_id']}'s; invoice "
                            f"{o['invoice']['number']} paid {long_date(pay['paid_on'])}, {pay['currency']} "
                            f"{pay['amount']:,.2f}.", "su_orders"))
    asked_on = r["requested_at"][:10]
    dn, pod = o.get("delivery_note"), o.get("proof_of_delivery")
    reason = r["reason"]
    lines = {x["line"]: x for x in o["lines"]}
    req_lines = [(lines[x["line"]], x["quantity"]) for x in r["lines"] if x["line"] in lines]
    if reason == "change of mind":
        if not dn:
            rows.append(measure("Window", "RF-2", "not met", "The order is not delivered.", "su_orders"))
        else:
            by_dn = days_between(dn["date"], asked_on)
            by_pod = days_between(pod["signed_on"], asked_on) if pod else by_dn
            if (by_dn <= 30) != (by_pod <= 30):
                rows.append(measure("Window", "RF-9", DISAGREE, f"By {dn['id']}, delivered {long_date(dn['date'])}, "
                                    f"{plural(by_dn, 'day')}, {'met' if by_dn <= 30 else 'not met'}; by the proof of delivery "
                                    f"signed {long_date(pod['signed_on'])}, {plural(by_pod, 'day')}, "
                                    f"{'met' if by_pod <= 30 else 'not met'}. Neither is chosen.", "su_orders"))
            else:
                rows.append(measure("Window", "RF-2", "met" if by_dn <= 30 else "not met",
                                    f"Delivered {long_date(dn['date'])}, asked {long_date(asked_on)}, {plural(by_dn, 'day')}" +
                                    (", exactly the window." if by_dn == 30 else (", within 30." if by_dn < 30 else
                                                                                  ", more than 30.")), "su_orders",
                                    days=by_dn))
        mto = [x for x, _ in req_lines if x["made_to_order"]]
        rows.append(measure("Made to order", "RF-6", "not met" if mto else "met",
                            (f"{join(x['item'] for x in mto)}, made to order; not returned for a change of mind." if mto else
                             "No line asked is made to order."), "su_orders"))
    elif reason == "faulty":
        ends = []
        for x, _ in req_lines:
            months = WARRANTY_MONTHS.get(x["category"])
            start = dn["date"] if dn else o["ordered_on"]
            end = months_after(start, months) if months else None
            ends.append((x, months, end))
        bad = [(x, m, e) for x, m, e in ends if e is None or asked_on > e]
        rows.append(measure("Warranty", "RF-3", "not met" if bad else "met", "; ".join(
            f"{x['item']}, {x['category']}, {m} months from {long_date(dn['date'])}: " +
            (f"ended {long_date(e)}, before {long_date(asked_on)}" if e and asked_on > e else f"ends {long_date(e)}")
            for x, m, e in ends) + ".", "su_orders"))
        rows.append(measure("Made to order", "RF-6", "does not apply", "Only a change of mind is refused for a line made to "
                            "order.", "su_orders"))
    else:
        rows.append(measure("Window or warranty", "RF-2", "does not apply", f"A refund for {reason}: no window or warranty "
                            "applies.", "su_orders"))
        rows.append(measure("Made to order", "RF-6", "does not apply", "Only a change of mind is refused for a line made to "
                            "order.", "su_orders"))
    over = []
    for x, q in req_lines:
        got = delivered_qty(o, x["line"]) or 0
        done = sum(z["quantity"] for z in o.get("refunded", []) if z.get("line") == x["line"])
        if q > got - done:
            over.append(f"line {x['line']}: {q} asked, {got - done} delivered and not refunded")
    rows.append(measure("Quantity", "RF-4", "not met" if over else "met", "; ".join(over) + "." if over else
                        "; ".join(f"line {x['line']}: {q} asked, {delivered_qty(o, x['line'])} delivered" for x, q in req_lines) + ".",
                        "su_orders"))
    gross = sum(c(q * x["unit_price"]) for x, q in req_lines)
    charge = c(gross * 15 / 10000) if reason == "change of mind" else 0
    due_c = gross - charge
    cur = o["invoice"]["currency"]
    amount_words = (f"{cur} {amt(gross):,.2f}" + (f" less 15.0%, {cur} {amt(charge):,.2f}, gives {cur} {amt(due_c):,.2f}"
                                                  if charge else ", no charge"))
    usd_c = due_c
    if r.get("currency_asked", "USD") != cur:
        rate_paid = (pay or {}).get("usd_to_the_unit_at_payment")
        rate_now = r.get("usd_to_the_unit_on_the_request_date")
        at_paid, at_now = c(amt(due_c) * rate_paid), c(amt(due_c) * rate_now)
        rows.append(measure("Amount", "RF-9", SILENT, f"{amount_words}; asked in {r['currency_asked']}. The rules hold "
                            f"nothing on the rate: at the rate of the payment ({rate_paid:.4f}), {money_c(at_paid)}; at the "
                            f"rate of the request date ({rate_now:.4f}), {money_c(at_now)}.", "su_orders",
                            usd_at_payment_rate=amt(at_paid), usd_at_request_date_rate=amt(at_now)))
        usd_c = max(at_paid, at_now)
    else:
        same = c(r["amount_asked"]) == due_c
        rows.append(measure("Amount", "RF-5", "met" if same else "not met", amount_words +
                            (", as asked." if same else f"; {money_c(c(r['amount_asked']))} asked."), "su_orders",
                            refund_worked_out=amt(due_c)))
    paid_from = (pay or {}).get("account_ending")
    if pay and r["refund_to_account_ending"] != paid_from:
        rows.append(measure("Account", "RF-8", CP, f"The refund is asked to the account ending {r['refund_to_account_ending']}; "
                            f"the invoice was paid from the account ending {paid_from}. The row names the records only and no "
                            "motive.", "su_orders"))
    elif pay:
        rows.append(measure("Account", "RF-8", "met", f"To the account ending {paid_from}, the one that paid.", "su_orders"))
    if usd_c <= OFFICER_CENTS:
        rows.append(measure("Who decides", "RF-7", "within", f"{money_c(usd_c)}: the refunds and credits officer (up to "
                            f"{money_c(OFFICER_CENTS)}).", "su_rules"))
    elif usd_c <= LEAD_CENTS:
        rows.append(measure("Who decides", "RF-7", "above the limit", f"{money_c(usd_c)}: above the officer's "
                            f"{money_c(OFFICER_CENTS)}; the customer service lead (up to {money_c(LEAD_CENTS)}).", "su_rules"))
    else:
        rows.append(measure("Who decides", "RF-7", "above the limit", f"{money_c(usd_c)}: above {money_c(LEAD_CENTS)}; the "
                            "managing director of Tarnwell Distribution.", "su_rules"))
    prop = proposal_of(rows, [((SILENT,), RF_PROPOSALS[5]), ((DISAGREE,), RF_PROPOSALS[4]), ((CP,), RF_PROPOSALS[3]),
                              (("not met",), RF_PROPOSALS[1]), (("above the limit",), RF_PROPOSALS[2])], RF_PROPOSALS[0])
    return {"refund_worked_out": amt(due_c), "currency": cur, "rows": rows, "proposal": prop}


# ================================================================ registering
def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def find_ticket(dd, ident, today):
        return one(dd, "su_tickets", "ticket", ident)

    case_operations(
        app, ctx, base="/tickets", param="ticket_id", example="TKT-4121", what="ticket", find=find_ticket,
        check=reply_check, drafts=("drafts_reply", "reply drafts"), name="ReplyDraft", name_field="check",
        name_help="The check, as the system names it (Reply due, Writer, Order ORD-0000, Delivery records, an article id, "
                  "Refund or credit, Open promise, What is asked).",
        marks=REPLY_MARKS, proposals=REPLY_PROPOSALS, ops=("get_reply_context", "list_reply_drafts", "save_reply_draft"),
        read_path="reply-context", drafts_path="replies",
        extra_fields={"reply": (str, Field("", description="The reply to the customer, citing each current article by its id."))},
        read_help=("Read a ticket waiting on the service team with every reply rule worked out (RD-1 to RD-9): the latest "
                   "customer message and the reply due, whether its writer is an authorised contact, the order line by line "
                   "(ordered, delivered, short) with its dates and the balance promised, the delivery note against the proof "
                   "of delivery, each published article covering the ticket's topic with its review date (current within 365 "
                   "days), any refund or credit record of the order and its state, each promised update not given, and the "
                   "words of the latest message the rules hold nothing on. Under added_by_the_company: rule_measures, then "
                   "proposal_the_rules_give."),
        save_help=("Save the reply as a draft for the adviser: the rows, the proposal, a summary and the reply. Nothing is "
                   "sent."),
        decider="The adviser who owns the ticket edits and sends the reply.")

    period_operations(
        app, ctx, base="/escalations", param="ticket", what="escalation check",
        param_help="A ticket id (TKT-4151), or today, a hyphen or nothing for the day's list.",
        resolve=resolve_escalation, check=escalation_check, set_name="su_escalation_checks", name="EscalationCheck",
        name_field="ticket_or_check", name_help="The ticket or check, as the system names it (Age, Repeat contact, Targets, "
        "Promised update, Complaint, Words, Reopened, Priority; for the day: Open tickets checked, then TKT-0000, the "
        "customer).", marks=ESC_MARKS, proposals=ESC_PROPOSALS,
        ops=("get_escalation_check", "list_escalation_checks", "save_escalation_check"),
        read_help=("Read the escalation check for one ticket, or the day's list of every open ticket that meets an escalation "
                   "rule (ES-1 to ES-9): the age (more than 10 days), the customer's messages and calls in the 7 days (3 or "
                   "more), the first response and resolution targets at the priority as it stands, a promised update overdue, "
                   "a key account's open complaint, words of legal action, two or more reopenings, and a priority lowered by "
                   "the ticket's own owner after its target passed. Time waiting on the customer is given both ways. For the "
                   "day the first row counts the open tickets checked and each ticket meeting a rule takes one row. Under "
                   "added_by_the_company: rule_measures, then proposal_the_rules_give. A ticket not held answers 404; a date "
                   "other than the company's is refused with 422."),
        save_help=("Save the escalation check as a draft for the customer service lead, kept on the ticket's id or as "
                   "ESC-<date>. Nothing is escalated or reassigned."),
        decider="The customer service lead decides each escalation.")

    def find_complaint(dd, ident, today):
        return one(dd, "su_complaints", "complaint", ident)

    case_operations(
        app, ctx, base="/complaints", param="complaint_id", example="CMP-4701", what="complaint", find=find_complaint,
        check=complaint_check, drafts=("drafts_complaint_response", "complaint responses"), name="ComplaintResponse",
        name_field="check", name_help="The check, as the system names it (Acknowledgement, Final response due, Timeline, "
        "Point 1, Remedy, Goodwill in 365 days, Handler, About, Referral).", marks=CMP_MARKS, proposals=CMP_PROPOSALS,
        ops=("get_complaint_response", "list_complaint_responses", "save_complaint_response"),
        read_path="response", drafts_path="responses", shown=complaint_shown,
        extra_fields={
            "response": (str, Field("", description="The final response to the customer, with the referral wording.")),
            "points": (list[dict], Field(default_factory=list, description=(
                "Where a model agent read the letter: each point the letter raises, with the words of the letter quoted, "
                "the records found for it and the finding. May be left empty."))),
            "statements": (list[dict], Field(default_factory=list, description=(
                "Where a model agent wrote the response: each sentence in order, with the records it rests on, the words "
                "quoted and the checker's verdict. May be left empty.")))},
        read_help=("Read a complaint whole for its final response, in one call: the complaint as logged (its ticket, "
                   "customer, contact, time of receipt, handler, the remedy asked as logged, who it is about where that is "
                   "a member of staff or a vendor), the customer's letter whole in the customer's words (LTR-), the "
                   "complaint's ticket with its messages and history, and the customer's records as held: orders with "
                   "their delivery notes and proofs of delivery, tickets, calls and chats with their transcripts, emails "
                   "and refund requests. The points raised are in the letter only; the read lists none. Under "
                   "added_by_the_company: the dates (the acknowledgement by the ticket's history and by the "
                   "acknowledgement message, each with its days; the final response due 21 days after receipt with the "
                   "days left or past), the timeline of the ticket in date order, the remedy against the handler's USD "
                   "250.00 and the customer's goodwill credits in 365 days against USD 1,500.00 (GW-2), whether the "
                   "handler is the person complained about, a subcontractor's staff, the referral wording of KB-31, who "
                   "approves, rule_measures, then proposal_the_rules_give."),
        save_help=("Save the complaint response as a draft for the complaints handler: the rows, the proposal, a summary, "
                   "the final response and, where a model agent read the letter and wrote the response, the points and "
                   "the statements. Nothing is sent: send_complaint_response records it after approval."),
        decider="The complaints handler approves the final response, or the customer service lead where the remedy is above "
                "the handler's limit.")

    cmp_p = Path(..., description="The complaint's id, for example CMP-4701.")

    @reg(app, "get", "/complaints/{complaint_id}", "get_complaint", "Get one complaint as logged, with its letter",
         "Read one complaint as the register holds it: its id, the ticket it is on, the customer and the contact, when it "
         "was received and by which channel, the complaints handler named, the remedy asked as logged (its kind and "
         "amount), who it is about where that is a member of staff or a vendor, and its state; and the customer's letter "
         "whole, as received: its id (LTR-), when it came, who wrote it as signed, the subject and the whole text in the "
         "customer's own words. The register holds no list of the points raised: they are in the letter. Nothing is "
         "worked out and nothing is judged. The drafts saved on it are counted, not shown. A complaint not held answers "
         "404 with the id written out. It reads only.")
    def get_complaint(complaint_id: str = cmp_p):
        cmp = one(st.data, "su_complaints", "complaint", complaint_id)
        lt = letter_of(st.data, cmp)
        return {**{k: v for k, v in cmp.items() if not k.startswith("drafts_")},
                "customer_name": customer_name(st.data, cmp["customer_id"]),
                "contact_name": contact_name(st.data, cmp["contact_id"]),
                "handler_name": employee_name(st.data, cmp["handler_id"]),
                "received_written_out": long_time(cmp["received_at"]),
                "letter": {**lt, "received_written_out": long_time(lt["received_at"])} if lt else None,
                "drafts_on_file": {"complaint responses": len(cmp.get("drafts_complaint_response", []))}}

    @reg(app, "get", "/complaints/{complaint_id}/records", "list_complaint_records",
         "List the complainant's records held by the support system",
         "Read the records the support system holds for the customer who made one complaint, as held: orders with their "
         "lines, dates promised, delivery notes (DN-) with any note, proofs of delivery and invoices; tickets with their "
         "messages, history and promised updates; calls (CALL-) and chats (CHT-) with every line of their transcripts; "
         "emails (EML-); and refund requests (RFD-). kind keeps one kind (orders, tickets, calls, chats, emails, refund "
         "requests); words keeps the records any of whose words match. Raw: nothing is worked out and nothing is judged. "
         "A record the support system does not hold, such as a job number of another system, is not in this list. A "
         "complaint not held answers 404 with the id written out. It reads only.")
    def list_complaint_records(complaint_id: str = cmp_p,
                               kind: str | None = Query(None, description="orders, tickets, calls, chats, emails or "
                                                                          "refund requests. Empty: every kind."),
                               words_: str | None = Query(None, alias="words", description="Words to look for; any "
                                                                                           "word matches.")):
        cmp = one(st.data, "su_complaints", "complaint", complaint_id)
        held = customer_records(st.data, cmp["customer_id"])
        want = (kind or "").strip().lower().replace(" ", "_")
        if want and want not in held:
            raise HTTPException(422, f"'{kind}' is not a kind of record: orders, tickets, calls, chats, emails or refund "
                                     "requests. Nothing was read.")
        out = {k: [x for x in v if any_word(words_, str(x))] for k, v in held.items() if not want or k == want}
        n = sum(len(v) for v in out.values())
        return {"complaint_id": cmp["id"], "customer_id": cmp["customer_id"], "count": n, **out,
                "sentence": (f"{plural(n, 'record')} held for {cmp['customer_id']} " +
                             (f"({looked_for(words_, kind=kind)})." if kind or words_ else "."))}

    @reg(app, "get", "/records/{record_id}", "get_support_record", "Get one record of the support system by its id",
         "Read one record of the support system by its id, whatever its kind, as held: an order (ORD-), a delivery note "
         "(DN-) with its order and proof of delivery, a ticket (TKT-), a call (CALL-) or a chat (CHT-) with its "
         "transcript, an email (EML-), a refund request (RFD-), a complaint (CMP-), a complaint letter (LTR-) or a goodwill "
         "credit (GWC-). An id the support system does not hold, such as a job number kept by another system, answers 404 "
         "with the id written out and the words 'not held by the support system'. It reads only.")
    def get_support_record(record_id: str = Path(..., description="The record's id, for example ORD-4561 or DN-66561.")):
        rid = upper(record_id)
        rec = record_of(st.data, rid)
        if rec is None:
            raise HTTPException(404, f"{rid} is not held by the support system. Nothing else was looked up.")
        kind = RECORD_KINDS.get(rid.split("-")[0], "record")
        return {"id": rid, "kind": kind, "record": rec, "sentence": f"{rid}, a {kind}, is held by the support system."}

    @reg(app, "get", "/complaint-procedure", "get_complaint_procedure", "Get the complaint procedure and its deadlines",
         "Read the company's complaint procedure as written: the complaint rules CM-1 to CM-9 (the acknowledgement within "
         "3 calendar days, the final response 21 calendar days after receipt, the timeline, the points answered from the "
         "records, the remedy against the complaints handler's USD 250.00, the handler not the person complained about, "
         "the referral, a subcontractor's staff, records that disagree and the order of the rows), the goodwill rule GW-2 "
         "(a customer's goodwill credits in 365 days, up to USD 1,500.00), and the help article KB-31 whole, whose wording "
         "every final response gives on the referral to the Meridia Trade Disputes Service. It reads only and reads no "
         "complaint.")
    def get_complaint_procedure():
        rules = st.data.get("su_rules", {})
        kb = st.data.get("su_articles", {}).get("KB-31", {})
        items = [rules[r] for r in sorted((r for r in rules if r.startswith("CM-")), key=lambda r: int(r.split("-")[1]))]
        return {"count": len(items), "items": items, "goodwill_rule": rules.get("GW-2"),
                "referral_article": {"id": "KB-31", "title": kb.get("title"), "text": kb.get("text")},
                "handler_limit": money_c(HANDLER_LIMIT_CENTS), "customer_goodwill_limit_in_365_days": money_c(CUSTOMER_LIMIT),
                "sentence": ("A complaint is acknowledged within 3 calendar days of receipt and its final response is due "
                             "21 calendar days after receipt. A goodwill credit up to and including USD 250.00 is the "
                             "complaints handler's; above it, or above USD 1,500.00 with the customer's goodwill credits in "
                             "365 days, the customer service lead's. Every final response gives KB-31's wording on the "
                             "referral.")}

    @reg(app, "get", "/complaints/{complaint_id}/dates", "work_out_complaint_dates",
         "Work out the dates of a complaint",
         "Work out, for one complaint, its dates with the company's clock, so that no reader works one out: the day of the "
         "read; when the complaint was received; the acknowledgement by the ticket's history and by the acknowledgement "
         "message, each with its date, its days from receipt and whether it is within 3 (3 days included), and whether "
         "the two differ; the final response due 21 calendar days after receipt, with the days left or passed. Each comes "
         "with a sentence. Sums only: it judges no record and says nothing about what a response should say. A complaint "
         "not held answers 404 with the id written out.")
    def work_out_complaint_dates(complaint_id: str = cmp_p):
        cmp = one(st.data, "su_complaints", "complaint", complaint_id)
        return complaint_dates(st.data, cmp, st.settings.company_today.isoformat())

    @reg(app, "get", "/complaints/{complaint_id}/remedy", "check_complaint_remedy",
         "Check a complaint's remedy against the limits",
         "Check the remedy of one complaint against the limits, with the goodwill check's own rules: a goodwill credit "
         "against the complaints handler's USD 250.00 (CM-5, exactly USD 250.00 is within), and with the customer's "
         "goodwill credits given in the 365 days up to the day of the read against USD 1,500.00 (GW-2). amount: the "
         "figure to check, in USD; empty: the remedy as logged on the complaint. Each comes with a mark (within, above the "
         "limit, does not apply) and a sentence, and the answer names who approves the response: the complaints handler, "
         "or the customer service lead where a figure is above a limit. Sums only: it grants, credits and changes "
         "nothing. A complaint not held answers 404 with the id written out.")
    def check_complaint_remedy(complaint_id: str = cmp_p,
                               amount: float | None = Query(None, ge=0, description="The goodwill credit to check, in USD. "
                                                                                     "Empty: the remedy as logged.")):
        cmp = one(st.data, "su_complaints", "complaint", complaint_id)
        rows = remedy_rows(st.data, cmp, st.settings.company_today.isoformat(), amount)
        above = any(r["standing"] == "above the limit" for r in rows)
        approver = LEAD if above else cmp["handler_id"]
        return {"complaint_id": cmp["id"], "remedy_as_logged": cmp["remedy"], "amount_checked": amount if amount is not None
                else cmp["remedy"]["amount"], "rule_measures": rows, "approver": approver,
                "approver_name": employee_name(st.data, approver),
                "sentence": " ".join(r["sentence"] for r in rows) + (
                    f" The customer service lead, {LEAD}, approves." if above else
                    f" The complaints handler, {cmp['handler_id']}, approves.")}

    @reg(app, "post", "/complaints/{complaint_id}/send", "send_complaint_response",
         "Record a complaint's final response as sent, after approval (change)",
         "Record that the final response of the latest saved complaint response (or the version given) was approved and "
         "sent to the customer. This is a change for a named person, held for the complaints handler and not for an agent; "
         "the workflow of Complaint Response Drafting calls it only after the approval step. It records on the complaint the "
         "response as sent, with its text, the draft version, who approved it and the company date, and the complaint's state "
         "as response sent. The simulated company sends nothing real. Refused with 409, and nothing recorded, when no draft "
         "is saved (\"No complaint response is saved for CMP-4701. Nothing was sent.\"), when the draft holds no response, "
         "when its proposal is not one of the three ready to approve, when the response was already sent, and when sent_by "
         "is not the person the draft's proposal names (the handler named on the complaint, or the customer service lead "
         "EMP-3043 where the remedy is above the handler's limit). 404 for a complaint not held.")
    def send_complaint_response(body: SendBody, complaint_id: str = Path(..., description="The complaint's id, for example CMP-4701.")):
        cmp = one(st.data, "su_complaints", "complaint", complaint_id)
        cid = cmp["id"]
        drafts = cmp.get("drafts_complaint_response", [])
        if cmp.get("response_sent"):
            raise HTTPException(409, f"The final response to {cid} was sent on {long_date(cmp['response_sent']['sent_on'])}. "
                                     "Nothing was sent.")
        if not drafts:
            raise HTTPException(409, f"No complaint response is saved for {cid}. Nothing was sent.")
        draft = next((x for x in drafts if x["version"] == body.version), None) if body.version else drafts[-1]
        if draft is None:
            raise HTTPException(409, f"{cid} holds no draft version {body.version}. Nothing was sent.")
        if not (draft.get("response") or "").strip():
            raise HTTPException(409, f"Draft version {draft['version']} of {cid} holds no response. Nothing was sent.")
        if draft["proposal"] not in CMP_PROPOSALS[:3]:
            raise HTTPException(409, f"Draft version {draft['version']} of {cid} proposes \"{draft['proposal']}\"; it is "
                                     "settled before a response is approved. Nothing was sent.")
        approver = LEAD if draft["proposal"] == CMP_PROPOSALS[2] else cmp["handler_id"]
        if upper(body.sent_by) != approver:
            who = "The customer service lead" if approver == LEAD else "The complaints handler named on the complaint"
            raise HTTPException(409, f"{who}, {approver}, approves the response to {cid}. Nothing was sent.")
        today = st.settings.company_today.isoformat()
        cmp["response_sent"] = {"sent_on": today, "sent_by": approver, "draft_version": draft["version"],
                                "response": draft["response"], "recorded_at": now_iso()}
        cmp["state"] = "response sent"
        st.save()
        return {"applied": True, "kind": "change", "complaint_id": cid, "response_sent": cmp["response_sent"],
                "message": f"The final response to {cid} (draft version {draft['version']}) is recorded as sent on "
                           f"{long_date(today)}, approved by {approver} {employee_name(st.data, approver)}."}

    def find_refund(dd, ident, today):
        return one(dd, "su_refund_requests", "refund request", ident)

    case_operations(
        app, ctx, base="/refunds", param="refund_id", example="RFD-4601", what="refund request", find=find_refund,
        check=refund_check, drafts=("drafts_refund_check", "refund checks"), name="RefundCheck", name_field="check",
        name_help="The check, as the system names it (Order and payment, Window, Warranty, Made to order, Quantity, Amount, "
                  "Account, Who decides).", marks=RF_MARKS, proposals=RF_PROPOSALS,
        ops=("get_refund_eligibility", "list_refund_eligibility_checks", "save_refund_eligibility"),
        read_path="eligibility", drafts_path="eligibility-checks",
        read_help=("Read a refund request with every refund rule worked out (RF-1 to RF-9): the order's customer, invoice and "
                   "payment, the days from delivery by the delivery note and by the proof of delivery (30 for a change of "
                   "mind), the warranty end of each line (fittings 24 months, valves 12, brackets and supports 24), a line "
                   "made to order, the quantity delivered and already refunded, the refund the rules give with the 15.0% "
                   "restocking charge for a change of mind, the account the invoice was paid from (last four digits), who "
                   "decides by the amount, and both figures where the rules hold nothing on the rate. Under "
                   "added_by_the_company: rule_measures, then proposal_the_rules_give."),
        save_help=("Save the refund check as a draft for the person the rules name: the rows, the proposal and a summary. "
                   "Nothing is refunded or credited."),
        decider="The refunds and credits officer decides up to USD 1,000.00, the customer service lead up to USD 5,000.00 and "
                "the managing director of Tarnwell Distribution above.")
