"""The four tools of the Intercom door that change the company's records.

Every handler takes the same path. It finds who acts and the record, checks everything that can be refused, works out
the fields and the one entry of the history to write, and only then writes. A refusal anywhere on the way leaves the
company as it was and uses no number for a new article. The answer is read back from the record through workspace.py.

The keys written on a conversation are those of a ticket, on every kind: state, snoozed_until, owner_id, team, history,
and on a ticket closed_at and resolved_at. One call writes one time (_time) on everything it writes.

rules.py holds what the company asks of these tools. README.md beside this file says what is refused and why.
"""

from __future__ import annotations

from ..door import Call
from . import ids, rules, workspace
from .shared import acting, as_text, moment, refuse, spaced, stamp, teammates, unix

FIRST_ARTICLE = 9001  # new articles are numbered from here, away from the starting data
COUNTER = "intercom-article"
LAST_TIME = 253402300799  # the last second of the year 9999: the company cannot write a later time
TAKEN_BY = {"snoozed_until": "snooze", "assignee_id": "assign"}  # an argument, and the one action that takes it
FLAGS = ("ai_chatbot_availability", "ai_copilot_availability", "ai_sales_agent_availability")
# what update_article can change
FIELDS = ("title", "description", "body", "state", "parent_id", *FLAGS, "audience_ids")
OF_A_LANGUAGE = tuple(name for name in FIELDS if name != "parent_id")  # what the vendor asks for beside a locale


def _cut(given) -> str:
    """A number of the caller as a refusal names it: cut when it is very long."""
    text = str(given)
    return text if len(text) <= 40 else text[:37] + "..."


# ------------------------------------------------------------------ conversations: what both tools share
def _find(call: Call) -> tuple[str, dict]:
    """(the record set, the record) of the conversation the call names, or a refusal."""
    given, data = call.args["conversation_id"], call.store.data
    key = ids.conversation_key(given)
    record_set = ids.record_set(key) if key else None
    record = data[record_set].get(key) if record_set else None
    if record is not None:
        return record_set, record
    text = str(given).strip().upper()  # the company's own key, or its number alone, is not an id: say what is
    meant = [held for name in workspace.RECORD_SETS for held in data[name] if text in (held, held.split("-")[1])]
    hint = (f" The id of {meant[0]} is {ids.conversation_id(meant[0])}." if meant else
            " Give the number of a conversation, conversation_<number>, or an address that ends in the number.")
    raise refuse("not_found", f"There is no conversation with the id {str(given)[:80]!r}.{hint}")


def _time(call: Call, record_set: str, record: dict) -> str:
    return stamp(workspace.latest_moment(record_set, record), call.today)


def _write(record: dict, fields: dict, entry: dict) -> None:
    """The change becomes real. A key the record has keeps its place, a new one comes last."""
    record.update(fields)
    record.setdefault("history", []).append(entry)


# ------------------------------------------------------------------ add_internal_note
def add_internal_note(call: Call) -> dict:
    by = acting(call)
    record_set, record = _find(call)
    text = as_text(call.args["body"])
    if not text:
        raise refuse("parameter_invalid", "The body of a note cannot be empty.")
    rules.no_card_number(text, spaced(call.args["body"]))
    fields, entry = {}, {"at": _time(call, record_set, record), "by": by, "what": "note", "text": text}
    owner, _ = workspace.holder(call.store, record_set, record)
    if (record_set != workspace.TICKETS and owner not in (None, by)
            and workspace.state_of(record_set, record, call.today) == "snoozed"):
        fields["snoozed_until"] = None
        entry["unsnoozed"] = True
    _write(record, fields, entry)
    now = workspace.conversation(call.store, call.today, record["id"])
    part = now["conversation_parts"]["conversation_parts"][-1]
    return {"conversation_id": now["id"],
            "conversation_part": {name: part[name] for name in ("id", "part_type", "created_at", "author")}}


# ------------------------------------------------------------------ update_conversation
def update_conversation(call: Call) -> dict:
    by = acting(call)
    action = call.args["action"]
    for name, taken_by in TAKEN_BY.items():
        if name in call.args and action != taken_by:
            raise refuse("parameter_invalid", f"{name} goes with the action {taken_by} only, not with {action}. Leave "
                                              "it out.")
    record_set, record = _find(call)
    at = _time(call, record_set, record)
    change = ACTIONS[action](call, record_set, record, at)
    if change:
        fields, entry = change
        _write(record, fields, {"at": at, "by": by, **entry})
    now = workspace.conversation(call.store, call.today, record["id"], parts=False)
    return {"conversation_id": now["id"], "action": action,
            **{name: now[name] for name in ("state", "snoozed_until", "admin_assignee_id", "team_assignee_id")}}


