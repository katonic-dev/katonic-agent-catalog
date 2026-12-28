"""The one writer of the company's support records: tickets with their messages and history, and articles.

No operation of the support system writes one. The named doors do, and each of them writes through this module, so a
record written through one door reads the same through another. The module knows the company's keys and words only. It
never sees an id, a field name or an error layout of a product, and it imports nothing from a door.

A change of a record that is there takes two steps:

    work out    assign, close, solve, reply, set_field and the others give a Change: (fields, entries, messages), all
                as the company writes them. They write nothing. An empty Change means there is nothing to change.
    write       puts the Changes of one call on the record: all fields, then all entries, then all messages.

A door that makes two Changes of one record gives both to one write. Each is worked out from the record as it is held.

make_ticket, make_article and change_article write at once. The first two draw the number of the new record, so a door
calls them after its last check.

An entry of the history uses "from" and "to" for states and priorities and for nothing else: readers count every entry
with "to" equal to "closed" as a closing. Any other value before and after stands in "was" and "now".
"""

from __future__ import annotations

import html as _html
import re
from datetime import date, datetime, timedelta, timezone

from ..seed_support_common import ticket as _ticket
from ..systems.support_shared import has_passed, mask_cards

TICKETS, EMAILS, CALLS, CHATS, SERVICE = RECORD_SETS = (
    "su_tickets", "su_emails", "su_calls", "su_chats", "su_service_conversations")
DEPARTMENT = "DEP-21"        # customer service: its employees are the ones who work on the records
FIRST_TICKET = 4170  # new tickets are numbered from here, with the counter of the tickets that arrive
TICKET_COUNTER = "ticket-opened"
FIRST_ARTICLE = 9001  # new articles are numbered from here, away from the starting data
COUNTER = "intercom-article"

_TAG = re.compile(r"<[A-Za-z/!][^<>]*>")   # a tag starts with a letter, / or ! : "stock < 5 and price > 3" has none
_LINE = re.compile(r"(?i)<br\s*/?>")
# Where a block begins or ends, what stands on either side is kept apart: a cell, an item, a paragraph without its
# closing tag. Without that, two words or two numbers would run together into one.
_BLOCKS = ("p|div|li|ul|ol|h[1-6]|table|thead|tbody|tfoot|tr|td|th|blockquote|pre|hr|dl|dt|dd|section|article|"
           "header|footer")
_BREAK = re.compile(rf"(?i)</?(?:{_BLOCKS})\b[^<>]*>")


# ------------------------------------------------------------------ times and texts
def unix(moment) -> int | None:
    """A time of the company (2026-11-30T08:30, or a date alone) as Unix seconds, read as UTC. None stays None."""
    if not moment:
        return None
    text = str(moment)
    parsed = datetime.fromisoformat(text if len(text) > 10 else f"{text}T00:00:00")
    return int(parsed.replace(tzinfo=timezone.utc).timestamp())


def moment(seconds: int) -> str:
    """Unix seconds as the company writes a time: to the minute, and with seconds only when there are some."""
    at = datetime(1970, 1, 1, tzinfo=timezone.utc) + timedelta(seconds=seconds)  # no limit of the operating system
    return at.strftime("%Y-%m-%dT%H:%M" if at.second == 0 else "%Y-%m-%dT%H:%M:%S")


