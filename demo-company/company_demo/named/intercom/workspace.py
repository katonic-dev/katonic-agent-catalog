"""The company's support records as the product's records: conversations, contacts, companies, articles, teammates and
teams.

Every function here reads. None of them changes the store, not even to keep a result. A record comes out with every
field of the vendor's layout, in the vendor's order. A field the company holds nothing for is null, or an empty list in
the vendor's own list layout. README.md beside this file says, field by field, where a value comes from.

A ticket is a conversation that carries ticket details, as in the product. An email, a call, a chat and a service
conversation are conversations too. The company keeps a state, a holder and a history on a ticket only. The door writes
the same keys on the other kinds when it first changes one, and they are read here from then on:

    state, snoozed_until, owner_id, team, history

"Has the key" means that the key is on the record, whatever its value.
"""

from __future__ import annotations

import re

from ...systems.support_contacts import email_sender
from ...systems.support_shared import profile_of, service_level
from . import ids
from .shared import as_html, masked, moment, still_ahead, teammates, unix

WORKSPACE = "tarnwell-simulated"
TICKETS, EMAILS, CALLS, CHATS, SERVICE = RECORD_SETS = tuple(name for _, name in ids.KINDS.values())
LOCALE = "en"

PRIORITIES = {"low": "low", "normal": "medium", "high": "high", "urgent": "urgent"}
TICKET_STATES = {"new": "submitted", "open": "in_progress", "waiting on us": "in_progress",
                 "pending customer": "waiting_on_customer", "resolved": "resolved", "closed": "resolved"}
SOURCE_TYPES = {"phone": "phone_call", "call": "phone_call", "email": "email", "chat": "conversation",
                "web form": "conversation"}
SLA_STATUS = {"within": "hit", "passed": "missed"}  # of a first response that was given
TICKET_FIELDS = ("order_id", "invoice_number", "site_address", "job_number", "asset_tag")
# a fixed table, and not the table of the machine the service runs on
CONTENT_TYPES = {
    "pdf": "application/pdf", "jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png", "csv": "text/csv",
    "zip": "application/zip", "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"}
CUSTOMER = ("caller", "customer")  # the words the company uses for the customer who speaks
UPDATED = "conversation_attribute_updated_by_admin"
_NAMED_TICKET = re.compile(r"\[(TKT-\d+)\]")


# ------------------------------------------------------------------ small pieces
def _number(key: str) -> int:
    return int(key.rsplit("-", 1)[1])


def _between(start, end) -> int | None:
    """Seconds from one time to another, both in Unix seconds, or None when one is not held."""
    return None if start is None or end is None else end - start


def _is(key, letters: str) -> bool:
    return isinstance(key, str) and key.startswith(f"{letters}-")


def _list(rows: list) -> dict:
    """The list layout of a contact's companies, tags and notes."""
    return {"data": rows, "url": None, "total_count": len(rows), "has_more": False}


def _no_tags() -> dict:
    return {"type": "tag.list", "tags": []}


def _attachments(names) -> list[dict]:
    return [{"type": "upload", "name": name, "url": None,
             "content_type": CONTENT_TYPES.get(name.rsplit(".", 1)[-1].lower()) if "." in name else None,
             "filesize": None, "width": None, "height": None} for name in names or []]


def _author(store, who) -> dict:
    """Who wrote: a contact of the company, an employee, or a word such as "web form"."""
    if _is(who, "CNT"):
        held = store.data["su_contacts"].get(who, {})
        return {"type": "user", "id": ids.contact_id(who), "name": held.get("name"), "email": held.get("email")}
    if _is(who, "EMP"):
        return {"type": "admin", "id": str(ids.admin_id(who)),
                "name": store.data["rg_employees"].get(who, {}).get("name"), "email": None}
    return {"type": "bot", "id": None, "name": who, "email": None}


def _named_only(kind: str, name, email=None) -> dict:
    """An author the company holds no record of."""
    return {"type": kind, "id": None, "name": name, "email": email}


