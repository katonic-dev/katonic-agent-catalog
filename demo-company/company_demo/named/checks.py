"""The one checker of a named door: whether what a caller sent fits what the spec records.

The tools of the MCP face and the routes of the API face use the same functions with two words of their own: a tool
says "Argument" and "This tool", a route says "Parameter", "Header" or "Field" and "This route".
"""

from __future__ import annotations

import math
import re
from functools import lru_cache
from typing import Any

from .texts import as_text


class DoorError(Exception):
    """A refusal by a tool, in the product's own error shape.

    payload is what the tool answers with (the product's error layout; a text is shown as it is). reason is one
    plain sentence for the list of calls.
    """

    def __init__(self, payload: Any, reason: str):
        super().__init__(reason)
        self.payload, self.reason = payload, reason


NOTHING = object()  # the value of a fault about a thing that was not sent: null is a value


class Misfit(str):
    """The sentence that refuses a value. It knows its kind (a case of api.errors), the name of what does not fit, and
    the value that was sent there, NOTHING where the thing itself lacks."""

    kind: str
    name: str
    value: Any

    def __new__(cls, text: str, kind: str = "bad_value", where: str = "", value: Any = NOTHING):
        made = super().__new__(cls, text)
        made.kind, made.name = kind, where.split(" ", 1)[-1]  # "Field ticket.subject" names ticket.subject
        made.value = value
        return made


_TYPES = {
    "string": lambda v: isinstance(v, str),
    "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
    "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
    "boolean": lambda v: isinstance(v, bool),
    "object": lambda v: isinstance(v, dict),
    "array": lambda v: isinstance(v, list),
    "null": lambda v: v is None,
}
ARTICLE = {"string": "a string", "integer": "a whole number", "number": "a number", "boolean": "true or false",
           "object": "an object", "array": "a list", "null": "null"}


def properties(schema: Any) -> dict:
    """The named properties of an object schema, {} where it has none."""
    found = schema.get("properties") if isinstance(schema, dict) else None
    return found if isinstance(found, dict) else {}


def kinds_of(schema: Any) -> list:
    """The types a schema allows, those of its branches included. [] where it names none."""
    if not isinstance(schema, dict):
        return []
    kinds = schema.get("type")
    if kinds is not None:
        return list(kinds) if isinstance(kinds, list) else [kinds]
    return [kind for word in ("anyOf", "oneOf") for branch in schema.get(word) or [] for kind in kinds_of(branch)]


def matches(pattern: str, text: str) -> bool:
    """Whether a text fits a recorded pattern. $ is the very end, as in JSON Schema, and not the end before a line feed."""
    if pattern.endswith("$") and not pattern.endswith("\\$"):
        pattern = pattern[:-1] + r"\Z"
    return re.search(pattern, text) is not None


def fits(value: Any, schema: Any, where: str) -> Misfit | None:
    """None when the value fits the schema, else one sentence that names what does not. A small part of JSON Schema."""
    if not isinstance(schema, dict):
        return None
    for word in ("anyOf", "oneOf"):
        branches = schema.get(word)
        if isinstance(branches, list) and branches:
            found = [fits(value, branch, where) for branch in branches]
            if all(found):
                return found[0]

    def no(text: str) -> Misfit:
        return Misfit(f"{where} {text}", where=where, value=value)

    kinds = schema.get("type")
    if kinds is not None:
        kinds = kinds if isinstance(kinds, list) else [kinds]
        if not any(_TYPES.get(k, lambda v: True)(value) for k in kinds):
            return no(f"must be {' or '.join(ARTICLE.get(k, k) for k in kinds)}.")
    if "enum" in schema and value not in schema["enum"]:
        return no(f"must be one of: {', '.join(str(x) for x in schema['enum'])}.")
    if "const" in schema and value != schema["const"]:
        return no(f"must be {schema['const']}.")
    if isinstance(value, str):
        if "minLength" in schema and len(value) < schema["minLength"]:
            return no(f"is shorter than {schema['minLength']} characters.")
        if "maxLength" in schema and len(value) > schema["maxLength"]:
            return no(f"is longer than {schema['maxLength']} characters.")
        if "pattern" in schema and not matches(schema["pattern"], value):
            return no(f"does not have the form {schema['pattern']}.")
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            return no(f"is below {schema['minimum']}.")
        if "maximum" in schema and value > schema["maximum"]:
            return no(f"is above {schema['maximum']}.")
    if isinstance(value, list):
        if "minItems" in schema and len(value) < schema["minItems"]:
            return no(f"holds fewer than {schema['minItems']} items.")
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            return no(f"holds more than {schema['maxItems']} items.")
        if isinstance(schema.get("items"), dict):
            for i, item in enumerate(value):
                found = fits(item, schema["items"], f"{where}[{i}]")
                if found:
                    return found
    if isinstance(value, dict):
        props = properties(schema)
        for name in schema.get("required") or []:
            if name not in value:
                return Misfit(f"{where}.{name} is missing.", "missing", f"{where}.{name}")
        extra = schema.get("additionalProperties")
        for name, item in value.items():
            if name in props:
                found = fits(item, props[name], f"{where}.{name}")
            elif extra is False:
                takes = ", ".join(props) if props else "nothing"
                found = Misfit(f"{where} has no field {name}. It takes {takes}.", "unknown_field", f"{where}.{name}",
                               item)
            elif isinstance(extra, dict):
                found = fits(item, extra, f"{where}.{name}")
            else:
                found = None
            if found:
                return found
    return None


