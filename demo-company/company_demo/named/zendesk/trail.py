"""The trail of a ticket in the Zendesk door: its audits with their events, and its metrics.

tickets.audits() says which entries of the history and which messages make one audit. Here each entry becomes its
events, by the word the company writes for it. An event is shown only where the trail holds it: nothing is worked out
from the values a ticket has today. A metric is worked out from the ticket at each call, and what the company does not
hold is null.
"""

from __future__ import annotations

from . import ids, people
from .fields import BY_NUMBER, OF_THE_COMPANY, STATE_FIELD, STATUS_OF_STATE, shown, status_of, via_of
from .shared import masked, team_named, unix, when
from .tickets import WEB_FORM, Audit, audits, comment, comments, side_data, ticket, updated_at

EVENT_TYPES = ("Comment", "Change")  # the types of the events this door makes
_OF_KEY = {field.source: field for field in OF_THE_COMPANY}
_IN_A_COMMENT = ("body", "html_body", "plain_body", "public", "author_id", "attachments", "audit_id", "created_at")


# ------------------------------------------------------------------ what an entry of the history changed
def _as_text(ident: int | None) -> str | None:
    """An id as the value of an event."""
    return None if ident is None else str(ident)


def _team(store, name: str | None) -> int | None:
    """The id of the group for the name of a team."""
    team = team_named(store, name)
    return ids.group_id(team["id"]) if team else None


def _moved(entry: dict) -> list[tuple]:
    """The ticket went from one state of the company to another: the status where it differs, and the company's word."""
    before, after = entry["from"], entry["to"]
    field = BY_NUMBER[STATE_FIELD]
    status = [("status", status_of(after), status_of(before))] if status_of(after) != status_of(before) else []
    return [*status, (str(ids.field_id(STATE_FIELD)), shown(field, after), shown(field, before))]


def _references(entry: dict, rows: tuple) -> list[tuple]:
    """A change of what the ticket refers to. rows holds (the field, the key before, the key now, what makes the id)."""
    return [(name, _as_text(ident(entry.get(after))), _as_text(ident(entry.get(before))))
            for name, before, after, ident in rows if entry.get(before) != entry.get(after)]


def changes(store, entry: dict) -> list[tuple]:
    """(the field, its value, its value before) for each Change that an entry of the history makes. A word that is not
    here makes none."""
    what, states = entry["what"], bool(entry.get("from") and entry.get("to"))
    if what in ("resolved", "reopened"):
        return _moved(entry) if states else [("status", "solved" if what == "resolved" else "open", None)]
    if what == "state changed" or (what == "snoozed" and states):
        return _moved(entry)
    if what in ("priority set", "priority changed"):
        return [("priority", entry["to"], entry["from"] if what == "priority changed" else None)]
    if what == "assigned":
        return _references(entry, (
            ("assignee_id", "owner_from", "owner_to", lambda key: people.user_ref(store, key)),
            ("group_id", "team_from", "team_to", lambda name: _team(store, name)))) + (_moved(entry) if states else [])
    if what == "requester changed":
        return _references(entry, (
            ("requester_id", "contact_was", "contact_now", lambda key: people.user_ref(store, key)),
            ("organization_id", "customer_was", "customer_now", lambda key: people.organization_ref(store, key))))
    if what == "subject changed":
        return [("subject", masked(entry["now"]), masked(entry["was"]))]
    if what == "field changed":
        field = _OF_KEY[entry["field"]]
        return [(str(ids.field_id(field.number)), shown(field, entry["now"]), shown(field, entry["was"]))]
    if what == "tags changed":
        return [("tags", list(entry["now"]), list(entry["was"]))]
    return []


# ------------------------------------------------------------------ audits
def event_types(held: Audit) -> set[str]:
    """The types of the events an audit holds."""
    said = bool(held.messages) or any(entry["what"] in ("opened", "note") for _, entry in held.history)
    changed = any(entry["what"] not in ("opened", "note") for _, entry in held.history)
    return {name for name, there in (("Comment", said), ("Change", changed)) if there}


def _events(call, record: dict, held: Audit) -> list[dict]:
    """The events of an audit: those of the history by place, then the messages by place."""
    said, key, out = {one.id: one for one in comments(record)}, record["id"], []

    def tell(ident: int) -> None:
        full = comment(call, record, said[ident])
        out.append({"id": ident, "type": "Comment", **{name: full[name] for name in _IN_A_COMMENT}})

    for place, entry in held.history:
        if entry["what"] == "opened":
            tell(ids.comment_id(key, 0))
        elif entry["what"] == "note":
            tell(ids.note_id(key, place))
        else:
            for name, value, before in changes(call.store, entry):
                out.append({"id": ids.event_id(held.id, len(out) + 1), "type": "Change", "field_name": name, "value": value,
                            "previous_value": before})
    for place, _ in held.messages:
        tell(ids.comment_id(key, place))
    return out


def audit(call, record: dict, held: Audit, types=EVENT_TYPES) -> dict:
    """The full form of an audit, with its events of these types. The opening and what a contact wrote came by the
    channel of the ticket; everything else was done in the system itself. An event keeps its id when others are left out."""
    contacts = call.store.data["su_contacts"]
    came = any(entry["what"] == "opened" for _, entry in held.history) or any(
        message["from"] in contacts for _, message in held.messages)
    return {
        "id": held.id, "ticket_id": ids.ticket_id(record["id"]), "created_at": when(held.at),
        "author_id": people.user_ref(call.store, held.by),
        "events": [event for event in _events(call, record, held) if event["type"] in types],
        "metadata": {"system": {}, "custom": {}}, "via": via_of(record["channel"] if came else WEB_FORM)}