def team_named(store, name) -> dict | None:
    """The team of the company with this name. A ticket holds the name of its team, not its key."""
    return next((team for team in store.data["su_teams"].values() if team["name"] == name), None) if name else None


# ------------------------------------------------------------------ what a record holds, by kind
def _started(record_set: str, record: dict) -> str | None:
    return record.get({TICKETS: "opened_at", EMAILS: "received_at"}.get(record_set, "started_at"))


def _ended(record_set: str, record: dict) -> str | None:
    """The time a call, a chat or a service conversation ended. None for a ticket and an email."""
    if record_set == SERVICE:
        start = unix(record.get("started_at"))
        return None if start is None else moment(start + record["length_seconds"])
    return record.get("ended_at") if record_set in (CALLS, CHATS) else None


def _person(store, record_set: str, record: dict) -> str | None:
    """The key of the contact a conversation is with, or None when the company holds no such contact."""
    if record_set == EMAILS:
        return email_sender(store.data, record["from"])["contact_id"]
    if record_set == SERVICE:
        named = [key for key, held in store.data["su_contacts"].items()
                 if held["name"] == record["contact_name"] and record["customer_id"] in held["customer_ids"]]
        return named[0] if len(named) == 1 else None
    return record.get("contact_id")


def _customer(store, record_set: str, record: dict) -> dict:
    """The author of the source, and of every line the customer speaks."""
    person = _person(store, record_set, record)
    if person:
        return _author(store, person)
    if record_set == EMAILS:
        return _named_only("user", None, record["from"])
    return _named_only("user", record.get("contact_name" if record_set == SERVICE else "reporter"))


def _first_said(record: dict) -> int | None:
    """The place in lines of the first thing the customer says: it is the source of the conversation, not a part."""
    return next((i for i, line in enumerate(record.get("lines") or []) if line["speaker"] in CUSTOMER), None)


def _exchanges(store, record_set: str, record: dict) -> list[tuple[int, bool, str | None]]:
    """What was said between the customer and a teammate: (Unix seconds, whether the customer said it, the contact)."""
    person = _person(store, record_set, record)
    if record_set == TICKETS:
        return [(unix(said["at"]), said["direction"] == "in", said["from"] if said["direction"] == "in" else person)
                for said in record["messages"]]
    start = unix(_started(record_set, record))
    if record_set == EMAILS:
        return [(start, True, person)]
    return [(start + line["at_second"], line["speaker"] in CUSTOMER, person) for line in record["lines"]
            if line["speaker"] in CUSTOMER or line["speaker"] == "adviser"]


def latest_moment(record_set: str, record: dict) -> str | None:
    """The latest moment at which something happened on the record, never a time that is still to come."""
    held = [_started(record_set, record), _ended(record_set, record)]
    if record_set == TICKETS:
        held += [record.get("first_response_at"), record.get("resolved_at"), record.get("closed_at")]
        held += [said.get("at") for said in record.get("messages") or []]
        held += [promise.get(field) for promise in record.get("promised_updates") or []
                 for field in ("recorded_at", "given_at")]
    held += [entry.get("at") for entry in record.get("history") or []]
    return max((time for time in held if time), key=unix, default=None)


def state_of(record_set: str, record: dict, today) -> str:
    """open, snoozed or closed. A call, a chat and a service conversation have ended until a door writes a state."""
    default = "closed" if record_set in (CALLS, CHATS, SERVICE) else "open"
    if record.get("state", default) == "closed":
        return "closed"
    return "snoozed" if still_ahead(record.get("snoozed_until"), today) else "open"


def holder(store, record_set: str, record: dict) -> tuple[str | None, str | None]:
    """(the employee's key, the NAME of the team) the conversation is with, each or None."""
    owner = team = None
    if record_set in (CALLS, CHATS):
        owner = record.get("adviser_id")
        team = next((held["name"] for held in store.data["su_teams"].values() if owner in held["advisers"]), None)
    elif record_set == EMAILS:
        mailbox = record["to"].split("@")[0].lower()
        team = next((held["name"] for held in store.data["su_teams"].values()
                     if held.get("mailbox_of_its_own") == mailbox), None)
    return record.get("owner_id", owner), record.get("team", team)


