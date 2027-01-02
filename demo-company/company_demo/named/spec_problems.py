"""The checks of a spec with an API face when the service starts: one sentence for each thing that cannot be served.

door.py asks for both lists and stops the service when either holds a sentence.
"""

from __future__ import annotations

import re
from itertools import combinations
from typing import Any

from .api_spec import (METHODS, NAMED, OURS, PLACES, Paths, Target, cursor_names, families, fixed_of, path_names, paths_of,
                       place_of_record, reached, routes_of, segments_of, targets_of, user_form)
from .checks import kinds_of, properties

ALWAYS = ("no_key", "wrong_key", "unknown_user", "no_route", "wrong_method", "read_only", "not_json", "too_large",
          "not_served", "bad_value", "missing", "unknown_field", "fault")  # the cases any request can reach
_ORIGIN = re.compile(r"^https?://[^/?#]+$")


# ---------------------------------------------------------------- the API and its routes

def _holds_user(value: Any) -> bool:
    if isinstance(value, dict):
        return any(_holds_user(item) for item in value.values())
    if isinstance(value, list):
        return any(_holds_user(item) for item in value)
    return isinstance(value, str) and "{user}" in value


def _status(entry: Any) -> bool:
    return isinstance(entry, dict) and isinstance(entry.get("status"), int) and 400 <= entry["status"] <= 599


def api_problems(api: dict, routes: Any, refusal: Any, accepts: Any) -> list[str]:
    """What stops the service in the api part of a spec and its code: one sentence each."""
    out = []
    for name, given in (("routes", routes), ("refusal", refusal), ("accepts", accepts)):
        if given is None:
            out.append(f"The spec records an API and the door gives no {name}.")
    records = api.get("routes")
    if not isinstance(records, dict) or not records:
        return out + ["The API records no route."]
    for ident in records:
        if routes is not None and ident not in routes:
            out.append(f"The route {ident} has no code.")
    for ident in routes or {}:
        if ident not in records:
            out.append(f"There is code for the route {ident}, which the spec does not record.")
    if not api.get("name"):
        out.append("The API has no name.")
    if not _ORIGIN.match(str(api.get("real_base", ""))):
        out.append("The real_base of the API must be a scheme and a host, without a path.")
    if api.get("links", "full") not in ("full", "from_base"):
        out.append(f"The API records links as {api.get('links')!r}. Use full or from_base.")
    for field, form in (api.get("links_of") or {}).items():
        if form not in ("full", "from_base"):
            out.append(f"The API records links_of {field} as {form!r}. Use full or from_base.")
    if api.get("acts_as") not in ("user", "account"):
        out.append(f"The API records acts_as as {api.get('acts_as')!r}. Use user or account.")
    if not re.match(r"^EMP-[0-9]+$", str((api.get("users") or {}).get("default", ""))):
        out.append("The API names no default employee under users.")
    if not (api.get("users") or {}).get("accepted"):
        out.append("The API does not say under users whom it accepts.")
    for name, word in (api.get("unknown") or {}).items():
        if name in ("query", "body") and word not in ("ignore", "refuse"):
            out.append(f"The API records unknown {name} names as {word!r}. Use ignore or refuse.")
    basic = (api.get("credential") or {}).get("basic")
    if basic and user_form(api).count("{user}") + user_form(api).count("{any}") != 1:
        out.append("The user_form of Basic must hold {user} or {any}, once.")
    out += _version_problems(api)
    idempotency = api.get("idempotency")
    if idempotency and not idempotency.get("header"):
        out.append("The API records a repeated write and names no header for its key.")

    for ident, record in records.items():
        out += _route_problems(ident, record, api)
    needed = [*ALWAYS]
    if any((record.get("paging") or {}).get("cursor") for record in records.values()):
        needed.append("bad_cursor")
    if idempotency:
        needed.append("repeated_key")
    if api.get("version"):
        needed.append("retired_version")
    if any(record.get("bad_path") == "not_found" for record in records.values()):
        needed.append("not_found")
    errors = api.get("errors") or {}
    for case in needed:
        if case not in errors:  # names of the door's own may stand beside these
            out.append(f"The API does not record the case {case}, which a request can reach.")
    for case, entry in errors.items():
        if not _status(entry):
            out.append(f"The case {case} records no status of an error.")
    try:
        pairs = Paths(api).same_shape()
    except (KeyError, TypeError, AttributeError):
        pairs = []  # a route is not whole, and its sentence above says so
    for a, b in pairs:
        out.append(f"The paths {a.method} {a.path} ({a.route}) and {b.method} {b.path} ({b.route}) cannot be told "
                   "apart.")
    return out


