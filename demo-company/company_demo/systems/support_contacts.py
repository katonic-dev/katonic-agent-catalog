"""Support, part 1: the contacts desk (customer-service/spec/01-contacts.md), registered on the support app.

Email Triage (`get_email_triage`), Ticket Triage (`get_ticket_triage`), Customer Context (`get_customer_context`) and
Call Summary (`get_call_summary`), each with the list of its drafts and its save; and the plain reads every part uses:
`get_ticket`, `list_tickets`, `list_emails`, `get_order`. Nothing here opens, assigns, merges, reopens or closes a
ticket, answers an email or records a note on a ticket.
"""


import re
from datetime import datetime

from fastapi import HTTPException, Path, Query
from pydantic import Field

from ..common import Ctx, reg
from .support_shared import (any_word, case_operations, commitments, contact_name,
                             customer_name, days_between, employee_name, found, has_passed, ids_named, is_open, join,
                             long_date, long_time, looked_for, mask_cards, measure, minutes_seconds, money_promised,
                             offset, one, plural, plus_days, plus_hours, profile_of, proposal_of, raised, service_level,
                             upper, words, FIRST_RESPONSE_HOURS, added, row_model)

SILENT, DISAGREE, CP = "rules silent", "disagree", "control point"


def settings(d: dict) -> dict:
    return d.get("su_settings", {}).get("SET-1", {})


def teams(d: dict) -> list[dict]:
    return sorted(d.get("su_teams", {}).values(), key=lambda x: x["id"])


def categories(d: dict) -> dict:
    return {x["category"]: x for x in d.get("su_categories", {}).values()}


def tier_of(d: dict, cid: str | None) -> str | None:
    return profile_of(d, cid).get("tier")


def open_load(d: dict, adviser: str, leave_out: str | None = None) -> int:
    return sum(1 for t in d.get("su_tickets", {}).values()
               if t.get("owner_id") == adviser and is_open(t) and t["id"] != leave_out)


# ================================================================ Email Triage
EMAIL_MARKS = ("met", "found", "nothing found", "placed", "not placed", "does not apply", "control point", "disagree",
               "rules silent")
EMAIL_PROPOSALS = ("for the triage lead: place as proposed", "for the triage lead: add to the ticket named",
                   "for the triage lead: the email cannot be placed", "no ticket: an automatic reply",
                   "for the triage lead, a control point first", "for the triage lead, the records disagree",
                   "for the triage lead, the rules do not cover it")


def email_sender(d: dict, address: str) -> dict:
    address = (address or "").strip().lower()
    domain = address.split("@")[-1]
    for c in d.get("su_contacts", {}).values():
        if c["email"].lower() == address:
            cus = next((x for x in c["customer_ids"] if profile_of(d, x).get("email_domain") == domain), c["customer_ids"][0])
            return {"kind": "contact", "contact_id": c["id"], "customer_id": cus}
    for p in d.get("su_service_profiles", {}).values():
        if p["email_domain"] == domain:
            return {"kind": "customer domain", "contact_id": None, "customer_id": p["customer_id"]}
    for v in d.get("rg_vendors", {}).values():
        if v.get("email_domain") == domain:
            return {"kind": "vendor", "vendor_id": v["id"], "vendor_name": v["name"], "contact_id": None, "customer_id": None}
    return {"kind": "not found", "contact_id": None, "customer_id": None}