def printable(text: str) -> str:
    """A text that can always be written out: half of a character pair is given by its number."""
    return "".join(f"U+{ord(ch):04X}" if 0xD800 <= ord(ch) <= 0xDFFF else ch for ch in text)


def not_a_value(value: Any, word: str = "Argument", root: str = "") -> Misfit | None:
    """The sentence for the first thing in a value, at any depth, that JSON's own rules have no place for.

    JSON as it is sent can carry half of a character pair (an emoji cut in two). It is not text and cannot be
    written out, so a record that held it could no longer be read by anyone, and a message that named it could not
    be listed. It can also carry a number that is not finite (NaN, Infinity, 1e999), which no reader of JSON has to
    take back. word is what a named value is called; root is what the value itself is called where it has no name.
    """
    article = "An" if word[0] in "AEIOU" else "A"
    todo: list = [(value, root, True)]
    while todo:
        item, where, top = todo.pop()
        if isinstance(item, str):
            half = next((ch for ch in item if 0xD800 <= ord(ch) <= 0xDFFF), None)
            if half is not None:
                return Misfit(f"{where} holds half of a character pair (U+{ord(half):04X}), such as an emoji cut in "
                              "two. That is not text: send the whole character or leave it out.", where=where, value=item)
        elif isinstance(item, float) and not math.isfinite(item):
            return Misfit(f"{where} is not a finite number (NaN, infinity, or a number too large to hold). Send an "
                          "ordinary number or leave it out.", where=where, value=item)
        elif isinstance(item, dict):
            for name, inner in reversed(list(item.items())):
                shown = printable(str(name))
                todo.append((inner, f"{word} {shown}" if top else f"{where}.{shown}", False))
                todo.append((name, f"{article} {word.lower()} name" if top else f"A name inside {where}", False))
        elif isinstance(item, list):
            for place in range(len(item) - 1, -1, -1):
                todo.append((item[place], f"{where}[{place}]", False))
    return None


def too_deep(value: Any, most: int = 200) -> bool:
    """Whether a value is nested deeper than a record may be: past some depth it could be read and not written out."""
    level = [value] if isinstance(value, (dict, list)) else []
    for _ in range(most):
        if not level:
            return False
        level = [inner for item in level for inner in (item.values() if isinstance(item, dict) else item)
                 if isinstance(inner, (dict, list))]
    return bool(level)


# ---------------------------------------------------------------- the company's key in what a caller sent

KEY_OUTSIDE = ("This call holds the company's key outside its credential. Send the key as the credential and nowhere "
               "else.")
SHORTEST_KEY = 8  # a shorter key would fit inside ordinary words: a call that holds one is not refused for it


_ALSO = {"k": "\u212a", "s": "\u017f"}  # the two signs outside ASCII that small letters turn into a letter of ASCII


def _core(key: str) -> str:
    """The key without the = signs at its end: a key is often pasted without them. The whole key where less than
    SHORTEST_KEY would be left."""
    core = key.rstrip("=")
    return core if len(core) >= SHORTEST_KEY else key


@lru_cache(maxsize=16)
def _key_pattern(key: str) -> re.Pattern:
    """The key in any case of letters, each of its characters as it is or behind percent signs. The = signs at its end
    may lack, where key_in finds it without them."""
    def one(letter: str) -> str:
        cases = sorted({letter, letter.lower(), letter.upper(), _ALSO.get(letter.lower(), letter)})
        encoded = ["".join(f"%{byte:02X}" for byte in case.encode("utf-8", "surrogatepass")) for case in cases]
        return f"(?:{'|'.join(map(re.escape, [*cases, *encoded]))})"

    core = _core(key)
    padding = f"(?:=|%3D){{0,{len(key) - len(core)}}}" if len(core) < len(key) else ""
    return re.compile("".join(map(one, core)) + padding, re.IGNORECASE)


def key_in(text: str, key: str) -> bool:
    """Whether a text holds the key, in any case of letters, as it is or behind percent signs. The = signs
    at its end may lack."""
    if not key:
        return False
    return _core(key).casefold() in text.casefold() or ("%" in text and _key_pattern(key).search(text) is not None)