def _version_problems(api: dict) -> list[str]:
    version = api.get("version")
    if not version:
        return []
    out = []
    if version.get("in") not in ("path", "header"):
        out.append(f"The version of the API travels in {version.get('in')!r}. Use path or header.")
    if version.get("in") == "header" and not version.get("name"):
        out.append("The version of the API travels in a header without a name.")
    if version.get("recorded") not in (version.get("accepts") or []):
        out.append("The recorded version of the API is not among those it accepts.")
    return out


def _route_problems(ident: str, record: dict, api: dict) -> list[str]:
    out = []
    say = f"The route {ident}"
    if record.get("method") not in METHODS:
        out.append(f"{say} has the method {record.get('method')!r}. Use one of {', '.join(METHODS)}.")
    if record.get("effect") not in ("read", "change"):
        out.append(f"{say} has the effect {record.get('effect')!r}. Use read or change.")
    if record.get("effect") == "change" and record.get("method") == "GET":
        out.append(f"{say} changes and has the method GET.")
    if not isinstance(record.get("answers"), int) or not 200 <= record["answers"] <= 299:
        out.append(f"{say} records no status of its success under answers.")
    for name in ("summary", "sources"):
        if not record.get(name):
            out.append(f"{say} has no {name}.")
    if record.get("body") is not None and record.get("method") == "GET":
        out.append(f"{say} records a body and has the method GET, whose body is never read.")
    versioned = (api.get("version") or {}).get("in") == "path"
    params = set(properties(record.get("params")))
    named: set = set()
    for path in paths_of(record):
        parts = segments_of(path)
        if not path.strip("/") or any(part in ("", ".", "..") for part in parts):
            out.append(f"{say} has a path that nothing can fit: {path!r}.")
            continue
        if any(("{" in part or "}" in part) and not NAMED.match(part) for part in parts):
            out.append(f"{say} has a path with a name that does not fill its segment: {path!r}.")
        if any(parts[-1].endswith(suffix) for suffix in api.get("suffixes") or ()):
            out.append(f"{say} has a path that ends with a suffix, which is taken off before a path is compared: {path!r}.")
        names = path_names(path)
        if len(set(names)) != len(names):
            out.append(f"{say} has a path that holds a name twice: {path!r}.")
        named |= {name for name in names if not (versioned and name == "version")}
    if named != params:
        apart = ", ".join(sorted(named ^ params))
        out.append(f"{say} must describe under params every name of its paths and no other: {apart}.")
    query = properties(record.get("query"))
    for name in query:
        if name in OURS:
            out.append(f"{say} records the query parameter {name}, which is a word of this service.")
    for name in record.get("not_served") or {}:
        if name in query:
            out.append(f"{say} records {name} under query and under not_served.")
    for place in ("query", "body", "headers"):
        schema = record.get(place)
        known = properties(schema)
        for name in (schema or {}).get("required") or []:
            if known and name not in known:
                out.append(f"{say} requires {name} under {place} and does not describe it.")
    for name, schema in query.items():
        forms = schema.get("list") if isinstance(schema, dict) else None
        if forms is not None and (not forms or any(form not in ("comma", "repeat", "brackets") for form in forms)):
            out.append(f"{say} records the list {name} in the forms {forms!r}. Use comma, repeat or brackets.")
        if forms is None and "array" in kinds_of(schema):
            out.append(f"{say} records the list {name} and not the forms it takes, under list.")
    forms = record.get("credential")
    if forms is not None and (not isinstance(forms, list) or not forms or set(forms) - {"bearer", "basic"}):
        out.append(f"{say} records the credential {forms!r}. Use a list with bearer, basic or both.")
    elif forms == ["basic"] and not user_form(api):
        out.append(f"{say} takes a key as Basic alone, and the API records no Basic.")
    if record.get("bad_path", "bad_value") not in ("bad_value", "not_found"):
        out.append(f"{say} records bad_path as {record.get('bad_path')!r}. Use bad_value or not_found.")
    for case, entry in (record.get("errors") or {}).items():
        if not _status(entry):
            out.append(f"{say} records no status of an error for the case {case}.")
    paging = record.get("paging") or {}
    if paging.get("cursor") == "alone":
        out.append(f"{say} records a cursor of the form alone, which is not built yet. Use with_query.")
    elif paging.get("cursor") not in (None, "with_query"):
        out.append(f"{say} records a cursor of the form {paging.get('cursor')!r}. Use with_query.")
    elif paging.get("cursor") and (not cursor_names(record)
                                   or set(cursor_names(record)) - {*query, *properties(record.get("body"))}):
        out.append(f"{say} records a cursor and does not name, under cursor_in, the parameter that carries it.")
    return out


# ---------------------------------------------------------------- a tool that is a route

