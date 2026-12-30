"""The API face of a named door: what a route is handed and gives back, the checks of a call, and running it.

A door's package writes one function per recorded route and takes from here what it needs: Answer, RouteError, Fault,
RouteCall, the cursor. api_spec.py holds what the spec records and the matching of a path; api_http.py serves the
addresses and lists the calls. Nothing here lists a call: whoever answers the caller does that, once.
"""

from __future__ import annotations

import base64
import binascii
import copy
import hashlib
import json
from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING, Any
from urllib.parse import quote

from ..common import Ctx
from .api_spec import (cursor_names, families, fixed_of, path_names, pattern_misfit, reached, required_headers, routes_of,
                       served_headers, targets_of)
from .checks import (NOTHING, DoorError, Misfit, arguments_problem, fits, key_anywhere, key_out_of, kinds_of, names_of,
                     not_a_value, printable, properties, too_deep, without_unknown)

if TYPE_CHECKING:
    from .door import NamedDoor

KEYS_KEPT = 1000  # the repeated writes a door remembers; past this the oldest is forgotten
LONGEST_VALUE = 200  # the most characters of a value that a fault carries


@dataclass(frozen=True)
class Answer:
    """What a route answers with, where its status, its headers or its outcome is not the recorded one."""

    body: Any = None                 # None: no body is sent
    status: int | None = None        # None: the status the route records under "answers"
    headers: dict = field(default_factory=dict)
    outcome: str | None = None       # None: from the status. Else "answered", "applied" or "refused"
    reason: str = ""                 # one plain sentence for the list of calls, where outcome is given


class RouteError(DoorError):
    """A refusal by a route: the status, the body in the product's error layout, and a sentence for the list of calls."""

    def __init__(self, status: int, payload: Any, reason: str, headers: dict | None = None):
        super().__init__(payload, reason)
        self.status, self.headers = status, dict(headers or {})


@dataclass(frozen=True)
class Fault:
    """What the framework refuses, for the door's refusal() to put into the product's layout."""

    kind: str                        # a case of api.errors
    status: int                      # what the spec records for the case (the route's own entry first)
    reason: str                      # one plain sentence, ours
    name: str = ""                   # the parameter, field or header, where there is one
    allow: tuple = ()                # the methods, for wrong_method
    route: str = ""                  # the id of the route, where one matched
    form: str = ""                   # how the credential came: "key", "bearer", "basic" or ""
    request_id: str = ""             # the number of the call in the list of calls; "0" for a call that is not listed
    detail: dict = field(default_factory=dict)   # what else a layout needs: a limit, a scope, and under "value" the
    #                                  value that was sent, as text, where the fault is about one
    place: str = ""                  # where the fault lies: "path", "query", "header", "body", or "" for none of them


@dataclass
class Marks:
    """What the list of calls says of a call beside its outcome. A call and the calls it asks share one."""

    ignored: list = field(default_factory=list)   # the names that were ignored
    repeated: bool = False           # a repeated write was answered from its first answer
    changed: bool = False            # the code of a route that changes ran and did not refuse


