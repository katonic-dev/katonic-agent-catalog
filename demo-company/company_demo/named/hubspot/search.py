"""The search of the HubSpot door: filters, the free text, the sort and the pages.

This file knows nothing of the company and nothing of the account. It works on records handed to it as plain dicts
and on a table that says what kind of value each property holds. It gives plain dicts back.

The operators, what each needs, the limits, the default order and how case is read follow the vendor's public
search API. Where the vendor's pages do not say, the choice is ours, and the text beside the code says so.

run() checks the whole search first and looks at the records afterwards, so whether a search is refused never
depends on which records there are.
"""

from __future__ import annotations

import difflib
import math
import re
from datetime import date
from decimal import Decimal
from typing import Any, Callable, Iterable

from ..salesforce.shared import shown
from .shared import as_sent

MOST_GROUPS = 5           # filter groups in one search
MOST_IN_GROUP = 6         # filters in one group
MOST_FILTERS = 18         # filters in one search
MOST_SORTS = 1            # sort rules in one search
MOST_RESULTS = 10_000     # records one search can be paged through
MOST_QUERY = 3_000        # characters of the free text
DEFAULT_LIMIT = 10
MOST_LIMIT = 100

ASSOCIATIONS = "associations."   # the start of a filter name that asks for associated records
RECORD_ID = "hs_object_id"

# Bodies the product says a filter cannot use. hs_body_preview is one of them for emails only: hs_email_html is a
# property of emails and of nothing else, so it tells an email from the rest.
_NOT_FILTERED = ("hs_body_preview_html", "hs_email_html")
_NOT_FILTERED_EMAILS = "hs_body_preview"

_NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]{1,6})?")
_MILLIS = re.compile(r"-?[0-9]{1,16}")
_ISO = re.compile(r"([0-9]{4})-([0-9]{2})-([0-9]{2})"
                  r"(?:[Tt ]([0-9]{2}):([0-9]{2})(?::([0-9]{2})(?:\.([0-9]{1,9}))?)?"
                  r"(?:([Zz])|([+-])([0-9]{2}):?([0-9]{2}))?)?")
_EPOCH = date(1970, 1, 1).toordinal()

Record = dict
Test = Callable[[Record], bool]
Associated = Callable[[str, str], "Iterable[str] | None"]


class Problem(Exception):
    """A search the API would not take. message: one or two sentences of ours, for the caller."""

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


# ------------------------------------------------------------------ reading a value
# Every value is text. To compare two of them, both are read by the kind of the property. None: not readable.

def _as_number(text: str) -> Decimal | None:
    text = text.strip()
    return Decimal(text) if _NUMBER.fullmatch(text) else None


def _as_time(text: str) -> int | None:
    """Nanoseconds since 1970 of milliseconds in digits, an ISO day (its first second) or an ISO time.

    A time without an offset is UTC, the time zone of the account.
    """
    text = text.strip()
    if _MILLIS.fullmatch(text):
        return int(text) * 1_000_000
    found = _ISO.fullmatch(text)
    if not found:
        return None
    year, month, day, hour, minute, second = (int(part or 0) for part in found.group(1, 2, 3, 4, 5, 6))
    off_hour, off_minute = int(found[10] or 0), int(found[11] or 0)
    try:
        days = date(year, month, day).toordinal() - _EPOCH
    except ValueError:
        return None
    if hour > 23 or minute > 59 or second > 59 or off_hour > 23 or off_minute > 59:
        return None
    offset = (off_hour * 60 + off_minute) * (-1 if found[9] == "-" else 1)
    seconds = days * 86_400 + (hour * 60 + minute - offset) * 60 + second
    return seconds * 1_000_000_000 + int((found[7] or "").ljust(9, "0"))


def _as_bool(text: str) -> bool | None:
    return {"true": True, "false": False}.get(text.strip().lower())


_READERS: dict[str, Callable[[str], Any]] = {
    "string": str.casefold,             # text: letter case does not matter
    "enumeration": lambda text: text,   # the internal value of an option: letter case matters
    "number": _as_number,
    "date": _as_time,
    "datetime": _as_time,
    "bool": _as_bool,
}
_WANTED = {
    "number": "a number, such as 1500 or 0.5",
    "date": "a time: milliseconds since 1970 in digits, or an ISO date or time such as 2026-11-30",
    "datetime": "a time: milliseconds since 1970 in digits, or an ISO date or time such as 2026-11-30T09:00:00Z",
    "bool": "true or false",
}


def _kind(name: str, kinds: dict[str, str]) -> str:
    """The kind a property is compared as. A record id is digits, so it is compared as the number it is."""
    return "number" if name == RECORD_ID else kinds[name]


