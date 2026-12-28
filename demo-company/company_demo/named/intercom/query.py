"""The query text of the tool search, the operators of the timing filters, and the pages of every tool that pages.

This file knows nothing of the company. It works on records in the product's layout (plain dicts) and on two tables
of fields. The vendor prints the form of a query and a few examples. The fields and the operators below are ours,
taken from the search of the vendor's public API.

A query is a row of terms with spaces between them: name:value or name:operator:value. A value with a space, a
colon or a dot is in double quotes, and inside quotes \\" is a quote. Nothing in a query is skipped: a term that
cannot be read is refused, and the refusal names it.
"""

from __future__ import annotations

import json
import math
import re
import zlib
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from . import ids
from .shared import as_text, refuse

# ------------------------------------------------------------------ the fields
TEXT, BODY, NUMBER, TIME = "text", "body", "number", "time"
BOOLEAN, ID_LIST, COMPANY_LIST, PHONE = "boolean", "id list", "company list", "phone ending"

ANY = ("eq", "neq")
ORDER = ("gt", "lt", "gte", "lte")
PARTS = ("contains", "starts_with", "ends_with")
OPERATORS = ANY + ORDER + PARTS
OPERATORS_OF = {TEXT: ANY + PARTS, BODY: ANY + PARTS, NUMBER: ANY + ORDER, TIME: ANY + ORDER,
                BOOLEAN: ANY, ID_LIST: ANY, COMPANY_LIST: ANY, PHONE: ANY}


@dataclass(frozen=True)
class Field:
    """One field a query can name.

    name: as a query writes it. path: the keys that lead to the value in a record; a list on the way is walked
    whole. kind: one of the kinds above. dotted: the spelling with dots, taken as well. prefix: the start that an
    id has in an answer of search, taken off a value.
    """

    name: str
    path: tuple[str, ...]
    kind: str
    dotted: str
    prefix: str = ""


def _table(*rows: tuple) -> dict[str, Field]:
    """Fields by name. A row: the dotted name, the kind, the path when it is not the name itself, the prefix."""
    out = {}
    for dotted, kind, *rest in rows:
        path = rest[0] if rest else dotted
        name = dotted.replace(".", "_")
        out[name] = Field(name, tuple(path.split(".")), kind, dotted, rest[1] if len(rest) > 1 else "")
    return out


CONVERSATION_FIELDS: dict[str, Field] = _table(
    ("id", NUMBER, "id", "conversation_"),
    ("type", TEXT),
    ("created_at", TIME),
    ("updated_at", TIME),
    ("source.type", TEXT),
    ("source.id", NUMBER),
    ("source.delivered_as", TEXT),
    ("source.subject", TEXT),
    ("source.body", BODY),
    ("source.author.id", TEXT, "source.author.id", "contact_"),
    ("source.author.type", TEXT),
    ("source.author.name", TEXT),
    ("source.author.email", TEXT),
    ("source.url", TEXT),
    ("contact_ids", ID_LIST, "contacts.contacts.id", "contact_"),
    ("teammate_ids", ID_LIST, "teammates.admins.id"),
    ("admin_assignee_id", NUMBER),
    ("team_assignee_id", NUMBER),
    ("channel_initiated", TEXT, "channel.initial"),
    ("open", BOOLEAN),
    ("read", BOOLEAN),
    ("state", TEXT),
    ("waiting_since", TIME),
    ("snoozed_until", TIME),
    ("tag_ids", ID_LIST, "tags.tags.id"),
    ("priority", TEXT),
    ("statistics.time_to_assignment", NUMBER),
    ("statistics.time_to_admin_reply", NUMBER),
    ("statistics.time_to_first_close", NUMBER),
    ("statistics.time_to_last_close", NUMBER),
    ("statistics.median_time_to_reply", NUMBER),
    ("statistics.first_contact_reply_at", TIME),
    ("statistics.first_assignment_at", TIME),
    ("statistics.first_admin_reply_at", TIME),
    ("statistics.first_close_at", TIME),
    ("statistics.last_assignment_at", TIME),
    ("statistics.last_assignment_admin_reply_at", TIME),
    ("statistics.last_contact_reply_at", TIME),
    ("statistics.last_admin_reply_at", TIME),
    ("statistics.last_close_at", TIME),
    ("statistics.last_closed_by_id", NUMBER),
    ("statistics.count_reopens", NUMBER),
    ("statistics.count_assignments", NUMBER),
    ("statistics.count_conversation_parts", NUMBER),
    # in the vendor's layout of a conversation, not in its table of search fields
    ("statistics.assigned_team_first_response_time", NUMBER),
    ("statistics.assigned_team_first_response_time_in_office_hours", NUMBER),
    ("statistics.handling_time", NUMBER),
    ("statistics.adjusted_handling_time", NUMBER),
    # the search names of a rating are not the names its layout has
    ("conversation_rating.requested_at", TIME),
    ("conversation_rating.replied_at", TIME, "conversation_rating.created_at"),
    ("conversation_rating.score", NUMBER, "conversation_rating.rating"),
    ("conversation_rating.remark", TEXT),
    ("conversation_rating.contact_id", TEXT, "conversation_rating.contact.id", "contact_"),
    ("conversation_rating.admin_id", TEXT, "conversation_rating.teammate.id"),
    ("ai_agent_participated", BOOLEAN),
    ("ai_agent.resolution_state", TEXT),
    ("ai_agent.last_answer_type", TEXT),
    ("ai_agent.rating", NUMBER),
    ("ai_agent.rating_remark", TEXT),
    ("ai_agent.source_type", TEXT),
    ("ai_agent.source_title", TEXT),
    # ours: the vendor's search has no field for the ticket on a conversation
    ("ticket.state", TEXT),
    # ours: the company's own key, as a contact has it
    ("custom_attributes.company_key", TEXT),
)
CONVERSATION_FIELDS["ticket_type"] = Field("ticket_type", ("ticket", "ticket_type"), TEXT, "ticket.ticket_type")

