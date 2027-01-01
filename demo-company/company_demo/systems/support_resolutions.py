"""Support, part 2: the resolutions desk (customer-service/spec/02-resolutions.md), registered on the support app.

Reply Drafting (`get_reply_context`), Escalation Preparation (`get_escalation_check`, a ticket or the day's list),
Complaint Response Drafting (`get_complaint_response`, and the one change `send_complaint_response` for the complaints
handler after approval) and Refund Eligibility Check (`get_refund_eligibility`), each with the list of its drafts and its
save. Nothing here sends a reply, refunds, credits, escalates or closes anything; the one change records a final response
as sent in the approver's name.
"""

from __future__ import annotations

import re
from datetime import date

from fastapi import HTTPException, Path
from pydantic import BaseModel, Field

from ..common import Ctx, reg
from ..store import now_iso
from .procurement_shared import months_before
from .support_shared import (blank_or_hyphen, KEY_ACCOUNT, LEVELS, FIRST_RESPONSE_HOURS, amt, article_current, c,
                             case_operations, contact_name, customer_name, days_between, employee_name, has_passed,
                             is_open, join, long_date, long_time, measure, money_c, one, period_operations, plural,
                             plus_days, plus_hours, profile_of, proposal_of, service_level, upper, words)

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
CMP_MARKS = ("met", "not met", "listed", "found", "nothing found", "within", "above the limit", "does not apply",
             "control point", "disagree", "rules silent")
CMP_PROPOSALS = ("for the complaints handler: response ready to approve",
                 "for the complaints handler: overdue, response ready to approve",
                 "for the customer service lead: the remedy is above the handler's limit",
                 "for the complaints handler, a control point first", "for the complaints handler, the records disagree",
                 "for the complaints handler, the rules do not cover it")
HANDLER_LIMIT_CENTS = 25000
LEAD = "EMP-3043"


def record_held(d: dict, rid: str) -> bool:
    prefix = rid.split("-")[0]
    sets = {"ORD": "su_orders", "TKT": "su_tickets", "CALL": "su_calls", "CHT": "su_chats", "EML": "su_emails",
            "RFD": "su_refund_requests", "CMP": "su_complaints"}
    if prefix == "DN":
        return any((o.get("delivery_note") or {}).get("id") == rid for o in d.get("su_orders", {}).values())
    return rid in d.get(sets.get(prefix, ""), {})