def email_check(d: dict, e: dict, today: str) -> dict:
    rows = []
    sender = email_sender(d, e["from"])
    cus = sender.get("customer_id")
    if sender["kind"] == "contact":
        rows.append(measure("Sender", "EM-1", "met", f"{sender['contact_id']} {contact_name(d, sender['contact_id'])} of "
                            f"{cus} {customer_name(d, cus)} ({tier_of(d, cus)}).", "su_contacts", **sender))
    elif sender["kind"] == "customer domain":
        rows.append(measure("Sender", "EM-1", "found", f"The address {e['from']} is not held; its domain is the service "
                            f"profile's of {cus} {customer_name(d, cus)}. The contact is not held.", "su_service_profiles",
                            **sender))
    elif sender["kind"] == "vendor":
        rows.append(measure("Sender", "EM-8", SILENT, f"The domain of {e['from']} is the register's for the vendor "
                            f"{sender['vendor_id']} {sender['vendor_name']}. The rules cover emails from customers and "
                            "from senders the company does not know, and hold nothing on an email from a vendor.",
                            "rg_vendors", **sender))
    else:
        rows.append(measure("Sender", "EM-1", "nothing found", f"No contact or customer holds {e['from']} or its domain; "
                            "the email is placed by its words alone.", "su_contacts", **sender))
    automatic = e["subject"].lower().startswith(("automatic reply", "out of office"))
    if automatic:
        rows.append(measure("Automatic reply", "EM-7", "found", f"The subject begins \"{e['subject'].split(':')[0]}\": an "
                            "automatic reply makes no ticket.", "su_emails"))
    # ticket reference
    ref = re.search(r"\bTKT-\d{4}\b", e["subject"].upper())
    joins = False
    if not ref:
        rows.append(measure("Ticket reference", "EM-2", "nothing found", "The subject names no ticket.", "su_emails"))
    else:
        tid = ref.group(0)
        tk = d.get("su_tickets", {}).get(tid)
        if tk is None:
            rows.append(measure("Ticket reference", "EM-2", "nothing found", f"{tid} is not held; a new ticket is opened.",
                                "su_tickets", ticket_id=tid))
        elif cus and tk.get("customer_id") != cus:
            rows.append(measure("Ticket reference", "EM-2", DISAGREE, f"By the reference, {tid} is the ticket of "
                                f"{tk['customer_id']} {customer_name(d, tk['customer_id'])}; by the sender, "
                                f"{cus} {customer_name(d, cus)}. Neither is chosen.", "su_tickets", ticket_id=tid))
        elif is_open(tk):
            joins = True
            rows.append(measure("Ticket reference", "EM-2", "found", f"{tid} is the customer's open ticket ({tk['state']}); "
                                "the email joins it.", "su_tickets", ticket_id=tid, state=tk["state"]))
        else:
            ended = tk.get("closed_at") or tk.get("resolved_at")
            days = days_between(ended, e["received_at"])
            if days <= 14:
                joins = True
                rows.append(measure("Ticket reference", "EM-2", "found", f"{tid} was {tk['state']} on {long_date(ended)}, "
                                    f"{plural(days, 'day')} before the email, within 14 days; the email joins it and the "
                                    "ticket is proposed for reopening.", "su_tickets", ticket_id=tid, days_since=days,
                                    reopen=True))
            else:
                rows.append(measure("Ticket reference", "EM-2", "found", f"{tid} was {tk['state']} on {long_date(ended)}, "
                                    f"{plural(days, 'day')} before the email, more than 14 days; a new ticket naming "
                                    f"{tid} is opened.", "su_tickets", ticket_id=tid, days_since=days, reopen=False))
    # team
    text_words = set(words(e["subject"] + " " + e["body"]))
    hits = {t["name"]: [w for w in t["routing_words"] if w in text_words] for t in teams(d)}
    hits = {k: v for k, v in hits.items() if v}
    placeable = True
    if "Complaints" in hits:
        team = "Complaints"
        rows.append(measure("Team", "EM-3", "placed", f"Complaints ({join(hits['Complaints'])}); a complaint word places "
                            "the email with Complaints.", "su_teams", team=team))
    elif len(hits) == 1:
        team = next(iter(hits))
        rows.append(measure("Team", "EM-3", "placed", f"{team} ({join(hits[team])}).", "su_teams", team=team))
    elif len(hits) > 1:
        team, placeable = None, False
        rows.append(measure("Team", "EM-3", "not placed", "Words of more than one team: " +
                            "; ".join(f"{k} ({join(v)})" for k, v in hits.items()) + ". The email cannot be placed.",
                            "su_teams", teams_found=hits))
    else:
        box = e["to"].split("@")[0]
        team = next((t["name"] for t in teams(d) if t["mailbox_of_its_own"] == box), None)
        rows.append(measure("Team", "EM-3", "placed", f"No team's words; {team}, the own team of the mailbox "
                            f"{e['to']}.", "su_teams", team=team))
    # priority
    pw = [w for w in settings(d).get("priority_words", []) if w in text_words]
    base_p = "urgent" if pw else "normal"
    tier = tier_of(d, cus)
    p = raised(base_p, tier)
    why = f"urgent ({join(pw)})" if pw else "normal, no priority word"
    rows.append(measure("Priority", "EM-4", "placed", why + (f", raised to {p} for a key account" if p != base_p else "") + ".",
                        "su_settings", priority=p, priority_words_found=pw, tier=tier))
    # attachments
    allowed = settings(d).get("attachment_types_allowed", [])
    bad = [a for a in e["attachments"] if a.rsplit(".", 1)[-1].lower() not in allowed]
    if not e["attachments"]:
        rows.append(measure("Attachments", "EM-5", "does not apply", "No attachment.", "su_emails"))
    elif bad:
        rows.append(measure("Attachments", "EM-5", CP, f"{join(bad)} held unopened: not a type the company opens. The row "
                            "names the record only and no motive.", "su_emails", held_unopened=bad))
    else:
        rows.append(measure("Attachments", "EM-5", "met", f"{join(e['attachments'])}, each a type the company opens.",
                            "su_emails"))
    _, endings = mask_cards(e["subject"] + " " + e["body"])
    if endings:
        rows.append(measure("Card number", "EM-6", CP, "A card number ending " + join(endings) + " in the email, masked; "
                            "the triage lead has the email's copy deleted. The row names the record only and no motive.",
                            "su_emails", card_endings=endings))
    else:
        rows.append(measure("Card number", "EM-6", "nothing found", "No card number in the email.", "su_emails"))
    marks = [r["standing"] for r in rows]
    if SILENT in marks:
        prop = EMAIL_PROPOSALS[6]
    elif DISAGREE in marks:
        prop = EMAIL_PROPOSALS[5]
    elif CP in marks:
        prop = EMAIL_PROPOSALS[4]
    elif automatic:
        prop = EMAIL_PROPOSALS[3]
    elif not placeable:
        prop = EMAIL_PROPOSALS[2]
    elif joins:
        prop = EMAIL_PROPOSALS[1]
    else:
        prop = EMAIL_PROPOSALS[0]
    return {"sender": sender, "team_words_found": hits, "priority": p, "rows": rows, "proposal": prop}


def email_shown(d: dict, e: dict) -> dict:
    body, _ = mask_cards(e["body"])
    subject, _ = mask_cards(e["subject"])
    return {**{k: v for k, v in e.items() if not k.startswith("drafts_")}, "subject": subject, "body": body}


# ================================================================ Ticket Triage
TICKET_MARKS = ("met", "proposed", "missing", "found", "nothing found", "does not apply", "due", "control point",
                "disagree", "rules silent")
