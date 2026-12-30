"""Tickets and their comments, from the support tickets of the company.

The first comment of every ticket is its description, by the submitter. Every message is one more, and so is every
internal note of the history. audits() says which entries of the trail belong together: a comment names the audit that
holds it, and trail.py makes the audits from the same list.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from . import ids, people
from .fields import PRIORITIES, STATUSES, custom_fields, status_of, via_of
from .paging import text_key
from .shared import TICKETS, as_html, latest_moment, masked, team_named, unix, when

WEB_FORM = "web form"  # in opened_by and in the history: the requester of that time did it


# ------------------------------------------------------------------ what a ticket refers to
def tickets(store) -> list[dict]:
    """The company's records of all tickets, by id."""
    return sorted(store.data[TICKETS].values(), key=lambda ticket: ids.ticket_id(ticket["id"]))


def requester_at(record: dict, at: str) -> str | None:
    """The key of the contact who was the requester at a time. The first change of the requester after that time names
    who it was until then. Without one it is the requester of today."""
    later = next((entry for entry in record.get("history") or []
                  if entry.get("what") == "requester changed" and unix(entry["at"]) > unix(at)), None)
    return later["contact_was"] if later else record["contact_id"]


def who(record: dict, name: str | None, at: str) -> str | None:
    """The key of the person a name in a ticket stands for at a time: the word web form is the requester of then."""
    return requester_at(record, at) if name == WEB_FORM else name


def submitter(record: dict) -> str | None:
    """Who opened the ticket. A later change of the requester does not change it."""
    return who(record, record["opened_by"], record["opened_at"])


def group_key(store, record: dict) -> str | None:
    """The key of the ticket's team. The ticket holds the team's name."""
    return (team_named(store, record["team"]) or {}).get("id")


def updated_at(record: dict) -> str:
    return latest_moment(TICKETS, record)


def side_data(call, records: list[dict], names: list) -> dict:
    """Beside tickets: requester, submitter and assignee; the group; the organization."""
    store = call.store
    persons = [key for record in records for key in (record["contact_id"], submitter(record), record["owner_id"])]
    return people.beside(call, names, {"users": [key for key in persons if people.is_user(store, key)],
                                       "groups": [group_key(store, record) for record in records],
                                       "organizations": [record["customer_id"] for record in records]})


def columns(store) -> dict:
    """What a list of tickets can be sorted by."""
    def name(key):
        return text_key(people.person(store, key)["name"]) if people.is_user(store, key) else None

    def group(record):
        key = group_key(store, record)
        return ids.group_id(key) if key else None

    return {
        "id": lambda record: ids.ticket_id(record["id"]),
        "subject": lambda record: text_key(record["subject"]),
        "status": lambda record: STATUSES.index(status_of(record["state"])),
        "priority": lambda record: PRIORITIES.index(record["priority"]),
        "created_at": lambda record: when(record["opened_at"]),
        "updated_at": lambda record: when(updated_at(record)),
        "requester": lambda record: people.user_ref(store, record["contact_id"]),
        "requester.name": lambda record: name(record["contact_id"]),
        "assignee": lambda record: people.user_ref(store, record["owner_id"]),
        "assignee.name": lambda record: name(record["owner_id"]),
        "group": group,
        "organization": lambda record: people.organization_ref(store, record["customer_id"])}


# ------------------------------------------------------------------ a ticket
def ticket(call, key: str) -> dict:
    """The full form of a ticket, read from the store: a change answers with it as well."""
    store = call.store
    record, ident = store.data[TICKETS][key], ids.ticket_id(key)
    team, moment = group_key(store, record), updated_at(record)
    return {
        "id": ident, "url": call.link(f"/api/v2/tickets/{ident}.json"), "external_id": key,
        "subject": masked(record["subject"]), "raw_subject": masked(record["subject"]),
        "description": masked(record["description"]), "type": None, "status": status_of(record["state"]),
        "custom_status_id": None, "priority": record["priority"], "via": via_of(record["channel"]),
        "requester_id": people.user_ref(store, record["contact_id"]),
        "submitter_id": people.user_ref(store, submitter(record)),
        "assignee_id": people.user_ref(store, record["owner_id"]), "group_id": ids.group_id(team) if team else None,
        "organization_id": people.organization_ref(store, record["customer_id"]), "tags": list(record.get("zendesk_tags") or []),
        "custom_fields": custom_fields(record), "created_at": when(record["opened_at"]), "updated_at": when(moment),
        "generated_timestamp": unix(moment), "support_type": "agent", "is_public": True, "recipient": None,
        "due_at": None, "problem_id": None, "has_incidents": False, "forum_topic_id": None, "satisfaction_rating": None,
        "ticket_form_id": None, "brand_id": None, "encoded_id": None, "allow_attachments": False,
        "allow_channelback": False, "from_messaging_channel": False, "collaborator_ids": [], "email_cc_ids": [],
        "follower_ids": [], "followup_ids": [], "sharing_agreement_ids": []}