def _team_number(store, name) -> int | None:
    found = team_named(store, name)
    return ids.team_id(found["id"]) if found else None


# ------------------------------------------------------------------ the parts of a conversation
def _event(name: str, value) -> dict:
    return {"attribute": {"name": name}, "value": {"name": value}}


def _entry_part(store, entry: dict) -> dict:
    """What an entry of the history gives to its part: part_type, and where it has them body, assigned_to and
    event_details."""
    what, before, after = entry["what"], entry.get("from"), entry.get("to")
    if what == "note":
        return {"part_type": "note_and_unsnooze" if entry.get("unsnoozed") is True else "note",
                "body": as_html(entry.get("text"))}
    if what == "assigned":
        team = _team_number(store, entry.get("team_to"))
        to = None
        if entry.get("owner_to"):
            to = {"type": "admin", "id": str(ids.admin_id(entry["owner_to"]))}
        elif team:
            to = {"type": "team", "id": str(team)}
        return {"part_type": "assign_and_reopen" if before == "closed" else "assignment", "assigned_to": to}
    if what == "state changed":
        if "closed" in (before, after):
            return {"part_type": "close" if after == "closed" else "open"}
        return {"part_type": UPDATED, "event_details": _event("company_state", after)}
    if what in ("reopened", "unsnoozed"):
        return {"part_type": "open"}
    if what == "snoozed":
        return {"part_type": "snoozed"}
    if what in ("priority set", "priority changed"):
        return {"part_type": UPDATED, "event_details": _event("priority", PRIORITIES.get(after, after))}
    if what == "resolved":
        return {"part_type": UPDATED, "event_details": _event("ticket_state", "resolved")}
    if what == "acknowledged":
        return {"part_type": UPDATED, "event_details": _event("first_response", "recorded")}
    return {"part_type": UPDATED, "event_details": _event("history", what)}  # a word not known here is never dropped


def _parts(store, record_set: str, record: dict) -> list[dict]:
    """Every part, in the order that never changes: by time, what was said before the history at the same time."""
    rows: list[tuple[int, dict, dict]] = []  # (the time, the author, what the part has of its own)
    if record_set == TICKETS:
        rows += [(unix(said["at"]), _author(store, said["from"]),
                  {"part_type": "comment", "body": as_html(said["text"])}) for said in record["messages"]]
    elif record_set != EMAILS:
        speakers = dict.fromkeys(CUSTOMER, _customer(store, record_set, record))
        speakers["adviser"] = (_author(store, record["adviser_id"]) if record.get("adviser_id")
                               else _named_only("admin", "adviser"))
        source, start = _first_said(record), unix(record["started_at"])
        rows += [(start + line["at_second"], speakers.get(line["speaker"]) or _named_only("user", line["speaker"]),
                  {"part_type": "comment", "body": as_html(line["text"])})
                 for i, line in enumerate(record["lines"]) if i != source]
    rows += [(unix(entry["at"]), _author(store, entry.get("by")), _entry_part(store, entry))
             for entry in record.get("history") or [] if entry["what"] != "opened"]
    rows.sort(key=lambda row: row[0])  # a stable sort: rows of one time keep the order above
    conversation_id = ids.conversation_id(record["id"])
    return [{
        "type": "conversation_part",
        "id": ids.part_id(conversation_id, place),
        "part_type": own["part_type"],
        "body": own.get("body"),
        "created_at": at,
        "updated_at": at,
        "notified_at": at,
        "user_ip": None,
        "assigned_to": own.get("assigned_to"),
        "admin_assignee_id": None,
        "team_assignee_id": None,
        "author": dict(author),
        "attachments": [],
        "external_id": None,
        "redacted": False,
        "receipts": None,
        "email_message_metadata": None,
        "metadata": None,
        "state": None,
        "tags": [],
        "event_details": own.get("event_details"),
        "app_package_code": None,
        "translations": None,
    } for place, (at, author, own) in enumerate(rows, start=1)]