@dataclass
class RouteCall:
    """One call of one route: what its code is handed."""

    ctx: Ctx
    door: "NamedDoor"
    route: str = ""                  # the id
    record: dict = field(default_factory=dict)
    path: dict = field(default_factory=dict)
    query: dict = field(default_factory=dict)
    headers: dict = field(default_factory=dict)
    body: Any = None
    base: str = ""                   # .../<system>/<door>/rest or rest-read, no trailing slash
    options: dict = field(default_factory=dict)
    request_id: str = ""
    version: str = ""
    through: str = "api"             # "api", or the name of the tool that is or asks the route
    form: str = ""                   # how the credential came
    carried: dict = field(default_factory=dict)   # user and effects, where the caller sent them in the address
    marks: Marks = field(default_factory=Marks)   # for the list of calls
    texts: dict = field(default_factory=dict)     # (place, name): the text a value of the address was sent as

    def option(self, name: str, default: str = "") -> str:
        return self.options.get(name, default)

    @property
    def store(self):
        return self.ctx.store

    @property
    def today(self):
        return self.ctx.settings.company_today

    def link(self, path: str, *, field: str = "", **query) -> str:
        """The address of a record. path is the product's own, from the root of its host, such as /api/v2/things/35.

        field names the field of the answer the address goes into, where the spec records another form for it. A list
        is written in the form this route records for its name, the first where it records several, and with commas
        under a name it does not record.
        """
        form = (self.door.api.get("links_of") or {}).get(field) or self.door.api.get("links", "full")
        sent = "&".join(f"{quote(name, safe='[]')}={quote(_as_text(value), safe=',')}"
                        for name, value in self._written(query) if value is not None)
        path = path if path.startswith("/") else f"/{path}"
        address = path if form == "from_base" else f"{self.base}{path}"
        return f"{address}{'&' if '?' in path else '?'}{sent}" if sent else address

    def _written(self, query: dict):
        """(name, value) for each time a name stands in an address."""
        schemas = properties(self.record.get("query"))
        for name, value in query.items():
            forms = (schemas.get(name) or {}).get("list") or ["comma"]
            if not isinstance(value, (list, tuple)) or forms[0] == "comma" or (not value and "comma" in forms):
                yield name, value
            else:
                written = f"{name}[]" if forms[0] == "brackets" and not name.endswith("[]") else name
                yield from ((written, item) for item in value)

    def page_link(self, path: str, *, field: str = "", **query) -> str:
        """A link to another page of a list: it carries the user and the effects that came in the address."""
        return self.link(path, field=field, **{**query, **self.carried})

    def ask(self, route_id: str, path: dict | None = None, query: dict | None = None, body: Any = None,
            headers: dict | None = None) -> Answer:
        """Run another route of the door as the same user. Gives its Answer or raises its RouteError."""
        return _ask(self, self.record.get("effect", "read"), route_id, path, query, body, headers)


def _ask(caller: RouteCall, effect: str, route_id: str, path, query, body, headers) -> Answer:
    record = caller.door.api["routes"][route_id]
    if effect == "read" and record["effect"] != "read":
        raise RuntimeError(f"{caller.route or caller.through} reads and asked {route_id}, which changes.")
    return run_route(caller.door, replace(
        caller, route=route_id, record=record, path=dict(path or {}), query=dict(query or {}), body=body,
        headers={name.lower(): value for name, value in (headers or {}).items()}, texts={}))


def ask_from_tool(call, route_id: str, path=None, query=None, body=None, headers=None) -> Answer:
    """What Call.ask of a tool does: the route runs as the tool's user, on the tool's own address."""
    asking = call_of_tool(call)
    check_user(replace(asking, route=route_id, record=call.door.api["routes"][route_id]))
    return _ask(asking, call.door.effect(call.tool), route_id, path, query, body, headers)


def call_of_tool(call) -> RouteCall:
    """The call of a route that a call of a tool leads to, before the route is chosen."""
    options = {name: value.strip() if name == "user" else value for name, value in (call.options or {}).items()}
    if not options.get("user"):
        options.pop("user", None)
    version = call.door.api.get("version") or {}
    return RouteCall(ctx=call.ctx, door=call.door, base=call.base, options=options, request_id=call.request_id,
                     version=version.get("recorded", ""), through=call.tool, marks=call.marks,
                     carried={name: value for name, value in options.items() if name == "user"})


# ---------------------------------------------------------------- refusing

def without_key(ctx: Ctx, value: Any) -> Any:
    """A text, or the texts of a list or an object, with the company's key written as ***, in any case of letters. The
    names of an object stay as they are: a door reads its answer by them.

    The second line: a call that holds a key of 8 characters or more outside its credential is refused at the front."""
    if isinstance(value, dict):
        return {name: without_key(ctx, item) for name, item in value.items()}
    if isinstance(value, (list, tuple)):
        return type(value)(without_key(ctx, item) for item in value)
    return key_out_of(value, ctx.settings.api_key) if isinstance(value, str) else value


