"""The ids of the Intercom door: the company's keys as the product's ids, and back.

The product names a conversation, an article, a teammate and a team with a number, and a contact and a company
with 24 hexadecimal characters. The company names its records with keys such as TKT-4101. An id is made from a
key by a fixed rule, so nothing is stored for it and an id can always be turned back:

    a ticket             TKT-4101    1004101        1 and the number in six digits
    an email             EML-4201    2004201        2 ...
    a call               CALL-4301   3004301        3 ...
    a chat               CHT-4401    4004401        4 ...
    a service conversation  CNV-4901  5004901       5 ...
    a part of a conversation         1004101002     the conversation's id and the part's place, three digits from 001
    a contact            CNT-2601    636f6e740000000000002601    "cont" in hexadecimal, the number in sixteen digits
    a company            CUS-601     636f6d700000000000000601    "comp" in hexadecimal, the number in sixteen digits
    an article           KB-12       12
    a collection         TP-3        800003
    a teammate           EMP-3384    3384
    a team               TEAM-1      5000001

A teammate's id and a team's id never meet, because one argument of the product takes either.
"""

from __future__ import annotations

import re

# the first digit of a conversation's id -> (the letters of the company's key, the record set that holds it)
KINDS: dict[str, tuple[str, str]] = {
    "1": ("TKT", "su_tickets"), "2": ("EML", "su_emails"), "3": ("CALL", "su_calls"), "4": ("CHT", "su_chats"),
    "5": ("CNV", "su_service_conversations")}
_DIGIT_OF = {letters: digit for digit, (letters, _) in KINDS.items()}
CONTACT, COMPANY = "636f6e74", "636f6d70"  # the first eight characters of a contact's and of a company's id
COLLECTIONS = 800000   # a collection's id is this and the number of the company's help topic
TEAMS = 5000000        # a team's id is this and the number of the company's team
HELP_CENTRE = 1        # the company has one help centre
MOST = 999999          # the highest number of a key that an id can carry

_KEY = re.compile(r"^([A-Z]+)-([0-9]{1,6})$")
_CONVERSATION = re.compile(r"^([1-5])([0-9]{6})$")
_HEX = re.compile(r"^([0-9a-f]{8})([0-9]{16})$")
_ADDRESS = re.compile(r"^https?://[^\s?#]+/([0-9]+)/?(?:[?#]\S*)?$")
_NUMBER = re.compile(r"^[0-9]{1,30}$")   # no id is longer, and a longer run of digits is no number to work with


def _split(key, letters: str) -> int | None:
    """The number of a company key with these letters, or None when the text is no such key."""
    found = _KEY.match(key) if isinstance(key, str) else None
    return int(found.group(2)) if found and found.group(1) == letters else None


def _needed(key: str, letters: str) -> int:
    number = _split(key, letters)
    if number is None:
        raise ValueError(f"{key!r} is not a key of the form {letters}-<number>.")
    return number


def _digits(given) -> str | None:
    """A whole number given as a number or as text, as its digits without leading zeros. None for anything else."""
    if isinstance(given, bool):
        return None
    if isinstance(given, int):
        return str(given) if 0 <= given < 10 ** 30 else None
    if isinstance(given, str) and _NUMBER.match(given.strip()):
        return str(int(given.strip()))
    return None


# ------------------------------------------------------------------ conversations and their parts
def conversation_id(key: str) -> str:
    """The product's id of a conversation of the company: TKT-4101 -> "1004101"."""
    found = _KEY.match(key) if isinstance(key, str) else None
    if not found or found.group(1) not in _DIGIT_OF:
        raise ValueError(f"{key!r} is not the key of a ticket, an email, a call, a chat or a service conversation.")
    return f"{_DIGIT_OF[found.group(1)]}{int(found.group(2)):06d}"


