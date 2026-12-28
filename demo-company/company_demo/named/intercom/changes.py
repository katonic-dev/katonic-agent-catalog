"""The four tools of the Intercom door that change the company's records.

Every handler takes the same path. It finds who acts and the record, checks everything that can be refused, works out
the fields and the one entry of the history to write, and only then writes. A refusal anywhere on the way leaves the
company as it was and uses no number for a new article. The answer is read back from the record through workspace.py.
The writing itself, and what a change writes that another door makes too, stands in support_records.py.

The keys written on a conversation are those of a ticket, on every kind: state, snoozed_until, owner_id, team, history,
and on a ticket closed_at and resolved_at. One call writes one time (_time) on everything it writes.

rules.py holds what the company asks of these tools. README.md beside this file says what is refused and why.
"""

from __future__ import annotations

from ..door import Call
from ..support_records import (COUNTER, FIRST_ARTICLE, CannotHold, _from_closed, _opened, assign,  # noqa: F401
                               change_article, close, make_article, note, write)
from . import ids, rules, workspace
from .shared import acting, as_text, moment, refuse, spaced, stamp, teammates, unix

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


# ------------------------------------------------------------------ add_internal_note
def add_internal_note(call: Call) -> dict:
    by = acting(call)
    record_set, record = _find(call)
    text = as_text(call.args["body"])
    if not text:
        raise refuse("parameter_invalid", "The body of a note cannot be empty.")
    rules.no_card_number(text, spaced(call.args["body"]))
    at, (fields, entries, messages) = _time(call, record_set, record), note(text, by)
    owner, _ = workspace.holder(call.store, record_set, record)
    if (record_set != workspace.TICKETS and owner not in (None, by)
            and workspace.state_of(record_set, record, call.today) == "snoozed"):
        fields["snoozed_until"] = None
        entries[0]["unsnoozed"] = True
    write(record, at, by, [(fields, entries, messages)])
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
    write(record, at, by, [ACTIONS[action](call, record_set, record, at)])
    now = workspace.conversation(call.store, call.today, record["id"], parts=False)
    return {"conversation_id": now["id"], "action": action,
            **{name: now[name] for name in ("state", "snoozed_until", "admin_assignee_id", "team_assignee_id")}}


# Each action gives (the fields to write, the entries of the history without their time and author, no messages), all
# empty when there is nothing to write. None of them writes.
def _close(call: Call, record_set: str, record: dict, at: str):
    if workspace.state_of(record_set, record, call.today) == "closed":
        return {}, [], []
    if record_set == workspace.TICKETS:
        if record["state"] != "resolved":
            raise refuse("parameter_invalid", f"A ticket can be closed only once it is resolved. {record['id']} is "
                                              f"{record['state']!r} in the company's records, and no tool here "
                                              "resolves a ticket.")
        return close(record, at)
    fields = {"state": "closed"}
    if "snoozed_until" in record:
        fields["snoozed_until"] = None
    return fields, [{"what": "state changed", "from": "open", "to": "closed"}], []


def _open(call: Call, record_set: str, record: dict, at: str):
    state = workspace.state_of(record_set, record, call.today)
    if state == "open":
        return {}, [], []
    if state == "snoozed":
        return {"snoozed_until": None}, [{"what": "unsnoozed"}], []
    fields, reopened = _reopened(record_set, record)
    return fields, [{"what": "state changed", **reopened}], []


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
        fields, reopened = _reopened(record_set, record)
    fields["snoozed_until"] = moment(until)
    return fields, [{"what": "snoozed", "until": moment(until), **reopened}], []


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
    fields, entries, messages = assign(record, *after, before=before)
    if workspace.state_of(record_set, record, call.today) == "closed":
        opened, reopened = _reopened(record_set, record)
        fields = opened | fields
        entries[0] |= reopened
    return fields, entries, messages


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


def _reopened(record_set: str, record: dict) -> tuple[dict, dict]:
    """(the fields that open a closed conversation, what the entry says of it), or a refusal."""
    try:
        fields = _opened(record_set, record)
    except CannotHold as why:
        raise refuse("data_invalid", str(why)) from None
    return fields, _from_closed(record, fields)


ACTIONS = {"close": _close, "snooze": _snooze, "open": _open, "assign": _assign}


# ------------------------------------------------------------------ articles
def create_article(call: Call) -> dict:
    by = acting(call)
    fields = _article_fields(call, "parameter_not_found")
    # nothing is refused from here on. What is left in fields are the keys that not every article has
    record = make_article(call.store, call.today, by, by, fields.pop("title"), fields.pop("text", ""),
                          fields.pop("topics", []), fields.pop("published", False), more=fields)
    return workspace.article(call.store, record)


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
    change_article(call.store, call.today, by, record, _article_fields(call, "parameter_invalid"))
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