def complaint_check(d: dict, cmp: dict, today: str) -> dict:
    rows = []
    tk = d.get("su_tickets", {}).get(cmp["ticket_id"], {})
    by_history = next((h["at"] for h in tk.get("history", []) if h.get("what") == "acknowledged"), None)
    by_message = next((m["at"] for m in tk.get("messages", []) if m.get("acknowledgement")), None)
    def ack_words(at):
        n = days_between(cmp["received_at"], at)
        return n, f"{long_date(at)}, {plural(n, 'day')}, {'met' if n <= 3 else 'not met'}"
    if by_history and by_message and by_history[:10] != by_message[:10]:
        rows.append(measure("Acknowledgement", "CM-9", DISAGREE, f"By the ticket's history, {ack_words(by_history)[1]}; by "
                            f"the acknowledgement message on {tk['id']}, {ack_words(by_message)[1]}. Neither is chosen.",
                            "su_tickets"))
    else:
        at = by_history or by_message
        if at:
            n, _ = ack_words(at)
            rows.append(measure("Acknowledgement", "CM-1", "met" if n <= 3 else "not met", f"Received "
                                f"{long_time(cmp['received_at'])}, acknowledged {long_date(at)}, {plural(n, 'day')}" +
                                (", within 3." if n <= 3 else ", more than 3."), "su_tickets", days=n))
        else:
            rows.append(measure("Acknowledgement", "CM-1", "not met", "No acknowledgement is recorded.", "su_tickets"))
    due = plus_days(cmp["received_at"], 21)
    left = days_between(today, due)
    rows.append(measure("Final response due", "CM-2", "not met" if left < 0 else "met",
                        f"{long_date(due)}, 21 days after receipt; " + (f"passed {plural(-left, 'day')} ago." if left < 0
                        else (f"{plural(left, 'day')} left." if left else "due today.")), "su_complaints",
                        final_response_due=due[:10], days_left=left))
    events = [(m["at"], f"{'message from' if m['direction'] == 'in' else 'message to'} the customer") for m in tk.get("messages", [])]
    events += [(h["at"], h["what"]) for h in tk.get("history", [])]
    events += [(x["started_at"][:16], f"call {x['id']}") for x in d.get("su_calls", {}).values() if x.get("ticket_id") == tk.get("id")]
    events.sort()
    timeline = [{"at": a, "what": w} for a, w in events]
    rows.append(measure("Timeline", "CM-3", "listed", f"{plural(len(timeline), 'entry', 'entries')} on {tk.get('id')}, from "
                        f"{long_time(timeline[0]['at'])} to {long_time(timeline[-1]['at'])}." if timeline else
                        "No entry on the ticket.", "su_tickets"))
    for i, p in enumerate(cmp["points"], start=1):
        held = [r for r in p["records"] if record_held(d, r)]
        missing = [r for r in p["records"] if r not in held]
        rows.append(measure(f"Point {i}", "CM-4", "nothing found" if missing else "found", f"{p['point']}: " +
                            "; ".join([f"{r} held" for r in held] + [f"{r} not held by the support system" for r in missing]) +
                            ".", "su_complaints"))
    kind, amount = cmp["remedy"]["kind"], cmp["remedy"]["amount"]
    if kind == "goodwill credit":
        cents = c(amount)
        over = cents > HANDLER_LIMIT_CENTS
        rows.append(measure("Remedy", "CM-5", "above the limit" if over else "within",
                            f"A goodwill credit of {money_c(cents)} asked; " + (
                                f"above the handler's {money_c(HANDLER_LIMIT_CENTS)}; the customer service lead's, {LEAD}." if over else
                                (f"exactly the handler's {money_c(HANDLER_LIMIT_CENTS)}, within." if cents == HANDLER_LIMIT_CENTS
                                 else f"within the handler's {money_c(HANDLER_LIMIT_CENTS)}.")), "su_complaints"))
    else:
        rows.append(measure("Remedy", "CM-5", "does not apply", "No remedy is asked." if kind == "none" else
                            f"A {kind} asked; it follows RF-1 to RF-9.", "su_complaints"))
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
    return {"timeline": timeline, "final_response_due": due[:10], "referral_wording": kb.get("text", ""), "rows": rows,
            "proposal": prop}


class SendBody(BaseModel):
    sent_by: str = Field(..., description="The employee id of the person who approved the response: the complaints handler "
                                          "named on the complaint, or the customer service lead where the remedy asked is "
                                          "above the handler's limit.")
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