def conversation_key(given) -> str | None:
    """The company's key of the conversation an argument names, or None when it names none.

    Taken: the number ("1004101" or 1004101), the form conversation_1004101, and an address that ends in the
    number. The company's own key and the short number of a ticket (4101) are not ids.
    """
    text = given
    if isinstance(given, str):
        text = given.strip()
        if text.startswith("conversation_"):
            text = text[len("conversation_"):]
        else:
            address = _ADDRESS.match(text)
            if address:
                text = address.group(1)
    digits = _digits(text)
    found = _CONVERSATION.match(digits) if digits else None
    if not found:
        return None
    return f"{KINDS[found.group(1)][0]}-{int(found.group(2))}"


def record_set(key: str) -> str | None:
    """The record set of the company that holds a conversation with this key, or None."""
    found = _KEY.match(key) if isinstance(key, str) else None
    return KINDS[_DIGIT_OF[found.group(1)]][1] if found and found.group(1) in _DIGIT_OF else None


def part_id(conversation: str, place: int) -> str:
    """The id of a part: the conversation's id and the part's place, counted from 1."""
    if not _CONVERSATION.match(conversation) or place < 1:
        raise ValueError(f"No part {place} of the conversation {conversation!r}.")
    return f"{conversation}{place:03d}"


def part_place(given) -> tuple[str, int] | None:
    """(the conversation's id, the place) of a part's id, or None."""
    digits = _digits(given)
    if not digits or len(digits) < 10 or not _CONVERSATION.match(digits[:7]) or int(digits[7:]) < 1:
        return None
    return digits[:7], int(digits[7:])


# ------------------------------------------------------------------ contacts and companies
def contact_id(key: str) -> str:
    return f"{CONTACT}{_needed(key, 'CNT'):016d}"


def contact_key(given) -> str | None:
    """The company's key of the contact an argument names (with or without contact_), or None."""
    return _hex_key(given, "contact_", CONTACT, "CNT")


def company_id(key: str) -> str:
    return f"{COMPANY}{_needed(key, 'CUS'):016d}"


def company_key(given) -> str | None:
    """The company's key of the customer company an argument names (with or without company_), or None."""
    return _hex_key(given, "company_", COMPANY, "CUS")


def _hex_key(given, word: str, start: str, letters: str) -> str | None:
    if not isinstance(given, str):
        return None
    text = given.strip()
    if text.startswith(word):
        text = text[len(word):]
    found = _HEX.match(text)
    if not found or found.group(1) != start or int(found.group(2)) > MOST:
        return None
    return f"{letters}-{int(found.group(2))}"


def prefixed(kind: str, record_id: str) -> str:
    """An id as search gives it and fetch takes it: conversation_..., contact_... or company_..."""
    if kind not in ("conversation", "contact", "company"):
        raise ValueError(f"{kind!r} has no prefixed id.")
    return f"{kind}_{record_id}"


def kind_of(given) -> str | None:
    """Which kind of record a prefixed id names: conversation, contact or company. None without a known prefix."""
    if isinstance(given, str):
        for kind in ("conversation", "contact", "company"):
            if given.strip().startswith(f"{kind}_"):
                return kind
    return None


# ------------------------------------------------------------------ articles and collections
def article_id(key: str) -> str:
    return str(_needed(key, "KB"))


def article_key(given) -> str | None:
    digits = _digits(given)
    return f"KB-{digits}" if digits and 0 < int(digits) <= MOST else None


def collection_id(key: str) -> int:
    return COLLECTIONS + _needed(key, "TP")


def collection_key(given) -> str | None:
    digits = _digits(given)
    number = int(digits) - COLLECTIONS if digits else 0
    return f"TP-{number}" if 0 < number <= 99999 else None


# ------------------------------------------------------------------ teammates and teams
def admin_id(key: str) -> int:
    return _needed(key, "EMP")


def admin_key(given) -> str | None:
    """The employee key a teammate's id names, or None. A team's id is not a teammate's."""
    digits = _digits(given)
    return f"EMP-{digits}" if digits and 0 < int(digits) < TEAMS else None


def team_id(key: str) -> int:
    return TEAMS + _needed(key, "TEAM")


def team_key(given) -> str | None:
    digits = _digits(given)
    number = int(digits) - TEAMS if digits else 0
    return f"TEAM-{number}" if 0 < number <= 99999 else None