CONTACT_FIELDS: dict[str, Field] = _table(
    ("id", TEXT, "id", "contact_"),
    ("external_id", TEXT),
    ("role", TEXT),
    ("name", TEXT),
    ("email", TEXT),
    ("email_domain", TEXT),
    ("phone", PHONE, "custom_attributes.phone_ending"),
    ("company_id", COMPANY_LIST, "companies.data"),
    ("owner_id", NUMBER),
    ("avatar", TEXT),
    ("created_at", TIME),
    ("signed_up_at", TIME),
    ("updated_at", TIME),
    ("last_seen_at", TIME),
    ("last_contacted_at", TIME),
    ("last_replied_at", TIME),
    ("last_email_opened_at", TIME),
    ("last_email_clicked_at", TIME),
    ("language_override", TEXT),
    ("browser", TEXT),
    ("browser_version", TEXT),
    ("browser_language", TEXT),
    ("os", TEXT),
    ("location.country", TEXT),
    ("location.region", TEXT),
    ("location.city", TEXT),
    ("unsubscribed_from_emails", BOOLEAN),
    ("marked_email_as_spam", BOOLEAN),
    ("has_hard_bounced", BOOLEAN),
    ("phone_country", TEXT),
    ("slack_email", TEXT),
    ("fin_qualification_status", TEXT),
    ("whatsapp_number", TEXT),
    ("ios_last_seen_at", TIME),
    ("ios_app_version", TEXT),
    ("ios_device", TEXT),
    ("ios_os_version", TEXT),
    ("ios_app_name", TEXT),
    ("ios_sdk_version", TEXT),
    ("android_last_seen_at", TIME),
    ("android_app_version", TEXT),
    ("android_device", TEXT),
    ("android_os_version", TEXT),
    ("android_app_name", TEXT),
    ("android_sdk_version", TEXT),
    ("enabled_push_messaging", BOOLEAN),
    ("segment_id", ID_LIST, "segments.data.id"),
    ("tag_id", ID_LIST, "tags.data.id"),
    ("custom_attributes.company_key", TEXT),
    ("custom_attributes.role_at_customer", TEXT),
    ("custom_attributes.phone_ending", TEXT),
    ("custom_attributes.authorised_contact", BOOLEAN),
    ("custom_attributes.preferred_contact", BOOLEAN),
)

FIELDS = {"conversations": CONVERSATION_FIELDS, "contacts": CONTACT_FIELDS}
_SPELLINGS = {kind: {**{field.dotted: field for field in table.values()}, **table} for kind, table in FIELDS.items()}
CONTROLS = ("object_type", "q", "limit", "starting_after")  # the terms that are no fields; none takes an operator

LIMIT, MOST = 5, 150  # the page size when none is given, and the largest
SOURCE_WORDS = {"chat": "conversation"}  # the vendor's guide says chat; its records say conversation