def key_anywhere(value: Any, key: str, as_written: bool = False) -> bool:
    """Whether a text, or any name or text inside a list or an object, holds a key of SHORTEST_KEY characters or more.

    as_written: a text is also looked at as the writer of a record would read it, with its tags off and its entities as
    signs. Only one that holds < or & can read differently, so no other is read twice."""
    todo = [value] if len(key) >= SHORTEST_KEY else []
    while todo:
        item = todo.pop()
        if isinstance(item, str):
            if key_in(item, key) or (as_written and ("<" in item or "&" in item) and key_in(as_text(item), key)):
                return True
        elif isinstance(item, dict):
            if any(key_in(name, key) for name in item if isinstance(name, str)):
                return True
            todo += item.values()
        elif isinstance(item, (list, tuple)):
            todo += item
    return False


def key_out_of(text: str, key: str) -> str:
    """The text with *** wherever key_in finds the key."""
    if not key_in(text, key):
        return text
    clean = _key_pattern(key).sub("***", text)
    return "***" if key_in(clean, key) else clean  # a spelling of a letter that the pattern does not know


def cut_at_commas(text: str, key: str) -> list[tuple[str, str]]:
    """The items of a list with commas, each with the text a sentence may show of it: *** for an item that holds a part of
    a key with a comma in it. Once the text is cut, nothing would know that part for what it is."""
    items = text.split(",")
    if "," not in key or not key_in(text, key):
        return [(item, item) for item in items]
    held, out, start = [found.span() for found in _key_pattern(key).finditer(text)], [], 0
    for item in items:
        end = start + len(item)
        whole = held and not any(first < end and start < last for first, last in held)
        out.append((item, item if whole else "***"))
        start = end + 1
    return out


def names_of(names: list) -> str:
    """Names for a sentence: five at most, a long one cut."""
    named = ", ".join(name if len(name) <= 60 else name[:57] + "..." for name in names[:5])
    return f"{named} and {len(names) - 5} more" if len(names) > 5 else named


def arguments_problem(schema: dict, args: Any, word: str = "Argument", whole: str = "This tool",
                      shown=str) -> Misfit | None:
    """None when the arguments fit the tool's schema, else the sentence the caller is refused with.

    An argument the tool does not have is refused: a guessed name is never dropped. The one exception is a tool
    whose recorded schema says outright that it takes further arguments (additionalProperties true, or a schema).
    word and whole are the two words of whoever asks: a route checks its parameters with "Parameter", "This route".
    shown gives an unknown name as the sentence may show it, before a long one is cut.
    """
    name_of = word.lower()
    if not isinstance(args, dict):
        return Misfit(f"The {name_of}s must be an object of {name_of} name and value.")
    broken = not_a_value(args, word)
    if broken:
        return broken
    props = properties(schema)
    unknown = [k for k in args if k not in props]
    if unknown and not isinstance(schema.get("additionalProperties"), dict) and schema.get("additionalProperties") is not True:
        takes = ", ".join(props) if props else f"no {name_of}s"
        named = names_of([shown(name) for name in unknown])
        return Misfit(f"Unknown {name_of} {named}. {whole} takes {takes}.", "unknown_field", f"{word} {unknown[0]}",
                      args[unknown[0]])
    for name in schema.get("required") or []:
        if name not in args:
            return Misfit(f"Missing {name_of} {name}.", "missing", f"{word} {name}")
    for name, value in args.items():
        if name in props:
            found = fits(value, props[name], f"{word} {name}")
            if found:
                return found
    return None


def without_unknown(value: Any, schema: Any, where: str = "") -> tuple[Any, list[tuple]]:
    """(the value without the fields its schema does not know, those fields), at every depth.

    Each of those is (its name, its value, the name of the object it stands in, the fields that object takes). The
    outermost object has no name.

    A field is unknown where the schema records properties and does not say that it takes others. With properties that
    are recorded and empty every field is unknown. A schema that records none takes any.
    """
    if not isinstance(schema, dict):
        return value, []
    branches = [b for word in ("anyOf", "oneOf") for b in schema.get(word) or []]
    if branches and not properties(schema) and "items" not in schema:
        tried = [without_unknown(value, branch, where) for branch in branches]
        fitting = [found for found, branch in zip(tried, branches) if fits(found[0], branch, "It") is None]
        return min(fitting, key=lambda found: len(found[1])) if fitting else (value, [])
    if isinstance(value, list) and isinstance(schema.get("items"), dict):
        pairs = [without_unknown(item, schema["items"], f"{where}[{i}]") for i, item in enumerate(value)]
        return [item for item, _ in pairs], [field for _, fields in pairs for field in fields]
    props = properties(schema)
    if not isinstance(value, dict) or not isinstance(schema.get("properties"), dict):
        return value, []
    extra, kept, unknown = schema.get("additionalProperties"), {}, []
    for name, item in value.items():
        place = f"{where}.{name}" if where else name
        if name in props or isinstance(extra, dict):
            kept[name], more = without_unknown(item, props.get(name, extra), place)
            unknown += more
        elif extra is True:
            kept[name] = item
        else:
            unknown.append((place, item, where, list(props)))
    return kept, unknown