# ------------------------------------------------------------------ the pieces of a conversation
def _source(store, record_set: str, record: dict) -> dict:
    if record_set == TICKETS:
        kind, subject, body = record["channel"], record["subject"], record["description"]
    elif record_set == EMAILS:
        kind, subject, body = "email", masked(record["subject"]), masked(record["body"])
    else:
        said = _first_said(record)
        kind, subject, body = record["channel"], None, None if said is None else record["lines"][said]["text"]
    return {
        "type": SOURCE_TYPES.get(kind, "conversation"),
        "id": None,
        "delivered_as": "customer_initiated",
        "user_ip": None,
        "recipients": ([{"type": "to", "email": record["to"], "drop_reason": None}] if record_set == EMAILS else None),
        "reply_to": None,
        "subject": subject,
        "body": as_html(body),
        "author": _customer(store, record_set, record),
        "attachments": _attachments(record.get("attachments")),
        "url": None,
        "redacted": False,
        "email_message_metadata": None,
    }


def _contacts(store, record_set: str, record: dict) -> dict:
    """The people on the record that the company holds as contacts: the one it is with first, then the others."""
    keys = [_person(store, record_set, record)]
    keys += [said["from"] for said in record.get("messages") or []]
    keys += [entry.get("by") for entry in record.get("history") or []]
    held = store.data["su_contacts"]
    return {"type": "contact.list", "contacts": [
        {"type": "contact", "id": ids.contact_id(key), "external_id": key, "email": held[key]["email"]}
        for key in dict.fromkeys(keys) if key in held]}


def _teammates(store, record_set: str, record: dict) -> dict:
    """Every employee who wrote on the record, handled it or holds it, by id."""
    keys = [holder(store, record_set, record)[0], record.get("adviser_id"), record.get("opened_by")]
    keys += [said["from"] for said in record.get("messages") or []]
    keys += [promise.get("recorded_by") for promise in record.get("promised_updates") or []]
    keys += [entry.get(field) for entry in record.get("history") or [] for field in ("by", "owner_from", "owner_to")]
    return {"type": "admin.list", "admins": [
        {"type": "admin", "id": str(number)}
        for number in sorted({ids.admin_id(key) for key in keys if _is(key, "EMP")})]}


def _company_short(store, key) -> dict | None:
    held = store.data["rg_customers"].get(key) if key else None
    return held and {"type": "company", "id": ids.company_id(key), "name": held["name"], "company_id": key}


def _ticket_of(record_set: str, record: dict) -> str | None:
    """The ticket a call or a chat is tied to, or the one an email names in square brackets in its subject."""
    if record_set == EMAILS:
        named = _NAMED_TICKET.search(record["subject"].upper())
        return named.group(1) if named else None
    return record.get("ticket_id") if record_set in (CALLS, CHATS) else None


def _linked(store, record_set: str, record: dict) -> dict:
    if record_set == TICKETS:
        keys = [other["id"] for name in (EMAILS, CALLS, CHATS) for other in store.data[name].values()
                if _ticket_of(name, other) == record["id"]]
    else:
        ticket = _ticket_of(record_set, record)
        keys = [ticket] if ticket in store.data[TICKETS] else []
    rows = sorted((int(ids.conversation_id(key)), _is(key, "TKT")) for key in keys)
    return {"type": "list", "total_count": len(rows), "has_more": False, "data": [
        {"type": "ticket" if ticket else "conversation", "id": str(number), "category": "Customer" if ticket else None}
        for number, ticket in rows]}


def _topics(store, record: dict) -> dict:
    held = store.data["su_topics"].get(record.get("topic_id"))
    rows = [{"type": "topic", "id": _number(held["id"]), "name": held["title"]}] if held else []
    return {"type": "topic.list", "topics": rows, "total_count": len(rows)}


def _promise(promise: dict) -> str:
    given = f" (given {promise['given_at']})" if promise.get("given_at") else ""
    return f"due {promise['due_at']}: {promise['what']}{given}"