# ------------------------------------------------------------------ values: what a query wrote, what a record holds
_NUMBER = re.compile(r"-?[0-9]{1,15}(?:\.[0-9]{1,6})?")
_SECONDS = re.compile(r"[0-9]{1,11}")
_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
_PHONE = re.compile(r"[0-9+()\-./\s]+")  # one run, so a long text is read once: no pattern that can go back
_DIGIT = re.compile(r"[0-9]")


def _number(text: str) -> int | float | None:
    """A number written as text, or None. A number without a fraction is a whole number however it is written."""
    if not _NUMBER.fullmatch(text):
        return None
    value = float(text) if "." in text else int(text)
    return int(value) if value == int(value) else value


def _folded(text: Any) -> str:
    return str(text).casefold()


def _plain(body: Any) -> str:
    """The words of a body without its markup, one space between them."""
    return " ".join(as_text(body).split())


def _start_of_day(text: str) -> int | None:
    """The Unix seconds at the start of the day (UTC) that a text begins with, or None when it begins with none."""
    found = _DATE.match(text)
    try:
        day = datetime.strptime(found.group(0), "%Y-%m-%d") if found else None
    except ValueError:
        return None
    return int(day.replace(tzinfo=timezone.utc).timestamp()) if day else None


def _wanted(field: Field, text: str, term: str) -> Any:
    """The value of a term, read by the kind of its field, in the one form that is compared. Or a refusal."""
    if field.prefix and text.startswith(field.prefix):
        text = text[len(field.prefix):]
    if field.kind == TEXT or field.kind == ID_LIST:
        return _folded(text)
    if field.kind == BODY:
        return _folded(" ".join(text.split()))
    if field.kind == COMPANY_LIST:
        return _folded(ids.company_key(text) or text)
    if field.kind == NUMBER:
        value = _number(text)
        if value is None:
            raise refuse("invalid_query", f"{term}: {field.name} takes a number, such as {field.name}:42.")
        return value
    if field.kind == TIME:
        if _SECONDS.fullmatch(text):
            return int(text)
        day = _start_of_day(text)
        if day is not None:
            raise refuse("invalid_query", f"{term}: {field.name} takes a time as Unix seconds, not as a date. The "
                                          f"start of {text[:10]} (UTC) is {day}.")
        raise refuse("invalid_query", f"{term}: {field.name} takes a time as Unix seconds, a whole number of at most "
                                      f"11 digits, such as {field.name}:gt:1700000000.")
    if field.kind == BOOLEAN:
        if text not in ("true", "false"):
            raise refuse("invalid_query", f"{term}: {field.name} takes true or false, in small letters.")
        return text == "true"
    if not is_phone(text):  # PHONE
        raise refuse("invalid_query", f"{term}: {field.name} takes a telephone number or its last digits.")
    return _digits(text)


def is_phone(text: str) -> bool:
    """Whether a text can be a telephone number or its last digits: digits, and the signs written between them."""
    return bool(_PHONE.fullmatch(text)) and bool(_DIGIT.search(text))


def _digits(text: Any) -> str:
    return re.sub(r"[^0-9]", "", str(text))


def phone_fits(ending: Any, given: Any) -> bool:
    """Whether a number, or the end of one, can be the number whose last digits are held. One must end the other."""
    held, asked = _digits(ending or ""), _digits(given)
    return bool(held and asked) and (held.endswith(asked) or asked.endswith(held))


def _reach(record: Any, path: tuple[str, ...]) -> Any:
    """What a record holds at the end of a path. None when a step is missing; a list on the way gives a list."""
    if isinstance(record, list):
        return [value for value in (_reach(entry, path) for entry in record) if value is not None]
    if not path:
        return record
    return _reach(record.get(path[0]), path[1:]) if isinstance(record, dict) else None


def _equal(kind: str, held: Any, wanted: Any) -> bool:
    """Whether a value a record holds is the one asked for. Nothing held is equal to nothing asked for."""
    if held is None:
        return False
    if kind == TEXT:
        return _folded(held) == wanted
    if kind == BODY:
        return _folded(_plain(held)) == wanted
    if kind in (NUMBER, TIME):
        return _held_number(held) == wanted
    if kind == BOOLEAN:
        return held is wanted
    if kind == ID_LIST:
        return any(_folded(one) == wanted for one in held)
    if kind == COMPANY_LIST:
        return any(wanted in (_folded(one.get("company_id")), _folded(ids.company_key(one.get("id"))))
                   for one in held if isinstance(one, dict))
    return phone_fits(held, wanted)