TICKET_PROPOSALS = ("for the triage lead: assign as proposed", "back to the adviser for missing information",
                    "for the triage lead: a possible duplicate first", "for the triage lead, a control point first",
                    "for the triage lead, the records disagree", "for the triage lead, the rules do not cover it")


def information_missing(tk: dict, need: list[str]) -> list[str]:
    have = {"the order": bool(tk.get("order_id")), "the invoice number": bool(tk.get("invoice_number")),
            "the site address": bool(tk.get("site_address")), "the job number": bool(tk.get("job_number")),
            "the asset tag": bool(tk.get("asset_tag")),
            "a photo": any(a.rsplit(".", 1)[-1].lower() in ("jpg", "jpeg", "png") for a in tk.get("attachments", []))}
    return [n for n in need if not have.get(n)]


def ticket_check(d: dict, tk: dict, today: str) -> dict:
    rows = []
    cats = categories(d)
    cus = tk.get("customer_id")
    text_words = set(words(tk["subject"] + " " + tk["description"]))
    by_words = {n: [w for w in c["words"] if w in text_words] for n, c in cats.items()}
    by_words = {k: v for k, v in by_words.items() if v}
    chosen = tk["category"]
    if not by_words or chosen in by_words:
        rows.append(measure("Category", "TR-1", "met", f"{chosen}" + (f" ({join(by_words[chosen])})" if chosen in by_words
                            else ", the ticket holds no category's words") + ".", "su_tickets", category=chosen))
    else:
        rows.append(measure("Category", "TR-1", DISAGREE, f"By the category chosen, {chosen}; by the words, " +
                            "; ".join(f"{k} ({join(v)})" for k, v in by_words.items()) + ". Neither is chosen.",
                            "su_tickets", category=chosen, categories_by_words=by_words))
    base_p = {"a safety risk": "urgent", "a site stopped": "urgent", "one order": "normal", "a question": "low"}[tk["impact"]]
    tier = tier_of(d, cus)
    p = raised(base_p, tier)
    rows.append(measure("Priority", "TR-2", "proposed", f"{p}: the impact stated is {tk['impact']}" +
                        (f", {base_p} raised to {p} for a key account" if p != base_p else "") + ".", "su_tickets",
                        priority=p))
    cat = cats[chosen]
    team = next(t for t in teams(d) if t["name"] == cat["team"])
    loads = {a: open_load(d, a, tk["id"]) for a in team["advisers"]}
    owner = sorted(loads, key=lambda a: (loads[a], a))[0]
    tie = [a for a in loads if loads[a] == loads[owner]]
    rows.append(measure("Owner", "TR-3", "proposed", f"{team['name']}, {owner} {employee_name(d, owner)}; open tickets " +
                        "; ".join(f"{a} {plural(n, 'ticket')}" for a, n in loads.items()) +
                        ("; the tie goes to the lower id" if len(tie) > 1 else "") + ".", "su_tickets", team=team["name"],
                        owner_id=owner, open_tickets=loads))
    missing = information_missing(tk, cat["needs"])
    if missing:
        rows.append(measure("Information", "TR-4", "missing", f"{chosen} needs {join(cat['needs'])}; missing: "
                            f"{join(missing)}.", "su_tickets", missing=missing))
    else:
        rows.append(measure("Information", "TR-4", "met", f"{chosen} needs {join(cat['needs'])}; each is given.",
                            "su_tickets"))
    oid = tk.get("order_id")
    od = d.get("su_orders", {}).get(oid or "")
    if not oid:
        rows.append(measure("Order", "TR-5", "does not apply", "The ticket names no order.", "su_orders"))
    elif od is None:
        rows.append(measure("Order", "TR-5", "nothing found", f"{oid} is not held.", "su_orders"))
    elif od["customer_id"] != cus:
        rows.append(measure("Order", "TR-5", CP, f"{oid} is held for another customer, not {cus}; no detail of it is "
                            "shared. The row names the records only and no motive.", "su_orders", order_id=oid))
    else:
        rows.append(measure("Order", "TR-5", "met", f"{oid} is {cus}'s order.", "su_orders", order_id=oid))
    dups = []
    if oid:
        for o in d.get("su_tickets", {}).values():
            if o["id"] != tk["id"] and o.get("customer_id") == cus and o.get("order_id") == oid and is_open(o):
                gap = days_between(o["opened_at"], tk["opened_at"])
                if 0 <= gap <= 7:
                    dups.append((o, gap))
    if dups:
        rows.append(measure("Duplicate", "TR-6", "found", "; ".join(f"{o['id']}, {cus}'s open ticket on {oid}, opened "
                            f"{long_date(o['opened_at'])}, {plural(g, 'day')} before" for o, g in dups) +
                            ". The triage lead decides whether to merge.", "su_tickets",
                            duplicates=[o["id"] for o, _ in dups]))
    else:
        rows.append(measure("Duplicate", "TR-6", "nothing found", "No other open ticket of the customer names the same "
                            "order in the 7 days." if oid else "The ticket names no order.", "su_tickets"))
    contact = d.get("su_contacts", {}).get(tk.get("contact_id") or "")
    if contact and cus in contact["customer_ids"]:
        rows.append(measure("Reporter", "TR-8", "met", f"{contact['id']} {contact['name']}, a contact of {cus}.",
                            "su_contacts"))
    else:
        rows.append(measure("Reporter", "TR-8", SILENT, f"Raised by {tk.get('reporter') or 'a person not held'}. The rules "
                            "cover tickets raised by a customer's contacts and hold nothing on this.", "su_tickets"))
    due = plus_hours(tk["opened_at"], FIRST_RESPONSE_HOURS[p])
    rows.append(measure("First response due", "TR-7", "due", f"{long_time(due)}, {FIRST_RESPONSE_HOURS[p]} hours from "
                        f"{long_time(tk['opened_at'])} at {p}.", "su_tickets", first_response_due=due))
    prop = proposal_of(rows, [((SILENT,), TICKET_PROPOSALS[5]), ((DISAGREE,), TICKET_PROPOSALS[4]),
                              ((CP,), TICKET_PROPOSALS[3]), (("missing",), TICKET_PROPOSALS[1]),
                              (("found",), TICKET_PROPOSALS[2])], TICKET_PROPOSALS[0])
    return {"priority_proposed": p, "team_proposed": team["name"], "owner_proposed": owner, "rows": rows, "proposal": prop}


