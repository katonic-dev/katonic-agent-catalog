"""The ids of the Zendesk door: the company's keys as the product's whole numbers, and back.

Nothing is stored for an id. It is worked out from the company's key, and where it names a part of a record from the
part's place in the record's OWN list, which only grows at its end. So an id survives a restart and a reset.

    ticket                TKT-4101   4101              the number itself
    user, a contact       CNT-2601   1002601           each kind has a block of a million of its own
    user, an employee     EMP-3043   2003043
    organization          CUS-601    3000601
    group                 TEAM-1     4000001
    ticket field          101        5000101
    view                  1          6000001          the view of a team has 10 and the number of the team
    SLA policy                       7000001
    ticket metric         TKT-4101   8004101
    section               TP-3       9000003           the door's own section is 9900000
    category                         10000001
    permission group                 11000001
    article               KB-5       12000005
    translation           KB-5       13000005
    option of a field     101, 1     14001001          1,000 for each field of the company, and the place from 1
    comment               TKT-4101   4101100000        the ticket, 1 and the place: 0 is the description
    internal note         TKT-4101   4101200002        the ticket, 2 and the place in the history
    audit                 TKT-4101   4101300001        the ticket, 3 and the place in the history, or 4 and in the messages
    event of an audit                410130000101      the audit and the place in it, from 1
    chat                  CHT-4401   "CHT-4401"        text, as in the product

The way back looks the number up in the record set of the kind that was asked. An id of another kind, or of a record
that is not there, gives None. No other file of the door builds or cuts an id.
"""

from __future__ import annotations

import re

from .shared import teammates

BLOCK = 1_000_000
CONTACTS, EMPLOYEES, ORGANIZATIONS, GROUPS, FIELDS, VIEWS, POLICIES, METRICS, SECTIONS, CATEGORIES, PERMISSIONS, \
    ARTICLES, TRANSLATIONS, OPTIONS = range(1, 15)

SLA_POLICY = POLICIES * BLOCK + 1
CATEGORY = CATEGORIES * BLOCK + 1
PERMISSION_GROUP = PERMISSIONS * BLOCK + 1
OWN_SECTION = "own"  # stands for a company key where the section is the door's own
_OWN_SECTION_NUMBER = 900_000

HISTORY, MESSAGES = "history", "messages"
_COMMENT, _NOTE, _AUDIT_OF_HISTORY, _AUDIT_OF_MESSAGES = 1, 2, 3, 4
_PLACES = 100_000        # the places a part of a ticket has room for
_EVENTS = 100            # the events an audit has room for

_KEY = re.compile(r"^([A-Z]+)-([0-9]+)$")


# ------------------------------------------------------------------ keys and numbers
def _number(key, letters: str) -> int:
    """The number of a company key with these letters. Another key is a fault of the door, not of the caller."""
    found = _KEY.match(key) if isinstance(key, str) else None
    if not found or found.group(1) != letters or not 0 < int(found.group(2)) < BLOCK:
        raise ValueError(f"{key!r} is not a key of the form {letters}-<number>.")
    return int(found.group(2))


def _whole(given) -> int | None:
    """An id as a whole number, given as a number or as its digits. None for anything else."""
    if isinstance(given, int) and not isinstance(given, bool):
        return given if given > 0 else None
    if isinstance(given, str) and re.fullmatch(r"[0-9]{1,30}", given):
        return int(given) or None
    return None


def _in_block(given, block: int) -> int | None:
    """The number an id holds in the block of its kind, None when the id lies in another block."""
    number = _whole(given)
    return number - block * BLOCK if number is not None and block * BLOCK < number < (block + 1) * BLOCK else None


def _held(records, letters: str, number: int | None) -> str | None:
    """The key with this number as the record set writes it, None when no record has it."""
    if number is None:
        return None
    key = f"{letters}-{number}"
    if key in records:
        return key
    for held in records:  # a key with zeros in front of its number
        found = _KEY.match(held)
        if found and found.group(1) == letters and int(found.group(2)) == number:
            return held
    return None