def _held_number(held: Any) -> int | float | None:
    """A number of a record. The product writes some ids as text, so digits in a text are a number too."""
    if isinstance(held, (int, float)) and not isinstance(held, bool):
        return held
    return _number(held) if isinstance(held, str) else None


_SIGN_OF = {"gt": ">", "lt": "<", "gte": ">=", "lte": "<="}


@dataclass(frozen=True)
class Term:
    """One term on a field, read: the value is in the form that is compared (text in one case, a number, a truth)."""

    field: Field
    operator: str
    value: Any

    def fits(self, record: dict) -> bool:
        held = _reach(record, self.field.path)
        if self.operator == "eq":
            return _equal(self.field.kind, held, self.value)
        if self.operator == "neq":  # nothing held is not equal to any value
            return not _equal(self.field.kind, held, self.value)
        if held is None:
            return False
        if self.operator in _SIGN_OF:
            return compare(_SIGN_OF[self.operator], _held_number(held), self.value)
        text = _folded(_plain(held) if self.field.kind == BODY else held)
        if self.operator == "contains":
            return self.value in text
        return text.startswith(self.value) if self.operator == "starts_with" else text.endswith(self.value)


# ------------------------------------------------------------------ a whole query
@dataclass(frozen=True)
class Search:
    """A query text, read. words holds every word of its q terms; terms holds the rest. All must fit."""

    object_type: str
    limit: int = LIMIT
    starting_after: str | None = None
    terms: tuple[Term, ...] = ()
    words: tuple[str, ...] = ()

    def fits(self, record: dict) -> bool:
        """Whether one record in the product's layout fits every term.

        A query with q looks into the parts of a conversation: give it records that have their parts.
        """
        if not all(term.fits(record) for term in self.terms):
            return False
        if not self.words:
            return True
        texts = [_folded(text) for text in _texts(self.object_type, record)]
        return all(any(word in text for text in texts) for word in self.words)

    def filters(self) -> list:
        """What the query asks for, as plain data, in one order however the terms were written.

        The page size and the cursor are not part of it. A term given twice counts once.
        """
        terms = {json.dumps([term.field.name, term.operator, term.value]) for term in self.terms}
        return [self.object_type, sorted(set(self.words)), [json.loads(term) for term in sorted(terms)]]


def _texts(object_type: str, record: dict) -> list[str]:
    """The texts that q is looked for in."""
    if object_type == "contacts":
        return [text for text in (record.get("name"), record.get("email")) if text]
    source = record.get("source") or {}
    parts = _reach(record, ("conversation_parts", "conversation_parts", "body")) or []
    return [text for text in (record.get("title"), source.get("subject")) if text] + [
        _plain(body) for body in (source.get("body"), *parts) if body]


def _split(text: str) -> list[tuple[str, list[tuple[str, bool]]]]:
    """The terms of a query: each as it was written, and its pieces between colons as (text, was it in quotes)."""
    terms, at, end = [], 0, len(text)
    while at < end:
        if text[at].isspace():
            at += 1
            continue
        start, pieces = at, []
        while True:
            if at < end and text[at] == '"':
                piece, at = [], at + 1
                while at < end and text[at] != '"':
                    if text.startswith('\\"', at):
                        at += 1
                    piece.append(text[at])
                    at += 1
                if at >= end:
                    raise refuse("invalid_query", f"{_shown(text[start:])}: the text ends inside double quotes. Close "
                                                  'them; a quote inside a value is written \\".')
                at += 1
                pieces.append(("".join(piece), True))
            else:
                begin = at
                while at < end and not text[at].isspace() and text[at] not in ':"':
                    at += 1
                pieces.append((text[begin:at], False))
            if at < end and text[at] == ":":
                at += 1
                continue
            if at < end and not text[at].isspace():
                while at < end and not text[at].isspace():
                    at += 1
                raise refuse("invalid_query", f"{_shown(text[start:at])}: double quotes go around a whole value, with "
                                              'nothing before or after them. A quote inside a value is written \\".')
            break
        terms.append((_shown(text[start:at]), pieces))
    return terms


def _shown(term: str) -> str:
    """A term as a refusal names it: cut when it is very long."""
    return term if len(term) <= 120 else term[:117] + "..."


