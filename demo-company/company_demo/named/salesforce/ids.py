"""Salesforce-style ids for the company's records, both ways.

The product gives every record an id of 15 characters, and a second form of 18 characters: the same 15 and three
more that make the id safe where upper and lower case are not kept apart. The first three characters are the
object's key prefix.

Here the 15 characters are the key prefix and twelve digits made from the company's own key, so that an id can
be turned back into the record it names without a table: ACC-1201 is 001000000001201, and 001000000001201AAA
with its suffix. A key with two numbers (PBL-1701-1, or the first line of OPP-1531 written OPP-1531-1) keeps
both: the second number takes the last three digits. An object whose records come from more than one record set
of the company (events from ACT- and from CAL- keys) keeps them apart with the first of the twelve digits.
"""

from __future__ import annotations

import re

_ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ012345"
_ID = re.compile(r"^[0-9A-Za-z]{15}([0-9A-Za-z]{3})?$")
_KEY = re.compile(r"^([A-Z][A-Z0-9]*)-(\d+)(?:-(\d+))?$")
SLOTS = 1000  # the second number of a key with two numbers is from 1 to 999
VARIANTS = 10  # an object takes keys of at most ten kinds; the first of the twelve digits says which

# object name -> (key prefix, [(the letters the company's keys start with, how many numbers a key has), ...])
_OBJECTS: dict[str, tuple[str, list]] = {}
_BY_PREFIX: dict[str, str] = {}
PREFIXES: dict[str, str] = {}  # object name -> key prefix


def register(object_name: str, key_prefix: str, company_prefix: str, numbers: int = 1) -> None:
    """Say which key prefix an object has and what the company's keys of its records look like.

    register("Account", "001", "ACC")                 keys like ACC-1201
    register("OpportunityLineItem", "00k", "OPP", 2)  keys like OPP-1531-1: the first line of OPP-1531
    register("Event", "00U", "ACT") and then register("Event", "00U", "CAL"): an object fed by two record sets
    Two objects may share the company's letters (a line of an opportunity and the opportunity itself). Two
    objects never share a key prefix. Saying the same thing twice changes nothing.
    """
    if not re.fullmatch(r"[0-9A-Za-z]{3}", key_prefix):
        raise ValueError(f"{key_prefix!r} is not a key prefix: three letters or digits.")
    if not re.fullmatch(r"[A-Z][A-Z0-9]*", company_prefix) or numbers not in (1, 2):
        raise ValueError(f"The keys of {object_name} are not described well: {company_prefix!r}, {numbers!r}.")
    taken = _BY_PREFIX.get(key_prefix)
    if taken is not None and taken != object_name:
        raise ValueError(f"{object_name} and {taken} cannot share the key prefix {key_prefix}.")
    known = _OBJECTS.get(object_name)
    if known is not None and known[0] != key_prefix:
        raise ValueError(f"{object_name} already has the key prefix {known[0]}.")
    kinds = known[1] if known is not None else []
    for letters, count in kinds:
        if letters == company_prefix:
            if count != numbers:
                raise ValueError(f"The keys of {object_name} that start with {company_prefix}- are already described.")
            return
    if len(kinds) == VARIANTS:
        raise ValueError(f"{object_name} cannot take keys of more than {VARIANTS} kinds.")
    kinds.append((company_prefix, numbers))
    _OBJECTS[object_name] = (key_prefix, kinds)
    _BY_PREFIX[key_prefix] = object_name
    PREFIXES[object_name] = key_prefix


def suffix(fifteen: str) -> str:
    """The three characters the product adds to an id of 15 characters."""
    out = []
    for start in (0, 5, 10):
        number = 0
        for i, ch in enumerate(fifteen[start:start + 5]):
            if "A" <= ch <= "Z":
                number |= 1 << i
        out.append(_ALPHABET[number])
    return "".join(out)


def to_sf(object_name: str, key: str) -> str:
    """The id of 18 characters of one record of the company: to_sf("Account", "ACC-1201")."""
    if object_name not in _OBJECTS:
        raise ValueError(f"{object_name} is not an object of this org.")
    key_prefix, kinds = _OBJECTS[object_name]
    found = _KEY.match(key) if isinstance(key, str) else None
    for variant, (letters, numbers) in enumerate(kinds):
        if found and found.group(1) == letters and (found.group(3) is not None) == (numbers == 2):
            break
    else:
        shapes = " or ".join(f"{letters}-<number>" + ("-<number>" if numbers == 2 else "") for letters, numbers in kinds)
        raise ValueError(f"{key!r} is not a key of {object_name}: its keys are written {shapes}.")
    digits = int(found.group(2))
    if numbers == 2:
        second = int(found.group(3))
        if not 1 <= second < SLOTS:
            raise ValueError(f"{key!r} is not a key of {object_name}: its second number is from 1 to {SLOTS - 1}.")
        digits = digits * SLOTS + second
    body = f"{variant}{digits:011d}"
    if len(body) != 12:
        raise ValueError(f"{key!r} is too long to be an id.")
    fifteen = key_prefix + body
    return fifteen + suffix(fifteen)


def from_sf(value: str) -> tuple[str, str]:
    """(object name, the company's key) of an id of 15 or 18 characters. ValueError when it is not one of ours."""
    if not isinstance(value, str) or not _ID.match(value):
        raise ValueError(f"{value!r} is not an id: an id has 15 or 18 letters and digits.")
    fifteen = value[:15]
    if len(value) == 18 and value[15:] != suffix(fifteen):
        raise ValueError(f"{value!r} is not an id: its last three characters do not fit the first fifteen.")
    object_name = _BY_PREFIX.get(fifteen[:3])
    body = fifteen[3:]
    if object_name is None or not body.isdigit():
        raise ValueError(f"{value!r} is not the id of a record of this org.")
    kinds = _OBJECTS[object_name][1]
    variant, number = int(body[0]), int(body[1:])
    if variant >= len(kinds):
        raise ValueError(f"{value!r} is not the id of a record of this org.")
    letters, numbers = kinds[variant]
    if numbers == 1:
        return object_name, f"{letters}-{number}"
    first, second = divmod(number, SLOTS)
    if second < 1:
        raise ValueError(f"{value!r} is not the id of a record of this org.")
    return object_name, f"{letters}-{first}-{second}"


def is_id(value) -> bool:
    """True when the value has the form of an id (15 or 18 letters and digits, with a fitting suffix)."""
    if not isinstance(value, str) or not _ID.match(value):
        return False
    return len(value) == 15 or value[15:] == suffix(value[:15])


def full(value: str) -> str:
    """The form of 18 characters of an id given in either form. ValueError when it is not an id."""
    if not is_id(value):
        raise ValueError(f"{value!r} is not an id.")
    return value[:15] + suffix(value[:15])


def same(a, b) -> bool:
    """True when two ids, each of 15 or 18 characters, name the same record. The first 15 decide, case and all."""
    return is_id(a) and is_id(b) and a[:15] == b[:15]


def object_of(value) -> str | None:
    """The object an id belongs to by its key prefix, or None."""
    return _BY_PREFIX.get(value[:3]) if is_id(value) else None