def holds_key(ctx: Ctx, value: Any, as_written: bool = False) -> bool:
    """Whether what a caller sent holds the company's key, in a name or a text at any depth. No for a short key.
    as_written, for a body: each text is also looked at as a record would hold it."""
    return key_anywhere(value, ctx.settings.api_key, as_written)


def _value_text(value: Any, place: str) -> str:
    """A value as a fault shows it: a text as it is, a list of an address with commas, anything else as JSON."""
    if isinstance(value, str):
        return value
    if place != "body" and isinstance(value, (list, tuple)):
        return _as_text(value)
    return json.dumps(value, ensure_ascii=False, default=str)


def fault_of(call: RouteCall, kind: str, reason: str, name: str = "", allow: tuple = (), *, place: str = "",
             **detail) -> RouteError:
    """The door's own answer to a recorded case, one of the framework's or one of the door's own: raise what this gives.

    place says where the fault lies. A value= is the value that was sent: it is handed on as text, without the key and
    cut to LONGEST_VALUE characters.
    """
    if "value" in detail:
        detail["value"] = printable(without_key(call.ctx, _value_text(detail["value"], place)))[:LONGEST_VALUE]
    errors = {**(call.door.api.get("errors") or {}), **(call.record.get("errors") or {})}
    if kind not in errors:
        raise LookupError(f"The spec of the door {call.door.key} records no case {kind}.")
    status = errors[kind]["status"]
    refused = call.door.refusal(Fault(
        kind=kind, status=status, reason=without_key(call.ctx, reason), name=without_key(call.ctx, name), allow=allow,
        route=call.route, form=call.form, request_id=call.request_id, detail=without_key(call.ctx, detail),
        place=place))
    if not isinstance(refused, RouteError):
        raise TypeError(f"refusal() of the door {call.door.key} gave no RouteError for the case {kind}.")
    return refused


# ---------------------------------------------------------------- the checks of a call, on typed values

_PLACE_OF = {"Parameter": "query", "Field": "body", "Header": "header"}