def _value(record: Record, name: str) -> str | None:
    """The text a record holds in a property. An empty text is no value, as the product clears a value with one."""
    return record["properties"].get(name) or None


def _sent(value: Any) -> str | None:
    """A value of a filter as text; None when it is missing or empty.

    The product asks for text. A number or a yes-or-no sent as such is taken as its plain text.
    """
    if value is None or value == "":
        return None
    if isinstance(value, str):
        return value
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float) and math.isfinite(value):
        text = format(Decimal(repr(value)), "f")
        return text.rstrip("0").rstrip(".") if "." in text else text
    raise Problem(f"A filter value must be text, and {as_sent(value)} is not.")


# ------------------------------------------------------------------ one filter

# Each takes what the filter asks for first and the value of the record second.
_COMPARE: dict[str, Callable[[Any, Any], bool]] = {
    "EQ": lambda wanted, value: value == wanted,
    "LT": lambda wanted, value: value < wanted,
    "LTE": lambda wanted, value: value <= wanted,
    "GT": lambda wanted, value: value > wanted,
    "GTE": lambda wanted, value: value >= wanted,
    "BETWEEN": lambda wanted, value: wanted[0] <= value <= wanted[1],
    "IN": lambda wanted, value: value in wanted,
}
_OPPOSITE = {"NEQ": "EQ", "NOT_IN": "IN", "NOT_HAS_PROPERTY": "HAS_PROPERTY", "NOT_CONTAINS_TOKEN": "CONTAINS_TOKEN"}
_OF_ASSOCIATIONS = ("EQ", "NEQ", "IN", "NOT_IN", "HAS_PROPERTY", "NOT_HAS_PROPERTY")
OPERATORS = ("EQ", "NEQ", "LT", "LTE", "GT", "GTE", "BETWEEN", "IN", "NOT_IN", "HAS_PROPERTY", "NOT_HAS_PROPERTY",
             "CONTAINS_TOKEN", "NOT_CONTAINS_TOKEN")


def _needed(one: dict, field: str, name: str, operator: str) -> str:
    """The value a filter must carry in value or highValue, as text."""
    text = _sent(one.get(field))
    if text is None:
        advice = (" To find records without a value, use NOT_HAS_PROPERTY." if operator == "EQ" else
                  " To find records with a value, use HAS_PROPERTY." if operator == "NEQ" else "")
        raise Problem(f"The filter on {shown(name)} uses {operator}, which needs {field}, and {field} is missing "
                      f"or empty.{advice}")
    return text


def _needed_list(one: dict, name: str, operator: str) -> list[str]:
    values = one.get("values")
    texts = [_sent(value) for value in values] if isinstance(values, list) else []
    if not texts or None in texts:
        raise Problem(f"The filter on {shown(name)} uses {operator}, which needs values: a list of at least one "
                      "value, none of them empty.")
    return texts


def _read(text: str, name: str, kind: str) -> Any:
    """A filter value read by the kind of its property, or a refusal that says what the property needs."""
    value = _READERS[kind](text)
    if value is None:
        raise Problem(f"The property {shown(name)} is compared with {_WANTED[kind]}. The filter has {shown(text)}.")
    return value


def fits_token(text: str, wanted: str) -> bool:
    """Whether wanted is the whole of text or one of its words; * in wanted stands for any run of characters.

    A word is what stands between white space, with or without the punctuation around it. Case is as given.
    """
    if _wild(text, wanted):
        return True
    for word in text.split():
        start, end = 0, len(word)
        while start < end and not word[start].isalnum():
            start += 1
        while end > start and not word[end - 1].isalnum():
            end -= 1
        if _wild(word, wanted) or (start < end and _wild(word[start:end], wanted)):
            return True
    return False


def _wild(text: str, wanted: str) -> bool:
    """Whether text is wanted, with * for any run of characters. In one pass, however many * there are."""
    first, *rest = wanted.split("*")
    if not rest:
        return text == wanted
    last = rest.pop()
    if len(text) < len(first) + len(last) or not text.startswith(first) or not text.endswith(last):
        return False
    at, end = len(first), len(text) - len(last)
    for piece in rest:
        found = text.find(piece, at, end)
        if found < 0:
            return False
        at = found + len(piece)
    return True


def _property_test(one: dict, name: str, operator: str, kinds: dict[str, str]) -> Test:
    """The test of a filter on a property. A record without a value meets no positive operator.

    Ours: a negative operator is the plain opposite of its positive one, so a record without a value matches it.
    """
    if operator in _OPPOSITE:
        positive = _positive_test(one, name, operator, _OPPOSITE[operator], kinds)
        return lambda record: not positive(record)
    return _positive_test(one, name, operator, operator, kinds)


