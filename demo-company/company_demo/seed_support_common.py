"""Builders the three parts of the support seed share: a customer order as the service desk holds it, a ticket with its
messages and history, an email, a call or a chat with its transcript and events. Every date and time is built from the
company date with at(today, days_ago, "HH:MM"); nothing here is a fixed date."""

from __future__ import annotations

from datetime import date

from .seed_common import at, d_ago

MAILBOXES = {"orders": "orders@tarnwell-group.example", "service": "service@tarnwell-group.example",
             "accounts": "accounts@tarnwell-group.example"}


def when(today: date, day: int, clock: str = "09:00") -> str:
    return at(today, day, clock)


def line(n: int, item: str, category: str, quantity: int, unit_price: float, made_to_order: bool = False,
         code: str | None = None) -> dict:
    return {"line": n, "item": item, "item_code": code or f"TW-{category[:3].upper()}-{n:02d}", "category": category,
            "quantity": quantity, "unit_price": unit_price, "made_to_order": made_to_order}


def order(today: date, oid: str, customer: str, entity: str, ordered: int, promised: int, lines: list,
          delivered: int | None = None, delivered_qty: dict | None = None, pod: int | None = None,
          pod_qty: dict | None = None, invoice_total: float | None = None, paid: int | None = None,
          account_ending: str | None = None, currency: str = "USD", rate: float | None = None,
          balance_promised: int | None = None, note: str | None = None) -> dict:
    """An order. delivered: the day of the delivery note (None: not delivered); delivered_qty: line -> quantity where the
    note gives less than ordered. pod: the day the proof of delivery was signed (default the note's day); pod_qty likewise.
    paid: the day the invoice was paid (None: unpaid)."""
    num = oid.split("-")[1]
    total = invoice_total if invoice_total is not None else round(sum(x["quantity"] * x["unit_price"] for x in lines), 2)
    dn = None
    if delivered is not None:
        dq = delivered_qty or {}
        dn = {"id": f"DN-66{num[1:]}", "date": d_ago(today, delivered),
              "lines": [{"line": x["line"], "quantity": dq.get(x["line"], x["quantity"])} for x in lines]}
        if note:
            dn["note"] = note
    proof = None
    if delivered is not None:
        pq = pod_qty or delivered_qty or {}
        proof = {"signed_on": d_ago(today, pod if pod is not None else delivered), "signed_by": "the customer's storeman",
                 "lines": [{"line": x["line"], "quantity": pq.get(x["line"], x["quantity"])} for x in lines]}
    payment = None
    if paid is not None:
        payment = {"paid_on": d_ago(today, paid), "amount": total, "currency": currency, "account_ending": account_ending}
        if rate is not None:
            payment["usd_to_the_unit_at_payment"] = rate
    return {"id": oid, "customer_id": customer, "entity_id": entity, "ordered_on": d_ago(today, ordered),
            "promised_on": d_ago(today, promised), "lines": lines, "delivery_note": dn, "proof_of_delivery": proof,
            "balance_promised_on": d_ago(today, balance_promised) if balance_promised is not None else None,
            "invoice": {"number": f"TD-INV-55{num[1:]}", "total": total, "currency": currency},
            "payment": payment, "refunded": []}


def msg(today: date, day: int, clock: str, sender: str, text: str, direction: str = "in", **extra) -> dict:
    """A message on a ticket. sender: a contact id, an employee id or a person described in words."""
    return {"at": at(today, day, clock), "from": sender, "direction": direction, "text": text, **extra}


def hist(today: date, day: int, clock: str, by: str, what: str, **extra) -> dict:
    return {"at": at(today, day, clock), "by": by, "what": what, **extra}


def promise(today: date, day: int, clock: str, by: str, recorded: tuple, what: str, from_call: str | None = None,
            line_no: int | None = None, given: tuple | None = None) -> dict:
    return {"due_at": at(today, day, clock), "recorded_by": by, "recorded_at": at(today, *recorded), "what": what,
            "from_call": from_call, "line": line_no, "given_at": at(today, *given) if given else None}


def ticket(today: date, tid: str, customer: str | None, contact: str | None, channel: str, opened: tuple, opened_by: str,
           subject: str, description: str, category: str, impact: str, priority: str, state: str,
           owner: str | None = None, team: str | None = None, order_id: str | None = None, first_response: tuple | None = None,
           resolved: tuple | None = None, closed: tuple | None = None, messages: list | None = None,
           history: list | None = None, promised: list | None = None, attachments: list | None = None,
           topic: str | None = None, reporter: str | None = None, **extra) -> dict:
    opened_at = at(today, *opened)
    return {"id": tid, "customer_id": customer, "contact_id": contact, "reporter": reporter, "channel": channel,
            "opened_at": opened_at, "opened_by": opened_by, "subject": subject, "description": description,
            "category": category, "impact": impact, "priority": priority, "team": team, "owner_id": owner, "state": state,
            "order_id": order_id, "invoice_number": extra.pop("invoice_number", None),
            "site_address": extra.pop("site_address", None), "job_number": extra.pop("job_number", None),
            "asset_tag": extra.pop("asset_tag", None), "attachments": attachments or [], "topic_id": topic,
            "first_response_at": at(today, *first_response) if first_response else None,
            "resolved_at": at(today, *resolved) if resolved else None, "closed_at": at(today, *closed) if closed else None,
            "messages": messages or [], "history": [{"at": opened_at, "by": opened_by, "what": "opened"}] + (history or []),
            "promised_updates": promised or [], **extra}


def email(today: date, eid: str, sender: str, mailbox: str, day: int, clock: str, subject: str, body: str,
          attachments: list | None = None, customer: str | None = None, topic: str | None = None) -> dict:
    return {"id": eid, "from": sender, "to": MAILBOXES[mailbox], "received_at": at(today, day, clock), "subject": subject,
            "body": body, "attachments": attachments or [], "customer_id": customer, "topic_id": topic}


def say(second: int, speaker: str, text: str) -> dict:
    return {"at_second": second, "speaker": speaker, "text": text}


def conversation(today: date, cid: str, channel: str, customer: str, contact: str | None, adviser: str, day: int,
                 clock: str, seconds: int, ticket_id: str | None, wrap_up: str | None, lines: list,
                 events: list | None = None, topic: str | None = None, articles: list | None = None, **extra) -> dict:
    """A call (CALL-) or a chat (CHT-): its transcript line by line, each line's second from the start, and its events."""
    from datetime import datetime, timedelta
    start = at(today, day, clock)
    end = (datetime.fromisoformat(start) + timedelta(seconds=seconds)).isoformat(timespec="seconds")
    return {"id": cid, "channel": channel, "customer_id": customer, "contact_id": contact, "adviser_id": adviser,
            "started_at": start, "ended_at": end, "ticket_id": ticket_id, "wrap_up": wrap_up, "topic_id": topic,
            "lines": lines, "events": events or [], "articles_sent": articles or [],
            "asked_not_to_keep": extra.pop("asked_not_to_keep", False), **extra}


def ev(second: int, kind: str, **extra) -> dict:
    return {"at_second": second, "kind": kind, **extra}


def merge(*parts: dict) -> dict:
    """Record sets of several builders, merged by id; an id given twice stops the build."""
    out: dict = {}
    for part in parts:
        for name, records in part.items():
            held = out.setdefault(name, {})
            twice = set(held) & set(records)
            if twice:
                raise ValueError(f"ids given twice in {name}: {sorted(twice)}")
            held.update(records)
    return out
