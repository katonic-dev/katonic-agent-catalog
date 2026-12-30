"""The addresses of the API face: reading a request in the order the contract fixes, answering it, and listing it.

Every answer here is a plain response in the product's layout. The service's own layout (demo_data) is never used, and
no HTTPException is raised.
"""

from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass, replace
from typing import Any
from urllib.parse import quote, unquote, unquote_to_bytes

from fastapi import FastAPI, Request
from starlette.responses import Response

from ..common import KEY_HEADER, Ctx, basic_parts, public_scheme, same_key
from ..runs import parse_effects
from .api_spec import METHODS, OURS, Match, from_text, path_names, served_headers, user_form
from .checks import ARTICLE, KEY_OUTSIDE, Misfit, cut_at_commas, kinds_of, printable, properties
from .routes import (KEYS_KEPT, Answer, RouteCall, RouteError, body_from_text, check_body, check_headers, check_path,
                     check_query, check_user, fault_of, holds_key, marks_of, no_credential, not_served, outcome_of,
                     outcome_with, read_json, refuse, run_checked, unknown_query, without_key)

log = logging.getLogger("demo-company.named")
MOST = 5 * 1024 * 1024  # a body over this gets the door's own refusal; one over 16 MB never reaches a door
WORDS = ("rest", "rest-read")
_UNLISTED = "0"  # the number handed on for a call that is not listed: no call in the list has it


# ---------------------------------------------------------------- finding the route of a request

def raw_path(scope: dict) -> str:
    """The path of a request as it was sent, percent signs and all."""
    raw = scope.get("raw_path")
    if raw:
        return raw.split(b"?")[0].decode("latin-1")
    return quote(scope.get("path", ""), safe="/")


def below(raw: str, mount: str) -> str | None:
    """What stands in a raw path after the segments of mount, dropped by count. None when others stand there."""
    count = len([part for part in mount.split("/") if part]) + 1
    parts = raw.split("/", count)
    try:
        dropped = "/".join(unquote_to_bytes(part).decode("utf-8") for part in parts[:count])
    except UnicodeDecodeError:
        return None
    if dropped != "/" + mount.strip("/"):
        return None
    return parts[count] if len(parts) > count else ""


# ---------------------------------------------------------------- reading a request

@dataclass
class Noted:
    """What the list of calls holds of a request, beside what the call itself knows."""

    method: str
    path: str
    listed: bool = False        # a call without the company's key is not listed
    version_asked: str = ""


def credential_of(request: Request) -> tuple[str, str, str]:
    """(the form of the first credential that is there, the key it carries, the user part of Basic)."""
    key = request.headers.get(KEY_HEADER, "").strip()
    if key:
        return "key", key, ""
    scheme, _, rest = request.headers.get("authorization", "").strip().partition(" ")
    if scheme.lower() == "bearer" and rest.strip():
        return "bearer", rest.strip(), ""
    if scheme.lower() == "basic" and rest.strip():
        user, password = basic_parts(request) or ("", "")
        return "basic", password, re.sub("%2f", "/", user, flags=re.IGNORECASE)
    return "", "", ""


def _user_of(form: str, user: str) -> str | None:
    """The person a user part of Basic names, "" for nobody, None when it does not have the recorded form."""
    if "{any}" in form:
        before, _, after = form.partition("{any}")
        fits_form = len(user) >= len(before) + len(after) and user.startswith(before) and user.endswith(after)
        return "" if fits_form else None
    before, _, after = form.partition("{user}")
    if len(user) < len(before) + len(after) or not user.startswith(before) or not user.endswith(after):
        return None
    return user[len(before):len(user) - len(after)]