# ================================================================ Customer Context
CONTEXT_MARKS = ("listed", "within", "passed", "on time", "late", "due", "overdue", "open", "met", "nothing found",
                 "control point", "disagree", "rules silent")
CONTEXT_PROPOSALS = ("for the adviser: context ready", "for the adviser: overdue promises and passed targets first",
                     "for the adviser, a control point first", "for the adviser, the records disagree",
                     "for the adviser, the rules do not cover it")


def contacts_in_90_days(d: dict, cus: str, today: str) -> dict:
    def recent(iso):
        return 0 <= days_between(iso, today) <= 89
    out = {"emails": [e["id"] for e in d.get("su_emails", {}).values() if e.get("customer_id") == cus and recent(e["received_at"])],
           "calls": [c["id"] for c in d.get("su_calls", {}).values() if c.get("customer_id") == cus and recent(c["started_at"])],
           "chats": [c["id"] for c in d.get("su_chats", {}).values() if c.get("customer_id") == cus and recent(c["started_at"])],
           "web forms": [t["id"] for t in d.get("su_tickets", {}).values()
                         if t.get("customer_id") == cus and t["channel"] == "web form" and recent(t["opened_at"])]}
    return out


def final_response_due(cmp: dict) -> str:
    return plus_days(cmp["received_at"], 21)


def context_check(d: dict, cus: str, today: str, contact_id: str | None = None) -> dict:
    rows = []
    seen = contacts_in_90_days(d, cus, today)
    total = sum(len(v) for v in seen.values())
    rows.append(measure("Contacts, 90 days", "CX-1", "listed", f"{plural(total, 'contact')}: " +
                        "; ".join(f"{k} {len(v)}" for k, v in seen.items()) + ".", "su_tickets", **seen))
    tks = sorted((t for t in d.get("su_tickets", {}).values() if t.get("customer_id") == cus and is_open(t)),
                 key=lambda t: t["id"])
    for t in tks:
        sl = service_level(t, today)
        passed = [k for k in ("first_response", "resolution") if sl[k] == "passed"]
        fr = (f"first response {'recorded ' + long_time(sl['first_response_at']) if sl['first_response_at'] else 'not recorded'},"
              f" due {long_time(sl['first_response_due'])}, {sl['first_response']}")
        rs = f"resolution due {long_time(sl['resolution_due'])}, {sl['resolution']}"
        rows.append(measure(t["id"], "CX-2", "passed" if passed else "within", f"{t['subject']}; {t['priority']}, "
                            f"{t['state']}; {fr}; {rs}.", "su_tickets", **sl))
    ods = sorted((o for o in d.get("su_orders", {}).values()
                  if o["customer_id"] == cus and 0 <= days_between(o["ordered_on"], today) <= 89), key=lambda o: o["id"])
    for o in ods:
        dn = o.get("delivery_note")
        if dn:
            late = days_between(o["promised_on"], dn["date"])
            if late <= 0:
                rows.append(measure(o["id"], "CX-3", "on time", f"Promised {long_date(o['promised_on'])}, delivered "
                                    f"{long_date(dn['date'])}.", "su_orders", days_late=0))
            else:
                rows.append(measure(o["id"], "CX-3", "late", f"Promised {long_date(o['promised_on'])}, delivered "
                                    f"{long_date(dn['date'])}, late by {plural(late, 'day')}.", "su_orders", days_late=late))
        elif has_passed(o["promised_on"], today):
            late = days_between(o["promised_on"], today)
            rows.append(measure(o["id"], "CX-3", "late", f"Promised {long_date(o['promised_on'])}, not delivered, late by "
                                f"{plural(late, 'day')}.", "su_orders", days_late=late))
        else:
            rows.append(measure(o["id"], "CX-3", "due", f"Promised {long_date(o['promised_on'])}, not yet delivered.",
                                "su_orders", days_late=0))
    for t in tks:
        for pu in t.get("promised_updates", []):
            if pu.get("given_at"):
                continue
            od = has_passed(pu["due_at"], today)
            rows.append(measure(f"Promised update, {t['id']}", "CX-4", "overdue" if od else "due",
                                f"{pu['what']}; due {long_time(pu['due_at'])}" + (", overdue" if od else
                                (", due today, not passed" if pu["due_at"][:10] == today else "")) + ".",
                                "su_tickets", due_at=pu["due_at"]))
    cmps = [x for x in d.get("su_complaints", {}).values() if x.get("customer_id") == cus and x.get("state") == "open"]
    if cmps:
        for x in cmps:
            rows.append(measure(x["id"], "CX-5", "open", f"An open complaint on {x['ticket_id']}; the final response is due "
                                f"{long_date(final_response_due(x))}.", "su_complaints"))
    else:
        rows.append(measure("Complaint", "CX-5", "nothing found", "No open complaint.", "su_complaints"))
    prof = profile_of(d, cus)
    if contact_id:
        c = d.get("su_contacts", {}).get(contact_id)
        if c is None:
            rows.append(measure("Contact on the line", "CX-6", "nothing found", f"{contact_id} is not held; no account detail "
                                "is shared.", "su_contacts"))
        elif len(c["customer_ids"]) > 1:
            rows.append(measure("Contact on the line", "CX-8", SILENT, f"{contact_id} {c['name']}, {c['role']}, is held for "
                                f"{join(c['customer_ids'])}. The rules cover a contact who acts for one customer and hold "
                                "nothing on whose records this contact may hear.", "su_contacts",
                                customers=c["customer_ids"]))
        elif contact_id in prof.get("authorised_contacts", []):
            rows.append(measure("Contact on the line", "CX-6", "met", f"{contact_id} {c['name']} is an authorised contact of "
                                f"{cus}.", "su_service_profiles"))
        else:
            rows.append(measure("Contact on the line", "CX-6", CP, f"{contact_id} {c['name']}, {c['role']}, is not an "
                                f"authorised contact of {cus} (authorised: {join(prof.get('authorised_contacts', []))}); no "
                                "account detail is shared. The row names the records only and no motive.",
                                "su_service_profiles"))
    pref = prof.get("preferred_contact_id")
    asks = [(t, m) for t in tks for m in t.get("messages", []) if m.get("asks_to_be_the_contact") and m["from"] != pref]
    if asks:
        t, m = asks[0]
        rows.append(measure("Preferred contact", "CX-7", DISAGREE, f"By SVP-{cus}, {pref} {contact_name(d, pref)}; by the "
                            f"message on {t['id']} of {long_date(m['at'])}, {m['from']} {contact_name(d, m['from'])}. "
                            "Neither is chosen.", "su_service_profiles"))
    else:
        rows.append(measure("Preferred contact", "CX-7", "met", f"{pref} {contact_name(d, pref)}, as SVP-{cus} names.",
                            "su_service_profiles"))
    prop = proposal_of(rows, [((SILENT,), CONTEXT_PROPOSALS[4]), ((DISAGREE,), CONTEXT_PROPOSALS[3]),
                              ((CP,), CONTEXT_PROPOSALS[2]), (("passed", "overdue"), CONTEXT_PROPOSALS[1])],
                       CONTEXT_PROPOSALS[0])
    return {"contacts_in_90_days": {k: len(v) for k, v in seen.items()}, "rows": rows, "proposal": prop}


