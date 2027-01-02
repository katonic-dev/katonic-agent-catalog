"""The two routes of the Zendesk door that change a ticket: CreateTicket and UpdateTicket.

Both take the same path: find the record, read the whole body (ticket_bodies.py), refuse it with all its faults in one
answer, work out the changes, write them in one go, and read the ticket and its audit back from the store. The writing
stands in support_records.py, which every door on the support records uses. Nothing here sets a key of a record. A call
that is refused has written nothing and has drawn no number.

Two steps the product takes by itself: a new ticket that is given to a person opens, and so does a pending or solved
one when its requester writes. Neither is taken when the call sends a status.
"""

from __future__ import annotations

from ..support_records import (assign, close, customer_message, make_ticket, note, reply, set_field, set_open, set_pending,
                               set_priority, set_requester, set_subject, set_tags, solve, write)
from . import ids, people
from .bodies import told
from .shared import (TICKETS, acting, closed_ticket, conflict, invalid, latest_moment, not_found, now, plain_text,
                     stamp, unix, when)
from .ticket_bodies import (BLANK, CHANNEL_OF_VIA, INVALID, NO_REQUESTER, Faults, comment_text, customer, entry, fields,
                            is_employee, no_hold, no_uploads, not_a_machine, organization_there, requester, seconds_of_stamp,
                            subject, tags, with_whom, without_a_place)
from .tickets import WEB_FORM, comments, side_data, submitter, ticket, updated_at
from .trail import audit_at

MOST_COMMENTS = 5000


def _state(record: dict, status: str, at: str):
    """The change that brings a ticket to a status of the product. new is no change: only a new ticket gets here with it."""
    if status == "open":
        return set_open(record)
    if status == "pending":
        return set_pending(record)
    if status == "solved":
        return solve(record, at)
    if status == "closed":
        return close(record, at)
    return {}, [], []


# ------------------------------------------------------------------ a new ticket
def create_ticket(call):
    user, sent, faults = acting(call), call.body["ticket"], Faults()
    channel = _channel(faults, sent)
    contact, belongs_to = _who_asks(call, faults, sent)
    opened_by = _opened_by(call, faults, sent, user, contact, channel)
    text = _first_comment(call, faults, sent, contact if opened_by == WEB_FORM else opened_by)
    line = subject(faults, sent)
    if "priority" not in sent:
        faults.add("priority", BLANK, "A ticket of this company needs a priority: urgent, high, normal or low.")
    values = fields(call, faults, sent)
    owner, team = with_whom(call, faults, sent)
    kept = tags(call, faults, sent)
    if "external_id" in sent:
        faults.add("external_id", INVALID, "This is the company's own key, and the company gives it.")
    no_hold(faults, sent)
    not_a_machine(faults, sent)
    without_a_place(faults, sent)
    faults.stop(call)  # nothing is refused from here on

    at = now(call)
    record = make_ticket(call.store, at, {
        **values, "customer_id": belongs_to, "contact_id": contact, "channel": channel, "opened_by": opened_by,
        "subject": line or "", "description": text, "priority": sent["priority"], "zendesk_tags": kept or None,
        "entered_by": user})
    status = sent.get("status", "open" if owner else "new")
    write(record, at, user, [assign(record, owner, team), _state(record, status, at)], entered_by=user)
    return {"ticket": ticket(call, record["id"]), "audit": audit_at(call, record["id"], at, user),
            **side_data(call, [record], call.query.get("include") or [])}


def _channel(faults: Faults, sent: dict) -> str | None:
    channel = CHANNEL_OF_VIA.get(sent.get("via_id", 0))
    if channel is None:
        faults.add("via_id", INVALID, "This door takes 0 (web form), 4 (mail), 29 (chat) and 34 (phone call).")
    return channel


def _who_asks(call, faults: Faults, sent: dict) -> tuple[str | None, str | None]:
    """(the contact, the customer) of a new ticket."""
    if "requester_id" not in sent and "requester" not in sent:
        faults.add("requester_id", BLANK, NO_REQUESTER)
    contact = requester(call, faults, sent)
    if contact is None:
        organization_there(call, faults, sent)
        return None, None
    return contact, customer(call, faults, sent, contact)