def _check_key(call: RouteCall, request: Request) -> str:
    """Refuse a call without the company's key. Gives the user that Basic names, "" for none."""
    api = call.door.api
    form, key, user_part = credential_of(request)
    call.form = form
    takes = {"bearer"} if (api.get("credential") or {}).get("bearer", True) else set()
    if user_form(api):
        takes.add("basic")
    takes &= set(call.record.get("credential") or takes)
    named = _user_of(user_form(api), user_part) if form == "basic" and user_form(api) else ""
    if not call.ctx.settings.auth_enabled:
        return named or ""
    how = " or ".join([f"in the header {KEY_HEADER}"] + [
        text for word, text in (("bearer", "as Authorization: Bearer <key>"),
                                ("basic", f"as Authorization: Basic, with {user_form(api)} and the key as the password"))
        if word in takes])
    if not form:
        raise fault_of(call, "no_key", f"A key is needed. Send the company's key {how}.", place="header")
    if form in ("bearer", "basic") and form not in takes:
        raise fault_of(call, "wrong_key", f"This address does not take a key as Authorization: {form.title()}. "
                                          f"Send the company's key {how}.", place="header")
    if named is None and (user_part or key):
        raise fault_of(call, "wrong_key", f"The user part of Authorization: Basic must have the form {user_form(api)}.",
                       place="header", user_form=user_form(api))
    if not same_key(call.ctx, key):
        raise fault_of(call, "wrong_key", f"The key is not the key of this company. Send the company's key {how}.",
                       place="header")
    return named or ""


def key_in_address(ctx: Ctx, request: Request, headers=()) -> str:
    """Where a request holds the company's key outside its credential: "query", "header", or "" for neither.

    The query is looked at as a whole, so names and values are both in it: as it was sent, and once its percent signs
    are read, with + as itself and as a space. headers: the ones the address reads beside the credential. Host is not
    among them. It is the service's own name, which is no secret, and a service whose name held its key would refuse
    every call."""
    raw = request.scope.get("query_string", b"")
    read = [unquote_to_bytes(text).decode("utf-8", "replace") for text in (raw, raw.replace(b"+", b" "))]
    if holds_key(ctx, [raw.decode("latin-1"), *read]):
        return "query"
    return "header" if holds_key(ctx, [value for name in headers for value in request.headers.getlist(name)]) else ""


def headers_read(api: dict) -> tuple:
    """The headers that the API face of a door reads on any of its routes, beside the credential."""
    version = api.get("version") or {}
    named = ["x-demo-user", "content-type", "accept", *(api.get("headers_not_served") or {})]
    named += [version["name"]] if version.get("in") == "header" else []
    named += [name for record in api["routes"].values() for name in served_headers(record)]
    return tuple(dict.fromkeys(name.lower() for name in named))


def _check_misplaced_key(call: RouteCall, noted: Noted, request: Request, body: Any) -> None:
    """Refuse a call that holds the company's key anywhere but in its credential, and repeat nothing of it.

    Nothing of the call is read before this but its key. The refusal has the status the door records for a bad value,
    whatever the route records, and names the place instead of the parameter."""
    ctx = call.ctx
    sent = raw_path(request.scope).removeprefix(request.scope.get("root_path", "").rstrip("/"))
    place = "path" if holds_key(ctx, [sent, unquote(noted.path, errors="replace")]) else ""
    place = place or key_in_address(ctx, request, call.door.headers_read)
    if not place and holds_key(ctx, (basic_parts(request) or ("",))[0]):  # the password beside it is the credential
        place = "header"
    if not place and holds_key(ctx, body, as_written=True):
        place = "body"
    if place:
        raise fault_of(replace(call, record={}), "bad_value", KEY_OUTSIDE, place)


def _check_user(call: RouteCall, request: Request, sent: list, basic_user: str) -> None:
    asked = [value.strip() for name, value in sent if name == "user"]
    if len(asked) > 1:
        raise _twice(call, "user", asked)
    in_header = _one_header(call, request, "X-Demo-User")
    user = (asked[0] if asked else "") or in_header or basic_user.strip()
    if asked and asked[0]:
        call.carried["user"] = asked[0]
    if user:
        call.options["user"] = user
        check_user(call, "query" if asked and asked[0] else "header")