def _read(term: str, pieces: list[tuple[str, bool]]) -> tuple[str, str | None, str, bool]:
    """(name, operator or None, value, was the value in quotes) of one term, or a refusal."""
    name, quoted = pieces[0]
    if quoted or not name:
        raise refuse("invalid_query", f"{term}: a term starts with the name of a field, without quotes: name:value.")
    if len(pieces) == 1:
        raise refuse("invalid_query", f'{term}: a term is name:value or name:operator:value. For free text write '
                                      f'q:"{_shown(name)}".')
    if len(pieces) > 3 or (len(pieces) == 3 and pieces[1][1]):
        raise refuse("invalid_query", f"{term}: a term is name:value or name:operator:value. Put a value that has a "
                                      f"colon in double quotes.")
    value, quoted = pieces[-1]
    if not value and not quoted:
        raise refuse("invalid_query", f'{term}: the value is missing. It follows the colon with no space between; an '
                                      f'empty value is written "".')
    if "." in value and not quoted:
        raise refuse("invalid_query", f'{term}: put a value that has a dot in double quotes: "{_shown(value)}".')
    return name, pieces[1][0] if len(pieces) == 3 else None, value, quoted


def parse(text: str) -> Search:
    """Read a whole query text. Whatever cannot be read is refused, with the term at fault in the message."""
    if not isinstance(text, str):
        raise refuse("invalid_query", "The query is a text, such as object_type:conversations state:open.")
    read = [(term, *_read(term, pieces)) for term, pieces in _split(text)]
    controls: dict[str, str] = {}
    words: list[str] = []
    for term, name, operator, value, _ in read:
        if name not in CONTROLS:
            continue
        if operator is not None:
            raise refuse("invalid_operator", f'{term}: {name} takes no operator. Write {name}:value, and put a value '
                                             f'that has a colon in double quotes.')
        if name == "q":
            found = _folded(value).split()
            if not found:
                raise refuse("invalid_query", f'{term}: q needs at least one word to look for.')
            words += found
        elif name in controls:
            raise refuse("invalid_query", f"{term}: {name} is given twice. Give it once.")
        else:
            controls[name] = value
            if name == "object_type" and value not in FIELDS:
                raise refuse("invalid_query", f"{term}: object_type is conversations or contacts.")
            if name == "limit" and not (re.fullmatch(r"[0-9]{1,9}", value) and 1 <= int(value) <= MOST):
                raise refuse("parameter_invalid", f"{term}: limit is a whole number from 1 to {MOST}.")
    if "object_type" not in controls:
        raise refuse("invalid_query", "The query does not say what to look for. Add object_type:conversations or "
                                      "object_type:contacts.")
    object_type = controls["object_type"]
    terms = tuple(_term(object_type, *one) for one in read if one[1] not in CONTROLS)
    return Search(object_type, int(controls.get("limit", LIMIT)), controls.get("starting_after"), terms, tuple(words))


def _term(object_type: str, term: str, name: str, operator: str | None, value: str, quoted: bool) -> Term:
    """One term on a field, checked against the table of its object type."""
    field = _SPELLINGS[object_type].get(name)
    if field is None:
        raise refuse("invalid_field", f"{term}: {_shown(name)} is not a field of {object_type}. The fields are: "
                                      f"{', '.join(FIELDS[object_type])}.")
    allowed = OPERATORS_OF[field.kind]
    if operator is None:
        if value in allowed and not quoted:  # an operator without a value, or a word that looks like one
            raise refuse("invalid_query", f'{term}: {value} is an operator here and the value is missing. Write '
                                          f'{_shown(name)}:{value}:<value>, or {_shown(name)}:"{value}" to look for the '
                                          f'word itself.')
        operator = "eq"
    elif operator not in allowed:
        what = "does not go with" if operator in OPERATORS else "is not an operator of"
        raise refuse("invalid_operator", f"{term}: {_shown(operator) or 'an empty operator'} {what} {_shown(name)}, "
                                         f"which takes "
                                         f"{', '.join(allowed)}. Put a value that has a colon in double quotes.")
    wanted = _wanted(field, value, term)
    if field.name == "source_type" and operator in ANY:
        wanted = SOURCE_WORDS.get(wanted, wanted)
    return Term(field, operator, wanted)


# ------------------------------------------------------------------ the timing filters of search_conversations
_SIGNS = {"<=": lambda held, wanted: held <= wanted, ">=": lambda held, wanted: held >= wanted,
          "!=": lambda held, wanted: held != wanted, "<": lambda held, wanted: held < wanted,
          ">": lambda held, wanted: held > wanted, "=": lambda held, wanted: held == wanted}