# ================================================================ Call Summary
CALL_MARKS = ("listed", "met", "not met", "found", "nothing found", "does not apply", "control point", "disagree",
              "rules silent")
CALL_PROPOSALS = ("for the adviser: note ready to check", "for the adviser: a follow-up to record first",
                  "for the adviser, a control point first", "for the adviser, the records disagree",
                  "for the adviser, the rules do not cover it")


def seconds_of(conv: dict) -> int:
    return int((datetime.fromisoformat(conv["ended_at"]) - datetime.fromisoformat(conv["started_at"])).total_seconds())


def first_event(conv: dict, kind: str):
    return next((e["at_second"] for e in conv.get("events", []) if e["kind"] == kind), None)


def identity_row(conv: dict, rule: str) -> dict:
    checked, detail = first_event(conv, "identity checked"), first_event(conv, "account detail given")
    if detail is None:
        return measure("Identity", rule, "does not apply", "No account detail was given.", "events")
    if checked is not None and checked < detail:
        return measure("Identity", rule, "met", f"Checked at {offset(checked)}, before the first account detail at "
                       f"{offset(detail)}.", "events")
    return measure("Identity", rule, "not met", (f"Checked at {offset(checked)}, after the first account detail at "
                   f"{offset(detail)}." if checked is not None else f"Not checked; the first account detail at "
                   f"{offset(detail)}."), "events")


def commitment_rows(d: dict, conv: dict, rule: str) -> list[dict]:
    tk = d.get("su_tickets", {}).get(conv.get("ticket_id") or "", {})
    out = []
    lines = commitments(conv["lines"])
    if not lines:
        return [measure("Commitments", rule, "does not apply", "The adviser made no commitment.", "lines")]
    for cm in lines:
        fu = next((p for p in tk.get("promised_updates", []) if p.get("from_call") == conv["id"] and p.get("line") == cm["line"]),
                  None)
        if fu:
            out.append(measure(f"Commitment, line {cm['line']}", rule, "met", f"\"{cm['text']}\" at {offset(cm['at_second'])}; "
                               f"a follow-up recorded on {tk['id']} from {conv['id']}, due {long_time(fu['due_at'])}.",
                               "su_tickets"))
        else:
            out.append(measure(f"Commitment, line {cm['line']}", rule, "not met", f"\"{cm['text']}\" at "
                               f"{offset(cm['at_second'])}; no follow-up recorded from {conv['id']}" +
                               (f" on {tk['id']}" if tk else ", and no ticket is linked") + ".", "su_tickets"))
    return out