def _opened_by(call, faults: Faults, sent: dict, user: str, contact: str | None, channel: str | None) -> str | None:
    """Who opened a new ticket, as the company writes it: an employee, or the words web form for the requester."""
    if "submitter_id" not in sent:
        return user
    key = ids.user_key(call.store, sent["submitter_id"])
    if is_employee(call, key):
        return key
    if key and key == contact and channel == CHANNEL_OF_VIA[0]:
        return WEB_FORM
    return faults.add("submitter_id", INVALID,
                      "The submitter is an employee, or the requester on a ticket from the web form.")


def _first_comment(call, faults: Faults, sent: dict, writer: str | None) -> str | None:
    """The text of the first comment, from comment, or from description where comment is not sent. It is public and the
    submitter's (writer; None where nobody knows who that is)."""
    said = sent.get("comment")
    if said is None:
        if "description" in sent:
            return comment_text(call, faults, {"body": sent["description"]}, "description")
        return faults.add("comment", BLANK, "A ticket needs a first comment. Send comment with body.")
    text = comment_text(call, faults, said)
    if not said.get("public", True):
        faults.add("comment", INVALID, "The first comment of a ticket is public here. Make the ticket, then add an internal "
                                       "note.")
    if writer and said.get("author_id", ids.user_id(writer)) != ids.user_id(writer):
        faults.add("comment", INVALID, "The first comment is the submitter's. Leave author_id out, or send "
                                       f"{ids.user_id(writer)}.")
    no_uploads(faults, said)
    if text and "description" in sent and plain_text(sent["description"]) != text:
        faults.add("description", INVALID, "Send the text once, as comment.")
    return text


# ------------------------------------------------------------------ a ticket that is there
def update_ticket(call):
    user, sent, faults = acting(call), call.body["ticket"], Faults()
    key = ids.ticket_key(call.store, call.path["ticket_id"])
    if key is None:
        raise not_found(call, f"There is no ticket with the id {call.path['ticket_id']}.")
    record = call.store.data[TICKETS][key]
    if record["state"] == "closed":
        raise closed_ticket(call, f"{key} is closed. A closed ticket cannot be changed.")
    _safe(call, record, sent)
    at = stamp(latest_moment(TICKETS, record), call.today)
    changes = _changes(call, faults, sent, record, user, at)
    faults.stop(call)
    written = write(record, at, user, changes, entered_by=user)
    return {"ticket": ticket(call, key), "audit": audit_at(call, key, at, user) if written else None}


def _safe(call, record: dict, sent: dict) -> None:
    """The safe update: refuse the change when the ticket changed after the caller read it. false does the same as true."""
    if "safe_update" not in sent:
        return
    if "updated_stamp" not in sent:
        raise invalid(call, {"updated_stamp": [entry(BLANK, "safe_update needs updated_stamp: the updated_at you last "
                                                            "read.")]})
    read = seconds_of_stamp(sent["updated_stamp"])
    if read is None:
        raise invalid(call, {"updated_stamp": [entry(INVALID, "updated_stamp is a time such as 2026-11-30T08:30:00Z.")]})
    if unix(updated_at(record)) > read:
        raise conflict(call, f"The ticket changed at {when(updated_at(record))}, after your stamp {sent['updated_stamp']}. "
                             "Read it again and send the change once more.")


def _changes(call, faults: Faults, sent: dict, record: dict, user: str, at: str) -> list:
    """The changes of one update in the order they are written. Each is worked out from the ticket as it is held. What
    was wrong is in faults, and then the changes are not to be written."""
    out = []
    line = subject(faults, sent)
    if line is not None:
        out.append(set_subject(record, line))
    contact, belongs_to = _asks_now(call, faults, sent, record)
    if belongs_to is not None:
        out.append(set_requester(record, contact, belongs_to))
    out += [set_field(record, name, value) for name, value in fields(call, faults, sent, record).items()]
    if "priority" in sent:
        out.append(set_priority(record, sent["priority"]))
    kept = tags(call, faults, sent)
    if kept is not None:
        out.append(set_tags(record, kept))
    owner, team = with_whom(call, faults, sent, record["owner_id"], record["team"])
    out.append(assign(record, owner, team))
    author, said = _comment(call, faults, sent, record, user, at, contact, belongs_to)
    out.append(_state(record, _status(faults, sent, record, owner, author, contact), at))
    _as_it_is(faults, sent, record)
    return [*out, said]