_SIGNED = re.compile(r"\s*(<=|>=|!=|<|>|=)\s*(\S+)\s*")


def statistic(value: Any, name: str = "A statistics filter") -> tuple[str, int | float]:
    """(operator, number) of a timing filter: 3600, "<=3600" or {"operator": "<=", "value": 3600}. Or a refusal.

    name is the argument, for the refusal.
    """
    if _is_number(value):
        return "=", value
    if isinstance(value, str):
        found = _SIGNED.fullmatch(value)
        number = _number(found.group(2)) if found else None
        if number is not None:
            return found.group(1), number
    if isinstance(value, dict) and set(value) == {"operator", "value"}:
        sign = value["operator"]
        if isinstance(sign, str) and sign in _SIGNS and _is_number(value["value"]):
            return sign, value["value"]
    raise refuse("parameter_invalid",
                 f"{name} cannot be read from {_shown(json.dumps(value, ensure_ascii=False, default=str))}. It takes a "
                 'number of seconds (3600), a text that starts with one of <, >, =, !=, <=, >= and goes on with a '
                 'number ("<=3600"), or an object {"operator": "<=", "value": 3600}.')


def _is_number(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) or isinstance(value, float) and math.isfinite(value)


def compare(operator: str, held: int | float | None, wanted: int | float) -> bool:
    """Whether a held number fits <, >, =, !=, <= or >= with the one asked for. Nothing held fits none of them."""
    if operator not in _SIGNS:
        raise ValueError(f"{operator!r} is not one of {', '.join(_SIGNS)}.")
    return held is not None and _SIGNS[operator](held, wanted)


# ------------------------------------------------------------------ pages
_CURSOR = re.compile(r"([0-9a-f]{8})([1-9][0-9]{0,8})")


def _cursor(place: int, filters: Any) -> str:
    """The cursor of the record at a place (from 0): a check number of the filters and the place, then the place."""
    told = json.dumps([place, filters], sort_keys=True, default=str)
    return f"{zlib.crc32(told.encode('utf-8')):08x}{place}"


def _page_size(per_page: Any, least: int, most: int, default: int) -> int:
    if per_page is None:
        return default
    if not isinstance(per_page, int) or isinstance(per_page, bool) or not least <= per_page <= most:
        raise refuse("invalid_per_page", f"per_page is a whole number from {least} to {most}, not {per_page!r}.")
    return per_page


def by_cursor(records: list, per_page: int | None, starting_after: str | None,
              filters: Any) -> tuple[list, dict | None, str | None]:
    """(the records of the page, what the answer has under pages or None, the cursor of the next page or None).

    records is every record that fits, in order. filters is any plain data that names the search. Two tools that
    could be asked with the same filters should each put their own name into it, or they take each other's cursors.
    """
    size = _page_size(per_page, 1, MOST, LIMIT)
    start = 0
    if starting_after is not None:
        found = _CURSOR.fullmatch(starting_after) if isinstance(starting_after, str) else None
        start = int(found.group(2)) if found else 0
        if not found or starting_after != _cursor(start, filters) or start >= len(records):
            raise refuse("client_error", f"starting_after: {_shown(str(starting_after))!r} is not a "
                                         "cursor of this search. Ask again with the same filters and without "
                                         "starting_after, then use the cursor that answer gives.")
    before = math.ceil(start / size)  # the pages already given; a cursor may come from a page of another size
    after = start + size
    total = before + math.ceil((len(records) - start) / size)
    if total <= 1:
        return records[start:after], None, None
    pages: dict[str, Any] = {"type": "pages", "page": before + 1, "per_page": size, "total_pages": total}
    cursor = _cursor(after, filters) if after < len(records) else None
    if cursor:
        pages["next"] = {"page": before + 2, "starting_after": cursor}
    return records[start:after], pages, cursor


def by_number(records: list, page: int | None, per_page: int | None, least: int, most: int,
              default: int) -> tuple[list, dict]:
    """(the records of the page, what the answer has under pages). A page after the last one is empty."""
    size = _page_size(per_page, least, most, default)
    if page is None:
        page = 1
    if not isinstance(page, int) or isinstance(page, bool) or page < 1:
        raise refuse("parameter_invalid", f"page is a whole number from 1, not {page!r}.")
    start = (page - 1) * size
    return records[start:start + size], {"type": "pages", "page": page, "per_page": size,
                                         "total_pages": math.ceil(len(records) / size)}