def open_requests_note(d: dict, r: dict, o: dict, x: dict, q: int) -> str:
    """The earlier requests still open on the same order line, named when they and this one together ask more than was
    delivered and not refunded. RF-4 takes off only what is refunded or credited, so the mark stays the request's own."""
    left = (delivered_qty(o, x["line"]) or 0) - sum(z["quantity"] for z in o.get("refunded", []) if z.get("line") == x["line"])
    earlier = [(e["id"], y["quantity"]) for e in d.get("su_refund_requests", {}).values() for y in e["lines"]
               if e["order_id"] == o["id"] and y["line"] == x["line"] and e["state"] in ("submitted", "pending")
               and (e["requested_at"], e["id"]) < (r["requested_at"], r["id"])]
    total = q + sum(n for _, n in earlier)
    if total <= left:
        return ""
    return (f", but {total} asked with {plural(len(earlier), 'earlier open request')} on the line "
            f"({join(i for i, _ in earlier)}), more than the {left} delivered and not refunded")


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
                        "; ".join(f"line {x['line']}: {q} asked, {delivered_qty(o, x['line'])} delivered" +
                                  open_requests_note(d, r, o, x, q) for x, q in req_lines) + ".", "su_orders"))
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

    def not_yet_sent(dd, cmp):
        if cmp.get("response_sent"):
            raise HTTPException(409, f"The final response to {cmp['id']} was sent on "
                                     f"{long_date(cmp['response_sent']['sent_on'])}. Nothing was saved.")

    case_operations(
        app, ctx, base="/complaints", param="complaint_id", example="CMP-4701", what="complaint", find=find_complaint,
        check=complaint_check, drafts=("drafts_complaint_response", "complaint responses"), name="ComplaintResponse",
        name_field="check", name_help="The check, as the system names it (Acknowledgement, Final response due, Timeline, "
        "Point 1, Remedy, Handler, About, Referral).", marks=CMP_MARKS, proposals=CMP_PROPOSALS,
        ops=("get_complaint_response", "list_complaint_responses", "save_complaint_response"),
        read_path="response", drafts_path="responses", save_check=not_yet_sent,
        extra_fields={"response": (str, Field("", description="The final response to the customer, with the referral wording."))},
        read_help=("Read a complaint with every complaint rule worked out (CM-1 to CM-9): the acknowledgement and its days "
                   "(by the ticket's history and by the acknowledgement message), the final response due 21 days after "
                   "receipt with the days left or past, the timeline of the ticket's messages, history and calls in date "
                   "order, each point raised with each record it names held or not, the remedy asked against the handler's "
                   "USD 250.00, whether the handler is the person complained about, a subcontractor's staff, and the referral "
                   "wording of KB-31. Under added_by_the_company: rule_measures, then proposal_the_rules_give."),
        save_help=("Save the complaint response as a draft for the complaints handler: the rows, the proposal, a summary and "
                   "the final response. Nothing is sent: send_complaint_response records it after approval. Refused with 409, "
                   "and nothing saved, once the final response was sent."),
        decider="The complaints handler approves the final response, or the customer service lead where the remedy is above "
                "the handler's limit.")

    @reg(app, "post", "/complaints/{complaint_id}/send", "send_complaint_response",
         "Record a complaint's final response as sent, after approval (change)",
         "Record that the final response of the latest saved complaint response (or the version given) was approved and "
         "sent to the customer. This is a change for a named person, held for the complaints handler and not for an agent; "
         "the workflow of Complaint Response Drafting calls it only after the approval step. It records on the complaint the "
         "response as sent, with its text, the draft version, who approved it and the company date, and the complaint's state "
         "as response sent. The simulated company sends nothing real. Refused with 409, and nothing recorded, when no draft "
         "is saved (\"No complaint response is saved for CMP-4701. Nothing was sent.\"), when the draft holds no response, "
         "when the proposal of the draft, or the one the rules give on the complaint's records, is not one of the three "
         "ready to approve, when the response was already sent, and when sent_by is not the person the rules name (the "
         "handler named on the complaint, or the customer service lead EMP-3043 where the remedy is above the handler's "
         "limit). 404 for a complaint not held.")
    def send_complaint_response(body: SendBody, complaint_id: str = Path(..., description="The complaint's id, for example CMP-4701.")):
        cmp = one(st.data, "su_complaints", "complaint", complaint_id)
        cid = cmp["id"]
        drafts = cmp.get("drafts_complaint_response", [])
        if cmp.get("response_sent"):
            raise HTTPException(409, f"The final response to {cid} was sent on {long_date(cmp['response_sent']['sent_on'])}. "
                                     "Nothing was sent.")
        if not drafts:
            raise HTTPException(409, f"No complaint response is saved for {cid}. Nothing was sent.")
        draft = next((x for x in drafts if x["version"] == body.version), None) if body.version is not None else drafts[-1]
        if draft is None:
            raise HTTPException(409, f"{cid} holds no draft version {body.version}. Nothing was sent.")
        if blank_or_hyphen(draft.get("response")):
            raise HTTPException(409, f"Draft version {draft['version']} of {cid} holds no response. Nothing was sent.")
        if draft["proposal"] not in CMP_PROPOSALS[:3]:
            raise HTTPException(409, f"Draft version {draft['version']} of {cid} proposes \"{draft['proposal']}\"; it is "
                                     "settled before a response is approved. Nothing was sent.")
        today = st.settings.company_today.isoformat()
        by_the_rules = complaint_check(st.data, cmp, today)["proposal"]
        if by_the_rules not in CMP_PROPOSALS[:3]:
            raise HTTPException(409, f"The records of {cid} give \"{by_the_rules}\"; it is settled before a response is "
                                     "approved. Nothing was sent.")
        approver = LEAD if by_the_rules == CMP_PROPOSALS[2] else cmp["handler_id"]
        if upper(body.sent_by) != approver:
            who = "The customer service lead" if approver == LEAD else "The complaints handler named on the complaint"
            raise HTTPException(409, f"{who}, {approver}, approves the response to {cid}. Nothing was sent.")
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
