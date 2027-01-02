"""The ids of the HubSpot door: the company's keys as the product's record ids, and back.

The product names a record with digits written as text. The company names its records with keys such as ACC-1201. An
id is made from a key by one fixed rule, so nothing is stored for it and an id can always be turned back:

    two digits that say which record set the key belongs to, then the number of the key

    a company            ACC-1201      201201
    a person             CON-1301      211301
    an enquiry           LD-1001       221001
    a deal               OPP-1531      231531
    a line of a deal     OPP-1531-2    241531002     a second number takes three more digits
    a price              PBL-1701-1    491701001

RECORDS below names every kind. An id has 15 digits at most and never begins with 0. Two records never share an id,
also when their object types differ: the older calls of the product name a note, a call, an email and a meeting by one
number, so those must not meet, and one rule for everything is simpler to explain.

An employee has an owner id (text) and a user id (a number), and a department has a team id. They are made in the same
way, with digits of their own, so none of them is ever the id of a record. The product's own object types keep the
product's type ids. The ids of a custom object, a pipeline and a stage are made here too.
"""

from __future__ import annotations

import re

MOST_DIGITS = 15
SLOTS = 1000  # the second number of a key with two numbers is from 1 to 999
_KEY = re.compile(r"([A-Z]+)-([1-9][0-9]*)(?:-([1-9][0-9]*))?")
_ID = re.compile(r"[1-9][0-9]{2,14}")

# the first two digits of an id -> (the letters of the company's key, how many numbers the key has)
RECORDS: dict[str, tuple[str, int]] = {
    "20": ("ACC", 1),   # an account: a company
    "21": ("CON", 1),   # a person at an account: a contact
    "22": ("LD", 1),    # an enquiry: a contact
    "23": ("OPP", 1),   # an opportunity: a deal
    "24": ("OPP", 2),   # a line of an opportunity: a line item
    "25": ("CASE", 1),  # a support case: a ticket
    "26": ("PRD", 1),   # a product
    "28": ("QUO", 1),   # a quote
    "29": ("QUO", 2),   # a line of a quote: a line item
    "30": ("MTN", 1),   # a note of a meeting: a note
    "31": ("ACT", 1),   # an activity: a call, an email or a meeting
    "32": ("CAL", 1),   # a meeting of the calendar: a meeting
    "33": ("BKO", 1),   # a booked order: an order
    "40": ("TER", 1), "41": ("PRT", 1), "42": ("DR", 1), "43": ("SUB", 1), "44": ("ORF", 1), "45": ("DAP", 1),
    "46": ("CRF", 1), "47": ("RRQ", 1), "48": ("RQD", 1), "49": ("PBL", 2),  # the custom objects
}
OWNER, USER, TEAM, PIPELINE = "11", "12", "13", "90"  # first digits that no record has
_DIGITS = {kind: digits for digits, kind in RECORDS.items()}

# The product's own type ids. The first 23, in this order, are the ones hubspot-get-link knows.
LINK_TYPES: dict[str, str] = {
    "appointments": "0-421", "calls": "0-48", "communications": "0-18", "companies": "0-2", "contacts": "0-1",
    "courses": "0-410", "deals": "0-3", "emails": "0-49", "leads": "0-136", "line_items": "0-8",
    "listings": "0-420", "marketing_events": "0-54", "meetings": "0-47", "notes": "0-46", "orders": "0-123",
    "postal_mail": "0-116", "products": "0-7", "quotes": "0-14", "services": "0-162", "subscriptions": "0-69",
    "tasks": "0-27", "tickets": "0-5", "users": "0-115"}
OTHER_TYPES: dict[str, str] = {
    "carts": "0-142", "discounts": "0-84", "feedback_submissions": "0-19", "fees": "0-85", "goals": "0-74",
    "invoices": "0-53", "payments": "0-101", "projects": "0-970", "taxes": "0-86"}
TYPE_IDS: dict[str, str] = {**LINK_TYPES, **OTHER_TYPES}


# ------------------------------------------------------------------ records
def _made(digits: str, body: str, key) -> str:
    made = digits + body
    if len(made) > MOST_DIGITS:
        raise ValueError(f"{key!r} is too long to be an id.")
    return made


def to_id(key) -> str:
    """The record id of a company key: to_id("ACC-1201") is "201201". ValueError for a key of no known kind."""
    found = _KEY.fullmatch(key) if isinstance(key, str) else None
    digits = _DIGITS.get((found.group(1), 2 if found.group(3) else 1)) if found else None
    if digits is None:
        raise ValueError(f"{key!r} is not the key of a record of this account.")
    if not found.group(3):
        return _made(digits, found.group(2), key)
    if int(found.group(3)) >= SLOTS:
        raise ValueError(f"{key!r} is not the key of a record: its second number is from 1 to {SLOTS - 1}.")
    return _made(digits, f"{found.group(2)}{int(found.group(3)):03d}", key)


def _text(value) -> str:
    """An id given as text or as a whole number, as text. Anything else, and anything too long, is no id: ""."""
    if isinstance(value, bool):
        return ""
    if isinstance(value, int):
        value = str(value) if 0 < value < 10 ** MOST_DIGITS else ""
    return value if isinstance(value, str) and _ID.fullmatch(value) else ""


def to_key(record_id) -> str | None:
    """The company key of a record id, given as text or as a whole number. None when it is no id of this door."""
    text = _text(record_id)
    letters, numbers = RECORDS.get(text[:2], ("", 0))
    body = text[2:]
    if not letters or body.startswith("0"):
        return None
    if numbers == 1:
        return f"{letters}-{body}"
    first, second = body[:-3], int(body[-3:])
    return f"{letters}-{first}-{second}" if first and second else None


# ------------------------------------------------------------------ people and departments
def _numbered(digits: str, letters: str, key, what: str) -> str:
    found = _KEY.fullmatch(key) if isinstance(key, str) else None
    if found is None or found.group(1) != letters or found.group(3):
        raise ValueError(f"{key!r} is not the key of {what}.")
    return _made(digits, found.group(2), key)


def owner_id(employee_key) -> str:
    """The owner id of an employee: owner_id("EMP-3351") is "113351". Ownership is always written with it."""
    return _numbered(OWNER, "EMP", employee_key, "an employee")


def owner_key(value) -> str | None:
    """The employee an owner id names, or None. The user id of an employee is no owner id."""
    text = _text(value)
    return f"EMP-{text[2:]}" if text[:2] == OWNER and text[2] != "0" else None


def user_id(employee_key) -> int:
    """The user id of an employee, a number: user_id("EMP-3351") is 123351."""
    return int(_numbered(USER, "EMP", employee_key, "an employee"))


def team_id(department_key) -> str:
    """The team id of a department: team_id("DEP-11") is "1311"."""
    return _numbered(TEAM, "DEP", department_key, "a department")


# ------------------------------------------------------------------ custom objects, pipelines and stages
def custom_type_id(letters: str) -> str:
    """The type id of the custom object whose records have these keys: 2-, the two digits of its records, six zeros."""
    digits = next((d for (known, _), d in _DIGITS.items() if known == letters and d[0] == "4"), None)
    if digits is None:
        raise ValueError(f"{letters!r} is not a kind of key that a custom object of this account has.")
    return f"2-{digits}000000"


def pipeline_id(number: int) -> str:
    """A pipeline of the account: 900100 is the first, 900200 the second."""
    return f"{PIPELINE}{number:02d}00"


def stage_id(pipeline: int, number: int) -> str:
    """A stage of a pipeline: 900103 is the third stage of the first pipeline."""
    return f"{PIPELINE}{pipeline:02d}{number:02d}"
