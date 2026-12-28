"""What a spec records of the API face: the paths and how one is matched, the parameters of a route, and the input
schema of a tool that is a route.

Nothing here answers a request. spec_problems.py checks a spec when the service starts, routes.py checks and runs a
route, api_http.py serves the addresses.
"""

from __future__ import annotations

import copy
import math
import re
from dataclasses import dataclass
from typing import Any
from urllib.parse import unquote_to_bytes

from .checks import Misfit, fits, kinds_of, matches, properties

METHODS = ("GET", "POST", "PUT", "PATCH", "DELETE")
OURS = ("user", "effects", "session_id")  # taken off the query before the product's parameters are read
LONGEST_PATH = 2000
PLACES = ("path", "query", "header", "body")
NAMED = re.compile(r"^\{([A-Za-z0-9_.-]+)\}$")
_FAMILY = re.compile(r"^([^\[\]]+)\[([^\[\]]+)\]$")


# ---------------------------------------------------------------- the paths

@dataclass(frozen=True)
class Match:
    """What came of a path and a method. route is the id, or "" where kind names the case that refuses the request."""

    route: str = ""
    path: str = ""                 # the recorded path that fitted
    values: tuple = ()             # (name, text) for each {name} of the path, as sent
    version: str = ""              # the text at {version}, where the path has one
    kind: str = ""                 # "", "no_route" or "wrong_method"
    allow: tuple = ()              # for wrong_method: the methods of the path


@dataclass(frozen=True)
class _Template:
    route: str
    method: str
    path: str
    parts: tuple                   # ("fixed", text) | ("version", "") | ("named", name)


def segments_of(path: str) -> list[str]:
    return path.strip("/").split("/")


def path_names(path: str) -> list[str]:
    return [found.group(1) for part in segments_of(path) if (found := NAMED.match(part))]


def paths_of(record: dict) -> list[str]:
    """Every path of a route: the recorded one, then those under also."""
    also = [item.get("path", "") if isinstance(item, dict) else item for item in record.get("also") or []]
    return [str(path) for path in [record.get("path", ""), *also]]


def _listed(schema: Any) -> list | None:
    return schema["enum"] if isinstance(schema, dict) and isinstance(schema.get("enum"), list) else None


def _strong(schema: Any) -> bool:
    """A path parameter with a recorded pattern or list of words is tried before one that takes anything."""
    return isinstance(schema, dict) and ("enum" in schema or "pattern" in schema)


def from_text(text: str, schema: Any) -> Any:
    """A text of an address in the type its schema records. Raises ValueError when it does not fit the type."""
    kinds = kinds_of(schema)
    if not kinds or kinds == ["string"]:
        return text
    if "integer" in kinds and re.fullmatch(r"[+-]?[0-9]{1,4000}", text):
        return int(text)
    if "number" in kinds and re.fullmatch(r"[+-]?([0-9]+(\.[0-9]*)?|\.[0-9]+)([eE][+-]?[0-9]+)?", text):
        number = float(text) if re.search(r"[.eE]", text) or len(text) > 4000 else int(text)
        if math.isfinite(number):
            return number
    if "boolean" in kinds and text in ("true", "false"):
        return text == "true"
    if "string" in kinds:
        return text
    raise ValueError(text)


def pattern_misfit(text: str, schema: Any, where: str) -> Misfit | None:
    """The sentence for a value of a path whose text does not have the recorded pattern, None when it does.

    The text is what was sent: +35 does not have the pattern ^[0-9]+$, though it says the number 35.
    """
    pattern = schema.get("pattern") if isinstance(schema, dict) else None
    if pattern is None or matches(pattern, text):
        return None
    return Misfit(f"{where} does not have the form {pattern}.", where=where, value=text)


def _text_fits(text: str, schema: Any) -> bool:
    try:
        return not (fits(from_text(text, schema), schema, "It") or pattern_misfit(text, schema, "It"))
    except ValueError:
        return False