def _as_text(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    return ",".join(_as_text(item) for item in value) if isinstance(value, (list, tuple)) else str(value)


def refuse(call: RouteCall, misfit, place: str) -> RouteError:
    """The door's answer to a sentence of the checker. The value goes with it, as it was sent where that is known."""
    value = call.texts.get((place, misfit.name), misfit.value)
    return fault_of(call, misfit.kind, str(misfit), misfit.name, place=place, **({} if value is NOTHING else {"value": value}))


def check_user(call: RouteCall, place: str = "query") -> None:
    """Refuse a person the door does not accept, whichever way the route is reached. Nobody named is the default."""
    user = call.option("user")
    if user and not call.door.accepts(call.ctx, user):
        users = call.door.api.get("users") or {}
        raise fault_of(call, "unknown_user", f"{user} cannot act through this door. Send the id of an employee it "
                                             f"accepts, or none, which is {users.get('default')}. {users.get('accepted')}",
                       user, place=place, value=user)


def check_path(call: RouteCall, names: list[str] | None = None) -> None:
    """names: what must be there; without it, every name of the recorded path."""
    schemas = properties(call.record.get("params"))
    needed = [name for name in path_names(call.record["path"]) if name in schemas] if names is None else names
    problem = arguments_problem({"properties": schemas, "required": needed}, call.path, "Parameter", "This route")
    for name, value in call.path.items():  # the checker has looked at the pattern of a text, not at that of a number
        if problem is None and not isinstance(value, str):
            problem = pattern_misfit(call.texts.get(("path", name), _as_text(value)), schemas.get(name), f"Parameter {name}")
    if problem:
        if problem.kind == "bad_value" and call.record.get("bad_path") == "not_found":
            problem = Misfit(f"There is no record at this address. {problem}", "not_found", f"Parameter {problem.name}",
                             problem.value)
        raise refuse(call, problem, "path")


def check_headers(call: RouteCall) -> None:
    schema = {"properties": served_headers(call.record), "required": required_headers(call.record)}
    problem = arguments_problem(schema, call.headers, "Header", "This route")
    if problem:
        raise refuse(call, problem, "header")


def not_served(call: RouteCall, name: str, value: Any, where: str) -> bool:
    """Whether a name is one the route records as not served, with its default as its value. Another value is refused."""
    recorded = call.record.get("not_served") or {}
    plain = name if name in recorded else name.removesuffix("[]")
    if plain not in recorded:
        return False
    default = recorded[plain]
    if default is None or _as_text(value) != _as_text(default):
        only = "Leave it out." if default is None else f"Leave it out or send {_as_text(default)}."
        raise fault_of(call, "not_served", f"{where} {name} is part of the product and is not served here. {only}", name,
                       place=_PLACE_OF[where], value=value)
    return True


def no_credential(call: RouteCall, names, where: str) -> None:
    """Refuse a name that would carry a key, by its name alone: its value is not repeated."""
    for name in (call.door.api.get("credential") or {}).get("refused_parameters") or ():
        if name in names:
            raise fault_of(call, "not_served", f"{where} {name} would carry a key, and a key is read from a header only. "
                                               "Send it in Authorization: Bearer.", name, place=_PLACE_OF[where])


def check_query(call: RouteCall) -> None:
    """The query as typed values. A name the route does not have is refused here: what an address may carry beside
    the recorded names is settled where the address is read."""
    schemas = properties(call.record.get("query"))
    no_credential(call, call.query, "Parameter")
    for name in [name for name in call.query if name not in schemas]:
        if not_served(call, name, call.query[name], "Parameter"):
            call.query = {k: v for k, v in call.query.items() if k != name}
        else:
            raise unknown_query(call, name, call.query[name])
    problem = arguments_problem({"properties": schemas, "required": (call.record.get("query") or {}).get("required")},
                                call.query, "Parameter", "This route")
    if problem:
        raise refuse(call, problem, "query")


def unknown_query(call: RouteCall, name: str, value: Any) -> RouteError:
    takes = ", ".join(properties(call.record.get("query"))) or "no parameters"
    return fault_of(call, "bad_value", f"Unknown parameter {names_of([without_key(call.ctx, name)])}. This route takes "
                                       f"{takes}.", name, place="query", value=value)


def check_body(call: RouteCall) -> None:
    """The body as a typed value. No body is None: where the route takes an object, that is an object without fields."""
    schema = call.record.get("body")
    if schema is None:
        if call.body not in (None, {}):
            raise fault_of(call, "bad_value", "This route takes no body. Send none, or an empty object.", place="body",
                           value=call.body)
        call.body = None
        return
    if call.body is None and "null" not in kinds_of(schema):
        if "object" in kinds_of(schema) or properties(schema):
            call.body = {}
        else:
            raise fault_of(call, "missing", "The body is missing. Send it as JSON.", "body", place="body")
    broken = not_a_value(call.body, "Field", "The body")
    if broken:
        raise refuse(call, broken, "body")
    is_object = isinstance(call.body, dict)
    problem = None if is_object else fits(call.body, schema, "The body")
    if is_object:
        kinds = kinds_of(schema)
        if kinds and "object" not in kinds:
            problem = fits(call.body, schema, "The body")
        else:
            names = properties(schema)
            no_credential(call, [name for name in call.body if name not in names], "Field")
            for name in [name for name in call.body if name not in names]:
                if not_served(call, name, call.body[name], "Field"):
                    call.body = {k: v for k, v in call.body.items() if k != name}
    if problem is None:
        call.body, unknown = without_unknown(call.body, schema)
        if unknown:
            told = call.door.api.get("unknown") or {}
            if told.get("body") != "ignore" or not told.get("source"):  # ignored only where the vendor says so
                name, value, inside, takes = unknown[0]
                named = names_of([without_key(call.ctx, one[0]) for one in unknown])
                raise fault_of(call, "unknown_field", f"Unknown field {named}. {inside or 'This route'} takes "
                                                      f"{', '.join(takes) or 'no fields'}.", name,
                               place="body", value=value)
            call.marks.ignored += [one[0] for one in unknown]
        if is_object:
            problem = arguments_problem({**schema, "properties": properties(schema), "additionalProperties": True},
                                        call.body, "Field", "This route") or fits(call.body, schema, "The body")
        else:
            problem = fits(call.body, schema, "The body")
    if problem:
        raise refuse(call, problem, "body")


def read_json(raw: bytes) -> tuple[Any, bool]:
    """(the value, True), or (None, False) for what is no JSON."""
    try:
        return json.loads(raw), True
    except (ValueError, RecursionError):
        return None, False


def body_from_text(call: RouteCall, raw: bytes, content_type: str, read: tuple[Any, bool] | None = None) -> Any:
    """The body as it was sent, read as JSON. None for no body, or for white space alone. read: what read_json gave."""
    if not raw.strip():
        return None
    kind = content_type.split(";")[0].strip().lower()
    if call.record.get("body") is not None and (kind == "application/x-www-form-urlencoded" or kind.startswith("multipart/")):
        raise fault_of(call, "not_json", f"The body is sent as {kind}. Send JSON, with Content-Type: application/json.",
                       place="body")
    value, good = read or read_json(raw)
    if good and value is None:  # the word null is a value and not the absence of a body
        misfit = fits(value, call.record.get("body") or {"type": "object"}, "The body")
        if misfit:
            raise refuse(call, misfit, "body")
        return value
    if good and not too_deep(value):
        return value
    problem = "The body is nested too deep to read." if good else "The body cannot be read as JSON."
    if call.record.get("body") is None:
        raise fault_of(call, "bad_value", "This route takes no body. Send none, or an empty object.", place="body",
                       value=raw.decode("utf-8", "replace"))
    raise fault_of(call, "not_json", problem, place="body")


# ---------------------------------------------------------------- running a route

def run_route(door: "NamedDoor", call: RouteCall) -> Answer:
    """Check a call whose values are typed, and run it. Never lists it."""
    check_path(call)
    check_headers(call)
    check_query(call)
    check_body(call)
    return run_checked(door, call)


def run_checked(door: "NamedDoor", call: RouteCall) -> Answer:
    """Run a route whose call has passed the checks, or give the first answer again to a repeated write."""
    with call.store.lock:
        told = door.api.get("idempotency") or {}
        sent = call.headers.get(str(told.get("header", "")).lower()) if told else None
        if not str(sent or "").strip():  # an empty key is no key: some clients always send the header
            return _run(door, call)
        keys = door.kept.setdefault(call.store, {})
        place = (call.option("user") or door.api["users"]["default"], call.route, sent)
        asked = _digest([call.path, call.query, call.body])
        says = told.get("answer_header") or {}
        if place in keys:
            first, answer = keys[place]
            if first != asked:
                raise fault_of(call, "repeated_key", f"The key in {told['header']} was sent before with another request. "
                                                     "Send a new key for a new request.", told["header"], place="header",
                               value=sent)
            call.marks.repeated = True
            again = {says["name"]: says["again"]} if says.get("name") and says.get("again") else {}
            return replace(answer, body=copy.deepcopy(answer.body), headers={**answer.headers, **again},
                           outcome="answered", reason="")
        answer = _run(door, call)
        if says.get("name") and says.get("first"):
            answer = replace(answer, headers={**answer.headers, says["name"]: says["first"]})
        if answer.status < 400 and answer.outcome != "refused":
            keys[place] = (asked, copy.deepcopy(answer))
            while len(keys) > KEYS_KEPT:
                del keys[next(iter(keys))]
        return answer


def _run(door: "NamedDoor", call: RouteCall) -> Answer:
    value = door.routes[call.route](call)
    answer = value if isinstance(value, Answer) else Answer(value)
    answer = answer if answer.status is not None else replace(answer, status=call.record["answers"])
    if call.record["effect"] == "change" and outcome_of(answer, "change") != "refused":
        call.marks.changed = True
    return answer


def outcome_of(answer: Answer, effect: str) -> str:
    if answer.outcome:
        return answer.outcome
    if answer.status >= 400:
        return "refused"
    return "applied" if effect == "change" else "answered"


def outcome_with(marks: Marks, outcome: str) -> str:
    """The outcome of a call that reached its writes through ask: answered where every one of them was a repeat."""
    return "answered" if outcome == "applied" and marks.repeated and not marks.changed else outcome


def marks_of(ctx: Ctx, marks: Marks) -> dict:
    """What an entry of the list of calls gets from the marks. 20 names of 60 characters: enough to see what was not
    read, and a bound on what is kept."""
    out: dict = {}
    if marks.ignored:
        out["ignored"] = [printable(without_key(ctx, name))[:60] for name in dict.fromkeys(marks.ignored)][:20]
    if marks.repeated:
        out["repeated"] = True
    return out


# ---------------------------------------------------------------- a tool that is a route

def _out_of_place(name: str, args: dict, tool: dict, target, chosen: tuple, records: dict) -> str:
    """The sentence for an argument that the route these arguments lead to has no parameter for."""
    ways = [[other for other in when if other != name] for ident, when in routes_of(tool)
            if reached(target, records[ident])[0] is not None]
    if not any(set(way) <= set(args) for way in ways):
        return f"Argument {name} must come with {'; or with '.join(' and '.join(way) for way in ways)}."
    return f"Argument {name} cannot come with {' and '.join(chosen[1])}. Send one or the other."


def plain_problem(call, schema: dict) -> str | None:
    """The tool's own sentence for arguments that do not fit, None when they do. The key is taken out of a name
    before a long one is cut for the sentence, and then out of the sentence, so no part of it is left."""
    if not call.door.api:
        return arguments_problem(schema, call.args)
    return without_key(call.ctx, arguments_problem(schema, call.args, shown=lambda name: without_key(call.ctx, name)))


def _not_a_list_of_texts(name: str, value: Any, schema: dict) -> str | None:
    """A list that the route takes as one text with commas is checked here, since the route can no longer see its items."""
    problem = fits(value, schema, f"Argument {name}")
    if problem:
        return problem
    place = next((place for place, item in enumerate(value) if "," in item), None)
    return None if place is None else f"Argument {name}[{place}] holds a comma. Send each value as an item of its own."


def tool_call(call, tool: dict) -> tuple[RouteCall | None, str]:
    """(the call of the route that this call of a tool is, ""), or (None, the sentence that refuses it).

    Only what a route could never be handed is refused here. Everything else is the route's to check, once.
    """
    targets, args = targets_of(tool), call.args
    schema = tool["inputSchema"]
    problem = plain_problem(call, {"properties": {name: {} for name in properties(schema)}})
    if problem:
        return None, problem
    chosen = next(((ident, when) for ident, when in routes_of(tool) if all(name in args for name in when)), None)
    if chosen is None:
        ways = "; or ".join(" and ".join(when) for _, when in routes_of(tool))
        return None, f"Missing argument: this tool needs {ways}."
    made = call_of_tool(call)
    made.route, made.record = chosen[0], call.door.api["routes"][chosen[0]]
    for name in args:
        if reached(targets[name], made.record)[0] is None:
            return None, _out_of_place(name, args, tool, targets[name], chosen, call.door.api["routes"])
    fixed = fixed_of(tool)
    params, served = properties(made.record.get("params")), served_headers(made.record)
    recorded = {"path": params, "query": properties(made.record.get("query")), "header": served,
                "body": properties(made.record.get("body"))}
    given = {place: {k: copy.deepcopy(v) for k, v in (fixed.get(place) or {}).items() if k in recorded[place]}
             for place in recorded}
    whole: list = []
    for name, value in args.items():
        to = targets[name]
        if to.place == "body" and to.name == "":
            whole = [value]
        elif to.style == "brackets" and isinstance(value, dict):
            known = families(made.record).get(to.name, {})
            given[to.place].update({known.get(short, f"{to.name}[{short}]"): item for short, item in value.items()})
        elif to.style == "comma" and "array" not in kinds_of(recorded[to.place].get(to.name)):
            problem = _not_a_list_of_texts(name, value, reached(to, made.record)[0])
            if problem:
                return None, problem
            given[to.place][to.name] = ",".join(value)
        else:
            given[to.place][to.name] = value
    for name in path_names(made.record["path"]):
        if name in params and name not in given["path"]:
            argument = next((t.argument for t in targets.values() if t.place == "path" and t.name == name), name)
            return None, f"Missing argument {argument}."
    made.path, made.query, made.headers = given["path"], given["query"], given["header"]
    made.body = given["body"] or None
    if whole:
        made.body = {**given["body"], **whole[0]} if isinstance(whole[0], dict) else whole[0]
    return made, ""


# ---------------------------------------------------------------- the cursor

def _digest(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, default=str).encode("utf-8")).hexdigest()