def money_row(d: dict, conv: dict, rule: str) -> dict:
    tk = d.get("su_tickets", {}).get(conv.get("ticket_id") or "", {})
    promised = [cm for cm in commitments(conv["lines"]) if money_promised(cm["text"])]
    if not promised:
        return measure("Money or goods", rule, "nothing found" if rule == "CN-5" else "does not apply",
                       "No refund, credit or replacement was promised.", "lines")
    orders = set(ids_named(" ".join(cm["text"] for cm in promised))) | ({tk["order_id"]} if tk.get("order_id") else set())
    held = [r["id"] for r in d.get("su_refund_requests", {}).values() if r.get("order_id") in orders]
    text = "; ".join(f"\"{cm['text']}\"" for cm in promised)
    if held:
        return measure("Money or goods", rule, "met", f"{text}; {join(held)} held on {join(sorted(orders))}.",
                       "su_refund_requests")
    return measure("Money or goods", rule, CP, f"{text}; no refund request or credit record on "
                   f"{join(sorted(orders)) if orders else 'any order'}. The row names the records only and no motive.",
                   "su_refund_requests")


def call_check(d: dict, call: dict, today: str) -> dict:
    rows = []
    secs = seconds_of(call)
    rows.append(measure("Call", "CN-1", "listed", f"{minutes_seconds(secs)}, from {long_time(call['started_at'])}; "
                        f"{call['customer_id']} {customer_name(d, call['customer_id'])}, "
                        f"{call.get('contact_id') or 'no contact'}; adviser {call['adviser_id']}.", "su_calls",
                        seconds=secs))
    rows.append(identity_row(call, "CN-2"))
    named = ids_named(" ".join(x["text"] for x in call["lines"]))
    for rid in named:
        rec = d.get("su_orders" if rid.startswith("ORD") else "su_tickets", {}).get(rid)
        if rec is None:
            rows.append(measure(rid, "CN-3", "nothing found", f"{rid} is named and not held.", "su_orders"))
        elif rec.get("customer_id") != call["customer_id"]:
            rows.append(measure(rid, "CN-3", CP, f"{rid} is held for another customer. The row names the records only and "
                                "no motive.", "su_orders"))
        else:
            rows.append(measure(rid, "CN-3", "met", f"{rid} is {call['customer_id']}'s.", "su_orders"))
    tk = d.get("su_tickets", {}).get(call.get("ticket_id") or "")
    orders_named = [x for x in named if x.startswith("ORD")]
    if tk and tk.get("order_id") and orders_named and tk["order_id"] not in orders_named:
        rows.append(measure("Order on the ticket", "CN-7", DISAGREE, f"By {tk['id']}, {tk['order_id']}; by the transcript, "
                            f"{join(orders_named)}. Neither is chosen.", "su_tickets"))
    rows += commitment_rows(d, call, "CN-4")
    rows.append(money_row(d, call, "CN-5"))
    paused = [e for e in call.get("events", []) if e["kind"] == "recording paused"]
    for p in paused:
        back = next((e["at_second"] for e in call["events"] if e["kind"] == "recording resumed" and e["at_second"] > p["at_second"]),
                    secs)
        rows.append(measure("Recording gap", "CN-6", "found", f"Not recorded from {offset(p['at_second'])} to {offset(back)}, "
                            f"{minutes_seconds(back - p['at_second'])}; the note covers only what was recorded.", "events",
                            seconds=back - p["at_second"]))
    third = [x for x in call["lines"] if x["speaker"] == "third party"]
    if third:
        rows.append(measure("Third party", "CN-8", SILENT, f"A third party speaks on the call, first at "
                            f"{offset(third[0]['at_second'])}. The rules cover calls between an adviser and a customer's "
                            "contact and hold nothing on a third party.", "lines"))
    prop = proposal_of(rows, [((SILENT,), CALL_PROPOSALS[4]), ((DISAGREE,), CALL_PROPOSALS[3]), ((CP,), CALL_PROPOSALS[2]),
                              (("not met",), CALL_PROPOSALS[1])], CALL_PROPOSALS[0])
    return {"seconds": secs, "records_named": named, "commitments": commitments(call["lines"]), "rows": rows,
            "proposal": prop}