def audit_at(call, key: str, at: str, by: str) -> dict | None:
    """The audit of what this person did to this ticket at this time of the company, read from the store. The answer
    of a change holds it. None when the trail holds nothing of that time and person."""
    record = call.store.data["su_tickets"][key]
    return next((audit(call, record, held) for held in audits(record) if (held.at, held.by) == (at, by)), None)


def side_data_of_audits(call, rows: list[tuple[dict, Audit]], names: list) -> dict:
    """Beside audits: their authors; the group, the organization and the ticket of each ticket. rows holds (the
    company's record of the ticket, the audit)."""
    records = {record["id"]: record for record, _ in rows}
    beside = side_data(call, list(records.values()), [name for name in names if name in ("groups", "organizations")])
    beside |= people.beside(call, [name for name in names if name == "users"], {
        "users": [held.by for _, held in rows if people.is_user(call.store, held.by)]})
    if "tickets" in names:
        beside["tickets"] = [ticket(call, key) for key in sorted(records, key=ids.ticket_id)]
    return {name: beside[name] for name in dict.fromkeys(names)}


# ------------------------------------------------------------------ metrics
def _latest(times) -> str | None:
    return max((time for time in times if time), key=unix, default=None)


def _doer(held: dict, author: str) -> str | None:
    return held.get("entered_by") or held.get(author)


def assigned(record: dict) -> list[dict]:
    """The entries that gave the ticket to an employee, in the order of the history."""
    return [entry for entry in record.get("history") or []
            if entry["what"] == "assigned" and str(entry.get("owner_to") or "").startswith("EMP-")]


def assigned_at(record: dict) -> str | None:
    """When the ticket was last given to an employee."""
    given = assigned(record)
    return given[-1]["at"] if given else None


def assignee_updated_at(record: dict) -> str | None:
    """When the present owner last wrote a message or did something that the history holds."""
    owner = record["owner_id"]
    return _latest([held["at"] for name, author in (("history", "by"), ("messages", "from"))
                    for held in record.get(name) or [] if _doer(held, author) == owner]) if owner else None


def requester_updated_at(store, record: dict) -> str | None:
    """When a contact last wrote or did something; the opening where the contact opened the ticket on the web form."""
    contacts = store.data["su_contacts"]
    done = _latest([held["at"] for name, author in (("history", "by"), ("messages", "from"))
                    for held in record.get(name) or [] if held.get(author) in contacts])
    return done or (record["opened_at"] if record["opened_by"] == WEB_FORM else None)


def _status_updated_at(record: dict) -> str | None:
    """When the state last changed, as far as the trail says. Nothing says when an open ticket left new."""
    moved = [entry["at"] for entry in record.get("history") or []
             if entry["what"] in ("resolved", "reopened", "state changed")
             or (entry.get("from") in STATUS_OF_STATE and entry.get("to") in STATUS_OF_STATE)]
    known = _latest([*moved, record.get("resolved_at"), record.get("closed_at")])
    return known or (record["opened_at"] if record["state"] == "new" else None)


def _pair(record: dict, end: str | None) -> dict:
    """The whole minutes from the opening to a time. The company holds no business hours, so that half is null."""
    minutes = (unix(end) - unix(record["opened_at"])) // 60 if end else None
    return {"calendar": minutes, "business": None}


def metric(call, key: str) -> dict:
    """The full form of the metric of the ticket with this key."""
    record, ident = call.store.data["su_tickets"][key], ids.metric_id(key)
    history, solved, given = record.get("history") or [], record.get("resolved_at"), assigned(record)
    resolved = [solved, *(entry["at"] for entry in history if entry["what"] == "resolved"),
                *(entry.get("was_resolved_at") for entry in history)]
    return {
        "id": ident, "url": call.link(f"/api/v2/ticket_metrics/{ident}.json"), "ticket_id": ids.ticket_id(key),
        "created_at": when(record["opened_at"]), "updated_at": when(updated_at(record)),
        "assigned_at": when(assigned_at(record)),
        "initially_assigned_at": when(given[0]["at"]) if given and given[0].get("owner_from") is None else None,
        "assignee_updated_at": when(assignee_updated_at(record)),
        "requester_updated_at": when(requester_updated_at(call.store, record)),
        "status_updated_at": when(_status_updated_at(record)), "custom_status_updated_at": None,
        "latest_comment_added_at": when(_latest([said.at for said in comments(record)])), "solved_at": when(solved),
        "reopens": sum(1 for entry in history if entry["what"] == "reopened"),
        "replies": sum(1 for message in record.get("messages") or [] if message["direction"] == "out"),
        "assignee_stations": None, "group_stations": None,
        "reply_time_in_minutes": _pair(record, record.get("first_response_at")),
        "first_resolution_time_in_minutes": _pair(
            record, min((time for time in resolved if time), key=unix, default=None)),
        "full_resolution_time_in_minutes": _pair(
            record, solved if status_of(record["state"]) in ("solved", "closed") else None),
        "agent_wait_time_in_minutes": {"calendar": None, "business": None},
        "requester_wait_time_in_minutes": {"calendar": None, "business": None},
        "on_hold_time_in_minutes": {"calendar": None, "business": None}}