def _attributes(record_set: str, record: dict) -> dict:
    """The company's own facts that have no field in the product. The company's key comes first, on every kind."""
    out = {"company_key": record["id"]}
    if record_set == TICKETS:
        out |= {"company_state": record["state"], "category": record["category"], "impact": record["impact"],
                "opened_by": record["opened_by"]}
        out |= {field: record[field] for field in TICKET_FIELDS if record.get(field)}
        if record.get("resolved_at"):  # the product has a time for a close, none for a ticket marked resolved
            out["resolved_at"] = unix(record["resolved_at"])
        if record.get("promised_updates"):
            out["promised_updates"] = "; ".join(_promise(promise) for promise in record["promised_updates"])
    elif record_set == EMAILS:
        out["mailbox"] = record["to"]
    elif record_set == SERVICE:
        gap = record.get("recording_gap")
        out["recording_gap"] = f"{gap['seconds']} s from {gap['from_second']} s" if gap else None
    else:
        out |= {"wrap_up": record.get("wrap_up"), "asked_not_to_keep": record.get("asked_not_to_keep"),
                "articles_sent": ",".join(ids.article_id(key) for key in record.get("articles_sent") or []) or None,
                "events": "; ".join(f"{event['kind']} at {event['at_second']} s"
                                    for event in record.get("events") or []) or None}
        if record.get("promised_callback_on"):
            out["promised_callback_on"] = record["promised_callback_on"]
    return out


def _ticket_details(record: dict) -> dict:
    fields = {field: record.get(field) for field in (*TICKET_FIELDS, "impact")}
    return {
        "type": "ticket",
        "id": int(ids.conversation_id(record["id"])),
        "url": None,
        "custom_attributes": {name: {"value": value, "type": "string"} for name, value in fields.items()},
        "state": TICKET_STATES.get(record["state"], "resolved"),  # to the company, any other word has ended (is_open)
        "ticket_type": record["category"],
        "ticket_type_description": None,
        "ticket_type_emoji": None,
        "ticket_custom_state_admin_label": record["state"],
        "ticket_custom_state_user_label": record["state"],
    }


def _sla(record: dict, today) -> dict:
    """The first response, measured by the company's own function at the priority the ticket holds.

    A key account's ticket is held at its raised priority already (SV-4), so it is not raised a second time.
    """
    level = service_level(record, str(today))
    status = SLA_STATUS[level["first_response"]]
    if status == "hit" and not level["first_response_at"]:
        status = "active"
    return {"type": "conversation_sla_summary", "sla_name": f"First response, {level['priority']}",
            "sla_status": status}


def _statistics(store, record_set: str, record: dict, count: int) -> dict:
    """Only what the record holds. The company records no assignment times."""
    start, end, ticket = unix(_started(record_set, record)), unix(_ended(record_set, record)), record_set == TICKETS
    said = _exchanges(store, record_set, record)
    by_customer = [at for at, customer, _ in said if customer]
    by_teammate = [at for at, customer, _ in said if not customer]
    first_contact = start if ticket else min(by_customer, default=None)
    first_admin = unix(record.get("first_response_at")) if ticket else min(by_teammate, default=None)
    if ticket:  # the opening is the customer's first word, the company's first response a teammate's first reply
        by_customer, by_teammate = [*by_customer, first_contact], [*by_teammate, first_admin]
    last_contact = max((at for at in by_customer if at is not None), default=None)
    last_admin = max((at for at in by_teammate if at is not None), default=None)
    history = record.get("history") or []
    closings = [(unix(entry["at"]), entry.get("by")) for entry in history if entry.get("to") == "closed"]
    earlier = [unix(entry["was_closed_at"]) for entry in history if entry.get("was_closed_at")]
    for ended in (*earlier, unix(record.get("closed_at")) if ticket else end):  # closings no entry was written for
        if ended is not None and ended not in [at for at, _ in closings]:
            closings.append((ended, None))
    first_close = min(closings, key=lambda row: row[0], default=(None, None))[0]
    last_close, closed_by = max(closings, key=lambda row: row[0], default=(None, None))
    return {
        "type": "conversation_statistics",
        "time_to_assignment": None,
        "time_to_admin_reply": _between(start, first_admin),
        "time_to_first_close": _between(start, first_close),
        "time_to_last_close": _between(start, last_close),
        "median_time_to_reply": None,
        "first_contact_reply_at": first_contact,
        "first_assignment_at": None,
        "first_admin_reply_at": first_admin,
        "first_close_at": first_close,
        "last_assignment_at": None,
        "last_assignment_admin_reply_at": None,
        "last_contact_reply_at": last_contact,
        "last_admin_reply_at": last_admin,
        "last_close_at": last_close,
        "last_closed_by_id": str(ids.admin_id(closed_by)) if _is(closed_by, "EMP") else None,
        "count_reopens": sum(entry["what"] == "reopened" or entry.get("from") == "closed" for entry in history),
        "count_assignments": None,
        "count_conversation_parts": count,
        "assigned_team_first_response_time": None,
        "assigned_team_first_response_time_in_office_hours": None,
        "handling_time": _between(start, end),
        "adjusted_handling_time": None,
    }