def stamp(latest, today) -> str:
    """The time a door writes on a record. The company keeps no clock, so the time is worked out, never read.

    It is the minute after the latest moment at which something happened on the record, or the start of the
    company's date when that is later. So what a door writes always comes last on its record, and two calls on
    one record never share a minute. latest is a time of the company, or nothing when the record holds none.
    """
    start = f"{str(today)[:10]}T00:00"
    if not latest:
        return start
    return max(start, moment((unix(latest) // 60 + 1) * 60))


def still_ahead(time, today) -> bool:
    """Whether a time held on a record has not passed, by the company's own rule SV-3: it keeps no clock, a time on
    the company's date has not passed and one on an earlier date has."""
    return bool(time) and not has_passed(str(time), str(today))


def card_endings(*texts) -> list[str]:
    """The last four digits of every run that the company's rule EM-6 takes for a card number, in these texts."""
    return [ending for text in texts if text for ending in mask_cards(str(text))[1]]


def masked(text):
    """A customer's text as the company's own read gives it: a card number cut down to its last four digits (EM-6)."""
    return None if text is None else mask_cards(str(text))[0]


def as_html(text) -> str | None:
    """Plain text of the company as the product gives a body: one <p> per paragraph. None stays None."""
    if text is None:
        return None
    parts = [part.strip() for part in re.split(r"\n\s*\n", str(text)) if part.strip()]
    return "".join(f"<p>{_html.escape(part, quote=False).replace(chr(10), '<br>')}</p>" for part in parts)


def spaced(body) -> str | None:
    """A body with a space in place of every tag: the second form in which a card number is looked for (EM-6).

    The stored text has the tags taken off, so a number between two tags stands right against the words beside it,
    and the company's pattern, which wants a number to stand alone, would not see it there.
    """
    if body is None:
        return None
    text = _html.unescape(_TAG.sub(" ", _BREAK.sub("\n\n", _LINE.sub("\n", str(body)))))
    return "\n".join(" ".join(line.split()) for line in text.split("\n"))  # one space: the pattern allows no more


def as_text(body) -> str:
    """The plain text of a body given as HTML or as plain text: tags taken off, paragraphs and lines kept apart.

    A < that no tag follows is text and stays: only what starts like a tag is taken off.
    """
    text = _BREAK.sub("\n\n", _LINE.sub("\n", str(body or "")))
    text = _html.unescape(_TAG.sub("", text))
    lines = [" ".join(line.split()) for line in text.split("\n")]
    out: list[str] = []
    for line in lines:
        if line:
            out.append(line)
        elif out and out[-1] != "":
            out.append("")
    return "\n".join(out).strip().replace("\n\n\n", "\n\n")


# ------------------------------------------------------------------ people and teams
def teammates(store) -> dict:
    """The teammates of the workspace: the employees of customer service, by employee key."""
    return {key: person for key, person in store.data["rg_employees"].items()
            if person.get("department_id") == DEPARTMENT}


def _number(key: str) -> int:
    return int(key.rsplit("-", 1)[1])


def team_named(store, name) -> dict | None:
    """The team of the company with this name. A ticket holds the name of its team, not its key."""
    return next((team for team in store.data["su_teams"].values() if team["name"] == name), None) if name else None


def _teams_of(store, key: str) -> list[str]:
    """The keys of the teams this employee leads or advises in."""
    return sorted((held["id"] for held in store.data["su_teams"].values()
                   if key == held["team_leader_id"] or key in held["advisers"]), key=_number)


def has_inbox_seat(store, key: str) -> bool:
    """Whether the employee answers customers: an adviser or the leader of a team."""
    return bool(_teams_of(store, key))


# ------------------------------------------------------------------ what a record holds, by kind
def _started(record_set: str, record: dict) -> str | None:
    return record.get({TICKETS: "opened_at", EMAILS: "received_at"}.get(record_set, "started_at"))


def _ended(record_set: str, record: dict) -> str | None:
    """The time a call, a chat or a service conversation ended. None for a ticket and an email."""
    if record_set == SERVICE:
        start = unix(record.get("started_at"))
        return None if start is None else moment(start + record["length_seconds"])
    return record.get("ended_at") if record_set in (CALLS, CHATS) else None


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


# ------------------------------------------------------------------ a change, worked out
Change = tuple[dict, list, list]  # (the fields, the entries of the history, the messages)
# what set_field may write, by the company's key
FIELDS = ("category", "impact", "order_id", "invoice_number", "site_address", "job_number", "asset_tag", "topic_id")
# what make_ticket is given: the first row is needed, the others may be left out
_NEEDED = ("customer_id", "contact_id", "channel", "opened_by", "subject", "description", "category", "impact",
           "priority")
_MAY_BE_GIVEN = ("order_id", "invoice_number", "site_address", "job_number", "asset_tag", "topic_id", "zendesk_tags",
                 "entered_by")


class CannotHold(Exception):
    """The record cannot take the change. The text is one plain sentence or two: a door puts it into its own layout."""


def note(text: str, by: str) -> Change:
    """A note for colleagues. It is an entry of the history and never a message: a message was sent to the customer."""
    return {}, [{"by": by, "what": "note", "text": text}], []


def assign(record: dict, owner: str | None, team: str | None, before: tuple | None = None) -> Change:
    """The record goes to this employee and this team (its NAME), each or None.

    before is who has it now, as holder gives it. Left out, it is read from the record. That is enough for a ticket; a
    call or an email may be with someone whom the record names in another key.
    """
    owner_from, team_from = before or (record.get("owner_id"), record.get("team"))
    if (owner, team) == (owner_from, team_from):
        return {}, [], []
    return {"owner_id": owner, "team": team}, [
        {"what": "assigned", "owner_from": owner_from, "owner_to": owner, "team_from": team_from, "team_to": team}], []


# ------------------------------------------------------------------ the state of a ticket
def close(record: dict, at: str) -> Change:
    """A ticket is closed, from any state. One that was never resolved is resolved at the same minute."""
    before = record["state"]
    if before == "closed":
        return {}, [], []
    fields = {"state": "closed", "closed_at": at}
    if before != "resolved" and not record.get("resolved_at"):
        fields["resolved_at"] = at
    if "snoozed_until" in record:
        fields["snoozed_until"] = None
    return fields, [{"what": "state changed", "from": before, "to": "closed"}], []


def solve(record: dict, at: str) -> Change:
    before = _not_closed(record)
    if before == "resolved":
        return {}, [], []
    return {"state": "resolved", "resolved_at": at}, [{"what": "resolved", "from": before, "to": "resolved"}], []


def open_again(record: dict) -> Change:
    """A resolved ticket is open again. The time it was resolved leaves its field, so the entry keeps it."""
    if _not_closed(record) != "resolved":
        return {}, [], []
    return {"state": "open", "resolved_at": None}, [
        {"what": "reopened", "from": "resolved", "to": "open", "was_resolved_at": record.get("resolved_at")}], []


def set_open(record: dict) -> Change:
    """The ticket is worked on. One that waits on the company is so already; a resolved one is opened again."""
    before = _not_closed(record)
    if before == "resolved":
        return open_again(record)
    if before in ("open", "waiting on us"):
        return {}, [], []
    return {"state": "open"}, [{"what": "state changed", "from": before, "to": "open"}], []


def set_pending(record: dict) -> Change:
    """The ticket waits for the customer. A resolved one is opened again first, in an entry of its own: the company
    counts reopenings by that word."""
    before = _not_closed(record)
    if before == "pending customer":
        return {}, [], []
    fields, entries, _ = open_again(record)
    return fields | {"state": "pending customer"}, [
        *entries, {"what": "state changed", "from": fields.get("state", before), "to": "pending customer"}], []


def _not_closed(record: dict) -> str:
    """The state of a ticket that is not closed. A closed one also holds the time of its closing, which the functions
    above do not clear."""
    if record["state"] == "closed":
        raise CannotHold(f"{record['id']} is closed. A closed ticket cannot be changed.")
    return record["state"]


def _opened(record_set: str, record: dict) -> dict:
    """The fields that open a closed conversation. A ticket stays resolved: only the conversation is open again."""
    if record_set != TICKETS:
        return {"state": "open"}
    fields = {"state": "resolved", "closed_at": None}
    if not record.get("resolved_at"):
        if not record.get("closed_at"):
            raise CannotHold(f"{record['id']} is closed and holds no time of its ending, so it cannot be opened here. "
                             "The company's own system has to put that right first.")
        fields["resolved_at"] = record["closed_at"]
    return fields


def _from_closed(record: dict, fields: dict) -> dict:
    """What the entry says of the opening. A ticket's closing time leaves its record here, so the entry keeps it:
    the time a conversation was first and last closed is still known afterwards."""
    entry = {"from": "closed", "to": fields["state"]}
    if "closed_at" in fields and record.get("closed_at"):
        entry["was_closed_at"] = record["closed_at"]
    return entry


# ------------------------------------------------------------------ the messages of a ticket
def reply(record: dict, at: str, by: str, text: str) -> Change:
    """An employee writes to the customer. The first such message is the company's first response."""
    fields = {} if record.get("first_response_at") else {"first_response_at": at}
    return fields, [], [{"at": at, "from": by, "direction": "out", "text": text}]


def customer_message(at: str, by: str, text: str) -> Change:
    """A contact of the customer writes. No state changes by it: a door that wants that adds set_open."""
    return {}, [], [{"at": at, "from": by, "direction": "in", "text": text}]


# ------------------------------------------------------------------ the other fields of a ticket
def set_priority(record: dict, priority: str) -> Change:
    before = record["priority"]
    if priority == before:
        return {}, [], []
    return {"priority": priority}, [{"what": "priority changed", "from": before, "to": priority}], []


def set_subject(record: dict, subject: str) -> Change:
    before = record["subject"]
    if subject == before:
        return {}, [], []
    return {"subject": subject}, [{"what": "subject changed", "was": before, "now": subject}], []


def set_requester(record: dict, contact: str | None, customer: str | None) -> Change:
    """The contact who asks and the customer the ticket belongs to. One entry says both, also when one stays."""
    before = record["contact_id"], record["customer_id"]
    if (contact, customer) == before:
        return {}, [], []
    return {"contact_id": contact, "customer_id": customer}, [
        {"what": "requester changed", "contact_was": before[0], "contact_now": contact, "customer_was": before[1],
         "customer_now": customer}], []


def set_field(record: dict, field: str, value: str | None) -> Change:
    """One of FIELDS, by the company's key and with the company's word. None clears it."""
    if field not in FIELDS:
        raise ValueError(f"{field!r} is not one of the fields {', '.join(FIELDS)}.")
    before = record.get(field)
    if value == before:
        return {}, [], []
    return {field: value}, [{"what": "field changed", "field": field, "was": before, "now": value}], []


def set_tags(record: dict, tags: list) -> Change:
    """The tags, all of them. The key comes onto a ticket with its first tags."""
    before = list(record.get("zendesk_tags") or [])
    if list(tags) == before:
        return {}, [], []
    return {"zendesk_tags": list(tags)}, [{"what": "tags changed", "was": before, "now": list(tags)}], []


# ------------------------------------------------------------------ writing
def write(record: dict, at: str, by: str, changes: list[Change], entered_by: str | None = None) -> bool:
    """The Changes of one call become real, all at one time. Gives whether anything was written.

    A key the record has keeps its place, a new one comes last. Every entry begins with at and by; one that names its
    own author in by, as a note does, keeps it. entered_by is who made the call: it is written on each entry and
    message of another author, and nowhere else.
    """
    fields: dict = {}
    for one, _, _ in changes:
        fields |= one
    entries = [_entered({"at": at, "by": by, **entry}, "by", entered_by) for _, some, _ in changes for entry in some]
    messages = [_entered(dict(message), "from", entered_by) for _, _, some in changes for message in some]
    record.update(fields)
    if entries:
        record.setdefault("history", []).extend(entries)
    if messages:
        record.setdefault("messages", []).extend(messages)
    return bool(fields or entries or messages)


def _entered(row: dict, author: str, entered_by: str | None) -> dict:
    if entered_by is not None and entered_by != row[author]:
        row["entered_by"] = entered_by
    return row


# ------------------------------------------------------------------ a new ticket
def make_ticket(store, at: str, given: dict) -> dict:
    """A new ticket, opened at this time, in the shape of every ticket of the company. It is new and with nobody: a door
    that sets a state or a holder writes that on the record it gets back.

    given holds the company's keys: those of _NEEDED, and what there is of _MAY_BE_GIVEN. entered_by goes onto the
    first entry when the ticket was opened in another's name.
    """
    lacks = [key for key in _NEEDED if key not in given]
    if lacks:
        raise ValueError(f"A new ticket needs {', '.join(lacks)}.")
    unknown = sorted(set(given) - {*_NEEDED, *_MAY_BE_GIVEN})
    if unknown:
        raise ValueError(f"make_ticket takes no {', '.join(unknown)}.")
    more = {key: given[key] for key in ("order_id", "invoice_number", "site_address", "job_number", "asset_tag")
            if key in given}
    if given.get("zendesk_tags") is not None:
        more["zendesk_tags"] = list(given["zendesk_tags"])
    today, held = store.settings.company_today, store.data["su_tickets"]
    opened = (today - date.fromisoformat(at[:10])).days, at[11:16]
    key = store.next_free(TICKET_COUNTER, FIRST_TICKET, held, lambda n: f"TKT-{n}")
    record = _ticket(today, key, given["customer_id"], given["contact_id"], given["channel"], opened,
                     given["opened_by"], given["subject"], given["description"], given["category"], given["impact"],
                     given["priority"], "new", topic=given.get("topic_id"), **more)
    _entered(record["history"][0], "by", given.get("entered_by"))
    held[key] = record
    return record


# ------------------------------------------------------------------ articles
def make_article(store, today, by: str, owner: str | None, title: str, text: str, topics: list, published: bool,
                 more: dict | None = None) -> dict:
    """A new article. owner None is by. more holds the keys that come after those every article has."""
    held = store.data["su_articles"]
    key = store.next_free(COUNTER, FIRST_ARTICLE, held, lambda n: f"KB-{n}")
    held[key] = new_article(key, title, text, topics, published, by, stamp(None, today), today, owner) | (more or {})
    return held[key]


def change_article(store, today, by: str, record: dict, fields: dict) -> dict:
    """These fields of an article become real, with who changed it and when.

    That is written also when every value is the one held: a door for which that is no change does not call. Another
    text takes along the rules and figures it no longer says and whether the article is written in full. The same text
    again says nothing new about the article, so these stay as held.
    """
    if fields.get("text", record["text"]) != record["text"]:
        fields = fields | {"written_in_full": bool(fields["text"])} | still_true(store.data, record, fields["text"])
    written = [time for time in (record.get("created_at"), record.get("changed_at")) if time]
    latest = max(written, key=unix, default=None)
    record.update(fields | {"changed_at": stamp(latest, today), "changed_by": by})
    return record


def new_article(key: str, title: str, text: str, topics: list, published: bool, by: str, at: str, today,
                owner: str | None = None) -> dict:
    """A new article with the ten keys the company's code reads, then the keys that only a door writes.

    owner None is by.
    """
    return {
        "id": key, "title": title, "text": text, "topics": topics, "reviewed_on": str(today)[:10],
        "published": published,
        "written_in_full": bool(text), "restates": [], "figures": [], "owner_id": owner or by,
        "created_at": at, "changed_at": at, "created_by": by, "changed_by": by}


def still_true(data: dict, article: dict, text: str) -> dict:
    """restates and figures of an article once its text is this one: what the new text no longer says is taken out.

    Nothing is added. The product has no field for either list, so a new rule or figure in a text is not in them.
    """
    held = data["su_rules"]
    return {"restates": [key for key in article["restates"] if key in held and held[key]["text"] in text],
            "figures": [entry for entry in article["figures"] if _says(text, entry["figure"])]}


def _says(text: str, words: str) -> bool:
    """Whether the words stand in the text as words of their own: "3 calendar days" is not in "13 calendar days"."""
    return re.search(rf"(?<!\w)(?<!\d[.,]){re.escape(words)}(?!\w)", text) is not None