def _one_header(call: RouteCall, request: Request, name: str) -> str:
    """The text of a header that may come once, "" where it is not there."""
    values = [value.strip() for value in request.headers.getlist(name)]
    if len(values) > 1:
        raise _twice(call, name, values, "header")
    return values[0] if values else ""


def _check_route(call: RouteCall, found: Match) -> None:
    if found.kind == "no_route":
        raise fault_of(call, "no_route", "This API has no such address. The page of the door lists the addresses it serves.")
    if found.kind:
        raise fault_of(call, "wrong_method", f"This address does not take this method. It takes {', '.join(found.allow)}.",
                       allow=found.allow)
    schemas = properties(call.record.get("params"))
    for name, text in found.values:
        try:
            call.path[name] = from_text(text, schemas.get(name))
        except ValueError:
            call.path[name] = text  # the check of the path says what it must be
        call.texts["path", name] = text
    check_path(call, [name for name in path_names(found.path) if name in schemas])


def _check_address(call: RouteCall, reads_only: bool, sent: list) -> None:
    raw = [value for name, value in sent if name == "effects"]
    if len(raw) > 1:
        raise _twice(call, "effects", raw)
    allowed, problem = parse_effects(raw[0] if raw else None)
    if problem:
        problem = parse_effects(without_key(call.ctx, raw[0]))[1] or problem  # the sentence cuts the text at its commas
        raise fault_of(call, "bad_value", problem, "effects", place="query", value=raw[0])
    if raw and raw[0].strip():
        call.carried["effects"] = raw[0]
    effect = call.record["effect"]
    if (reads_only and effect != "read") or (allowed is not None and effect not in allowed):
        serves = " or ".join(e for e in ("read", "draft", "change")
                             if (e == "read" or not reads_only) and (allowed is None or e in allowed))
        if serves:
            why = f"which serves only the routes that {serves}."
        elif allowed:
            why = f"which serves only routes that read, and none of them with effects={','.join(sorted(allowed))}."
        else:
            why = ("which was opened with an empty effects and serves no route. Leave effects out, or name what the "
                   "address may do, for example effects=read.")
        raise fault_of(call, "read_only", f"{call.route} is not on this address, {why} Nothing was read or changed.",
                       scope=call.record.get("scope", ""))


def _check_version(call: RouteCall, noted: Noted, request: Request, found: Match) -> None:
    """Set the version of the call, and note the one that was asked when it is not the recorded one."""
    version = call.door.api.get("version")
    if not version:
        return
    asked = _one_header(call, request, version["name"]) if version["in"] == "header" else found.version
    call.version = asked or version.get("default") or version["recorded"]
    if not asked:
        return
    noted.version_asked = "" if asked == version["recorded"] else asked
    known = list(dict.fromkeys([*version["accepts"], *([version["default"]] if version.get("default") else [])]))
    if asked not in known:
        shown = without_key(call.ctx, asked)[:60]  # the key goes before the text is cut, or a part of it would stay
        raise fault_of(call, "retired_version", f"The version {shown} is not served. Send one of: {', '.join(known)}.",
                       version.get("name", "version"), place=version["in"], value=asked, version=asked, accepts=list(known))


def _read_headers(call: RouteCall, request: Request) -> None:
    api = call.door.api
    schemas = served_headers(call.record)
    for name, schema in schemas.items():
        values = request.headers.getlist(name)
        if len(values) > 1:
            raise _twice(call, name, values, "header")
        if values:
            call.texts["header", name] = values[0]
            call.headers[name] = _typed(call, values[0], schema, f"Header {name}", name, "header")
    for name, what in (api.get("headers_not_served") or {}).items():
        if name.lower() in schemas or name not in request.headers:
            continue
        if what == "refuse" and call.record["effect"] == "change":
            raise fault_of(call, "not_served", f"Header {name} is part of the product and is not served here. Leave it out.",
                           name, place="header", value=request.headers[name])
        call.marks.ignored.append(name)
    accept = ", ".join(request.headers.getlist("accept")).strip()  # several lines of Accept mean the same as one
    if "not_acceptable" in (api.get("errors") or {}) and accept:
        kind = call.door.media_type.split(";")[0].strip().lower()
        asked = []
        for part in accept.lower().split(","):
            wanted, *more = [piece.strip() for piece in part.split(";")]
            if not any(re.fullmatch(r"q\s*=\s*0(\.0*)?", piece) for piece in more):
                asked.append(wanted)
        if not {kind, "*/*", kind.split("/")[0] + "/*"} & set(asked):
            raise fault_of(call, "not_acceptable", f"This API answers with {kind}. Send Accept: {kind}, or leave it out.",
                           "Accept", place="header", value=accept)