def may_come(arguments: set, place: int, routes: list[tuple[str, tuple]]) -> bool:
    """Whether arguments can be there when the route at this place is taken: an earlier route may have taken them."""
    here = {*arguments, *routes[place][1]}
    return not any(set(when) <= here for _, when in routes[:place])


def _filled(target: Target, record: dict) -> set[tuple[str, str]]:
    """What an argument may fill on a route: (place, name) of each parameter. The whole body fills every field of it."""
    if target.place not in PLACES or reached(target, record)[0] is None:
        return set()
    if target.place == "body" and target.name == "":
        return {("body", field) for field in properties(record.get("body"))} or {("body", "the whole body")}
    if target.place == "query" and target.style == "brackets":
        recorded = properties(record.get("query"))
        return {("query", name) for name in [target.name, *families(record).get(target.name, {}).values()] if name in recorded}
    return {(target.place, target.name)}


def tool_problems(name: str, tool: dict, records: dict) -> list[str]:
    """What stops the service in a tool that is a route: one sentence each."""
    out = []
    say = f"The tool {name}"
    if "inputSchema" in tool:
        out.append(f"{say} is a route and records an inputSchema. Its schema comes from the route.")
    routes, targets, fixed = routes_of(tool), targets_of(tool), fixed_of(tool)
    unknown = [ident for ident, _ in routes if ident not in records]
    if not routes or unknown:
        return out + [f"{say} is the route {', '.join(unknown) or '(none)'}, which the spec does not record."]
    for ident, when in routes:
        if records[ident].get("effect") != tool.get("effect"):
            out.append(f"{say} has the effect {tool.get('effect')!r} and its route {ident} "
                       f"{records[ident].get('effect')!r}. The two must agree.")
        for argument in when:
            if argument not in targets:
                out.append(f"{say} is the route {ident} when {argument} is there, which is not one of its arguments.")
            elif reached(targets[argument], records[ident])[0] is None:
                out.append(f"{say} is the route {ident} when {argument} is there, which reaches nothing on that route.")
    if _holds_user(tool.get("fixed")):
        out.append(f"{say} has a fixed value with {{user}}. The acting user as a fixed value is not built yet.")
    places = set(fixed)
    for wrong in sorted({*places, *(t.place for t in targets.values())} - set(PLACES)):
        out.append(f"{say} sends something to {wrong!r}. Use one of {', '.join(PLACES)}.")
    for place in places & set(PLACES):
        for key in fixed[place]:
            if not any(key in place_of_record(records[ident], place)[0] for ident, _ in routes):
                out.append(f"{say} has a fixed value for {key} in the {place}, which no route of it has.")
            if any(t.place == place and t.name == key for t in targets.values()):
                out.append(f"{say} has a fixed value for {key} in the {place} and an argument that goes there.")
    for target in targets.values():
        if target.style not in ("", "comma", "repeat", "brackets"):
            out.append(f"{say} sends {target.argument} in the style {target.style!r}. Use comma, repeat or brackets.")
        if target.place not in PLACES:
            continue
        lacking = [ident for ident, _ in routes if reached(target, records[ident])[0] is None]
        if len(lacking) == len(routes):
            out.append(f"The argument {target.argument} of the tool {name} reaches nothing on the route {' or '.join(lacking)}.")
        elif lacking and not any(target.argument in when for _, when in routes):
            out.append(f"The argument {target.argument} of the tool {name} reaches nothing on the route {', '.join(lacking)} and "
                       "is named under no when.")
    for place, (ident, when) in enumerate(routes):
        record = records[ident]
        before = next((other for other, sooner in routes[:place] if set(sooner) <= set(when)), None)
        if before is not None:
            out.append(f"{say} can never be the route {ident} at place {place + 1}: {before} stands before it and is taken "
                       "whenever its arguments are there.")
            continue
        there = [t for t in targets.values() if may_come({t.argument}, place, routes)]
        for a, b in combinations(there, 2):
            both = _filled(a, record) & _filled(b, record)
            if both and may_come({a.argument, b.argument}, place, routes):
                out.append(f"The arguments {a.argument} and {b.argument} of the tool {name} both go to {sorted(both)[0][1]} in "
                           f"the {a.place} of the route {ident}.")
        for where in PLACES:
            _, required = place_of_record(record, where)
            for key in required:
                ways = [t for t in there if t.place == where and (
                    t.name == key or (where == "body" and t.name == "") or (
                        where == "query" and t.style == "brackets" and key.startswith(f"{t.name}[")))]
                if not ways and key not in fixed.get(where, {}):
                    out.append(f"{say} never gives {key}, which the route {ident} needs in its {where}.")
    return out