def _waiting_since(statistics: dict) -> int | None:
    """When the customer last spoke on a ticket, if no reply of a teammate is as late: since then the customer waits.

    It is read from the statistics of the same answer, so the two never disagree: the opening counts as the
    customer's word, and the company's first response as a reply, also where the company kept no message of it.
    """
    asked, answered = statistics["last_contact_reply_at"], statistics["last_admin_reply_at"]
    return asked if asked is not None and (answered is None or answered < asked) else None


# ------------------------------------------------------------------ conversations
def conversation(store, today, key, parts: bool = True) -> dict | None:
    """The conversation with this key of the company, or None. parts=False leaves conversation_parts out."""
    record_set = ids.record_set(key)
    record = store.data[record_set].get(key) if record_set else None
    if record is None:
        return None
    ticket, state = record_set == TICKETS, state_of(record_set, record, today)
    owner, team = holder(store, record_set, record)
    source, rows = _source(store, record_set, record), _parts(store, record_set, record)
    statistics = _statistics(store, record_set, record, len(rows))
    word = "email" if record_set == EMAILS else record["channel"]
    said_first = statistics["first_contact_reply_at"]
    out = {
        "type": "conversation",
        "id": ids.conversation_id(key),
        "title": source["subject"],
        "created_at": unix(_started(record_set, record)),
        "updated_at": unix(latest_moment(record_set, record)),
        "waiting_since": _waiting_since(statistics) if ticket else None,
        "snoozed_until": unix(record["snoozed_until"]) if state == "snoozed" else None,
        "open": state != "closed",
        "state": state,
        "read": True,
        "priority": PRIORITIES.get(record.get("priority"), "none"),
        "admin_assignee_id": ids.admin_id(owner) if owner else 0,
        "team_assignee_id": _team_number(store, team) or 0,
        "company": _company_short(store, record.get("customer_id")),
        "tags": _no_tags(),
        "conversation_rating": None,
        "source": source,
        "contacts": _contacts(store, record_set, record),
        "teammates": _teammates(store, record_set, record),
        "custom_attributes": _attributes(record_set, record),
        "topics": _topics(store, record),
        "ticket": _ticket_details(record) if ticket else None,
        "first_contact_reply": (None if said_first is None else
                                {"created_at": said_first, "type": source["type"], "url": None}),
        "sla_applied": _sla(record, today) if ticket else None,
        "statistics": statistics,
        "conversation_parts": {"type": "conversation_part.list", "conversation_parts": rows,
                               "total_count": len(rows), "pages": None},
        "linked_objects": _linked(store, record_set, record),
        "ai_agent_participated": False,
        "ai_agent": None,
        "sales_agent_participated": False,
        "sales_agent": None,
        "channel": {"initial": word, "current": word},
        "external_references": [],
        "monitor_evaluations": [],
        "scorecards": [],
    }
    if not parts:
        del out["conversation_parts"]
    return out


def conversations(store, today) -> list[dict]:
    """Every conversation without its parts: the latest change first, then the highest id."""
    rows = [conversation(store, today, key, parts=False) for name in RECORD_SETS for key in store.data[name]]
    return sorted(rows, key=lambda row: (row["updated_at"] or 0, int(row["id"])), reverse=True)