# ------------------------------------------------------------------ tickets and what is worked out from one
def ticket_id(key: str) -> int:
    return _number(key, "TKT")


def ticket_key(store, given) -> str | None:
    number = _whole(given)
    return _held(store.data["su_tickets"], "TKT", number if number is not None and number < BLOCK else None)


def metric_id(key: str) -> int:
    """The id of the metric of the ticket with this key."""
    return METRICS * BLOCK + _number(key, "TKT")


def metric_key(store, given) -> str | None:
    """The key of the ticket whose metric this is."""
    return _held(store.data["su_tickets"], "TKT", _in_block(given, METRICS))


# ------------------------------------------------------------------ people, organizations, groups
def user_id(key: str) -> int:
    """The id of a contact (CNT-...) or of an employee (EMP-...)."""
    if str(key).startswith("CNT-"):
        return CONTACTS * BLOCK + _number(key, "CNT")
    return EMPLOYEES * BLOCK + _number(key, "EMP")


def user_key(store, given) -> str | None:
    """The key of a contact or of an employee of customer service. Another employee is no user of the account."""
    return (_held(store.data["su_contacts"], "CNT", _in_block(given, CONTACTS))
            or _held(teammates(store), "EMP", _in_block(given, EMPLOYEES)))


def organization_id(key: str) -> int:
    return ORGANIZATIONS * BLOCK + _number(key, "CUS")


def organization_key(store, given) -> str | None:
    return _held(store.data["rg_customers"], "CUS", _in_block(given, ORGANIZATIONS))


def group_id(key: str) -> int:
    return GROUPS * BLOCK + _number(key, "TEAM")


def group_key(store, given) -> str | None:
    return _held(store.data["su_teams"], "TEAM", _in_block(given, GROUPS))


# ------------------------------------------------------------------ ticket fields, their options, views
def field_id(number: int) -> int:
    """The id of a ticket field, from its number: 1 to 3 for the product's own, from 101 for the company's."""
    return FIELDS * BLOCK + number


def field_number(given) -> int | None:
    """The number in the id of a ticket field. fields.py says whether there is such a field."""
    return _in_block(given, FIELDS)


def option_id(field: int, place: int) -> int:
    """The id of an option: field is the number of the ticket field, from 101, and place counts from 1."""
    if not 100 < field < 1100 or not 0 < place < 1000:
        raise ValueError(f"No option {place} of the field {field}.")
    return OPTIONS * BLOCK + 1000 * (field - 100) + place


def option_place(given) -> tuple[int, int] | None:
    """(the number of the ticket field, the place of the option). fields.py says whether there is such an option."""
    number = _in_block(given, OPTIONS)
    if number is None or number < 1000 or number % 1000 == 0:
        return None
    return number // 1000 + 100, number % 1000


def view_id(number: int) -> int:
    return VIEWS * BLOCK + number


def team_view_number(key: str) -> int:
    """The number of the view that holds the tickets of the team with this key: 10 and the number of the team."""
    return 10 + _number(key, "TEAM")


def view_number(given) -> int | None:
    """The number in the id of a view, from 1. desk.py says whether there is such a view."""
    return _in_block(given, VIEWS)


# ------------------------------------------------------------------ the help centre
def section_id(key: str) -> int:
    """The id of a help topic (TP-...) as a section, or of the door's own section (OWN_SECTION)."""
    return SECTIONS * BLOCK + (_OWN_SECTION_NUMBER if key == OWN_SECTION else _number(key, "TP"))


def section_key(store, given) -> str | None:
    """The key of the help topic, OWN_SECTION for the door's own section, None for no section."""
    number = _in_block(given, SECTIONS)
    return OWN_SECTION if number == _OWN_SECTION_NUMBER else _held(store.data["su_topics"], "TP", number)