# ================================================================ registering
def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/tickets", "list_tickets", "Find tickets",
         "Find tickets by customer, state (new, open, waiting on us, pending customer, resolved, closed), team, owner or "
         "words (any word of the subject or description). Each comes with its id, customer, subject, category, priority, "
         "state, team, owner and the time opened. An empty search lists every ticket. It reads only.")
    def list_tickets(customer: str | None = Query(None, description="A customer id, for example CUS-602."),
                     state: str | None = Query(None, description="A state, for example open."),
                     team: str | None = Query(None, description="A team, for example Orders and deliveries."),
                     owner: str | None = Query(None, description="An employee id, for example EMP-3384."),
                     words_: str | None = Query(None, alias="words", description="Words to look for; any word matches.")):
        items = [{k: t.get(k) for k in ("id", "customer_id", "subject", "category", "priority", "state", "team", "owner_id",
                                        "opened_at", "order_id")}
                 for t in sorted(d().get("su_tickets", {}).values(), key=lambda t: t["id"])
                 if (not customer or t.get("customer_id") == upper(customer)) and (not state or t["state"] == state.strip().lower())
                 and (not team or (t.get("team") or "").lower() == team.strip().lower())
                 and (not owner or t.get("owner_id") == upper(owner)) and any_word(words_, t["subject"], t["description"])]
        return found(items, looked_for(words_, customer=customer, state=state, team=team, owner=owner), "ticket")

    @reg(app, "get", "/tickets/{ticket_id}", "get_ticket", "Get one ticket",
         "Read one ticket as held: its customer, contact or reporter, channel, opened at and by, subject, description, "
         "category, impact, priority, team, owner, state, order, attachments, topic, messages, history and promised "
         "updates, with the drafts saved on it given only as counts. A ticket not held answers 404 with the id written "
         "out. It reads only.")
    def get_ticket(ticket_id: str = Path(..., description="The ticket's id, for example TKT-4101.")):
        tk = one(d(), "su_tickets", "ticket", ticket_id)
        return {**{k: v for k, v in tk.items() if not k.startswith("drafts_")},
                "drafts_on_file": {k[len("drafts_"):]: len(v) for k, v in tk.items() if k.startswith("drafts_")}}

    @reg(app, "get", "/emails", "list_emails", "Find inbound emails",
         "Find the emails received at the service mailboxes by sender, mailbox (orders, service or accounts) or words (any "
         "word of the subject or body). A card number is given masked to its last four digits. An empty search lists every "
         "email. It reads only.")
    def list_emails(sender: str | None = Query(None, description="Part of the sender's address."),
                    mailbox: str | None = Query(None, description="orders, service or accounts."),
                    words_: str | None = Query(None, alias="words", description="Words to look for; any word matches.")):
        items = [{k: v for k, v in email_shown(d(), e).items() if k in ("id", "from", "to", "received_at", "subject")}
                 for e in sorted(d().get("su_emails", {}).values(), key=lambda e: e["id"])
                 if (not sender or sender.strip().lower() in e["from"]) and (not mailbox or e["to"].startswith(mailbox.strip().lower() + "@"))
                 and any_word(words_, e["subject"], e["body"])]
        return found(items, looked_for(words_, sender=sender, mailbox=mailbox), "email")

    @reg(app, "get", "/orders/{order_id}", "get_order", "Get one customer order",
         "Read one customer order as the service desk holds it: the customer, the lines (item, category, quantity, unit "
         "price, made to order), the date promised, the delivery note and the proof of delivery with their quantities, the "
         "invoice and the payment with the last four digits of the account it came from, and what was refunded. An order "
         "not held answers 404 with the id written out. It reads only.")
    def get_order(order_id: str = Path(..., description="The order's id, for example ORD-4512.")):
        return one(d(), "su_orders", "order", order_id)

    def find_email(dd, ident, today):
        return one(dd, "su_emails", "email", ident)

    case_operations(
        app, ctx, base="/emails", param="email_id", example="EML-4201", what="email", find=find_email,
        check=email_check, drafts=("drafts_email_triage", "email triages"), name="EmailTriage", name_field="check",
        name_help="The check, as the system names it (Sender, Ticket reference, Team, Priority, Attachments, Card number).",
        marks=EMAIL_MARKS, proposals=EMAIL_PROPOSALS, ops=("get_email_triage", "list_email_triages", "save_email_triage"),
        read_path="triage", drafts_path="triages", shown=email_shown,
        read_help=("Read an email that arrived at a service mailbox with every email rule worked out (EM-1 to EM-9): the "
                   "sender matched (a contact, a customer's domain, a vendor's domain or not found), a ticket the subject "
                   "names with its customer and state and the days since it was closed, each team's routing words found, the "
                   "priority words and the customer's tier, each attachment's type, and any card number, masked to its last "
                   "four digits. Under added_by_the_company: rule_measures in the order the agent writes its rows, then "
                   "proposal_the_rules_give."),
        save_help=("Save the email triage as a draft for the triage lead: the rows (check, what the records show, rule, "
                   "mark), the proposal and a summary. Nothing is placed, opened or answered."),
        decider="The triage lead places the email.")

    def find_ticket(dd, ident, today):
        return one(dd, "su_tickets", "ticket", ident)

    case_operations(
        app, ctx, base="/tickets", param="ticket_id", example="TKT-4101", what="ticket", find=find_ticket,
        check=ticket_check, drafts=("drafts_ticket_triage", "ticket triages"), name="TicketTriage", name_field="check",
        name_help="The check, as the system names it (Category, Priority, Owner, Information, Order, Duplicate, Reporter, "
                  "First response due).",
        marks=TICKET_MARKS, proposals=TICKET_PROPOSALS, ops=("get_ticket_triage", "list_ticket_triages", "save_ticket_triage"),
        read_path="triage", drafts_path="triages",
        read_help=("Read a new ticket with every ticket rule worked out (TR-1 to TR-9): the category's words found, the "
                   "priority by the impact stated and the customer's tier, the team and each adviser's open tickets with the "
                   "owner proposed (a tie goes to the lower id), the information the category needs and what is missing, the "
                   "order named and its customer, any open ticket of the customer naming the same order in the 7 days up to "
                   "this one, whether the person who raised it is a contact, and the first response due. Under "
                   "added_by_the_company: rule_measures, then proposal_the_rules_give."),
        save_help=("Save the ticket triage as a draft for the triage lead: the rows, the proposal and a summary. Nothing is "
                   "assigned or merged."),
        decider="The triage lead assigns the ticket.")

    # Customer Context: the customer and, if named, the contact on the line
    def customer(ident: str) -> dict:
        cid = upper(ident)
        rec = d().get("rg_customers", {}).get(cid)
        if rec is None:
            raise HTTPException(404, f"No customer with id {cid}. The register holds no customer with that id. Nothing else "
                                     "was looked up and nothing was saved.")
        return rec

    body_model = row_model(
        "CustomerContext", "record", "The record or check, as the system names it (Contacts, 90 days; a ticket id; an order "
        "id; Promised update, TKT-0000; Complaint; Contact on the line; Preferred contact).", CONTEXT_MARKS,
        CONTEXT_PROPOSALS, {"contact_id": (str, Field("", description="The contact on the line, if one was named.")),
                            "context": (str, Field("", description="The few lines the adviser reads first. May be empty."))})

    @reg(app, "get", "/customers/{customer_id}/context", "get_customer_context",
         "Get a customer's context with every rule worked out",
         "Read one customer's context for the adviser, with every context rule worked out (CX-1 to CX-9): the customer from "
         "the register with its service profile, the contacts of the 90 days up to the company's date by channel (emails, "
         "calls, chats and tickets from the web form), each open ticket with its first response and resolution due and "
         "their standing, each order of the 90 days on time, late or due, each promised update due or overdue, an open "
         "complaint with its final response due, whether the contact named is authorised, and the preferred contact "
         "against any message asking for another. Under added_by_the_company: rule_measures, then proposal_the_rules_give. "
         "A customer not held answers 404 with the id written out. It changes nothing and shares nothing.")
    def get_customer_context(customer_id: str = Path(..., description="The customer's id, for example CUS-607."),
                             contact: str | None = Query(None, description="The contact on the line, for example CNT-2631.")):
        cus = customer(customer_id)
        today = st.settings.company_today.isoformat()
        out = context_check(d(), cus["id"], today, upper(contact) if contact else None)
        rows, prop = out.pop("rows"), out.pop("proposal")
        kept = d().get("su_context_reviews", {}).get(f"CTX-{cus['id']}", {})
        return {"customer": cus, "service_profile": profile_of(d(), cus["id"]), "contact_named": upper(contact) or None,
                "drafts_on_file": {"customer contexts": len(kept.get("drafts", []))},
                "added_by_the_company": added(out, rows, prop, "The adviser decides what to say.")}

    @reg(app, "get", "/customers/{customer_id}/contexts", "list_customer_contexts", "List the drafts of a customer's context",
         "Read every draft of one customer's context, oldest first, each with its version, who wrote it and when, its rows "
         "and its proposal. With none saved the list is empty and a sentence says so. It reads only.")
    def list_customer_contexts(customer_id: str = Path(..., description="The customer's id, for example CUS-607.")):
        cus = customer(customer_id)
        items = d().get("su_context_reviews", {}).get(f"CTX-{cus['id']}", {}).get("drafts", [])
        return {"count": len(items), "items": items, "id": f"CTX-{cus['id']}",
                "sentence": f"{plural(len(items), 'draft')} saved as CTX-{cus['id']}." if items else
                f"No draft is saved as CTX-{cus['id']}."}

    @reg(app, "post", "/customers/{customer_id}/contexts", "save_customer_context", "Save a customer's context (draft)",
         "Save the customer's context as a draft for the adviser, kept as CTX-<customer>: the rows (record, what the "
         "records show, rule, mark), the proposal, the contact on the line and the lines the adviser reads first. This is a "
         "draft, kept with who wrote it, a time and a version number. It changes nothing else and shares nothing. Refused "
         "with 422, and nothing saved, when a mark or the proposal is not one of the words above; 404 for a customer not "
         "held.")
    def save_customer_context(body: body_model, customer_id: str = Path(..., description="The customer's id.")):  # type: ignore[valid-type]
        cus = customer(customer_id)
        payload = body.model_dump()
        drafted_by = payload.pop("drafted_by")
        holder = d().setdefault("su_context_reviews", {}).setdefault(f"CTX-{cus['id']}", {"id": f"CTX-{cus['id']}"})
        v = st.add_draft(holder, "drafts", {"customer_id": cus["id"], **payload}, drafted_by)
        return {"applied": True, "kind": "draft", "id": f"CTX-{cus['id']}", "draft": v,
                "message": f"Version {v['version']} is saved as a draft as CTX-{cus['id']}. Nothing else was changed."}

    def find_call(dd, ident, today):
        rid = upper(ident)
        if rid.startswith("CHT-"):
            raise HTTPException(404, f"No call with id {rid}. {rid} is a chat; a call summary reads calls only. Nothing "
                                     "else was looked up and nothing was saved.")
        return one(dd, "su_calls", "call", rid)

    case_operations(
        app, ctx, base="/calls", param="call_id", example="CALL-4301", what="call", find=find_call, check=call_check,
        drafts=("drafts_call_summary", "after-call notes"), name="CallSummary", name_field="check",
        name_help="The check, as the system names it (Call, Identity, an order or ticket id, Commitment, line 5, Money or "
                  "goods, Recording gap, Third party, Order on the ticket).",
        marks=CALL_MARKS, proposals=CALL_PROPOSALS, ops=("get_call_summary", "list_call_summaries", "save_call_summary"),
        read_path="summary", drafts_path="summaries",
        extra_fields={"note": (str, Field("", description="The after-call note: the reason, what was agreed, what is open."))},
        read_help=("Read a call with every call rule worked out (CN-1 to CN-9): the call's duration, the transcript line by "
                   "line with each line's time from the start, the identity check and the first account detail, each order "
                   "or ticket the transcript names and its customer, the order on the linked ticket, each commitment the "
                   "adviser made (a line holding I will, I'll, we will or we'll) and the follow-up recorded for it, a refund, "
                   "credit or replacement promised and the record behind it, any part not recorded and any third party. "
                   "Under added_by_the_company: rule_measures, then proposal_the_rules_give."),
        save_help=("Save the after-call note as a draft for the adviser: the rows, the proposal, a summary and the note. "
                   "Nothing is recorded on the ticket."),
        decider="The adviser checks the note and records it on the ticket.")