class Paths:
    """The recorded paths of a door, and the one that a request fits. It knows nothing of HTTP."""

    def __init__(self, api: dict):
        self.suffixes = tuple(api.get("suffixes") or ())
        version = api.get("version") or {}
        self.versioned = version.get("in") == "path"
        self.versions = {*(version.get("accepts") or ()), *([version["default"]] if version.get("default") else [])}
        self.params = {ident: properties(record.get("params")) for ident, record in api["routes"].items()}
        self.templates = [_Template(ident, record["method"], path, self._parts(path))
                          for ident, record in api["routes"].items() for path in paths_of(record)]

    def _parts(self, path: str) -> tuple:
        parts = []
        for text in segments_of(path):
            named = NAMED.match(text)
            if named and self.versioned and named.group(1) == "version":
                parts.append(("version", ""))
            else:
                parts.append(("named", named.group(1)) if named else ("fixed", text))
        return tuple(parts)

    @staticmethod
    def _shape(template: _Template, segments: list[str]) -> tuple | None:
        """0 for a fixed segment and 1 for any other, from left to right. None when the segments do not fit."""
        if len(template.parts) != len(segments) or any(
                kind == "fixed" and name != text for (kind, name), text in zip(template.parts, segments)):
            return None
        return tuple(0 if kind == "fixed" else 1 for kind, _ in template.parts)

    def _rank(self, template: _Template, segments: list[str]) -> tuple:
        """How well the values fit the segments that are not fixed, the lowest first.

        A path whose patterns and lists of words all fit goes before one with a value that does not. Where a value
        fits none of the paths, the plainest is taken and its route refuses the value: it is not another address.
        """
        ranks, strong, missed = [], 0, False
        for (kind, name), text in zip(template.parts, segments):
            schema = self.params[template.route].get(name)
            if kind == "version":
                ranks.append(1 if text in self.versions else 3)
            elif kind == "named" and _strong(schema):
                fit = _text_fits(text, schema)
                strong, missed = strong + 1, missed or not fit
                ranks.append(1 if fit else 3)
            elif kind == "named":
                ranks.append(2)
        return missed, strong if missed else 0, tuple(ranks)

    def segments(self, raw: str) -> list[str] | None:
        """The segments of a path below the base, decoded once and tidied. None when no recorded path can fit."""
        if len(raw) > LONGEST_PATH:
            return None
        sent = raw[1:] if raw.startswith("/") else raw
        if sent.endswith("/"):
            sent = sent[:-1]
        try:
            found = [unquote_to_bytes(part).decode("utf-8") for part in sent.split("/")]
        except UnicodeDecodeError:
            return None
        for suffix in self.suffixes:
            if found[-1].endswith(suffix):
                found[-1] = found[-1][:-len(suffix)]
                break
        return None if any(part in ("", ".", "..") for part in found) else found

    def match(self, method: str, raw: str) -> Match:
        """The route of a method and a path as it was sent (percent signs and all) below the door's base address."""
        segments = self.segments(raw)
        fitting = [(shape, t) for t in self.templates if (shape := self._shape(t, segments)) is not None] if segments else []
        if not fitting:
            return Match(kind="no_route")
        # The fixed segments decide the path, whatever the method. Patterns then choose among the paths of one method.
        won = min(shape for shape, _ in fitting)
        there = [t for shape, t in fitting if shape == won]
        asked = "GET" if method == "HEAD" else method
        mine = [t for t in there if t.method == asked]
        if not mine:
            return Match(kind="wrong_method", allow=tuple(m for m in METHODS if any(t.method == m for t in there)))
        t = min(mine, key=lambda template: self._rank(template, segments))  # of two that fit equally, the first recorded
        sent = list(zip(t.parts, segments))
        return Match(t.route, t.path, tuple((name, text) for (kind, name), text in sent if kind == "named"),
                     next((text for (kind, _), text in sent if kind == "version"), ""))

    def same_shape(self) -> list[tuple[_Template, _Template]]:
        """Pairs of paths of one method that some request would fit equally well."""
        return [(a, b) for i, a in enumerate(self.templates) for b in self.templates[i + 1:]
                if a.method == b.method and len(a.parts) == len(b.parts)
                and not any(self._apart(a, pa, b, pb) for pa, pb in zip(a.parts, b.parts))]

    def _apart(self, a: _Template, pa: tuple, b: _Template, pb: tuple) -> bool:
        if pa[0] == "fixed" or pb[0] == "fixed":
            return pa != pb
        if pa[0] == "version" or pb[0] == "version":
            return pa[0] != pb[0]
        one, two = self.params[a.route].get(pa[1]), self.params[b.route].get(pb[1])
        if _strong(one) != _strong(two):
            return True
        if not _strong(one):
            return False
        for words, other in ((_listed(one), two), (_listed(two), one)):
            if words is not None:
                return not any(_text_fits(str(word), other) for word in words)
        return one.get("pattern") != two.get("pattern")


# ---------------------------------------------------------------- the parameters of a route

def families(record: dict) -> dict[str, dict[str, str]]:
    """The families with brackets of a route's query: {"page": {"size": "page[size]"}}."""
    found: dict[str, dict[str, str]] = {}
    for name in [*properties(record.get("query")), *(record.get("not_served") or {})]:
        member = _FAMILY.match(name)
        if member:
            found.setdefault(member.group(1), {})[member.group(2)] = name
    return found


def cursor_names(record: dict) -> list[str]:
    """The parameters that may carry a cursor of the route: cursor_in is one name or a list of names."""
    named = (record.get("paging") or {}).get("cursor_in") or []
    return [named] if isinstance(named, str) else list(named)