def topic_number(key: str) -> int:
    """The number in the key of a help topic."""
    return _number(key, "TP")


def article_id(key: str) -> int:
    return ARTICLES * BLOCK + _number(key, "KB")


def article_key(store, given) -> str | None:
    return _held(store.data["su_articles"], "KB", _in_block(given, ARTICLES))


def translation_id(key: str) -> int:
    """The id of the one translation of the article with this key."""
    return TRANSLATIONS * BLOCK + _number(key, "KB")


def translation_key(store, given) -> str | None:
    """The key of the article whose translation this is."""
    return _held(store.data["su_articles"], "KB", _in_block(given, TRANSLATIONS))


# ------------------------------------------------------------------ chats
def chat_id(key: str) -> str:
    return key


def chat_key(store, given) -> str | None:
    """The key itself. Upper and lower case count."""
    return given if isinstance(given, str) and given in store.data["su_chats"] else None


# ------------------------------------------------------------------ the parts of a ticket
def _part(key: str, kind: int, place: int, first: int = 1) -> int:
    if not first <= place < _PLACES:
        raise ValueError(f"No place {place} in a list of {key}.")
    return ticket_id(key) * BLOCK + kind * _PLACES + place


def _part_of(store, given) -> tuple[str, int, int] | None:
    """(the key of the ticket, the kind of the part, its place)."""
    number = _whole(given)
    if number is None or number < BLOCK:
        return None
    key = ticket_key(store, number // BLOCK)
    return (key, number % BLOCK // _PLACES, number % _PLACES) if key else None


def _entry(store, key: str, place: int) -> dict | None:
    history = store.data["su_tickets"][key].get(HISTORY) or []
    return history[place - 1] if 0 < place <= len(history) else None


def comment_id(key: str, place: int) -> int:
    """A comment of a ticket: place 0 is the description, from 1 the entries of its messages."""
    return _part(key, _COMMENT, place, 0)


def note_id(key: str, place: int) -> int:
    """The comment that an internal note is: place counts the entries of the ticket's history, from 1."""
    return _part(key, _NOTE, place)


def comment_place(store, given) -> tuple[str, str, int] | None:
    """(the key of the ticket, MESSAGES or HISTORY, the place) of a comment. The description has place 0 of MESSAGES."""
    found = _part_of(store, given)
    if not found:
        return None
    key, kind, place = found
    if kind == _COMMENT and place <= len(store.data["su_tickets"][key].get(MESSAGES) or []):
        return key, MESSAGES, place
    if kind == _NOTE and (_entry(store, key, place) or {}).get("what") == "note":
        return key, HISTORY, place
    return None


def audit_id(key: str, where: str, place: int) -> int:
    """The audit whose first entry stands at this place, from 1, of HISTORY or of MESSAGES."""
    return _part(key, {HISTORY: _AUDIT_OF_HISTORY, MESSAGES: _AUDIT_OF_MESSAGES}[where], place)


def audit_place(store, given) -> tuple[str, str, int] | None:
    """(the key of the ticket, HISTORY or MESSAGES, the place). Whether an audit begins there is for tickets.audits."""
    found = _part_of(store, given)
    where = {_AUDIT_OF_HISTORY: HISTORY, _AUDIT_OF_MESSAGES: MESSAGES}.get(found[1]) if found else None
    if where is None:
        return None
    key, _, place = found
    return (key, where, place) if 0 < place <= len(store.data["su_tickets"][key].get(where) or []) else None


def event_id(audit: int, place: int) -> int:
    """An event of an audit, by its place in it from 1. A Comment event has the id of its comment instead."""
    if not 0 < place < _EVENTS:
        raise ValueError(f"No place {place} in the audit {audit}.")
    return audit * _EVENTS + place


def event_place(given) -> tuple[int, int] | None:
    """(the id of the audit, the place in it)."""
    number = _whole(given)
    return (number // _EVENTS, number % _EVENTS) if number and number >= _EVENTS and number % _EVENTS else None