def _typed(call: RouteCall, text: str, schema: Any, where: str, name: str, place: str = "query",
           shown: str | None = None) -> Any:
    try:
        return from_text(text, schema)
    except ValueError:
        takes = " or ".join(dict.fromkeys(ARTICLE.get(kind, kind) for kind in kinds_of(schema) if kind != "null"))
        misfit = Misfit(f"{where} must be {takes}.", where=f"Parameter {name}")
        raise fault_of(call, misfit.kind, misfit, misfit.name, place=place, value=text if shown is None else shown) from None


def _read_query(call: RouteCall, sent: list) -> None:
    """The product's parameters, each occurrence kept, in the types of the spec."""
    schemas = properties(call.record.get("query"))
    stems = {name.partition("[")[0] for name in [*schemas, *(call.record.get("not_served") or {})] if "[" in name}
    stems |= {name for name, schema in schemas.items() if isinstance(schema, dict) and "brackets" in (schema.get("list") or ())}
    if (call.record.get("paging") or {}).get("styles") == ["offset"]:
        stems |= {"page"} & set(schemas)  # numbered pages only: page[size] asks for a page the list does not have
    sent = [(name, value) for name, value in sent if name not in OURS]
    no_credential(call, {name for name, _ in sent}, "Parameter")
    taken: dict[str, list[str]] = {}
    for name, value in sent:
        taken.setdefault(name, []).append(value)
    for name, schema in schemas.items():
        forms = schema.get("list") if isinstance(schema, dict) else None
        if not forms:
            texts = taken.pop(name, None)
            if texts is None:
                continue
            if len(texts) > 1:
                raise _twice(call, name, texts)
            call.texts["query", name] = texts[0]
            call.query[name] = _typed(call, texts[0], schema, f"Parameter {name}", name)
            continue
        plain, bracketed = taken.pop(name, []), []
        if "brackets" in forms and not name.endswith("[]"):
            bracketed = taken.pop(f"{name}[]", [])
        if len(plain) > 1 and "repeat" not in forms and not ("brackets" in forms and name.endswith("[]")):
            raise _twice(call, name, plain)
        if not plain and not bracketed:
            continue
        spellings = (name, f"{name}[]") if bracketed else (name,)
        items = [(value, value) for written, value in sent if written in spellings]
        if "comma" in forms:
            items = [item for text, _ in items if text for item in cut_at_commas(text, call.ctx.settings.api_key)]
        elif schema.get("minItems") and not any(text for text, _ in items):
            items = []  # the name with nothing after it holds no item, and the list must hold one
        call.texts["query", name] = ",".join(text for text, _ in items)
        call.texts.update({("query", f"{name}[{place}]"): shown for place, (_, shown) in enumerate(items)})
        kind = schema.get("items")
        call.query[name] = [_typed(call, text, kind, f"Parameter {name}[{place}]", name, shown=shown)
                            for place, (text, shown) in enumerate(items)]
    ignores = (call.door.api.get("unknown") or {}).get("query", "ignore") == "ignore"
    for name, texts in taken.items():
        if not_served(call, name, texts[0], "Parameter"):
            if any(text != texts[0] for text in texts):
                raise _twice(call, name, texts)
            continue
        if not ignores or ("[" in name and name.partition("[")[0] in stems):
            raise unknown_query(call, name, ",".join(texts))
        call.marks.ignored.append(name)