def served_headers(record: dict) -> dict[str, dict]:
    return {name.lower(): schema for name, schema in properties(record.get("headers")).items()}


def required_headers(record: dict) -> list[str]:
    return [name.lower() for name in (record.get("headers") or {}).get("required") or []]


def user_form(api: dict) -> str:
    """The form of the user part of Basic, "" where the API takes no Basic."""
    return ((api.get("credential") or {}).get("basic") or {}).get("user_form", "")


# ---------------------------------------------------------------- a tool that is a route

@dataclass(frozen=True)
class Target:
    """Where one argument of a tool goes."""

    argument: str
    place: str
    name: str
    style: str
    description: str


def routes_of(tool: dict) -> list[tuple[str, tuple]]:
    """The routes a tool may be, each with the arguments that must be present for it."""
    route = tool.get("route")
    if isinstance(route, str):
        return [(route, ())]
    return [(item.get("route", ""), tuple(item.get("when") or ())) for item in route or [] if isinstance(item, dict)]


def targets_of(tool: dict) -> dict[str, Target]:
    out = {}
    for argument, to in (tool.get("arguments_to") or {}).items():
        to = to if isinstance(to, dict) else {"in": to}
        place = "header" if to.get("in") == "headers" else str(to.get("in"))
        name = str(to.get("name", argument))
        out[argument] = Target(argument, place, name.lower() if place == "header" else name, str(to.get("style", "")),
                               str(to.get("description", "")))
    return out


def fixed_of(tool: dict) -> dict[str, dict]:
    """The fixed values of a tool by place, header names in lower case."""
    fixed = {("header" if place == "headers" else place): dict(values)
             for place, values in (tool.get("fixed") or {}).items() if isinstance(values, dict)}
    if "header" in fixed:
        fixed["header"] = {name.lower(): value for name, value in fixed["header"].items()}
    return fixed


def place_of_record(record: dict, place: str) -> tuple[dict, list]:
    """(the schemas a route records at a place, the names it requires there)."""
    if place == "path":
        props = properties(record.get("params"))
        return props, [name for name in path_names(record["path"]) if name in props]
    if place == "header":
        return served_headers(record), required_headers(record)
    schema = record.get(place) or {}
    return properties(schema), list(schema.get("required") or [])


def _shown(schema: Any, description: str = "") -> dict:
    """A recorded schema as a client is given it: without the words that only this service reads."""
    out = {k: v for k, v in copy.deepcopy(schema or {}).items() if k != "list"}
    if description:
        out["description"] = description
    return out


def reached(target: Target, record: dict) -> tuple[dict | None, bool]:
    """(the schema of an argument on a route, whether the route needs it), or (None, False) when it reaches nothing."""
    schemas, required = place_of_record(record, target.place)
    if target.place == "body" and target.name == "":
        body = record.get("body")
        return (_shown(body, target.description), bool(body.get("required"))) if isinstance(body, dict) else (None, False)
    if target.place == "query" and target.style == "brackets":
        members = {short: name for short, name in families(record).get(target.name, {}).items() if name in schemas}
        if not members:
            return None, False
        needed = [short for short, name in members.items() if name in required]
        family: dict = {"type": "object", "properties": {short: _shown(schemas[name]) for short, name in members.items()}}
        if needed:
            family["required"] = needed
        family["additionalProperties"] = False
        if target.name in schemas:
            family = {"anyOf": [_shown(schemas[target.name]), family]}
        if target.description:
            family["description"] = target.description
        return family, bool(needed) or target.name in required
    schema = schemas.get(target.name)
    if schema is None:
        return None, False
    out = _shown(schema, target.description)
    if target.style == "comma" and "array" not in kinds_of(schema):  # the route takes one text, the tool a list
        out = {"type": "array", "items": {"type": "string"},
               **({"description": out["description"]} if "description" in out else {})}
    return out, target.name in required


def derived_schema(tool: dict, records: dict) -> dict:
    """The input schema of a tool that is a route, from the route's recorded parameters."""
    routes, targets, fixed = routes_of(tool), targets_of(tool), fixed_of(tool)
    props, required = {}, []
    for argument, target in targets.items():
        needed = []
        for place, (ident, when) in enumerate(routes):
            schema, needs = reached(target, records[ident])
            if schema is not None and argument not in props:
                props[argument] = schema
            whole = target.place == "body" and target.name == ""
            given = whole and set((records[ident].get("body") or {}).get("required") or ()) <= set(fixed.get("body") or {})
            needed.append(argument in when or (needs and not given))
        if needed and all(needed):
            required.append(argument)
    out: dict = {"type": "object", "properties": props}
    if required:
        out["required"] = required
    out["additionalProperties"] = False
    return out