# Each action gives (the fields to write, the entry of the history without its time and author), or None when there is
# nothing to write. None of them writes.
def _close(call: Call, record_set: str, record: dict, at: str):
    if workspace.state_of(record_set, record, call.today) == "closed":
        return None
    fields, before = {"state": "closed"}, "open"
    if record_set == workspace.TICKETS:
        before = record["state"]
        if before != "resolved":
            raise refuse("parameter_invalid", f"A ticket can be closed only once it is resolved. {record['id']} is "
                                              f"{before!r} in the company's records, and no tool here resolves a "
                                              "ticket.")
        fields["closed_at"] = at
    if "snoozed_until" in record:
        fields["snoozed_until"] = None
    return fields, {"what": "state changed", "from": before, "to": "closed"}


def _open(call: Call, record_set: str, record: dict, at: str):
    state = workspace.state_of(record_set, record, call.today)
    if state == "open":
        return None
    if state == "snoozed":
        return {"snoozed_until": None}, {"what": "unsnoozed"}
    fields = _opened(record_set, record)
    return fields, {"what": "state changed", **_from_closed(record, fields)}


def _snooze(call: Call, record_set: str, record: dict, at: str):
    until = call.args.get("snoozed_until")
    if until is None:
        raise refuse("parameter_not_found", "snooze needs snoozed_until: when the conversation opens again, in Unix "
                                            "seconds.")
    earliest = unix(at) + 1
    if until < earliest:
        raise refuse("parameter_invalid", f"snoozed_until must be in the future. The earliest number taken for this "
                                          f"conversation is {earliest}.")
    if until > LAST_TIME:
        raise refuse("parameter_invalid", f"snoozed_until is Unix seconds, and {_cut(until)} lies after the year "
                                          "9999. Give seconds, not milliseconds.")
    fields, reopened = {}, {}
    if workspace.state_of(record_set, record, call.today) == "closed":
        fields = _opened(record_set, record)
        reopened = _from_closed(record, fields)
    fields["snoozed_until"] = moment(until)
    return fields, {"what": "snoozed", "until": moment(until), **reopened}


def _assign(call: Call, record_set: str, record: dict, at: str):
    given = call.args.get("assignee_id")
    if given is None:
        raise refuse("parameter_not_found", "assign needs assignee_id: the id of a teammate (list_admins) or of a team "
                                            "(list_teams), or 0 for nobody.")
    before = workspace.holder(call.store, record_set, record)
    after = _assignee(call, given, before)
    if after == before:
        raise refuse("conversation_already_assigned_to_assignee",
                     "The conversation is with nobody already." if after == (None, None) else
                     f"The conversation is with {str(given).strip()} already.")
    fields, reopened = {}, {}
    if workspace.state_of(record_set, record, call.today) == "closed":
        fields = _opened(record_set, record)
        reopened = _from_closed(record, fields)
    fields["owner_id"], fields["team"] = after
    return fields, {"what": "assigned", "owner_from": before[0], "owner_to": after[0], "team_from": before[1],
                    "team_to": after[1], **reopened}


def _assignee(call: Call, given, before: tuple) -> tuple[str | None, str | None]:
    """(the employee's key, the NAME of the team) the conversation would be with, or a refusal."""
    if set(str(given).strip()) == {"0"}:
        return None, None
    person = ids.admin_key(given)
    if person in teammates(call.store):
        if not workspace.has_inbox_seat(call.store, person):
            raise refuse("parameter_invalid", f"The teammate {str(given).strip()} has no inbox seat, so no "
                                              "conversation can be assigned to them. list_admins shows who has one.")
        return person, before[1]  # the product keeps the team
    team = call.store.data["su_teams"].get(ids.team_key(given))
    if team is None:
        raise refuse("not_found", f"There is no teammate and no team with the id {str(given)[:80]!r}. list_admins and "
                                  "list_teams give the ids; 0 is nobody.")
    return None, team["name"]  # the product clears the teammate


def _opened(record_set: str, record: dict) -> dict:
    """The fields that open a closed conversation. A ticket stays resolved: only the conversation is open again."""
    if record_set != workspace.TICKETS:
        return {"state": "open"}
    fields = {"state": "resolved", "closed_at": None}
    if not record.get("resolved_at"):
        if not record.get("closed_at"):
            raise refuse("data_invalid", f"{record['id']} is closed and holds no time of its ending, so it cannot be "
                                         "opened here. The company's own system has to put that right first.")
        fields["resolved_at"] = record["closed_at"]
    return fields