def _asks_now(call, faults: Faults, sent: dict, record: dict) -> tuple[str | None, str | None]:
    """(the contact, the customer) of the ticket after the change. The customer is None where one of them is refused."""
    contact = record["contact_id"]
    if "requester_id" in sent or "requester" in sent:
        contact = requester(call, faults, sent)
        if contact is None:
            organization_there(call, faults, sent)
            return None, None
    elif "organization_id" not in sent:
        return contact, record["customer_id"]
    if contact is None:  # a ticket without a contact stays with the customer it has
        if ids.organization_key(call.store, sent["organization_id"]) != record["customer_id"]:
            faults.add("organization_id", INVALID, "The ticket has no requester, so it stays with "
                                                   f"{ids.organization_id(record['customer_id'])}. Send requester_id too.")
            return None, None
        return None, record["customer_id"]
    return contact, customer(call, faults, sent, contact, record["customer_id"])


def _status(faults: Faults, sent: dict, record: dict, owner: str | None, author: str | None, contact: str | None) -> str:
    """The status the ticket goes to: the one that is sent, else the product's own step, else none (new)."""
    status, state = sent.get("status"), record["state"]
    no_hold(faults, sent)
    if status == "new" and state != "new":
        faults.add("status", INVALID, "A ticket that is no longer new cannot be made new again.")
    if status:
        return status
    given = owner is not None and owner != record["owner_id"]
    asked = author is not None and author == contact
    return "open" if (state == "new" and given) or (state in ("pending customer", "resolved") and asked) else "new"


def _comment(call, faults: Faults, sent: dict, record: dict, user: str, at: str, contact: str | None,
             belongs_to: str | None) -> tuple:
    """(who wrote a public comment, the change it makes). contact and belongs_to are who asks after the change."""
    nothing = {}, [], []
    if "description" in sent:
        faults.add("description", INVALID, "The first comment cannot be changed. Send comment to add one.")
    if "comment" not in sent:
        return None, nothing
    said = sent["comment"]
    text, public = comment_text(call, faults, said), said.get("public", True)
    no_uploads(faults, said)
    if len(comments(record)) >= MOST_COMMENTS:
        faults.add("comment", INVALID, "The ticket has 5,000 comments and takes no more.")
    author = ids.user_key(call.store, said["author_id"]) if "author_id" in said else user
    if is_employee(call, author):
        return (author, reply(record, at, author, text)) if public else (None, note(text, author))
    if not public:
        faults.add("comment", INVALID, "An internal note is written by an employee.")
    elif author is None or (belongs_to and author != contact and belongs_to not in people.customers_of(call.store, author)):
        faults.add("comment", INVALID, f"{told(call, said['author_id'])} is no employee and no contact of this ticket's "
                                       "customer.")
    return author, customer_message(at, author, text)


def _as_it_is(faults: Faults, sent: dict, record: dict) -> None:
    """The fields that an update may send with the value the ticket has, and with no other."""
    if sent.get("external_id", record["id"]) != record["id"]:
        faults.add("external_id", INVALID, "This is the company's own key, and the company gives it.")
    if "submitter_id" in sent:
        key = submitter(record)
        if key is None or sent["submitter_id"] != ids.user_id(key):
            faults.add("submitter_id", INVALID, "Who opened a ticket cannot be changed.")
    if "via_id" in sent and CHANNEL_OF_VIA.get(sent["via_id"]) != record["channel"]:
        faults.add("via_id", INVALID, "How a ticket came in cannot be changed.")
    not_a_machine(faults, sent)
    without_a_place(faults, sent)


ROUTES = {"CreateTicket": create_ticket, "UpdateTicket": update_ticket}