def _twice(call: RouteCall, name: str, values: list, place: str = "query") -> RouteError:
    word = "Header" if place == "header" else "Parameter"
    return fault_of(call, "bad_value", f"{word} {name} is sent more than once. Send it once.", name, place=place,
                    value=",".join(values))


# ---------------------------------------------------------------- answering and listing

def _path_shown(ctx: Ctx, path: str) -> str:
    """The path of an entry: as it was sent, or decoded where only that shows the company's key, to be written as ***."""
    plain = unquote(path, errors="replace")
    clean = without_key(ctx, plain)
    return path if clean == plain else clean


def _note(call: RouteCall, noted: Noted, status: int, outcome: str, reason: str) -> None:
    def text(value: str, most: int = 300) -> str:
        return printable(without_key(call.ctx, value))[:most]

    entry = {"system": call.door.system, "door": call.door.key, "server": "api", "operation": call.route,
             "method": noted.method, "path": text(_path_shown(call.ctx, noted.path)), "status": status,
             "effect": call.record.get("effect"), "outcome": outcome, "request_id": call.request_id,
             **marks_of(call.ctx, call.marks)}
    if reason:
        entry["reason"] = text(reason)
    if noted.version_asked:
        entry["version_asked"] = text(noted.version_asked, 60)
    call.store.note_call(entry)


def _response(call: RouteCall, status: int, body: Any, headers: dict, head: bool) -> Response:
    if body is None:
        return Response(status_code=status, headers=headers)
    content = json.dumps(body, ensure_ascii=False, allow_nan=False).encode("utf-8")
    if head:
        headers = {**headers, "content-length": str(len(content))}
        content = b""
    return Response(content, status_code=status, headers=headers, media_type=call.door.media_type)


def answer_request(ctx: Ctx, door, request: Request, word: str, raw_body: bytes) -> Response:
    """One request of the API face, from the key to the entry in the list of calls.

    The store is locked throughout, so the number handed to the route and to a refusal is the number of the entry.
    """
    with ctx.store.lock:
        root = request.scope.get("root_path", "").rstrip("/")
        base = f"{public_scheme(request)}://{request.headers.get('host', request.url.netloc)}{root}/{door.key}/{word}"
        sent_path = below(raw_path(request.scope), f"{root}/{door.key}/{word}")
        found = Match(kind="no_route") if sent_path is None else door.paths.match(request.method, sent_path)
        call = RouteCall(ctx=ctx, door=door, route=found.route, record=door.api["routes"].get(found.route, {}),
                         base=base, request_id=_UNLISTED)
        rest = request.path_params.get("rest", "") if sent_path is None else sent_path
        shown = f"/{word}" + (f"/{rest}" if rest else "")
        noted = Noted(request.method, shown)
        reason = ""
        try:
            try:
                answer = _go(call, noted, request, found, word == "rest-read", raw_body)
                outcome = outcome_with(call.marks, outcome_of(answer, call.record["effect"]))
                reason = answer.reason
                response = _response(call, answer.status, answer.body, answer.headers, request.method == "HEAD")
            except RouteError as refused:
                reason, outcome = refused.reason, "refused"
                response = _response(call, refused.status, refused.payload, refused.headers, request.method == "HEAD")
        except Exception as failed:  # a fault of the door, never of the caller: say so, and keep it in the log
            log.exception("The named door %s failed on %s %s", door.key, request.method, call.route or "(no route)")
            reason, outcome = f"The door failed on this call: {type(failed).__name__}.", "refused"
            response = _fault(call, reason, request.method == "HEAD")
        if noted.listed:
            _note(call, noted, response.status_code, outcome, reason)
        return response