# ------------------------------------------------------------------ contacts and companies
def contact(store, today, key) -> dict | None:
    """The contact with this key of the company, or None."""
    held = store.data["su_contacts"].get(key)
    if held is None:
        return None
    written, answered = [], []  # the times this contact wrote or spoke, and the times a teammate did to this contact
    for name in RECORD_SETS:
        for record in store.data[name].values():
            for at, customer, person in _exchanges(store, name, record):
                if person == key:
                    (written if customer else answered).append(at)
            if name == TICKETS and record["contact_id"] == key and record.get("first_response_at"):
                answered.append(unix(record["first_response_at"]))
    profiles = store.data["su_service_profiles"].values()
    companies = sorted(held["customer_ids"], key=_number)
    email = held.get("email")
    return {
        "type": "contact",
        "id": ids.contact_id(key),
        "external_id": key,
        "workspace_id": WORKSPACE,
        "role": "user",
        "email": email,
        "email_domain": email.rsplit("@", 1)[1] if email and "@" in email else None,
        "email_verified": None,
        "phone": None,
        "whatsapp_number": None,
        "name": held["name"],
        "owner_id": None,
        "has_hard_bounced": False,
        "marked_email_as_spam": False,
        "unsubscribed_from_emails": False,
        "created_at": None,
        "updated_at": None,
        "signed_up_at": None,
        "last_seen_at": None,
        "last_replied_at": max(written, default=None),
        "last_contacted_at": max(answered, default=None),
        **dict.fromkeys((
            "last_email_opened_at", "last_email_clicked_at", "language_override", "browser", "browser_version",
            "browser_language", "os", "android_app_name", "android_app_version", "android_device", "android_os_version",
            "android_sdk_version", "android_last_seen_at", "ios_app_name", "ios_app_version", "ios_device",
            "ios_os_version", "ios_sdk_version", "ios_last_seen_at")),
        "custom_attributes": {
            "company_key": key,
            "role_at_customer": held.get("role"),
            "phone_ending": held.get("phone_ending"),
            "authorised_contact": any(key in profile["authorised_contacts"] for profile in profiles),
            "preferred_contact": any(profile.get("preferred_contact_id") == key for profile in profiles),
        },
        "avatar": None,
        "tags": _list([]),
        "notes": _list([]),
        "companies": _list([{"id": ids.company_id(one), "type": "company", "url": None} for one in companies]),
        "location": {"type": "location", "country": None, "region": None, "city": None, "country_code": None,
                     "continent_code": None},
        "social_profiles": {"data": []},
        "opted_out_subscription_types": {"type": "list", **_list([])},
        "opted_in_subscription_types": {"type": "list", **_list([])},
        **dict.fromkeys(("utm_campaign", "utm_content", "utm_medium", "utm_source", "utm_term", "referrer",
                         "sms_consent", "unsubscribed_from_sms", "enabled_push_messaging", "merge_history")),
    }


def company(store, today, key) -> dict | None:
    """The customer company with this key, or None."""
    held = store.data["rg_customers"].get(key)
    if held is None:
        return None
    profile = profile_of(store.data, key)
    preferred, authorised = profile.get("preferred_contact_id"), profile.get("authorised_contacts") or []
    return {
        "type": "company",
        "id": ids.company_id(key),
        "name": held["name"],
        "app_id": WORKSPACE,
        "plan": None,
        "company_id": key,
        **dict.fromkeys(("remote_created_at", "created_at", "updated_at", "last_request_at", "size", "website",
                         "industry", "monthly_spend", "session_count")),
        "user_count": sum(key in person["customer_ids"] for person in store.data["su_contacts"].values()),
        "custom_attributes": {
            "tier": profile.get("tier"),
            "email_domain": profile.get("email_domain"),
            "country": held.get("country"),
            "terms": held.get("terms"),
            "buys_from": held.get("buys_from"),
            "preferred_contact": ids.contact_id(preferred) if preferred else None,
            "authorised_contacts": ",".join(ids.contact_id(one) for one in authorised) or None,
        },
        "tags": _no_tags(),
        "segments": {"type": "segment.list", "segments": []},
        "notes": {"type": "note.list", **_list([])},
    }