def _positive_test(one: dict, name: str, operator: str, positive: str, kinds: dict[str, str]) -> Test:
    """The test of the positive operator. operator is the one the caller sent, for the refusals."""
    if positive == "HAS_PROPERTY":
        return lambda record: _value(record, name) is not None
    kind = _kind(name, kinds)

    if positive == "CONTAINS_TOKEN":
        # on the text of the value, whatever its kind
        fold = str if kind == "enumeration" else str.casefold
        token = fold(_needed(one, "value", name, operator))

        def by_token(record: Record) -> bool:
            text = _value(record, name)
            return text is not None and fits_token(fold(text), token)
        return by_token

    if positive == "IN" and kind == "string":
        # The product wants these values in lower case. A value with a capital letter in it finds nothing.
        texts = frozenset(_needed_list(one, name, operator))

        def by_text(record: Record) -> bool:
            text = _value(record, name)
            return text is not None and text.lower() in texts
        return by_text

    if positive == "IN":
        wanted = [_read(text, name, kind) for text in _needed_list(one, name, operator)]
    elif positive == "BETWEEN":
        low, high = _needed(one, "value", name, operator), _needed(one, "highValue", name, operator)
        wanted = (_read(low, name, kind), _read(high, name, kind))
    else:
        wanted = _read(_needed(one, "value", name, operator), name, kind)
    compare, read = _COMPARE[positive], _READERS[kind]

    def by_value(record: Record) -> bool:
        text = _value(record, name)
        value = None if text is None else read(text)
        return value is not None and compare(wanted, value)
    return by_value


def _association_test(one: dict, name: str, operator: str, records: list[Record], associated: Associated) -> Test:
    """The test of a filter on associations.<type>: the value is the id of a record of that type.

    A pair of types that holds no association matches nothing, with a negative operator too.
    """
    type_name = name[len(ASSOCIATIONS):]
    if not type_name:
        raise Problem("The filter name associations. lacks an object type, as in associations.contact.")
    if operator not in _OF_ASSOCIATIONS:
        raise Problem(f"The filter on {shown(name)} compares ids of records, so {operator} does not work on it. "
                      f"It takes {', '.join(_OF_ASSOCIATIONS)}.")
    positive = _OPPOSITE.get(operator, operator)
    wanted: set[str] | None = None
    if positive == "EQ":
        wanted = {_needed(one, "value", name, operator).strip()}
    elif positive == "IN":
        wanted = {text.strip() for text in _needed_list(one, name, operator)}
    matching = set()
    for record in records:
        ids = associated(record["id"], type_name)
        if ids is None:
            continue
        held = {str(one_id) for one_id in ids}
        if bool(held if wanted is None else held & wanted) == (positive == operator):
            matching.add(record["id"])
    return lambda record: record["id"] in matching


def _check_name(name: str, kinds: dict[str, str], where: str) -> None:
    """Refuse a property the type does not have, and name the ones that are close in spelling."""
    if name in kinds:
        return
    close = difflib.get_close_matches(name[:100].lower(), kinds, n=3)
    hint = f" Close to it: {', '.join(close)}." if close else ""
    raise Problem(f"The {where} names {shown(name) or 'an empty text'}, which is not a property of this object "
                  f"type.{hint}")


def _filter_test(one: dict, records: list[Record], kinds: dict[str, str], associated: Associated) -> Test:
    name, operator = one["propertyName"], one["operator"]
    if operator not in OPERATORS:
        raise Problem(f"{shown(operator)} is not an operator. The operators are {', '.join(OPERATORS)}.")
    if name.startswith(ASSOCIATIONS):
        return _association_test(one, name, operator, records, associated)
    _check_name(name, kinds, "filter")
    if name in _NOT_FILTERED or (name == _NOT_FILTERED_EMAILS and "hs_email_html" in kinds):
        raise Problem(f"The property {name} cannot be used in a filter.")
    return _property_test(one, name, operator, kinds)


# ------------------------------------------------------------------ the whole search

def association_types(body: dict) -> list[str]:
    """The object types the filters name as associations.<type>, each once, for a caller that wants to check them."""
    names = [one["propertyName"] for group in body.get("filterGroups") or [] for one in group["filters"]]
    return list(dict.fromkeys(name[len(ASSOCIATIONS):] for name in names if name.startswith(ASSOCIATIONS)))