def _from_closed(record: dict, fields: dict) -> dict:
    """What the entry says of the opening. A ticket's closing time leaves its record here, so the entry keeps it:
    the time a conversation was first and last closed is still known afterwards."""
    entry = {"from": "closed", "to": fields["state"]}
    if "closed_at" in fields and record.get("closed_at"):
        entry["was_closed_at"] = record["closed_at"]
    return entry


ACTIONS = {"close": _close, "snooze": _snooze, "open": _open, "assign": _assign}


# ------------------------------------------------------------------ articles
def create_article(call: Call) -> dict:
    by = acting(call)
    fields = _article_fields(call, "parameter_not_found")
    held, at = call.store.data["su_articles"], stamp(None, call.today)
    key = call.store.next_free(COUNTER, FIRST_ARTICLE, held, lambda n: f"KB-{n}")  # nothing is refused from here on
    record = rules.new_article(key, fields.pop("title"), fields.pop("text", ""), fields.pop("topics", []),
                               fields.pop("published", False), by, at, call.today)
    held[key] = record | {name: value for name, value in fields.items() if name not in record}
    return workspace.article(call.store, held[key])


def update_article(call: Call) -> dict:
    by = acting(call)
    given, data = call.args["id"], call.store.data
    record = data["su_articles"].get(ids.article_key(given))
    if record is None:
        meant = str(given).strip().upper()
        hint = f" The id of {meant} is {ids.article_id(meant)}." if meant in data["su_articles"] else ""
        raise refuse("not_found", f"There is no article with the id {str(given)[:80]!r}.{hint}")
    if call.args.get("locale", workspace.LOCALE) != workspace.LOCALE:
        raise refuse("data_invalid", f"The help centre is in English only (locale {workspace.LOCALE}) and holds no "
                                     f"translations, so nothing can be written for {call.args['locale'][:40]!r}.")
    if not any(name in call.args for name in FIELDS):
        raise refuse("parameter_invalid", f"No field to change is given. Give at least one of: {', '.join(FIELDS)}.")
    if "locale" in call.args and not any(name in call.args for name in OF_A_LANGUAGE):
        raise refuse("parameter_invalid", "With a locale the product wants a field of the article in that language: "
                                          f"at least one of {', '.join(OF_A_LANGUAGE)}. To move the article to "
                                          "another collection only, leave locale out.")
    fields = _article_fields(call, "parameter_invalid")
    if fields.get("text", record["text"]) != record["text"]:
        fields |= rules.still_true(data, record, fields["text"])
    else:  # the same text again says nothing new about the article: whether it is written in full stays as held
        fields.pop("written_in_full", None)
    written = [time for time in (record.get("created_at"), record.get("changed_at")) if time]
    latest = max(written, key=unix, default=None)
    record.update(fields | {"changed_at": stamp(latest, call.today), "changed_by": by})
    return workspace.article(call.store, record)


def _article_fields(call: Call, no_title: str) -> dict:
    """The arguments of an article as the company's keys, each checked. An argument left out gives no key."""
    args, fields = call.args, {}
    if "title" in args:
        fields["title"] = args["title"].strip()
        if not fields["title"]:
            raise refuse(no_title, "An article needs a title, and the title given is empty.")
    if "body" in args:
        fields["text"] = as_text(args["body"])
        fields["written_in_full"] = bool(fields["text"])
    if "description" in args:
        fields["description"] = as_text(args["description"])
    if "state" in args:
        fields["published"] = args["state"] == "published"
    if "parent_id" in args:
        topic = ids.collection_key(args["parent_id"])
        if topic not in call.store.data["su_topics"]:
            raise refuse("parameter_invalid", f"There is no collection with the id {_cut(args['parent_id'])}. The "
                                              "parent of an article shows the id of its collection.")
        fields["topics"] = [topic]
    if args.get("audience_ids"):
        raise refuse("not_found", f"There is no audience with the id {str(args['audience_ids'][0])[:80]!r}: the "
                                  "workspace has no audiences. Nothing was saved.")
    fields |= {name: args[name] for name in FLAGS if name in args}
    rules.no_card_number(fields.get("title"), fields.get("text"), fields.get("description"),
                         spaced(args.get("title")), spaced(args.get("body")), spaced(args.get("description")))
    return fields


CHANGES = {"add_internal_note": add_internal_note, "update_conversation": update_conversation,
           "create_article": create_article, "update_article": update_article}