def _cursor_text(call: RouteCall, place: int) -> str:
    carriers = cursor_names(call.record)
    query = {name: value for name, value in call.query.items() if name not in carriers}
    body = {k: v for k, v in call.body.items() if k not in carriers} if isinstance(call.body, dict) else call.body
    seal = _digest([call.route, call.path, query, body])[:16]
    return base64.urlsafe_b64encode(f"{place}.{seal}".encode("ascii")).decode("ascii").rstrip("=")


def cursor_for(call: RouteCall, place: int) -> str:
    """A cursor that says a place in the list this call reads. Only the same route with the same parameters opens it."""
    if (call.record.get("paging") or {}).get("cursor") == "alone":
        return _cursor_that_stands_alone(call, place)
    return _cursor_text(call, place)


def place_of(call: RouteCall, text: Any) -> int:
    """The place a cursor says. Raises the case bad_cursor for anything that is not a cursor of this very list."""
    try:
        opened = base64.urlsafe_b64decode(text + "=" * (-len(text) % 4)).decode("ascii").partition(".")[0]
        place = int(opened) if opened.isdigit() and len(opened) <= 12 else -1
    except (TypeError, ValueError, binascii.Error):
        place = -1
    if place < 0 or _cursor_text(call, place) != text:
        sent = {**(call.body if isinstance(call.body, dict) else {}), **call.query}
        carriers = cursor_names(call.record)
        carrier = next((name for name in carriers if sent.get(name) == text), carriers[0])
        raise fault_of(call, "bad_cursor", f"The cursor in {carrier} is not one this list gave for these parameters. "
                                           "Send it as it was given, with the same parameters, or start again without it.",
                       carrier, place="query" if carrier in call.query else "body", value=text)
    return place


def _cursor_that_stands_alone(call: RouteCall, place: int) -> str:
    """HERE GOES the form "alone": a cursor that another route opens without any other parameter, kept in memory on
    the door, at most 100, and forgotten by a reset. No door needs it yet, and a spec that records it is refused."""
    raise NotImplementedError("The cursor of the form alone is not built yet.")


__all__ = ["Answer", "Fault", "RouteCall", "RouteError", "cursor_for", "fault_of", "place_of", "run_route"]