# ------------------------------------------------------------------ the trail: what belongs together
@dataclass
class Audit:
    """What one person did to one ticket at one time."""

    id: int
    at: str                                           # as the company writes it
    by: str | None                                    # the key of who did it
    history: list = field(default_factory=list)       # (the place, the entry)
    messages: list = field(default_factory=list)      # (the place, the message)


def tells(entry: dict) -> bool:
    """Whether an entry of the history makes an event of an audit. A word that is not here makes none."""
    what, moved = entry.get("what"), bool(entry.get("from") and entry.get("to"))
    if what == "assigned":
        return moved or any(entry.get(f"{name}_from") != entry.get(f"{name}_to") for name in ("owner", "team"))
    if what == "snoozed":
        return moved
    return what in ("opened", "note", "resolved", "reopened", "state changed", "priority set", "priority changed",
                    "subject changed", "requester changed", "field changed", "tags changed")


def audits(record: dict) -> list[Audit]:
    """The audits of a ticket, by time and then id. trail.py gives each its events: those of the entries, then those of
    the messages, by place."""
    made: dict[tuple, Audit] = {}

    def add(where: str, place: int, held: dict, author: str) -> None:
        by = who(record, held.get("entered_by") or held.get(author), held["at"])
        audit = made.get((held["at"], by))
        if audit is None:  # the history is read first, so the first entry of the audit gives it its id
            audit = made[held["at"], by] = Audit(ids.audit_id(record["id"], where, place), held["at"], by)
        getattr(audit, where).append((place, held))

    for place, held in enumerate(record.get("history") or [], 1):
        if tells(held):
            add(ids.HISTORY, place, held, "by")
    for place, held in enumerate(record.get("messages") or [], 1):
        add(ids.MESSAGES, place, held, "from")
    return sorted(made.values(), key=lambda audit: (when(audit.at), audit.id))


# ------------------------------------------------------------------ comments
@dataclass(frozen=True)
class Said:
    """One comment of a ticket, before it is shown."""

    id: int
    at: str
    by: str | None        # the key of its author
    text: str
    public: bool
    audit: int | None     # the id of the audit that holds it


def comments(record: dict) -> list[Said]:
    """The comments of a ticket by time and then id: the description, its messages, and the internal notes."""
    key, out = record["id"], []
    for audit in audits(record):
        for place, held in audit.history:
            if held["what"] == "opened":
                out.append(Said(ids.comment_id(key, 0), record["opened_at"], submitter(record),
                                record["description"], True, audit.id))
            elif held["what"] == "note":
                out.append(Said(ids.note_id(key, place), held["at"], who(record, held["by"], held["at"]), held["text"],
                                False, audit.id))
        out += [Said(ids.comment_id(key, place), held["at"], who(record, held["from"], held["at"]), held["text"], True,
                     audit.id)
                for place, held in audit.messages]
    if not any(said.id == ids.comment_id(key, 0) for said in out):  # a ticket without an entry of its opening
        out.append(Said(ids.comment_id(key, 0), record["opened_at"], submitter(record), record["description"], True, None))
    return sorted(out, key=lambda said: (when(said.at), said.id))


def comment(call, record: dict, said: Said) -> dict:
    """The full form of a comment."""
    text = masked(said.text)
    return {
        "id": said.id, "type": "Comment", "author_id": people.user_ref(call.store, said.by), "body": text,
        "html_body": as_html(text), "plain_body": text, "public": said.public, "attachments": [],
        "audit_id": said.audit, "via": via_of(record["channel"] if said.public else WEB_FORM),
        "created_at": when(said.at), "metadata": {"system": {}, "custom": {}}}


def side_data_of_comments(call, shown: list[Said], names: list) -> dict:
    """Beside comments: their authors."""
    return people.beside(call, names, {"users": [said.by for said in shown if people.is_user(call.store, said.by)]})