def _go(call: RouteCall, noted: Noted, request: Request, found: Match, reads_only: bool, raw_body: bytes) -> Answer:
    """The checks in their order, the first refusal wins, and then the door's code."""
    sent = request.query_params.multi_items()
    basic_user = _check_key(call, request)
    noted.listed, call.request_id = True, str(call.store.calls_made + 1)
    read = read_json(raw_body) if 0 < len(raw_body) <= MOST else (None, False)  # what is no JSON is refused in its turn
    _check_misplaced_key(call, noted, request, read[0])
    _check_user(call, request, sent, basic_user)
    _check_route(call, found)
    _check_address(call, reads_only, sent)
    _check_version(call, noted, request, found)
    if len(raw_body) > MOST:
        raise fault_of(call, "too_large", f"The body is over {MOST // (1024 * 1024)} MB. Send a smaller one.",
                       place="body", limit=MOST)
    call.body = body_from_text(call, raw_body, request.headers.get("content-type", ""), read)
    _read_headers(call, request)
    check_headers(call)
    _read_query(call, sent)
    check_query(call)
    check_body(call)
    return run_checked(call.door, call)


def _fault(call: RouteCall, reason: str, head: bool) -> Response:
    try:
        refused = fault_of(call, "fault", reason)
        return _response(call, refused.status, refused.payload, refused.headers, head)
    except Exception:
        log.exception("The named door %s could not word its own fault", call.door.key)
        return Response(status_code=500)


# ---------------------------------------------------------------- the addresses

def install_api(app: FastAPI, ctx: Ctx, door) -> None:
    """Add the two base addresses of the API face to the sub-application of the door's system."""
    def serve(word: str):
        async def rest(request: Request) -> Response:
            # The body of a GET or a HEAD is never read. Any other is read here, before the store is locked.
            body = b"" if request.method in ("GET", "HEAD", "OPTIONS") else await request.body()
            return answer_request(ctx, door, request, word, body)

        return rest

    for word in WORDS:
        endpoint = serve(word)
        for path in (f"/{door.key}/{word}", f"/{door.key}/{word}/{{rest:path}}"):
            app.add_route(path, endpoint, methods=[*METHODS, "HEAD", "OPTIONS"], include_in_schema=False)


def describe_api(door, base: str) -> dict:
    """The API face for the door's page. base is the address of the door, without a trailing slash."""
    api, rest = door.api, f"{base}/rest"
    credential = api.get("credential") or {}
    forms = [f"{KEY_HEADER}: <key>"]
    if credential.get("bearer", True):
        forms.append("Authorization: Bearer <key>")
    if user_form(api):
        forms.append(f"Authorization: Basic, with {user_form(api)} as the user and the key as the password")
    to_know = ["A body over 16 MB is refused in the words of this service, before the door.",
               "A method other than " + ", ".join(METHODS) + ", HEAD and OPTIONS is refused in the words of the web framework.",
               "To act as another person without a word in the address, send the header X-Demo-User. For reading only, "
               "use read_address."]
    if api.get("links") == "from_base" or "from_base" in (api.get("links_of") or {}).values():
        to_know.append("Links are given from the root of the product's host. Read them against address: a client that "
                       "reads them against the host alone leaves the door.")
    if api.get("idempotency"):
        to_know.append(f"A repeated write ({api['idempotency']['header']}) is remembered until a reset or a restart of "
                       f"the service, for the last {KEYS_KEPT:,} keys: past that the oldest key is forgotten. "
                       "The time a key lasts in the product is not played.")
    if api.get("version"):
        to_know.append("Every accepted version is answered in the layout of the recorded one.")
    return {"name": api["name"], "follows": api.get("follows", ""), "real_base": api["real_base"],
            "checked_on": api.get("checked_on", ""), "sources": list(api.get("sources") or []),
            "address": rest, "read_address": f"{base}/rest-read", "acts_as": api["acts_as"],
            "users": dict(api["users"]), "credential": forms, "links": api.get("links", "full"),
            "version": api.get("version"),
            "clients": [{**client, "base": client["base"].replace("<base>", rest) if client.get("base") else None}
                        for client in api.get("clients") or []],
            "routes": [{"id": ident, "method": record["method"], "path": record["path"], "effect": record["effect"],
                        "summary": record["summary"]} for ident, record in api["routes"].items()],
            "not_published": list(api.get("not_published") or []), "not_served": list(api.get("not_served") or []),
            "good_to_know": to_know}