def _groups(body: dict) -> list[list[dict]]:
    """The filters of each group, within the limits of the product."""
    groups = [group["filters"] for group in body.get("filterGroups") or []]
    if len(groups) > MOST_GROUPS:
        raise Problem(f"A search takes at most {MOST_GROUPS} filter groups, and this one has {len(groups)}.")
    for place, filters in enumerate(groups, 1):
        if len(filters) > MOST_IN_GROUP:
            raise Problem(f"A filter group takes at most {MOST_IN_GROUP} filters, and group {place} has "
                          f"{len(filters)}.")
    total = sum(len(filters) for filters in groups)
    if total > MOST_FILTERS:
        raise Problem(f"A search takes at most {MOST_FILTERS} filters in all its groups, and this one has {total}.")
    return groups


def _start(after: Any) -> int:
    """The place of the first record of the page: after is the count of records already given."""
    if after is None:
        return 0
    text = str(after)
    if not re.fullmatch(r"[0-9]+", text):
        raise Problem(f"after must be the paging.next.after of the page before, a whole number of 0 or more in "
                      f"digits. It is {shown(text) or 'empty'}.")
    text = text.lstrip("0") or "0"
    if len(text) > len(str(MOST_RESULTS)) or int(text) >= MOST_RESULTS:
        raise Problem(f"A search can be paged through its first {MOST_RESULTS:,} records, so after must be below "
                      f"{MOST_RESULTS}. Narrow the filters to reach the others.")
    return int(text)


def _limit(limit: Any) -> int:
    if limit is None:
        return DEFAULT_LIMIT
    if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= MOST_LIMIT:
        raise Problem(f"limit must be a whole number from 1 to {MOST_LIMIT}.")
    return limit


def _query(query: Any) -> str:
    """The free text as it is looked for: without the white space around it, without regard to case."""
    text = query or ""
    if len(text) > MOST_QUERY:
        raise Problem(f"query takes at most {MOST_QUERY:,} characters, and this one has {len(text):,}.")
    return text.strip().casefold()


def _oldest_first(record: Record) -> tuple[int, int]:
    """The order without a sort: the oldest first, then the smaller id."""
    return _as_time(record["createdAt"]) or 0, int(record["id"])


def _sorted(records: list[Record], sorts: list[dict], kinds: dict[str, str]) -> list[Record]:
    """The records in the order asked for. Equal ones keep the order they have; those without a value come last."""
    if len(sorts) > MOST_SORTS:
        raise Problem(f"A search takes one sort, and this one has {len(sorts)}.")
    if not sorts:
        return records
    name = sorts[0]["propertyName"]
    _check_name(name, kinds, "sort")
    read = _READERS[_kind(name, kinds)]
    with_value, without = [], []
    for record in records:
        text = _value(record, name)
        value = None if text is None else read(text)
        if value is None:
            without.append(record)
        else:
            with_value.append((value, record))
    # sorted() keeps equal records in their order in both directions
    with_value.sort(key=lambda pair: pair[0], reverse=sorts[0].get("direction") == "DESCENDING")
    return [record for _, record in with_value] + without


def run(records: list[Record], kinds: dict[str, str], searchable: Iterable[str], associated: Associated,
        body: dict) -> dict:
    """The page of a search: {"results": [records, in order], "after": the cursor of the next page or None}.

    records: every record of one object type, each {"id", "properties": {name: text or None}, "createdAt",
    "updatedAt"}. kinds: property name to string, number, date, datetime, bool or enumeration. searchable: the
    properties the free text looks into. associated(record id, type name): the ids a record is associated with, or
    None when the two types hold no association. body: the arguments of the tool without objectType, already
    checked against the tool's schema.

    A record is found when it fits the free text and at least one filter group. It fits a group when it fits every
    filter of it. Without a free text or without groups that part holds for every record. The records are given as
    they are: cutting them down to the properties asked for is left to the caller.
    """
    groups = _groups(body)
    tests = [[_filter_test(one, records, kinds, associated) for one in filters] for filters in groups]
    query = _query(body.get("query"))
    start, limit = _start(body.get("after")), _limit(body.get("limit"))
    looked_into = list(searchable)

    def found(record: Record) -> bool:
        if query and not any(query in (_value(record, name) or "").casefold() for name in looked_into):
            return False
        return not tests or any(all(test(record) for test in group) for group in tests)

    ordered = _sorted(sorted(filter(found, records), key=_oldest_first), body.get("sorts") or [], kinds)
    end = min(start + limit, MOST_RESULTS)
    return {"results": ordered[start:end], "after": str(end) if end < len(ordered) else None}