# ------------------------------------------------------------------ articles
def article(store, record: dict) -> dict:
    """An article as get_article gives it: the vendor's layout, then its locales and its parent collection."""
    topics = record.get("topics") or []
    parents = [ids.collection_id(key) for key in topics]
    changed = [unix(time) for time in (record.get("changed_at"), record.get("reviewed_on")) if time]
    made_by, changed_by = record.get("created_by"), record.get("changed_by")
    writer = changed_by or record.get("owner_id")
    number = ids.article_id(record["id"])
    return {
        "type": "article",
        "id": number,
        "workspace_id": WORKSPACE,
        "content_id": number,
        "title": record["title"],
        "description": record.get("description"),
        "body": as_html(record["text"]),
        "body_markdown": record["text"],
        "author_id": ids.admin_id(writer) if writer else None,
        "state": "published" if record.get("published") else "draft",
        "created_at": unix(record.get("created_at")),
        "updated_at": max(changed, default=None),
        "has_unpublished_changes": False,
        "draft_updated_at": None,
        "url": None,
        "parent_id": parents[0] if parents else None,
        "parent_ids": parents,
        "parent_type": "collection" if parents else None,
        "audience_ids": [],
        "ai_chatbot_availability": record.get("ai_chatbot_availability", True),
        "ai_copilot_availability": record.get("ai_copilot_availability", True),
        "ai_sales_agent_availability": record.get("ai_sales_agent_availability", True),
        "created_by_id": ids.admin_id(made_by) if made_by else None,
        "updated_by_id": ids.admin_id(changed_by) if changed_by else None,
        "exclude_from_article_suggestions": False,
        "help_center_audience": "everyone",
        "scheduled_publish_at": None,
        "scheduled_unpublish_at": None,
        "default_locale": LOCALE,
        "translated_content": None,
        "tags": _no_tags(),
        "folder_id": None,
        "statistics": None,
        "available_locales": [LOCALE],
        "parent_collection": ({"id": str(parents[0]), "name": store.data["su_topics"].get(topics[0], {}).get("title")}
                              if parents else None),
    }


def article_in_list(store, record: dict) -> dict:
    """An article as a list gives it, its text included: what only the whole article has is left out."""
    return {name: value for name, value in article(store, record).items()
            if name not in ("statistics", "available_locales", "parent_collection")}


# ------------------------------------------------------------------ teammates and teams
def _teams_of(store, key: str) -> list[int]:
    return sorted(ids.team_id(held["id"]) for held in store.data["su_teams"].values()
                  if key == held["team_leader_id"] or key in held["advisers"])


def has_inbox_seat(store, key: str) -> bool:
    """Whether the employee answers customers: an adviser or the leader of a team."""
    return bool(_teams_of(store, key))


def admin(store, key) -> dict | None:
    """The teammate with this employee key, or None when that person is not a teammate of the workspace."""
    held = teammates(store).get(key)
    if held is None:
        return None
    return {"id": str(ids.admin_id(key)), "name": held["name"], "email": None, "job_title": held.get("title"),
            "away_mode_enabled": False, "has_inbox_seat": has_inbox_seat(store, key), "team_ids": _teams_of(store, key)}


def admins(store) -> list[dict]:
    """Every teammate, by id."""
    return [admin(store, key) for key in sorted(teammates(store), key=_number)]


def team(store, record: dict) -> dict:
    """A team: its leader first, then its advisers in the order of the record. Nobody is named twice."""
    return {"id": str(ids.team_id(record["id"])), "name": record["name"],
            "admin_ids": [ids.admin_id(key) for key in dict.fromkeys([record["team_leader_id"], *record["advisers"]])]}


def teams(store) -> list[dict]:
    """Every team, by id."""
    return [team(store, held) for held in sorted(store.data["su_teams"].values(), key=lambda held: _number(held["id"]))]
